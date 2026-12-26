# ForensiX — Submission & Viva Readiness Checklist

Last verified: **2026-12-24** (post-Phase-5 verification pass). Every status below reflects an actually executed command in this environment—no unexecuted check is marked passed.

## 1. Environment & Weight Probe Results

| Package / Weight | Status | Version / Details |
| :--- | :--- | :--- |
| Python | **PASS** | `3.11.9` |
| `fastapi` | **PASS** | `0.140.0` |
| `uvicorn` | **PASS** | `0.47.0` |
| `pydantic` | **PASS** | `2.12.5` |
| `pytest` | **PASS** | `7.4.3` |
| `reportlab` | **PASS** | `4.2.5` (built-in ISO vector QR verified) |
| `cv2` / `numpy` / `scipy` / `PIL` | **PASS** | `4.13.0` / `2.1.3` / `1.16.2` / `11.3.0` |
| `ultralytics` + `yolov8n.pt` | **PASS (with env workaround)** | `8.4.17`, `yolov8n.pt` present (`6,549,796` bytes). Set `YOLO_CONFIG_DIR` to a writable directory to avoid `settings.json` sandbox permission errors. |
| `torch` | **PASS** | `2.10.0+cpu` |
| `torchvision` | **FAIL (BLOCKER)** | `RuntimeError: operator torchvision::nms does not exist` (`torch==2.10.0+cpu` / `torchvision==0.25.0` ABI mismatch). |
| `qrcode` | **MISSING (optional)** | Vector QR inside binary PDF + SVG `/certificate_qr/{case_id}` work natively without `qrcode`. |
| `insightface` + `onnxruntime` | **MISSING (optional)** | `~/.insightface/models` absent. Face engine honestly reports `DEGRADED_DETECT_ONLY` (OpenCV Haar), zero fake embeddings. |
| `paddleocr` / `easyocr` | **MISSING (optional)** | `~/.EasyOCR/model` & `~/.paddleocr` absent. ALPR honestly reports `OCR_UNAVAILABLE`, `plate_text: null`. |

### Ultralytics Writable Config Workaround
In restricted/sandboxed Windows shells where `%APPDATA%\Ultralytics\settings.json` is not writable:
```powershell
$env:YOLO_CONFIG_DIR = "$env:TEMP\forensix_ultralytics"
New-Item -ItemType Directory -Force -Path $env:YOLO_CONFIG_DIR | Out-Null
```
Verified: `ultralytics 8.4.17` imported cleanly with zero permission errors.

## 2. Verification Command Results

| Check | Command | Actual Status |
| :--- | :--- | :--- |
| Manifest Integrity | `python scripts\verify_manifest.py` | **PASS** — `34/34 verified` (exit `0`) |
| Frontend Lint | `cd frontend; npm run lint` | **PASS** — `0 errors`, `14 warnings` in untouched modules (exit `0`) |
| Frontend Build | `cd frontend; npm run build` | **PASS** — `✓ built in 2.34s` (`dist/assets/index-D6y_Ob2G.css` 42.57 kB, `index-_lxF7n7X.js` 904.63 kB; exit `0`) |
| Phase 1–5 + Eval + 9-Case Suite | `pytest tests/test_phase1_persistence.py tests/test_phase2_grounding.py tests/test_phase3_face_alpr.py tests/eval_grounding.py tests/test_all_scenarios.py -v` | **PASS (4 skipped)** — `29 passed, 4 skipped, 0 failed` (exit `0`) |
| Full `pytest -v tests/` | `pytest -v tests/ --tb=short` | **FAIL (collection error)** — `tests/test_forensix_core.py` failed collection on `torchvision::nms` (exit `2`) |
| `pytest tests/ --ignore=tests/test_forensix_core.py` | `pytest tests/ --ignore=tests/test_forensix_core.py --tb=no -q` | **26 passed, 4 skipped, 13 failed** — all 13 failures are legacy `urllib` tests calling `http://localhost:8000/api/v1` with no server running |
| Live Uvicorn Startup | `python -m uvicorn app.main:app --host 127.0.0.1 --port 8000` | **FAIL (blocked)** — crashes at startup importing `app/ai/footprint.py` → `torchvision.models` (`RuntimeError: operator torchvision::nms does not exist`); process stopped cleanly |
| Direct Isolated Smoke Checks | Python probe against temp SQLite DB | **PASS** — 9 cases, `AGENT_GROUNDED` (`GROUNDED`, 3 claims, 3 citations), `AGENT_ABSTAINED` (`INSUFFICIENT_EVIDENCE`), PDF `%PDF-1.4` (`8,160` bytes), SVG QR (`111,534` bytes), restart persistence (`note=True`, `stmt=True`), `FACE_STATUS=DEGRADED_DETECT_ONLY`, `ALPR_ENGINE=none` |

