import os
from typing import Dict, Any, Optional, List
from app.core.db import DEFAULT_DB_PATH, get_connection, init_schema

SEED_WARRANTS: Dict[str, Dict[str, Any]] = {
    "CASE-2026-001": {
        "warrant_number": "WRT-2026-9904-SF",
        "issuing_judge": "Hon. Judge Marcus Vance",
        "court_jurisdiction": "Superior Court of California, County of San Francisco",
        "authorized_investigator": "DET-INV-8802-DEF",
        "authorization_timestamp": "2026-07-20 01:15:00 UTC",
        "expiration_timestamp": "2026-07-27 23:59:59 UTC",
        "seizure_scope": "Search and seizure of physical bloodstains, footwear impressions, weapons, and electronic telemetry at 342 Metro Alley.",
        "status": "JUDICIALLY_VERIFIED_AND_SEALED"
    },
    "CASE-2026-002": {
        "warrant_number": "WRT-2026-4412-NY",
        "issuing_judge": "Hon. Judge Eleanor Vance",
        "court_jurisdiction": "United States District Court, Southern District of New York",
        "authorized_investigator": "DET-INV-4419-TAC",
        "authorization_timestamp": "2026-07-22 03:00:00 UTC",
        "expiration_timestamp": "2026-07-29 23:59:59 UTC",
        "seizure_scope": "Seizure of thermal lance residue, footwear tread impressions, and vault entry telemetry.",
        "status": "JUDICIALLY_VERIFIED_AND_SEALED"
    },
    "CASE-2026-003": {
        "warrant_number": "WRT-2026-9901-LA",
        "issuing_judge": "Hon. Judge Robert Sterling",
        "court_jurisdiction": "Superior Court of California, County of Los Angeles",
        "authorized_investigator": "DET-INV-9901-BAL",
        "authorization_timestamp": "2026-07-24 21:00:00 UTC",
        "expiration_timestamp": "2026-07-31 23:59:59 UTC",
        "seizure_scope": "Seizure of firearms, 9mm shell casings, ballistics trajectory data, and spatter samples.",
        "status": "JUDICIALLY_VERIFIED_AND_SEALED"
    },
    "CASE-2026-004": {
        "warrant_number": "WRT-2026-7704-CHI",
        "issuing_judge": "Hon. Judge Sarah Jenkins",
        "court_jurisdiction": "Circuit Court of Cook County, Illinois",
        "authorized_investigator": "DET-INV-7720-AUD",
        "authorization_timestamp": "2026-07-25 07:00:00 UTC",
        "expiration_timestamp": "2026-08-01 23:59:59 UTC",
        "seizure_scope": "Seizure of broken window glass, transfer bloodstains, and audit ledger telemetry.",
        "status": "JUDICIALLY_VERIFIED_AND_SEALED"
    },
    "CASE-2026-005": {
        "warrant_number": "WRT-2026-5502-MUM",
        "issuing_judge": "Hon. Metropolitan Magistrate A. Deshmukh",
        "court_jurisdiction": "Esplanade Metropolitan Magistrate Court, Mumbai, Maharashtra (CrPC Sec 93 / BNSS Sec 96)",
        "authorized_investigator": "INV-5502-MUM",
        "authorization_timestamp": "2026-08-03 19:30:00 IST",
        "expiration_timestamp": "2026-08-10 23:59:59 IST",
        "seizure_scope": "Search and seizure under BNSS Sec 96/185 (CrPC Sec 93/165) of marble floor cast-off swabs, 22cm kitchen knife, footwear impressions, and platform CCTV DVR at CSMT Platform 7, Mumbai.",
        "status": "JUDICIALLY_VERIFIED_AND_SEALED"
    },
    "CASE-2026-006": {
        "warrant_number": "WRT-2026-6603-HYD",
        "issuing_judge": "Hon. XIV Addl. Chief Metropolitan Magistrate R. Rao",
        "court_jurisdiction": "Nampally Criminal Court, Hyderabad, Telangana (CrPC Sec 93 / BNSS Sec 96 & NDPS Act Sec 42)",
        "authorized_investigator": "INV-6603-HYD",
        "authorization_timestamp": "2026-08-07 04:00:00 UTC",
        "expiration_timestamp": "2026-08-14 23:59:59 UTC",
        "seizure_scope": "Search and seizure under BNSS Sec 96 and NDPS Act Sec 42 of drip-trail swabs, chloroform-soaked cloth, Merrell tread casts, cold-chain inventory logs, and ALPR toll records at ColdChain Pharmaceuticals, Hyderabad.",
        "status": "JUDICIALLY_VERIFIED_AND_SEALED"
    },
    "CASE-2026-007": {
        "warrant_number": "WRT-2026-7704-VIZ",
        "issuing_judge": "Hon. Chief Judicial Magistrate K. Subramanian",
        "court_jurisdiction": "District & Sessions Court, Visakhapatnam, Andhra Pradesh (BNSS Sec 96/185 & Explosive Substances Act)",
        "authorized_investigator": "INV-7704-VIZ",
        "authorization_timestamp": "2026-08-11 03:00:00 UTC",
        "expiration_timestamp": "2026-08-18 23:59:59 UTC",
        "seizure_scope": "Search and seizure under BNSS Sec 96/185 of sodium chlorate residue, improvised incendiary PVC assemblies, wipe-smear blood swabs, and Haix footwear impressions at Dalmia Chemical Industries Unit 4, Visakhapatnam.",
        "status": "JUDICIALLY_VERIFIED_AND_SEALED"
    },
    "CASE-2026-008": {
        "warrant_number": "WRT-2026-8805-DEL",
        "issuing_judge": "Hon. Chief Metropolitan Magistrate V. Malhotra",
        "court_jurisdiction": "Patiala House Courts Complex, New Delhi (BNSS Sec 96/185 & Arms Act 1959)",
        "authorized_investigator": "INV-8805-DEL",
        "authorization_timestamp": "2026-08-15 11:30:00 IST",
        "expiration_timestamp": "2026-08-22 23:59:59 IST",
        "seizure_scope": "Search and seizure under BNSS Sec 96/185 and Arms Act 1959 of Ruger Mark IV .22 LR pistol, Gemtech suppressor, spatter carpet section, New Balance 990v6 impressions, and access logs at IIT Delhi Central Library Reading Hall 2B.",
        "status": "JUDICIALLY_VERIFIED_AND_SEALED"
    },
    "CASE-2026-009": {
        "warrant_number": "WRT-2026-9906-DLI",
        "issuing_judge": "Hon. Special Judge (NDPS) N. Khanna",
        "court_jurisdiction": "Dwarka District Court, New Delhi (BNSS Sec 96, NDPS Act Sec 42 & Arms Act Sec 25)",
        "authorized_investigator": "INV-9906-DLI",
        "authorization_timestamp": "2026-08-19 03:45:00 UTC",
        "expiration_timestamp": "2026-08-26 23:59:59 UTC",
        "seizure_scope": "Search and seizure under BNSS Sec 96, NDPS Act Sec 42, and Arms Act Sec 25 of cold-chain parcel PKG-9-DELTA, 12 Glock 17 frames, 48 kg methamphetamine samples, epoxy impact-pool swabs, and Skechers tread casts at IGIA Cargo Terminal 3 Bay 14.",
        "status": "JUDICIALLY_VERIFIED_AND_SEALED"
    },
}


