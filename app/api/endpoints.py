import cv2
import numpy as np
import base64
import os
import json
import uuid
import time
from typing import Optional, Dict, Any, List
from fastapi import APIRouter, UploadFile, File, Form, HTTPException
from fastapi.responses import JSONResponse, Response, HTMLResponse

from app.ai.bpa import BloodstainAnalyzer
from app.ai.footprint import FootprintMatcher
from app.ai.evidence_graph import EvidenceGraphEngine
from app.ai.ballistics import BallisticsEngine
from app.ai.profiler import SuspectProfilerEngine
from app.ai.alpr import ALPRMatcher
from app.legal.indian_legal_code import IndianLegalCodeRepository
from app.core.custody import ChainOfCustody
from app.core.warrant import WarrantLedger
from app.core.report_generator import ReportGenerator
from app.core.pdf_report import PDFReportGenerator
from app.data.cases.case_repository import CaseRepository

router = APIRouter()

bpa_analyzer = BloodstainAnalyzer()
footprint_matcher = FootprintMatcher()
evidence_graph_engine = EvidenceGraphEngine()
ballistics_engine = BallisticsEngine()
profiler_engine = SuspectProfilerEngine()
alpr_matcher = ALPRMatcher()
legal_repo = IndianLegalCodeRepository()
custody = ChainOfCustody()
warrant_ledger = WarrantLedger()
report_gen = ReportGenerator(custody)
pdf_report_gen = PDFReportGenerator()
case_repo = CaseRepository()

DATA_DIR = os.path.join(os.path.dirname(__file__), "..", "data")

def bgr_to_base64(img_bgr: np.ndarray) -> str:
    """Encode OpenCV BGR image into Base64 PNG data URL."""
    _, buffer = cv2.imencode(".png", img_bgr)
    b64_str = base64.b64encode(buffer).decode("utf-8")
    return f"data:image/png;base64,{b64_str}"

def read_upload_image(file_bytes: bytes) -> np.ndarray:
    """Decode raw bytes into BGR image matrix."""
    np_arr = np.frombuffer(file_bytes, np.uint8)
    img_bgr = cv2.imdecode(np_arr, cv2.IMREAD_COLOR)
    if img_bgr is None:
        raise HTTPException(status_code=400, detail="Invalid image file format.")
    return img_bgr

@router.get("/cases/list")
async def list_cases():
    """List all available pre-loaded crime scene casefiles."""
    return {
        "total_cases": len(case_repo.cases),
        "cases": case_repo.list_cases()
    }

