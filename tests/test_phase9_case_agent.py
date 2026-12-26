import os
import tempfile

import pytest
from pydantic import ValidationError

from app.ai.case_agent import CaseAgent
from app.core.custody import ChainOfCustody
from app.core.db import get_connection
from app.core.schemas import CaseAgentResult
from app.legal.indian_legal_code import StatementLedger


def test_case_agent_selective_planning_and_strict_schema():
    with tempfile.TemporaryDirectory() as tmpdir:
        agent = CaseAgent(db_path=os.path.join(tmpdir, "plan.db"))
        assert agent.plan("Check the shoe tread size") == ["footprint"]
        assert agent.plan("Verify custody hash and warrant") == ["custody"]
        assert agent.plan("What does IPC 302 say about murder?") == ["legal"]

        # extra="forbid" must reject unexpected keys
        with pytest.raises(ValidationError):
            CaseAgentResult(
                run_id="R1",
                case_id="CASE-2026-001",
                question="q",
                status="SUPPORTED",
                confidence_cap=0.8,
                created_at="2026-12-26 00:00:00 UTC",
                hallucinated_extra_field="forbidden",
            )


def test_case_agent_contradiction_detection_and_memory_diffs():
    with tempfile.TemporaryDirectory() as tmpdir:
        db = os.path.join(tmpdir, "contra.db")
        agent = CaseAgent(db_path=db)

        # Clean run on CASE-2026-001
        r1 = agent.investigate("CASE-2026-001", "Verify custody and warrant status")
        assert r1.status == "SUPPORTED"
        assert r1.contradictions == []
        assert r1.confidence_cap > 0.7

        # Add witness statement citing UK-8, then pass mismatched footprint estimate UK-11 + conflicting date
        stmts = StatementLedger(db_path=db)
        stmts.record_statement(
            case_id="CASE-2026-001",
            name="Guard R",
            role="WITNESS",
            legal_type="CRPC_161_POLICE_EXAMINATION",
            text="Suspect wore size UK-8 tactical boots.",
            officer="INV-8802-DEF",
        )
        r2 = agent.investigate(
            "CASE-2026-001",
            "Corroborate footprint shoe size and custody",
            case_state_overrides={"estimated_uk_shoe_size": 11.0, "observed_date": "2026-01-01"},
        )
        assert r2.status == "CONFLICTING_EVIDENCE"
        kinds = {c.kind for c in r2.contradictions}
        assert "shoe_size_mismatch" in kinds
        assert "timestamp_conflict" in kinds
        assert r2.confidence_cap <= 0.45

        # Tamper custody chain -> CRITICAL contradiction & cap <= 0.15
        cust = ChainOfCustody(db_path=db)
        cust.register_evidence("EV-1", "a.bin", b"orig")
        with get_connection(db) as conn:
            conn.execute("UPDATE custody_chain SET payload_sha256 = ? WHERE seq = 1", ("e" * 64,))

        r3 = agent.investigate("CASE-2026-001", "Check custody ledger integrity")
        assert r3.status == "CONFLICTING_EVIDENCE"
        assert any(c.kind == "tamper_detected" and c.severity == "CRITICAL" for c in r3.contradictions)
        assert r3.confidence_cap <= 0.15

        # Episodic memory persists across fresh CaseAgent instance with diffs
        reloaded = CaseAgent(db_path=db)
        runs = reloaded.list_runs("CASE-2026-001")
        assert len(runs) == 3
        assert runs[0]["run_id"] == r3.run_id
        assert runs[0]["diff_from_previous"] is not None
        assert runs[1]["diff_from_previous"]["status_changed"] is True


def test_case_agent_critic_rejects_fabricated_citations_and_abstains():
    with tempfile.TemporaryDirectory() as tmpdir:
        db = os.path.join(tmpdir, "critic.db")
        agent = CaseAgent(db_path=db, max_retries=2)

        def _fabricate(draft):
            draft["extra_bad_key"] = "should_be_stripped"
            draft["claims"] = [
                {
                    "claim": "Fabricated claim with fake source",
                    "value": "FAKE",
                    "status": "VERIFIED",
                    "citations": [
                        {
                            "source_id": "FABRICATED-999",
                            "sha256": "0" * 64,
                            "field_path": "nowhere",
                            "status": "VERIFIED",
                        }
                    ],
                }
            ]
            return draft

        res = agent.investigate(
            "CASE-2026-001",
            "Verify custody ledger",
            synthesizer_hook=_fabricate,
        )
        assert res.status == "INSUFFICIENT_EVIDENCE"
        assert res.claims == []
        assert res.confidence_cap == 0.0
        assert res.retries_used <= 2
        assert len(res.missing_evidence) >= 1
