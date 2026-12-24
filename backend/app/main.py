import os
import threading
from contextlib import asynccontextmanager

from fastapi import FastAPI, Request
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse

from app.api import (
    admin,
    analytics,
    analyze,
    assistant,
    auth,
    dashboard,
    history,
    network,
    notifications,
    reports,
)
from app.core.config import settings
from app.database.migrations import run_schema_upgrades
from app.database.mongodb import mongo_manager
from app.database.session import Base, SessionLocal, engine
from app.ml.train_models import ARTIFACTS_DIR, train_all
from scripts.seed_database import seed_database

_init_lock = threading.Lock()
_initialized = False


def ensure_initialized() -> bool:
    """Idempotently initialize database schema, migrations, uploads dir, and seed data once per process."""
    global _initialized
    if _initialized:
        return True

    with _init_lock:
        if _initialized:
            return True

        print("[UPI SHIELD] Initializing service — running database setup & migrations...")
        try:
            Base.metadata.create_all(bind=engine)
            run_schema_upgrades(engine)
        except Exception as exc:
            print(f"[UPI SHIELD] Database schema initialization error: {type(exc).__name__}: {exc}")
            return False

        try:
            os.makedirs(settings.UPLOAD_DIR, exist_ok=True)
        except OSError as exc:
            print(f"[UPI SHIELD] Upload directory warning: {type(exc).__name__}")

        msg_model = os.path.join(ARTIFACTS_DIR, "message_classifier.joblib")
        if not os.path.exists(msg_model) and not settings.is_vercel:
            print("[UPI SHIELD] ML artifacts missing — training models...")
            try:
                train_all()
            except Exception as exc:
                print(f"[UPI SHIELD] ML training error (rule-based fallback active): {type(exc).__name__}")

        try:
            seed_database()
        except Exception as exc:
            print(f"[UPI SHIELD] Auto-seed note: {type(exc).__name__}")

        try:
            if settings.MONGODB_ENABLED and mongo_manager.connect():
                with SessionLocal() as session:
                    mongo_manager.sync_from_sqlite(session)
        except Exception as exc:
            print(f"[UPI SHIELD] MongoDB note: {type(exc).__name__}")

        _initialized = True
        return True


@asynccontextmanager
async def lifespan(app: FastAPI):
    ensure_initialized()
    yield
    mongo_manager.close()


app = FastAPI(
    title="UPI SHIELD API",
    description=(
        "AI-powered UPI fraud detection, phishing analysis, QR inspection, screenshot analysis, "
        "multilingual security assistance, and fraud analytics platform. "
        "Educational portfolio application — not connected to live banking or NPCI rails."
    ),
    version=settings.PROJECT_VERSION,
    lifespan=lifespan,
    docs_url="/docs" if not settings.is_production else None,
    redoc_url="/redoc" if not settings.is_production else None,
)


# Security response headers middleware (+ lazy init fallback for serverless cold starts)
@app.middleware("http")
async def add_security_headers(request: Request, call_next):
    if not _initialized and request.url.path.startswith(settings.API_V1_STR) and request.url.path != "/api/health":
        ensure_initialized()
    response = await call_next(request)
    response.headers["X-Content-Type-Options"] = "nosniff"
    response.headers["X-Frame-Options"] = "DENY"
    response.headers["Referrer-Policy"] = "strict-origin-when-cross-origin"
    response.headers["Permissions-Policy"] = "geolocation=(), microphone=()"
    response.headers["Cache-Control"] = "no-store" if request.url.path.startswith("/api/auth") else response.headers.get("Cache-Control", "no-cache")
    if settings.is_production:
        response.headers["Strict-Transport-Security"] = "max-age=31536000; includeSubDomains"
    return response


# Global unhandled exception handler (never leak tracebacks to clients)
@app.exception_handler(Exception)
async def global_exception_handler(request: Request, exc: Exception):
    print(f"[Unhandled Error] {request.method} {request.url.path}: {type(exc).__name__}")
    return JSONResponse(
        status_code=500,
        content={"detail": "An internal server error occurred. Please try again later."},
    )


# Explicit CORS (no wildcard "*" combined with credentials)
app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.CORS_ORIGINS,
    allow_credentials=True,
    allow_methods=["GET", "POST", "PUT", "PATCH", "DELETE", "OPTIONS"],
    allow_headers=["Authorization", "Content-Type", "X-Requested-With"],
)

# Register API routers
app.include_router(auth.router, prefix=settings.API_V1_STR)
app.include_router(analyze.router, prefix=settings.API_V1_STR)
app.include_router(assistant.router, prefix=settings.API_V1_STR)
app.include_router(history.router, prefix=settings.API_V1_STR)
app.include_router(analytics.router, prefix=settings.API_V1_STR)
app.include_router(dashboard.router, prefix=settings.API_V1_STR)
app.include_router(network.router, prefix=settings.API_V1_STR)
app.include_router(reports.router, prefix=settings.API_V1_STR)
app.include_router(notifications.router, prefix=settings.API_V1_STR)
app.include_router(admin.router, prefix=settings.API_V1_STR)


@app.get("/api/health", tags=["Health"])
def health_check():
    return {
        "status": "healthy",
        "service": "UPI SHIELD Backend",
        "version": settings.PROJECT_VERSION,
        "environment": settings.APP_ENV,
        "database": {
            "primary": "SQLite / PostgreSQL (SQLAlchemy)",
            "initialized": _initialized,
            "ephemeral_sqlite": bool(
                settings.is_vercel and settings.DATABASE_URL.startswith("sqlite:////tmp")
            ),
            "mongodb_status": mongo_manager.get_stats().get("status", "disconnected"),
        },
        "deployment_runtime": "vercel-serverless" if settings.is_vercel else "standard",
        "active_modules": [
            "NLP Multilingual Scam Detector",
            "URL Phishing Static Analyzer (SSRF-safe)",
            "UPI VPA Risk Engine",
            "QR Payload Parser",
            "Isolation Forest Anomaly Model",
            "Screenshot OCR Text Analyzer",
            "AI Security Assistant (en/hi/kn)",
            "NetworkX Fraud Graph Engine",
            "1930 Emergency Guidance",
        ],
    }


@app.get("/", tags=["Root"])
def root():
    return {
        "message": "UPI SHIELD API v2.0 is running.",
        "health": "/api/health",
        "documentation": "/docs" if not settings.is_production else "disabled_in_production",
    }