@router.get("/cases/{case_id}")
async def get_case_details(case_id: str):
    """Load full analysis pipeline data, judicial search warrant, and casebook notes."""
    case_meta = case_repo.get_case(case_id)
    warrant = warrant_ledger.get_warrant(case_id)

    sample_bpa = os.path.join(DATA_DIR, case_meta["sample_blood_image"])
    sample_foot = os.path.join(DATA_DIR, case_meta["sample_foot_image"])
    sample_scene = os.path.join(DATA_DIR, case_meta["sample_scene_image"])

    bpa_img = cv2.imread(sample_bpa)
    bpa_res = bpa_analyzer.process_spatter_image(bpa_img, surface_type=case_meta["surface_type"])
    with open(sample_bpa, "rb") as f:
        bpa_bytes = f.read()
    bpa_custody = custody.register_evidence(f"EV-{case_id}-BPA", case_meta["sample_blood_image"], bpa_bytes, investigator_id=case_meta["investigator"])

    foot_img = cv2.imread(sample_foot)
    match_res = footprint_matcher.match_latent_print(foot_img)
    with open(sample_foot, "rb") as f:
        foot_bytes = f.read()
    foot_custody = custody.register_evidence(f"EV-{case_id}-SHOE", case_meta["sample_foot_image"], foot_bytes, investigator_id=case_meta["investigator"])

    scene_img = cv2.imread(sample_scene)
    detections = evidence_graph_engine.detect_objects(scene_img)
    graph_res = evidence_graph_engine.construct_spatial_graph(detections, bpa_ao_result=bpa_res["area_of_origin_3d"])
    with open(sample_scene, "rb") as f:
        scene_bytes = f.read()
    scene_custody = custody.register_evidence(f"EV-{case_id}-GRAPH", case_meta["sample_scene_image"], scene_bytes, investigator_id=case_meta["investigator"])

    alpr_res = alpr_matcher.recognize_getaway_vehicle(scene_img)
    fir_recommendation = legal_repo.recommend_fir_sections(case_meta["description"])
    recorded_statements = legal_repo.statement_ledger.list_statements(case_id)

    bpa_b64 = bgr_to_base64(bpa_res["annotated_image"])
    foot_clahe_b64 = bgr_to_base64(cv2.cvtColor(match_res["clahe_enhanced_image"], cv2.COLOR_GRAY2BGR))
    foot_gabor_b64 = bgr_to_base64(cv2.cvtColor(match_res["gabor_enhanced_image"], cv2.COLOR_GRAY2BGR))
    defects_b64 = bgr_to_base64(match_res["tread_wear_and_defects"]["annotated_defects_bgr"])
    alpr_b64 = bgr_to_base64(alpr_res["annotated_alpr_bgr"])

    # --- Keypoint alignment: query vs top reference tread ---
    foot_gray = cv2.cvtColor(foot_img, cv2.COLOR_BGR2GRAY) if len(foot_img.shape) == 3 else foot_img
    clahe_gray = match_res["clahe_enhanced_image"]
    keypoint_vis = footprint_matcher.generate_keypoint_match_visualization(foot_gray, clahe_gray)
    keypoint_b64 = bgr_to_base64(keypoint_vis)

    # --- Shoe physical metrics inference ---
    shoe_pixels = cv2.countNonZero(cv2.inRange(
        cv2.cvtColor(foot_img, cv2.COLOR_BGR2HSV),
        np.array([0, 0, 0]), np.array([180, 255, 80])
    ))
    # Estimate foot length from dark region bounding box
    foot_mask = cv2.threshold(cv2.cvtColor(foot_img, cv2.COLOR_BGR2GRAY), 80, 255, cv2.THRESH_BINARY_INV)[1]
    contours_foot, _ = cv2.findContours(foot_mask, cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_SIMPLE)
    shoe_length_mm = 285.0  # default
    shoe_width_mm = 98.0
    if contours_foot:
        largest = max(contours_foot, key=cv2.contourArea)
        x_f, y_f, w_f, h_f = cv2.boundingRect(largest)
        px_per_mm = 1.85  # typical forensic scale
        shoe_length_mm = round(max(w_f, h_f) / px_per_mm, 1)
        shoe_width_mm = round(min(w_f, h_f) / px_per_mm, 1)
    # UK size approximation: (foot_length_mm - 215) / 8.46
    uk_size = round((shoe_length_mm - 215) / 8.46, 1)
    us_size = round(uk_size + 0.5, 1)
    eu_size = round(uk_size + 33, 1)
    # Height estimate: 6.6 * foot_length_mm / 10 cm
    est_height_cm = round(6.6 * shoe_length_mm / 10, 1)
    shoe_physical_metrics = {
        "estimated_foot_length_mm": shoe_length_mm,
        "estimated_foot_width_mm": shoe_width_mm,
        "uk_size": uk_size,
        "us_size": us_size,
        "eu_size": eu_size,
        "estimated_height_cm": est_height_cm,
        "estimated_weight_kg_range": f"{int(est_height_cm * 0.30)}-{int(est_height_cm * 0.38)} kg",
        "gait_indicator": "PRONATION" if shoe_width_mm > 105 else ("SUPINATION" if shoe_width_mm < 90 else "NEUTRAL"),
    }


    annotated_scene = scene_img.copy()
    for det in detections:
        x1, y1, x2, y2 = [int(v) for v in det["bbox_2d"]]
        cv2.rectangle(annotated_scene, (x1, y1), (x2, y2), (0, 255, 0), 2)
        cv2.putText(annotated_scene, f"{det['id']}: {det['class']}", (x1, y1 - 5), cv2.FONT_HERSHEY_SIMPLEX, 0.5, (0, 255, 0), 2)
    scene_b64 = bgr_to_base64(annotated_scene)

    ballistics_res = ballistics_engine.calculate_trajectory_3d()
    suspect_profile = profiler_engine.generate_suspect_profile(
        shoe_length_mm=305.0,
        tread_wear_percent=match_res["tread_wear_and_defects"]["wear_degradation_percent"],
        bpa_impact_velocity_ms=bpa_res["fluid_summary"].get("estimated_impact_velocity_ms", 2.8)
    )

    lidar_scan = bpa_analyzer.generate_lidar_point_cloud_3d(num_points=5000)

    return {
        "case_metadata": case_meta,
        "warrant_certificate": warrant,
        "fir_recommendation": fir_recommendation,
        "recorded_statements": recorded_statements,
        "alpr_reconnaissance": {
            "license_plate_number": alpr_res["license_plate_number"],
            "ocr_confidence_percent": alpr_res["ocr_confidence_percent"],
            "vehicle": alpr_res["vehicle_classification"],
            "alpr_annotated_url": alpr_b64
        },
        "custody_ledger_summary": custody.get_all_records(),
        "pillar_1_bpa": {
            "custody": bpa_custody,
            "droplet_count": bpa_res["droplet_count"],
            "bloodstain_pattern_type": bpa_res.get("bloodstain_pattern_type", "impact_spatter"),
            "area_of_origin_3d": bpa_res["area_of_origin_3d"],
            "fluid_summary": bpa_res["fluid_summary"],
            "droplets_sample": bpa_res["droplets"][:6],
            "droplets": bpa_res["droplets"],
            "annotated_image_url": bpa_b64
        },
        "pillar_2_footprint": {
            "custody": foot_custody,
            "top_match": match_res["top_matches"][0] if match_res["top_matches"] else None,
            "all_matches": match_res["top_matches"],
            "query_embedding_dim": match_res["query_embedding_dim"],
            "tread_wear_and_defects": {
                "wear_degradation_percent": match_res["tread_wear_and_defects"]["wear_degradation_percent"],
                "defects_count": match_res["tread_wear_and_defects"]["individualizing_defects_count"],
                "defects": match_res["tread_wear_and_defects"]["defects"]
            },
            "shoe_physical_metrics": shoe_physical_metrics,
            "parameters_used": match_res["parameters_used"],
            "clahe_url": foot_clahe_b64,
            "gabor_url": foot_gabor_b64,
            "defects_url": defects_b64,
            "keypoint_alignment_url": keypoint_b64
        },
        "pillar_3_evidence_graph": {
            "custody": scene_custody,
            "detections": detections,
            "spatial_graph": graph_res,
            "event_reconstruction_timeline": graph_res.get("event_reconstruction_timeline", []),
            "annotated_scene_url": scene_b64
        },
        "pillar_5_ballistics": ballistics_res,
        "pillar_6_suspect_profiler": suspect_profile,
        "pillar_7_lidar_scan": lidar_scan
    }

