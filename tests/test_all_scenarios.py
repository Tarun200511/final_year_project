import hashlib
import json
import os
import tempfile
import urllib.request

import pytest

from app.core.custody import ChainOfCustody
from app.core.pdf_report import PDFReportGenerator
from app.core.warrant import WarrantLedger
from app.data.cases.case_repository import CaseRepository
from app.legal.indian_legal_code import StatementLedger

REPO_ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))
DATA_DIR = os.path.join(REPO_ROOT, "app", "data")
MANIFEST_PATH = os.path.join(REPO_ROOT, "data_manifests", "manifest.json")

ALL_CASE_IDS = [f"CASE-2026-{i:03d}" for i in range(1, 10)]


def _sha256_file(path: str) -> str:
    h = hashlib.sha256()
    with open(path, "rb") as f:
        for chunk in iter(lambda: f.read(65536), b""):
            h.update(chunk)
    return h.hexdigest()


@pytest.mark.parametrize("case_id", ALL_CASE_IDS)
def test_all_nine_cases_metadata_assets_manifest_and_warrants(case_id):
    with open(MANIFEST_PATH, "r", encoding="utf-8") as f:
        manifest = json.load(f)
    manifest_map = {e["path"]: e for e in manifest["entries"]}

    with tempfile.TemporaryDirectory() as tmpdir:
        db_path = os.path.join(tmpdir, "scenario.db")
        repo = CaseRepository(db_path=db_path)
        warrants = WarrantLedger(db_path=db_path)

        case = repo.get_case(case_id)
        assert case["case_id"] == case_id
        for key in ("pathology", "ballistics_dossier", "environmental_telemetry", "notes"):
            assert key in case and case[key]

        # All 3 evidence images exist and match manifest SHA-256
        for img_key in ("sample_blood_image", "sample_foot_image", "sample_scene_image"):
            rel = f"app/data/{case[img_key]}"
            abs_img = os.path.join(DATA_DIR, case[img_key])
            assert os.path.isfile(abs_img), f"Missing image {rel}"
            assert rel in manifest_map, f"Image missing from manifest: {rel}"
            assert _sha256_file(abs_img) == manifest_map[rel]["sha256"]

        # Explicit warrant exists with zero CASE-2026-001 leakage
        warrant = warrants.get_warrant(case_id)
        assert warrant is not None
        assert warrant["case_id"] == case_id
        assert warrant["status"] == "JUDICIALLY_VERIFIED_AND_SEALED"
        if case_id != "CASE-2026-001":
            assert warrant["warrant_number"] != "WRT-2026-9904-SF"

        # Binary PDF certificate compiles cleanly for every case
        pdf_gen = PDFReportGenerator()
        pdf_bytes, meta = pdf_gen.generate_pdf_certificate(case_id, case, warrant, [])
        assert pdf_bytes.startswith(b"%PDF-")
        assert meta["warrant_number"] == warrant["warrant_number"]


def test_restart_persistence_isolated_ledger():
    with tempfile.TemporaryDirectory() as tmpdir:
        db_path = os.path.join(tmpdir, "restart_ledger.db")

        repo1 = CaseRepository(db_path=db_path)
        stmts1 = StatementLedger(db_path=db_path)
        cust1 = ChainOfCustody(db_path=db_path)
        wrt1 = WarrantLedger(db_path=db_path)

        note = repo1.add_note("CASE-2026-009", "Cargo Bay 14 seal verified.", author="INV-9906-DLI")
        stmt = stmts1.record_statement(
            case_id="CASE-2026-009",
            name="Customs Officer K. Verma",
            role="COMPLAINANT",
            legal_type="BNSS_180_POLICE_EXAMINATION",
            text="Intercepted parcel PKG-9-DELTA at Terminal 3.",
            officer="INV-9906-DLI",
        )
        rec = cust1.register_evidence("EV-CASE-2026-009-TEST", "bay14.bin", b"cargo-bytes", investigator_id="INV-9906-DLI")
        assert wrt1.get_warrant("CASE-2026-009")["warrant_number"] == "WRT-2026-9906-DLI"

        # Re-instantiate everything fresh (simulates server restart)
        repo2 = CaseRepository(db_path=db_path)
        stmts2 = StatementLedger(db_path=db_path)
        cust2 = ChainOfCustody(db_path=db_path)
        wrt2 = WarrantLedger(db_path=db_path)

        assert any(n["id"] == note["id"] and "Cargo Bay 14" in n["text"] for n in repo2.get_case("CASE-2026-009")["notes"])
        assert any(s["statement_id"] == stmt["statement_id"] for s in stmts2.list_statements("CASE-2026-009"))
        verify = cust2.verify_evidence("EV-CASE-2026-009-TEST", b"cargo-bytes")
        assert verify["verified"] is True
        assert verify["expected_hash"] == rec["sha256_hash"]
        assert wrt2.get_warrant("UNKNOWN-999") is None


def test_live_http_smoke_optional():
    """Run live HTTP check only if a ForensiX server is actively listening on localhost:8000."""
    try:
        res = urllib.request.urlopen("http://localhost:8000/api/v1/cases/list", timeout=1)
        data = json.loads(res.read().decode())
    except Exception as exc:
        pytest.skip(f"Live server not reachable on localhost:8000 ({exc})")

    assert data["total_cases"] >= 18
