import os
import random
import sqlite3
import time
from contextlib import contextmanager
from typing import Callable, Iterator, TypeVar

DEFAULT_DB_PATH = os.path.abspath(
    os.path.join(os.path.dirname(__file__), "..", "data", "custody_ledger.db")
)

TEST_DB_PATH = os.path.abspath(
    os.path.join(os.path.dirname(__file__), "..", "data", "test_custody.db")
)

T = TypeVar("T")


@contextmanager
def get_connection(db_path: str = DEFAULT_DB_PATH) -> Iterator[sqlite3.Connection]:
    """Open a WAL-enabled SQLite connection, commit/rollback, and always close the handle."""
    abs_path = os.path.abspath(db_path)
    os.makedirs(os.path.dirname(abs_path), exist_ok=True)
    conn = sqlite3.connect(abs_path, timeout=15.0)
    conn.row_factory = sqlite3.Row
    try:
        conn.execute("PRAGMA journal_mode=WAL;")
        conn.execute("PRAGMA busy_timeout=5000;")
        conn.execute("PRAGMA synchronous=NORMAL;")
        yield conn
        conn.commit()
    except Exception:
        conn.rollback()
        raise
    finally:
        conn.close()


def run_with_sqlite_retry(
    fn: Callable[[], T],
    max_retries: int = 6,
    base_delay: float = 0.015,
) -> T:
    """Retry transient SQLite lock/busy errors with jittered exponential backoff."""
    for attempt in range(max_retries):
        try:
            return fn()
        except sqlite3.OperationalError as exc:
            msg = str(exc).lower()
            if ("locked" in msg or "busy" in msg) and attempt < max_retries - 1:
                sleep_s = base_delay * (2 ** attempt) + random.uniform(0.0, base_delay)
                time.sleep(sleep_s)
                continue
            raise
    return fn()


