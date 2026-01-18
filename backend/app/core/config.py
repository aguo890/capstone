# backend\app\core\config.py

import os
from pathlib import Path

# --- BASE PATHS ---
BASE_DIR = Path(__file__).resolve().parent.parent.parent  # Points to /backend
DATA_DIR = BASE_DIR / "app" / "data"

# Law 11: Centralized Path Resolution
UPLOAD_DIRECTORY = DATA_DIR / "instructor_files"
STUD_UPLOAD_DIRECTORY = DATA_DIR / "student_submissions"

# Ensure directories exist
UPLOAD_DIRECTORY.mkdir(parents=True, exist_ok=True)
STUD_UPLOAD_DIRECTORY.mkdir(parents=True, exist_ok=True)

# --- ENVIRONMENT ---
JEGA_ENV = os.getenv("JEGA_ENV", "production").lower()
IS_DEV = JEGA_ENV == "development"
IS_PROD = not IS_DEV

# Safety Flag for DB Wipes
# To wipe production, this must be set to "TRUE" in .env
ALLOW_PROD_WIPE = os.getenv("ALLOW_PROD_WIPE", "false").lower() == "true"
