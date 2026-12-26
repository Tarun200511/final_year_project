import asyncio
import copy
import hashlib
import json
import os
import threading
import time
from collections import OrderedDict
from concurrent.futures import ThreadPoolExecutor
from typing import Any, Callable, Dict, List, Optional, Tuple

import numpy as np

QUALITY_THRESHOLDS: Dict[str, float] = {
    "bpa_min_contour_area_px": float(os.getenv("FORENSIX_BPA_MIN_AREA_PX", "12.0")),
    "evidence_min_confidence": float(os.getenv("FORENSIX_EVIDENCE_MIN_CONF", "0.25")),
    "footprint_min_similarity": float(os.getenv("FORENSIX_FOOTPRINT_MIN_SIM", "0.55")),
    "face_blur_threshold": float(os.getenv("FORENSIX_FACE_BLUR_MIN", "80.0")),
    "face_min_px": float(os.getenv("FORENSIX_FACE_MIN_PX", "64")),
    "face_occlusion_bot_top_ratio": float(os.getenv("FORENSIX_FACE_OCCLUSION_RATIO", "0.25")),
    "alpr_min_ocr_confidence": float(os.getenv("FORENSIX_ALPR_MIN_CONF", "0.60")),
    "parity_cosine_min": float(os.getenv("FORENSIX_PARITY_COSINE_MIN", "0.98")),
    "parity_iou_min": float(os.getenv("FORENSIX_PARITY_IOU_MIN", "0.85")),
}

VALID_PROVIDERS = ("cuda", "tensorrt", "onnxruntime", "cpu")


def probe_available_providers() -> Dict[str, bool]:
    """Probe actual execution providers available in the current runtime."""
    cuda_ok = False
    trt_ok = False
    ort_ok = False

    try:
        import torch

        cuda_ok = bool(torch.cuda.is_available())
    except Exception:
        cuda_ok = False

    try:
        import tensorrt  # noqa: F401

        trt_ok = cuda_ok
    except Exception:
        trt_ok = False

    try:
        import onnxruntime as ort

        avail = ort.get_available_providers()
        ort_ok = len(avail) > 0
        if "CUDAExecutionProvider" in avail:
            cuda_ok = True
        if "TensorrtExecutionProvider" in avail:
            trt_ok = True
    except Exception:
        ort_ok = False

    return {
        "tensorrt": trt_ok,
        "cuda": cuda_ok,
        "onnxruntime": ort_ok,
        "cpu": True,
    }


def select_execution_provider(
    preferred: Optional[str] = None,
    engine: str = "generic",
    available_map: Optional[Dict[str, bool]] = None,
) -> Dict[str, Any]:
    """
    Select best available execution provider in order: preferred -> tensorrt -> cuda -> onnxruntime -> cpu.
    Always falls back cleanly to cpu (fp32).
    """
    avail = available_map if available_map is not None else probe_available_providers()
    env_pref = (preferred or os.getenv("FORENSIX_EXECUTION_PROVIDER") or "").strip().lower()

    order: List[str] = []
    if env_pref in VALID_PROVIDERS:
        order.append(env_pref)
    for p in ("tensorrt", "cuda", "onnxruntime", "cpu"):
        if p not in order:
            order.append(p)

    selected = "cpu"
    for cand in order:
        if avail.get(cand, False):
            selected = cand
            break

    fallback_used = bool(env_pref and env_pref in VALID_PROVIDERS and selected != env_pref)
    return {
        "engine": engine,
        "requested": env_pref or "auto",
        "selected": selected,
        "precision": "fp32" if selected == "cpu" else "mixed_or_int8_capable",
        "fallback_to_baseline": fallback_used,
        "available": avail,
    }


