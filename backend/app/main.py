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
    users as users_router,  # <--- NEW IMPORT
)

# --- CONFIGURATION ---
from .core.config import IS_DEV, JEGA_ENV, ALLOW_PROD_WIPE

# Note: Paths are now centralized in app/core/config.py (Law 11)

if IS_DEV:
    print("⚠️  RUNNING IN DEVELOPMENT MODE ⚠️")
else:
    print(f"🚀 RUNNING IN {JEGA_ENV if JEGA_ENV else 'PRODUCTION'} MODE 🚀")

    print(f"SYSTEM RESET in Prouduction: {ALLOW_PROD_WIPE}")


# --- LIFECYCLE ---
@asynccontextmanager
async def lifespan(app: FastAPI):
    print("--- JEGA Capstone Server Startup ---")
    yield
    print("--- JEGA Capstone Server Shutdown ---")


app = FastAPI(lifespan=lifespan)

# --- MIDDLEWARE ---
# Parse FRONTEND_URL from env (comma-separated), fallback to localhost
origins = os.getenv("FRONTEND_URL", "http://localhost:3000").split(",")

app.add_middleware(
    CORSMiddleware,
    allow_origins=origins,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# --- ROUTER REGISTRATION ---
app.include_router(auth_router.router, prefix="/api/auth", tags=["auth"])
app.include_router(admin_router.router, prefix="/api/admin", tags=["admin"])
app.include_router(
    users_router.router, prefix="/api/users", tags=["users"]
)  # <--- REGISTER ROUTER
app.include_router(sections_router.router, prefix="/api/sections", tags=["sections"])
app.include_router(lab_router.router, prefix="/api/lab", tags=["lab"])
app.include_router(files_router.router, prefix="/api/files", tags=["files"])

# Physically isolate Dev Tools (Law 3)
if IS_DEV:
    from .routers import dev_tools

    app.include_router(dev_tools.router)

# Reset Database (Internally checks for development environment)
conn = database.get_db_connection()
database._recreate_tables(conn.cursor())
database.initialize_database(conn)
conn.close()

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


if __name__ == "__main__":
    uvicorn.run("main:app", host="0.0.0.0", port=8000, reload=True)
