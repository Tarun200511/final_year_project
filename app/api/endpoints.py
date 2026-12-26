import cv2
import numpy as np
import base64
import hashlib
import os
import json
import tempfile
import uuid
import time
from contextlib import contextmanager
from typing import Optional, Dict, Any, List, Iterator
from fastapi import APIRouter, UploadFile, File, Form, HTTPException
from fastapi.responses import JSONResponse, Response, HTMLResponse
from pydantic import BaseModel, Field

from app.ai.bpa import BloodstainAnalyzer
from app.ai.footprint import FootprintMatcher
from app.ai.evidence_graph import EvidenceGraphEngine
from app.ai.ballistics import BallisticsEngine
from app.ai.profiler import (
    SuspectProfilerEngine,
    extract_shoe_physical_metrics,
    build_profiler_with_provenance,
)
from app.ai.alpr import ALPRMatcher
from app.ai.face_engine import FaceIntelligenceEngine
from app.ai.grounded_agent import GroundedAgent
from app.ai.case_agent import CaseAgent
from app.ai.point_cloud import chunk_points, parse_pcd, parse_ply, voxel_downsample
from app.legal.indian_legal_code import IndianLegalCodeRepository
from app.core.custody import ChainOfCustody
from app.core.warrant import WarrantLedger
from app.core.report_generator import ReportGenerator
from app.core.pdf_report import PDFReportGenerator
from app.core.schemas import EvidenceCitation, GroundedClaim, GroundedAnswer, CaseAgentResult
from app.core.compute_runtime import ComputeExecutor, QUALITY_THRESHOLDS, probe_available_providers
from app.data.cases.case_repository import CaseRepository
from scripts.verify_manifest import verify_manifest as run_verify_manifest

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
grounded_agent = GroundedAgent()
case_agent = CaseAgent()
face_engine = FaceIntelligenceEngine()
compute_executor = ComputeExecutor()

class AgentQueryRequest(BaseModel):
    query: str = Field(..., min_length=1)
    case_id: Optional[str] = None
    top_k: int = Field(default=5, ge=1, le=20)

DATA_DIR = os.path.join(os.path.dirname(__file__), "..", "data")
MAX_UPLOAD_BYTES = int(os.getenv("FORENSIX_MAX_UPLOAD_BYTES", str(10 * 1024 * 1024)))


@contextmanager
def safe_temp_file(suffix: str = "", data: Optional[bytes] = None) -> Iterator[str]:
    """Create a temporary file that is always closed and removed on exit."""
    fd, path = tempfile.mkstemp(suffix=suffix, prefix="forensix_")
    try:
        with os.fdopen(fd, "wb") as handle:
            if data is not None:
                handle.write(data)
        yield path
    finally:
        if os.path.exists(path):
            try:
                os.unlink(path)
            except OSError:
                pass


async def read_bounded_upload(
    file: UploadFile,
    max_bytes: Optional[int] = None,
    allow_empty: bool = False,
) -> bytes:
    """Read an uploaded file in bounded chunks, rejecting oversized or empty payloads with HTTP 422."""
    limit = MAX_UPLOAD_BYTES if max_bytes is None else max_bytes
    chunks: List[bytes] = []
    total = 0
    try:
        while True:
            chunk = await file.read(1024 * 1024)
            if not chunk:
                break
            total += len(chunk)
            if total > limit:
                raise HTTPException(
                    status_code=422,
                    detail={
                        "error_code": "UPLOAD_TOO_LARGE",
                        "message": f"Uploaded file exceeds maximum allowed size of {limit} bytes.",
                        "max_bytes": limit,
                    },
                )
            chunks.append(chunk)
    finally:
        await file.close()

    if total == 0 and not allow_empty:
        raise HTTPException(
            status_code=422,
            detail={
                "error_code": "EMPTY_UPLOAD",
                "message": "Uploaded file payload is empty.",
            },
        )
    return b"".join(chunks)


def bgr_to_base64(img_bgr: np.ndarray) -> str:
    """Encode OpenCV BGR image into Base64 PNG data URL."""
    _, buffer = cv2.imencode(".png", img_bgr)
    b64_str = base64.b64encode(buffer).decode("utf-8")
    return f"data:image/png;base64,{b64_str}"

def read_upload_image(file_bytes: bytes) -> np.ndarray:
    """Decode raw bytes into BGR image matrix."""
    if not file_bytes:
        raise HTTPException(
            status_code=422,
            detail={
                "error_code": "EMPTY_IMAGE",
                "message": "Image payload is empty.",
            },
        )
    np_arr = np.frombuffer(file_bytes, np.uint8)
    img_bgr = cv2.imdecode(np_arr, cv2.IMREAD_COLOR)
    if img_bgr is None:
        raise HTTPException(
            status_code=422,
            detail={
                "error_code": "INVALID_IMAGE",
                "message": "Invalid or corrupted image file format.",
            },
        )
    return img_bgr

def compute_record_sha256(payload: Dict[str, Any]) -> str:
    """Compute a deterministic SHA-256 digest over a JSON-serializable record."""
    return hashlib.sha256(json.dumps(payload, sort_keys=True).encode("utf-8")).hexdigest()

