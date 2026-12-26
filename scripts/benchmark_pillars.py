import argparse
import ctypes
import json
import os
import sys
import tempfile
import time
from typing import Any, Callable, Dict, List

import cv2
import numpy as np

REPO_ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))
if REPO_ROOT not in sys.path:
    sys.path.insert(0, REPO_ROOT)

from app.ai.alpr import ALPRMatcher
from app.ai.ballistics import BallisticsEngine
from app.ai.bpa import BloodstainAnalyzer
from app.ai.evidence_graph import EvidenceGraphEngine
from app.ai.face_engine import FaceIntelligenceEngine
from app.ai.footprint import FootprintMatcher
from app.core.compute_runtime import (
    ContentAddressedLRUCache,
    bbox_iou,
    compute_params_hash,
    cosine_similarity_parity,
    probe_available_providers,
)

DATA_DIR = os.path.join(REPO_ROOT, "app", "data")


def get_rss_mb() -> float:
    """Measure current process RSS memory in MB (cross-platform without psutil)."""
    try:
        import psutil

        return round(psutil.Process(os.getpid()).memory_info().rss / (1024 * 1024), 2)
    except Exception:
        pass
    if os.name == "nt":
        class PROCESS_MEMORY_COUNTERS(ctypes.Structure):
            _fields_ = [
                ("cb", ctypes.c_ulong),
                ("PageFaultCount", ctypes.c_ulong),
                ("PeakWorkingSetSize", ctypes.c_size_t),
                ("WorkingSetSize", ctypes.c_size_t),
                ("QuotaPeakPagedPoolUsage", ctypes.c_size_t),
                ("QuotaPagedPoolUsage", ctypes.c_size_t),
                ("QuotaPeakNonPagedPoolUsage", ctypes.c_size_t),
                ("QuotaNonPagedPoolUsage", ctypes.c_size_t),
                ("PagefileUsage", ctypes.c_size_t),
                ("PeakPagefileUsage", ctypes.c_size_t),
            ]

        counters = PROCESS_MEMORY_COUNTERS()
        counters.cb = ctypes.sizeof(PROCESS_MEMORY_COUNTERS)
        handle = ctypes.windll.kernel32.GetCurrentProcess()
        if ctypes.windll.psapi.GetProcessMemoryInfo(handle, ctypes.byref(counters), counters.cb):
            return round(counters.WorkingSetSize / (1024 * 1024), 2)
    return 0.0


def percentile(values: List[float], pct: float) -> float:
    if not values:
        return 0.0
    return round(float(np.percentile(np.asarray(values, dtype=np.float64), pct)), 3)


def bench_one(
    name: str,
    fn: Callable[[], Any],
    iterations: int,
    provider: str,
    drift_fn: Callable[[Any, Any], Dict[str, Any]],
) -> Dict[str, Any]:
    cache = ContentAddressedLRUCache(max_entries=16)
    key = (name, "v1", compute_params_hash({"iter": "bench"}))

    cold_times: List[float] = []
    cached_times: List[float] = []
    baseline_out = None
    last_out = None

    for i in range(iterations):
        t0 = time.perf_counter()
        out = fn()
        cold_times.append((time.perf_counter() - t0) * 1000.0)
        if i == 0:
            baseline_out = out
            cache.put(key, out)
        last_out = out

    for _ in range(iterations):
        t0 = time.perf_counter()
        hit, _ = cache.get(key)
        assert hit
        cached_times.append((time.perf_counter() - t0) * 1000.0)

    drift = drift_fn(baseline_out, last_out)
    return {
        "pillar": name,
        "provider": provider,
        "iterations": iterations,
        "cold_p50_ms": percentile(cold_times, 50),
        "cold_p95_ms": percentile(cold_times, 95),
        "cached_p50_ms": percentile(cached_times, 50),
        "rss_mb": get_rss_mb(),
        **drift,
    }


