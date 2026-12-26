import json
import os
import shutil
import subprocess
import sys
import tempfile

import pytest
from pydantic import ValidationError

from app.ai.grounded_agent import GroundedAgent
from app.core.custody import ChainOfCustody
from app.core.db import init_schema
from app.core.schemas import EvidenceCitation, GroundedAnswer
from app.data.cases.case_repository import CaseRepository
from app.legal.indian_legal_code import StatementLedger
from app.legal.rag_index import HybridRAGIndex
from scripts.verify_manifest import verify_manifest

REPO_ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))


def test_workspace_manifest_verifies_cleanly():
    report = verify_manifest()
    assert report["status"] == "VERIFIED"
    assert report["total_entries"] >= 34
    assert report["verified_count"] == report["total_entries"]
    assert report["missing"] == []
    assert report["mismatched"] == []

    # Verify CLI exits 0 on valid manifest
    proc = subprocess.run(
        [sys.executable, os.path.join(REPO_ROOT, "scripts", "verify_manifest.py")],
        capture_output=True,
        text=True,
    )
    assert proc.returncode == 0
    assert "VERIFIED" in proc.stdout


def test_manifest_cli_fails_on_missing_or_tampered_file():
    with tempfile.TemporaryDirectory() as tmpdir:
        sample_file = os.path.join(tmpdir, "asset.bin")
        with open(sample_file, "wb") as f:
            f.write(b"ORIGINAL_FORENSIC_BYTES")

        from scripts.verify_manifest import compute_file_sha256

        manifest = {
            "manifest_version": "1.0.0",
            "entries": [
                {
                    "path": "asset.bin",
                    "sha256": compute_file_sha256(sample_file),
                    "size_bytes": os.path.getsize(sample_file),
                    "provenance": "unit_test",
                    "is_synthetic": True,
                },
                {
                    "path": "missing.bin",
                    "sha256": "0" * 64,
                    "size_bytes": 10,
                    "provenance": "unit_test",
                    "is_synthetic": True,
                },
            ],
        }
        manifest_path = os.path.join(tmpdir, "manifest.json")
        with open(manifest_path, "w", encoding="utf-8") as f:
            json.dump(manifest, f)

        # Tamper asset.bin
        with open(sample_file, "wb") as f:
            f.write(b"TAMPERED_FORENSIC_BYTES")

        proc = subprocess.run(
            [
                sys.executable,
                os.path.join(REPO_ROOT, "scripts", "verify_manifest.py"),
                "--manifest",
                manifest_path,
                "--root",
                tmpdir,
                "--json",
            ],
            capture_output=True,
            text=True,
        )
        assert proc.returncode != 0
        payload = json.loads(proc.stdout)
        assert payload["status"] == "FAILED"
        assert "missing.bin" in payload["missing"]
        assert any(m["path"] == "asset.bin" for m in payload["mismatched"])


def test_hybrid_rag_retrieval_ipc_bns_and_statements():
    with tempfile.TemporaryDirectory() as tmpdir:
        db_path = os.path.join(tmpdir, "rag_test.db")
        init_schema(db_path)

        stmt_ledger = StatementLedger(db_path=db_path)
        stmt = stmt_ledger.record_statement(
            case_id="CASE-2026-005",
            name="Priya Kulkarni",
            role="PLATFORM_WITNESS",
            legal_type="CRPC_161_POLICE_EXAMINATION",
            text="Suspect discarded a carbon-steel kitchen knife near the CSMT dustbin wearing Nike sneakers.",
            officer="INV-5502-MUM",
        )

        case_repo = CaseRepository(db_path=db_path)
        case_repo.add_note(
            "CASE-2026-005",
            "Forensic team logged cast-off marble spatter radius 140 cm.",
            author="INV-5502-MUM",
        )

        index = HybridRAGIndex(db_path=db_path)
        total = index.refresh()
        assert total > 15

        # IPC / BNS retrieval
        hits_legal = index.search("IPC 302 murder punishment BNS 103", top_k=3)
        assert len(hits_legal) > 0
        assert "302" in hits_legal[0]["source_id"]
        assert hits_legal[0]["sha256"]
        assert hits_legal[0]["field_path"]
        assert hits_legal[0]["snippet"]
        assert hits_legal[0]["score"] > 0.3

        # Persisted witness statement retrieval
        hits_stmt = index.search("carbon-steel kitchen knife CSMT dustbin", top_k=3, case_id="CASE-2026-005")
        assert any(h["source_id"] == stmt["statement_id"] for h in hits_stmt)
        matched = next(h for h in hits_stmt if h["source_id"] == stmt["statement_id"])
        assert matched["sha256"] == stmt["sha256_hash"]

        # Persisted case note retrieval
        hits_note = index.search("marble spatter radius 140", top_k=3, case_id="CASE-2026-005")
        assert any(h["source_type"] == "case_note" and h["case_id"] == "CASE-2026-005" for h in hits_note)

        # Automatic LIKE/token fallback path works equivalently
        hits_like = index.search("Article 22(2) magistrate 24 hours", top_k=3, force_like_fallback=True)
        assert len(hits_like) > 0
        assert hits_like[0]["retrieval_mode"] == "like_rrf_hybrid"
        assert "22(2)" in hits_like[0]["source_id"]


