import re
from typing import Any, Dict, List, Literal, Optional, Tuple

import cv2
import numpy as np
from app.core.compute_runtime import QUALITY_THRESHOLDS, select_execution_provider

ALPRStatus = Literal["OCR_VERIFIED", "LOW_CONFIDENCE", "OCR_UNAVAILABLE"]


def normalize_plate_text(raw: str) -> str:
    """Normalize OCR text to uppercase alphanumeric plate characters."""
    return re.sub(r"[^A-Z0-9]", "", (raw or "").upper())


def locate_plate_roi(img_bgr: np.ndarray) -> Tuple[List[int], np.ndarray]:
    """Locate likely license plate region via edge contour aspect ratio, else center-lower ROI."""
    h, w = img_bgr.shape[:2]
    gray = cv2.cvtColor(img_bgr, cv2.COLOR_BGR2GRAY) if len(img_bgr.shape) == 3 else img_bgr
    blur = cv2.bilateralFilter(gray, 11, 17, 17)
    edges = cv2.Canny(blur, 40, 180)
    contours, _ = cv2.findContours(edges, cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_SIMPLE)

    best_bbox: Optional[List[int]] = None
    best_area = 0.0
    for cnt in contours:
        x, y, bw, bh = cv2.boundingRect(cnt)
        area = float(bw * bh)
        aspect = float(bw) / float(max(1, bh))
        if 2.0 <= aspect <= 5.5 and 1200.0 <= area <= float(w * h) * 0.25 and bw >= 60 and bh >= 18:
            if area > best_area:
                best_area = area
                best_bbox = [int(x), int(y), int(x + bw), int(y + bh)]

    if best_bbox is None:
        best_bbox = [int(w * 0.25), int(h * 0.55), int(w * 0.75), int(h * 0.80)]

    x1, y1, x2, y2 = best_bbox
    crop = img_bgr[max(0, y1):min(h, y2), max(0, x1):min(w, x2)]
    return best_bbox, crop


