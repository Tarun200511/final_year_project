import hashlib
import json
import os
import re
import time
import uuid
from typing import Any, Callable, Dict, List, Optional, Tuple

from pydantic import ValidationError

from app.ai.grounded_agent import GroundedAgent
from app.core.custody import ChainOfCustody
from app.core.db import DEFAULT_DB_PATH, get_connection, init_schema, run_with_sqlite_retry
from app.core.schemas import (
    AgentClaim,
    CaseAgentResult,
    ContradictionItem,
    EvidenceCitation,
)
from app.core.warrant import WarrantLedger
from app.data.cases.case_repository import CaseRepository
from app.legal.indian_legal_code import StatementLedger

TOOL_KEYWORDS: Dict[str, Tuple[str, ...]] = {
    "bpa": ("blood", "bpa", "spatter", "droplet", "origin", "arterial", "cast-off", "smear"),
    "footprint": ("shoe", "boot", "foot", "footprint", "tread", "lug", "size", "gait"),
    "face": ("face", "facial", "gallery", "blur", "consent", "landmark"),
    "alpr": ("plate", "alpr", "vehicle", "car", "ocr", "getaway"),
    "ballistics": ("ballistic", "bullet", "gun", "firearm", "casing", "9mm", "trajectory", "calibre"),
    "custody": ("custody", "hash", "sha", "tamper", "ledger", "chain", "warrant", "audit", "seal", "signature"),
    "legal": ("ipc", "bns", "crpc", "bnss", "fir", "section", "article", "law", "legal", "murder", "robbery", "statement", "witness"),
}

ALL_TOOLS = list(TOOL_KEYWORDS.keys())


def _sha256_json(obj: Any) -> str:
    return hashlib.sha256(json.dumps(obj, sort_keys=True, default=str).encode("utf-8")).hexdigest()


def _extract_uk_shoe_size(text: str) -> Optional[float]:
    m = re.search(r"\buk[\s-]*(\d{1,2}(?:\.\d)?)\b", text.lower())
    if m:
        return float(m.group(1))
    m2 = re.search(r"\bshoe\s+size\s+(\d{1,2}(?:\.\d)?)\b", text.lower())
    if m2:
        return float(m2.group(1))
    return None


