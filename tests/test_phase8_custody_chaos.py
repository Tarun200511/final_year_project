import os
import tempfile
from concurrent.futures import ThreadPoolExecutor

from cryptography.hazmat.primitives.asymmetric.ed25519 import Ed25519PrivateKey
from cryptography.hazmat.primitives.serialization import Encoding, NoEncryption, PrivateFormat

from app.ai.grounded_agent import GroundedAgent
from app.core.custody import ChainOfCustody
from app.core.db import get_connection, init_schema
from app.core.pdf_report import PDFReportGenerator
from app.core.report_generator import ReportGenerator
from app.core.signing import OfficerSigner


def test_hash_chain_mid_row_mutation_and_deletion_detection():
    with tempfile.TemporaryDirectory() as tmpdir:
        db_path = os.path.join(tmpdir, "chain.db")
        custody = ChainOfCustody(db_path=db_path)

        for i in range(5):
            custody.register_evidence(f"EV-CH-{i}", f"f{i}.bin", f"payload-{i}".encode(), investigator_id="INV-1")

        ok = custody.verify_chain()
        assert ok["valid"] is True
        assert ok["status"] == "VERIFIED"
        assert ok["total_entries"] == 5
        assert ok["key_mode"] == "DEV_EPHEMERAL"

        # 1. Tamper mid-ledger row payload_sha256 directly in SQLite
        with get_connection(db_path) as conn:
            conn.execute("UPDATE custody_chain SET payload_sha256 = ? WHERE seq = 3", ("f" * 64,))

        tampered = custody.verify_chain()
        assert tampered["valid"] is False
        assert tampered["status"] == "TAMPER_DETECTED"
        assert tampered["broken_seq"] == 3

        # 2. Restore? Better: build clean DB and test signature corruption + row deletion
        db2 = os.path.join(tmpdir, "chain_sig.db")
        cust2 = ChainOfCustody(db_path=db2)
        for i in range(4):
            cust2.register_evidence(f"EV-SIG-{i}", f"s{i}.bin", f"sig-{i}".encode())

        with get_connection(db2) as conn:
            conn.execute("UPDATE custody_chain SET signature_b64 = 'AAAA' WHERE seq = 2")
        bad_sig = cust2.verify_chain()
        assert bad_sig["valid"] is False
        assert bad_sig["broken_seq"] == 2
        assert "signature" in bad_sig["reason"].lower()

        db3 = os.path.join(tmpdir, "chain_del.db")
        cust3 = ChainOfCustody(db_path=db3)
        for i in range(4):
            cust3.register_evidence(f"EV-DEL-{i}", f"d{i}.bin", f"del-{i}".encode())
        with get_connection(db3) as conn:
            conn.execute("DELETE FROM custody_chain WHERE seq = 2")
        bad_del = cust3.verify_chain()
        assert bad_del["valid"] is False
        assert bad_del["broken_seq"] == 3
        assert "prev_entry_hash" in bad_del["reason"]


def test_concurrent_wal_writes_and_chain_integrity():
    with tempfile.TemporaryDirectory() as tmpdir:
        db_path = os.path.join(tmpdir, "wal_soak.db")
        custody = ChainOfCustody(db_path=db_path)

        def _writer(tid: int) -> int:
            local = ChainOfCustody(db_path=db_path, signer=custody.signer)
            for j in range(3):
                local.register_evidence(
                    f"EV-T{tid}-{j}",
                    f"t{tid}_{j}.bin",
                    f"thread-{tid}-item-{j}".encode(),
                    investigator_id=f"INV-{tid}",
                )
            return 3

        with ThreadPoolExecutor(max_workers=8) as pool:
            counts = list(pool.map(_writer, range(8)))

        assert sum(counts) == 24
        chain_res = custody.verify_chain()
        assert chain_res["valid"] is True, chain_res["reason"]
        assert chain_res["total_entries"] == 24

        # Confirm WAL journal mode active
        with get_connection(db_path) as conn:
            mode = conn.execute("PRAGMA journal_mode").fetchone()[0]
            assert mode.lower() == "wal"


