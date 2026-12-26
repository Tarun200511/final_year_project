import io
import json
import math
import os
import tempfile
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
from typing import Any

import pytest
from fastapi.testclient import TestClient

import app.api.endpoints as endpoints
from app.ai.case_agent import CaseAgent
from app.ai.grounded_agent import GroundedAgent
from app.core.compute_runtime import ComputeExecutor
from app.core.custody import ChainOfCustody
from app.core.db import init_schema
from app.data.cases.case_repository import CaseRepository
from app.legal.indian_legal_code import IndianLegalCodeRepository
from app.main import app

FIXTURE_PATH = Path(__file__).parent / "fixtures" / "api_contract_v1.json"


def _assert_no_nan_or_inf(obj: Any, path: str = "$") -> None:
    if isinstance(obj, float):
        assert math.isfinite(obj), f"Non-finite float at {path}: {obj}"
    elif isinstance(obj, dict):
        for k, v in obj.items():
            _assert_no_nan_or_inf(v, f"{path}.{k}")
    elif isinstance(obj, list):
        for idx, v in enumerate(obj):
            _assert_no_nan_or_inf(v, f"{path}[{idx}]")


def _check_type(val: Any, expected: str) -> bool:
    if val is None:
        return True
    if expected == "str":
        return isinstance(val, str)
    if expected == "int":
        return isinstance(val, int) and not isinstance(val, bool)
    if expected == "bool":
        return isinstance(val, bool)
    if expected == "number":
        return isinstance(val, (int, float)) and not isinstance(val, bool)
    if expected == "list":
        return isinstance(val, list)
    if expected == "dict":
        return isinstance(val, dict)
    return True


def _validate_contract(payload: dict, spec: dict, contract_name: str) -> None:
    _assert_no_nan_or_inf(payload, contract_name)
    for key in spec.get("required_keys", []):
        assert key in payload, f"[{contract_name}] missing required key: {key}"
    for key in spec.get("non_null_keys", []):
        assert payload.get(key) is not None, f"[{contract_name}] unexpected null value for key: {key}"
    for key, expected_type in spec.get("types", {}).items():
        if key in payload:
            assert _check_type(payload[key], expected_type), (
                f"[{contract_name}] key '{key}' expected {expected_type}, got {type(payload[key]).__name__}"
            )


@pytest.fixture()
def isolated_client(monkeypatch):
    with tempfile.TemporaryDirectory() as tmpdir:
        db_path = os.path.join(tmpdir, "phase12_test.db")
        init_schema(db_path)

        tmp_custody = ChainOfCustody(db_path=db_path)
        tmp_repo = CaseRepository(db_path=db_path)
        tmp_legal = IndianLegalCodeRepository(db_path=db_path)
        tmp_agent = GroundedAgent(db_path=db_path)
        tmp_case_agent = CaseAgent(db_path=db_path)

        monkeypatch.setattr(endpoints, "custody", tmp_custody)
        monkeypatch.setattr(endpoints, "case_repo", tmp_repo)
        monkeypatch.setattr(endpoints, "legal_repo", tmp_legal)
        monkeypatch.setattr(endpoints, "grounded_agent", tmp_agent)
        monkeypatch.setattr(endpoints, "case_agent", tmp_case_agent)

        # Ensure a fresh live executor for each test run (app lifespan shuts it down on exit)
        fresh_exec = ComputeExecutor(max_workers=4, cache_size=64)
        monkeypatch.setattr(endpoints, "compute_executor", fresh_exec)
        import app.main as main_mod
        monkeypatch.setattr(main_mod, "compute_executor", fresh_exec)

        with TestClient(app) as client:
            yield client, db_path, fresh_exec


def test_api_contract_replay_fixtures(isolated_client):
    client, _db_path, _exec = isolated_client
    fixture = json.loads(FIXTURE_PATH.read_text(encoding="utf-8"))
    assert fixture["schema_version"] == "1.0.0"
    contracts = fixture["contracts"]

    checks = [
        ("health", client.get("/api/v1/health")),
        ("cases_list", client.get("/api/v1/cases/list")),
        ("case_details", client.get("/api/v1/cases/CASE-2026-001")),
        ("warrant_unavailable", client.get("/api/v1/warrant/CASE-UNKNOWN-999")),
        ("custody_logs", client.get("/api/v1/custody/logs")),
        ("custody_chain_verify", client.get("/api/v1/custody/chain/verify")),
        ("compute_stats", client.get("/api/v1/compute/stats")),
        ("agent_query", client.post("/api/v1/agent/query", json={"query": "IPC 302 BNS 103 murder", "case_id": "CASE-2026-001"})),
        ("agent_investigate", client.post("/api/v1/agent/investigate", json={"case_id": "CASE-2026-001", "question": "Verify custody chain and warrant"})),
        ("ballistics_analyze", client.post("/api/v1/ballistics/analyze", data={"muzzle_velocity": "380.0", "calibre": "9mm"})),
        ("lidar_scan", client.post("/api/v1/lidar/scan", data={"num_points": "600", "chunk_size": "200", "chunk_index": "0"})),
        ("bpa_analyze", client.post("/api/v1/bpa/analyze", data={"surface_type": "vertical_wall"})),
        ("footprint_match", client.post("/api/v1/footprint/match", data={"top_k": "3"})),
        ("alpr_recognize", client.post("/api/v1/alpr/recognize")),
        ("manifest_verify", client.get("/api/v1/manifest/verify")),
    ]

    for name, resp in checks:
        spec = contracts[name]
        expected_status = spec.get("expected_status", 200)
        assert resp.status_code == expected_status, f"[{name}] expected HTTP {expected_status}, got {resp.status_code}: {resp.text[:200]}"
        _validate_contract(resp.json(), spec, name)


