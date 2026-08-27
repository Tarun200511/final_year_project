import pytest
import numpy as np
import cv2
import os
import json
from app.ai.bpa import BloodstainAnalyzer
from app.ai.footprint import FootprintMatcher
from app.ai.evidence_graph import EvidenceGraphEngine
from app.core.custody import ChainOfCustody
from app.core.report_generator import ReportGenerator

DATA_DIR = os.path.join(os.path.dirname(__file__), "..", "app", "data")

def test_bpa_fluid_dynamics_and_3d_ao():
    analyzer = BloodstainAnalyzer()
    img_path = os.path.join(DATA_DIR, "sample_bloodstain_spatter.jpg")
    assert os.path.exists(img_path), "Sample bloodstain image missing"

    img_bgr = cv2.imread(img_path)
    res = analyzer.process_spatter_image(img_bgr)

    assert "droplets" in res
    assert len(res["droplets"]) > 0
    assert "fluid_summary" in res
    assert res["fluid_summary"]["total_spatter_volume_ul"] > 0.0

    ao = res["area_of_origin_3d"]
    assert ao["status"] == "COMPUTED_SUCCESS"
    assert len(ao["origin_3d_mm"]) == 3
    print("\n[TEST PASSED] BPA Fluid Dynamics & 3D Origin:", ao["origin_3d_mm"], "Volume uL:", res["fluid_summary"]["total_spatter_volume_ul"])

def test_footprint_gabor_tuning_and_wear_defects():
    matcher = FootprintMatcher()
    img_path = os.path.join(DATA_DIR, "sample_latent_footprint.jpg")
    assert os.path.exists(img_path)

    img_bgr = cv2.imread(img_path)
    res = matcher.match_latent_print(img_bgr, top_k=3, clip_limit=3.0, gabor_sigma=5.0)

    assert res["query_embedding_dim"] == 512
    assert len(res["top_matches"]) > 0
    assert "tread_wear_and_defects" in res
    top = res["top_matches"][0]
    assert top["similarity_score"] > 50.0
    print("\n[TEST PASSED] Footprint Matcher with Dynamic Gabor & Wear Defects:", top["brand"], f"({top['similarity_score']}%) Wear %:", res["tread_wear_and_defects"]["wear_degradation_percent"])

def test_evidence_spatial_graph_and_timeline():
    graph_engine = EvidenceGraphEngine()
    img_path = os.path.join(DATA_DIR, "sample_crime_scene.jpg")
    assert os.path.exists(img_path)

    img_bgr = cv2.imread(img_path)
    detections = graph_engine.detect_objects(img_bgr)
    assert len(detections) > 0

    graph = graph_engine.construct_spatial_graph(detections)
    assert "nodes" in graph
    assert "edges" in graph
    assert "event_reconstruction_timeline" in graph
    print("\n[TEST PASSED] Spatial Evidence Graph & Sequence Timeline:", len(graph["event_reconstruction_timeline"]), "Events")

def test_court_report_and_tamper_simulator():
    custody = ChainOfCustody(db_path=os.path.join(DATA_DIR, "test_custody.db"))
    report_gen = ReportGenerator(custody)
    test_bytes = b"FORENSIX_NEXT_GEN_EVIDENCE_PAYLOAD"

    record = custody.register_evidence(
        evidence_id="EV-ADV-001",
        filename="test_adv.bin",
        file_bytes=test_bytes,
        investigator_id="INV-LEAD-01"
    )

    report = report_gen.compile_court_report(case_id="FX-CASE-99", investigator_id="INV-LEAD-01")
    assert "master_cryptographic_seal_sha256" in report
    assert report["case_id"] == "FX-CASE-99"

    tamper_res = report_gen.simulate_evidence_tamper("EV-ADV-001", test_bytes)
    assert tamper_res["tamper_detected"] is True
    assert tamper_res["audit_status"] == "TAMPER_DETECTED"
    print("\n[TEST PASSED] Court Report Compiler & Evidence Tamper Simulator verified!")

if __name__ == "__main__":
    test_bpa_fluid_dynamics_and_3d_ao()
    test_footprint_gabor_tuning_and_wear_defects()
    test_evidence_spatial_graph_and_timeline()
    test_court_report_and_tamper_simulator()
