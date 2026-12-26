import hashlib
import os
import tempfile
from unittest.mock import patch

import cv2
import numpy as np
import pytest

from app.ai.alpr import ALPRMatcher, normalize_plate_text
from app.ai.face_engine import (
    FaceIntelligenceEngine,
    assess_face_quality,
    compute_cosine_similarity,
)
from app.core.db import get_connection, init_schema


def test_face_engine_status_and_no_face_rejection():
    with tempfile.TemporaryDirectory() as tmpdir:
        db_path = os.path.join(tmpdir, "face_test.db")
        engine = FaceIntelligenceEngine(db_path=db_path)

        assert engine.status in ("READY", "DEGRADED_DETECT_ONLY", "UNAVAILABLE")

        blank = np.full((320, 320, 3), 240, dtype=np.uint8)
        res = engine.detect_faces(blank, case_id="CASE-2026-001", source_evidence_id="EV-BLANK")
        assert res["faces_detected"] == 0
        assert res["faces"] == []
        assert res["status"] == "NO_FACE_DETECTED"
        assert res["requires_human_verification"] is True
        assert res["citations"][0]["status"] == "UNAVAILABLE"

        # Comparison on no-face images must NOT fabricate similarity
        cmp_res = engine.compare_faces(blank, blank, case_id="CASE-2026-001")
        assert cmp_res["cosine_similarity"] is None
        assert cmp_res["requires_human_verification"] is True
        assert "image_a_no_face_detected" in cmp_res["quality_warnings"]