def test_sequential_multi_case_including_incomplete_folders(isolated_client):
    client, _db_path, _exec = isolated_client
    for cid in ("CASE-2026-001", "CASE-2026-005", "CASE-2026-016", "CASE-2026-017", "CASE-2026-018"):
        resp = client.get(f"/api/v1/cases/{cid}")
        assert resp.status_code == 200, f"{cid} failed: {resp.status_code} {resp.text[:200]}"
        data = resp.json()
        _assert_no_nan_or_inf(data, cid)

        if cid == "CASE-2026-017":
            assert data["pillar_1_bpa"]["bloodstain_pattern_type"] == "UNAVAILABLE"
            assert data["pillar_1_bpa"]["custody"] is None
        if cid == "CASE-2026-018":
            assert data["pillar_1_bpa"]["custody"] is None
            assert data["pillar_2_footprint"]["custody"] is None
            assert data["pillar_3_evidence_graph"]["custody"] is None
            assert data["pillar_6_suspect_profiler"]["provenance"]["status"] == "UNAVAILABLE"


def test_guardrails_malformed_empty_oversized_and_shutdown_503(isolated_client, monkeypatch):
    client, _db_path, fresh_exec = isolated_client

    # 1. Corrupt image -> structured 422
    bad_img = client.post(
        "/api/v1/bpa/analyze",
        files={"file": ("corrupt.jpg", io.BytesIO(b"not-a-jpeg-payload"), "image/jpeg")},
    )
    assert bad_img.status_code == 422
    assert bad_img.json()["detail"]["error_code"] == "INVALID_IMAGE"

    # 2. Empty upload -> structured 422
    empty_up = client.post(
        "/api/v1/evidence/upload",
        files={"file": ("empty.bin", io.BytesIO(b""), "application/octet-stream")},
    )
    assert empty_up.status_code == 422
    assert empty_up.json()["detail"]["error_code"] == "EMPTY_UPLOAD"

    # 3. Oversized upload (bounded read) -> structured 422
    monkeypatch.setattr(endpoints, "MAX_UPLOAD_BYTES", 1024)
    too_big = client.post(
        "/api/v1/evidence/upload",
        files={"file": ("big.bin", io.BytesIO(b"A" * 2048), "application/octet-stream")},
    )
    assert too_big.status_code == 422
    assert too_big.json()["detail"]["error_code"] == "UPLOAD_TOO_LARGE"

    # 4. Oversized Content-Length header -> middleware 422
    import app.main as main_mod
    monkeypatch.setattr(main_mod, "MAX_REQUEST_BYTES", 100)
    hdr_big = client.post(
        "/api/v1/ballistics/analyze",
        content=b"x" * 150,
        headers={"Content-Type": "application/x-www-form-urlencoded"},
    )
    assert hdr_big.status_code == 422
    assert hdr_big.json()["error_code"] == "PAYLOAD_TOO_LARGE"

    # 5. Graceful worker pool shutdown -> health & compute return 503
    fresh_exec.shutdown(wait=True)
    assert fresh_exec.is_shutdown is True
    h503 = client.get("/api/v1/health")
    assert h503.status_code == 503
    assert h503.json()["status"] == "DEGRADED"

    b503 = client.post("/api/v1/ballistics/analyze", data={"muzzle_velocity": "380", "calibre": "9mm"})
    assert b503.status_code == 503
    assert b503.json()["error_code"] == "WORKER_POOL_UNAVAILABLE"


def test_safe_temp_file_cleans_up_on_exception():
    captured_path = None
    with pytest.raises(ValueError, match="boom"):
        with endpoints.safe_temp_file(suffix=".tmp", data=b"forensix-test") as path:
            captured_path = path
            assert os.path.isfile(path)
            raise ValueError("boom")
    assert captured_path is not None
    assert not os.path.exists(captured_path)


def test_concurrent_reads_writes_and_post_restart_ledger_verification():
    with tempfile.TemporaryDirectory() as tmpdir:
        db_path = os.path.join(tmpdir, "restart_phase12.db")
        init_schema(db_path)
        custody_a = ChainOfCustody(db_path=db_path)
        repo_a = CaseRepository(db_path=db_path)
        legal_a = IndianLegalCodeRepository(db_path=db_path)

        def _worker(i: int):
            local_c = ChainOfCustody(db_path=db_path, signer=custody_a.signer)
            rec = local_c.register_evidence(f"EV-P12-{i}", f"ev_{i}.bin", f"payload-{i}".encode())
            _ = local_c.get_all_records()
            return rec["evidence_id"]

        with ThreadPoolExecutor(max_workers=6) as pool:
            ids = list(pool.map(_worker, range(12)))

        assert len(set(ids)) == 12
        repo_a.add_note("CASE-2026-001", "Phase 12 restart persistence note", "INV-P12")
        legal_a.statement_ledger.record_statement(
            case_id="CASE-2026-001",
            witness_name="Inspector Rao",
            witness_role="COMPLAINT_OFFICER",
            statement_text="Phase 12 restart witness statement",
        )

        # Simulate full process restart by instantiating fresh objects on same SQLite file
        custody_b = ChainOfCustody(db_path=db_path, signer=custody_a.signer)
        repo_b = CaseRepository(db_path=db_path)
        legal_b = IndianLegalCodeRepository(db_path=db_path)

        chain = custody_b.verify_chain()
        assert chain["valid"] is True, chain["reason"]
        assert chain["total_entries"] == 12
        assert len(custody_b.get_all_records()) == 12
        assert any("Phase 12 restart persistence note" in n["text"] for n in repo_b.get_case("CASE-2026-001")["notes"])
        assert any("Phase 12 restart witness statement" in s["statement_text"] for s in legal_b.statement_ledger.list_statements("CASE-2026-001"))