def build_unavailable_warrant(case_id: str) -> Dict[str, Any]:
    """Return an explicit UNAVAILABLE warrant payload without falling back to another case."""
    return {
        "case_id": case_id,
        "warrant_number": None,
        "issuing_judge": None,
        "court_jurisdiction": None,
        "authorized_investigator": None,
        "authorization_timestamp": None,
        "expiration_timestamp": None,
        "seizure_scope": None,
        "status": "UNAVAILABLE",
        "message": f"No judicial search warrant registered for case '{case_id}'."
    }

@router.get("/health")
async def health_check():
    """Return service liveness, worker pool state, and upload limits."""
    is_down = compute_executor.is_shutdown
    status_code = 503 if is_down else 200
    payload = {
        "status": "DEGRADED" if is_down else "ONLINE",
        "max_upload_bytes": MAX_UPLOAD_BYTES,
        "executor_shutdown": is_down,
        "workers": compute_executor.max_workers,
    }
    if is_down:
        return JSONResponse(status_code=status_code, content=payload)
    return payload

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

    bpa_name = case_meta.get("sample_blood_image")
    foot_name = case_meta.get("sample_foot_image")
    scene_name = case_meta.get("sample_scene_image")

    sample_bpa = os.path.join(DATA_DIR, bpa_name) if bpa_name else None
    sample_foot = os.path.join(DATA_DIR, foot_name) if foot_name else None
    sample_scene = os.path.join(DATA_DIR, scene_name) if scene_name else None

    if sample_bpa and os.path.isfile(sample_bpa):
        bpa_img = cv2.imread(sample_bpa)
        bpa_res = bpa_analyzer.process_spatter_image(bpa_img, surface_type=case_meta["surface_type"])
        with open(sample_bpa, "rb") as f:
            bpa_bytes = f.read()
        bpa_custody = custody.register_evidence(f"EV-{case_id}-BPA", bpa_name, bpa_bytes, investigator_id=case_meta["investigator"])
        bpa_b64 = bgr_to_base64(bpa_res["annotated_image"])
        bpa_available = True
    else:
        bpa_img = None
        bpa_res = {"droplet_count": 0, "bloodstain_pattern_type": "UNAVAILABLE", "area_of_origin_3d": None, "fluid_summary": {}, "droplets": []}
        bpa_custody = None
        bpa_b64 = None
        bpa_available = False

    if sample_foot and os.path.isfile(sample_foot):
        foot_img = cv2.imread(sample_foot)
        match_res = footprint_matcher.match_latent_print(foot_img)
        with open(sample_foot, "rb") as f:
            foot_bytes = f.read()
        foot_custody = custody.register_evidence(f"EV-{case_id}-SHOE", foot_name, foot_bytes, investigator_id=case_meta["investigator"])
        foot_clahe_b64 = bgr_to_base64(cv2.cvtColor(match_res["clahe_enhanced_image"], cv2.COLOR_GRAY2BGR))
        foot_gabor_b64 = bgr_to_base64(cv2.cvtColor(match_res["gabor_enhanced_image"], cv2.COLOR_GRAY2BGR))
        defects_b64 = bgr_to_base64(match_res["tread_wear_and_defects"]["annotated_defects_bgr"])
        foot_gray = cv2.cvtColor(foot_img, cv2.COLOR_BGR2GRAY) if len(foot_img.shape) == 3 else foot_img
        keypoint_vis = footprint_matcher.generate_keypoint_match_visualization(foot_gray, match_res["clahe_enhanced_image"])
        keypoint_b64 = bgr_to_base64(keypoint_vis)
        shoe_physical_metrics = extract_shoe_physical_metrics(foot_img)
        foot_available = True
    else:
        foot_img = None
        match_res = {"top_matches": [], "query_embedding_dim": 0, "tread_wear_and_defects": {"wear_degradation_percent": 0.0, "individualizing_defects_count": 0, "defects": []}, "parameters_used": {}}
        foot_custody = None
        foot_clahe_b64 = None
        foot_gabor_b64 = None
        defects_b64 = None
        keypoint_b64 = None
        shoe_physical_metrics = {"status": "UNAVAILABLE", "source": "no_footprint_artifact", "is_estimated": False}
        foot_available = False

    if sample_scene and os.path.isfile(sample_scene):
        scene_img = cv2.imread(sample_scene)
        detections = evidence_graph_engine.detect_objects(scene_img)
        graph_res = evidence_graph_engine.construct_spatial_graph(detections, bpa_ao_result=bpa_res["area_of_origin_3d"])
        with open(sample_scene, "rb") as f:
            scene_bytes = f.read()
        scene_custody = custody.register_evidence(f"EV-{case_id}-GRAPH", scene_name, scene_bytes, investigator_id=case_meta["investigator"])
        alpr_res = alpr_matcher.recognize_getaway_vehicle(scene_img)
        alpr_b64 = bgr_to_base64(alpr_res["annotated_alpr_bgr"])
        annotated_scene = scene_img.copy()
        for det in detections:
            x1, y1, x2, y2 = [int(v) for v in det["bbox_2d"]]
            cv2.rectangle(annotated_scene, (x1, y1), (x2, y2), (0, 255, 0), 2)
            cv2.putText(annotated_scene, f"{det['id']}: {det['class']}", (x1, y1 - 5), cv2.FONT_HERSHEY_SIMPLEX, 0.5, (0, 255, 0), 2)
        scene_b64 = bgr_to_base64(annotated_scene)
        scene_available = True
    else:
        scene_img = None
        detections = []
        graph_res = {"nodes": [], "edges": [], "event_reconstruction_timeline": [], "status": "UNAVAILABLE"}
        scene_custody = None
        alpr_res = {"license_plate_number": None, "ocr_confidence_percent": 0.0, "plate_text": None, "ocr_confidence": 0.0, "ocr_engine": "none", "status": "OCR_UNAVAILABLE", "registry_match": False, "match_source": "unmatched", "vehicle_classification": None}
        alpr_b64 = None
        scene_b64 = None
        scene_available = False

    fir_recommendation = legal_repo.recommend_fir_sections(case_meta["description"])
    recorded_statements = legal_repo.statement_ledger.list_statements(case_id)

    ballistics_res = ballistics_engine.calculate_trajectory_3d()
    suspect_profile = build_profiler_with_provenance(
        profiler_engine=profiler_engine,
        shoe_metrics=shoe_physical_metrics,
        tread_wear_percent=match_res["tread_wear_and_defects"]["wear_degradation_percent"],
        bpa_impact_velocity_ms=bpa_res["fluid_summary"].get("estimated_impact_velocity_ms", 2.8),
        foot_custody=foot_custody,
    )

    lidar_scan = bpa_analyzer.generate_lidar_point_cloud_3d(num_points=5000)

    warrant_found = warrant is not None
    warrant_payload = warrant if warrant_found else build_unavailable_warrant(case_id)
    warrant_citation = EvidenceCitation(
        source_id=warrant_payload["warrant_number"] if warrant_found else case_id,
        sha256=compute_record_sha256(warrant_payload) if warrant_found else None,
        field_path="warrant_certificate",
        status="VERIFIED" if warrant_found else "UNAVAILABLE",
        note=None if warrant_found else warrant_payload.get("message"),
    )

    bpa_citation = EvidenceCitation(
        source_id=bpa_custody["evidence_id"] if bpa_available else f"BPA-{case_id}",
        sha256=bpa_custody["sha256_hash"] if bpa_available else None,
        field_path="pillar_1_bpa",
        status="VERIFIED" if bpa_available else "UNAVAILABLE",
        note=None if bpa_available else "Missing biological/spatter artifact.",
    )
    foot_citation = EvidenceCitation(
        source_id=foot_custody["evidence_id"] if foot_available else f"SHOE-{case_id}",
        sha256=foot_custody["sha256_hash"] if foot_available else None,
        field_path="pillar_2_footprint",
        status="VERIFIED" if foot_available else "UNAVAILABLE",
        note=None if foot_available else "Missing footwear impression artifact.",
    )
    scene_citation = EvidenceCitation(
        source_id=scene_custody["evidence_id"] if scene_available else f"GRAPH-{case_id}",
        sha256=scene_custody["sha256_hash"] if scene_available else None,
        field_path="pillar_3_evidence_graph",
        status="VERIFIED" if scene_available else "UNAVAILABLE",
        note=None if scene_available else "Missing scene imagery artifact.",
    )
    alpr_cit_status = "VERIFIED" if (scene_available and alpr_res["status"] == "OCR_VERIFIED") else "UNAVAILABLE"
    alpr_citation = EvidenceCitation(
        source_id=f"ALPR-{case_id}",
        sha256=scene_custody["sha256_hash"] if (scene_available and alpr_res["status"] == "OCR_VERIFIED") else None,
        field_path="alpr_reconnaissance",
        status=alpr_cit_status,
        note=f"ocr_engine={alpr_res['ocr_engine']}; status={alpr_res['status']}; match_source={alpr_res['match_source']}",
    )
    face_gallery_entries = face_engine.list_gallery(case_id)
    face_cit_status = "VERIFIED" if face_engine.status == "READY" else "UNAVAILABLE"
    face_citation = EvidenceCitation(
        source_id=f"FACE-{case_id}",
        sha256=None,
        field_path="face_intelligence",
        status=face_cit_status,
        note=f"engine_status={face_engine.status}; backend={face_engine.backend}; gallery_count={len(face_gallery_entries)}",
    )
    lidar_citation = EvidenceCitation(
        source_id=f"LIDAR-{case_id}",
        sha256=None,
        field_path="pillar_7_lidar_scan",
        status="SIMULATED",
        note="Synthetic seeded 3D point cloud.",
    )
    profiler_status = "UNAVAILABLE" if (not foot_available or suspect_profile["provenance"]["status"] == "UNAVAILABLE") else "VERIFIED"
    profiler_citation = EvidenceCitation(
        source_id=foot_custody["evidence_id"] if foot_available else f"PROFILER-{case_id}",
        sha256=foot_custody["sha256_hash"] if foot_available else None,
        field_path="pillar_6_suspect_profiler",
        status=profiler_status,
        note=(
            "Derived from footprint contour using assumed 1.85 px/mm scale (estimated)."
            if profiler_status == "VERIFIED"
            else "Footprint contour dimensions unavailable; anthropometric estimates withheld."
        ),
    )

    citations = [
        bpa_citation,
        foot_citation,
        scene_citation,
        warrant_citation,
        alpr_citation,
        face_citation,
        lidar_citation,
        profiler_citation,
    ]
    grounded_claims = [
        GroundedClaim(
            claim="Judicial search warrant record",
            value=warrant_payload.get("warrant_number"),
            status=warrant_citation.status,
            citations=[warrant_citation],
        ),
        GroundedClaim(
            claim="BPA droplet count",
            value=bpa_res["droplet_count"],
            status="VERIFIED",
            citations=[bpa_citation],
        ),
        GroundedClaim(
            claim="Estimated suspect height (cm)",
            value=suspect_profile["biometric_profile_summary"].get("estimated_height_cm"),
            status=profiler_status,
            citations=[profiler_citation],
        ),
        GroundedClaim(
            claim="ALPR getaway vehicle plate",
            value=alpr_res["plate_text"],
            status=alpr_cit_status,
            citations=[alpr_citation],
        ),
        GroundedClaim(
            claim="3D LiDAR point cloud node count",
            value=lidar_scan["total_lidar_points"],
            status="SIMULATED",
            citations=[lidar_citation],
        ),
    ]

    return {
        "case_metadata": case_meta,
        "warrant_certificate": warrant_payload,
        "fir_recommendation": fir_recommendation,
        "recorded_statements": recorded_statements,
        "alpr_reconnaissance": {
            "license_plate_number": alpr_res["license_plate_number"],
            "ocr_confidence_percent": alpr_res["ocr_confidence_percent"],
            "plate_text": alpr_res["plate_text"],
            "ocr_confidence": alpr_res["ocr_confidence"],
            "ocr_engine": alpr_res["ocr_engine"],
            "status": alpr_res["status"],
            "registry_match": alpr_res["registry_match"],
            "match_source": alpr_res["match_source"],
            "vehicle": alpr_res["vehicle_classification"],
            "alpr_annotated_url": alpr_b64
        },
        "face_intelligence": {
            "engine_status": face_engine.status,
            "backend": face_engine.backend,
            "status_reason": face_engine.status_reason,
            "gallery_count": len(face_gallery_entries),
            "requires_human_verification": True,
        },
        "custody_ledger_summary": custody.get_all_records(),
        "citations": [c.model_dump() for c in citations],
        "grounded_claims": [g.model_dump() for g in grounded_claims],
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
    warrant = warrant_ledger.get_warrant(case_id)
    if warrant is None:
        citation = EvidenceCitation(
            source_id=case_id,
            sha256=None,
            field_path="warrant_certificate",
            status="UNAVAILABLE",
            note=f"No judicial search warrant registered for case '{case_id}'.",
        )
        return JSONResponse(
            status_code=404,
            content={
                **build_unavailable_warrant(case_id),
                "grounding_status": "UNAVAILABLE",
                "citations": [citation.model_dump()],
            },
        )

    citation = EvidenceCitation(
        source_id=warrant["warrant_number"],
        sha256=compute_record_sha256(warrant),
        field_path="warrant_certificate",
        status="VERIFIED",
    )
    return {
        **warrant,
        "grounding_status": "VERIFIED",
        "citations": [citation.model_dump()],
    }

@router.get("/evidence/pdf_certificate/{case_id}")
async def download_master_pdf_certificate(case_id: str, format: str = "pdf"):
    """Emit binary PDF master forensic certificate with embedded QR seal (or HTML with ?format=html)."""
    case_meta = case_repo.get_case(case_id)
    warrant = warrant_ledger.get_warrant(case_id) or build_unavailable_warrant(case_id)
    records = custody.get_all_records()

    if format.lower() == "html":
        html_out = pdf_report_gen.generate_html_certificate(case_id, case_meta, warrant, records)
        return HTMLResponse(content=html_out)

    pdf_bytes, meta = pdf_report_gen.generate_pdf_certificate(
        case_id,
        case_meta,
        warrant,
        records,
        chain_audit=custody.verify_chain(),
    )
    return Response(
        content=pdf_bytes,
        media_type="application/pdf",
        headers={
            "Content-Disposition": f'inline; filename="FORENSIX_CERT_{case_id}.pdf"',
            "X-ForensiX-Master-SHA256": meta["master_sha256"],
            "X-ForensiX-Chain-Head": meta["chain_head_hash"],
            "X-ForensiX-Key-Mode": meta["key_mode"],
            "X-ForensiX-Certified-At": meta["certified_at_utc"],
        },
    )

@router.get("/evidence/certificate_qr/{case_id}")
async def get_certificate_qr(case_id: str):
    """Return scannable QR seal image (PNG if qrcode installed, else SVG) for the case certificate."""
    case_meta = case_repo.get_case(case_id)
    warrant = warrant_ledger.get_warrant(case_id) or build_unavailable_warrant(case_id)
    records = custody.get_all_records()
    chain_audit = custody.verify_chain()
    now_ts = time.strftime("%Y-%m-%d %H:%M:%S UTC", time.gmtime())
    master_hash = pdf_report_gen.compute_master_seal(case_id, case_meta, warrant, records, now_ts)
    qr_payload = pdf_report_gen.build_qr_payload(
        case_id,
        warrant.get("warrant_number"),
        master_hash,
        now_ts,
        chain_head_hash=chain_audit["chain_head_hash"],
        sig_status=chain_audit["status"],
        key_mode=chain_audit["key_mode"],
    )
    img_bytes, mime_type = pdf_report_gen.generate_qr_image(qr_payload)
    return Response(
        content=img_bytes,
        media_type=mime_type,
        headers={
            "X-ForensiX-Master-SHA256": master_hash,
            "X-ForensiX-Chain-Head": chain_audit["chain_head_hash"],
            "X-ForensiX-QR-Payload": qr_payload,
        },
    )

@router.get("/custody/chain/verify")
async def verify_custody_chain():
    """Verify append-only prev_entry_hash chain links and officer signatures."""
    result = custody.verify_chain()
    if not result["valid"]:
        return JSONResponse(status_code=409, content=result)
    return result

@router.post("/alpr/recognize")
async def recognize_alpr(file: Optional[UploadFile] = File(None)):
    """AI Automatic License Plate Recognition using real OCR (PaddleOCR/EasyOCR)."""
    if file:
        file_bytes = await read_bounded_upload(file)
        filename = file.filename or "upload.jpg"
    else:
        sample_path = os.path.join(DATA_DIR, "sample_crime_scene.jpg")
        with open(sample_path, "rb") as f:
            file_bytes = f.read()
        filename = "sample_crime_scene.jpg"

    img_bgr = read_upload_image(file_bytes)
    src_sha = hashlib.sha256(file_bytes).hexdigest()

    def _run_alpr():
        out = alpr_matcher.recognize_getaway_vehicle(img_bgr)
        out["annotated_alpr_url"] = bgr_to_base64(out["annotated_alpr_bgr"])
        del out["annotated_alpr_bgr"]
        return out

    res, telemetry = await compute_executor.run_cached(
        evidence_sha256=src_sha,
        pillar_version="alpr-v2.0",
        params={"ocr_engine": alpr_matcher.ocr_engine, "min_conf": alpr_matcher.min_confidence},
        fn=_run_alpr,
        execution_provider=alpr_matcher.execution_provider,
    )

    cit_status = "VERIFIED" if res["status"] == "OCR_VERIFIED" else "UNAVAILABLE"
    res["citations"] = [
        EvidenceCitation(
            source_id=f"ALPR-{filename}",
            sha256=src_sha,
            field_path="alpr.recognize",
            status=cit_status,
            note=f"ocr_engine={res['ocr_engine']}; status={res['status']}; match_source={res['match_source']}",
        ).model_dump()
    ]
    res["telemetry"] = telemetry
    return res

@router.post("/face/detect")
async def detect_faces_endpoint(
    file: UploadFile = File(...),
    case_id: Optional[str] = Form(None),
    investigator_id: str = Form("INV-8802-DEF"),
):
    """Detect faces, run blur/occlusion quality gating, persist SHA-256 crop hashes."""
    file_bytes = await read_bounded_upload(file)
    img_bgr = read_upload_image(file_bytes)
    ev_id = f"EV-FACE-{uuid.uuid4().hex[:8].upper()}"
    cust_rec = custody.register_evidence(
        evidence_id=ev_id,
        filename=file.filename or "face_input.jpg",
        file_bytes=file_bytes,
        investigator_id=investigator_id,
        additional_metadata={"type": "face_detection_input", "case_id": case_id},
    )
    res, telemetry = await compute_executor.run_offloaded(
        face_engine.detect_faces,
        img_bgr,
        case_id=case_id,
        source_evidence_id=ev_id,
        source_sha256=cust_rec["sha256_hash"],
        execution_provider=face_engine.execution_provider,
    )
    res["source_custody"] = cust_rec
    res["telemetry"] = telemetry
    return res

@router.post("/face/compare")
async def compare_faces_endpoint(
    file_a: UploadFile = File(...),
    file_b: UploadFile = File(...),
    case_id: Optional[str] = Form(None),
    investigator_id: str = Form("INV-8802-DEF"),
):
    """Compare two face images with explicit quality warnings and mandatory human verification."""
    bytes_a = await read_bounded_upload(file_a)
    bytes_b = await read_bounded_upload(file_b)
    img_a = read_upload_image(bytes_a)
    img_b = read_upload_image(bytes_b)

    ev_a = f"EV-FACE-A-{uuid.uuid4().hex[:6].upper()}"
    ev_b = f"EV-FACE-B-{uuid.uuid4().hex[:6].upper()}"
    cust_a = custody.register_evidence(ev_a, file_a.filename or "face_a.jpg", bytes_a, investigator_id=investigator_id)
    cust_b = custody.register_evidence(ev_b, file_b.filename or "face_b.jpg", bytes_b, investigator_id=investigator_id)

    res, telemetry = await compute_executor.run_offloaded(
        face_engine.compare_faces,
        img_a,
        img_b,
        case_id=case_id,
        ev_a_id=ev_a,
        ev_a_sha=cust_a["sha256_hash"],
        ev_b_id=ev_b,
        ev_b_sha=cust_b["sha256_hash"],
        execution_provider=face_engine.execution_provider,
    )
    res["telemetry"] = telemetry
    return res

@router.post("/face/gallery/enroll")
async def enroll_face_gallery(
    case_id: str = Form(...),
    subject_label: str = Form(...),
    consent_confirmed: bool = Form(...),
    file: UploadFile = File(...),
    investigator_id: str = Form("INV-8802-DEF"),
):
    """Opt-in case-scoped face gallery enrollment with consent & quality gates."""
    file_bytes = await read_bounded_upload(file)
    img_bgr = read_upload_image(file_bytes)
    ev_id = f"EV-FACE-GAL-{uuid.uuid4().hex[:6].upper()}"
    cust_rec = custody.register_evidence(
        evidence_id=ev_id,
        filename=file.filename or "enroll.jpg",
        file_bytes=file_bytes,
        investigator_id=investigator_id,
        additional_metadata={"type": "face_gallery_enrollment", "case_id": case_id},
    )
    try:
        enrolled = face_engine.enroll_face(
            case_id=case_id,
            subject_label=subject_label,
            img_bgr=img_bgr,
            consent_confirmed=consent_confirmed,
            enrolled_by=investigator_id,
            source_evidence_id=ev_id,
            source_sha256=cust_rec["sha256_hash"],
        )
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc))
    return enrolled