def test_blurry_and_low_res_quality_gating():
    # Sharp checkerboard-like high-contrast crop passes blur + size check
    sharp = np.zeros((128, 128, 3), dtype=np.uint8)
    for y in range(0, 128, 8):
        for x in range(0, 128, 8):
            if ((x // 8) + (y // 8)) % 2 == 0:
                sharp[y : y + 8, x : x + 8] = (200, 200, 200)
    q_sharp = assess_face_quality(sharp, blur_threshold=80.0, min_face_px=64)
    assert q_sharp["quality_passed"] is True
    assert q_sharp["warnings"] == []

    # Heavily blurred crop fails quality gate
    blurry = cv2.GaussianBlur(sharp, (31, 31), 15)
    q_blur = assess_face_quality(blurry, blur_threshold=80.0, min_face_px=64)
    assert q_blur["quality_passed"] is False
    assert any("blurry_image" in w for w in q_blur["warnings"])

    # Tiny crop fails resolution check
    tiny = sharp[:32, :32]
    q_tiny = assess_face_quality(tiny, blur_threshold=80.0, min_face_px=64)
    assert q_tiny["quality_passed"] is False
    assert any("low_resolution" in w for w in q_tiny["warnings"])


def test_face_detection_crop_sha256_persistence_and_gallery_isolation():
    with tempfile.TemporaryDirectory() as tmpdir:
        db_path = os.path.join(tmpdir, "face_persist.db")
        init_schema(db_path)
        engine = FaceIntelligenceEngine(db_path=db_path)

        # Build a sharp synthetic texture image and stub detector bbox cleanly so test is deterministic
        img = np.zeros((240, 240, 3), dtype=np.uint8)
        for y in range(0, 240, 8):
            for x in range(0, 240, 8):
                if ((x // 8) + (y // 8)) % 2 == 0:
                    img[y : y + 8, x : x + 8] = (190, 190, 190)

        class _StubCascade:
            def empty(self):
                return False

            def detectMultiScale(self, *args, **kwargs):
                return np.array([[40, 40, 128, 128]])

        engine._insight_app = None
        engine._haar = _StubCascade()
        engine.status = "DEGRADED_DETECT_ONLY"
        engine.backend = "opencv_haar"

        det = engine.detect_faces(
            img,
            case_id="CASE-2026-005",
            source_evidence_id="EV-SRC-005",
            source_sha256="c" * 64,
        )
        assert det["faces_detected"] == 1
        face = det["faces"][0]
        assert face["embedding"] is None  # NEVER fabricate embeddings in degraded mode
        assert face["embedding_available"] is False
        assert len(face["crop_sha256"]) == 64

        # Confirm persisted row in SQLite face_detections
        with get_connection(db_path) as conn:
            row = conn.execute(
                "SELECT detection_id, crop_sha256, embedding_json FROM face_detections WHERE detection_id = ?",
                (face["detection_id"],),
            ).fetchone()
            assert row is not None
            assert row["crop_sha256"] == face["crop_sha256"]
            assert row["embedding_json"] is None

        # Compare must return cosine_similarity=None and requires_human_verification=True
        cmp_res = engine.compare_faces(img, img, case_id="CASE-2026-005")
        assert cmp_res["cosine_similarity"] is None
        assert cmp_res["requires_human_verification"] is True
        assert "embeddings_unavailable_manual_review_required" in cmp_res["quality_warnings"]

        # Consent gate rejects opt-out enrollment
        with pytest.raises(ValueError, match="consent"):
            engine.enroll_face("CASE-2026-005", "Subject A", img, consent_confirmed=False)

        # Opt-in enrollment persists strictly under CASE-2026-005
        enrolled = engine.enroll_face(
            case_id="CASE-2026-005",
            subject_label="Subject A",
            img_bgr=img,
            consent_confirmed=True,
            enrolled_by="INV-5502-MUM",
        )
        assert enrolled["crop_sha256"] == face["crop_sha256"]
        assert enrolled["requires_human_verification"] is True
        assert len(engine.list_gallery("CASE-2026-005")) == 1
        assert len(engine.list_gallery("CASE-2026-001")) == 0

        # Blurry enrollment rejected by quality gate
        blurry_img = cv2.GaussianBlur(img, (31, 31), 15)
        with pytest.raises(ValueError, match="quality gate"):
            engine.enroll_face("CASE-2026-005", "Subject B", blurry_img, consent_confirmed=True)


def test_face_embedding_comparison_math():
    res_same = FaceIntelligenceEngine.compare_embeddings([1.0, 0.0, 0.0], [1.0, 0.0, 0.0])
    assert res_same["cosine_similarity"] == 1.0
    assert res_same["requires_human_verification"] is True

    res_orth = FaceIntelligenceEngine.compare_embeddings([1.0, 0.0], [0.0, 1.0], quality_warnings=["blurry_image"])
    assert res_orth["cosine_similarity"] == 0.0
    assert res_orth["requires_human_verification"] is True
    assert "blurry_image" in res_orth["quality_warnings"]


def test_alpr_fallback_and_registry_join():
    matcher = ALPRMatcher()
    sample = np.full((300, 500, 3), 120, dtype=np.uint8)

    if matcher.ocr_engine == "none":
        res = matcher.recognize_getaway_vehicle(sample)
        assert res["status"] == "OCR_UNAVAILABLE"
        assert res["plate_text"] is None
        assert res["license_plate_number"] is None
        assert res["ocr_confidence"] == 0.0
        assert res["ocr_confidence_percent"] == 0.0
        assert res["ocr_engine"] == "none"
        assert res["registry_match"] is False
        assert res["match_source"] == "unmatched"
        assert res["vehicle_classification"] is None

    # Secondary registry join works cleanly when OCR returns real text
    assert normalize_plate_text("7xyz-982") == "7XYZ982"
    matched = matcher.lookup_registry("7xyz-982")
    assert matched["registry_match"] is True
    assert matched["match_source"] == "ocr_registry_join"
    assert matched["vehicle_classification"]["make_model"] == "Dodge Charger Pursuit"

    unmatched = matcher.lookup_registry("MH14XX9911")
    assert unmatched["registry_match"] is False
    assert unmatched["match_source"] == "unmatched"
    assert unmatched["vehicle_classification"] is None


def test_phase3_api_contract():
    try:
        from fastapi.testclient import TestClient
        from app.main import app
    except Exception as exc:
        pytest.skip(f"FastAPI app import blocked by environment dependency: {exc}")

    client = TestClient(app)
    res_gal = client.get("/api/v1/face/gallery/CASE-2026-005")
    assert res_gal.status_code == 200
    assert res_gal.json()["requires_human_verification"] is True

    res_alpr = client.post("/api/v1/alpr/recognize")
    assert res_alpr.status_code == 200
    data = res_alpr.json()
    assert "plate_text" in data
    assert "ocr_engine" in data
    assert "registry_match" in data
    assert "match_source" in data
    assert "citations" in data
