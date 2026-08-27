import unittest
import urllib.request
import urllib.parse
import json

class TestIndianLegalFIRModule(unittest.TestCase):
    def setUp(self):
        self.base_url = "http://localhost:8000/api/v1"

    def test_recommend_fir_robbery_and_assault(self):
        payload = urllib.parse.urlencode({
            "incident_description": "Suspect forced open vault door using thermal lance, stole gold bullion, and assaulted security officer with fixed blade knife causing deep arterial laceration."
        }).encode("utf-8")

        req = urllib.request.Request(f"{self.base_url}/legal/recommend_fir", data=payload, method="POST")
        res = urllib.request.urlopen(req)
        data = json.loads(res.read().decode())

        self.assertEqual(data["overall_classification"]["cognizable_status"], "COGNIZABLE (Police May Arrest Without Warrant)")
        self.assertEqual(data["overall_classification"]["bail_status"], "NON-BAILABLE (Bail Mandate of Court)")
        
        top_sec_names = [s["ipc_section"] for s in data["recommended_sections"]]
        self.assertTrue(any("392" in s or "307" in s or "457" in s for s in top_sec_names))
        print("TEST PASSED: Indian FIR Recommender - Robbery & Assault (IPC 392/397 / BNS 309).")

    def test_recommend_fir_house_breakin(self):
        payload = urllib.parse.urlencode({
            "incident_description": "Suspect broke residence window glass at night, entered living room, stole jewellery, and fled egress route."
        }).encode("utf-8")

        req = urllib.request.Request(f"{self.base_url}/legal/recommend_fir", data=payload, method="POST")
        res = urllib.request.urlopen(req)
        data = json.loads(res.read().decode())

        top_sec_names = [s["ipc_section"] for s in data["recommended_sections"]]
        self.assertTrue(any("457" in s or "380" in s for s in top_sec_names))
        print("TEST PASSED: Indian FIR Recommender - House-Trespass & Theft (IPC 457/380 / BNS 331).")

    def test_search_legal_library(self):
        res = urllib.request.urlopen(f"{self.base_url}/legal/search?query=302")
        data = json.loads(res.read().decode())
        self.assertGreater(len(data["results"]), 0)
        self.assertIn("Murder", data["results"][0]["title"])
        print("TEST PASSED: IPC / BNS Legal Library Search Endpoint.")

if __name__ == "__main__":
    unittest.main()
