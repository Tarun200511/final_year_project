import unittest
import urllib.request
import json

class TestAllCaseScenarios(unittest.TestCase):
    def setUp(self):
        self.base_url = "http://localhost:8000/api/v1"

    def test_case_001_nightclub(self):
        res = urllib.request.urlopen(f"{self.base_url}/cases/CASE-2026-001")
        data = json.loads(res.read().decode())
        self.assertEqual(data["case_metadata"]["case_id"], "CASE-2026-001")
        self.assertGreater(data["pillar_1_bpa"]["droplet_count"], 0)
        self.assertTrue(data["pillar_1_bpa"]["annotated_image_url"].startswith("data:image/png;base64,"))
        print(f"TEST PASSED: Scenario 1 (CASE-2026-001 - {data['pillar_1_bpa']['droplet_count']} droplets).")

    def test_case_002_vault(self):
        res = urllib.request.urlopen(f"{self.base_url}/cases/CASE-2026-002")
        data = json.loads(res.read().decode())
        self.assertEqual(data["case_metadata"]["case_id"], "CASE-2026-002")
        self.assertGreater(data["pillar_1_bpa"]["droplet_count"], 0)
        self.assertEqual(data["case_metadata"]["surface_type"], "horizontal_floor")
        print(f"TEST PASSED: Scenario 2 (CASE-2026-002 - {data['pillar_1_bpa']['droplet_count']} droplets).")

    def test_case_003_warehouse(self):
        res = urllib.request.urlopen(f"{self.base_url}/cases/CASE-2026-003")
        data = json.loads(res.read().decode())
        self.assertEqual(data["case_metadata"]["case_id"], "CASE-2026-003")
        self.assertGreater(data["pillar_1_bpa"]["droplet_count"], 0)
        print(f"TEST PASSED: Scenario 3 (CASE-2026-003 - {data['pillar_1_bpa']['droplet_count']} droplets).")

    def test_case_004_breakin(self):
        res = urllib.request.urlopen(f"{self.base_url}/cases/CASE-2026-004")
        data = json.loads(res.read().decode())
        self.assertEqual(data["case_metadata"]["case_id"], "CASE-2026-004")
        self.assertIn("sha256_hash", data["custody_ledger_summary"][0])
        print("TEST PASSED: Scenario 4 (CASE-2026-004 Suburban Break-In Tamper Alert).")

if __name__ == "__main__":
    unittest.main()