class WarrantLedger:
    def __init__(self, db_path: str = DEFAULT_DB_PATH):
        """
        SQLite-backed Judicial Search Warrant & Case Authorization Ledger.
        Explicitly seeds warrants for CASE-2026-001 through CASE-2026-009 without
        silent fallback to CASE-2026-001 for unknown case IDs.
        """
        self.db_path = os.path.abspath(db_path)
        init_schema(self.db_path)
        self._seed_warrants()

    def _seed_warrants(self) -> None:
        with get_connection(self.db_path) as conn:
            cursor = conn.cursor()
            for case_id, w in SEED_WARRANTS.items():
                cursor.execute(
                    """
                    INSERT OR IGNORE INTO warrants (
                        case_id, warrant_number, issuing_judge, court_jurisdiction,
                        authorized_investigator, authorization_timestamp,
                        expiration_timestamp, seizure_scope, status
                    ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)
                    """,
                    (
                        case_id,
                        w["warrant_number"],
                        w["issuing_judge"],
                        w["court_jurisdiction"],
                        w["authorized_investigator"],
                        w["authorization_timestamp"],
                        w["expiration_timestamp"],
                        w["seizure_scope"],
                        w["status"],
                    ),
                )
            conn.commit()

    def get_warrant(self, case_id: str) -> Optional[Dict[str, Any]]:
        """Fetch judicial search warrant certificate for case_id, or None if not found."""
        with get_connection(self.db_path) as conn:
            cursor = conn.cursor()
            cursor.execute(
                """
                SELECT case_id, warrant_number, issuing_judge, court_jurisdiction,
                       authorized_investigator, authorization_timestamp,
                       expiration_timestamp, seizure_scope, status
                FROM warrants WHERE case_id = ?
                """,
                (case_id,),
            )
            row = cursor.fetchone()
            if row is None:
                return None
            return dict(row)

    def list_warrants(self) -> List[Dict[str, Any]]:
        """Return all persisted judicial warrants ordered by case_id."""
        with get_connection(self.db_path) as conn:
            cursor = conn.cursor()
            cursor.execute(
                """
                SELECT case_id, warrant_number, issuing_judge, court_jurisdiction,
                       authorized_investigator, authorization_timestamp,
                       expiration_timestamp, seizure_scope, status
                FROM warrants ORDER BY case_id ASC
                """
            )
            return [dict(r) for r in cursor.fetchall()]

    def upsert_warrant(self, case_id: str, warrant: Dict[str, Any]) -> Dict[str, Any]:
        """Insert or update a warrant record in SQLite."""
        with get_connection(self.db_path) as conn:
            cursor = conn.cursor()
            cursor.execute(
                """
                INSERT OR REPLACE INTO warrants (
                    case_id, warrant_number, issuing_judge, court_jurisdiction,
                    authorized_investigator, authorization_timestamp,
                    expiration_timestamp, seizure_scope, status
                ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)
                """,
                (
                    case_id,
                    warrant["warrant_number"],
                    warrant["issuing_judge"],
                    warrant["court_jurisdiction"],
                    warrant["authorized_investigator"],
                    warrant["authorization_timestamp"],
                    warrant["expiration_timestamp"],
                    warrant["seizure_scope"],
                    warrant["status"],
                ),
            )
            conn.commit()
        return self.get_warrant(case_id)