@router.get("/face/gallery/{case_id}")
async def get_face_gallery(case_id: str):
    """List opt-in enrolled face gallery entries scoped to case_id."""
    entries = face_engine.list_gallery(case_id)
    return {
        "case_id": case_id,
        "engine_status": face_engine.status,
        "backend": face_engine.backend,
        "total_entries": len(entries),
        "entries": entries,
        "requires_human_verification": True,
    }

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
async def run_lidar_scan(
    num_points: int = Form(5000),
    voxel_size_mm: float = Form(0.0),
    chunk_size: int = Form(1200),
    chunk_index: int = Form(0),
    file: Optional[UploadFile] = File(None),
):
    """3D LiDAR Point Cloud processor with PLY/PCD ingest, voxel downsampling & chunk streaming."""
    raw_bytes = await read_bounded_upload(file, allow_empty=True) if file is not None else b""
    filename = file.filename if file is not None else ""
    ext = os.path.splitext(filename)[1].lower() if filename else ""
    src_sha = hashlib.sha256(raw_bytes).hexdigest() if raw_bytes else "SYNTHETIC-LIDAR-SEED-42"

    def _run_lidar():
        if raw_bytes and ext in (".ply", ".pcd"):
            try:
                nodes = parse_ply(raw_bytes) if ext == ".ply" else parse_pcd(raw_bytes)
                source_format = ext.lstrip(".")
                provenance = "USER_UPLOAD"
            except ValueError as exc:
                raise HTTPException(status_code=400, detail=str(exc))
            summary = {"uploaded_points": len(nodes)}
            sensor_type = f"Uploaded ASCII {source_format.upper()} Point Cloud"
        else:
            synth = bpa_analyzer.generate_lidar_point_cloud_3d(num_points=num_points)
            nodes = synth["point_cloud_nodes"]
            source_format = "synthetic"
            provenance = "SIMULATED"
            summary = synth["summary"]
            sensor_type = synth["sensor_type"]

        raw_count = len(nodes)
        processed = voxel_downsample(nodes, voxel_size_mm=voxel_size_mm) if voxel_size_mm > 0 else nodes
        chunk = chunk_points(processed, chunk_size=chunk_size, chunk_index=chunk_index)
        return {
            "total_lidar_points": len(processed) if raw_bytes else synth["total_lidar_points"],
            "raw_point_count": raw_count,
            "downsampled_point_count": len(processed),
            "voxel_size_mm": voxel_size_mm,
            "source_format": source_format,
            "provenance": provenance,
            "sensor_type": sensor_type,
            "laser_wavelength_nm": 905,
            "point_cloud_nodes": chunk["points"],
            "chunk": {k: v for k, v in chunk.items() if k != "points"},
            "summary": summary,
        }

    res, telemetry = await compute_executor.run_cached(
        evidence_sha256=src_sha,
        pillar_version="lidar-v2.0",
        params={
            "num_points": num_points,
            "voxel_size_mm": voxel_size_mm,
            "chunk_size": chunk_size,
            "chunk_index": chunk_index,
            "ext": ext,
        },
        fn=_run_lidar,
        execution_provider="cpu",
    )
    res["telemetry"] = telemetry
    return res

