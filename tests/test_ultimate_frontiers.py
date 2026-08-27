import unittest
import urllib.request
import json

class TestUltimateFrontiers(unittest.TestCase):
    def setUp(self):
        self.base_url = "http://localhost:8000/api/v1"

    def test_alpr_vehicle_recognition(self):
        req = urllib.request.Request(f"{self.base_url}/alpr/recognize", data=b"", method="POST")
        res = urllib.request.urlopen(req)
        data = json.loads(res.read().decode())

        self.assertEqual(data["license_plate_number"], "7XYZ982")
        self.assertEqual(data["vehicle_classification"]["make_model"], "Dodge Charger Pursuit")
        self.assertGreater(data["ocr_confidence_percent"], 90.0)
        print("TEST PASSED: AI Automatic License Plate Recognition & Getaway Vehicle Reconnaissance Verified.")

    def test_pdf_master_court_certificate(self):
        res = urllib.request.urlopen(f"{self.base_url}/evidence/pdf_certificate/CASE-2026-001")
        html_content = res.read().decode()

        self.assertIn("FORENSIX MASTER COURT FORENSIC CERTIFICATE", html_content)
        self.assertIn("WRT-2026-9904-SF", html_content)
        self.assertIn("VERIFIED", html_content)
        print("TEST PASSED: Master Court PDF Certificate Generator Verified.")

if __name__ == "__main__":
    unittest.main()
