import os
import tempfile
import numpy as np
import cv2
import pytest
from pydantic import ValidationError

from app.core.db import init_schema
from app.core.schemas import EvidenceCitation, GroundedClaim
from app.core.warrant import WarrantLedger
from app.core.custody import ChainOfCustody
from app.legal.indian_legal_code import StatementLedger
from app.data.cases.case_repository import CaseRepository
from app.ai.profiler import (
    SuspectProfilerEngine,
    extract_shoe_physical_metrics,
    build_profiler_with_provenance,
)


def test_statements_and_notes_persist_across_restarts():
    with tempfile.TemporaryDirectory() as tmpdir:
        db_path = os.path.join(tmpdir, "phase1_test.db")
        init_schema(db_path)

        # First lifecycle: write statement & notes
        stmt_ledger_1 = StatementLedger(db_path=db_path)
        recorded = stmt_ledger_1.record_statement(
            case_id="CASE-2026-005",
            name="Inspector A. Nair",
            role="INVESTIGATING_OFFICER",
            legal_type="BNSS_180_POLICE_EXAMINATION",
            text="Recovered blade from CSMT Platform 7 west dustbin.",
            officer="INV-5502-MUM",
        )

        case_repo_1 = CaseRepository(db_path=db_path)
        note_1 = case_repo_1.add_note(
            "CASE-2026-005",
            "Cross-checked CCTV timestamp 18:41 IST.",
            author="INV-5502-MUM",
        )
        note_2 = case_repo_1.add_note(
            "CASE-2026-005",
            "Confirmed marble surface porosity telemetry.",
            author="INV-5502-MUM",
        )
        assert note_1["id"] != note_2["id"]

        # Simulate restart: fresh instances reading the same SQLite DB
        stmt_ledger_2 = StatementLedger(db_path=db_path)
        persisted_stmts = stmt_ledger_2.list_statements("CASE-2026-005")
        assert any(s["statement_id"] == recorded["statement_id"] for s in persisted_stmts)
        assert any("CSMT Platform 7" in s["statement_text"] for s in persisted_stmts)

        # Seeded statement for CASE-2026-001 should also exist
        assert len(stmt_ledger_2.list_statements("CASE-2026-001")) >= 1

        case_repo_2 = CaseRepository(db_path=db_path)
        reloaded_case = case_repo_2.get_case("CASE-2026-005")
        note_texts = [n["text"] for n in reloaded_case["notes"]]
        assert "Cross-checked CCTV timestamp 18:41 IST." in note_texts
        assert "Confirmed marble surface porosity telemetry." in note_texts

        # Ensure custody table coexists cleanly in the same DB schema
        custody = ChainOfCustody(db_path=db_path)
        rec = custody.register_evidence("EV-P1-001", "sample.bin", b"phase1-payload")
        assert rec["status"] == "VERIFIED_RECORDED"
        assert custody.verify_evidence("EV-P1-001", b"phase1-payload")["verified"] is True


def test_warrants_exist_for_all_nine_cases_without_leakage():
    with tempfile.TemporaryDirectory() as tmpdir:
        db_path = os.path.join(tmpdir, "warrants_test.db")
        ledger = WarrantLedger(db_path=db_path)

        seen_numbers = set()
        for idx in range(1, 10):
            case_id = f"CASE-2026-{idx:03d}"
            warrant = ledger.get_warrant(case_id)
            assert warrant is not None, f"Missing warrant for {case_id}"
            assert warrant["case_id"] == case_id
            assert warrant["warrant_number"] not in seen_numbers
            seen_numbers.add(warrant["warrant_number"])
            assert warrant["status"] == "JUDICIALLY_VERIFIED_AND_SEALED"

            if idx >= 5:
                assert warrant["warrant_number"] != "WRT-2026-9904-SF"
                assert "BNSS" in warrant["court_jurisdiction"] or "CrPC" in warrant["court_jurisdiction"]

        # Unknown ID must NOT silently fall back to CASE-2026-001
        assert ledger.get_warrant("CASE-2026-999") is None
        assert ledger.get_warrant("UNKNOWN-CASE") is None


