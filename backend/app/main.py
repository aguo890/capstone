# backend/app/main.py

from dotenv import load_dotenv

load_dotenv()

import os
from fastapi import FastAPI, HTTPException, Depends, Query
from fastapi.middleware.cors import CORSMiddleware
from fastapi.staticfiles import StaticFiles
import uvicorn
from contextlib import asynccontextmanager
from datetime import datetime

from .core import database
from .services.otp_service import get_stored_otp

# --- Modular Routers ---
from .routers import (
    admin as admin_router,
    sections as sections_router,
    files as files_router,
    auth as auth_router,
    lab as lab_router,
)

# --- CONFIGURATION ---
BASE_DIR = os.path.dirname(os.path.abspath(__file__))
# Note: These paths must match what is used in routers/files.py
UPLOAD_DIRECTORY = os.path.join(BASE_DIR, "instructor_files")
STUD_UPLOAD_DIRECTORY = os.path.join(BASE_DIR, "student_submissions")

# Environment Check
JEGA_ENV = os.getenv("JEGA_ENV", "").lower()
IS_DEV = JEGA_ENV == "development"

if IS_DEV:
    print("⚠️  RUNNING IN DEVELOPMENT MODE ⚠️")
else:
    print(f"🚀 RUNNING IN {JEGA_ENV if JEGA_ENV else 'PRODUCTION'} MODE 🚀")


# --- LIFECYCLE ---
@asynccontextmanager
async def lifespan(app: FastAPI):
    print("--- JEGA Capstone Server Startup ---")
    yield
    print("--- JEGA Capstone Server Shutdown ---")


app = FastAPI(lifespan=lifespan)

# --- MIDDLEWARE ---
app.add_middleware(
    CORSMiddleware,
    allow_origins=["http://localhost:3000"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# --- ROUTER REGISTRATION ---
app.include_router(auth_router.router)
app.include_router(admin_router.router)
app.include_router(sections_router.router)
app.include_router(lab_router.router)
app.include_router(files_router.router)

# --- BASE ENDPOINTS ---


@app.get("/health")
async def health_check():
    return {"status": "healthy", "timestamp": datetime.now().isoformat()}


@app.get("/api/config")
async def get_config():
    """Returns the current configuration mode for Frontend feature flags."""
    return {
        "environment": "development" if IS_DEV else "production",
        "is_development": IS_DEV,
        "features": {
            "allow_admin_creation": IS_DEV,
            "allow_seed_endpoint": IS_DEV,
            "allow_2fa_bypass": IS_DEV,
            "allow_otp_testing": IS_DEV,
        },
        "server_info": {
            "startup_time": datetime.now().isoformat(),
            "mode": "development" if IS_DEV else "production",
        },
    }


@app.get("/api/mode")
def get_application_mode():
    """DEPRECATED: Use /api/config instead."""
    return {"environment": "development" if IS_DEV else "production"}


@app.get("/")
def read_root():
    return {"message": "Welcome to the Testing Facility API"}


# --- DEV TOOLS ---


@app.post("/api/dev/seed")
def seed_dev_env(db=Depends(database.get_db)):
    """DEV ONLY: Wipes DB and creates prof/student accounts."""
    if not IS_DEV:
        raise HTTPException(status_code=403, detail="Not in Development Mode")
    database.seed_development_data(db)
    return {"message": "Development environment seeded."}


@app.get("/api/dev/get-otp")
def get_otp_for_testing(email: str = Query(...)):
    """DEV ONLY: Exposes OTP for automated testing."""
    if not IS_DEV:
        raise HTTPException(status_code=404, detail="Endpoint not found.")
    otp_code = get_stored_otp(email)
    if not otp_code:
        raise HTTPException(status_code=404, detail=f"No active OTP found for {email}")
    return {"otp": otp_code}


if __name__ == "__main__":
    uvicorn.run("main:app", host="0.0.0.0", port=8000, reload=True)
