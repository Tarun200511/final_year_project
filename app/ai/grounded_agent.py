import json
import os
import re
import urllib.request
from typing import Any, Dict, List, Optional, Tuple

from app.core.db import DEFAULT_DB_PATH, get_connection
from app.core.schemas import EvidenceCitation, GroundedAnswer, GroundedClaim
from app.legal.rag_index import HybridRAGIndex

UNINDEXED_FORENSIC_TERMS = (
    "dna",
    "toxicology",
    "fingerprint",
    "polygraph",
    "autopsy report",
    "mobile cdr",
    "call detail record",
    "confession",
)


def extract_requested_statutes(query: str) -> List[str]:
    """Extract explicit section/article references (e.g., 'IPC 999', 'BNS 103', 'Article 370')."""
    refs: List[str] = []
    patterns = [
        r"\b(?:ipc|bns|crpc|bnss)\s*(?:sec(?:tion)?\.?\s*)?(\d{1,3}[a-z]?)\b",
        r"\bsection\s+(\d{1,3}[a-z]?)\b",
        r"\barticle\s+(\d{1,3}(?:\(\d+\))?)\b",
    ]
    for pat in patterns:
        for m in re.finditer(pat, query.lower()):
            refs.append(m.group(0).strip())
    return refs


def _missing_statute_refs(query: str, chunks: List[Dict[str, Any]]) -> List[str]:
    req_refs = extract_requested_statutes(query)
    if not req_refs:
        return []
    combined = " ".join(f"{c['title']} {c['snippet']} {c['source_id']}" for c in chunks).lower()
    missing: List[str] = []
    for ref in req_refs:
        num_match = re.search(r"(\d{1,3}[a-z]?(?:\(\d+\))?)", ref)
        if not num_match:
            continue
        num = num_match.group(1)
        if not re.search(r"\b" + re.escape(num) + r"\b", combined):
            missing.append(f"Unindexed statute/article reference: {ref}")
    return missing


def _missing_forensic_facts(query: str, chunks: List[Dict[str, Any]]) -> List[str]:
    q_lower = query.lower()
    combined = " ".join(f"{c['title']} {c['snippet']}" for c in chunks).lower()
    missing: List[str] = []
    for term in UNINDEXED_FORENSIC_TERMS:
        if term in q_lower and term not in combined:
            missing.append(f"No verified record found for '{term}'")
    return missing


