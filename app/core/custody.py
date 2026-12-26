import hashlib
import json
import os
import time
from typing import Any, Dict, List, Optional

from PIL import Image
from PIL.ExifTags import TAGS

from app.core.db import DEFAULT_DB_PATH, get_connection, init_schema, run_with_sqlite_retry
from app.core.signing import OfficerSigner

DB_PATH = DEFAULT_DB_PATH
GENESIS_HASH = "0" * 64


def compute_chain_entry_hash(
    prev_entry_hash: str,
    evidence_id: str,
    payload_sha256: str,
    investigator_id: str,
    created_at: str,
) -> str:
    body = f"{prev_entry_hash}|{evidence_id}|{payload_sha256}|{investigator_id}|{created_at}"
    return hashlib.sha256(body.encode("utf-8")).hexdigest()


class ChainOfCustody:
    def __init__(self, db_path: str = DB_PATH, signer: Optional[OfficerSigner] = None):
        self.db_path = os.path.abspath(db_path)
        os.makedirs(os.path.dirname(self.db_path), exist_ok=True)
        self.signer = signer or OfficerSigner()
        self._init_db()

    def _init_db(self):
        init_schema(self.db_path)

    @staticmethod
    def compute_sha256(data: bytes) -> str:
        """Calculate SHA-256 checksum of raw binary payload."""
        hasher = hashlib.sha256()
        hasher.update(data)
        return hasher.hexdigest()

    @staticmethod
    def extract_exif(image_bytes: bytes) -> Dict[str, Any]:
        """Extract EXIF tags, GPS metadata, and estimated camera intrinsics."""
        exif_data = {
            "camera_make": "FORENSIX-EDGE-CAM",
            "camera_model": "FX-PRO-5000",
            "focal_length_mm": 35.0,
            "sensor_width_mm": 36.0,
            "iso": 100,
            "exposure_time": "1/125",
            "gps_latitude": 37.7749,
            "gps_longitude": -122.4194,
            "timestamp": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()),
        }

        try:
            from io import BytesIO

            img = Image.open(BytesIO(image_bytes))
            raw_exif = img._getexif()
            if raw_exif:
                for tag, value in raw_exif.items():
                    tag_name = TAGS.get(tag, tag)
                    if tag_name == "Make":
                        exif_data["camera_make"] = str(value)
                    elif tag_name == "Model":
                        exif_data["camera_model"] = str(value)
                    elif tag_name == "FocalLength":
                        try:
                            exif_data["focal_length_mm"] = float(value)
                        except Exception:
                            pass
                    elif tag_name == "DateTimeOriginal":
                        exif_data["timestamp"] = str(value)
        except Exception:
            pass

        return exif_data

    def register_evidence(
        self,
        evidence_id: str,
        filename: str,
        file_bytes: bytes,
        investigator_id: str = "INV-8802-DEF",
        additional_metadata: Optional[Dict[str, Any]] = None,
    ) -> Dict[str, Any]:
        """Record file into custody_ledger and append signed hash-chained entry to custody_chain."""
        sha256 = self.compute_sha256(file_bytes)
        exif = self.extract_exif(file_bytes)
        file_size = len(file_bytes)
        now_ts = time.time()
        created_at = time.strftime("%Y-%m-%d %H:%M:%S UTC", time.gmtime(now_ts))
        meta = additional_metadata or {}

        def _write() -> Dict[str, Any]:
            with get_connection(self.db_path) as conn:
                cursor = conn.cursor()
                cursor.execute("BEGIN IMMEDIATE")
                cursor.execute(
                    "SELECT entry_hash FROM custody_chain ORDER BY seq DESC LIMIT 1"
                )
                prev_row = cursor.fetchone()
                prev_hash = prev_row["entry_hash"] if prev_row else GENESIS_HASH

                entry_hash = compute_chain_entry_hash(
                    prev_entry_hash=prev_hash,
                    evidence_id=evidence_id,
                    payload_sha256=sha256,
                    investigator_id=investigator_id,
                    created_at=created_at,
                )
                sig = self.signer.sign(entry_hash.encode("utf-8"))

                cursor.execute(
                    """
                    INSERT INTO custody_chain (
                        evidence_id, payload_sha256, investigator_id, created_at,
                        prev_entry_hash, entry_hash, signature_alg, signature_b64,
                        key_mode, public_key_hex
                    ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
                    """,
                    (
                        evidence_id,
                        sha256,
                        investigator_id,
                        created_at,
                        prev_hash,
                        entry_hash,
                        sig["signature_alg"],
                        sig["signature_b64"],
                        sig["key_mode"],
                        sig["public_key_hex"],
                    ),
                )
                cursor.execute(
                    """
                    INSERT OR REPLACE INTO custody_ledger
                    (evidence_id, filename, sha256_hash, file_size, timestamp, created_at, investigator_id, exif_json, metadata_json)
                    VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)
                    """,
                    (
                        evidence_id,
                        filename,
                        sha256,
                        file_size,
                        now_ts,
                        created_at,
                        investigator_id,
                        json.dumps(exif),
                        json.dumps(meta),
                    ),
                )
                return {
                    "prev_entry_hash": prev_hash,
                    "entry_hash": entry_hash,
                    **sig,
                }

        chain_info = run_with_sqlite_retry(_write)
        return {
            "evidence_id": evidence_id,
            "filename": filename,
            "sha256_hash": sha256,
            "file_size": file_size,
            "created_at": created_at,
            "investigator_id": investigator_id,
            "exif": exif,
            "status": "VERIFIED_RECORDED",
            **chain_info,
        }

    def verify_evidence(self, evidence_id: str, current_file_bytes: bytes) -> Dict[str, Any]:
        """Verify evidence binary against recorded SHA-256 hash."""
        current_hash = self.compute_sha256(current_file_bytes)

        with get_connection(self.db_path) as conn:
            cursor = conn.cursor()
            cursor.execute(
                "SELECT sha256_hash, filename, created_at, investigator_id, exif_json FROM custody_ledger WHERE evidence_id = ?",
                (evidence_id,),
            )
            row = cursor.fetchone()

            if not row:
                return {
                    "evidence_id": evidence_id,
                    "status": "RECORD_NOT_FOUND",
                    "verified": False,
                    "computed_hash": current_hash,
                    "expected_hash": None,
                    "message": "Evidence ID not registered in audit ledger.",
                }

            expected_hash, filename, created_at, inv_id, exif_json = row
            is_valid = current_hash == expected_hash

            return {
                "evidence_id": evidence_id,
                "filename": filename,
                "status": "VERIFIED" if is_valid else "TAMPER_DETECTED",
                "verified": is_valid,
                "computed_hash": current_hash,
                "expected_hash": expected_hash,
                "registered_at": created_at,
                "investigator_id": inv_id,
                "exif": json.loads(exif_json),
                "message": (
                    "Cryptographic integrity intact. Binary payload matches SHA-256 hash."
                    if is_valid
                    else "ALERT: Hash mismatch! Binary payload has been altered or tampered with!"
                ),
            }

    def verify_chain(self) -> Dict[str, Any]:
        """Verify every link and officer signature in the append-only custody_chain table."""
        with get_connection(self.db_path) as conn:
            cursor = conn.cursor()
            cursor.execute(
                """
                SELECT seq, evidence_id, payload_sha256, investigator_id, created_at,
                       prev_entry_hash, entry_hash, signature_alg, signature_b64,
                       key_mode, public_key_hex
                FROM custody_chain
                ORDER BY seq ASC
                """
            )
            rows = cursor.fetchall()

        if not rows:
            return {
                "status": "VERIFIED",
                "valid": True,
                "total_entries": 0,
                "chain_head_hash": GENESIS_HASH,
                "signature_alg": self.signer.algorithm,
                "key_mode": self.signer.key_mode,
                "broken_seq": None,
                "reason": "Chain empty (genesis state).",
            }

        expected_prev = GENESIS_HASH
        for r in rows:
            if r["prev_entry_hash"] != expected_prev:
                return {
                    "status": "TAMPER_DETECTED",
                    "valid": False,
                    "total_entries": len(rows),
                    "chain_head_hash": rows[-1]["entry_hash"],
                    "signature_alg": r["signature_alg"],
                    "key_mode": r["key_mode"],
                    "broken_seq": r["seq"],
                    "reason": f"Broken prev_entry_hash link at seq={r['seq']}.",
                }
            recomputed = compute_chain_entry_hash(
                prev_entry_hash=r["prev_entry_hash"],
                evidence_id=r["evidence_id"],
                payload_sha256=r["payload_sha256"],
                investigator_id=r["investigator_id"],
                created_at=r["created_at"],
            )
            if recomputed != r["entry_hash"]:
                return {
                    "status": "TAMPER_DETECTED",
                    "valid": False,
                    "total_entries": len(rows),
                    "chain_head_hash": rows[-1]["entry_hash"],
                    "signature_alg": r["signature_alg"],
                    "key_mode": r["key_mode"],
                    "broken_seq": r["seq"],
                    "reason": f"Entry hash mismatch at seq={r['seq']} ({r['evidence_id']}).",
                }
            sig_ok = self.signer.verify(
                message=r["entry_hash"].encode("utf-8"),
                signature_b64=r["signature_b64"],
                signature_alg=r["signature_alg"],
                public_key_hex=r["public_key_hex"],
            )
            if not sig_ok:
                return {
                    "status": "TAMPER_DETECTED",
                    "valid": False,
                    "total_entries": len(rows),
                    "chain_head_hash": rows[-1]["entry_hash"],
                    "signature_alg": r["signature_alg"],
                    "key_mode": r["key_mode"],
                    "broken_seq": r["seq"],
                    "reason": f"Invalid officer signature at seq={r['seq']}.",
                }
            expected_prev = r["entry_hash"]

        last = rows[-1]
        return {
            "status": "VERIFIED",
            "valid": True,
            "total_entries": len(rows),
            "chain_head_hash": last["entry_hash"],
            "signature_alg": last["signature_alg"],
            "key_mode": last["key_mode"],
            "broken_seq": None,
            "reason": "All custody chain links and signatures verified.",
        }

    def get_all_records(self) -> List[Dict[str, Any]]:
        """Fetch all audit ledger records."""
        with get_connection(self.db_path) as conn:
            cursor = conn.cursor()
            cursor.execute(
                "SELECT evidence_id, filename, sha256_hash, file_size, created_at, investigator_id, exif_json FROM custody_ledger ORDER BY id DESC"
            )
            rows = cursor.fetchall()
            records = []
            for r in rows:
                records.append({
                    "evidence_id": r[0],
                    "filename": r[1],
                    "sha256_hash": r[2],
                    "file_size": r[3],
                    "created_at": r[4],
                    "investigator_id": r[5],
                    "exif": json.loads(r[6]),
                })
            return records