## 3. Honest Component Provenance Matrix

| Component | Current Mode | Truthful Status |
| :--- | :--- | :--- |
| Chain of Custody (`app/core/custody.py`) | Real SQLite + SHA-256 + EXIF | **VERIFIED** (1-byte mutation → `TAMPER_DETECTED`) |
| Warrants, Statements & Case Notes | Real SQLite persistence | **VERIFIED** (9 explicit warrants; unknown ID → `404 UNAVAILABLE`) |
| Dataset Manifest (`data_manifests/manifest.json`) | Real SHA-256 check | **VERIFIED** (34/34) |
| Hybrid Legal/Case Agent (`rag_index.py`, `grounded_agent.py`) | Real SQLite FTS5 + deterministic hash embeddings | **GROUNDED** / **INSUFFICIENT_EVIDENCE** abstention |
| Binary PDF & QR Seal (`app/core/pdf_report.py`) | Real ReportLab `%PDF-1.4` + ISO vector QR | **VERIFIED** (SVG QR endpoint native; PNG optional via `qrcode`) |
| BPA Geometry (`app/ai/bpa.py`) | Real OpenCV segmentation + 3D least-squares | **VERIFIED** on synthetic imagery (`is_synthetic: true`) |
| Suspect Profiler (`app/ai/profiler.py`) | Contour-derived anthropometrics | **ESTIMATED** (assumed `1.85 px/mm` scale; `UNAVAILABLE` if no contour) |
| 3D LiDAR Scanner (`app/ai/bpa.py`) | Seeded procedural point cloud | **SIMULATED** (labeled synthetic in UI & citations) |
| Face Intelligence (`app/ai/face_engine.py`) | OpenCV Haar fallback (InsightFace missing) | **DEGRADED_DETECT_ONLY** (zero fake embeddings; `requires_human_verification: true`) |
| ALPR OCR (`app/ai/alpr.py`) | No OCR package installed | **OCR_UNAVAILABLE** (`plate_text: null`, `registry_match: false`) |

## 4. Workspace Directory Rename Safety (`fianl year project` → `final year project`)
- **Result: SAFE to rename** (only **1** repository file references the string `fianl year project`: this `SUBMISSION_CHECKLIST.md` file).
- Zero Python modules, JS/JSX files, scripts, or `data_manifests/manifest.json` entries depend on the outer workspace directory name.
- *Caution*: close any open terminals/IDE servers before renaming, and note that any existing `.venv` created inside the folder would need recreating (shebang paths break on move).

## 5. Remediation Before Live Demo
1. Fix `torch`/`torchvision` in a clean `.venv` (matching wheels, e.g., `pip install --index-url https://download.pytorch.org/whl/cpu torch torchvision` then `pip install -r requirements.txt` minus conflicting pins). That single fix unblocks `uvicorn app.main:app`, `tests/test_forensix_core.py`, all 3 skipped `TestClient` tests, and the legacy HTTP test suite.
2. Optional for richer live demo: `pip install "qrcode[pil]"` (PNG QR), `pip install insightface onnxruntime` (Face `READY`), `pip install easyocr` or `paddleocr` (ALPR `OCR_VERIFIED`).
3. Reconcile 2 legacy test assertions if keeping them:
   - `tests/test_forensix_core.py::test_bpa_fluid_dynamics_and_3d_ao` (`total_spatter_volume_ul` / `ao["status"]` vs `app/ai/bpa.py`).
   - `tests/test_ultimate_frontiers.py::test_alpr_vehicle_recognition` (old static `"7XYZ982"` assertion).