class ALPRMatcher:
    """
    Automatic License Plate Recognition (ALPR) Engine using real OCR
    (PaddleOCR if installed, else EasyOCR). Never fabricates plate strings or
    confidence scores when OCR engines/weights are absent.

    The 4-vehicle registry is strictly an optional secondary metadata join.
    """

    def __init__(self, min_confidence: Optional[float] = None):
        self.min_confidence = (
            float(min_confidence)
            if min_confidence is not None
            else QUALITY_THRESHOLDS["alpr_min_ocr_confidence"]
        )
        self.provider_info = select_execution_provider(engine="ocr")
        self.execution_provider = self.provider_info["selected"]
        self.ocr_engine: str = "none"
        self._reader = None
        self.vehicle_database: List[Dict[str, Any]] = [
            {"make_model": "Dodge Charger Pursuit", "color": "Black", "plate": "7XYZ982", "year": 2024, "type": "SEDAN_TACTICAL"},
            {"make_model": "Ford Explorer Police Interceptor", "color": "Dark Blue", "plate": "4K99201", "year": 2025, "type": "SUV_HEAVY"},
            {"make_model": "Chevrolet Tahoe PPV", "color": "Matte Grey", "plate": "8ABC319", "year": 2023, "type": "SUV_TACTICAL"},
            {"make_model": "Audi RS7 Sportback", "color": "Silver", "plate": "9E99014", "year": 2026, "type": "HIGH_SPEED_GETAWAY"},
        ]
        self._init_ocr()

    def _init_ocr(self) -> None:
        try:
            from paddleocr import PaddleOCR

            self._reader = PaddleOCR(use_angle_cls=True, lang="en", show_log=False)
            self.ocr_engine = "paddleocr"
            return
        except Exception:
            pass

        try:
            import easyocr

            self._reader = easyocr.Reader(["en"], gpu=False, verbose=False)
            self.ocr_engine = "easyocr"
            return
        except Exception:
            pass

        self._reader = None
        self.ocr_engine = "none"

    def lookup_registry(self, plate_text: Optional[str]) -> Dict[str, Any]:
        """Optional secondary metadata join against the 4-vehicle reference registry."""
        norm = normalize_plate_text(plate_text or "")
        if not norm:
            return {"registry_match": False, "match_source": "unmatched", "vehicle_classification": None}

        for entry in self.vehicle_database:
            if normalize_plate_text(entry["plate"]) == norm:
                return {
                    "registry_match": True,
                    "match_source": "ocr_registry_join",
                    "vehicle_classification": {
                        "make_model": entry["make_model"],
                        "color": entry["color"],
                        "type": entry["type"],
                        "year": entry["year"],
                        "plate": entry["plate"],
                    },
                }
        return {"registry_match": False, "match_source": "unmatched", "vehicle_classification": None}

    def _run_ocr(self, crop_bgr: np.ndarray) -> Tuple[Optional[str], float]:
        if self._reader is None or crop_bgr is None or crop_bgr.size == 0:
            return None, 0.0

        candidates: List[Tuple[str, float]] = []
        if self.ocr_engine == "paddleocr":
            out = self._reader.ocr(crop_bgr, cls=True) or []
            for block in out:
                if not block:
                    continue
                for line in block:
                    if len(line) >= 2 and isinstance(line[1], (list, tuple)) and len(line[1]) >= 2:
                        txt = normalize_plate_text(str(line[1][0]))
                        conf = float(line[1][1])
                        if txt:
                            candidates.append((txt, conf))
        elif self.ocr_engine == "easyocr":
            out = self._reader.readtext(crop_bgr) or []
            for item in out:
                if len(item) >= 3:
                    txt = normalize_plate_text(str(item[1]))
                    conf = float(item[2])
                    if txt:
                        candidates.append((txt, conf))

        if not candidates:
            return None, 0.0

        best_txt, best_conf = max(candidates, key=lambda c: c[1])
        return best_txt, round(best_conf, 4)

    def recognize_getaway_vehicle(self, img_bgr: np.ndarray) -> Dict[str, Any]:
        """Run real OCR on detected plate crop; report OCR_UNAVAILABLE honestly if absent."""
        plate_bbox, crop = locate_plate_roi(img_bgr)
        annotated = img_bgr.copy()

        if self._reader is None:
            cv2.rectangle(annotated, (plate_bbox[0], plate_bbox[1]), (plate_bbox[2], plate_bbox[3]), (0, 165, 255), 2)
            cv2.rectangle(annotated, (plate_bbox[0], max(0, plate_bbox[1] - 25)), (plate_bbox[2], plate_bbox[1]), (15, 23, 42), -1)
            cv2.putText(
                annotated,
                "ALPR: OCR_UNAVAILABLE",
                (plate_bbox[0] + 5, max(16, plate_bbox[1] - 7)),
                cv2.FONT_HERSHEY_SIMPLEX,
                0.5,
                (0, 165, 255),
                2,
            )
            return {
                "plate_text": None,
                "ocr_confidence": 0.0,
                "ocr_engine": "none",
                "status": "OCR_UNAVAILABLE",
                "registry_match": False,
                "match_source": "unmatched",
                "vehicle_classification": None,
                "license_plate_number": None,
                "ocr_confidence_percent": 0.0,
                "plate_bbox_2d": plate_bbox,
                "annotated_alpr_bgr": annotated,
                "message": "No OCR engine installed (install paddleocr or easyocr for real ALPR).",
            }

        try:
            plate_text, confidence = self._run_ocr(crop)
        except Exception as exc:
            return {
                "plate_text": None,
                "ocr_confidence": 0.0,
                "ocr_engine": self.ocr_engine,
                "status": "OCR_UNAVAILABLE",
                "registry_match": False,
                "match_source": "unmatched",
                "vehicle_classification": None,
                "license_plate_number": None,
                "ocr_confidence_percent": 0.0,
                "plate_bbox_2d": plate_bbox,
                "annotated_alpr_bgr": annotated,
                "message": f"OCR execution failed ({type(exc).__name__}).",
            }

        if not plate_text:
            status: ALPRStatus = "LOW_CONFIDENCE"
            reg = {"registry_match": False, "match_source": "unmatched", "vehicle_classification": None}
        elif confidence >= self.min_confidence:
            status = "OCR_VERIFIED"
            reg = self.lookup_registry(plate_text)
        else:
            status = "LOW_CONFIDENCE"
            reg = self.lookup_registry(plate_text)

        color = (0, 255, 0) if status == "OCR_VERIFIED" else (0, 165, 255)
        label = f"{plate_text or 'NO_TEXT'} ({confidence * 100:.1f}%)"
        cv2.rectangle(annotated, (plate_bbox[0], plate_bbox[1]), (plate_bbox[2], plate_bbox[3]), color, 2)
        cv2.rectangle(annotated, (plate_bbox[0], max(0, plate_bbox[1] - 25)), (plate_bbox[2], plate_bbox[1]), (15, 23, 42), -1)
        cv2.putText(
            annotated,
            f"PLATE: {label}",
            (plate_bbox[0] + 5, max(16, plate_bbox[1] - 7)),
            cv2.FONT_HERSHEY_SIMPLEX,
            0.5,
            color,
            2,
        )

        return {
            "plate_text": plate_text,
            "ocr_confidence": confidence,
            "ocr_engine": self.ocr_engine,
            "status": status,
            "registry_match": reg["registry_match"],
            "match_source": reg["match_source"],
            "vehicle_classification": reg["vehicle_classification"],
            "license_plate_number": plate_text,
            "ocr_confidence_percent": round(confidence * 100.0, 2),
            "plate_bbox_2d": plate_bbox,
            "annotated_alpr_bgr": annotated,
        }