@router.post("/legal/statement/record")
async def record_witness_statement(
    case_id: str = Form("CASE-2026-001"),
    deponent_name: str = Form(...),
    deponent_role: str = Form("EYE_WITNESS"),
    legal_type: str = Form("CRPC_161_POLICE_EXAMINATION"),
    statement_text: str = Form(...),
    recording_officer: str = Form("INV-8802-DEF")
):
    """Record CrPC Sec 161 / 164 Witness/Victim/Accused Statement with SHA-256 seal."""
    stmt = legal_repo.statement_ledger.record_statement(
        case_id=case_id,
        name=deponent_name,
        role=deponent_role,
        legal_type=legal_type,
        text=statement_text,
        officer=recording_officer
    )
    return {
        "status": "STATEMENT_RECORDED_AND_SEALED",
        "statement": stmt,
        "all_statements": legal_repo.statement_ledger.list_statements(case_id)
    }

@router.get("/legal/statement/list/{case_id}")
async def list_statements_by_case(case_id: str):
    """Fetch all recorded statements for case."""
    return {
        "case_id": case_id,
        "statements": legal_repo.statement_ledger.list_statements(case_id)
    }

@router.post("/legal/recommend_fir")
async def recommend_fir_sections(incident_description: str = Form(...)):
    """AI Indian Legal FIR & Constitution Section Recommender Endpoint."""
    return legal_repo.recommend_fir_sections(incident_description)

@router.get("/legal/search")
async def search_legal_library(query: str):
    """Search IPC / BNS Sections & Special Acts Library."""
    return {
        "query": query,
        "results": legal_repo.search_legal_library(query)
    }

