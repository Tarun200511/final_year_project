import os
import json
from typing import List, Dict, Any

class CaseRepository:
    def __init__(self):
        """
        Pre-Packaged Forensic Crime Scene Casefile Repository.
        Provides 4 complete, realistic crime scene casefiles with comprehensive intelligence dossiers.
        """
        self.cases = {
            "CASE-2026-001": {
                "case_id": "CASE-2026-001",
                "title": "Nightclub Alley Homicide",
                "location": "342 Metro Alley, Sector 4",
                "gps_coordinates": "37.7749° N, -122.4194° W",
                "date": "2026-07-20",
                "type": "HOMICIDE_SHARP_WEAPON",
                "description": "Arterial spray high-velocity blood spatter on vertical brick wall. 5.11 Tactical Boot print near egress alleyway.",
                "investigator": "INV-8802-DEF",
                "surface_type": "vertical_wall",
                "sample_blood_image": "case_001_blood.jpg",
                "sample_foot_image": "case_001_foot.jpg",
                "sample_scene_image": "case_001_scene.jpg",
                "pathology": {
                    "victim_id": "VIC-8801-DOE",
                    "victim_age": 34,
                    "victim_gender": "Male",
                    "blood_type": "O Positive (O+)",
                    "estimated_tod": "2026-07-20 01:45 UTC ± 15 mins",
                    "cause_of_death": "Exsanguination secondary to brachial arterial laceration",
                    "wound_morphology": "Clean-edge incised wound, 4.2 cm length, 2.1 cm depth"
                },
                "ballistics_dossier": {
                    "weapon_recovered": "Fixed Blade Tactical Combat Knife (18cm serrated blade)",
                    "firearm_calibre": "N/A (Sharp Force Kinetic Weapon)",
                    "serial_number": "N/A - Unregistered Blade",
                    "rifling_twist_rate": "N/A"
                },
                "environmental_telemetry": {
                    "ambient_temperature_c": 16.4,
                    "relative_humidity_percent": 78,
                    "surface_porosity_index": 0.65,
                    "surface_material": "Porcelain Clay Red Brick (Vertical)",
                    "airflow_velocity_ms": 0.4
                },
                "notes": [
                    {"id": "NOTE-1", "timestamp": "2026-07-20 02:14 UTC", "author": "INV-8802-DEF", "text": "Victim found near east alley wall. Multiple arterial spray droplets detected on brick surface."},
                    {"id": "NOTE-2", "timestamp": "2026-07-20 02:45 UTC", "author": "INV-8802-DEF", "text": "Latent footwear impression recovered from wet mud near alley egress route."}
                ]
            },
            "CASE-2026-002": {
                "case_id": "CASE-2026-002",
                "title": "High-Security Vault Burglary",
                "location": "Grand Central Bullion Vault, Sub-Level 2",
                "gps_coordinates": "40.7527° N, -73.9772° W",
                "date": "2026-07-22",
                "type": "FORCED_ENTRY_BURGLARY",
                "description": "Thermal lance forced entry with low-velocity blood droplets on horizontal concrete floor. Salomon Quest 4D GTX Forces tread print.",
                "investigator": "INV-4419-TAC",
                "surface_type": "horizontal_floor",
                "sample_blood_image": "case_002_blood.jpg",
                "sample_foot_image": "case_002_foot.jpg",
                "sample_scene_image": "case_002_scene.jpg",
                "pathology": {
                    "victim_id": "SUSPECT_SUSPECTED_INJURY",
                    "victim_age": "Unknown Suspect (Estimated 28-40)",
                    "victim_gender": "Male",
                    "blood_type": "A Negative (A-)",
                    "estimated_tod": "N/A - Non-Fatal Suspect Laceration",
                    "cause_of_death": "N/A (Active Investigation)",
                    "wound_morphology": "Thermal burn cut laceration on forearm"
                },
                "ballistics_dossier": {
                    "weapon_recovered": "Oxy-Acetylene Thermal Lance Cutter",
                    "firearm_calibre": "N/A (Thermal Lance)",
                    "serial_number": "TL-9902-SEC",
                    "rifling_twist_rate": "N/A"
                },
                "environmental_telemetry": {
                    "ambient_temperature_c": 21.0,
                    "relative_humidity_percent": 45,
                    "surface_porosity_index": 0.15,
                    "surface_material": "Polished Sealed Concrete (Horizontal Floor)",
                    "airflow_velocity_ms": 0.1
                },
                "notes": [
                    {"id": "NOTE-1", "timestamp": "2026-07-22 04:10 UTC", "author": "INV-4419-TAC", "text": "Reinforced vault door cut using thermal lance. Suspect sustained minor laceration on arm."},
                    {"id": "NOTE-2", "timestamp": "2026-07-22 05:00 UTC", "author": "INV-4419-TAC", "text": "Chevron trail tread impressions matched to Salomon Quest 4D GTX Forces boot."}
                ]
            },
            "CASE-2026-003": {
                "case_id": "CASE-2026-003",
                "title": "Warehouse Ballistic Incident",
                "location": "Pier 14 Industrial Complex, Dock 8",
                "gps_coordinates": "34.0522° N, -118.2437° W",
                "date": "2026-07-24",
                "type": "FIREARM_DISCHARGE_BALLISTICS",
                "description": "Multiple firearm discharges. Casing dispersal pattern, 3D blood spatter trajectory convergence, and Bates GX-8 heavy boot print.",
                "investigator": "INV-9901-BAL",
                "surface_type": "vertical_wall",
                "sample_blood_image": "case_003_blood.jpg",
                "sample_foot_image": "case_003_foot.jpg",
                "sample_scene_image": "case_003_scene.jpg",
                "pathology": {
                    "victim_id": "VIC-9903-ROE",
                    "victim_age": 29,
                    "victim_gender": "Male",
                    "blood_type": "B Positive (B+)",
                    "estimated_tod": "2026-07-24 22:50 UTC",
                    "cause_of_death": "Penetrating gunshot trauma to chest thorax",
                    "wound_morphology": "Entrance wound 9mm circular aperture, stippling halo 4cm"
                },
                "ballistics_dossier": {
                    "weapon_recovered": "Glock 19 Gen5 9mm Semi-Automatic Pistol",
                    "firearm_calibre": "9x19mm Parabellum",
                    "serial_number": "GLK-4401-992",
                    "rifling_twist_rate": "1:9.84 in (250 mm) Right-Hand Polygon"
                },
                "environmental_telemetry": {
                    "ambient_temperature_c": 19.2,
                    "relative_humidity_percent": 62,
                    "surface_porosity_index": 0.40,
                    "surface_material": "Industrial Unsealed Concrete (Vertical Wall)",
                    "airflow_velocity_ms": 0.8
                },
                "notes": [
                    {"id": "NOTE-1", "timestamp": "2026-07-24 23:15 UTC", "author": "INV-9901-BAL", "text": "Handgun recovered 2.4 meters from blood spatter impact zone. 9mm shell casings tagged Exhibit A."}
                ]
            },
            "CASE-2026-004": {
                "case_id": "CASE-2026-004",
                "title": "Suburban Break-In & Tamper Alert",
                "location": "712 Highland Avenue, Residence 4B",
                "gps_coordinates": "41.8781° N, -87.6298° W",
                "date": "2026-07-25",
                "type": "TAMPER_EVIDENCE_ALERT",
                "description": "Simulated evidence tampering test case. Demonstrates instant SHA-256 audit alert mismatch and Under Armour Stellar boot print.",
                "investigator": "INV-7720-AUD",
                "surface_type": "horizontal_floor",
                "sample_blood_image": "case_004_blood.jpg",
                "sample_foot_image": "case_004_foot.jpg",
                "sample_scene_image": "case_004_scene.jpg",
                "pathology": {
                    "victim_id": "VIC-7704-TEST",
                    "victim_age": 42,
                    "victim_gender": "Female",
                    "blood_type": "AB Positive (AB+)",
                    "estimated_tod": "2026-07-25 08:30 UTC",
                    "cause_of_death": "N/A - Non-Fatal Assault",
                    "wound_morphology": "Superficial blunt force contusion"
                },
                "ballistics_dossier": {
                    "weapon_recovered": "Pry Bar / Crowbar Tool",
                    "firearm_calibre": "N/A (Blunt Force Tool)",
                    "serial_number": "N/A",
                    "rifling_twist_rate": "N/A"
                },
                "environmental_telemetry": {
                    "ambient_temperature_c": 22.5,
                    "relative_humidity_percent": 50,
                    "surface_porosity_index": 0.05,
                    "surface_material": "Laminated Hardwood Flooring (Horizontal)",
                    "airflow_velocity_ms": 0.2
                },
                "notes": [
                    {"id": "NOTE-1", "timestamp": "2026-07-25 10:00 UTC", "author": "INV-7720-AUD", "text": "ALERT: Evidence payload binary tampered post-collection. Cryptographic SHA-256 ledger mismatch detected."}
                ]
            }
        }

    def list_cases(self) -> List[Dict[str, Any]]:
        """Return summary list of available casefiles."""
        summary = []
        for c_id, c in self.cases.items():
            summary.append({
                "case_id": c["case_id"],
                "title": c["title"],
                "location": c["location"],
                "date": c["date"],
                "type": c["type"],
                "description": c["description"],
                "investigator": c["investigator"]
            })
        return summary

    def get_case(self, case_id: str) -> Dict[str, Any]:
        """Fetch detailed case metadata."""
        return self.cases.get(case_id, self.cases["CASE-2026-001"])

    def add_note(self, case_id: str, note_text: str, author: str = "INV-8802-DEF") -> Dict[str, Any]:
        """Add custom investigator note to casefile."""
        import time
        now_ts = time.strftime("%Y-%m-%d %H:%M UTC", time.gmtime())
        case = self.get_case(case_id)
        note_id = f"NOTE-{len(case.get('notes', [])) + 1}"
        new_note = {
            "id": note_id,
            "timestamp": now_ts,
            "author": author,
            "text": note_text
        }
        if "notes" not in case:
            case["notes"] = []
        case["notes"].append(new_note)
        return new_note