def test_officer_signer_env_ed25519_and_hmac():
    # Ed25519 ENV_KEY mode
    priv = Ed25519PrivateKey.generate()
    priv_hex = priv.private_bytes(Encoding.Raw, PrivateFormat.Raw, NoEncryption()).hex()
    s_ed = OfficerSigner(ed25519_private_key_hex=priv_hex)
    assert s_ed.algorithm == "Ed25519"
    assert s_ed.key_mode == "ENV_KEY"
    sig = s_ed.sign(b"chain-entry-hash")
    assert s_ed.verify(b"chain-entry-hash", sig["signature_b64"], "Ed25519", sig["public_key_hex"]) is True
    assert s_ed.verify(b"tampered-entry", sig["signature_b64"], "Ed25519", sig["public_key_hex"]) is False

    # HMAC-SHA256 ENV_KEY mode
    s_hm = OfficerSigner(hmac_secret="test-only-hmac-key-material")
    assert s_hm.algorithm == "HMAC-SHA256"
    assert s_hm.key_mode == "ENV_KEY"
    sig_h = s_hm.sign(b"chain-entry-hash")
    assert s_hm.verify(b"chain-entry-hash", sig_h["signature_b64"], "HMAC-SHA256") is True
    assert s_hm.verify(b"other-hash", sig_h["signature_b64"], "HMAC-SHA256") is False


def test_grounded_agent_llm_timeout_and_missing_model_degradation():
    with tempfile.TemporaryDirectory() as tmpdir:
        db_path = os.path.join(tmpdir, "agent_chaos.db")
        init_schema(db_path)
        agent = GroundedAgent(
            db_path=db_path,
            llm_base_url="http://127.0.0.1:1",  # unreachable dead port
            llm_api_key="dummy-test-key",
            llm_model="nonexistent-model",
        )
        ans = agent.query("What is the punishment for murder under IPC 302 BNS 103?")
        assert ans.status == "GROUNDED"
        assert ans.provider_mode == "extractive"
        assert len(ans.citations) >= 1

        refusal = agent.query("What does IPC Section 999 say?")
        assert refusal.status == "INSUFFICIENT_EVIDENCE"


def test_report_and_pdf_qr_chain_head_round_trip():
    with tempfile.TemporaryDirectory() as tmpdir:
        db_path = os.path.join(tmpdir, "report_chain.db")
        custody = ChainOfCustody(db_path=db_path)
        custody.register_evidence("EV-RPT-1", "a.jpg", b"alpha-bytes")
        custody.register_evidence("EV-RPT-2", "b.jpg", b"beta-bytes")

        rep_gen = ReportGenerator(custody)
        json_rep = rep_gen.compile_court_report("CASE-2026-005", "INV-5502-MUM")
        audit = json_rep["chain_of_custody_audit"]
        assert audit["chain_status"] == "VERIFIED"
        assert audit["chain_head_hash"] == custody.verify_chain()["chain_head_hash"]
        assert "verification_instructions" in json_rep
        assert json_rep["master_cryptographic_seal_sha256"]

        pdf_gen = PDFReportGenerator()
        case_meta = {"title": "Mumbai Test", "location": "CSMT", "gps_coordinates": "18.94, 72.83", "investigator": "INV-5502-MUM", "date": "2026-08-03"}
        warrant = {"warrant_number": "WRT-2026-5502-MUM", "status": "JUDICIALLY_VERIFIED_AND_SEALED", "issuing_judge": "Hon. A. Deshmukh", "court_jurisdiction": "Mumbai", "seizure_scope": "Swabs"}
        pdf_bytes, meta = pdf_gen.generate_pdf_certificate(
            "CASE-2026-005",
            case_meta,
            warrant,
            custody.get_all_records(),
            chain_audit=custody.verify_chain(),
        )
        assert pdf_bytes.startswith(b"%PDF-")
        assert meta["chain_head_hash"] == audit["chain_head_hash"]
        assert f"HEAD={audit['chain_head_hash'][:16]}" in meta["qr_payload"]
        assert "SIG=VERIFIED" in meta["qr_payload"]
        assert f"KEY={audit['key_mode']}" in meta["qr_payload"]
        qr_bytes, mime = pdf_gen.generate_qr_image(meta["qr_payload"])
        assert mime in ("image/png", "image/svg+xml") and len(qr_bytes) > 200
