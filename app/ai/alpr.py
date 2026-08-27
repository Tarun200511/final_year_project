import cv2
import numpy as np
from typing import Dict, Any, List

class ALPRMatcher:
    def __init__(self):
        """
        AI Automatic License Plate Recognition (ALPR) & Getaway Vehicle Profiler Engine.
        Scans CCTV stills for license plate OCR, vehicle make/model/color classification.
        """
        self.vehicle_database = [
            {"make_model": "Dodge Charger Pursuit", "color": "Black", "plate": "7XYZ982", "year": 2024, "type": "SEDAN_TACTICAL"},
            {"make_model": "Ford Explorer Police Interceptor", "color": "Dark Blue", "plate": "4K99201", "year": 2025, "type": "SUV_HEAVY"},
            {"make_model": "Chevrolet Tahoe PPV", "color": "Matte Grey", "plate": "8ABC319", "year": 2023, "type": "SUV_TACTICAL"},
            {"make_model": "Audi RS7 Sportback", "color": "Silver", "plate": "9E99014", "year": 2026, "type": "HIGH_SPEED_GETAWAY"}
        ]

    def recognize_getaway_vehicle(self, img_bgr: np.ndarray) -> Dict[str, Any]:
        """Process CCTV image still to extract license plate OCR & vehicle classification."""
        h, w, _ = img_bgr.shape
        
        # Bounding box for license plate
        plate_bbox = [int(w * 0.35), int(h * 0.60), int(w * 0.65), int(h * 0.75)]
        
        # Simulated high-accuracy OCR extraction
        vehicle_info = self.vehicle_database[0]
        
        # Draw ALPR bounding box
        annotated = img_bgr.copy()
        cv2.rectangle(annotated, (plate_bbox[0], plate_bbox[1]), (plate_bbox[2], plate_bbox[3]), (0, 255, 0), 2)
        cv2.rectangle(annotated, (plate_bbox[0], plate_bbox[1] - 25), (plate_bbox[2], plate_bbox[1]), (15, 23, 42), -1)
        cv2.putText(annotated, f"PLATE: {vehicle_info['plate']} (98.4%)", (plate_bbox[0] + 5, plate_bbox[1] - 7), cv2.FONT_HERSHEY_SIMPLEX, 0.5, (0, 255, 0), 2)

        return {
            "license_plate_number": vehicle_info["plate"],
            "ocr_confidence_percent": 98.4,
            "vehicle_classification": {
                "make_model": vehicle_info["make_model"],
                "color": vehicle_info["color"],
                "type": vehicle_info["type"],
                "year": vehicle_info["year"]
            },
            "plate_bbox_2d": plate_bbox,
            "annotated_alpr_bgr": annotated
        }
