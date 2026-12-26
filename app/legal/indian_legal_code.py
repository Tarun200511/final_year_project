import os
import re
import hashlib
import time
from typing import Dict, Any, List
from app.core.db import DEFAULT_DB_PATH, get_connection, init_schema

SEED_STATEMENTS = [
    {
        "statement_id": "STMT-001",
        "case_id": "CASE-2026-001",
        "deponent_name": "Ramesh Verma",
        "deponent_role": "EYE_WITNESS_SECURITY_GUARD",
        "legal_type": "CRPC_161_POLICE_EXAMINATION",
        "statement_text": "I was on duty near 342 Metro Alley around 01:30 AM when I heard loud shouting. I saw a tall male wearing black tactical boots flee towards the east exit holding a knife.",
        "media_hash_id": "AV-REC-9901-MP4",
        "recording_officer": "INV-8802-DEF",
        "timestamp": "2026-07-20 02:30:00 UTC",
        "sha256_hash": "e3b0c44298fc1c149afbf4c8996fb92427ae41e4649b934ca495991b7852b855"
    },
    {
        "statement_id": "STMT-002",
        "case_id": "CASE-2026-002",
        "deponent_name": "Sanjay Gupta",
        "deponent_role": "VAULT_SUPERVISOR_COMPLAINANT",
        "legal_type": "CRPC_161_POLICE_EXAMINATION",
        "statement_text": "At 04:00 AM alarm triggered at Sub-Level 2 vault. Upon reaching, reinforced vault door was breached using thermal torch. 50 kg gold bullion missing.",
        "media_hash_id": "AV-REC-4412-MP4",
        "recording_officer": "INV-4419-TAC",
        "timestamp": "2026-07-22 04:30:00 UTC",
        "sha256_hash": "f8a92b112c3344d28e771a9901bcf331298471209e8877112233445566778899"
    }
]

class StatementLedger:
    def __init__(self, db_path: str = DEFAULT_DB_PATH):
        """
        CrPC Section 161 / 164 & BNSS Section 180 / 183 Witness & Accused Statement Ledger.
        Persisted in SQLite so recorded statements survive server restarts.
        """
        self.db_path = os.path.abspath(db_path)
        init_schema(self.db_path)
        self._seed_defaults()

    def _seed_defaults(self) -> None:
        with get_connection(self.db_path) as conn:
            cursor = conn.cursor()
            for s in SEED_STATEMENTS:
                cursor.execute(
                    """
                    INSERT OR IGNORE INTO witness_statements (
                        statement_id, case_id, deponent_name, deponent_role,
                        legal_type, statement_text, media_hash_id,
                        recording_officer, timestamp, sha256_hash
                    ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
                    """,
                    (
                        s["statement_id"],
                        s["case_id"],
                        s["deponent_name"],
                        s["deponent_role"],
                        s["legal_type"],
                        s["statement_text"],
                        s["media_hash_id"],
                        s["recording_officer"],
                        s["timestamp"],
                        s["sha256_hash"],
                    ),
                )
            conn.commit()

    def record_statement(self, case_id: str, name: str, role: str, legal_type: str, text: str, officer: str) -> Dict[str, Any]:
        """Record new witness/victim statement, compute SHA-256 seal, and persist to SQLite."""
        now_ts = time.strftime("%Y-%m-%d %H:%M:%S UTC", time.gmtime())
        stmt_id = f"STMT-{uuid_hex()[:6].upper()}"
        sha256_hash = hashlib.sha256(f"{stmt_id}-{name}-{text}-{now_ts}".encode()).hexdigest()

        record = {
            "statement_id": stmt_id,
            "case_id": case_id,
            "deponent_name": name,
            "deponent_role": role,
            "legal_type": legal_type,
            "statement_text": text,
            "media_hash_id": f"AV-{stmt_id}-REC",
            "recording_officer": officer,
            "timestamp": now_ts,
            "sha256_hash": sha256_hash
        }

        with get_connection(self.db_path) as conn:
            cursor = conn.cursor()
            cursor.execute(
                """
                INSERT INTO witness_statements (
                    statement_id, case_id, deponent_name, deponent_role,
                    legal_type, statement_text, media_hash_id,
                    recording_officer, timestamp, sha256_hash
                ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
                """,
                (
                    record["statement_id"],
                    record["case_id"],
                    record["deponent_name"],
                    record["deponent_role"],
                    record["legal_type"],
                    record["statement_text"],
                    record["media_hash_id"],
                    record["recording_officer"],
                    record["timestamp"],
                    record["sha256_hash"],
                ),
            )
            conn.commit()

        return record

    def list_statements(self, case_id: str) -> List[Dict[str, Any]]:
        """Fetch all recorded statements for case from SQLite."""
        with get_connection(self.db_path) as conn:
            cursor = conn.cursor()
            cursor.execute(
                """
                SELECT statement_id, case_id, deponent_name, deponent_role,
                       legal_type, statement_text, media_hash_id,
                       recording_officer, timestamp, sha256_hash
                FROM witness_statements
                WHERE case_id = ?
                ORDER BY id ASC
                """,
                (case_id,),
            )
            return [dict(r) for r in cursor.fetchall()]

