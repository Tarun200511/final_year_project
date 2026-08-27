import unittest
import urllib.request
import json

class TestDossierAndTacticalHUD(unittest.TestCase):
    def setUp(self):
        self.base_url = "http://localhost:8000/api/v1"

    def test_case_dossier_pathology_and_telemetry(self):
        res = urllib.request.urlopen(f"{self.base_url}/cases/CASE-2026-001")
        data = json.loads(res.read().decode())
        meta = data["case_metadata"]

        self.assertIn("pathology", meta)
        self.assertIn("ballistics_dossier", meta)
        self.assertIn("environmental_telemetry", meta)
        self.assertEqual(meta["pathology"]["blood_type"], "O Positive (O+)")
        self.assertGreater(meta["environmental_telemetry"]["ambient_temperature_c"], 10.0)

        print("TEST PASSED: Comprehensive Forensic Intelligence Case Dossier (Pathology, Ballistics, Environmental Telemetry).")

    def test_tactical_hud_annotations(self):
        res = urllib.request.urlopen(f"{self.base_url}/cases/CASE-2026-001")
        data = json.loads(res.read().decode())
        bpa_url = data["pillar_1_bpa"]["annotated_image_url"]

        self.assertTrue(bpa_url.startswith("data:image/png;base64,"))
        self.assertGreater(len(bpa_url), 5000)

        print("TEST PASSED: High-Tech Tactical HUD 2D Bloodstain Annotation Overlay.")

if __name__ == "__main__":
    unittest.main()