def init_schema(db_path: str = DEFAULT_DB_PATH) -> None:
    """Idempotently initialize all ForensiX SQLite persistence tables."""
    def _init() -> None:
        with get_connection(db_path) as conn:
            cursor = conn.cursor()
            cursor.execute("""
                CREATE TABLE IF NOT EXISTS custody_ledger (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    evidence_id TEXT UNIQUE NOT NULL,
                    filename TEXT NOT NULL,
                    sha256_hash TEXT NOT NULL,
                    file_size INTEGER NOT NULL,
                    timestamp REAL NOT NULL,
                    created_at TEXT NOT NULL,
                    investigator_id TEXT NOT NULL,
                    exif_json TEXT NOT NULL,
                    metadata_json TEXT NOT NULL
                )
            """)
            cursor.execute("""
                CREATE TABLE IF NOT EXISTS custody_chain (
                    seq INTEGER PRIMARY KEY AUTOINCREMENT,
                    evidence_id TEXT NOT NULL,
                    payload_sha256 TEXT NOT NULL,
                    investigator_id TEXT NOT NULL,
                    created_at TEXT NOT NULL,
                    prev_entry_hash TEXT NOT NULL,
                    entry_hash TEXT NOT NULL,
                    signature_alg TEXT NOT NULL,
                    signature_b64 TEXT NOT NULL,
                    key_mode TEXT NOT NULL,
                    public_key_hex TEXT
                )
            """)
            cursor.execute("""
                CREATE TABLE IF NOT EXISTS witness_statements (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    statement_id TEXT UNIQUE NOT NULL,
                    case_id TEXT NOT NULL,
                    deponent_name TEXT NOT NULL,
                    deponent_role TEXT NOT NULL,
                    legal_type TEXT NOT NULL,
                    statement_text TEXT NOT NULL,
                    media_hash_id TEXT NOT NULL,
                    recording_officer TEXT NOT NULL,
                    timestamp TEXT NOT NULL,
                    sha256_hash TEXT NOT NULL
                )
            """)
            cursor.execute("""
                CREATE INDEX IF NOT EXISTS idx_witness_statements_case_id
                ON witness_statements(case_id)
            """)
            cursor.execute("""
                CREATE TABLE IF NOT EXISTS case_notes (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    note_id TEXT NOT NULL,
                    case_id TEXT NOT NULL,
                    timestamp TEXT NOT NULL,
                    author TEXT NOT NULL,
                    text TEXT NOT NULL,
                    UNIQUE(case_id, note_id)
                )
            """)
            cursor.execute("""
                CREATE INDEX IF NOT EXISTS idx_case_notes_case_id
                ON case_notes(case_id)
            """)
            cursor.execute("""
                CREATE TABLE IF NOT EXISTS warrants (
                    case_id TEXT PRIMARY KEY,
                    warrant_number TEXT UNIQUE NOT NULL,
                    issuing_judge TEXT NOT NULL,
                    court_jurisdiction TEXT NOT NULL,
                    authorized_investigator TEXT NOT NULL,
                    authorization_timestamp TEXT NOT NULL,
                    expiration_timestamp TEXT NOT NULL,
                    seizure_scope TEXT NOT NULL,
                    status TEXT NOT NULL
                )
            """)
            cursor.execute("""
                CREATE TABLE IF NOT EXISTS face_detections (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    detection_id TEXT UNIQUE NOT NULL,
                    case_id TEXT,
                    source_evidence_id TEXT,
                    source_sha256 TEXT,
                    crop_sha256 TEXT NOT NULL,
                    bbox_json TEXT NOT NULL,
                    landmarks_json TEXT,
                    quality_json TEXT NOT NULL,
                    status TEXT NOT NULL,
                    embedding_json TEXT,
                    detector_backend TEXT NOT NULL,
                    created_at TEXT NOT NULL
                )
            """)
            cursor.execute("""
                CREATE INDEX IF NOT EXISTS idx_face_detections_case_id
                ON face_detections(case_id)
            """)
            cursor.execute("""
                CREATE TABLE IF NOT EXISTS face_gallery (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    gallery_id TEXT UNIQUE NOT NULL,
                    case_id TEXT NOT NULL,
                    subject_label TEXT NOT NULL,
                    consent_confirmed INTEGER NOT NULL,
                    source_evidence_id TEXT,
                    crop_sha256 TEXT NOT NULL,
                    embedding_json TEXT,
                    quality_json TEXT NOT NULL,
                    status TEXT NOT NULL,
                    enrolled_by TEXT NOT NULL,
                    created_at TEXT NOT NULL
                )
            """)
            cursor.execute("""
                CREATE INDEX IF NOT EXISTS idx_face_gallery_case_id
                ON face_gallery(case_id)
            """)
            cursor.execute("""
                CREATE TABLE IF NOT EXISTS agent_runs (
                    run_id TEXT PRIMARY KEY,
                    case_id TEXT NOT NULL,
                    question TEXT NOT NULL,
                    planned_tools_json TEXT NOT NULL,
                    status TEXT NOT NULL,
                    confidence_cap REAL NOT NULL,
                    retries_used INTEGER NOT NULL,
                    contradictions_json TEXT NOT NULL,
                    result_json TEXT NOT NULL,
                    created_at TEXT NOT NULL
                )
            """)
            cursor.execute("""
                CREATE INDEX IF NOT EXISTS idx_agent_runs_case_id
                ON agent_runs(case_id)
            """)
            cursor.execute("""
                CREATE TABLE IF NOT EXISTS agent_findings (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    run_id TEXT NOT NULL,
                    case_id TEXT NOT NULL,
                    claim TEXT NOT NULL,
                    status TEXT NOT NULL,
                    citations_json TEXT NOT NULL,
                    created_at TEXT NOT NULL
                )
            """)
            cursor.execute("""
                CREATE INDEX IF NOT EXISTS idx_agent_findings_case_id
                ON agent_findings(case_id)
            """)

    run_with_sqlite_retry(_init)