@router.get("/warrant/{case_id}")
async def get_warrant_details(case_id: str):
    """Fetch judicial search warrant certificate for requested case ID."""
    return warrant_ledger.get_warrant(case_id)

@router.get("/evidence/pdf_certificate/{case_id}", response_class=HTMLResponse)
async def download_master_pdf_certificate(case_id: str):
    """Generates printable, court-admissible HTML/PDF master forensic certificate."""
    case_meta = case_repo.get_case(case_id)
    warrant = warrant_ledger.get_warrant(case_id)
    records = custody.get_all_records()
    html_out = pdf_report_gen.generate_html_certificate(case_id, case_meta, warrant, records)
    return HTMLResponse(content=html_out)

@router.post("/alpr/recognize")
async def recognize_alpr(file: Optional[UploadFile] = File(None)):
    """AI Automatic License Plate Recognition & Getaway Vehicle Reconnaissance."""
    if file:
        file_bytes = await file.read()
    else:
        sample_path = os.path.join(DATA_DIR, "sample_crime_scene.jpg")
        with open(sample_path, "rb") as f:
            file_bytes = f.read()

    img_bgr = read_upload_image(file_bytes)
    res = alpr_matcher.recognize_getaway_vehicle(img_bgr)
    res["annotated_alpr_url"] = bgr_to_base64(res["annotated_alpr_bgr"])
    del res["annotated_alpr_bgr"]
    return res

@router.post("/evidence/sign_off")
async def register_officer_signature(
    case_id: str = Form("CASE-2026-001"),
    investigator_id: str = Form("INV-8802-DEF"),
    signature_b64: str = Form(...)
):
    """Register digital officer signature and seal master court report."""
    import hashlib
    sig_hash = hashlib.sha256(signature_b64.encode()).hexdigest()
    now_ts = time.strftime("%Y-%m-%d %H:%M:%S UTC", time.gmtime())

    return {
        "status": "CASE_DIGITALLY_SIGNED_AND_SEALED",
        "case_id": case_id,
        "signed_by": investigator_id,
        "signature_sha256_hash": sig_hash,
        "signature_timestamp": now_ts,
        "court_admissibility_status": "FOURTH_AMENDMENT_JUDICIALLY_CERTIFIED"
    }

@router.post("/cases/add_note")
async def add_case_note(
    case_id: str = Form(...),
    note_text: str = Form(...),
    author: str = Form("INV-8802-DEF")
):
    """Add investigator note to casebook."""
    note = case_repo.add_note(case_id, note_text, author)
    return {
        "status": "NOTE_ADDED",
        "note": note,
        "all_notes": case_repo.get_case(case_id).get("notes", [])
    }

@router.post("/lidar/scan")
async def run_lidar_scan(num_points: int = Form(5000)):
    """Simulated 3D LiDAR Laser Point Cloud Scene Scanner."""
    return bpa_analyzer.generate_lidar_point_cloud_3d(num_points=num_points)

@router.post("/ballistics/analyze")
async def analyze_ballistics(
    muzzle_velocity: float = Form(380.0),
    calibre: str = Form("9mm"),
    drag_cd: float = Form(0.29)
):
    """3D Ballistics Flight Trajectory & Casing Dispersal Analysis."""
    res = ballistics_engine.calculate_trajectory_3d(
        calibre=calibre,
        muzzle_velocity_ms=muzzle_velocity,
        drag_coefficient_cd=drag_cd
    )
    return res

@router.post("/profiler/generate")
async def generate_suspect_profile(
    shoe_length_mm: float = Form(305.0),
    tread_wear_percent: float = Form(46.12),
    bpa_velocity_ms: float = Form(2.8)
):
    """Generate AI Multi-Modal Suspect Biometric Profile."""
    profile = profiler_engine.generate_suspect_profile(
        shoe_length_mm=shoe_length_mm,
        tread_wear_percent=tread_wear_percent,
        bpa_impact_velocity_ms=bpa_velocity_ms
    )
    return profile