class GroundedAgent:
    """
    Two-stage grounded forensic & legal assistant:
      (a) Hybrid retrieve from SQLite RAG index + custody ledger records.
      (b) Synthesize strictly cited GroundedAnswer (optional OpenAI-compatible HTTP LLM
          with validated citation binding, falling back cleanly to deterministic extraction).
    """

    def __init__(
        self,
        db_path: str = DEFAULT_DB_PATH,
        min_score: float = 0.35,
        llm_base_url: Optional[str] = None,
        llm_api_key: Optional[str] = None,
        llm_model: Optional[str] = None,
        auto_refresh: bool = True,
    ):
        self.db_path = os.path.abspath(db_path)
        self.min_score = min_score
        self.auto_refresh = auto_refresh
        self.index = HybridRAGIndex(db_path=self.db_path)
        self.llm_base_url = llm_base_url or os.getenv("FORENSIX_LLM_BASE_URL") or os.getenv("OPENAI_BASE_URL")
        self.llm_api_key = llm_api_key or os.getenv("FORENSIX_LLM_API_KEY") or os.getenv("OPENAI_API_KEY")
        self.llm_model = llm_model or os.getenv("FORENSIX_LLM_MODEL") or "gpt-4o-mini"

    def _fetch_custody_records(self, case_id: Optional[str]) -> List[Dict[str, Any]]:
        with get_connection(self.db_path) as conn:
            cursor = conn.cursor()
            if case_id:
                cursor.execute(
                    """
                    SELECT evidence_id, filename, sha256_hash, created_at
                    FROM custody_ledger
                    WHERE evidence_id LIKE ?
                    ORDER BY id DESC LIMIT 10
                    """,
                    (f"%{case_id}%",),
                )
            else:
                cursor.execute(
                    """
                    SELECT evidence_id, filename, sha256_hash, created_at
                    FROM custody_ledger
                    ORDER BY id DESC LIMIT 5
                    """
                )
            return [dict(r) for r in cursor.fetchall()]

    def _try_llm_synthesis(
        self,
        query: str,
        chunks: List[Dict[str, Any]],
        custody_rows: List[Dict[str, Any]],
    ) -> Optional[GroundedAnswer]:
        if not self.llm_base_url:
            return None

        allowed_ids = {c["chunk_id"] for c in chunks}
        allowed_hashes = {c["sha256"] for c in chunks if c.get("sha256")}
        allowed_hashes.update({r["sha256_hash"] for r in custody_rows if r.get("sha256_hash")})

        context_lines = [
            f"[{c['chunk_id']}] source={c['source_id']} sha256={c['sha256']} path={c['field_path']}: {c['snippet']}"
            for c in chunks
        ]
        prompt = (
            "Answer ONLY using the verified context chunks below. Return strict JSON with keys: "
            '{"answer": str, "claims": [{"claim": str, "chunk_id": str, "sha256": str}]}. '
            "If evidence is insufficient, set answer to INSUFFICIENT_EVIDENCE and claims to [].\n\n"
            "CONTEXT:\n" + "\n".join(context_lines) + f"\n\nQUESTION: {query}"
        )

        url = self.llm_base_url.rstrip("/") + "/chat/completions"
        headers = {"Content-Type": "application/json"}
        if self.llm_api_key:
            headers["Authorization"] = f"Bearer {self.llm_api_key}"

        body = json.dumps({
            "model": self.llm_model,
            "temperature": 0.0,
            "response_format": {"type": "json_object"},
            "messages": [{"role": "user", "content": prompt}],
        }).encode("utf-8")

        try:
            req = urllib.request.Request(url, data=body, headers=headers, method="POST")
            with urllib.request.urlopen(req, timeout=15) as resp:
                payload = json.loads(resp.read().decode("utf-8"))
            raw_content = payload["choices"][0]["message"]["content"]
            parsed = json.loads(raw_content)
        except Exception:
            return None

        raw_claims = parsed.get("claims") or []
        if not raw_claims:
            return None

        chunk_map = {c["chunk_id"]: c for c in chunks}
        verified_claims: List[GroundedClaim] = []
        citations: List[EvidenceCitation] = []
        seen_keys = set()

        for rc in raw_claims:
            cid = rc.get("chunk_id")
            rsha = rc.get("sha256")
            if cid not in allowed_ids and rsha not in allowed_hashes:
                # Reject ungrounded LLM claim -> fall back to deterministic extractive mode
                return None
            ch = chunk_map.get(cid)
            if ch is None:
                ch = next((c for c in chunks if c["sha256"] == rsha), None)
            if ch is None:
                return None
            cit = EvidenceCitation(
                source_id=ch["source_id"],
                sha256=ch["sha256"],
                field_path=ch["field_path"],
                status="VERIFIED",
                note=f"chunk_id={ch['chunk_id']}",
            )
            verified_claims.append(
                GroundedClaim(
                    claim=str(rc.get("claim", "")).strip(),
                    value=ch["source_id"],
                    status="VERIFIED",
                    citations=[cit],
                )
            )
            key = (cit.source_id, cit.field_path)
            if key not in seen_keys:
                citations.append(cit)
                seen_keys.add(key)

        return GroundedAnswer(
            status="GROUNDED",
            answer=str(parsed.get("answer", "")).strip(),
            claims=verified_claims,
            citations=citations,
            missing_evidence=[],
            provider_mode="llm",
            retrieval_count=len(chunks),
            top_score=chunks[0]["score"],
        )

    def _extractive_synthesis(
        self,
        chunks: List[Dict[str, Any]],
        custody_rows: List[Dict[str, Any]],
    ) -> Tuple[str, List[GroundedClaim], List[EvidenceCitation]]:
        claims: List[GroundedClaim] = []
        citations: List[EvidenceCitation] = []
        seen_keys = set()

        for ch in chunks[:3]:
            cit = EvidenceCitation(
                source_id=ch["source_id"],
                sha256=ch["sha256"],
                field_path=ch["field_path"],
                status="VERIFIED",
                note=f"chunk_id={ch['chunk_id']}; score={ch['score']}",
            )
            claims.append(
                GroundedClaim(
                    claim=f"{ch['title']}: {ch['snippet']}",
                    value=ch["source_id"],
                    status="VERIFIED",
                    citations=[cit],
                )
            )
            key = (cit.source_id, cit.field_path)
            if key not in seen_keys:
                citations.append(cit)
                seen_keys.add(key)

        for row in custody_rows[:2]:
            cit = EvidenceCitation(
                source_id=row["evidence_id"],
                sha256=row["sha256_hash"],
                field_path="custody_ledger",
                status="VERIFIED",
                note=f"filename={row['filename']}",
            )
            key = (cit.source_id, cit.field_path)
            if key not in seen_keys:
                citations.append(cit)
                seen_keys.add(key)

        answer_parts = [f"[{c['chunk_id']}] {c['title']} — {c['snippet']}" for c in chunks[:3]]
        answer = " | ".join(answer_parts)
        return answer, claims, citations

    def query(
        self,
        query: str,
        case_id: Optional[str] = None,
        top_k: int = 5,
    ) -> GroundedAnswer:
        """Execute Stage (a) retrieval + Stage (b) grounded synthesis with abstention."""
        if self.auto_refresh:
            self.index.refresh()

        chunks = self.index.search(query=query, top_k=top_k, case_id=case_id)
        custody_rows = self._fetch_custody_records(case_id)

        top_score = chunks[0]["score"] if chunks else 0.0
        missing: List[str] = []

        if not chunks or top_score < self.min_score:
            missing.append(
                f"Retrieval confidence below threshold ({top_score:.3f} < {self.min_score:.2f}) for query."
            )
        missing.extend(_missing_statute_refs(query, chunks))
        missing.extend(_missing_forensic_facts(query, chunks))

        if missing:
            return GroundedAnswer(
                status="INSUFFICIENT_EVIDENCE",
                answer="Insufficient verified evidence in the indexed legal library and case ledger to answer this query.",
                claims=[],
                citations=[],
                missing_evidence=missing,
                provider_mode="extractive",
                retrieval_count=len(chunks),
                top_score=top_score,
            )

        # Optional LLM path with strict citation verification and deterministic fallback
        llm_answer = self._try_llm_synthesis(query, chunks, custody_rows)
        if llm_answer is not None:
            return llm_answer

        answer_text, claims, citations = self._extractive_synthesis(chunks, custody_rows)
        return GroundedAnswer(
            status="GROUNDED",
            answer=answer_text,
            claims=claims,
            citations=citations,
            missing_evidence=[],
            provider_mode="extractive",
            retrieval_count=len(chunks),
            top_score=top_score,
        )
