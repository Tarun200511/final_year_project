import hashlib
import json
import os
import re
import sqlite3
from typing import Any, Dict, List, Optional

import numpy as np

from app.core.db import DEFAULT_DB_PATH, get_connection, init_schema
from app.legal.indian_legal_code import IndianLegalCodeRepository

STOPWORDS = {
    "a", "an", "the", "is", "are", "was", "were", "be", "been", "being",
    "of", "in", "on", "at", "to", "for", "with", "by", "from", "as", "and",
    "or", "but", "not", "what", "which", "who", "whom", "when", "where",
    "why", "how", "does", "do", "did", "can", "could", "should", "would",
    "say", "tell", "me", "about", "this", "that", "these", "those", "it",
    "its", "their", "any", "under", "please", "give", "show", "explain",
}

PROCEDURAL_ENTRIES: List[Dict[str, str]] = [
    {
        "source_id": "PROC-CRPC41-BNSS35",
        "title": "CrPC Section 41 / BNSS Section 35 — Arrest Without Warrant",
        "content": (
            "CrPC Section 41 (BNSS Section 35) empowers a police officer to arrest without warrant "
            "for cognizable and non-bailable offenses subject to statutory safeguards and reasons recorded in writing."
        ),
        "field_path": "procedural_reference.crpc_41_bnss_35",
    },
    {
        "source_id": "PROC-CRPC41A-BNSS35_3",
        "title": "CrPC Section 41A / BNSS Section 35(3) — Notice of Appearance",
        "content": (
            "CrPC Section 41A (BNSS Section 35(3)) requires issuing a mandatory Notice of Appearance "
            "before arrest in bailable or less severe offenses where immediate arrest is not warranted."
        ),
        "field_path": "procedural_reference.crpc_41a_bnss_35_3",
    },
    {
        "source_id": "PROC-CRPC154-BNSS173",
        "title": "CrPC Section 154 / BNSS Section 173 — First Information Report (FIR Form 1)",
        "content": (
            "CrPC Section 154 (BNSS Section 173) governs registration of a First Information Report (FIR Form 1) "
            "relating to commission of a cognizable offense, including electronic filing under BNSS."
        ),
        "field_path": "procedural_reference.crpc_154_bnss_173",
    },
    {
        "source_id": "PROC-CRPC161-BNSS180",
        "title": "CrPC Section 161 / BNSS Section 180 — Examination of Witnesses by Police",
        "content": (
            "CrPC Section 161 (BNSS Section 180) governs recording of witness, victim, and eye-witness "
            "examination statements by the investigating police officer, sealed with SHA-256 integrity hashes in ForensiX."
        ),
        "field_path": "procedural_reference.crpc_161_bnss_180",
    },
    {
        "source_id": "PROC-CRPC164-BNSS183",
        "title": "CrPC Section 164 / BNSS Section 183 — Recording of Confessions and Statements by Magistrate",
        "content": (
            "CrPC Section 164 (BNSS Section 183) governs judicial recording of witness statements and "
            "voluntary statements before a Magistrate during investigation."
        ),
        "field_path": "procedural_reference.crpc_164_bnss_183",
    },
    {
        "source_id": "PROC-CRPC93-BNSS96",
        "title": "CrPC Section 93 / BNSS Section 96 — Judicial Search Warrant",
        "content": (
            "CrPC Section 93 (BNSS Section 96) authorizes a Court to issue a search warrant when necessary "
            "for production of documents or physical evidence essential to an investigation or trial."
        ),
        "field_path": "procedural_reference.crpc_93_bnss_96",
    },
]


def extract_statute_numbers(query: str) -> List[str]:
    """Extract explicit IPC/BNS/CrPC/BNSS/Article identifiers for exact boosting."""
    hits: List[str] = []
    for pat in (
        r"\b(?:ipc|bns|crpc|bnss)\s*(?:sec(?:tion)?\.?\s*)?(\d{1,3}[a-z]?)\b",
        r"\bsection\s+(\d{1,3}[a-z]?)\b",
        r"\barticle\s+(\d{1,3}(?:\(\d+\))?)\b",
    ):
        for m in re.finditer(pat, query.lower()):
            hits.append(m.group(1))
    return hits


