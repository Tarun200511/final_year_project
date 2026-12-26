import os
import json
import time
import copy
from typing import List, Dict, Any
from app.core.db import DEFAULT_DB_PATH, get_connection, init_schema

class CaseRepository:
    def __init__(self, db_path: str = DEFAULT_DB_PATH):
        """
        Pre-Packaged Forensic Crime Scene Casefile Repository.
        Provides 9 complete, realistic crime scene casefiles with SQLite-persisted notes.
        """
        self.db_path = os.path.abspath(db_path)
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
            },
            "CASE-2026-005": {
                "case_id": "CASE-2026-005",
                "title": "Mumbai Railway Station Stabbing",
                "location": "Platform 7, Chhatrapati Shivaji Maharaj Terminus (CSMT), Mumbai",
                "gps_coordinates": "18.9402° N, 72.8355° E",
                "date": "2026-08-03",
                "type": "HOMICIDE_SHARP_WEAPON",
                "description": "High-velocity cast-off arc bloodstain on polished marble platform floor. Nike Air Monarch IV crosshatch forefoot tread impression recovered near platform bench. Victim stabbed with 22cm kitchen knife during peak evening commute rush.",
                "investigator": "INV-5502-MUM",
                "surface_type": "horizontal_floor",
                "sample_blood_image": "case_005_blood.jpg",
                "sample_foot_image": "case_005_foot.jpg",
                "sample_scene_image": "case_005_scene.jpg",
                "pathology": {
                    "victim_id": "VIC-5501-RAJ",
                    "victim_age": 27,
                    "victim_gender": "Male",
                    "blood_type": "B Positive (B+)",
                    "estimated_tod": "2026-08-03 18:42 IST ± 8 mins",
                    "cause_of_death": "Penetrating thoracic stab wound — left ventricular laceration",
                    "wound_morphology": "Single incised entry 3.8 cm × 1.4 cm, full-thickness blade penetration 18 cm depth"
                },
                "ballistics_dossier": {
                    "weapon_recovered": "Chef's Kitchen Knife — 22cm carbon-steel blade (recovered in platform dustbin 40m west)",
                    "firearm_calibre": "N/A (Sharp Force Weapon)",
                    "serial_number": "N/A — Commercial Kitchen Grade",
                    "rifling_twist_rate": "N/A"
                },
                "environmental_telemetry": {
                    "ambient_temperature_c": 31.2,
                    "relative_humidity_percent": 82,
                    "surface_porosity_index": 0.04,
                    "surface_material": "Polished Rajasthani White Marble (Horizontal Platform Floor)",
                    "airflow_velocity_ms": 1.8
                },
                "notes": [
                    {"id": "NOTE-1", "timestamp": "2026-08-03 19:05 IST", "author": "INV-5502-MUM", "text": "Cast-off arc pattern confirms minimum 3 stab strikes. Arc radius ~140 cm. Victim facing east toward platform exit."},
                    {"id": "NOTE-2", "timestamp": "2026-08-03 19:40 IST", "author": "INV-5502-MUM", "text": "Nike Air Monarch IV size UK-9 impression matched (78.4% similarity). Suspect estimated 5'10\" male, 28-38 years, right-handed dominant."},
                    {"id": "NOTE-3", "timestamp": "2026-08-03 20:15 IST", "author": "INV-5502-MUM", "text": "CCTV footage retrieved from 6 cameras — suspect in dark kurta, face obscured with dupatta. IPC 302 FIR filed."}
                ]
            },
            "CASE-2026-006": {
                "case_id": "CASE-2026-006",
                "title": "Pharmaceutical Cold Storage Heist",
                "location": "ColdChain Pharmaceuticals Ltd., Sub-Level 3 Vault, Hyderabad",
                "gps_coordinates": "17.3850° N, 78.4867° E",
                "date": "2026-08-07",
                "type": "ARMED_ROBBERY_ORGANIZED",
                "description": "Organized pharmaceutical cold storage robbery. Passive drip trail of A-negative blood on brushed steel floor leading to emergency exit. Merrell Moab 3 hexagonal lug tread impressions recovered from refrigerated vault. Estimated INR 4.2 Crore worth of Temozolomide and Rituximab vials stolen.",
                "investigator": "INV-6603-HYD",
                "surface_type": "horizontal_floor",
                "sample_blood_image": "case_006_blood.jpg",
                "sample_foot_image": "case_006_foot.jpg",
                "sample_scene_image": "case_006_scene.jpg",
                "pathology": {
                    "victim_id": "GUARD-6601-SHARMA",
                    "victim_age": 44,
                    "victim_gender": "Male",
                    "blood_type": "A Negative (A-)",
                    "estimated_tod": "N/A — Non-Fatal: Guard incapacitated with chloroform + minor laceration on right forearm",
                    "cause_of_death": "N/A (Active Investigation — Victim Recovering)",
                    "wound_morphology": "3.2 cm superficial laceration, right forearm, consistent with defensive wound from glass vial"
                },
                "ballistics_dossier": {
                    "weapon_recovered": "Chloroform-soaked cloth (recovered in ventilation shaft) + glass vial fragment",
                    "firearm_calibre": "N/A (Chemical Incapacitation)",
                    "serial_number": "N/A",
                    "rifling_twist_rate": "N/A"
                },
                "environmental_telemetry": {
                    "ambient_temperature_c": 4.0,
                    "relative_humidity_percent": 95,
                    "surface_porosity_index": 0.02,
                    "surface_material": "Brushed 304 Stainless Steel (Refrigerated Vault Floor)",
                    "airflow_velocity_ms": 0.3
                },
                "notes": [
                    {"id": "NOTE-1", "timestamp": "2026-08-07 03:22 UTC", "author": "INV-6603-HYD", "text": "19-drop passive drip trail from vault EV-B to emergency stairwell EV-F. Drop spacing 28 cm indicates walking pace (4.2 km/h est.)."},
                    {"id": "NOTE-2", "timestamp": "2026-08-07 04:10 UTC", "author": "INV-6603-HYD", "text": "Merrell Moab 3 size UK-8 hexagonal lug pattern — embedded stone defect in right forefoot identifies specific unit. IPC 392/397 + NDPS Act applicable."},
                    {"id": "NOTE-3", "timestamp": "2026-08-07 06:00 UTC", "author": "INV-6603-HYD", "text": "Getaway vehicle: silver Hyundai Creta bearing false plate MH-14-XX-9911. ALPR flagged at Outer Ring Road toll booth 04:55 UTC."}
                ]
            },
            "CASE-2026-007": {
                "case_id": "CASE-2026-007",
                "title": "Coastal Chemical Plant Arson",
                "location": "Dalmia Chemical Industries, Unit 4 Processing Bay, Visakhapatnam",
                "gps_coordinates": "17.6868° N, 83.2185° E",
                "date": "2026-08-11",
                "type": "ARSON_ACCELERANT",
                "description": "Industrial arson at coastal chemical processing plant. Wipe/smear bloodstain transfer on wet asphalt indicating victim was dragged 4.2 metres post-injury. Haix Airpower R1 herringbone sole tread print recovered near accelerant pour point. Fire set with sodium chlorate accelerant causing INR 18 Crore structural damage.",
                "investigator": "INV-7704-VIZ",
                "surface_type": "horizontal_floor",
                "sample_blood_image": "case_007_blood.jpg",
                "sample_foot_image": "case_007_foot.jpg",
                "sample_scene_image": "case_007_scene.jpg",
                "pathology": {
                    "victim_id": "VIC-7701-PATEL",
                    "victim_age": 52,
                    "victim_gender": "Male",
                    "blood_type": "O Negative (O-)",
                    "estimated_tod": "N/A — Plant Supervisor survived with severe burns (38% BSA) and blunt force cranial trauma",
                    "cause_of_death": "N/A (Critical Condition — ICU Visakhapatnam KIMS Hospital)",
                    "wound_morphology": "Occipital blunt force trauma 6.2 cm laceration + chemical thermal burns bilateral forearms"
                },
                "ballistics_dossier": {
                    "weapon_recovered": "Improvised incendiary device — sodium chlorate + sugar mixture in PVC pipe (2 units, partially detonated)",
                    "firearm_calibre": "N/A (Incendiary Device)",
                    "serial_number": "N/A — Improvised Construction",
                    "rifling_twist_rate": "N/A"
                },
                "environmental_telemetry": {
                    "ambient_temperature_c": 28.7,
                    "relative_humidity_percent": 88,
                    "surface_porosity_index": 0.55,
                    "surface_material": "Wet Bitumen Asphalt (Exterior Processing Bay, Post-Rainfall)",
                    "airflow_velocity_ms": 3.2
                },
                "notes": [
                    {"id": "NOTE-1", "timestamp": "2026-08-11 02:18 UTC", "author": "INV-7704-VIZ", "text": "Wipe smear blood trail: 420 cm elongated directional smear with 3 parallel finger drag grooves. Terminal blood pool at coordinates (4.8m, 2.1m) from pour-point."},
                    {"id": "NOTE-2", "timestamp": "2026-08-11 03:45 UTC", "author": "INV-7704-VIZ", "text": "Haix Airpower R1 size UK-11 — flat heel wear defect right boot. Steel toe cap print confirms PPE-grade footwear. Suspect had prior industrial access."},
                    {"id": "NOTE-3", "timestamp": "2026-08-11 05:00 UTC", "author": "INV-7704-VIZ", "text": "Industrial sabotage motive confirmed. Competitor intelligence link under investigation. IPC 435/436 (Arson) + Explosive Substances Act applicable."}
                ]
            },
            "CASE-2026-008": {
                "case_id": "CASE-2026-008",
                "title": "University Library Assassination",
                "location": "IIT Delhi Central Library, Reading Hall 2B, New Delhi",
                "gps_coordinates": "28.5459° N, 77.1926° E",
                "date": "2026-08-15",
                "type": "PREMEDITATED_HOMICIDE",
                "description": "Silenced .22 LR assassination inside university library during Independence Day holiday. Medium-velocity spatter fan pattern on dark office carpet confirming single-entry gunshot wound to head. New Balance 990v6 fine-grid sole print recovered 2.1m from victim. Void shadow in spatter pattern indicates shooter's standing position.",
                "investigator": "INV-8805-DEL",
                "surface_type": "horizontal_floor",
                "sample_blood_image": "case_008_blood.jpg",
                "sample_foot_image": "case_008_foot.jpg",
                "sample_scene_image": "case_008_scene.jpg",
                "pathology": {
                    "victim_id": "VIC-8801-DR-KHAN",
                    "victim_age": 61,
                    "victim_gender": "Male",
                    "blood_type": "AB Negative (AB-)",
                    "estimated_tod": "2026-08-15 10:28 IST ± 5 mins",
                    "cause_of_death": "Single perforating gunshot wound to right temporal lobe — immediate fatal exsanguination",
                    "wound_morphology": "Entry: 5.6 mm circular aperture right temple, stippling 2.8 cm halo (close-range <60 cm). Exit: 12 mm stellate laceration left parietal."
                },
                "ballistics_dossier": {
                    "weapon_recovered": "Ruger Mark IV .22 LR Semi-Automatic Pistol with Gemtech GM-22 Suppressor (abandoned in ventilation duct)",
                    "firearm_calibre": ".22 Long Rifle (LR) Subsonic 40-grain RN",
                    "serial_number": "RGR-22-447829 (Filed but partially recoverable)",
                    "rifling_twist_rate": "1:16 in Right-Hand 6-groove"
                },
                "environmental_telemetry": {
                    "ambient_temperature_c": 24.5,
                    "relative_humidity_percent": 55,
                    "surface_porosity_index": 0.72,
                    "surface_material": "Dark Charcoal Office Carpet — Berber Loop Pile (High Absorptivity)",
                    "airflow_velocity_ms": 0.5
                },
                "notes": [
                    {"id": "NOTE-1", "timestamp": "2026-08-15 11:15 IST", "author": "INV-8805-DEL", "text": "Spatter fan angle: 138° arc from 10 o'clock to 4 o'clock. Point of origin calculated at reading table chair position. Void shadow confirms shooter at 2.1m distance, north of victim."},
                    {"id": "NOTE-2", "timestamp": "2026-08-15 12:30 IST", "author": "INV-8805-DEL", "text": "New Balance 990v6 size UK-9 — ENCAP midsole stripe + fibre void defect in left ball-of-foot unique to this unit. 84.2% vector similarity match."},
                    {"id": "NOTE-3", "timestamp": "2026-08-15 14:00 IST", "author": "INV-8805-DEL", "text": "Victim: Senior nuclear physics researcher. National security dimensions confirmed. NSA Delhi and CBI jointly notified. IPC 302 + Arms Act applicable."}
                ]
            },
            "CASE-2026-009": {
                "case_id": "CASE-2026-009",
                "title": "Airport Cargo Terminal Smuggling",
                "location": "Indira Gandhi International Airport — Cargo Terminal 3, Bay 14, New Delhi",
                "gps_coordinates": "28.5562° N, 77.0999° E",
                "date": "2026-08-19",
                "type": "ORGANIZED_CRIME_TRAFFICKING",
                "description": "International narcotics and arms smuggling operation intercepted at IGIA Cargo Terminal. Projected impact pool bloodstain on epoxy resin floor (suspect sustained laceration during resistance). Skechers Work Composite Toe micro-dot outsole print recovered near seized parcel. 48 kg methamphetamine + 12 unregistered 9mm pistols concealed in pharmaceutical cold-chain containers.",
                "investigator": "INV-9906-DLI",
                "surface_type": "horizontal_floor",
                "sample_blood_image": "case_009_blood.jpg",
                "sample_foot_image": "case_009_foot.jpg",
                "sample_scene_image": "case_009_scene.jpg",
                "pathology": {
                    "victim_id": "SUSPECT-9901-ZHANG-WEI",
                    "victim_age": 36,
                    "victim_gender": "Male",
                    "blood_type": "O Positive (O+)",
                    "estimated_tod": "N/A — Suspect in custody, hand laceration sustained during altercation with customs officer",
                    "cause_of_death": "N/A (Active Criminal Prosecution)",
                    "wound_morphology": "8.4 cm deep laceration right palm — consistent with glass breakage from shattered vial during arrest struggle"
                },
                "ballistics_dossier": {
                    "weapon_recovered": "12x unregistered Glock 17 Gen4 9mm (disassembled, concealed in pharmaceutical cold-chain parcel ID: PKG-9-DELTA)",
                    "firearm_calibre": "9x19mm Parabellum",
                    "serial_number": "ALL SERIALS FILED — Recovered partially via IBIS",
                    "rifling_twist_rate": "1:9.84 in Right-Hand (Factory Glock Polygon)"
                },
                "environmental_telemetry": {
                    "ambient_temperature_c": 22.0,
                    "relative_humidity_percent": 40,
                    "surface_porosity_index": 0.03,
                    "surface_material": "Sealed Light-Grey Epoxy Resin (Airport Cargo Bay Floor — Anti-Static Grade)",
                    "airflow_velocity_ms": 1.1
                },
                "notes": [
                    {"id": "NOTE-1", "timestamp": "2026-08-19 03:14 UTC", "author": "INV-9906-DLI", "text": "Impact pool 116mm diameter + 24-point satellite ring pattern. Medium-velocity blunt impact. Suspect fell and struck epoxy floor during arrest. Blood type O+ matches suspect in custody."},
                    {"id": "NOTE-2", "timestamp": "2026-08-19 04:00 UTC", "author": "INV-9906-DLI", "text": "Skechers Work Composite Toe size UK-10 — right lateral side-wall cut defect confirmed unique individualizing characteristic. 88.7% deep metric match score."},
                    {"id": "NOTE-3", "timestamp": "2026-08-19 05:30 UTC", "author": "INV-9906-DLI", "text": "48 kg methamphetamine confirmed by GC-MS analysis. Interpol Red Notice issued. NDPS Act Sec 21 + Arms Act Sec 25 + IPC 120B applicable. NCB, ANC, and DRI jointly handling."}
                ]
            },
            "CASE-2026-010": {
                "case_id": "CASE-2026-010",
                "title": "Low-Light Parking Garage Ambush",
                "location": "Sector 18 Underground Parking B2, Noida, UP",
                "gps_coordinates": "28.5706° N, 77.3261° E",
                "date": "2026-09-02",
                "type": "ASSAULT_MULTI_ACTOR",
                "provenance": "SYNTHETIC_AUGMENTED",
                "is_synthetic": True,
                "evidence_completeness": "COMPLETE",
                "missing_artifacts": [],
                "lighting_condition": "LOW_LIGHT_SODIUM_GLARE",
                "occlusion_level": "MODERATE",
                "actor_count": 2,
                "domain_tags": ["physical", "low_light", "multi_actor"],
                "description": "Two-actor low-light ambush between concrete pillars. Headlight glare and deep pillar shadows degrade CCTV quality; blunt-force spatter and partial boot prints documented.",
                "investigator": "INV-1010-NOI",
                "surface_type": "vertical_wall",
                "sample_blood_image": "case_001_blood.jpg",
                "sample_foot_image": "case_001_foot.jpg",
                "sample_scene_image": "case_001_scene.jpg",
                "pathology": {"victim_id": "VIC-1010-A", "victim_age": 31, "victim_gender": "Male", "blood_type": "O Positive (O+)", "estimated_tod": "N/A — Non-Fatal", "cause_of_death": "N/A (Hospitalized)", "wound_morphology": "Blunt parietal laceration, 3.5 cm"},
                "ballistics_dossier": {"weapon_recovered": "Steel Pipe (60 cm)", "firearm_calibre": "N/A", "serial_number": "N/A", "rifling_twist_rate": "N/A"},
                "environmental_telemetry": {"ambient_temperature_c": 27.1, "relative_humidity_percent": 68, "surface_porosity_index": 0.42, "surface_material": "Painted Concrete Pillar", "airflow_velocity_ms": 0.2},
                "notes": [
                    {"id": "NOTE-1", "timestamp": "2026-09-02 22:15 IST", "author": "INV-1010-NOI", "text": "T0: Actor 1 blocks egress lane; T1: Actor 2 approaches from shadowed bay B2-14."}
                ]
            },
            "CASE-2026-011": {
                "case_id": "CASE-2026-011",
                "title": "Monsoon Overpass Hit-and-Run",
                "location": "Eastern Express Highway Flyover, Thane, MH",
                "gps_coordinates": "19.2183° N, 72.9781° E",
                "date": "2026-09-05",
                "type": "VEHICULAR_HIT_AND_RUN",
                "provenance": "SYNTHETIC_AUGMENTED",
                "is_synthetic": True,
                "evidence_completeness": "COMPLETE",
                "missing_artifacts": [],
                "lighting_condition": "RAIN_MOTION_BLUR",
                "occlusion_level": "HIGH",
                "actor_count": 2,
                "domain_tags": ["physical", "weather_degraded", "alpr_challenge"],
                "description": "Heavy monsoon rain and headlight streaks occlude vehicle plate capture on overpass camera. Transfer stains and skid debris collected.",
                "investigator": "INV-1111-THN",
                "surface_type": "horizontal_floor",
                "sample_blood_image": "case_002_blood.jpg",
                "sample_foot_image": "case_002_foot.jpg",
                "sample_scene_image": "case_002_scene.jpg",
                "pathology": {"victim_id": "VIC-1111-B", "victim_age": 39, "victim_gender": "Male", "blood_type": "B Positive (B+)", "estimated_tod": "N/A — Non-Fatal", "cause_of_death": "N/A (Orthopedic trauma)", "wound_morphology": "Road rash and blunt femur fracture"},
                "ballistics_dossier": {"weapon_recovered": "Vehicle bumper fragment", "firearm_calibre": "N/A", "serial_number": "N/A", "rifling_twist_rate": "N/A"},
                "environmental_telemetry": {"ambient_temperature_c": 25.0, "relative_humidity_percent": 96, "surface_porosity_index": 0.12, "surface_material": "Wet Asphalt", "airflow_velocity_ms": 5.4},
                "notes": [
                    {"id": "NOTE-1", "timestamp": "2026-09-05 21:05 IST", "author": "INV-1111-THN", "text": "Rain streaks reduce OCR visibility; manual frame review flagged."}
                ]
            },
            "CASE-2026-012": {
                "case_id": "CASE-2026-012",
                "title": "ATM Skimming & Physical Tamper",
                "location": "MG Road Bank Kiosk #4, Bengaluru, KA",
                "gps_coordinates": "12.9756° N, 77.6066° E",
                "date": "2026-09-09",
                "type": "HYBRID_CYBER_PHYSICAL_FRAUD",
                "provenance": "SYNTHETIC_AUGMENTED",
                "is_synthetic": True,
                "evidence_completeness": "COMPLETE",
                "missing_artifacts": [],
                "lighting_condition": "FLUORESCENT_INDOOR",
                "occlusion_level": "LOW",
                "actor_count": 2,
                "domain_tags": ["cyber_it", "physical", "it_act_66d"],
                "description": "Hybrid IT Act Sec 66D and IPC 420 investigation: physical card skimmer overlay installed on kiosk fascia combined with Bluetooth credential exfiltration.",
                "investigator": "INV-1212-BLR",
                "surface_type": "horizontal_floor",
                "sample_blood_image": "case_004_blood.jpg",
                "sample_foot_image": "case_004_foot.jpg",
                "sample_scene_image": "case_004_scene.jpg",
                "pathology": {"victim_id": "N/A_PROPERTY_CYBER", "victim_age": "N/A", "victim_gender": "N/A", "blood_type": "N/A", "estimated_tod": "N/A", "cause_of_death": "N/A (No injury)", "wound_morphology": "N/A"},
                "ballistics_dossier": {"weapon_recovered": "ESP32 Skimmer Overlay + Pinhole Camera", "firearm_calibre": "N/A", "serial_number": "MAC-UNREGISTERED", "rifling_twist_rate": "N/A"},
                "environmental_telemetry": {"ambient_temperature_c": 22.8, "relative_humidity_percent": 52, "surface_porosity_index": 0.04, "surface_material": "Ceramic Kiosk Tile", "airflow_velocity_ms": 0.3},
                "notes": [
                    {"id": "NOTE-1", "timestamp": "2026-09-09 09:40 IST", "author": "INV-1212-BLR", "text": "Skimmer PCB seized; IT Act 66D + IPC 420 logs correlated with kiosk door entry."}
                ]
            },
            "CASE-2026-013": {
                "case_id": "CASE-2026-013",
                "title": "Data Center Server-Room Sabotage",
                "location": "HITEC City Colocation Hall C, Hyderabad, TS",
                "gps_coordinates": "17.4483° N, 78.3915° E",
                "date": "2026-09-12",
                "type": "HYBRID_CYBER_PHYSICAL_SABOTAGE",
                "provenance": "SYNTHETIC_AUGMENTED",
                "is_synthetic": True,
                "evidence_completeness": "COMPLETE",
                "missing_artifacts": [],
                "lighting_condition": "COLD_AISLE_LED_BACKLIT",
                "occlusion_level": "MODERATE",
                "actor_count": 2,
                "domain_tags": ["cyber_it", "physical", "insider_threat"],
                "description": "Cloned RFID badge entry followed by physical fiber cut and unauthorized USB log-wiping script on rack C-12.",
                "investigator": "INV-1313-HYD",
                "surface_type": "horizontal_floor",
                "sample_blood_image": "case_002_blood.jpg",
                "sample_foot_image": "case_002_foot.jpg",
                "sample_scene_image": "case_002_scene.jpg",
                "pathology": {"victim_id": "N/A_CYBER_INFRA", "victim_age": "N/A", "victim_gender": "N/A", "blood_type": "N/A", "estimated_tod": "N/A", "cause_of_death": "N/A", "wound_morphology": "N/A"},
                "ballistics_dossier": {"weapon_recovered": "Fiber Shears + Hardware Keylogger", "firearm_calibre": "N/A", "serial_number": "USB-VID-DEAD", "rifling_twist_rate": "N/A"},
                "environmental_telemetry": {"ambient_temperature_c": 18.0, "relative_humidity_percent": 38, "surface_porosity_index": 0.02, "surface_material": "Raised Anti-Static Steel Floor", "airflow_velocity_ms": 2.4},
                "notes": [
                    {"id": "NOTE-1", "timestamp": "2026-09-12 03:20 IST", "author": "INV-1313-HYD", "text": "T0: RFID clone swipe; T1: Rack C-12 opened; T2: Fiber trunk severed."}
                ]
            },
            "CASE-2026-014": {
                "case_id": "CASE-2026-014",
                "title": "Crowded Bazaar Assault & Escape",
                "location": "Chandni Chowk Lane 7, New Delhi",
                "gps_coordinates": "28.6506° N, 77.2303° E",
                "date": "2026-09-15",
                "type": "ASSAULT_CROWD_OCCLUSION",
                "provenance": "SYNTHETIC_AUGMENTED",
                "is_synthetic": True,
                "evidence_completeness": "COMPLETE",
                "missing_artifacts": [],
                "lighting_condition": "MIXED_OVERHEAD_SHADOW",
                "occlusion_level": "HIGH",
                "actor_count": 3,
                "domain_tags": ["physical", "occlusion", "multi_actor"],
                "description": "Three-actor altercation inside crowded market alley with heavy bystander occlusion across overhead camera feeds.",
                "investigator": "INV-1414-DEL",
                "surface_type": "vertical_wall",
                "sample_blood_image": "case_001_blood.jpg",
                "sample_foot_image": "case_003_foot.jpg",
                "sample_scene_image": "case_001_scene.jpg",
                "pathology": {"victim_id": "VIC-1414-C", "victim_age": 26, "victim_gender": "Male", "blood_type": "A Positive (A+)", "estimated_tod": "N/A — Non-Fatal", "cause_of_death": "N/A", "wound_morphology": "Defensive slash wound on left forearm"},
                "ballistics_dossier": {"weapon_recovered": "Folding Knife (12 cm)", "firearm_calibre": "N/A", "serial_number": "N/A", "rifling_twist_rate": "N/A"},
                "environmental_telemetry": {"ambient_temperature_c": 33.4, "relative_humidity_percent": 61, "surface_porosity_index": 0.58, "surface_material": "Weathered Lime Plaster Wall", "airflow_velocity_ms": 0.7},
                "notes": [
                    {"id": "NOTE-1", "timestamp": "2026-09-15 19:50 IST", "author": "INV-1414-DEL", "text": "3 distinct actors tracked across disjoint segments due to crowd occlusion."}
                ]
            },
            "CASE-2026-015": {
                "case_id": "CASE-2026-015",
                "title": "Foggy Highway Toll Plaza Standoff",
                "location": "NH-48 Kherki Daula Toll Plaza, Gurugram, HR",
                "gps_coordinates": "28.3956° N, 76.9822° E",
                "date": "2026-09-19",
                "type": "FIREARM_MULTI_ACTOR_HIGHWAY",
                "provenance": "SYNTHETIC_AUGMENTED",
                "is_synthetic": True,
                "evidence_completeness": "COMPLETE",
                "missing_artifacts": [],
                "lighting_condition": "DENSE_FOG_BACKLIT",
                "occlusion_level": "HIGH",
                "actor_count": 3,
                "domain_tags": ["physical", "ballistics", "multi_actor", "weather_degraded"],
                "description": "Early-morning dense fog standoff with two firearm discharges, high-beam glare washing out toll cameras, and rapid multi-lane egress.",
                "investigator": "INV-1515-GGN",
                "surface_type": "vertical_wall",
                "sample_blood_image": "case_003_blood.jpg",
                "sample_foot_image": "case_003_foot.jpg",
                "sample_scene_image": "case_003_scene.jpg",
                "pathology": {"victim_id": "VIC-1515-D", "victim_age": 35, "victim_gender": "Male", "blood_type": "O Negative (O-)", "estimated_tod": "N/A — Non-Fatal", "cause_of_death": "N/A (Shoulder grazing wound)", "wound_morphology": "Superficial ballistic graze"},
                "ballistics_dossier": {"weapon_recovered": "2x 9mm Brass Casings", "firearm_calibre": "9x19mm Parabellum", "serial_number": "UNRECOVERED", "rifling_twist_rate": "Unknown"},
                "environmental_telemetry": {"ambient_temperature_c": 14.2, "relative_humidity_percent": 94, "surface_porosity_index": 0.35, "surface_material": "Reinforced Toll Booth Concrete", "airflow_velocity_ms": 1.6},
                "notes": [
                    {"id": "NOTE-1", "timestamp": "2026-09-19 05:15 IST", "author": "INV-1515-GGN", "text": "Fog visibility < 25m; ballistic casings mapped to Lane 4 egress apron."}
                ]
            },
            "CASE-2026-016": {
                "case_id": "CASE-2026-016",
                "title": "Abandoned Mill — Missing Footwear Cast",
                "location": "Lower Parel Textile Mill Annex, Mumbai, MH",
                "gps_coordinates": "18.9977° N, 72.8376° E",
                "date": "2026-09-22",
                "type": "INCOMPLETE_EVIDENCE_FOLDER",
                "provenance": "SYNTHETIC_AUGMENTED",
                "is_synthetic": True,
                "evidence_completeness": "INCOMPLETE_EVIDENCE",
                "missing_artifacts": ["sample_foot_image"],
                "lighting_condition": "LOW_LIGHT_AMBIENT",
                "occlusion_level": "MODERATE",
                "actor_count": 1,
                "domain_tags": ["physical", "edge_case", "incomplete_evidence"],
                "description": "Edge-case folder intentionally missing latent footwear image to verify graceful UNAVAILABLE provenance flags without fabricated shoe dimensions.",
                "investigator": "INV-1616-MUM",
                "surface_type": "vertical_wall",
                "sample_blood_image": "case_001_blood.jpg",
                "sample_foot_image": None,
                "sample_scene_image": "case_001_scene.jpg",
                "pathology": {"victim_id": "UNKNOWN_MILL", "victim_age": "Unknown", "victim_gender": "Unknown", "blood_type": "Pending lab", "estimated_tod": "Pending", "cause_of_death": "Under investigation", "wound_morphology": "Pending"},
                "ballistics_dossier": {"weapon_recovered": "None recovered", "firearm_calibre": "N/A", "serial_number": "N/A", "rifling_twist_rate": "N/A"},
                "environmental_telemetry": {"ambient_temperature_c": 29.0, "relative_humidity_percent": 79, "surface_porosity_index": 0.62, "surface_material": "Aged Brick", "airflow_velocity_ms": 0.5},
                "notes": [
                    {"id": "NOTE-1", "timestamp": "2026-09-22 14:10 IST", "author": "INV-1616-MUM", "text": "INCOMPLETE_EVIDENCE: Floor dust disturbed; no usable footwear impression collected."}
                ]
            },
            "CASE-2026-017": {
                "case_id": "CASE-2026-017",
                "title": "Harbor Container — Missing Blood Sample",
                "location": "JNPT Container Yard 9, Navi Mumbai, MH",
                "gps_coordinates": "18.9490° N, 72.9512° E",
                "date": "2026-09-24",
                "type": "INCOMPLETE_EVIDENCE_FOLDER",
                "provenance": "SYNTHETIC_AUGMENTED",
                "is_synthetic": True,
                "evidence_completeness": "INCOMPLETE_EVIDENCE",
                "missing_artifacts": ["sample_blood_image"],
                "lighting_condition": "HARSH_OVERHEAD_FLOOD",
                "occlusion_level": "LOW",
                "actor_count": 1,
                "domain_tags": ["physical", "edge_case", "incomplete_evidence"],
                "description": "Edge-case folder intentionally missing biological/spatter imagery to confirm BPA modules abstain cleanly when bloodstain evidence is absent.",
                "investigator": "INV-1717-NVM",
                "surface_type": "horizontal_floor",
                "sample_blood_image": None,
                "sample_foot_image": "case_002_foot.jpg",
                "sample_scene_image": "case_002_scene.jpg",
                "pathology": {"victim_id": "N/A_NO_BIO", "victim_age": "N/A", "victim_gender": "N/A", "blood_type": "N/A", "estimated_tod": "N/A", "cause_of_death": "N/A", "wound_morphology": "N/A"},
                "ballistics_dossier": {"weapon_recovered": "Bolt Cutter", "firearm_calibre": "N/A", "serial_number": "N/A", "rifling_twist_rate": "N/A"},
                "environmental_telemetry": {"ambient_temperature_c": 30.2, "relative_humidity_percent": 86, "surface_porosity_index": 0.08, "surface_material": "Corrugated Steel Floor", "airflow_velocity_ms": 4.1},
                "notes": [
                    {"id": "NOTE-1", "timestamp": "2026-09-24 08:30 IST", "author": "INV-1717-NVM", "text": "INCOMPLETE_EVIDENCE: No biological stains present inside container."}
                ]
            },
            "CASE-2026-018": {
                "case_id": "CASE-2026-018",
                "title": "Fintech Office — Cyber-Only Fraud Inquiry",
                "location": "Cyberhub Tower B, DLF Phase 2, Gurugram, HR",
                "gps_coordinates": "28.4946° N, 77.0887° E",
                "date": "2026-09-28",
                "type": "CYBER_ONLY_INQUIRY",
                "provenance": "SYNTHETIC_AUGMENTED",
                "is_synthetic": True,
                "evidence_completeness": "INCOMPLETE_EVIDENCE",
                "missing_artifacts": ["sample_blood_image", "sample_foot_image", "sample_scene_image"],
                "lighting_condition": "N/A_DIGITAL_ONLY",
                "occlusion_level": "NONE",
                "actor_count": 2,
                "domain_tags": ["cyber_it", "edge_case", "incomplete_evidence", "it_act_66d"],
                "description": "Purely digital impersonation and phishing inquiry under IT Act Sec 66D with zero physical imagery artifacts attached.",
                "investigator": "INV-1818-CYB",
                "surface_type": "horizontal_floor",
                "sample_blood_image": None,
                "sample_foot_image": None,
                "sample_scene_image": None,
                "pathology": {"victim_id": "N/A_DIGITAL", "victim_age": "N/A", "victim_gender": "N/A", "blood_type": "N/A", "estimated_tod": "N/A", "cause_of_death": "N/A", "wound_morphology": "N/A"},
                "ballistics_dossier": {"weapon_recovered": "N/A (Remote Credential Compromise)", "firearm_calibre": "N/A", "serial_number": "N/A", "rifling_twist_rate": "N/A"},
                "environmental_telemetry": {"ambient_temperature_c": 22.0, "relative_humidity_percent": 45, "surface_porosity_index": 0.0, "surface_material": "N/A (Digital Records)", "airflow_velocity_ms": 0.0},
                "notes": [
                    {"id": "NOTE-1", "timestamp": "2026-09-28 11:00 IST", "author": "INV-1818-CYB", "text": "INCOMPLETE_EVIDENCE: Cyber-only casefile awaiting physical device imaging."}
                ]
            }
        }

        init_schema(self.db_path)
        self._seed_default_notes()

    def _seed_default_notes(self) -> None:
        with get_connection(self.db_path) as conn:
            cursor = conn.cursor()
            for case_id, case_data in self.cases.items():
                for note in case_data.get("notes", []):
                    cursor.execute(
                        """
                        INSERT OR IGNORE INTO case_notes (note_id, case_id, timestamp, author, text)
                        VALUES (?, ?, ?, ?, ?)
                        """,
                        (note["id"], case_id, note["timestamp"], note["author"], note["text"]),
                    )
            conn.commit()

    def _load_notes(self, case_id: str) -> List[Dict[str, Any]]:
        with get_connection(self.db_path) as conn:
            cursor = conn.cursor()
            cursor.execute(
                """
                SELECT note_id, timestamp, author, text
                FROM case_notes
                WHERE case_id = ?
                ORDER BY id ASC
                """,
                (case_id,),
            )
            return [
                {
                    "id": row["note_id"],
                    "timestamp": row["timestamp"],
                    "author": row["author"],
                    "text": row["text"],
                }
                for row in cursor.fetchall()
            ]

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
                "investigator": c["investigator"],
                "provenance": c.get("provenance", "CURATED_FIXTURE"),
                "is_synthetic": c.get("is_synthetic", True),
                "evidence_completeness": c.get("evidence_completeness", "COMPLETE"),
                "missing_artifacts": c.get("missing_artifacts", []),
            })
        return summary

    def get_case(self, case_id: str) -> Dict[str, Any]:
        """Fetch detailed case metadata with notes hydrated from SQLite."""
        template = self.cases.get(case_id, self.cases["CASE-2026-001"])
        case = copy.deepcopy(template)
        case.setdefault("provenance", "CURATED_FIXTURE")
        case.setdefault("is_synthetic", True)
        case.setdefault("evidence_completeness", "COMPLETE")
        case.setdefault("missing_artifacts", [])
        case["notes"] = self._load_notes(case["case_id"])
        return case

    def add_note(self, case_id: str, note_text: str, author: str = "INV-8802-DEF") -> Dict[str, Any]:
        """Persist custom investigator note to SQLite case_notes table."""
        now_ts = time.strftime("%Y-%m-%d %H:%M UTC", time.gmtime())
        with get_connection(self.db_path) as conn:
            cursor = conn.cursor()
            cursor.execute("SELECT COUNT(*) FROM case_notes WHERE case_id = ?", (case_id,))
            next_idx = cursor.fetchone()[0] + 1
            note_id = f"NOTE-{next_idx}"
            while True:
                cursor.execute(
                    "SELECT 1 FROM case_notes WHERE case_id = ? AND note_id = ?",
                    (case_id, note_id),
                )
                if cursor.fetchone() is None:
                    break
                next_idx += 1
                note_id = f"NOTE-{next_idx}"

            cursor.execute(
                """
                INSERT INTO case_notes (note_id, case_id, timestamp, author, text)
                VALUES (?, ?, ?, ?, ?)
                """,
                (note_id, case_id, now_ts, author, note_text),
            )
            conn.commit()

        return {
            "id": note_id,
            "timestamp": now_ts,
            "author": author,
            "text": note_text,
        }
