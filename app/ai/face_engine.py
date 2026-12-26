import hashlib
import json
import os
import time
import uuid
from typing import Any, Dict, List, Literal, Optional, Tuple

import cv2
import numpy as np

from app.core.db import DEFAULT_DB_PATH, get_connection, init_schema
from app.core.schemas import EvidenceCitation
from app.core.compute_runtime import QUALITY_THRESHOLDS, select_execution_provider

EngineStatus = Literal["READY", "DEGRADED_DETECT_ONLY", "UNAVAILABLE"]


def assess_face_quality(
    crop_bgr: np.ndarray,
    blur_threshold: float = 80.0,
    min_face_px: int = 64,
) -> Dict[str, Any]:
    """Evaluate blur (Laplacian variance), resolution, exposure, and simple occlusion heuristics."""
    if crop_bgr is None or crop_bgr.size == 0:
        return {
            "quality_passed": False,
            "blur_score": 0.0,
            "mean_intensity": 0.0,
            "std_intensity": 0.0,
            "crop_size": [0, 0],
            "occlusion_suspected": True,
            "warnings": ["empty_crop"],
        }

    h, w = crop_bgr.shape[:2]
    gray = cv2.cvtColor(crop_bgr, cv2.COLOR_BGR2GRAY) if len(crop_bgr.shape) == 3 else crop_bgr
    blur_score = float(cv2.Laplacian(gray, cv2.CV_64F).var())
    mean_intensity = float(np.mean(gray))
    std_intensity = float(np.std(gray))

    warnings: List[str] = []
    if h < min_face_px or w < min_face_px:
        warnings.append(f"low_resolution:{w}x{h}<{min_face_px}")
    if blur_score < blur_threshold:
        warnings.append(f"blurry_image:{blur_score:.1f}<{blur_threshold:.1f}")
    if mean_intensity < 35.0:
        warnings.append(f"underexposed:{mean_intensity:.1f}")
    elif mean_intensity > 235.0:
        warnings.append(f"overexposed:{mean_intensity:.1f}")

    # Simple occlusion heuristic: abnormally flat lower half relative to upper half
    occlusion_suspected = False
    if h >= 16:
        top_std = float(np.std(gray[: h // 2, :]))
        bot_std = float(np.std(gray[h // 2 :, :]))
        if top_std > 12.0 and bot_std < top_std * 0.25:
            occlusion_suspected = True
            warnings.append("lower_face_occlusion_suspected")

    return {
        "quality_passed": len(warnings) == 0,
        "blur_score": round(blur_score, 2),
        "mean_intensity": round(mean_intensity, 2),
        "std_intensity": round(std_intensity, 2),
        "crop_size": [int(w), int(h)],
        "occlusion_suspected": occlusion_suspected,
        "warnings": warnings,
    }


def _sha256_bytes(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()


def _encode_png_bytes(img_bgr: np.ndarray) -> bytes:
    ok, buf = cv2.imencode(".png", img_bgr)
    if not ok:
        return b""
    return bytes(buf.tobytes())


def align_crop_5pt(
    img_bgr: np.ndarray,
    landmarks_5pt: List[List[float]],
    out_size: int = 112,
) -> np.ndarray:
    """Align face crop to standard ArcFace 5-point reference coordinates."""
    ref = np.array(
        [
            [38.2946, 51.6963],
            [73.5318, 51.5014],
            [56.0252, 71.7366],
            [41.5493, 92.3655],
            [70.7299, 92.2041],
        ],
        dtype=np.float32,
    ) * (out_size / 112.0)
    src = np.array(landmarks_5pt, dtype=np.float32)
    M, _ = cv2.estimateAffinePartial2D(src, ref)
    if M is None:
        return cv2.resize(img_bgr, (out_size, out_size))
    return cv2.warpAffine(img_bgr, M, (out_size, out_size), borderValue=0)


def compute_cosine_similarity(vec_a: List[float], vec_b: List[float]) -> float:
    a = np.array(vec_a, dtype=np.float32)
    b = np.array(vec_b, dtype=np.float32)
    denom = float(np.linalg.norm(a) * np.linalg.norm(b))
    if denom == 0.0:
        return 0.0
    return round(float(np.dot(a, b) / denom), 4)


class FaceIntelligenceEngine:
    """
    Face Detection, Quality Gating, Aligned Cropping, Embedding Extraction &
    Opt-In Case-Scoped Gallery Persistence.

    Honesty guarantee:
    - Uses InsightFace + ONNX Runtime when installed and weights are available -> READY.
    - Falls back to OpenCV Haar detection only (NO fake embeddings/scores) -> DEGRADED_DETECT_ONLY.
    - Returns UNAVAILABLE if no detector backend is present.
    - Every comparison sets requires_human_verification=True.
    """

    def __init__(
        self,
        db_path: str = DEFAULT_DB_PATH,
        blur_threshold: Optional[float] = None,
        min_face_px: Optional[int] = None,
    ):
        self.db_path = os.path.abspath(db_path)
        self.blur_threshold = (
            float(blur_threshold)
            if blur_threshold is not None
            else QUALITY_THRESHOLDS["face_blur_threshold"]
        )
        self.min_face_px = (
            int(min_face_px)
            if min_face_px is not None
            else int(QUALITY_THRESHOLDS["face_min_px"])
        )
        self.provider_info = select_execution_provider(engine="insightface")
        self.execution_provider = self.provider_info["selected"]
        self.status: EngineStatus = "UNAVAILABLE"
        self.backend: str = "none"
        self.status_reason: str = ""
        self._insight_app = None
        self._haar = None

        init_schema(self.db_path)
        self._init_backends()

    def _init_backends(self) -> None:
        try:
            import onnxruntime  # noqa: F401
            from insightface.app import FaceAnalysis

            providers = (
                ["CUDAExecutionProvider", "CPUExecutionProvider"]
                if self.execution_provider in ("cuda", "tensorrt")
                else ["CPUExecutionProvider"]
            )
            app = FaceAnalysis(name="buffalo_l", providers=providers)
            app.prepare(ctx_id=-1, det_size=(640, 640))
            self._insight_app = app
            self.status = "READY"
            self.backend = "insightface"
            self.status_reason = "InsightFace + ONNX Runtime initialized."
            return
        except Exception as exc:
            self.status_reason = f"InsightFace/ONNX Runtime unavailable ({type(exc).__name__}); embeddings disabled."

        haar_path = os.path.join(cv2.data.haarcascades, "haarcascade_frontalface_default.xml")
        if os.path.isfile(haar_path):
            cascade = cv2.CascadeClassifier(haar_path)
            if not cascade.empty():
                self._haar = cascade
                self.status = "DEGRADED_DETECT_ONLY"
                self.backend = "opencv_haar"
                return

        self.status = "UNAVAILABLE"
        self.backend = "none"

    def _persist_detection(
        self,
        detection_id: str,
        case_id: Optional[str],
        source_evidence_id: Optional[str],
        source_sha256: Optional[str],
        crop_sha256: str,
        bbox: List[int],
        landmarks_5pt: Optional[List[List[float]]],
        quality: Dict[str, Any],
        status: str,
        embedding: Optional[List[float]],
    ) -> str:
        created_at = time.strftime("%Y-%m-%d %H:%M:%S UTC", time.gmtime())
        with get_connection(self.db_path) as conn:
            cursor = conn.cursor()
            cursor.execute(
                """
                INSERT INTO face_detections (
                    detection_id, case_id, source_evidence_id, source_sha256,
                    crop_sha256, bbox_json, landmarks_json, quality_json,
                    status, embedding_json, detector_backend, created_at
                ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
                """,
                (
                    detection_id,
                    case_id,
                    source_evidence_id,
                    source_sha256,
                    crop_sha256,
                    json.dumps(bbox),
                    json.dumps(landmarks_5pt) if landmarks_5pt is not None else None,
                    json.dumps(quality),
                    status,
                    json.dumps(embedding) if embedding is not None else None,
                    self.backend,
                    created_at,
                ),
            )
        return created_at

    def _crop_bbox(self, img_bgr: np.ndarray, bbox: List[int]) -> np.ndarray:
        h, w = img_bgr.shape[:2]
        x1, y1, x2, y2 = bbox
        x1 = max(0, min(w - 1, int(x1)))
        y1 = max(0, min(h - 1, int(y1)))
        x2 = max(x1 + 1, min(w, int(x2)))
        y2 = max(y1 + 1, min(h, int(y2)))
        return img_bgr[y1:y2, x1:x2]

    def detect_faces(
        self,
        img_bgr: np.ndarray,
        case_id: Optional[str] = None,
        source_evidence_id: Optional[str] = None,
        source_sha256: Optional[str] = None,
    ) -> Dict[str, Any]:
        """Detect faces, run quality checks, extract crops + SHA-256 hashes, and persist records."""
        if self.status == "UNAVAILABLE":
            cit = EvidenceCitation(
                source_id=source_evidence_id or (case_id or "FACE-ENGINE"),
                sha256=source_sha256,
                field_path="face_intelligence",
                status="UNAVAILABLE",
                note="No face detection backend installed.",
            )
            return {
                "engine_status": "UNAVAILABLE",
                "backend": self.backend,
                "status": "UNAVAILABLE",
                "status_reason": self.status_reason,
                "faces_detected": 0,
                "faces": [],
                "citations": [cit.model_dump()],
                "requires_human_verification": True,
            }

        if img_bgr is None or img_bgr.size == 0:
            cit = EvidenceCitation(
                source_id=source_evidence_id or (case_id or "FACE-INPUT"),
                sha256=source_sha256,
                field_path="face_intelligence",
                status="UNAVAILABLE",
                note="Empty or invalid image payload.",
            )
            return {
                "engine_status": self.status,
                "backend": self.backend,
                "status": "NO_FACE_DETECTED",
                "status_reason": "Empty or invalid image payload.",
                "faces_detected": 0,
                "faces": [],
                "citations": [cit.model_dump()],
                "requires_human_verification": True,
            }

        raw_faces: List[Tuple[List[int], Optional[List[List[float]]], Optional[List[float]], float]] = []

        if self._insight_app is not None:
            for f in self._insight_app.get(img_bgr):
                x1, y1, x2, y2 = [int(v) for v in f.bbox]
                kps = f.kps.tolist() if getattr(f, "kps", None) is not None else None
                emb = None
                if getattr(f, "normed_embedding", None) is not None:
                    emb = [float(v) for v in f.normed_embedding.tolist()]
                det_score = float(getattr(f, "det_score", 0.0))
                raw_faces.append(([x1, y1, x2, y2], kps, emb, det_score))
        elif self._haar is not None:
            gray = cv2.cvtColor(img_bgr, cv2.COLOR_BGR2GRAY) if len(img_bgr.shape) == 3 else img_bgr
            rects = self._haar.detectMultiScale(gray, scaleFactor=1.1, minNeighbors=5, minSize=(32, 32))
            for (x, y, w, h) in rects:
                raw_faces.append(([int(x), int(y), int(x + w), int(y + h)], None, None, 0.0))

        if not raw_faces:
            cit = EvidenceCitation(
                source_id=source_evidence_id or (case_id or "FACE-INPUT"),
                sha256=source_sha256,
                field_path="face_intelligence",
                status="UNAVAILABLE",
                note="No face detected in submitted image.",
            )
            return {
                "engine_status": self.status,
                "backend": self.backend,
                "status": "NO_FACE_DETECTED",
                "status_reason": self.status_reason,
                "faces_detected": 0,
                "faces": [],
                "citations": [cit.model_dump()],
                "requires_human_verification": True,
            }

        results: List[Dict[str, Any]] = []
        citations: List[Dict[str, Any]] = []

        for bbox, landmarks, emb, det_score in raw_faces:
            crop = self._crop_bbox(img_bgr, bbox)
            quality = assess_face_quality(
                crop,
                blur_threshold=self.blur_threshold,
                min_face_px=self.min_face_px,
            )
            if landmarks is not None and len(landmarks) == 5:
                aligned = align_crop_5pt(img_bgr, landmarks, out_size=112)
            else:
                aligned = crop

            crop_bytes = _encode_png_bytes(aligned)
            crop_sha = _sha256_bytes(crop_bytes)
            det_id = f"FACE-{uuid.uuid4().hex[:8].upper()}"

            det_status = (
                "EMBEDDING_EXTRACTED"
                if (emb is not None and quality["quality_passed"])
                else (
                    "QUALITY_FAILED"
                    if not quality["quality_passed"]
                    else "DETECTED_NO_EMBEDDING"
                )
            )
            created_at = self._persist_detection(
                detection_id=det_id,
                case_id=case_id,
                source_evidence_id=source_evidence_id,
                source_sha256=source_sha256,
                crop_sha256=crop_sha,
                bbox=bbox,
                landmarks_5pt=landmarks,
                quality=quality,
                status=det_status,
                embedding=emb,
            )

            cit_status = "VERIFIED" if (emb is not None and quality["quality_passed"]) else "UNAVAILABLE"
            cit_note = (
                f"backend={self.backend}; quality_passed={quality['quality_passed']}"
                if emb is not None
                else f"backend={self.backend}; embeddings unavailable ({self.status}); crop SHA-256 recorded"
            )
            cit = EvidenceCitation(
                source_id=det_id,
                sha256=crop_sha,
                field_path=f"face_detections[{det_id}]",
                status=cit_status,
                note=cit_note,
            ).model_dump()
            citations.append(cit)

            results.append({
                "detection_id": det_id,
                "case_id": case_id,
                "bbox": bbox,
                "landmarks_5pt": landmarks,
                "detection_score": round(det_score, 4) if det_score else None,
                "crop_sha256": crop_sha,
                "quality": quality,
                "embedding_available": emb is not None,
                "embedding": emb,
                "status": det_status,
                "detector_backend": self.backend,
                "created_at": created_at,
                "citation": cit,
            })

        return {
            "engine_status": self.status,
            "backend": self.backend,
            "status": self.status,
            "status_reason": self.status_reason,
            "faces_detected": len(results),
            "faces": results,
            "citations": citations,
            "requires_human_verification": True,
        }

    def enroll_face(
        self,
        case_id: str,
        subject_label: str,
        img_bgr: np.ndarray,
        consent_confirmed: bool,
        enrolled_by: str = "INV-8802-DEF",
        source_evidence_id: Optional[str] = None,
        source_sha256: Optional[str] = None,
    ) -> Dict[str, Any]:
        """Opt-in case-scoped gallery enrollment with quality gating and SHA-256 crop hash."""
        if not consent_confirmed:
            raise ValueError("Opt-in consent_confirmed=true is required for face gallery enrollment.")

        det = self.detect_faces(
            img_bgr,
            case_id=case_id,
            source_evidence_id=source_evidence_id,
            source_sha256=source_sha256,
        )
        if det["faces_detected"] == 0:
            raise ValueError("No face detected; cannot enroll into case gallery.")

        # Choose largest detected face by bbox area
        primary = max(
            det["faces"],
            key=lambda f: max(0, f["bbox"][2] - f["bbox"][0]) * max(0, f["bbox"][3] - f["bbox"][1]),
        )
        if not primary["quality"]["quality_passed"]:
            raise ValueError(
                "Face image failed quality gate: " + ", ".join(primary["quality"]["warnings"])
            )

        gallery_id = f"GAL-{uuid.uuid4().hex[:8].upper()}"
        created_at = time.strftime("%Y-%m-%d %H:%M:%S UTC", time.gmtime())
        status = "ENROLLED_WITH_EMBEDDING" if primary["embedding"] is not None else "ENROLLED_DETECT_ONLY"

        with get_connection(self.db_path) as conn:
            cursor = conn.cursor()
            cursor.execute(
                """
                INSERT INTO face_gallery (
                    gallery_id, case_id, subject_label, consent_confirmed,
                    source_evidence_id, crop_sha256, embedding_json, quality_json,
                    status, enrolled_by, created_at
                ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
                """,
                (
                    gallery_id,
                    case_id,
                    subject_label,
                    1,
                    source_evidence_id,
                    primary["crop_sha256"],
                    json.dumps(primary["embedding"]) if primary["embedding"] is not None else None,
                    json.dumps(primary["quality"]),
                    status,
                    enrolled_by,
                    created_at,
                ),
            )

        cit = EvidenceCitation(
            source_id=gallery_id,
            sha256=primary["crop_sha256"],
            field_path=f"face_gallery[{case_id}][{gallery_id}]",
            status="VERIFIED" if primary["embedding"] is not None else "UNAVAILABLE",
            note=f"status={status}; consent_confirmed=true",
        ).model_dump()

        return {
            "gallery_id": gallery_id,
            "case_id": case_id,
            "subject_label": subject_label,
            "consent_confirmed": True,
            "crop_sha256": primary["crop_sha256"],
            "quality": primary["quality"],
            "embedding_available": primary["embedding"] is not None,
            "status": status,
            "enrolled_by": enrolled_by,
            "created_at": created_at,
            "requires_human_verification": True,
            "citation": cit,
        }

    def list_gallery(self, case_id: str) -> List[Dict[str, Any]]:
        """List opt-in enrolled gallery entries scoped strictly to case_id."""
        with get_connection(self.db_path) as conn:
            cursor = conn.cursor()
            cursor.execute(
                """
                SELECT gallery_id, case_id, subject_label, consent_confirmed,
                       source_evidence_id, crop_sha256, embedding_json,
                       quality_json, status, enrolled_by, created_at
                FROM face_gallery
                WHERE case_id = ?
                ORDER BY id ASC
                """,
                (case_id,),
            )
            rows = cursor.fetchall()

        entries: List[Dict[str, Any]] = []
        for row in rows:
            has_emb = row["embedding_json"] is not None
            entries.append({
                "gallery_id": row["gallery_id"],
                "case_id": row["case_id"],
                "subject_label": row["subject_label"],
                "consent_confirmed": bool(row["consent_confirmed"]),
                "source_evidence_id": row["source_evidence_id"],
                "crop_sha256": row["crop_sha256"],
                "embedding_available": has_emb,
                "quality": json.loads(row["quality_json"]),
                "status": row["status"],
                "enrolled_by": row["enrolled_by"],
                "created_at": row["created_at"],
                "requires_human_verification": True,
            })
        return entries

    def compare_faces(
        self,
        img_a_bgr: np.ndarray,
        img_b_bgr: np.ndarray,
        case_id: Optional[str] = None,
        ev_a_id: Optional[str] = None,
        ev_a_sha: Optional[str] = None,
        ev_b_id: Optional[str] = None,
        ev_b_sha: Optional[str] = None,
    ) -> Dict[str, Any]:
        """Compare two face images without ever fabricating embeddings or match scores."""
        det_a = self.detect_faces(img_a_bgr, case_id=case_id, source_evidence_id=ev_a_id, source_sha256=ev_a_sha)
        det_b = self.detect_faces(img_b_bgr, case_id=case_id, source_evidence_id=ev_b_id, source_sha256=ev_b_sha)

        citations = det_a["citations"] + det_b["citations"]
        warnings: List[str] = []

        if det_a["faces_detected"] == 0 or det_b["faces_detected"] == 0:
            if det_a["faces_detected"] == 0:
                warnings.append("image_a_no_face_detected")
            if det_b["faces_detected"] == 0:
                warnings.append("image_b_no_face_detected")
            return {
                "engine_status": self.status,
                "status": "NO_FACE_DETECTED",
                "cosine_similarity": None,
                "quality_warnings": warnings,
                "requires_human_verification": True,
                "message": "One or both images lacked a detectable face; comparison not performed.",
                "citations": citations,
            }

        face_a = det_a["faces"][0]
        face_b = det_b["faces"][0]
        for w in face_a["quality"]["warnings"]:
            warnings.append(f"image_a:{w}")
        for w in face_b["quality"]["warnings"]:
            warnings.append(f"image_b:{w}")

        emb_a = face_a["embedding"]
        emb_b = face_b["embedding"]
        if emb_a is None or emb_b is None:
            warnings.append("embeddings_unavailable_manual_review_required")
            return {
                "engine_status": self.status,
                "status": self.status,
                "cosine_similarity": None,
                "quality_warnings": warnings,
                "requires_human_verification": True,
                "image_a_crop_sha256": face_a["crop_sha256"],
                "image_b_crop_sha256": face_b["crop_sha256"],
                "message": "Embeddings unavailable without InsightFace/ONNX Runtime; cosine_similarity withheld.",
                "citations": citations,
            }

        sim = compute_cosine_similarity(emb_a, emb_b)
        return {
            "engine_status": self.status,
            "status": "COMPARED",
            "cosine_similarity": sim,
            "quality_warnings": warnings,
            "requires_human_verification": True,
            "image_a_crop_sha256": face_a["crop_sha256"],
            "image_b_crop_sha256": face_b["crop_sha256"],
            "message": "Embedding similarity computed; human forensic examiner verification is mandatory.",
            "citations": citations,
        }

    @staticmethod
    def compare_embeddings(
        emb_a: List[float],
        emb_b: List[float],
        quality_warnings: Optional[List[str]] = None,
    ) -> Dict[str, Any]:
        """Pure helper computing cosine similarity for pre-extracted normalized embeddings."""
        sim = compute_cosine_similarity(emb_a, emb_b)
        return {
            "cosine_similarity": sim,
            "quality_warnings": list(quality_warnings or []),
            "requires_human_verification": True,
        }
