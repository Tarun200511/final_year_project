import hashlib
import json
import time
from typing import Any, Dict

from app.core.custody import ChainOfCustody


class ReportGenerator:
    def __init__(self, custody_instance: ChainOfCustody = None):
        """
        Forensic Court-Admissible Report Generator & Evidence Tamper Simulator.
        Embeds custody chain-head hash, signature status, and verification instructions.
        """
        self.custody = custody_instance if custody_instance else ChainOfCustody()

    def compile_court_report(
        self,
        case_id: str,
        investigator_id: str,
        bpa_summary: Dict[str, Any] = None,
        footprint_summary: Dict[str, Any] = None,
        graph_summary: Dict[str, Any] = None,
    ) -> Dict[str, Any]:
        """Compile an official forensic report with custody chain-head & master SHA-256 seal."""
        now_ts = time.strftime("%Y-%m-%d %H:%M:%S UTC", time.gmtime())
        all_logs = self.custody.get_all_records()
        chain_audit = self.custody.verify_chain()

        report_body = {
            "title": "FORENSIC CRIME SCENE RECONSTRUCTION & CRYPTOGRAPHIC EVIDENCE REPORT",
            "jurisdiction_classification": "LAW ENFORCEMENT / COURT ADMISSIBLE EVIDENCE",
            "case_id": case_id,
            "investigator_id": investigator_id,
            "compiled_at_utc": now_ts,
            "security_clearance": "RESTRICTED - FORENSIC CERTIFIED",
            "chain_of_custody_audit": {
                "total_evidence_files_sealed": len(all_logs),
                "chain_head_hash": chain_audit["chain_head_hash"],
                "chain_status": chain_audit["status"],
                "signature_alg": chain_audit["signature_alg"],
                "key_mode": chain_audit["key_mode"],
                "chain_entries": chain_audit["total_entries"],
                "ledger_hashes": all_logs,
            },
            "verification_instructions": {
                "master_seal": "Canonicalize this JSON without 'master_cryptographic_seal_sha256' (sort_keys=True) and compute SHA-256.",
                "custody_chain": "Call ChainOfCustody.verify_chain() or GET /api/v1/custody/chain/verify to confirm every prev_entry_hash link and officer signature.",
                "key_mode_notice": "DEV_EPHEMERAL keys are generated per process for development; set FORENSIX_ED25519_PRIVATE_KEY_HEX or FORENSIX_HMAC_SECRET in production.",
            },
            "pillar_1_bpa_reconstruction": bpa_summary or {},
            "pillar_2_footprint_matching": footprint_summary or {},
            "pillar_3_spatial_evidence_graph": graph_summary or {},
            "court_certification_statement": (
                "I hereby certify under penalty of perjury that the algorithmic calculations, "
                "physics-informed 3D back-projections, deep metric embeddings, and SHA-256 binary "
                "checksums contained within this report were generated via edge-validated, tamper-evident "
                "ForensiX execution pipelines without manual intervention."
            ),
        }

        report_json_str = json.dumps(report_body, sort_keys=True)
        report_seal = hashlib.sha256(report_json_str.encode("utf-8")).hexdigest()
        report_body["master_cryptographic_seal_sha256"] = report_seal
        return report_body

    def simulate_evidence_tamper(self, evidence_id: str, original_bytes: bytes) -> Dict[str, Any]:
        """Alter 1 byte of raw payload, re-hash, and demonstrate real-time audit mismatch detection."""
        if not original_bytes:
            original_bytes = b"SAMPLE_FORENSIX_CRIME_SCENE_EVIDENCE_PAYLOAD_BINARY_DATA"

        tampered_bytes = bytearray(original_bytes)
        if len(tampered_bytes) > 10:
            tampered_bytes[10] ^= 0xFF
        else:
            tampered_bytes.extend(b"_TAMPERED_MODIFICATION")

        verify_result = self.custody.verify_evidence(evidence_id, bytes(tampered_bytes))
        return {
            "evidence_id": evidence_id,
            "simulation": "ACTIVE_TAMPER_INJECTION",
            "original_sha256": verify_result.get("expected_hash"),
            "tampered_sha256": verify_result.get("computed_hash"),
            "audit_status": verify_result.get("status"),
            "tamper_detected": not verify_result.get("verified", False),
            "message": "ALERT: Cryptographic tampering detected! SHA-256 hash mismatch between file payload and immutable ledger.",
            "verification_details": verify_result,
        }