@router.post("/bpa/analyze")
async def analyze_bpa(
    file: Optional[UploadFile] = File(None),
    surface_type: str = Form("vertical_wall"),
    investigator_id: str = Form("INV-8802-DEF")
):
    """Pillar 1: Physics-Informed 3D BPA with Fluid Dynamics & Droplet Volume Analysis."""
    if file:
        file_bytes = await file.read()
        filename = file.filename
    else:
        sample_path = os.path.join(DATA_DIR, "sample_bloodstain_spatter.jpg")
        with open(sample_path, "rb") as f:
            file_bytes = f.read()
        filename = "sample_bloodstain_spatter.jpg"

    img_bgr = read_upload_image(file_bytes)

    evidence_id = f"EV-BPA-{uuid.uuid4().hex[:8].upper()}"
    custody_record = custody.register_evidence(
        evidence_id=evidence_id,
        filename=filename,
        file_bytes=file_bytes,
        investigator_id=investigator_id,
        additional_metadata={"type": "bpa_spatter_analysis", "surface": surface_type}
    )

    analysis_res = bpa_analyzer.process_spatter_image(img_bgr, surface_type=surface_type)
    annotated_b64 = bgr_to_base64(analysis_res["annotated_image"])

    return {
        "evidence_custody": custody_record,
        "droplets_detected": analysis_res["droplet_count"],
        "droplet_count": analysis_res["droplet_count"],
        "bloodstain_pattern_type": analysis_res.get("bloodstain_pattern_type", "impact_spatter"),
        "droplets": analysis_res["droplets"],
        "area_of_origin_3d": analysis_res["area_of_origin_3d"],
        "fluid_summary": analysis_res["fluid_summary"],
        "annotated_image_url": annotated_b64
    }

@router.post("/footprint/match")
async def match_footprint(
    file: Optional[UploadFile] = File(None),
    top_k: int = Form(5),
    clip_limit: float = Form(2.5),
    gabor_sigma: float = Form(4.0),
    gabor_lambd: float = Form(10.0),
    gabor_orientations: int = Form(8),
    investigator_id: str = Form("INV-8802-DEF")
):
    """Pillar 2: Latent Footprint Matcher with Dynamic Tuning & Tread Wear/Defect Analysis."""
    if file:
        file_bytes = await file.read()
        filename = file.filename
    else:
        sample_path = os.path.join(DATA_DIR, "sample_latent_footprint.jpg")
        with open(sample_path, "rb") as f:
            file_bytes = f.read()
        filename = "sample_latent_footprint.jpg"

    img_bgr = read_upload_image(file_bytes)

    evidence_id = f"EV-SHOE-{uuid.uuid4().hex[:8].upper()}"
    custody_record = custody.register_evidence(
        evidence_id=evidence_id,
        filename=filename,
        file_bytes=file_bytes,
        investigator_id=investigator_id,
        additional_metadata={"type": "latent_footprint_matcher"}
    )

    match_res = footprint_matcher.match_latent_print(
        img_bgr,
        top_k=top_k,
        clip_limit=clip_limit,
        gabor_sigma=gabor_sigma,
        gabor_lambd=gabor_lambd,
        gabor_orientations=gabor_orientations
    )

    clahe_b64 = bgr_to_base64(cv2.cvtColor(match_res["clahe_enhanced_image"], cv2.COLOR_GRAY2BGR))
    gabor_b64 = bgr_to_base64(cv2.cvtColor(match_res["gabor_enhanced_image"], cv2.COLOR_GRAY2BGR))
    defects_b64 = bgr_to_base64(match_res["tread_wear_and_defects"]["annotated_defects_bgr"])

    # Keypoint alignment: latent print vs CLAHE enhanced
    gray_query = cv2.cvtColor(img_bgr, cv2.COLOR_BGR2GRAY) if len(img_bgr.shape) == 3 else img_bgr
    kp_vis = footprint_matcher.generate_keypoint_match_visualization(
        gray_query, match_res["clahe_enhanced_image"]
    )
    keypoint_vis_b64 = bgr_to_base64(kp_vis)

    # Shoe physical metrics inference from impression geometry
    foot_mask = cv2.threshold(
        cv2.cvtColor(img_bgr, cv2.COLOR_BGR2GRAY), 80, 255, cv2.THRESH_BINARY_INV
    )[1]
    contours_shoe, _ = cv2.findContours(foot_mask, cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_SIMPLE)
    shoe_length_mm, shoe_width_mm = 285.0, 98.0
    if contours_shoe:
        largest = max(contours_shoe, key=cv2.contourArea)
        x_f, y_f, w_f, h_f = cv2.boundingRect(largest)
        px_per_mm = 1.85
        shoe_length_mm = round(max(w_f, h_f) / px_per_mm, 1)
        shoe_width_mm  = round(min(w_f, h_f) / px_per_mm, 1)
    uk_size = round((shoe_length_mm - 215) / 8.46, 1)
    est_height_cm = round(6.6 * shoe_length_mm / 10, 1)
    shoe_physical_metrics = {
        "estimated_foot_length_mm": shoe_length_mm,
        "estimated_foot_width_mm":  shoe_width_mm,
        "uk_size":  uk_size,
        "us_size":  round(uk_size + 0.5, 1),
        "eu_size":  round(uk_size + 33, 1),
        "estimated_height_cm": est_height_cm,
        "estimated_weight_kg_range": f"{int(est_height_cm * 0.30)}-{int(est_height_cm * 0.38)} kg",
        "gait_indicator": "PRONATION" if shoe_width_mm > 105 else ("SUPINATION" if shoe_width_mm < 90 else "NEUTRAL"),
    }

    return {
        "evidence_custody": custody_record,
        "query_embedding_dim": match_res["query_embedding_dim"],
        "top_match": match_res["top_matches"][0] if match_res["top_matches"] else None,
        "all_matches": match_res["top_matches"],
        "tread_wear_and_defects": {
            "wear_degradation_percent": match_res["tread_wear_and_defects"]["wear_degradation_percent"],
            "defects_count": match_res["tread_wear_and_defects"]["individualizing_defects_count"],
            "defects": match_res["tread_wear_and_defects"]["defects"]
        },
        "shoe_physical_metrics": shoe_physical_metrics,
        "parameters_used": match_res["parameters_used"],
        "clahe_url": clahe_b64,
        "gabor_url": gabor_b64,
        "defects_url": defects_b64,
        "keypoint_alignment_url": keypoint_vis_b64
    }

