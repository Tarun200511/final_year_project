import asyncio
import os
import tempfile
import time

import pytest
from fastapi.testclient import TestClient

from app.core.compute_runtime import (
    QUALITY_THRESHOLDS,
    ComputeExecutor,
    ContentAddressedLRUCache,
    bbox_iou,
    compute_params_hash,
    cosine_similarity_parity,
    run_with_quantized_fallback,
    select_execution_provider,
)
from app.main import app


def test_lru_cache_determinism_and_eviction():
    cache = ContentAddressedLRUCache(max_entries=2)
    k1 = ("sha1", "v1", compute_params_hash({"a": 1}))
    k2 = ("sha2", "v1", compute_params_hash({"a": 2}))
    k3 = ("sha3", "v1", compute_params_hash({"a": 3}))

    cache.put(k1, {"val": 100})
    cache.put(k2, {"val": 200})

    hit1, v1 = cache.get(k1)
    assert hit1 is True and v1 == {"val": 100}
    # Mutating returned copy must not corrupt cached entry
    v1["val"] = 999
    _, v1_again = cache.get(k1)
    assert v1_again["val"] == 100

    # Adding k3 evicts LRU (k2, since k1 was recently read)
    cache.put(k3, {"val": 300})
    hit2, _ = cache.get(k2)
    hit3, v3 = cache.get(k3)
    assert hit2 is False
    assert hit3 is True and v3 == {"val": 300}
    assert cache.stats()["evictions"] == 1


def test_non_blocking_concurrent_execution_and_caching():
    executor = ComputeExecutor(max_workers=4, cache_size=16)
    try:
        async def _run():
            calls = {"count": 0}

            def slow_fn():
                time.sleep(0.12)
                calls["count"] += 1
                return {"ok": True, "n": calls["count"]}

            # 4 distinct tasks run concurrently (~0.12s total vs ~0.48s sequential)
            t0 = time.perf_counter()
            results = await asyncio.gather(*[
                executor.run_cached(f"sha-{i}", "v1", {"p": i}, slow_fn, execution_provider="cpu")
                for i in range(4)
            ])
            elapsed = time.perf_counter() - t0
            assert elapsed < 0.36, f"Expected concurrent execution <0.36s, got {elapsed:.3f}s"
            assert all(t["cache_hit"] is False for _, t in results)
            assert all(t["compute_ms"] > 0 for _, t in results)

            # Repeated identical key must hit cache deterministically
            val_cached, tel_cached = await executor.run_cached(
                "sha-0", "v1", {"p": 0}, slow_fn, execution_provider="cpu"
            )
            assert tel_cached["cache_hit"] is True
            assert tel_cached["execution_provider"] == "cpu"
            assert val_cached == results[0][0]

            # Changing params_hash or pillar_version must miss cache
            _, tel_diff_param = await executor.run_cached(
                "sha-0", "v1", {"p": 999}, slow_fn, execution_provider="cpu"
            )
            assert tel_diff_param["cache_hit"] is False

        asyncio.run(_run())
    finally:
        executor.shutdown()