def tokenize(text: str) -> List[str]:
    """Extract lowercase alphanumeric tokens excluding common stopwords."""
    raw = re.findall(r"[a-z0-9]+", text.lower())
    return [t for t in raw if t not in STOPWORDS and len(t) > 1]


def hash_embed(text: str, dim: int = 128) -> np.ndarray:
    """Deterministic L2-normalized signed hash embedding (zero external model dependency)."""
    vec = np.zeros(dim, dtype=np.float32)
    tokens = tokenize(text)
    if not tokens:
        return vec

    features = list(tokens)
    for i in range(len(tokens) - 1):
        features.append(f"{tokens[i]}_{tokens[i + 1]}")

    for feat in features:
        digest = hashlib.blake2b(feat.encode("utf-8"), digest_size=8).digest()
        h = int.from_bytes(digest, "little")
        bucket = h % dim
        sign = 1.0 if ((h >> 32) & 1) == 0 else -1.0
        vec[bucket] += sign

    norm = float(np.linalg.norm(vec))
    if norm > 0.0:
        vec /= norm
    return vec


def sha256_text(text: str) -> str:
    return hashlib.sha256(text.encode("utf-8")).hexdigest()


def build_snippet(text: str, query_tokens: List[str], max_len: int = 240) -> str:
    """Extract a concise snippet centered on the first matching query token."""
    clean = " ".join(text.split())
    if len(clean) <= max_len:
        return clean
    lower = clean.lower()
    hit_pos = 0
    for tok in query_tokens:
        idx = lower.find(tok)
        if idx != -1:
            hit_pos = max(0, idx - 60)
            break
    snippet = clean[hit_pos:hit_pos + max_len]
    if hit_pos > 0:
        snippet = "..." + snippet
    if hit_pos + max_len < len(clean):
        snippet = snippet + "..."
    return snippet