class CaseAgent:
    """
    Bounded 4-step investigative agent over cross-pillar ForensiX state:
      1. Plan: select only relevant pillar tools.
      2. Execute & Corroborate: collect verified outputs and flag contradictions.
      3. Synthesize: emit strict CaseAgentResult (extra='forbid').
      4. Critic/Verify: validate every citation against allowed state; at most 2 repair retries, else abstain.
    Persists episodic memory in SQLite (agent_runs, agent_findings).
    """

    def __init__(
        self,
        db_path: str = DEFAULT_DB_PATH,
        max_retries: int = 2,
    ):
        self.db_path = os.path.abspath(db_path)
        self.max_retries = min(2, max(0, int(max_retries)))
        init_schema(self.db_path)
        self.case_repo = CaseRepository(db_path=self.db_path)
        self.warrant_ledger = WarrantLedger(db_path=self.db_path)
        self.custody = ChainOfCustody(db_path=self.db_path)
        self.statements = StatementLedger(db_path=self.db_path)
        self.grounded_agent = GroundedAgent(db_path=self.db_path)

    def plan(self, question: str) -> List[str]:
        q_low = (question or "").lower()
        selected = [tool for tool, kws in TOOL_KEYWORDS.items() if any(kw in q_low for kw in kws)]
        if not selected:
            # Broad summary / corroboration questions inspect core cross-pillar state
            if any(k in q_low for k in ("summary", "status", "overview", "contradict", "corroborate", "review", "all")):
                return ["custody", "legal", "bpa", "footprint"]
            return ["legal", "custody"]
        return selected

    def _corroborate(
        self,
        case_id: str,
        case_meta: Dict[str, Any],
        warrant: Optional[Dict[str, Any]],
        chain_audit: Dict[str, Any],
        stmts: List[Dict[str, Any]],
        overrides: Dict[str, Any],
    ) -> Tuple[List[ContradictionItem], List[str], float]:
        contradictions: List[ContradictionItem] = []
        missing: List[str] = []
        cap = 0.92

        # 1. Tamper-detected ledger or chain break
        if not chain_audit.get("valid", True) or overrides.get("custody_status") == "TAMPER_DETECTED":
            contradictions.append(
                ContradictionItem(
                    kind="tamper_detected",
                    severity="CRITICAL",
                    description=chain_audit.get("reason") or "Custody record reported TAMPER_DETECTED.",
                    source_ids=["custody_chain"],
                )
            )
            cap = min(cap, 0.15)

        # 2. Unverified / missing warrant
        if warrant is None:
            contradictions.append(
                ContradictionItem(
                    kind="missing_warrant",
                    severity="HIGH",
                    description=f"No judicial warrant registered for {case_id}.",
                    source_ids=[case_id],
                )
            )
            missing.append(f"warrant:{case_id}")
            cap = min(cap, 0.55)

        # 3. Incomplete evidence folder (Phase 10 cases 016..018)
        if case_meta.get("evidence_completeness") == "INCOMPLETE_EVIDENCE":
            miss_list = case_meta.get("missing_artifacts") or []
            missing.extend(miss_list)
            contradictions.append(
                ContradictionItem(
                    kind="incomplete_evidence",
                    severity="MEDIUM",
                    description=f"Case folder marked INCOMPLETE_EVIDENCE (missing: {', '.join(miss_list)}).",
                    source_ids=[case_id],
                )
            )
            cap = min(cap, 0.50)

        # 4. Shoe-size mismatch between witness statements/notes and measured/estimated override
        est_size = overrides.get("estimated_uk_shoe_size")
        if est_size is not None:
            for s in stmts:
                stmt_size = _extract_uk_shoe_size(s.get("statement_text", ""))
                if stmt_size is not None and abs(stmt_size - float(est_size)) >= 1.5:
                    contradictions.append(
                        ContradictionItem(
                            kind="shoe_size_mismatch",
                            severity="HIGH",
                            description=f"Statement {s['statement_id']} cites UK-{stmt_size} but footprint estimate is UK-{est_size}.",
                            source_ids=[s["statement_id"], f"FOOTPRINT-{case_id}"],
                        )
                    )
                    cap = min(cap, 0.45)

        # 5. Timestamp / date conflict between case date and override/statement date
        override_date = overrides.get("observed_date")
        case_date = case_meta.get("date")
        if override_date and case_date and override_date != case_date:
            contradictions.append(
                ContradictionItem(
                    kind="timestamp_conflict",
                    severity="MEDIUM",
                    description=f"Case metadata date ({case_date}) conflicts with observed artifact date ({override_date}).",
                    source_ids=[case_id, overrides.get("observed_source_id", "override_artifact")],
                )
            )
            cap = min(cap, 0.55)

        return contradictions, missing, round(cap, 2)

    def _critic_verify(
        self,
        raw_draft: Dict[str, Any],
        allowed_sources: Dict[str, Optional[str]],
    ) -> Tuple[Optional[CaseAgentResult], int, List[str]]:
        """Validate strict schema + citations against allowed case/ledger state with <=2 bounded repairs."""
        repair_notes: List[str] = []
        draft = dict(raw_draft)

        for attempt in range(self.max_retries + 1):
            # Step A: strict Pydantic validation (extra="forbid")
            try:
                model = CaseAgentResult.model_validate(draft)
            except ValidationError as exc:
                if attempt >= self.max_retries:
                    repair_notes.append(f"Schema validation failed after {attempt} retries: {exc.error_count()} errors.")
                    return None, attempt, repair_notes
                # Repair: strip unknown top-level keys
                allowed_fields = set(CaseAgentResult.model_fields.keys())
                draft = {k: v for k, v in draft.items() if k in allowed_fields}
                repair_notes.append(f"retry_{attempt + 1}:stripped_extra_fields")
                continue

            # Step B: validate every citation against authoritative allowed_sources
            valid_claims: List[AgentClaim] = []
            dropped = 0
            for cl in model.claims:
                good_cits: List[EvidenceCitation] = []
                for cit in cl.citations:
                    if cit.source_id not in allowed_sources:
                        dropped += 1
                        continue
                    expected_sha = allowed_sources[cit.source_id]
                    if cit.sha256 is not None and expected_sha is not None and cit.sha256 != expected_sha:
                        dropped += 1
                        continue
                    good_cits.append(cit)
                if good_cits:
                    valid_claims.append(cl.model_copy(update={"citations": good_cits}))
                else:
                    dropped += 1

            if dropped == 0:
                return model.model_copy(update={"retries_used": attempt}), attempt, repair_notes

            if attempt >= self.max_retries:
                repair_notes.append(f"Citation verification exhausted after {attempt} retries ({dropped} invalid).")
                return None, attempt, repair_notes

            # Repair: retain only verified claims; abstain if none survive
            draft["claims"] = [c.model_dump() for c in valid_claims]
            if not valid_claims:
                draft["status"] = "INSUFFICIENT_EVIDENCE"
                draft["confidence_cap"] = 0.0
                draft["missing_evidence"] = list(dict.fromkeys(
                    list(draft.get("missing_evidence", [])) + ["All draft claims failed citation verification."]
                ))
            repair_notes.append(f"retry_{attempt + 1}:dropped_{dropped}_unverified_citations")

        return None, self.max_retries, repair_notes

    def _persist_run(self, result: CaseAgentResult) -> None:
        def _write() -> None:
            with get_connection(self.db_path) as conn:
                cursor = conn.cursor()
                cursor.execute(
                    """
                    INSERT INTO agent_runs (
                        run_id, case_id, question, planned_tools_json, status,
                        confidence_cap, retries_used, contradictions_json,
                        result_json, created_at
                    ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
                    """,
                    (
                        result.run_id,
                        result.case_id,
                        result.question,
                        json.dumps(result.planned_tools),
                        result.status,
                        result.confidence_cap,
                        result.retries_used,
                        json.dumps([c.model_dump() for c in result.contradictions]),
                        result.model_dump_json(),
                        result.created_at,
                    ),
                )
                for cl in result.claims:
                    cursor.execute(
                        """
                        INSERT INTO agent_findings (
                            run_id, case_id, claim, status, citations_json, created_at
                        ) VALUES (?, ?, ?, ?, ?, ?)
                        """,
                        (
                            result.run_id,
                            result.case_id,
                            cl.claim,
                            cl.status,
                            json.dumps([c.model_dump() for c in cl.citations]),
                            result.created_at,
                        ),
                    )

        run_with_sqlite_retry(_write)

    def investigate(
        self,
        case_id: str,
        question: str,
        top_k: int = 5,
        case_state_overrides: Optional[Dict[str, Any]] = None,
        synthesizer_hook: Optional[Callable[[Dict[str, Any]], Dict[str, Any]]] = None,
    ) -> CaseAgentResult:
        """Execute bounded 4-step investigative loop and persist episodic memory."""
        overrides = case_state_overrides or {}
        run_id = f"RUN-{uuid.uuid4().hex[:8].upper()}"
        created_at = time.strftime("%Y-%m-%d %H:%M:%S UTC", time.gmtime())
        trace: List[Dict[str, Any]] = []

        # Step 1: Plan
        planned_tools = self.plan(question)
        trace.append({"step": "plan", "planned_tools": planned_tools})

        # Step 2: Execute & Corroborate
        case_meta = self.case_repo.get_case(case_id)
        warrant = self.warrant_ledger.get_warrant(case_id)
        chain_audit = self.custody.verify_chain()
        stmts = self.statements.list_statements(case_id)

        allowed_sources: Dict[str, Optional[str]] = {}
        claims: List[AgentClaim] = []

        # Always register authoritative case/chain identifiers if checked
        if "custody" in planned_tools:
            chain_sha = chain_audit["chain_head_hash"]
            allowed_sources["custody_chain"] = chain_sha
            claims.append(
                AgentClaim(
                    claim=f"Custody chain status: {chain_audit['status']} ({chain_audit['total_entries']} entries).",
                    value=chain_audit["status"],
                    status="VERIFIED" if chain_audit["valid"] else "UNAVAILABLE",
                    citations=[
                        EvidenceCitation(
                            source_id="custody_chain",
                            sha256=chain_sha,
                            field_path="custody_chain.verify_chain",
                            status="VERIFIED" if chain_audit["valid"] else "UNAVAILABLE",
                        )
                    ],
                )
            )
            if warrant is not None:
                w_sha = _sha256_json(warrant)
                allowed_sources[warrant["warrant_number"]] = w_sha
                claims.append(
                    AgentClaim(
                        claim=f"Judicial warrant {warrant['warrant_number']} verified under {warrant['court_jurisdiction']}.",
                        value=warrant["warrant_number"],
                        status="VERIFIED",
                        citations=[
                            EvidenceCitation(
                                source_id=warrant["warrant_number"],
                                sha256=w_sha,
                                field_path="warrants",
                                status="VERIFIED",
                            )
                        ],
                    )
                )

        if "footprint" in planned_tools:
            fp_src = f"FOOTPRINT-{case_id}"
            if case_meta.get("sample_foot_image") is None:
                allowed_sources[fp_src] = None
            else:
                fp_sha = _sha256_json({"case_id": case_id, "img": case_meta["sample_foot_image"]})
                allowed_sources[fp_src] = fp_sha
                est_sz = overrides.get("estimated_uk_shoe_size")
                claims.append(
                    AgentClaim(
                        claim=(
                            f"Footwear artifact '{case_meta['sample_foot_image']}' linked to {case_id}"
                            + (f" (estimated UK-{est_sz})." if est_sz is not None else ".")
                        ),
                        value=est_sz if est_sz is not None else case_meta["sample_foot_image"],
                        status="VERIFIED",
                        citations=[
                            EvidenceCitation(
                                source_id=fp_src,
                                sha256=fp_sha,
                                field_path="case_metadata.sample_foot_image",
                                status="VERIFIED",
                            )
                        ],
                    )
                )

        if "bpa" in planned_tools and case_meta.get("sample_blood_image"):
            bpa_src = f"BPA-{case_id}"
            bpa_sha = _sha256_json({"case_id": case_id, "img": case_meta["sample_blood_image"]})
            allowed_sources[bpa_src] = bpa_sha
            claims.append(
                AgentClaim(
                    claim=f"BPA spatter artifact '{case_meta['sample_blood_image']}' on {case_meta.get('surface_type')}.",
                    value=case_meta["sample_blood_image"],
                    status="VERIFIED",
                    citations=[
                        EvidenceCitation(
                            source_id=bpa_src,
                            sha256=bpa_sha,
                            field_path="case_metadata.sample_blood_image",
                            status="VERIFIED",
                        )
                    ],
                )
            )

        if "legal" in planned_tools:
            rag_ans = self.grounded_agent.query(query=question, case_id=case_id, top_k=top_k)
            if rag_ans.status == "GROUNDED":
                for cl in rag_ans.claims:
                    for cit in cl.citations:
                        allowed_sources[cit.source_id] = cit.sha256
                    claims.append(
                        AgentClaim(
                            claim=cl.claim,
                            value=cl.value,
                            status=cl.status,
                            citations=cl.citations,
                        )
                    )

        contradictions, missing, confidence_cap = self._corroborate(
            case_id=case_id,
            case_meta=case_meta,
            warrant=warrant,
            chain_audit=chain_audit,
            stmts=stmts,
            overrides=overrides,
        )
        for s in stmts:
            allowed_sources[s["statement_id"]] = s["sha256_hash"]

        trace.append({
            "step": "execute_and_corroborate",
            "claims_collected": len(claims),
            "contradictions_found": len(contradictions),
            "confidence_cap": confidence_cap,
        })

        # Step 3: Synthesize strict draft
        has_major_conflict = any(c.severity in ("HIGH", "CRITICAL") for c in contradictions) or any(
            c.kind == "timestamp_conflict" for c in contradictions
        )
        if has_major_conflict:
            status = "CONFLICTING_EVIDENCE"
        elif not claims or (case_meta.get("evidence_completeness") == "INCOMPLETE_EVIDENCE" and not claims):
            status = "INSUFFICIENT_EVIDENCE"
            confidence_cap = 0.0
        else:
            status = "SUPPORTED"

        draft: Dict[str, Any] = {
            "run_id": run_id,
            "case_id": case_id,
            "question": question,
            "status": status,
            "confidence_cap": confidence_cap,
            "planned_tools": planned_tools,
            "trace": trace,
            "claims": [c.model_dump() for c in claims],
            "contradictions": [c.model_dump() for c in contradictions],
            "missing_evidence": missing,
            "retries_used": 0,
            "created_at": created_at,
        }
        if synthesizer_hook is not None:
            draft = synthesizer_hook(draft)

        # Step 4: Critic / Verify (bounded <= 2 retries)
        verified, retries_used, repair_notes = self._critic_verify(draft, allowed_sources)
        trace.append({
            "step": "critic_verify",
            "retries_used": retries_used,
            "repair_notes": repair_notes,
            "accepted": verified is not None,
        })

        if verified is None:
            result = CaseAgentResult(
                run_id=run_id,
                case_id=case_id,
                question=question,
                status="INSUFFICIENT_EVIDENCE",
                confidence_cap=0.0,
                planned_tools=planned_tools,
                trace=trace,
                claims=[],
                contradictions=contradictions,
                missing_evidence=list(dict.fromkeys(missing + repair_notes)),
                retries_used=retries_used,
                created_at=created_at,
            )
        else:
            result = verified.model_copy(update={"trace": trace, "retries_used": retries_used})

        self._persist_run(result)
        return result

    def list_runs(self, case_id: str) -> List[Dict[str, Any]]:
        """List persisted episodic agent runs for case_id with simple diff vs previous run."""
        with get_connection(self.db_path) as conn:
            cursor = conn.cursor()
            cursor.execute(
                """
                SELECT run_id, case_id, question, planned_tools_json, status,
                       confidence_cap, retries_used, contradictions_json,
                       result_json, created_at
                FROM agent_runs
                WHERE case_id = ?
                ORDER BY rowid ASC
                """,
                (case_id,),
            )
            rows = cursor.fetchall()

        out: List[Dict[str, Any]] = []
        prev: Optional[Dict[str, Any]] = None
        for r in rows:
            item = {
                "run_id": r["run_id"],
                "case_id": r["case_id"],
                "question": r["question"],
                "planned_tools": json.loads(r["planned_tools_json"]),
                "status": r["status"],
                "confidence_cap": r["confidence_cap"],
                "retries_used": r["retries_used"],
                "contradictions": json.loads(r["contradictions_json"]),
                "created_at": r["created_at"],
                "diff_from_previous": (
                    {
                        "status_changed": prev["status"] != r["status"],
                        "confidence_delta": round(r["confidence_cap"] - prev["confidence_cap"], 3),
                        "contradiction_delta": len(json.loads(r["contradictions_json"])) - len(prev["contradictions"]),
                    }
                    if prev is not None
                    else None
                ),
            }
            out.append(item)
            prev = item
        out.reverse()
        return out