def test_profiler_provenance_flags_accurate():
    profiler = SuspectProfilerEngine()

    # Case A: synthetic latent print with clear dark contour (500 x 185 px -> ~270.3 x 100.0 mm)
    foot_img = np.full((600, 600, 3), 240, dtype=np.uint8)
    cv2.rectangle(foot_img, (200, 50), (385, 550), (20, 20, 20), -1)

    metrics = extract_shoe_physical_metrics(foot_img, px_per_mm=1.85)
    assert metrics["estimated_foot_length_mm"] is not None
    assert abs(metrics["estimated_foot_length_mm"] - 270.3) < 2.0
    assert metrics["estimated_foot_length_mm"] != 305.0
    assert metrics["provenance"]["is_estimated"] is True
    assert metrics["provenance"]["source"] == "footprint_contour_analysis"
    assert metrics["provenance"]["status"] == "VERIFIED"

    custody_stub = {"evidence_id": "EV-TEST-SHOE", "sha256_hash": "a" * 64}
    profile = build_profiler_with_provenance(
        profiler_engine=profiler,
        shoe_metrics=metrics,
        tread_wear_percent=25.0,
        bpa_impact_velocity_ms=3.0,
        foot_custody=custody_stub,
    )
    assert profile["provenance"]["source"] == "footprint_contour_analysis"
    assert profile["provenance"]["is_estimated"] is True
    assert profile["provenance"]["status"] == "VERIFIED"
    assert profile["provenance"]["shoe_length_mm"] == metrics["estimated_foot_length_mm"]
    assert profile["provenance"]["source_sha256"] == "a" * 64
    assert profile["biometric_profile_summary"]["estimated_height_cm"] is not None

    # Case B: blank white image -> no dark contour -> must NOT silently default to 305.0 mm
    blank_img = np.full((300, 300, 3), 255, dtype=np.uint8)
    empty_metrics = extract_shoe_physical_metrics(blank_img)
    assert empty_metrics["estimated_foot_length_mm"] is None
    assert empty_metrics["provenance"]["is_estimated"] is False
    assert empty_metrics["provenance"]["status"] == "UNAVAILABLE"

    unavailable_profile = build_profiler_with_provenance(
        profiler_engine=profiler,
        shoe_metrics=empty_metrics,
        tread_wear_percent=0.0,
        bpa_impact_velocity_ms=1.5,
        foot_custody=custody_stub,
    )
    assert unavailable_profile["provenance"]["status"] == "UNAVAILABLE"
    assert unavailable_profile["provenance"]["is_estimated"] is False
    assert unavailable_profile["provenance"]["shoe_length_mm"] is None
    assert unavailable_profile["biometric_profile_summary"]["estimated_height_cm"] is None
    assert unavailable_profile["biometric_profile_summary"]["estimated_height_imperial"] == "UNAVAILABLE"


def test_grounding_schema_validation():
    cit = EvidenceCitation(
        source_id="EV-CASE-001-BPA",
        sha256="b" * 64,
        field_path="pillar_1_bpa",
        status="VERIFIED",
    )
    claim = GroundedClaim(
        claim="Droplet count",
        value=12,
        status="VERIFIED",
        citations=[cit],
    )
    assert claim.citations[0].status == "VERIFIED"

    sim_cit = EvidenceCitation(source_id="LIDAR-001", field_path="pillar_7_lidar_scan", status="SIMULATED")
    assert sim_cit.sha256 is None

    with pytest.raises(ValidationError):
        EvidenceCitation(source_id="BAD", field_path="x", status="GUESSWORK")


def test_api_warrant_and_custody_grounding_contract():
    try:
        from fastapi.testclient import TestClient
        from app.main import app
    except Exception as exc:
        pytest.skip(f"FastAPI app import blocked by environment dependency: {exc}")

    client = TestClient(app)

    # Known Indian case warrant (005)
    res_ok = client.get("/api/v1/warrant/CASE-2026-005")
    assert res_ok.status_code == 200
    data_ok = res_ok.json()
    assert data_ok["warrant_number"] == "WRT-2026-5502-MUM"
    assert data_ok["grounding_status"] == "VERIFIED"
    assert len(data_ok["citations"]) == 1
    assert data_ok["citations"][0]["status"] == "VERIFIED"
    assert data_ok["citations"][0]["sha256"] is not None

    # Unknown case warrant returns structured 404 UNAVAILABLE (no CASE-2026-001 leakage)
    res_404 = client.get("/api/v1/warrant/CASE-9999-UNKNOWN")
    assert res_404.status_code == 404
    data_404 = res_404.json()
    assert data_404["status"] == "UNAVAILABLE"
    assert data_404["grounding_status"] == "UNAVAILABLE"
    assert data_404["warrant_number"] is None
    assert data_404["citations"][0]["status"] == "UNAVAILABLE"

    # Custody logs include citations and grounding_status while keeping ledger & total_records
    res_cust = client.get("/api/v1/custody/logs")
    assert res_cust.status_code == 200
    data_cust = res_cust.json()
    assert "total_records" in data_cust
    assert "ledger" in data_cust
    assert data_cust["grounding_status"] == "VERIFIED"
    assert len(data_cust["citations"]) == len(data_cust["ledger"])
