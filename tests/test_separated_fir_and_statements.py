import unittest
import urllib.request
import urllib.parse
import json

class TestSeparatedFIRAndStatements(unittest.TestCase):
    def setUp(self):
        self.base_url = "http://localhost:8000/api/v1"

    def test_record_crpc_statement(self):
        payload = urllib.parse.urlencode({
            "case_id": "CASE-2026-001",
            "deponent_name": "Ramesh Verma",
            "deponent_role": "EYE_WITNESS_SECURITY_GUARD",
            "legal_type": "CRPC_161_POLICE_EXAMINATION",
            "statement_text": "I witnessed suspect wearing black tactical boots flee towards east alley exit holding a fixed blade knife.",
            "recording_officer": "INV-8802-DEF"
        }).encode("utf-8")

        req = urllib.request.Request(f"{self.base_url}/legal/statement/record", data=payload, method="POST")
        res = urllib.request.urlopen(req)
        data = json.loads(res.read().decode())

        self.assertEqual(data["status"], "STATEMENT_RECORDED_AND_SEALED")
        self.assertIn("sha256_hash", data["statement"])
        print("TEST PASSED: CrPC Sec 161/164 Statement Recording & SHA-256 Hash Sealing.")

    def test_list_statements_by_case(self):
        res = urllib.request.urlopen(f"{self.base_url}/legal/statement/list/CASE-2026-001")
        data = json.loads(res.read().decode())

        self.assertEqual(data["case_id"], "CASE-2026-001")
        self.assertGreater(len(data["statements"]), 0)
        print("TEST PASSED: CrPC Statement Ledger Retrieval Endpoint.")

    def test_decoupled_fir_recommendation(self):
        payload = urllib.parse.urlencode({
            "incident_description": "Suspect cut vault door using thermal lance and stolen gold bullion."
        }).encode("utf-8")

        req = urllib.request.Request(f"{self.base_url}/legal/recommend_fir", data=payload, method="POST")
        res = urllib.request.urlopen(req)
        data = json.loads(res.read().decode())

        self.assertIn("recommended_sections", data)
        print("TEST PASSED: Decoupled Official FIR Form 1 Recommendation Engine.")

if __name__ == "__main__":
    unittest.main()
