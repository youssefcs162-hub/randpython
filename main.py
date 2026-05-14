import os
import time
from contextlib import asynccontextmanager

from fastapi import FastAPI, Request
from fastapi.exceptions import RequestValidationError
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import FileResponse, JSONResponse
from fastapi.staticfiles import StaticFiles

from core.config import settings
from core.database import create_tables
from core.logging import log_requests, logger
from monitoring.metrics import metrics
from routes import appointments, auth, doctors, monitoring, patients

# =========================================
# Create Logs Directory
# =========================================
os.makedirs("logs", exist_ok=True)

# =========================================
# Paths
# =========================================
BASE_DIR = os.path.dirname(os.path.abspath(__file__))
FRONTEND_DIR = os.path.join(BASE_DIR, "frontend")
JS_DIR = os.path.join(FRONTEND_DIR, "js")
CSS_DIR = os.path.join(FRONTEND_DIR, "css")
ASSETS_DIR = os.path.join(FRONTEND_DIR, "assets")

# =========================================
# Lifespan Events
# =========================================
@asynccontextmanager
async def lifespan(app: FastAPI):
    create_tables()

    logger.info(
        f"{settings.APP_NAME} v{settings.APP_VERSION} started successfully"
    )

    yield

    logger.info(f"{settings.APP_NAME} shutdown completed")


# =========================================
# FastAPI App
# =========================================
app = FastAPI(
    title=settings.APP_NAME,
    version=settings.APP_VERSION,
    description=(
        "Hospital Appointment System API — manage doctors, patients, "
        "and appointments with JWT-secured role-based access control."
    ),
    docs_url="/api/docs",
    redoc_url="/api/redoc",
    lifespan=lifespan,
)

# =========================================
# CORS Middleware
# =========================================
app.add_middleware(
    CORSMiddleware,
    allow_origins=getattr(settings, "ALLOWED_ORIGINS", ["*"]),
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# =========================================
# Metrics Middleware
# =========================================
@app.middleware("http")
async def metrics_middleware(request: Request, call_next):
    start_time = time.time()
    is_error = False

    try:
        response = await log_requests(request, call_next)

        if response.status_code >= 400:
            is_error = True

        return response

    except Exception:
        is_error = True

        logger.exception(
            f"Unhandled exception during request: {request.method} {request.url}"
        )

        return JSONResponse(
            status_code=500,
            content={"detail": "Internal server error"},
        )

    finally:
        duration_ms = (time.time() - start_time) * 1000
        metrics.record_request(duration_ms, is_error)

# =========================================
# Validation Errors
# =========================================
@app.exception_handler(RequestValidationError)
async def validation_exception_handler(request: Request, exc: RequestValidationError):
    logger.warning(
        f"Validation error on {request.method} {request.url}: {exc.errors()}"
    )

    return JSONResponse(
        status_code=422,
        content={
            "detail": exc.errors(),
            "message": "Validation error",
        },
    )

# =========================================
# API Routers
# =========================================
app.include_router(auth.router)
app.include_router(doctors.router)
app.include_router(patients.router)
app.include_router(appointments.router)
app.include_router(monitoring.router)

# =========================================
# Static Files
# =========================================
if os.path.isdir(JS_DIR):
    app.mount("/js", StaticFiles(directory=JS_DIR), name="js")

if os.path.isdir(CSS_DIR):
    app.mount("/css", StaticFiles(directory=CSS_DIR), name="css")

if os.path.isdir(ASSETS_DIR):
    app.mount("/assets", StaticFiles(directory=ASSETS_DIR), name="assets")

# =========================================
# Frontend Pages
# =========================================

@app.get("/", include_in_schema=False)
async def home():
    path = os.path.join(FRONTEND_DIR, "index.html")

    if os.path.exists(path):
        return FileResponse(path)

    return {
        "message": "Hospital Appointment System API",
        "docs": "/api/docs",
    }


@app.get("/login.html", include_in_schema=False)
async def login_page():
    path = os.path.join(FRONTEND_DIR, "login.html")

    if os.path.exists(path):
        return FileResponse(path)

    return {"detail": "login.html not found"}


@app.get("/register.html", include_in_schema=False)
async def register_page():
    path = os.path.join(FRONTEND_DIR, "register.html")

    if os.path.exists(path):
        return FileResponse(path)

    return {"detail": "register.html not found"}


@app.get("/dashboard.html", include_in_schema=False)
async def dashboard_page():
    path = os.path.join(FRONTEND_DIR, "dashboard.html")

    if os.path.exists(path):
        return FileResponse(path)

    return {"detail": "dashboard.html not found"}


@app.get("/admin-dashboard.html", include_in_schema=False)
async def admin_dashboard():
    path = os.path.join(FRONTEND_DIR, "admin-dashboard.html")

    if os.path.exists(path):
        return FileResponse(path)

    return {"detail": "admin-dashboard.html not found"}


@app.get("/doctor-dashboard.html", include_in_schema=False)
async def doctor_dashboard():
    path = os.path.join(FRONTEND_DIR, "doctor-dashboard.html")

    if os.path.exists(path):
        return FileResponse(path)

    return {"detail": "doctor-dashboard.html not found"}


@app.get("/patient-dashboard.html", include_in_schema=False)
async def patient_dashboard():
    path = os.path.join(FRONTEND_DIR, "patient-dashboard.html")

    if os.path.exists(path):
        return FileResponse(path)

    return {"detail": "patient-dashboard.html not found"}

# =========================================
# Health Check
# =========================================
@app.get("/health", tags=["Health"])
async def health():
    return {
        "status": "ok",
        "app": settings.APP_NAME,
        "version": settings.APP_VERSION,
    }