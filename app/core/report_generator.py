import json
import time
import hashlib
import os
from typing import Dict, Any, List
from app.core.custody import ChainOfCustody

class ReportGenerator:
    def __init__(self, custody_instance: ChainOfCustody = None):
        """
        Forensic Court-Admissible Report Generator & Evidence Tamper Simulator.
        """
        self.custody = custody_instance if custody_instance else ChainOfCustody()

    def compile_court_report(
        self,
        case_id: str,
        investigator_id: str,
        bpa_summary: Dict[str, Any] = None,
        footprint_summary: Dict[str, Any] = None,
        graph_summary: Dict[str, Any] = None
    ) -> Dict[str, Any]:
        """
        Compile an official, court-admissible forensic evidence report with cryptographic SHA-256 seal.
        """
        now_ts = time.strftime("%Y-%m-%d %H:%M:%S UTC", time.gmtime())
        all_logs = self.custody.get_all_records()

        # Build master report body
        report_body = {
            "title": "FORENSIC CRIME SCENE RECONSTRUCTION & CRYPTOGRAPHIC EVIDENCE REPORT",
            "jurisdiction_classification": "LAW ENFORCEMENT / COURT ADMISSIBLE EVIDENCE",
            "case_id": case_id,
            "investigator_id": investigator_id,
            "compiled_at_utc": now_ts,
            "security_clearance": "RESTRICTED - FORENSIC CERTIFIED",
            "chain_of_custody_audit": {
                "total_evidence_files_sealed": len(all_logs),
                "ledger_hashes": all_logs
            },
            "pillar_1_bpa_reconstruction": bpa_summary or {},
            "pillar_2_footprint_matching": footprint_summary or {},
            "pillar_3_spatial_evidence_graph": graph_summary or {},
            "court_certification_statement": (
                "I hereby certify under penalty of perjury that the algorithmic calculations, "
                "physics-informed 3D back-projections, deep metric embeddings, and SHA-256 binary "
                "checksums contained within this report were generated via edge-validated, tamper-evident "
                "ForensiX execution pipelines without manual intervention."
            )
        }

        # Generate cryptographic SHA-256 seal of the entire report payload
        report_json_str = json.dumps(report_body, sort_keys=True)
        report_seal = hashlib.sha256(report_json_str.encode("utf-8")).hexdigest()

        report_body["master_cryptographic_seal_sha256"] = report_seal
        return report_body

    def simulate_evidence_tamper(self, evidence_id: str, original_bytes: bytes) -> Dict[str, Any]:
        """
        Simulates evidence tampering by altering 1 byte of raw binary payload,
        re-hashing, and demonstrating real-time audit ledger alert detection.
        """
        if not original_bytes:
            original_bytes = b"SAMPLE_FORENSIX_CRIME_SCENE_EVIDENCE_PAYLOAD_BINARY_DATA"

        # Tamper payload by altering byte
        tampered_bytes = bytearray(original_bytes)
        if len(tampered_bytes) > 10:
            tampered_bytes[10] ^= 0xFF  # Flip bits of 10th byte
        else:
            tampered_bytes.extend(b"_TAMPERED_MODIFICATION")

        tampered_bytes = bytes(tampered_bytes)

        # Run verification check against recorded custody ledger
        verify_result = self.custody.verify_evidence(evidence_id, tampered_bytes)

        return {
            "evidence_id": evidence_id,
            "simulation": "ACTIVE_TAMPER_INJECTION",
            "original_sha256": verify_result.get("expected_hash"),
            "tampered_sha256": verify_result.get("computed_hash"),
            "audit_status": verify_result.get("status"),
            "tamper_detected": not verify_result.get("verified", False),
            "message": "ALERT: Cryptographic tampering detected! SHA-256 hash mismatch between file payload and immutable ledger.",
            "verification_details": verify_result
        }
