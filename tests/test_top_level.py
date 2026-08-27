import unittest
import urllib.request
import urllib.parse
import json
from app.ai.ballistics import BallisticsEngine
from app.ai.profiler import SuspectProfilerEngine

class TestTopLevelEngine(unittest.TestCase):
    def setUp(self):
        self.ballistics = BallisticsEngine()
        self.profiler = SuspectProfilerEngine()
        self.base_url = "http://localhost:8000/api/v1"

    def test_ballistics_engine_physics(self):
        res = self.ballistics.calculate_trajectory_3d(
            origin_3d_mm=(0.0, -400.0, 1200.0),
            target_3d_mm=(0.0, 200.0, 1150.0),
            calibre="9mm",
            muzzle_velocity_ms=380.0
        )
        self.assertEqual(res["calibre"], "9mm")
        self.assertGreater(res["flight_distance_m"], 0.5)
        self.assertIn("casing_ejection_zone", res)
        self.assertEqual(res["casing_ejection_zone"]["probability_confidence"], 0.92)
        print("TEST PASSED: 3D Ballistics Trajectory & Casing Dispersal Physics.")

    def test_suspect_profiler_anthropometrics(self):
        res = self.profiler.generate_suspect_profile(
            shoe_length_mm=305.0,
            tread_wear_percent=46.12,
            bpa_impact_velocity_ms=2.8
        )
        profile = res["biometric_profile_summary"]
        self.assertAlmostEqual(profile["estimated_height_cm"], 201.3, delta=1.0)
        self.assertEqual(profile["assailant_physical_force_rating"], "HIGH")
        self.assertGreater(profile["minimum_assailant_force_n"], 100.0)
        print(f"TEST PASSED: AI Suspect Profiler (Height {profile['estimated_height_imperial']}, Weight {profile['estimated_weight_kg']}kg).")

    def test_api_integration(self):
        # 1. Fetch CASE-2026-001
        res = urllib.request.urlopen(f"{self.base_url}/cases/CASE-2026-001")
        data = json.loads(res.read().decode())
        self.assertIn("pillar_5_ballistics", data)
        self.assertIn("pillar_6_suspect_profiler", data)

        # 2. Test Ballistics Endpoint
        body = urllib.parse.urlencode({'calibre': '9mm', 'muzzle_velocity': 380.0}).encode()
        req = urllib.request.Request(f"{self.base_url}/ballistics/analyze", data=body, method='POST')
        b_res = urllib.request.urlopen(req)
        b_data = json.loads(b_res.read().decode())
        self.assertEqual(b_data["calibre"], "9mm")

        # 3. Test Profiler Endpoint
        p_body = urllib.parse.urlencode({'shoe_length_mm': 305.0, 'tread_wear_percent': 46.12}).encode()
        p_req = urllib.request.Request(f"{self.base_url}/profiler/generate", data=p_body, method='POST')
        p_res = urllib.request.urlopen(p_req)
        p_data = json.loads(p_res.read().decode())
        self.assertIn("biometric_profile_summary", p_data)

        print("TEST PASSED: Multi-Modal Top-Level REST Endpoints Integration.")

if __name__ == "__main__":
    unittest.main()