def test_grounded_agent_extractive_citations_and_abstention():
    with tempfile.TemporaryDirectory() as tmpdir:
        db_path = os.path.join(tmpdir, "agent_test.db")
        init_schema(db_path)

        custody = ChainOfCustody(db_path=db_path)
        ev = custody.register_evidence("EV-CASE-2026-001-BPA", "case_001_blood.jpg", b"blood-bytes")

        agent = GroundedAgent(db_path=db_path, min_score=0.28)

        # 1. Grounded legal query -> valid citations & extractive mode
        ans_ok = agent.query("What is the punishment for murder under IPC 302 BNS 103?", case_id="CASE-2026-001")
        assert isinstance(ans_ok, GroundedAnswer)
        assert ans_ok.status == "GROUNDED"
        assert ans_ok.provider_mode == "extractive"
        assert len(ans_ok.claims) >= 1
        assert len(ans_ok.citations) >= 1
        assert all(c.sha256 for c in ans_ok.citations)
        assert any(c.source_id == "EV-CASE-2026-001-BPA" and c.sha256 == ev["sha256_hash"] for c in ans_ok.citations)
        for cl in ans_ok.claims:
            assert len(cl.citations) >= 1
            assert "chunk_id=" in (cl.citations[0].note or "")

        # 2. Unindexed statutory section -> strict abstention
        ans_missing_sec = agent.query("What does IPC Section 999 say about orbital theft?")
        assert ans_missing_sec.status == "INSUFFICIENT_EVIDENCE"
        assert ans_missing_sec.claims == []
        assert any("999" in m for m in ans_missing_sec.missing_evidence)

        # 3. Ungrounded forensic claim (DNA / toxicology not in index) -> abstention
        ans_dna = agent.query("What were the DNA toxicology results for CASE-2026-001?", case_id="CASE-2026-001")
        assert ans_dna.status == "INSUFFICIENT_EVIDENCE"
        assert len(ans_dna.missing_evidence) > 0

        # 4. Completely off-topic / contradictory query -> abstention
        ans_gib = agent.query("How do I bake a chocolate sourdough pancake on Mars?")
        assert ans_gib.status == "INSUFFICIENT_EVIDENCE"
        assert ans_gib.claims == []


def test_grounded_answer_schema_validation():
    with pytest.raises(ValidationError):
        GroundedAnswer(status="HALLUCINATED", answer="nope")

    valid = GroundedAnswer(
        status="INSUFFICIENT_EVIDENCE",
        answer="Not enough evidence.",
        missing_evidence=["Unindexed section"],
    )
    assert valid.provider_mode == "extractive"


def test_phase2_api_endpoints_contract():
    try:
        from fastapi.testclient import TestClient
        from app.main import app
    except Exception as exc:
        pytest.skip(f"FastAPI app import blocked by environment dependency: {exc}")

    client = TestClient(app)
    m_res = client.get("/api/v1/manifest/verify")
    assert m_res.status_code == 200
    assert m_res.json()["status"] == "VERIFIED"

    a_res = client.post(
        "/api/v1/agent/query",
        json={"query": "What is IPC 302 murder punishment?", "case_id": "CASE-2026-001"},
    )
    assert a_res.status_code == 200
    payload = a_res.json()
    assert payload["status"] == "GROUNDED"
    assert len(payload["citations"]) >= 1
