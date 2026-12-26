# ForensiX — AI Edge Crime Scene Intelligence Platform

Full-stack forensic reconstruction workstation combining a **FastAPI** backend (`app/`) and a **React 19 + Vite 8 + Tailwind CSS v4 + Three.js** frontend (`frontend/`).

## Features
- **Pillar 1 — 3D Bloodstain Pattern Analysis (BPA) & LiDAR** (`app/ai/bpa.py`): HSV + CIE LAB segmentation, ellipse fitting, impact angle/velocity/volume, weighted least-squares 3D Area of Origin, and synthetic 3D LiDAR point cloud generation.
- **Pillar 2 — Latent Footwear Matcher** (`app/ai/footprint.py`): CLAHE + multi-orientation Gabor filtering, ResNet-18 512-d embeddings matched against `app/data/reference_treads.json`, tread wear %, Canny CIC defects, and ORB keypoint alignment.
- **Pillar 3 — Spatial Evidence Graph** (`app/ai/evidence_graph.py`): YOLOv8n detection (`yolov8n.pt`, with Canny contour fallback), pairwise distances, and T0–T3 timeline reconstruction.
- **Pillar 4 — Chain of Custody, Warrants & Reporting** (`app/core/`): SQLite-backed SHA-256 evidence ledger, EXIF extraction, tamper simulation, judicial warrant records for `CASE-2026-001` through `CASE-2026-009`, JSON reports, and printable HTML certificates.
- **Pillars 5–6 — 3D Ballistics & Suspect Profiler** (`app/ai/ballistics.py`, `app/ai/profiler.py`): Drag-aware trajectory simulation, casing dispersal zone, and anthropometric profiling derived from footprint contours with explicit provenance metadata.
- **ALPR & Indian Legal Suite** (`app/ai/alpr.py`, `app/legal/indian_legal_code.py`): Simulated license plate reconnaissance, IPC/BNS FIR recommender, and SQLite-persisted CrPC 161/164 witness statements.

## Persistence & Grounding Contract (Phase 1)
All runtime records persist in `app/data/custody_ledger.db` (tests use isolated temp DBs or `app/data/test_custody.db`):
- `custody_ledger` — SHA-256 evidence hashes and EXIF JSON
- `witness_statements` — CrPC 161/164 / BNSS 180/183 statements
- `case_notes` — investigator notes across `CASE-2026-001` through `CASE-2026-009`
- `warrants` — explicit warrant records for all 9 cases (unknown IDs return HTTP `404` with `status: "UNAVAILABLE"`)

Shared Pydantic schemas in `app/core/schemas.py` expose `EvidenceCitation` (`VERIFIED | SIMULATED | UNAVAILABLE`) and `GroundedClaim` on case details, warrant, and custody API responses.

## Setup (Python 3.11.9)
```powershell
python -m venv .venv
.venv\Scripts\Activate.ps1
pip install -r requirements.txt
```

## Run Locally
Start the FastAPI backend (serves `/api/v1/*`, `/docs`, and the built frontend from `frontend/dist/`):
```powershell
uvicorn app.main:app --host 0.0.0.0 --port 8000 --reload
```

For frontend development with HMR:
```powershell
cd frontend
npm install
npm run dev
```

Rebuild the production frontend bundle:
```powershell
cd frontend
npm run build
```

## Run Tests
Phase 1 persistence, warrant, provenance, and schema tests (no live server required):
```powershell
pytest tests/test_phase1_persistence.py
```

Full test suite (note: several legacy `unittest` files call `http://localhost:8000/api/v1` and require the server running on port 8000):
```powershell
pytest tests/
```

## Prototype Notes
- **ALPR** (`app/ai/alpr.py`) and **3D LiDAR** (`bpa.py:generate_lidar_point_cloud_3d`) are simulated/synthetic and tagged `SIMULATED` in API citations.
- Footprint-to-profiler height/size estimates use an assumed `1.85 px/mm` scale and carry explicit `provenance` flags (`is_estimated`, `source`, `status`). When contours are absent, length-dependent fields return `None` / `UNAVAILABLE`.
- Printable court certificates (`app/core/pdf_report.py`) currently render styled HTML rather than binary PDFs.
