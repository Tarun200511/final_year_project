import os
import tempfile

import cv2
import numpy as np

from app.ai.alpr import ALPRMatcher
from app.ai.face_engine import FaceIntelligenceEngine
from app.ai.grounded_agent import GroundedAgent
from app.core.custody import ChainOfCustody
from app.core.db import init_schema
from app.core.pdf_report import PDFReportGenerator
from app.core.report_generator import ReportGenerator
from app.legal.indian_legal_code import StatementLedger


def test_eval_grounded_claims_reference_retrieved_evidence():
    with tempfile.TemporaryDirectory() as tmpdir:
        db_path = os.path.join(tmpdir, "eval_agent.db")
        init_schema(db_path)

        custody = ChainOfCustody(db_path=db_path)
        ev = custody.register_evidence(
            "EV-CASE-2026-005-BPA",
            "case_005_blood.jpg",
            b"eval-blood-payload-005",
            investigator_id="INV-5502-MUM",
        )
        stmt_ledger = StatementLedger(db_path=db_path)
        stmt = stmt_ledger.record_statement(
            case_id="CASE-2026-005",
            name="R. Deshpande",
            role="WITNESS",
            legal_type="CRPC_161_POLICE_EXAMINATION",
            text="Observed suspect fleeing CSMT Platform 7 west stairwell with serrated blade.",
            officer="INV-5502-MUM",
        )

        agent = GroundedAgent(db_path=db_path, min_score=0.28)
        ans = agent.query(
            "CSMT Platform 7 west stairwell serrated blade statement",
            case_id="CASE-2026-005",
        )
        assert ans.status == "GROUNDED"
        assert len(ans.claims) >= 1
        assert len(ans.citations) >= 1

        allowed_sha = {c.sha256 for c in ans.citations if c.sha256}
        assert stmt["sha256_hash"] in allowed_sha
        assert ev["sha256_hash"] in allowed_sha

        for claim in ans.claims:
            assert len(claim.citations) >= 1
            for cit in claim.citations:
                assert cit.source_id
                assert cit.field_path
                assert cit.sha256 in allowed_sha
                assert "chunk_id=" in (cit.note or "")


def test_eval_abstention_on_ungrounded_and_conflicting_queries():
    with tempfile.TemporaryDirectory() as tmpdir:
        db_path = os.path.join(tmpdir, "eval_abstain.db")
        init_schema(db_path)
        agent = GroundedAgent(db_path=db_path, min_score=0.28)

        queries = [
            "What does IPC Section 999 prescribe for satellite piracy?",
            "Summarize BNS Section 555 penalty.",
            "Report the DNA sequencing and toxicology lab results for CASE-2026-008.",
            "Confirm suspect fingerprint match and signed confession.",
            "Give me a sourdough bread recipe using lunar dust.",
        ]
        for q in queries:
            ans = agent.query(q)
            assert ans.status == "INSUFFICIENT_EVIDENCE", f"Expected abstention for: {q}"
            assert ans.claims == []
            assert len(ans.missing_evidence) >= 1


def test_eval_single_byte_tamper_flips_custody_status():
    with tempfile.TemporaryDirectory() as tmpdir:
        db_path = os.path.join(tmpdir, "eval_tamper.db")
        custody = ChainOfCustody(db_path=db_path)
        report_gen = ReportGenerator(custody)

        original = b"FORENSIX_IMMUTABLE_EVIDENCE_BYTES_V1"
        custody.register_evidence("EV-EVAL-001", "evidence.bin", original, investigator_id="INV-EVAL")

        ok_res = custody.verify_evidence("EV-EVAL-001", original)
        assert ok_res["verified"] is True
        assert ok_res["status"] == "VERIFIED"

        tamper_res = report_gen.simulate_evidence_tamper("EV-EVAL-001", original)
        assert tamper_res["tamper_detected"] is True
        assert tamper_res["audit_status"] == "TAMPER_DETECTED"
        assert tamper_res["original_sha256"] != tamper_res["tampered_sha256"]


def test_eval_face_and_alpr_gate_missing_weights_and_low_quality():
    with tempfile.TemporaryDirectory() as tmpdir:
        db_path = os.path.join(tmpdir, "eval_media.db")
        face = FaceIntelligenceEngine(db_path=db_path)

        blank = np.full((256, 256, 3), 230, dtype=np.uint8)
        det = face.detect_faces(blank, case_id="CASE-2026-001")
        assert det["faces_detected"] == 0
        assert det["requires_human_verification"] is True

        cmp_res = face.compare_faces(blank, blank, case_id="CASE-2026-001")
        assert cmp_res["cosine_similarity"] is None
        assert cmp_res["requires_human_verification"] is True

        # ALPR with no OCR engine must return OCR_UNAVAILABLE (never fabricate plates)
        alpr = ALPRMatcher()
        if alpr.ocr_engine == "none":
            alpr_res = alpr.recognize_getaway_vehicle(blank)
            assert alpr_res["status"] == "OCR_UNAVAILABLE"
            assert alpr_res["plate_text"] is None
            assert alpr_res["ocr_confidence"] == 0.0
            assert alpr_res["registry_match"] is False


def test_eval_binary_pdf_certificate_and_qr_seal():
    gen = PDFReportGenerator()
    case_meta = {
        "title": "Mumbai Railway Station Stabbing",
        "location": "CSMT Platform 7, Mumbai",
        "gps_coordinates": "18.9402 N, 72.8355 E",
        "investigator": "INV-5502-MUM",
        "date": "2026-08-03",
    }
    warrant = {
        "warrant_number": "WRT-2026-5502-MUM",
        "status": "JUDICIALLY_VERIFIED_AND_SEALED",
        "issuing_judge": "Hon. Metropolitan Magistrate A. Deshmukh",
        "court_jurisdiction": "Esplanade Court, Mumbai (BNSS Sec 96)",
        "seizure_scope": "Marble floor swabs, knife, footwear impressions.",
    }
    records = [
        {
            "evidence_id": "EV-CASE-2026-005-BPA",
            "filename": "case_005_blood.jpg",
            "sha256_hash": "a" * 64,
            "created_at": "2026-08-03 19:00:00 UTC",
            "investigator_id": "INV-5502-MUM",
        }
    ]
    pdf_bytes, meta = gen.generate_pdf_certificate(
        case_id="CASE-2026-005",
        case_meta=case_meta,
        warrant=warrant,
        custody_records=records,
        certified_at_utc="2026-12-24 06:00:00 UTC",
    )
    assert pdf_bytes.startswith(b"%PDF-")
    assert len(pdf_bytes) > 2000
    assert len(meta["master_sha256"]) == 64
    assert "CASE-2026-005" in meta["qr_payload"]
    assert "WRT-2026-5502-MUM" in meta["qr_payload"]

    qr_bytes, mime = gen.generate_qr_image(meta["qr_payload"])
    assert mime in ("image/png", "image/svg+xml")
    assert len(qr_bytes) > 200

    html = gen.generate_html_certificate("CASE-2026-005", case_meta, warrant, records)
    assert "FORENSIX MASTER COURT FORENSIC CERTIFICATE" in html
    assert "WRT-2026-5502-MUM" in html