## 6. Production Hardening & Stretch Benchmarks (Phases 6–8)
- **Phase 6 (Compute & Vision Optimization)**:
  - `app/core/compute_runtime.py`: bounded `ThreadPoolExecutor` (`ComputeExecutor`), thread-safe content-addressed `ContentAddressedLRUCache` keyed by `(evidence_sha256, pillar_version, params_hash)`, `select_execution_provider()` (`tensorrt`/`cuda`/`onnxruntime`/`cpu` fallback), `run_with_quantized_fallback()`, centralized `QUALITY_THRESHOLDS`, and per-pillar latency `telemetry` (`compute_ms`, `cache_hit`, `execution_provider`).
  - `GET /api/v1/compute/stats` + `scripts/benchmark_pillars.py` measured (5 iters, CPU, RSS **250.0 MB**):
    - `bpa`: cold p50 **31.21 ms** → cached **0.66 ms** (`origin_cosine=1.0`)
    - `footprint`: cold p50 **160.79 ms** → cached **0.97 ms** (`wear_delta_pct=0.0`)
    - `evidence_graph`: cold p50 **2.41 ms** → cached **0.05 ms** (`bbox_iou=1.0`)
    - `ballistics`: cold p50 **0.16 ms** → cached **0.03 ms** (`trajectory_cosine=1.0`)
    - `lidar`: cold p50 **20.36 ms** → cached **11.88 ms** (`count_delta=0`)
    - `face_detect`: cold p50 **4.10 ms** → cached **0.01 ms** (`count_delta=0`)
    - `alpr_ocr`: cold p50 **21.16 ms** → cached **0.51 ms** (`status_match=1.0`)
- **Phase 7 (Physics, 3D & Retrieval Hardening)**:
  - `app/ai/bpa.py`: RANSAC + Huber IRLS 3D Area-of-Origin solver (synthetic 8 inliers ± 2 mm + 2 wild outliers: **1.446 mm** error vs **96.969 mm** unweighted least-squares).
  - `app/ai/ballistics.py`: RK4 integrator guarded against half-step RK4 & Euler (**0.0000 mm** RK4 step error vs **4.0907 mm** Euler drift over 15 m).
  - `app/ai/profiler.py`: explicit `min` / `median` / `max` propagated `uncertainty_bounds`.
  - `app/ai/point_cloud.py` + `POST /api/v1/lidar/scan` + `ThreeScene3D.jsx` / `LiDARModule.jsx`: ASCII PLY/PCD parsing, voxel-grid downsampling, chunked streaming, and Three.js `dispose()` cleanup.
  - `app/legal/rag_index.py`: Reciprocal Rank Fusion (RRF, `k=60`) + exact statute/article boosting + calibrated `GroundedAgent` threshold (`0.35`).
- **Phase 8 (Cryptographic Custody & Chaos Hardening)**:
  - `app/core/db.py`: SQLite **WAL mode**, `busy_timeout=5000`, `run_with_sqlite_retry()` exponential backoff, and append-only `custody_chain` table.
  - `app/core/signing.py`: `OfficerSigner` supporting Ed25519 (`cryptography 41.0.7`) and HMAC-SHA256 from env vars (`FORENSIX_ED25519_PRIVATE_KEY_HEX` / `FORENSIX_HMAC_SECRET`) or explicit `DEV_EPHEMERAL` keys (zero hardcoded secrets).
  - `app/core/custody.py`: `prev_entry_hash` chaining + `verify_chain()` detecting mid-row mutation, signature tampering, and row deletion.
  - `GET /api/v1/custody/chain/verify`; chain-head, signature status, key mode, and verification instructions embedded in JSON reports, binary PDF certificates, and QR payloads.
