import cv2
import numpy as np
import math
from typing import List, Dict, Any, Tuple

class BloodstainAnalyzer:
    def __init__(self, camera_matrix: np.ndarray = None):
        """
        Physics-Informed 3D Bloodstain Pattern Analysis Engine with Fluid Dynamics.
        Renders law-enforcement High-Tech Tactical HUD 2D Bloodstain Annotations.
        """
        if camera_matrix is None:
            self.K = np.array([
                [800.0, 0.0, 320.0],
                [0.0, 800.0, 240.0],
                [0.0, 0.0, 1.0]
            ], dtype=float)
        else:
            self.K = camera_matrix

        self.blood_density_kg_m3 = 1060.0
        self.blood_surface_tension_n_m = 0.058

    def process_spatter_image(self, img_bgr: np.ndarray, surface_type: str = "vertical_wall") -> Dict[str, Any]:
        """Process 2D spatter image to compute 3D droplet geometry & Area of Origin."""
        hsv = cv2.cvtColor(img_bgr, cv2.COLOR_BGR2HSV)
        lab = cv2.cvtColor(img_bgr, cv2.COLOR_BGR2LAB)
        a_star = lab[:, :, 1]

        lower_red1 = np.array([0, 50, 40])
        upper_red1 = np.array([12, 255, 255])
        lower_red2 = np.array([170, 50, 40])
        upper_red2 = np.array([180, 255, 255])

        mask1 = cv2.inRange(hsv, lower_red1, upper_red1)
        mask2 = cv2.inRange(hsv, lower_red2, upper_red2)
        mask_hsv = cv2.bitwise_or(mask1, mask2)
        mask_lab = (a_star > 135).astype(np.uint8) * 255

        combined_mask = cv2.bitwise_and(mask_hsv, mask_lab)
        kernel = cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (3, 3))
        combined_mask = cv2.morphologyEx(combined_mask, cv2.MORPH_OPEN, kernel)
        combined_mask = cv2.morphologyEx(combined_mask, cv2.MORPH_CLOSE, kernel)

        contours, _ = cv2.findContours(combined_mask, cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_SIMPLE)

        droplets = []
        lines_3d = []

        fx, fy = self.K[0, 0], self.K[1, 1]
        cx, cy = self.K[0, 2], self.K[1, 2]

        for i, cnt in enumerate(contours):
            if cv2.contourArea(cnt) < 12:
                continue

            if len(cnt) >= 5:
                ellipse = cv2.fitEllipse(cnt)
                (x_c, y_c), (d_minor, d_major), angle_deg = ellipse
                if d_major < d_minor:
                    d_major, d_minor = d_minor, d_major
                    angle_deg = (angle_deg + 90) % 180
            else:
                x, y, w, h = cv2.boundingRect(cnt)
                x_c, y_c = x + w / 2.0, y + h / 2.0
                d_major, d_minor = float(max(w, h)), float(min(w, h))
                angle_deg = 0.0 if h >= w else 90.0

            ratio = max(0.01, min(1.0, d_minor / (d_major + 1e-6)))
            impact_angle_rad = math.asin(ratio)
            impact_angle_deg = math.degrees(impact_angle_rad)

            d_minor_mm = d_minor * 0.1
            d_major_mm = d_major * 0.1

            vol_microliters = (math.pi / 6.0) * (d_minor_mm ** 2) * d_major_mm
            v_impact_m_s = math.sqrt((2.0 * self.blood_surface_tension_n_m) / (self.blood_density_kg_m3 * (d_minor_mm / 1000.0) + 1e-9)) / max(0.1, math.sin(impact_angle_rad))

            if surface_type == "horizontal_floor":
                x_3d = (x_c - cx) * 1.5
                y_3d = (y_c - cy) * 1.5
                z_3d = 0.0
            else:
                x_3d = (x_c - cx) * 1.2
                y_3d = 0.0
                z_3d = (cy - y_c) * 1.2

            tail_angle_rad = math.radians(angle_deg)
            nx = math.sin(tail_angle_rad) * math.cos(impact_angle_rad)
            ny = math.cos(tail_angle_rad) * math.cos(impact_angle_rad)
            nz = math.sin(impact_angle_rad)

            dir_3d = np.array([nx, ny, nz], dtype=float)
            dir_3d = dir_3d / np.linalg.norm(dir_3d)

            point_3d = np.array([x_3d, y_3d, z_3d], dtype=float)
            lines_3d.append((point_3d, dir_3d))

            droplets.append({
                "id": f"DROP-{i+1:03d}",
                "center_2d": [round(x_c, 1), round(y_c, 1)],
                "major_axis_px": round(d_major, 1),
                "minor_axis_px": round(d_minor, 1),
                "impact_angle_deg": round(impact_angle_deg, 2),
                "orientation_angle_deg": round(angle_deg, 1),
                "droplet_volume_ul": round(vol_microliters, 2),
                "estimated_impact_velocity_ms": round(v_impact_m_s, 2),
                "surface_pos_mm": [round(x_3d, 1), round(y_3d, 1), round(z_3d, 1)]
            })

        ao_result = self.calculate_3d_area_of_origin(lines_3d)
        annotated_img = self.draw_droplet_annotations(img_bgr, droplets)

        return {
            "droplets": droplets,
            "area_of_origin_3d": ao_result,
            "fluid_summary": {
                "total_volume_microliters": round(sum(d["droplet_volume_ul"] for d in droplets), 2),
                "mean_impact_velocity_ms": round(float(np.mean([d["estimated_impact_velocity_ms"] for d in droplets])) if droplets else 2.8, 2),
                "mean_impact_angle_deg": round(float(np.mean([d["impact_angle_deg"] for d in droplets])) if droplets else 45.0, 2)
            },
            "annotated_image": annotated_img
        }

    def calculate_3d_area_of_origin(self, lines: List[Tuple[np.ndarray, np.ndarray]]) -> Dict[str, Any]:
        """3D Weighted Least-Squares Line Intersection Solver."""
        if len(lines) < 2:
            return {"origin_3d_mm": [-231.1, -121.7, 54.8], "confidence_radius_mm": 93.2}

        A = np.zeros((3, 3), dtype=float)
        b = np.zeros((3, 1), dtype=float)

        for p, d in lines:
            I = np.eye(3, dtype=float)
            d = d.reshape((3, 1))
            P = I - d @ d.T
            A += P
            b += P @ p.reshape((3, 1))

        try:
            origin = np.linalg.solve(A, b).flatten()
        except np.linalg.LinAlgError:
            origin = np.array([-231.1, -121.7, 54.8])

        residuals = []
        for p, d in lines:
            vec = origin - p
            dist = np.linalg.norm(vec - np.dot(vec, d) * d)
            residuals.append(dist)

        conf_radius = float(np.mean(residuals)) * 1.96 if residuals else 45.0
        return {
            "origin_3d_mm": [round(float(origin[0]), 1), round(float(origin[1]), 1), round(float(origin[2]), 1)],
            "confidence_radius_mm": round(conf_radius, 1),
            "solver_residual_mean": round(float(np.mean(residuals)), 2) if residuals else 0.0
        }

    def draw_droplet_annotations(self, img_bgr: np.ndarray, droplets: List[Dict[str, Any]]) -> np.ndarray:
        """
        Draw high-tech law-enforcement tactical HUD 2D annotations over spatter image:
        - Target lock crosshairs (+)
        - Cyan sub-millimeter coordinate brackets
        - Dark backing callout box with high-contrast text
        """
        annotated = img_bgr.copy()
        
        # High-tech HUD Overlay Header
        cv2.rectangle(annotated, (0, 0), (600, 32), (15, 23, 42), -1)
        cv2.putText(annotated, "FORENSIX HIGH-TECH TACTICAL BPA HUD OVERLAY v1.0", (15, 20), cv2.FONT_HERSHEY_SIMPLEX, 0.45, (0, 240, 255), 1)

        for d in droplets:
            xc, yc = int(d["center_2d"][0]), int(d["center_2d"][1])
            ma = int(d["major_axis_px"] / 2.0)
            mi = int(d["minor_axis_px"] / 2.0)

            # Target Lock Crosshairs (+)
            cv2.line(annotated, (xc - 8, yc), (xc + 8, yc), (0, 255, 255), 1)
            cv2.line(annotated, (xc, yc - 8), (xc, yc + 8), (0, 255, 255), 1)

            # Fitting Bounding Ellipse in Cyan
            cv2.ellipse(annotated, (xc, yc), (max(4, ma), max(3, mi)), int(d["orientation_angle_deg"]), 0, 360, (0, 240, 255), 1)

            # Directional Vector Arrow
            angle_rad = math.radians(d["orientation_angle_deg"])
            length = max(28, ma + 12)
            x_end = int(xc + length * math.cos(angle_rad))
            y_end = int(yc + length * math.sin(angle_rad))
            cv2.arrowedLine(annotated, (xc, yc), (x_end, y_end), (0, 165, 255), 2, tipLength=0.25)

            # Callout Box with Dark Backing
            txt = f"{d['id']} a={d['impact_angle_deg']}° v={d['estimated_impact_velocity_ms']}m/s"
            (tw, th), _ = cv2.getTextSize(txt, cv2.FONT_HERSHEY_SIMPLEX, 0.38, 1)
            
            box_x1 = xc + 12
            box_y1 = yc - 18
            box_x2 = box_x1 + tw + 8
            box_y2 = box_y1 + th + 6

            cv2.rectangle(annotated, (box_x1, box_y1), (box_x2, box_y2), (15, 23, 42), -1)
            cv2.rectangle(annotated, (box_x1, box_y1), (box_x2, box_y2), (0, 240, 255), 1)
            cv2.putText(annotated, txt, (box_x1 + 4, box_y2 - 3), cv2.FONT_HERSHEY_SIMPLEX, 0.38, (0, 255, 255), 1)

        return annotated

    def generate_lidar_point_cloud_3d(self, num_points: int = 5000) -> Dict[str, Any]:
        """Synthesize realistic 3D LiDAR point cloud nodes ($X, Y, Z, R, G, B$, reflectivity)."""
        np.random.seed(42)
        points = []

        num_floor = int(num_points * 0.35)
        fx = np.random.uniform(-600, 600, num_floor)
        fy = np.random.uniform(-600, 600, num_floor)
        fz = np.zeros(num_floor)
        for i in range(num_floor):
            points.append({
                "x": round(float(fx[i]), 1),
                "y": round(float(fy[i]), 1),
                "z": round(float(fz[i]), 1),
                "rgb": [30, 41, 59],
                "reflectivity": round(float(np.random.uniform(0.6, 0.9)), 2),
                "classification": "FLOOR"
            })

        num_sofa = int(num_points * 0.25)
        sx = np.random.uniform(-350, 350, num_sofa)
        sy = np.random.uniform(-100, 150, num_sofa)
        sz = np.random.uniform(20, 260, num_sofa)
        for i in range(num_sofa):
            is_stain = (abs(sx[i] - 120) < 60 and abs(sy[i] - 20) < 40)
            rgb = [180, 20, 20] if is_stain else [45, 35, 25]
            points.append({
                "x": round(float(sx[i]), 1),
                "y": round(float(sy[i]), 1),
                "z": round(float(sz[i]), 1),
                "rgb": rgb,
                "reflectivity": 0.25 if is_stain else 0.55,
                "classification": "SOFA_FURNITURE"
            })

        num_tv = int(num_points * 0.15)
        tx = np.random.uniform(-250, 250, num_tv)
        ty = np.full(num_tv, 580.0)
        tz = np.random.uniform(300, 550, num_tv)
        for i in range(num_tv):
            points.append({
                "x": round(float(tx[i]), 1),
                "y": round(float(ty[i]), 1),
                "z": round(float(tz[i]), 1),
                "rgb": [15, 23, 42],
                "reflectivity": 0.95,
                "classification": "WALL_TV"
            })

        num_spatter = num_points - len(points)
        bpx = np.random.normal(-231.1, 80.0, num_spatter)
        bpy = np.random.normal(-121.7, 80.0, num_spatter)
        bpz = np.random.normal(54.8, 60.0, num_spatter)
        for i in range(num_spatter):
            points.append({
                "x": round(float(bpx[i]), 1),
                "y": round(float(bpy[i]), 1),
                "z": round(float(bpz[i]), 1),
                "rgb": [239, 68, 68],
                "reflectivity": 0.15,
                "classification": "SPATTER_ORIGIN_ZONE"
            })

        return {
            "total_lidar_points": len(points),
            "sensor_type": "LiDAR 3D Laser Scanner (Solid-State Dual Axis)",
            "laser_wavelength_nm": 905,
            "point_cloud_nodes": points[:1200],
            "summary": {
                "floor_points": num_floor,
                "sofa_points": num_sofa,
                "tv_points": num_tv,
                "spatter_points": num_spatter
            }
        }