def run_with_quantized_fallback(
    quantized_artifact_path: Optional[str],
    baseline_fn: Callable[[], Any],
    quantized_fn: Optional[Callable[[], Any]] = None,
    parity_fn: Optional[Callable[[Any, Any], float]] = None,
    min_parity: float = 0.98,
) -> Tuple[Any, Dict[str, Any]]:
    """
    Attempt quantized execution only if artifact exists and passes parity against baseline FP32.
    Otherwise safely return baseline output with explicit reason metadata.
    """
    if not quantized_artifact_path or not os.path.isfile(quantized_artifact_path) or quantized_fn is None:
        return baseline_fn(), {
            "mode": "baseline_fp32",
            "fallback_reason": "quantized_artifact_missing",
            "parity_score": None,
        }

    base_out = baseline_fn()
    try:
        q_out = quantized_fn()
        if parity_fn is not None:
            score = float(parity_fn(base_out, q_out))
            if score < min_parity:
                return base_out, {
                    "mode": "baseline_fp32",
                    "fallback_reason": f"parity_below_threshold:{score:.4f}<{min_parity:.4f}",
                    "parity_score": round(score, 4),
                }
            return q_out, {
                "mode": "quantized",
                "fallback_reason": None,
                "parity_score": round(score, 4),
            }
        return q_out, {
            "mode": "quantized",
            "fallback_reason": None,
            "parity_score": None,
        }
    except Exception as exc:
        return base_out, {
            "mode": "baseline_fp32",
            "fallback_reason": f"quantized_error:{type(exc).__name__}",
            "parity_score": None,
        }


def compute_params_hash(params: Optional[Dict[str, Any]]) -> str:
    """Compute canonical SHA-256 hex digest (16 chars) for parameter dicts."""
    canonical = json.dumps(params or {}, sort_keys=True, default=str)
    return hashlib.sha256(canonical.encode("utf-8")).hexdigest()[:16]


def cosine_similarity_parity(vec_a: List[float], vec_b: List[float]) -> float:
    a = np.asarray(vec_a, dtype=np.float64)
    b = np.asarray(vec_b, dtype=np.float64)
    denom = float(np.linalg.norm(a) * np.linalg.norm(b))
    if denom == 0.0:
        return 0.0
    return float(np.dot(a, b) / denom)


def bbox_iou(box_a: List[float], box_b: List[float]) -> float:
    ax1, ay1, ax2, ay2 = [float(v) for v in box_a]
    bx1, by1, bx2, by2 = [float(v) for v in box_b]
    ix1, iy1 = max(ax1, bx1), max(ay1, by1)
    ix2, iy2 = min(ax2, bx2), min(ay2, by2)
    inter = max(0.0, ix2 - ix1) * max(0.0, iy2 - iy1)
    area_a = max(0.0, ax2 - ax1) * max(0.0, ay2 - ay1)
    area_b = max(0.0, bx2 - bx1) * max(0.0, by2 - by1)
    union = area_a + area_b - inter
    if union <= 0.0:
        return 0.0
    return float(inter / union)


class ContentAddressedLRUCache:
    """Thread-safe LRU cache keyed by (evidence_sha256, pillar_version, params_hash)."""

    def __init__(self, max_entries: int = 128):
        self.max_entries = max(1, int(max_entries))
        self._lock = threading.Lock()
        self._store: "OrderedDict[Tuple[str, str, str], Any]" = OrderedDict()
        self.hits = 0
        self.misses = 0
        self.evictions = 0

    def get(self, key: Tuple[str, str, str]) -> Tuple[bool, Any]:
        with self._lock:
            if key in self._store:
                self._store.move_to_end(key)
                self.hits += 1
                return True, copy.deepcopy(self._store[key])
            self.misses += 1
            return False, None

    def put(self, key: Tuple[str, str, str], value: Any) -> None:
        with self._lock:
            if key in self._store:
                self._store.move_to_end(key)
            self._store[key] = copy.deepcopy(value)
            while len(self._store) > self.max_entries:
                self._store.popitem(last=False)
                self.evictions += 1

    def stats(self) -> Dict[str, Any]:
        with self._lock:
            total = self.hits + self.misses
            return {
                "max_entries": self.max_entries,
                "current_entries": len(self._store),
                "hits": self.hits,
                "misses": self.misses,
                "evictions": self.evictions,
                "hit_rate": round(self.hits / total, 4) if total > 0 else 0.0,
            }