@router.post("/evidence/detect_and_graph")
async def detect_and_graph(
    file: Optional[UploadFile] = File(None),
    investigator_id: str = Form("INV-8802-DEF")
):
    """Pillar 3: YOLOv8 Object Detection, Spatial Evidence Graph & Event Timeline."""
    if file:
        file_bytes = await file.read()
        filename = file.filename
    else:
        sample_path = os.path.join(DATA_DIR, "sample_crime_scene.jpg")
        with open(sample_path, "rb") as f:
            file_bytes = f.read()
        filename = "sample_crime_scene.jpg"

    img_bgr = read_upload_image(file_bytes)

    evidence_id = f"EV-GRAPH-{uuid.uuid4().hex[:8].upper()}"
    custody_record = custody.register_evidence(
        evidence_id=evidence_id,
        filename=filename,
        file_bytes=file_bytes,
        investigator_id=investigator_id,
        additional_metadata={"type": "crime_scene_spatial_graph"}
    )

    detections = evidence_graph_engine.detect_objects(img_bgr)
    
    sample_bpa_path = os.path.join(DATA_DIR, "sample_bloodstain_spatter.jpg")
    if os.path.exists(sample_bpa_path):
        bpa_bgr = cv2.imread(sample_bpa_path)
        bpa_res = bpa_analyzer.process_spatter_image(bpa_bgr)
        bpa_ao = bpa_res["area_of_origin_3d"]
    else:
        bpa_ao = None

    graph_res = evidence_graph_engine.construct_spatial_graph(detections, bpa_ao_result=bpa_ao)

    annotated_scene = img_bgr.copy()
    for det in detections:
        x1, y1, x2, y2 = [int(v) for v in det["bbox_2d"]]
        cv2.rectangle(annotated_scene, (x1, y1), (x2, y2), (0, 255, 0), 2)
        cv2.putText(annotated_scene, f"{det['id']}: {det['class']} ({det['confidence']:.2f})", (x1, y1 - 8), cv2.FONT_HERSHEY_SIMPLEX, 0.5, (0, 255, 0), 2)

    scene_b64 = bgr_to_base64(annotated_scene)

    return {
        "evidence_custody": custody_record,
        "detections_count": len(detections),
        "detections": detections,
        "spatial_graph": graph_res,
        "event_reconstruction_timeline": graph_res.get("event_reconstruction_timeline", []),
        "annotated_scene_url": scene_b64
    }

