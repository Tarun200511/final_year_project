import unittest
import urllib.request
import urllib.parse
import json

class TestLawEnforcementReadiness(unittest.TestCase):
    def setUp(self):
        self.base_url = "http://localhost:8000/api/v1"

    def test_judicial_warrant_certificate(self):
        res = urllib.request.urlopen(f"{self.base_url}/warrant/CASE-2026-001")
        data = json.loads(res.read().decode())
        self.assertEqual(data["warrant_number"], "WRT-2026-9904-SF")
        self.assertIn("Marcus Vance", data["issuing_judge"])
        self.assertEqual(data["status"], "JUDICIALLY_VERIFIED_AND_SEALED")
        print("TEST PASSED: Judicial Search Warrant Certificate Verified.")

    def test_digital_officer_signature_signoff(self):
        payload = urllib.parse.urlencode({
            "case_id": "CASE-2026-001",
            "investigator_id": "DET-INV-8802-DEF",
            "signature_b64": "data:image/png;base64,iVBORw0KGgoAAAANSUhEUgAAAAEAAAABCAYAAAAfFcSJAAAADUlEQVR42mNk+M9QDwADhgGAWjR9awAAAABJRU5ErkJggg=="
        }).encode("utf-8")

        req = urllib.request.Request(f"{self.base_url}/evidence/sign_off", data=payload, method="POST")
        res = urllib.request.urlopen(req)
        data = json.loads(res.read().decode())
        self.assertEqual(data["status"], "CASE_DIGITALLY_SIGNED_AND_SEALED")
        self.assertEqual(data["court_admissibility_status"], "FOURTH_AMENDMENT_JUDICIALLY_CERTIFIED")
        print("TEST PASSED: Digital Officer Signature Sign-Off & Cryptographic Sealing Verified.")

if __name__ == "__main__":
    unittest.main()