class ComputeExecutor:
    """Bounded worker pool executing heavy CV/OCR/LiDAR/ballistics off the event loop."""

    def __init__(self, max_workers: Optional[int] = None, cache_size: int = 128):
        workers = max_workers or int(os.getenv("FORENSIX_WORKERS", "4"))
        self.max_workers = max(1, workers)
        self._pool = ThreadPoolExecutor(max_workers=self.max_workers, thread_name_prefix="forensix-cv")
        self.cache = ContentAddressedLRUCache(max_entries=cache_size)
        self._is_shutdown = False

    @property
    def is_shutdown(self) -> bool:
        return self._is_shutdown

    def _ensure_open(self) -> None:
        if self._is_shutdown:
            raise RuntimeError("ComputeExecutor worker pool is shutting down or closed.")

    async def run_offloaded(
        self,
        fn: Callable[..., Any],
        *args: Any,
        execution_provider: str = "cpu",
        **kwargs: Any,
    ) -> Tuple[Any, Dict[str, Any]]:
        """Execute a synchronous callable in the bounded thread pool with latency telemetry."""
        self._ensure_open()
        loop = asyncio.get_running_loop()
        t0 = time.perf_counter()
        result = await loop.run_in_executor(self._pool, lambda: fn(*args, **kwargs))
        elapsed_ms = (time.perf_counter() - t0) * 1000.0
        telemetry = {
            "compute_ms": round(elapsed_ms, 3),
            "cache_hit": False,
            "execution_provider": execution_provider,
            "cache_key": None,
        }
        return result, telemetry

    async def run_cached(
        self,
        evidence_sha256: str,
        pillar_version: str,
        params: Optional[Dict[str, Any]],
        fn: Callable[[], Any],
        execution_provider: str = "cpu",
    ) -> Tuple[Any, Dict[str, Any]]:
        """Execute with content-addressed LRU caching keyed by (sha256, pillar_version, params_hash)."""
        params_hash = compute_params_hash(params)
        key = (evidence_sha256, pillar_version, params_hash)
        key_label = f"{evidence_sha256[:12]}:{pillar_version}:{params_hash[:8]}"

        t0 = time.perf_counter()
        hit, cached_val = self.cache.get(key)
        if hit:
            elapsed_ms = (time.perf_counter() - t0) * 1000.0
            return cached_val, {
                "compute_ms": round(elapsed_ms, 3),
                "cache_hit": True,
                "execution_provider": execution_provider,
                "pillar_version": pillar_version,
                "cache_key": key_label,
            }

        loop = asyncio.get_running_loop()
        self._ensure_open()
        result = await loop.run_in_executor(self._pool, fn)
        self.cache.put(key, result)
        elapsed_ms = (time.perf_counter() - t0) * 1000.0
        return copy.deepcopy(result), {
            "compute_ms": round(elapsed_ms, 3),
            "cache_hit": False,
            "execution_provider": execution_provider,
            "pillar_version": pillar_version,
            "cache_key": key_label,
        }

    def get_stats(self) -> Dict[str, Any]:
        return {
            "max_workers": self.max_workers,
            "is_shutdown": self._is_shutdown,
            "cache": self.cache.stats(),
            "thresholds": QUALITY_THRESHOLDS,
            "providers": probe_available_providers(),
        }

    def shutdown(self, wait: bool = True, cancel_futures: bool = False) -> None:
        if not self._is_shutdown:
            self._is_shutdown = True
            self._pool.shutdown(wait=wait, cancel_futures=cancel_futures)