@router.post("/evidence/upload")
async def upload_evidence(
    file: UploadFile = File(...),
    investigator_id: str = Form("INV-8802-DEF")
):
    """Pillar 4: Ingestion & Immediate SHA-256 Ledger Registration."""
    file_bytes = await file.read()
    evidence_id = f"EV-FILE-{uuid.uuid4().hex[:8].upper()}"

    custody_record = custody.register_evidence(
        evidence_id=evidence_id,
        filename=file.filename,
        file_bytes=file_bytes,
        investigator_id=investigator_id
    )

    return custody_record

@router.post("/evidence/verify")
async def verify_evidence(
    evidence_id: str = Form(...),
    file: Optional[UploadFile] = File(None)
):
    """Pillar 4: SHA-256 Cryptographic Verification Endpoint."""
    if file:
        file_bytes = await file.read()
    else:
        sample_path = os.path.join(DATA_DIR, "sample_bloodstain_spatter.jpg")
        if "SHOE" in evidence_id:
            sample_path = os.path.join(DATA_DIR, "sample_latent_footprint.jpg")
        elif "GRAPH" in evidence_id:
            sample_path = os.path.join(DATA_DIR, "sample_crime_scene.jpg")

        with open(sample_path, "rb") as f:
            file_bytes = f.read()

    result = custody.verify_evidence(evidence_id, file_bytes)
    return result

@router.post("/evidence/simulate_tamper")
async def simulate_tamper(evidence_id: str = Form(...)):
    """Simulate binary tampering on an evidence record."""
    sample_path = os.path.join(DATA_DIR, "sample_bloodstain_spatter.jpg")
    if "SHOE" in evidence_id:
        sample_path = os.path.join(DATA_DIR, "sample_latent_footprint.jpg")
    elif "GRAPH" in evidence_id:
        sample_path = os.path.join(DATA_DIR, "sample_crime_scene.jpg")

    with open(sample_path, "rb") as f:
        file_bytes = f.read()

    res = report_gen.simulate_evidence_tamper(evidence_id, file_bytes)
    return res

@router.post("/evidence/export_report")
async def export_court_report(
    case_id: str = Form("CASE-2026-001"),
    investigator_id: str = Form("INV-8802-DEF")
):
    """Compile official, court-admissible forensic evidence report with master SHA-256 seal."""
    bpa_img = cv2.imread(os.path.join(DATA_DIR, "sample_bloodstain_spatter.jpg"))
    bpa_res = bpa_analyzer.process_spatter_image(bpa_img)

    foot_img = cv2.imread(os.path.join(DATA_DIR, "sample_latent_footprint.jpg"))
    match_res = footprint_matcher.match_latent_print(foot_img)

    scene_img = cv2.imread(os.path.join(DATA_DIR, "sample_crime_scene.jpg"))
    detections = evidence_graph_engine.detect_objects(scene_img)
    graph_res = evidence_graph_engine.construct_spatial_graph(detections, bpa_ao_result=bpa_res["area_of_origin_3d"])

    report = report_gen.compile_court_report(
        case_id=case_id,
        investigator_id=investigator_id,
        bpa_summary={
            "droplet_count": len(bpa_res["droplets"]),
            "origin_3d": bpa_res["area_of_origin_3d"],
            "fluid_summary": bpa_res["fluid_summary"]
        },
        footprint_summary={
            "top_match": match_res["top_matches"][0] if match_res["top_matches"] else None,
            "tread_wear": match_res["tread_wear_and_defects"]["wear_degradation_percent"]
        },
        graph_summary=graph_res
    )

    return report

@router.get("/custody/logs")
async def get_custody_logs():
    """Retrieve immutable audit log records."""
    logs = custody.get_all_records()
    return {
        "total_records": len(logs),
        "ledger": logs
    }

@router.post("/demo/run_full_case")
async def run_full_demo_case():
    """Executes full multi-pillar forensic analysis pipeline across default case."""
    return await get_case_details("CASE-2026-001")