class HybridRAGIndex:
    """
    SQLite-backed hybrid retriever combining FTS5 (with LIKE/token fallback)
    and normalized NumPy cosine similarity over deterministic hash embeddings.
    """

    def __init__(self, db_path: str = DEFAULT_DB_PATH, embed_dim: int = 128):
        self.db_path = os.path.abspath(db_path)
        self.embed_dim = embed_dim
        self.fts_enabled = False
        init_schema(self.db_path)
        self._init_rag_tables()

    def _init_rag_tables(self) -> None:
        with get_connection(self.db_path) as conn:
            cursor = conn.cursor()
            cursor.execute("""
                CREATE TABLE IF NOT EXISTS rag_chunks (
                    chunk_id TEXT PRIMARY KEY,
                    source_id TEXT NOT NULL,
                    source_type TEXT NOT NULL,
                    case_id TEXT,
                    sha256 TEXT NOT NULL,
                    field_path TEXT NOT NULL,
                    title TEXT NOT NULL,
                    content TEXT NOT NULL,
                    embedding_json TEXT NOT NULL
                )
            """)
            try:
                cursor.execute("""
                    CREATE VIRTUAL TABLE IF NOT EXISTS rag_chunks_fts
                    USING fts5(chunk_id UNINDEXED, title, content, source_id UNINDEXED)
                """)
                self.fts_enabled = True
            except sqlite3.OperationalError:
                self.fts_enabled = False

    def _collect_chunks(self) -> List[Dict[str, Any]]:
        legal_repo = IndianLegalCodeRepository(db_path=self.db_path)
        chunks: List[Dict[str, Any]] = []

        # 1. IPC / BNS / Special Acts sections
        for idx, sec in enumerate(legal_repo.sections_db):
            source_id = sec["ipc_section"]
            title = f"{sec['ipc_section']} / {sec['bns_section']} — {sec['title']}"
            content = (
                f"{sec['ipc_section']} ({sec['bns_section']}): {sec['title']}. "
                f"{sec['description']} Category: {sec['category']}. "
                f"Status: {sec['cognizable']}, {sec['bailable']}, {sec['compoundable']}. "
                f"Max punishment: {sec['max_punishment']}. Trial court: {sec['trial_court']}. "
                f"Keywords: {', '.join(sec.get('keywords', []))}."
            )
            chunks.append({
                "chunk_id": f"LEGAL-SEC-{idx + 1:03d}",
                "source_id": source_id,
                "source_type": "legal_section",
                "case_id": None,
                "sha256": sha256_text(json.dumps(sec, sort_keys=True)),
                "field_path": f"indian_legal_code.sections_db[{idx}]",
                "title": title,
                "content": content,
            })

        # 2. Constitution of India articles
        for idx, art in enumerate(legal_repo.constitution_db):
            title = f"Constitution of India {art['article']} — {art['title']}"
            content = f"{art['article']} ({art['title']}): {art['summary']}"
            chunks.append({
                "chunk_id": f"CONST-ART-{idx + 1:03d}",
                "source_id": art["article"],
                "source_type": "constitution_article",
                "case_id": None,
                "sha256": sha256_text(json.dumps(art, sort_keys=True)),
                "field_path": f"indian_legal_code.constitution_db[{idx}]",
                "title": title,
                "content": content,
            })

        # 3. CrPC / BNSS procedural reference entries
        for idx, proc in enumerate(PROCEDURAL_ENTRIES):
            chunks.append({
                "chunk_id": f"PROC-{idx + 1:03d}",
                "source_id": proc["source_id"],
                "source_type": "procedure",
                "case_id": None,
                "sha256": sha256_text(json.dumps(proc, sort_keys=True)),
                "field_path": proc["field_path"],
                "title": proc["title"],
                "content": proc["content"],
            })

        # 4. Persisted witness statements & case notes from SQLite
        with get_connection(self.db_path) as conn:
            cursor = conn.cursor()
            cursor.execute("""
                SELECT statement_id, case_id, deponent_name, deponent_role,
                       legal_type, statement_text, recording_officer, timestamp, sha256_hash
                FROM witness_statements
                ORDER BY id ASC
            """)
            for row in cursor.fetchall():
                stmt_id = row["statement_id"]
                title = f"Statement {stmt_id} ({row['case_id']}) — {row['deponent_name']} ({row['legal_type']})"
                content = (
                    f"Case {row['case_id']} statement {stmt_id} recorded under {row['legal_type']} "
                    f"from {row['deponent_name']} ({row['deponent_role']}) by {row['recording_officer']} "
                    f"at {row['timestamp']}: {row['statement_text']}"
                )
                chunks.append({
                    "chunk_id": f"STMT-{stmt_id}",
                    "source_id": stmt_id,
                    "source_type": "witness_statement",
                    "case_id": row["case_id"],
                    "sha256": row["sha256_hash"],
                    "field_path": f"witness_statements[{stmt_id}]",
                    "title": title,
                    "content": content,
                })

            cursor.execute("""
                SELECT note_id, case_id, timestamp, author, text
                FROM case_notes
                ORDER BY id ASC
            """)
            for row in cursor.fetchall():
                note_id = row["note_id"]
                case_id = row["case_id"]
                payload = json.dumps(dict(row), sort_keys=True)
                title = f"Case Note {case_id}/{note_id} by {row['author']}"
                content = f"Case {case_id} investigator note {note_id} ({row['timestamp']}, {row['author']}): {row['text']}"
                chunks.append({
                    "chunk_id": f"NOTE-{case_id}-{note_id}",
                    "source_id": f"{case_id}:{note_id}",
                    "source_type": "case_note",
                    "case_id": case_id,
                    "sha256": sha256_text(payload),
                    "field_path": f"case_notes[{case_id}][{note_id}]",
                    "title": title,
                    "content": content,
                })

        return chunks

    def refresh(self) -> int:
        """Rebuild the hybrid index idempotently from current legal fixtures and SQLite rows."""
        chunks = self._collect_chunks()
        with get_connection(self.db_path) as conn:
            cursor = conn.cursor()
            cursor.execute("DELETE FROM rag_chunks")
            if self.fts_enabled:
                cursor.execute("DELETE FROM rag_chunks_fts")

            for ch in chunks:
                emb = hash_embed(f"{ch['title']} {ch['content']}", dim=self.embed_dim)
                cursor.execute(
                    """
                    INSERT INTO rag_chunks (
                        chunk_id, source_id, source_type, case_id,
                        sha256, field_path, title, content, embedding_json
                    ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)
                    """,
                    (
                        ch["chunk_id"],
                        ch["source_id"],
                        ch["source_type"],
                        ch["case_id"],
                        ch["sha256"],
                        ch["field_path"],
                        ch["title"],
                        ch["content"],
                        json.dumps(emb.tolist()),
                    ),
                )
                if self.fts_enabled:
                    cursor.execute(
                        "INSERT INTO rag_chunks_fts (chunk_id, title, content, source_id) VALUES (?, ?, ?, ?)",
                        (ch["chunk_id"], ch["title"], ch["content"], ch["source_id"]),
                    )
        return len(chunks)

    def _lexical_scores(
        self,
        query_tokens: List[str],
        force_like_fallback: bool = False,
    ) -> Dict[str, float]:
        if not query_tokens:
            return {}

        scores: Dict[str, float] = {}
        use_fts = self.fts_enabled and not force_like_fallback

        with get_connection(self.db_path) as conn:
            cursor = conn.cursor()
            if use_fts:
                fts_query = " OR ".join(f'"{t}"*' for t in query_tokens[:10])
                try:
                    cursor.execute(
                        """
                        SELECT chunk_id, bm25(rag_chunks_fts) AS rank
                        FROM rag_chunks_fts
                        WHERE rag_chunks_fts MATCH ?
                        """,
                        (fts_query,),
                    )
                    for row in cursor.fetchall():
                        rank_val = abs(float(row["rank"]))
                        scores[row["chunk_id"]] = 1.0 / (1.0 + rank_val)
                except sqlite3.OperationalError:
                    use_fts = False

            if not use_fts:
                like_clauses = " OR ".join(
                    ["(LOWER(title) LIKE ? OR LOWER(content) LIKE ?)" for _ in query_tokens[:10]]
                )
                params: List[str] = []
                for t in query_tokens[:10]:
                    pat = f"%{t}%"
                    params.extend([pat, pat])
                cursor.execute(
                    f"SELECT chunk_id, title, content FROM rag_chunks WHERE {like_clauses}",
                    params,
                )
                for row in cursor.fetchall():
                    hay = f"{row['title']} {row['content']}".lower()
                    hits = sum(1 for t in query_tokens if t in hay)
                    scores[row["chunk_id"]] = hits / max(1, len(query_tokens))

        return scores

    def search(
        self,
        query: str,
        top_k: int = 5,
        case_id: Optional[str] = None,
        force_like_fallback: bool = False,
        rrf_k: int = 60,
    ) -> List[Dict[str, Any]]:
        """Run hybrid lexical (FTS5/LIKE) + cosine similarity search fused with RRF and statute boost."""
        query_tokens = tokenize(query)
        if not query_tokens:
            return []

        statute_ids = extract_statute_numbers(query)
        q_vec = hash_embed(query, dim=self.embed_dim)
        lex_scores = self._lexical_scores(query_tokens, force_like_fallback=force_like_fallback)
        retrieval_mode = "fts5_rrf_hybrid" if (self.fts_enabled and not force_like_fallback) else "like_rrf_hybrid"

        with get_connection(self.db_path) as conn:
            cursor = conn.cursor()
            if case_id:
                cursor.execute(
                    """
                    SELECT chunk_id, source_id, source_type, case_id,
                           sha256, field_path, title, content, embedding_json
                    FROM rag_chunks
                    WHERE case_id IS NULL OR case_id = ?
                    """,
                    (case_id,),
                )
            else:
                cursor.execute(
                    """
                    SELECT chunk_id, source_id, source_type, case_id,
                           sha256, field_path, title, content, embedding_json
                    FROM rag_chunks
                    """
                )
            rows = cursor.fetchall()

        candidates: List[Dict[str, Any]] = []
        for row in rows:
            cid = row["chunk_id"]
            emb = np.array(json.loads(row["embedding_json"]), dtype=np.float32)
            vec_score = max(0.0, float(np.dot(q_vec, emb)))
            raw_lex = float(lex_scores.get(cid, 0.0))

            hay = f"{row['title']} {row['content']}".lower()
            matched_tokens = sum(1 for t in query_tokens if re.search(r"\b" + re.escape(t) + r"\b", hay))
            if matched_tokens == 0:
                continue
            coverage = matched_tokens / max(1, len(query_tokens))
            lex_norm = 0.5 * raw_lex + 0.5 * coverage

            # Exact statute/section/article boost on title/source_id
            id_hay = f"{row['source_id']} {row['title']}".lower()
            statute_boost = 0.0
            for sid in statute_ids:
                if re.search(r"\b" + re.escape(sid) + r"\b", id_hay):
                    statute_boost += 0.14
            statute_boost = min(0.28, statute_boost)

            candidates.append({
                "row": row,
                "cid": cid,
                "lex_norm": lex_norm,
                "vec_score": vec_score,
                "coverage": coverage,
                "statute_boost": statute_boost,
            })

        if not candidates:
            return []

        # Reciprocal Rank Fusion (RRF) over lexical and vector rankings
        lex_order = sorted(candidates, key=lambda c: c["lex_norm"], reverse=True)
        vec_order = sorted(candidates, key=lambda c: c["vec_score"], reverse=True)
        lex_ranks = {c["cid"]: r + 1 for r, c in enumerate(lex_order)}
        vec_ranks = {c["cid"]: r + 1 for r, c in enumerate(vec_order)}
        rrf_max = 2.0 / (rrf_k + 1.0)

        results: List[Dict[str, Any]] = []
        for c in candidates:
            row = c["row"]
            cid = c["cid"]
            lr = lex_ranks[cid]
            vr = vec_ranks[cid]
            raw_rrf = (1.0 / (rrf_k + lr)) + (1.0 / (rrf_k + vr))
            rrf_norm = raw_rrf / rrf_max

            # Calibrated hybrid score combining normalized RRF, lexical coverage, and exact statute boost
            score = (0.50 * rrf_norm) + (0.35 * c["lex_norm"]) + (0.15 * c["vec_score"]) + c["statute_boost"]
            if case_id and row["case_id"] == case_id:
                score += 0.06
            score = min(1.0, score)

            results.append({
                "chunk_id": cid,
                "source_id": row["source_id"],
                "source_type": row["source_type"],
                "case_id": row["case_id"],
                "sha256": row["sha256"],
                "field_path": row["field_path"],
                "title": row["title"],
                "snippet": build_snippet(row["content"], query_tokens),
                "score": round(score, 4),
                "rrf_score": round(raw_rrf, 6),
                "lex_rank": lr,
                "vec_rank": vr,
                "statute_boost": round(c["statute_boost"], 4),
                "lexical_score": round(c["lex_norm"], 4),
                "vector_score": round(c["vec_score"], 4),
                "retrieval_mode": retrieval_mode,
            })

        results.sort(key=lambda r: (r["score"], r["rrf_score"]), reverse=True)
        return results[:top_k]