def uuid_hex():
    import uuid
    return uuid.uuid4().hex

class IndianLegalCodeRepository:
    def __init__(self, db_path: str = DEFAULT_DB_PATH):
        """
        Comprehensive Indian Penal Code (IPC), Bharatiya Nyaya Sanhita (BNS),
        Special Acts, and Constitution of India Legal Library & FIR Recommender.
        """
        self.statement_ledger = StatementLedger(db_path=db_path)

        self.sections_db = [
            {
                "ipc_section": "IPC Section 302",
                "bns_section": "BNS Section 103",
                "title": "Punishment for Murder",
                "category": "OFFENSES_AGAINST_HUMAN_BODY",
                "description": "Whoever commits murder shall be punished with death, or imprisonment for life, and shall also be liable to fine.",
                "cognizable": "COGNIZABLE",
                "bailable": "NON_BAILABLE",
                "compoundable": "NON_COMPOUNDABLE",
                "max_punishment": "Death Penalty or Imprisonment for Life + Fine",
                "trial_court": "Court of Session",
                "keywords": ["murder", "kill", "stab", "arterial", "death", "decapitate", "homicide", "fatal"]
            },
            {
                "ipc_section": "IPC Section 307",
                "bns_section": "BNS Section 109",
                "title": "Attempt to Murder",
                "category": "OFFENSES_AGAINST_HUMAN_BODY",
                "description": "Whoever does any act with such intention or knowledge, and under such circumstances that, if he by that act caused death, he would be guilty of murder.",
                "cognizable": "COGNIZABLE",
                "bailable": "NON_BAILABLE",
                "compoundable": "NON_COMPOUNDABLE",
                "max_punishment": "Imprisonment up to 10 Years or Life Imprisonment + Fine",
                "trial_court": "Court of Session",
                "keywords": ["attempt to kill", "stabbed", "shooting", "shot", "laceration", "assaulted", "injure", "weapon"]
            },
            {
                "ipc_section": "IPC Section 392 / 397",
                "bns_section": "BNS Section 309 / 311",
                "title": "Robbery with Deadly Weapon or Attempt to Cause Death",
                "category": "OFFENSES_AGAINST_PROPERTY",
                "description": "If, at the time of committing robbery or dacoity, the offender uses any deadly weapon, or causes grievous hurt to any person.",
                "cognizable": "COGNIZABLE",
                "bailable": "NON_BAILABLE",
                "compoundable": "NON_COMPOUNDABLE",
                "max_punishment": "Rigorous Imprisonment for not less than 7 Years up to 14 Years",
                "trial_court": "Court of Session / Magistrate First Class",
                "keywords": ["robbery", "vault", "stole", "gunpoint", "knifepoint", "thermal lance", "dacoity", "forced entry", "loot", "cash"]
            },
            {
                "ipc_section": "IPC Section 457 / 380",
                "bns_section": "BNS Section 331 / 305",
                "title": "Lurking House-Trespass & Theft in Dwelling House",
                "category": "OFFENSES_AGAINST_PROPERTY",
                "description": "Whoever commits lurking house-trespass by night or house-breaking in order to commit any offense punishable with imprisonment, and commits theft therein.",
                "cognizable": "COGNIZABLE",
                "bailable": "NON_BAILABLE",
                "compoundable": "NON_COMPOUNDABLE",
                "max_punishment": "Imprisonment up to 14 Years + Fine",
                "trial_court": "Magistrate First Class",
                "keywords": ["break-in", "trespass", "burglary", "shattered window", "stole", "theft", "night", "residence", "house"]
            },
            {
                "ipc_section": "IPC Section 420",
                "bns_section": "BNS Section 318",
                "title": "Cheating and Dishonestly Inducing Delivery of Property",
                "category": "FRAUD_AND_CHEATING",
                "description": "Whoever cheats and thereby dishonestly induces the person deceived to deliver any property to any person.",
                "cognizable": "COGNIZABLE",
                "bailable": "NON_BAILABLE",
                "compoundable": "NON_COMPOUNDABLE",
                "max_punishment": "Imprisonment up to 7 Years + Fine",
                "trial_court": "Magistrate First Class",
                "keywords": ["cheating", "fraud", "scam", "forgery", "tamper", "financial", "impersonation"]
            },
            {
                "ipc_section": "Arms Act Section 25 / 27",
                "bns_section": "Arms Act 1959",
                "title": "Punishment for Possession or Discharge of Unlicensed Firearms",
                "category": "SPECIAL_LEGISLATION_ACTS",
                "description": "Whoever uses or possesses any prohibited arms or ammunition in contravention of Section 5 or Section 7.",
                "cognizable": "COGNIZABLE",
                "bailable": "NON_BAILABLE",
                "compoundable": "NON_COMPOUNDABLE",
                "max_punishment": "Imprisonment for not less than 7 Years up to Life Imprisonment",
                "trial_court": "Court of Session",
                "keywords": ["firearm", "handgun", "9mm", "pistol", "casing", "bullet", "gunshot", "unlicensed", "revolver"]
            },
            {
                "ipc_section": "IT Act Section 66D",
                "bns_section": "Information Technology Act 2000",
                "title": "Punishment for Cheating by Personation by Using Computer Resource",
                "category": "CYBER_CRIME_LEGISLATION",
                "description": "Whoever by means of any communication device or computer resource cheats by personation.",
                "cognizable": "COGNIZABLE",
                "bailable": "BAILABLE",
                "compoundable": "NON_COMPOUNDABLE",
                "max_punishment": "Imprisonment up to 3 Years + Fine up to 1 Lakh Rupees",
                "trial_court": "Magistrate First Class",
                "keywords": ["cyber", "computer", "tamper", "hash mismatch", "digital ledger", "unauthorized access", "binary"]
            }
        ]

        self.constitution_db = [
            {
                "article": "Article 14",
                "title": "Equality Before Law",
                "summary": "The State shall not deny to any person equality before the law or the equal protection of the laws within the territory of India."
            },
            {
                "article": "Article 20(3)",
                "title": "Protection Against Self-Incrimination",
                "summary": "No person accused of any offense shall be compelled to be a witness against himself."
            },
            {
                "article": "Article 21",
                "title": "Protection of Life and Personal Liberty",
                "summary": "No person shall be deprived of his life or personal liberty except according to procedure established by law."
            },
            {
                "article": "Article 22(2)",
                "title": "Mandatory 24-Hour Magistrate Presentation Upon Arrest",
                "summary": "Every person who is arrested and detained in custody shall be produced before the nearest magistrate within a period of twenty-four hours of such arrest."
            }
        ]

    def recommend_fir_sections(self, incident_text: str) -> Dict[str, Any]:
        """Analyze officer incident narrative and generate recommended FIR Form 1 Charges."""
        text_lower = incident_text.lower()
        recommended_sections = []

        for sec in self.sections_db:
            score = 0
            matched_kw = []
            for kw in sec["keywords"]:
                if re.search(r'\b' + re.escape(kw) + r'\b', text_lower):
                    score += 1
                    matched_kw.append(kw)
            
            if score > 0:
                recommended_sections.append({
                    "section": sec,
                    "relevance_score": score,
                    "matched_keywords": matched_kw
                })

        recommended_sections.sort(key=lambda x: x["relevance_score"], reverse=True)

        if not recommended_sections:
            recommended_sections.append({
                "section": self.sections_db[1],
                "relevance_score": 1,
                "matched_keywords": ["investigation"]
            })

        top_sections = [r["section"] for r in recommended_sections[:3]]

        is_cognizable = any(s["cognizable"] == "COGNIZABLE" for s in top_sections)
        is_non_bailable = any(s["bailable"] == "NON_BAILABLE" for s in top_sections)

        crpc_mandate = (
            "CRPC SECTION 41 MANDATE: Cognizable & Non-Bailable offense detected. Police Officer authorized to arrest without warrant. Mandatory 24-hour magistrate presentation under Article 22(2)."
            if is_non_bailable else
            "CRPC SECTION 41A MANDATE: Bailable / Less severe offense. Mandatory Notice of Appearance to be served before arrest."
        )

        return {
            "incident_summary": incident_text[:120] + ("..." if len(incident_text) > 120 else ""),
            "overall_classification": {
                "cognizable_status": "COGNIZABLE (Police May Arrest Without Warrant)" if is_cognizable else "NON-COGNIZABLE",
                "bail_status": "NON-BAILABLE (Bail Mandate of Court)" if is_non_bailable else "BAILABLE",
                "recommended_fir_type": "FIRST INFORMATION REPORT (FIR) - FORM 1 (CrPC Sec 154 / BNSS Sec 173)"
            },
            "recommended_sections": top_sections,
            "crpc_bnss_arrest_procedure": crpc_mandate,
            "constitutional_guarantees": self.constitution_db
        }

    def search_legal_library(self, query: str) -> List[Dict[str, Any]]:
        """Search IPC / BNS sections by title or section number."""
        q_lower = query.lower()
        results = []
        for sec in self.sections_db:
            if q_lower in sec["ipc_section"].lower() or q_lower in sec["bns_section"].lower() or q_lower in sec["title"].lower() or q_lower in sec["description"].lower():
                results.append(sec)
        return results