def main() -> int:
    parser = argparse.ArgumentParser(description="Benchmark ForensiX pillars (latency, RSS, drift).")
    parser.add_argument("--iterations", type=int, default=5, help="Iterations per pillar")
    parser.add_argument("--json", action="store_true", help="Output JSON report")
    args = parser.parse_args()

    os.environ.setdefault("YOLO_CONFIG_DIR", os.path.join(tempfile.gettempdir(), "forensix_ultralytics"))

    bpa_img = cv2.imread(os.path.join(DATA_DIR, "sample_bloodstain_spatter.jpg"))
    foot_img = cv2.imread(os.path.join(DATA_DIR, "sample_latent_footprint.jpg"))
    scene_img = cv2.imread(os.path.join(DATA_DIR, "sample_crime_scene.jpg"))
    blank_img = np.full((320, 320, 3), 240, dtype=np.uint8)

    bpa = BloodstainAnalyzer()
    footprint = FootprintMatcher()
    graph = EvidenceGraphEngine()
    ballistics = BallisticsEngine()
    alpr = ALPRMatcher()

    with tempfile.TemporaryDirectory() as tmpdir:
        face = FaceIntelligenceEngine(db_path=os.path.join(tmpdir, "bench_face.db"))

        results = [
            bench_one(
                "bpa",
                lambda: bpa.process_spatter_image(bpa_img),
                args.iterations,
                "cpu",
                lambda a, b: {
                    "drift_metric": "origin_cosine",
                    "drift_value": round(
                        cosine_similarity_parity(
                            a["area_of_origin_3d"]["origin_3d_mm"],
                            b["area_of_origin_3d"]["origin_3d_mm"],
                        ),
                        6,
                    ),
                },
            ),
            bench_one(
                "footprint",
                lambda: footprint.match_latent_print(foot_img),
                args.iterations,
                footprint.execution_provider,
                lambda a, b: {
                    "drift_metric": "wear_delta_pct",
                    "drift_value": round(
                        abs(
                            a["tread_wear_and_defects"]["wear_degradation_percent"]
                            - b["tread_wear_and_defects"]["wear_degradation_percent"]
                        ),
                        6,
                    ),
                    "embedding_status": a.get("embedding_status", "UNKNOWN"),
                },
            ),
            bench_one(
                "evidence_graph",
                lambda: graph.detect_objects(scene_img),
                args.iterations,
                graph.execution_provider,
                lambda a, b: {
                    "drift_metric": "bbox_iou",
                    "drift_value": round(
                        bbox_iou(a[0]["bbox_2d"], b[0]["bbox_2d"]), 6
                    ) if (a and b) else 1.0,
                },
            ),
            bench_one(
                "ballistics",
                lambda: ballistics.calculate_trajectory_3d(),
                args.iterations,
                "cpu",
                lambda a, b: {
                    "drift_metric": "trajectory_cosine",
                    "drift_value": round(
                        cosine_similarity_parity(
                            a["trajectory_3d_points_mm"][-1],
                            b["trajectory_3d_points_mm"][-1],
                        ),
                        6,
                    ),
                },
            ),
            bench_one(
                "lidar",
                lambda: bpa.generate_lidar_point_cloud_3d(num_points=5000),
                args.iterations,
                "cpu",
                lambda a, b: {
                    "drift_metric": "count_delta",
                    "drift_value": abs(a["total_lidar_points"] - b["total_lidar_points"]),
                },
            ),
            bench_one(
                "face_detect",
                lambda: face.detect_faces(blank_img),
                args.iterations,
                face.execution_provider,
                lambda a, b: {
                    "drift_metric": "count_delta",
                    "drift_value": abs(a["faces_detected"] - b["faces_detected"]),
                    "engine_status": a["engine_status"],
                },
            ),
            bench_one(
                "alpr_ocr",
                lambda: alpr.recognize_getaway_vehicle(scene_img),
                args.iterations,
                alpr.execution_provider,
                lambda a, b: {
                    "drift_metric": "status_match",
                    "drift_value": 1.0 if a["status"] == b["status"] else 0.0,
                    "ocr_status": a["status"],
                },
            ),
        ]

    report = {
        "providers": probe_available_providers(),
        "iterations": args.iterations,
        "rss_mb_end": get_rss_mb(),
        "results": results,
    }
    if args.json:
        print(json.dumps(report, indent=2))
    else:
        print(f"PROVIDERS: {report['providers']} | ITERATIONS: {args.iterations} | RSS: {report['rss_mb_end']} MB")
        print(f"{'PILLAR':16s} {'PROV':8s} {'COLD_P50':>10s} {'COLD_P95':>10s} {'CACHE_P50':>10s} {'DRIFT':>20s}")
        for r in results:
            print(
                f"{r['pillar']:16s} {r['provider']:8s} "
                f"{r['cold_p50_ms']:8.2f}ms {r['cold_p95_ms']:8.2f}ms "
                f"{r['cached_p50_ms']:8.2f}ms {r['drift_metric']}={r['drift_value']}"
            )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