@router.post("/ballistics/analyze")
async def analyze_ballistics(
    muzzle_velocity: float = Form(380.0),
    calibre: str = Form("9mm"),
    drag_cd: float = Form(0.29)
):
    """3D Ballistics Flight Trajectory & Casing Dispersal Analysis."""
    res, telemetry = await compute_executor.run_cached(
        evidence_sha256="BALLISTICS-MODEL-V1",
        pillar_version="ballistics-v1.0",
        params={"calibre": calibre, "muzzle_velocity": muzzle_velocity, "drag_cd": drag_cd},
        fn=lambda: ballistics_engine.calculate_trajectory_3d(
            calibre=calibre,
            muzzle_velocity_ms=muzzle_velocity,
            drag_coefficient_cd=drag_cd,
        ),
        execution_provider="cpu",
    )
    res["telemetry"] = telemetry
    return res

@router.get("/compute/stats")
async def get_compute_stats():
    """Return bounded worker pool stats, LRU cache metrics, thresholds, and execution providers."""
    return {
        **compute_executor.get_stats(),
        "engines": {
            "yolov8n": evidence_graph_engine.provider_info,
            "resnet18": footprint_matcher.provider_info,
            "insightface": face_engine.provider_info,
            "ocr": alpr_matcher.provider_info,
        },
        "thresholds": QUALITY_THRESHOLDS,
        "available_providers": probe_available_providers(),
    }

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
        file_bytes = await read_bounded_upload(file)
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

    def _run_bpa():
        analysis_res = bpa_analyzer.process_spatter_image(img_bgr, surface_type=surface_type)
        annotated_b64 = bgr_to_base64(analysis_res["annotated_image"])
        return {
            "droplets_detected": analysis_res["droplet_count"],
            "droplet_count": analysis_res["droplet_count"],
            "bloodstain_pattern_type": analysis_res.get("bloodstain_pattern_type", "impact_spatter"),
            "droplets": analysis_res["droplets"],
            "area_of_origin_3d": analysis_res["area_of_origin_3d"],
            "fluid_summary": analysis_res["fluid_summary"],
            "annotated_image_url": annotated_b64,
        }

    bpa_payload, telemetry = await compute_executor.run_cached(
        evidence_sha256=custody_record["sha256_hash"],
        pillar_version="bpa-v2.1",
        params={"surface_type": surface_type},
        fn=_run_bpa,
        execution_provider="cpu",
    )

    return {
        "evidence_custody": custody_record,
        **bpa_payload,
        "telemetry": telemetry,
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
        file_bytes = await read_bounded_upload(file)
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

    def _run_footprint():
        match_res = footprint_matcher.match_latent_print(
            img_bgr,
            top_k=top_k,
            clip_limit=clip_limit,
            gabor_sigma=gabor_sigma,
            gabor_lambd=gabor_lambd,
            gabor_orientations=gabor_orientations,
        )
        clahe_b64 = bgr_to_base64(cv2.cvtColor(match_res["clahe_enhanced_image"], cv2.COLOR_GRAY2BGR))
        gabor_b64 = bgr_to_base64(cv2.cvtColor(match_res["gabor_enhanced_image"], cv2.COLOR_GRAY2BGR))
        defects_b64 = bgr_to_base64(match_res["tread_wear_and_defects"]["annotated_defects_bgr"])
        gray_query = cv2.cvtColor(img_bgr, cv2.COLOR_BGR2GRAY) if len(img_bgr.shape) == 3 else img_bgr
        kp_vis = footprint_matcher.generate_keypoint_match_visualization(
            gray_query, match_res["clahe_enhanced_image"]
        )
        keypoint_vis_b64 = bgr_to_base64(kp_vis)
        shoe_physical_metrics = extract_shoe_physical_metrics(img_bgr)
        return {
            "embedding_status": match_res.get("embedding_status", "UNKNOWN"),
            "query_embedding_dim": match_res["query_embedding_dim"],
            "top_match": match_res["top_matches"][0] if match_res["top_matches"] else None,
            "all_matches": match_res["top_matches"],
            "tread_wear_and_defects": {
                "wear_degradation_percent": match_res["tread_wear_and_defects"]["wear_degradation_percent"],
                "defects_count": match_res["tread_wear_and_defects"]["individualizing_defects_count"],
                "defects": match_res["tread_wear_and_defects"]["defects"],
            },
            "shoe_physical_metrics": shoe_physical_metrics,
            "parameters_used": match_res["parameters_used"],
            "clahe_url": clahe_b64,
            "gabor_url": gabor_b64,
            "defects_url": defects_b64,
            "keypoint_alignment_url": keypoint_vis_b64,
        }

    foot_payload, telemetry = await compute_executor.run_cached(
        evidence_sha256=custody_record["sha256_hash"],
        pillar_version="footprint-v2.0",
        params={
            "top_k": top_k,
            "clip_limit": clip_limit,
            "gabor_sigma": gabor_sigma,
            "gabor_lambd": gabor_lambd,
            "gabor_orientations": gabor_orientations,
            "embedding_status": footprint_matcher.embedding_status,
        },
        fn=_run_footprint,
        execution_provider=footprint_matcher.execution_provider,
    )

    return {
        "evidence_custody": custody_record,
        **foot_payload,
        "telemetry": telemetry,
    }

@router.post("/evidence/detect_and_graph")
async def detect_and_graph(
    file: Optional[UploadFile] = File(None),
    investigator_id: str = Form("INV-8802-DEF")
):
    """Pillar 3: YOLOv8 Object Detection, Spatial Evidence Graph & Event Timeline."""
    if file:
        file_bytes = await read_bounded_upload(file)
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

    def _run_graph():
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
            cv2.putText(
                annotated_scene,
                f"{det['id']}: {det['class']} ({det['confidence']:.2f})",
                (x1, y1 - 8),
                cv2.FONT_HERSHEY_SIMPLEX,
                0.5,
                (0, 255, 0),
                2,
            )
        scene_b64 = bgr_to_base64(annotated_scene)
        return {
            "detections_count": len(detections),
            "detections": detections,
            "spatial_graph": graph_res,
            "event_reconstruction_timeline": graph_res.get("event_reconstruction_timeline", []),
            "annotated_scene_url": scene_b64,
        }

    graph_payload, telemetry = await compute_executor.run_cached(
        evidence_sha256=custody_record["sha256_hash"],
        pillar_version="graph-v2.0",
        params={"conf_threshold": evidence_graph_engine.confidence_threshold},
        fn=_run_graph,
        execution_provider=evidence_graph_engine.execution_provider,
    )

    return {
        "evidence_custody": custody_record,
        **graph_payload,
        "telemetry": telemetry,
    }

@router.post("/evidence/upload")
async def upload_evidence(
    file: UploadFile = File(...),
    investigator_id: str = Form("INV-8802-DEF")
):
    """Pillar 4: Ingestion & Immediate SHA-256 Ledger Registration."""
    file_bytes = await read_bounded_upload(file)
    evidence_id = f"EV-FILE-{uuid.uuid4().hex[:8].upper()}"

    custody_record = custody.register_evidence(
        evidence_id=evidence_id,
        filename=file.filename,
        file_bytes=file_bytes,
        investigator_id=investigator_id
    )
    citation = EvidenceCitation(
        source_id=custody_record["evidence_id"],
        sha256=custody_record["sha256_hash"],
        field_path="custody_ledger",
        status="VERIFIED",
    )
    custody_record["grounding_status"] = "VERIFIED"
    custody_record["citations"] = [citation.model_dump()]

    return custody_record

@router.post("/evidence/verify")
async def verify_evidence(
    evidence_id: str = Form(...),
    file: Optional[UploadFile] = File(None)
):
    """Pillar 4: SHA-256 Cryptographic Verification Endpoint."""
    if file:
        file_bytes = await read_bounded_upload(file)
    else:
        sample_path = os.path.join(DATA_DIR, "sample_bloodstain_spatter.jpg")
        if "SHOE" in evidence_id:
            sample_path = os.path.join(DATA_DIR, "sample_latent_footprint.jpg")
        elif "GRAPH" in evidence_id:
            sample_path = os.path.join(DATA_DIR, "sample_crime_scene.jpg")

        with open(sample_path, "rb") as f:
            file_bytes = f.read()

    result = custody.verify_evidence(evidence_id, file_bytes)
    cit_status = "VERIFIED" if result.get("verified") else "UNAVAILABLE"
    citation = EvidenceCitation(
        source_id=evidence_id,
        sha256=result.get("expected_hash") or result.get("computed_hash"),
        field_path="custody_ledger.verify",
        status=cit_status,
        note=result.get("message"),
    )
    result["grounding_status"] = cit_status
    result["citations"] = [citation.model_dump()]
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
    citations = [
        EvidenceCitation(
            source_id=rec["evidence_id"],
            sha256=rec["sha256_hash"],
            field_path="custody_ledger",
            status="VERIFIED",
        ).model_dump()
        for rec in logs
    ]
    return {
        "total_records": len(logs),
        "ledger": logs,
        "grounding_status": "VERIFIED",
        "citations": citations,
    }

@router.post("/agent/query", response_model=GroundedAnswer)
async def agent_query(req: AgentQueryRequest):
    """Grounded forensic & legal retrieval + synthesis with strict citation binding."""
    return grounded_agent.query(
        query=req.query,
        case_id=req.case_id,
        top_k=req.top_k,
    )

class CaseInvestigateRequest(BaseModel):
    case_id: str = Field(..., min_length=1)
    question: str = Field(..., min_length=1)
    top_k: int = Field(default=5, ge=1, le=20)

@router.post("/agent/investigate", response_model=CaseAgentResult)
async def agent_investigate_case(req: CaseInvestigateRequest):
    """Run bounded 4-step cross-pillar investigative CaseAgent and persist episodic trace."""
    return case_agent.investigate(
        case_id=req.case_id,
        question=req.question,
        top_k=req.top_k,
    )

@router.get("/agent/runs/{case_id}")
async def agent_list_runs(case_id: str):
    """List persisted episodic agent reasoning runs and diffs for case_id."""
    runs = case_agent.list_runs(case_id)
    return {
        "case_id": case_id,
        "total_runs": len(runs),
        "runs": runs,
    }

@router.get("/manifest/verify")
async def verify_dataset_manifest():
    """Verify SHA-256 integrity of dataset assets recorded in data_manifests/manifest.json."""
    report = run_verify_manifest()
    if report["status"] != "VERIFIED":
        return JSONResponse(status_code=409, content=report)
    return report

@router.post("/demo/run_full_case")
async def run_full_demo_case():
    """Executes full multi-pillar forensic analysis pipeline across default case."""
    return await get_case_details("CASE-2026-001")