def test_provider_selector_and_quantized_parity_fallback():
    fake_avail = {"tensorrt": False, "cuda": True, "onnxruntime": True, "cpu": True}
    sel_auto = select_execution_provider(preferred=None, engine="yolov8n", available_map=fake_avail)
    assert sel_auto["selected"] == "cuda"
    assert sel_auto["fallback_to_baseline"] is False

    sel_fb = select_execution_provider(preferred="tensorrt", engine="yolov8n", available_map=fake_avail)
    assert sel_fb["selected"] == "cuda"
    assert sel_fb["fallback_to_baseline"] is True

    # Missing quantized artifact falls back cleanly to baseline FP32
    val, meta = run_with_quantized_fallback(
        quantized_artifact_path="nonexistent_int8.onnx",
        baseline_fn=lambda: [1.0, 0.0, 0.0],
        quantized_fn=lambda: [0.0, 1.0, 0.0],
        parity_fn=cosine_similarity_parity,
        min_parity=QUALITY_THRESHOLDS["parity_cosine_min"],
    )
    assert val == [1.0, 0.0, 0.0]
    assert meta["mode"] == "baseline_fp32"
    assert meta["fallback_reason"] == "quantized_artifact_missing"

    # Existing quantized artifact failing parity check falls back to baseline FP32
    with tempfile.NamedTemporaryFile(delete=False) as tf:
        qpath = tf.name
    try:
        val_fail, meta_fail = run_with_quantized_fallback(
            quantized_artifact_path=qpath,
            baseline_fn=lambda: [1.0, 0.0, 0.0],
            quantized_fn=lambda: [0.0, 1.0, 0.0],
            parity_fn=cosine_similarity_parity,
            min_parity=0.98,
        )
        assert val_fail == [1.0, 0.0, 0.0]
        assert meta_fail["mode"] == "baseline_fp32"
        assert "parity_below_threshold" in meta_fail["fallback_reason"]

        val_ok, meta_ok = run_with_quantized_fallback(
            quantized_artifact_path=qpath,
            baseline_fn=lambda: [1.0, 0.0, 0.0],
            quantized_fn=lambda: [0.999, 0.01, 0.0],
            parity_fn=cosine_similarity_parity,
            min_parity=0.98,
        )
        assert meta_ok["mode"] == "quantized"
        assert meta_ok["parity_score"] >= 0.98
        assert val_ok == [0.999, 0.01, 0.0]
    finally:
        os.unlink(qpath)


def test_parity_metrics_and_thresholds():
    assert pytest.approx(cosine_similarity_parity([1, 2, 3], [1, 2, 3]), rel=1e-6) == 1.0
    assert bbox_iou([0, 0, 10, 10], [0, 0, 10, 10]) == 1.0
    assert bbox_iou([0, 0, 10, 10], [20, 20, 30, 30]) == 0.0
    assert pytest.approx(bbox_iou([0, 0, 10, 10], [5, 0, 15, 10]), rel=1e-6) == 1.0 / 3.0
    assert 0.0 < QUALITY_THRESHOLDS["evidence_min_confidence"] < 1.0
    assert QUALITY_THRESHOLDS["face_blur_threshold"] > 0


def test_api_compute_stats_and_cached_telemetry():
    client = TestClient(app)

    r_stats = client.get("/api/v1/compute/stats")
    assert r_stats.status_code == 200
    stats = r_stats.json()
    assert "max_workers" in stats
    assert "cache" in stats
    assert "engines" in stats
    assert "thresholds" in stats

    # Ballistics endpoint cold -> miss, repeat -> cache hit
    r1 = client.post(
        "/api/v1/ballistics/analyze",
        data={"calibre": "9mm", "muzzle_velocity": "381.0", "drag_cd": "0.29"},
    )
    assert r1.status_code == 200
    t1 = r1.json()["telemetry"]
    assert t1["cache_hit"] is False
    assert t1["execution_provider"] == "cpu"

    r2 = client.post(
        "/api/v1/ballistics/analyze",
        data={"calibre": "9mm", "muzzle_velocity": "381.0", "drag_cd": "0.29"},
    )
    assert r2.status_code == 200
    t2 = r2.json()["telemetry"]
    assert t2["cache_hit"] is True
    assert r2.json()["terminal_velocity_ms"] == r1.json()["terminal_velocity_ms"]

    # LiDAR endpoint emits telemetry
    rl = client.post("/api/v1/lidar/scan", data={"num_points": "1000"})
    assert rl.status_code == 200
    assert "telemetry" in rl.json()

    # Warrant 404 & Phase 1/2/3 API checks now run live too!
    assert client.get("/api/v1/warrant/CASE-2026-005").status_code == 200
    assert client.get("/api/v1/warrant/CASE-9999-UNKNOWN").status_code == 404
    assert client.get("/api/v1/manifest/verify").status_code == 200
    assert client.get("/api/v1/face/gallery/CASE-2026-005").status_code == 200
