import os
import sqlite3
from contextlib import asynccontextmanager

from fastapi import FastAPI, Request
from fastapi.exceptions import RequestValidationError
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import FileResponse, JSONResponse
from fastapi.staticfiles import StaticFiles

from app.api.endpoints import MAX_UPLOAD_BYTES, compute_executor, router as api_router

MAX_REQUEST_BYTES = int(os.getenv("FORENSIX_MAX_REQUEST_BYTES", str(MAX_UPLOAD_BYTES * 2 + 1024 * 1024)))


@asynccontextmanager
async def lifespan(_app: FastAPI):
    try:
        yield
    finally:
        # Gracefully drain background CV/OCR worker pool on shutdown
        compute_executor.shutdown(wait=True, cancel_futures=False)


app = FastAPI(
    title="ForensiX - AI Edge Crime Scene Intelligence Platform",
    description="Enterprise-Grade Physics-Informed 3D BPA, Latent Footprint Matcher, YOLOv8 Spatial Scene Graphing & Cryptographic Chain of Custody",
    version="1.0.0",
    lifespan=lifespan,
)

# Enable CORS for edge development
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


@app.middleware("http")
async def enforce_max_request_size(request: Request, call_next):
    content_length = request.headers.get("content-length")
    if content_length:
        try:
            if int(content_length) > MAX_REQUEST_BYTES:
                return JSONResponse(
                    status_code=422,
                    content={
                        "error_code": "PAYLOAD_TOO_LARGE",
                        "status_code": 422,
                        "detail": f"Request Content-Length ({content_length} bytes) exceeds limit ({MAX_REQUEST_BYTES} bytes).",
                        "max_request_bytes": MAX_REQUEST_BYTES,
                        "path": request.url.path,
                    },
                )
        except ValueError:
            return JSONResponse(
                status_code=422,
                content={
                    "error_code": "INVALID_CONTENT_LENGTH",
                    "status_code": 422,
                    "detail": "Malformed Content-Length header.",
                    "path": request.url.path,
                },
            )
    return await call_next(request)


@app.exception_handler(RequestValidationError)
async def validation_exception_handler(request: Request, exc: RequestValidationError):
    return JSONResponse(
        status_code=422,
        content={
            "error_code": "VALIDATION_ERROR",
            "status_code": 422,
            "detail": exc.errors(),
            "path": request.url.path,
        },
    )


@app.exception_handler(sqlite3.OperationalError)
async def sqlite_operational_handler(request: Request, exc: sqlite3.OperationalError):
    return JSONResponse(
        status_code=503,
        content={
            "error_code": "STORAGE_UNAVAILABLE",
            "status_code": 503,
            "detail": f"SQLite storage temporarily unavailable: {exc}",
            "path": request.url.path,
        },
    )


@app.exception_handler(RuntimeError)
async def runtime_unavailable_handler(request: Request, exc: RuntimeError):
    msg = str(exc)
    if "worker pool" in msg.lower() or "shutting down" in msg.lower() or "closed" in msg.lower():
        return JSONResponse(
            status_code=503,
            content={
                "error_code": "WORKER_POOL_UNAVAILABLE",
                "status_code": 503,
                "detail": msg,
                "path": request.url.path,
            },
        )
    raise exc


# Mount API router
app.include_router(api_router, prefix="/api/v1")

# Static frontend build path
FRONTEND_DIST = os.path.join(os.path.dirname(__file__), "..", "frontend", "dist")

if os.path.exists(FRONTEND_DIST):
    app.mount("/assets", StaticFiles(directory=os.path.join(FRONTEND_DIST, "assets")), name="assets")

    @app.get("/{full_path:path}")
    async def serve_frontend(full_path: str):
        file_path = os.path.join(FRONTEND_DIST, full_path)
        if os.path.exists(file_path) and os.path.isfile(file_path):
            return FileResponse(file_path)
        return FileResponse(os.path.join(FRONTEND_DIST, "index.html"))
else:
    @app.get("/")
    async def root():
        return {
            "system": "ForensiX AI Edge Core Engine",
            "status": "ONLINE",
            "api_docs": "/docs",
            "version": "1.0.0",
        }

if __name__ == "__main__":
    import uvicorn
    uvicorn.run("app.main:app", host="0.0.0.0", port=8000, reload=True)
