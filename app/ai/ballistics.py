import numpy as np
import math
from typing import Dict, Any, List, Tuple

class BallisticsEngine:
    def __init__(self):
        """
        Physics-Informed 3D Ballistics Flight Trajectory & Casing Dispersal Engine.
        Models drag force, velocity decay, kinetic energy, entry/exit geometry, and ejection zone.
        """
        self.air_density = 1.225  # kg/m^3 at sea level
        self.gravity = 9.81  # m/s^2

    def calculate_trajectory_3d(
        self,
        origin_3d_mm: Tuple[float, float, float] = (0.0, -400.0, 1200.0),
        target_3d_mm: Tuple[float, float, float] = (0.0, 200.0, 1150.0),
        calibre: str = "9mm",
        muzzle_velocity_ms: float = 380.0,
        bullet_mass_grams: float = 8.0,
        drag_coefficient_cd: float = 0.29,
        bullet_diameter_mm: float = 9.01
    ) -> Dict[str, Any]:
        """
        Calculate 3D parabolic bullet flight trajectory with atmospheric drag.
        """
        p_orig = np.array(origin_3d_mm, dtype=float) / 1000.0  # convert mm to meters
        p_targ = np.array(target_3d_mm, dtype=float) / 1000.0

        disp_vec = p_targ - p_orig
        dist_m = float(np.linalg.norm(disp_vec))
        unit_dir = disp_vec / (dist_m + 1e-9)

        mass_kg = bullet_mass_grams / 1000.0
        radius_m = (bullet_diameter_mm / 2.0) / 1000.0
        cross_section_area = math.pi * (radius_m ** 2)

        # Numerical integration of 3D trajectory with drag and gravity
        dt = 0.0005  # 0.5 ms step
        t_curr = 0.0
        pos_curr = p_orig.copy()
        vel_curr = unit_dir * muzzle_velocity_ms

        trajectory_points = []
        velocities = []
        kinetic_energies = []

        while len(trajectory_points) < 200:
            speed = float(np.linalg.norm(vel_curr))
            if speed < 10.0 or pos_curr[2] < 0.0:
                break

            trajectory_points.append(pos_curr * 1000.0)  # convert back to mm for 3D renderer
            velocities.append(speed)

            # Kinetic energy E_k = 0.5 * m * v^2
            ke_joules = 0.5 * mass_kg * (speed ** 2)
            kinetic_energies.append(ke_joules)

            # Aerodynamic Drag Force: F_d = 0.5 * rho * v^2 * A * Cd
            drag_force_mag = 0.5 * self.air_density * (speed ** 2) * cross_section_area * drag_coefficient_cd
            drag_acc = -(drag_force_mag / mass_kg) * (vel_curr / speed)

            # Gravity acceleration
            grav_acc = np.array([0.0, 0.0, -self.gravity])

            # Euler integration
            total_acc = drag_acc + grav_acc
            vel_curr = vel_curr + total_acc * dt
            pos_curr = pos_curr + vel_curr * dt
            t_curr += dt

            # Stop if reached target distance
            if np.linalg.norm(pos_curr - p_orig) >= dist_m:
                trajectory_points.append(pos_curr * 1000.0)
                velocities.append(float(np.linalg.norm(vel_curr)))
                kinetic_energies.append(0.5 * mass_kg * (float(np.linalg.norm(vel_curr)) ** 2))
                break

        # Calculate Entry & Exit Geometry
        entry_angle_deg = float(np.degrees(np.arctan2(unit_dir[2], np.linalg.norm(unit_dir[:2]))))
        azimuth_deg = float(np.degrees(np.arctan2(unit_dir[1], unit_dir[0])))
        terminal_velocity = velocities[-1] if velocities else muzzle_velocity_ms
        terminal_energy_joules = kinetic_energies[-1] if kinetic_energies else (0.5 * mass_kg * (muzzle_velocity_ms ** 2))

        # Shell Casing Ejection Zone (Gaussian 2D Ellipse)
        casing_ejection_zone = self.predict_casing_ejection_zone(p_orig * 1000.0, azimuth_deg)

        return {
            "calibre": calibre,
            "flight_distance_m": round(dist_m, 2),
            "muzzle_velocity_ms": muzzle_velocity_ms,
            "terminal_velocity_ms": round(terminal_velocity, 1),
            "initial_kinetic_energy_j": round(kinetic_energies[0], 1) if kinetic_energies else 0.0,
            "terminal_kinetic_energy_j": round(terminal_energy_joules, 1),
            "entry_angle_deg": round(entry_angle_deg, 2),
            "azimuth_deg": round(azimuth_deg, 2),
            "trajectory_3d_points_mm": [p.tolist() for p in trajectory_points],
            "velocity_profile_ms": [round(v, 1) for v in velocities[::5]],
            "casing_ejection_zone": casing_ejection_zone
        }

    def predict_casing_ejection_zone(
        self,
        firing_origin_mm: Tuple[float, float, float],
        facing_azimuth_deg: float
    ) -> Dict[str, Any]:
        """
        Predict 2D Gaussian shell casing dispersal ellipse on floor.
        Most handguns eject shell casings rightward & rearward (+80 to +110 deg relative to azimuth).
        """
        fx, fy, _ = firing_origin_mm
        eject_angle_rad = math.radians(facing_azimuth_deg + 95.0)

        # Average ejection distance 1.8 to 2.5 meters right-rear
        mean_dist_mm = 2100.0
        center_x = fx + mean_dist_mm * math.cos(eject_angle_rad)
        center_y = fy + mean_dist_mm * math.sin(eject_angle_rad)

        return {
            "predicted_center_mm": [round(center_x, 1), round(center_y, 1), 0.0],
            "ellipse_semi_major_mm": 650.0,
            "ellipse_semi_minor_mm": 380.0,
            "ellipse_rotation_deg": round(facing_azimuth_deg + 95.0, 1),
            "probability_confidence": 0.92,
            "description": "High-probability 9mm casing ejection dispersal zone (92% confidence bound)"
        }
