# main.py
from dotenv import load_dotenv

load_dotenv()  # This line reads the .env file and loads the variables

import os
import uuid
import shutil
import csv
import codecs
from fastapi import (
    FastAPI,
    UploadFile,
    File,
    Request,
    Form,
    HTTPException,
    Header,
    Depends,
    Query,
    Request,
)
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse, FileResponse, StreamingResponse
from fastapi.staticfiles import StaticFiles
import uvicorn
import asyncio
import zipfile
import io
import json
from contextlib import asynccontextmanager
from pydantic import BaseModel
from . import database
from typing import Optional, List
from . import security
from .schemas import (
    LogInRequest,
    LayoutTableUpdate,
    DeviceUplinkRequest,
    SystemHealthStats,
    OTPPayload,
    ZipFileRequest,
)
from datetime import datetime, timedelta
from jose import JWTError, jwt


# Update imports to reflect the new services directory structure (Law 1)
from .services.otp_service import (
    generate_otp,
    store_otp,
    verify_otp,
    get_stored_otp,
)  # <-- Added get_stored_otp
from .services.email_service import send_email


# JWT Configuration
SECRET_KEY = os.getenv("JWT_SECRET_KEY", "your-secret-key-here-change-in-production")
ALGORITHM = "HS256"
ACCESS_TOKEN_EXPIRE_MINUTES = 30


def create_access_token(data: dict):
    to_encode = data.copy()
    expire = datetime.utcnow() + timedelta(minutes=ACCESS_TOKEN_EXPIRE_MINUTES)
    to_encode.update({"exp": expire})
    encoded_jwt = jwt.encode(to_encode, SECRET_KEY, algorithm=ALGORITHM)
    return encoded_jwt


# --- LOCALLY DEFINED MODELS ---

# Use absolute paths relative to this file's location
BASE_DIR = os.path.dirname(os.path.abspath(__file__))
UPLOAD_DIRECTORY = os.path.join(BASE_DIR, "instructor_files")  # Instructor Materials
STUD_UPLOAD_DIRECTORY = os.path.join(
    BASE_DIR, "student_submissions"
)  # Student Homework
os.makedirs(UPLOAD_DIRECTORY, exist_ok=True)
os.makedirs(STUD_UPLOAD_DIRECTORY, exist_ok=True)

# --- CONFIGURATION ---
# Industry Standard: Only check for 'development', default everything else to production-like
JEGA_ENV = os.getenv("JEGA_ENV", "").lower()  # Default to empty string if not set
IS_DEV = JEGA_ENV == "development"

if IS_DEV:
    print("⚠️  RUNNING IN DEVELOPMENT MODE ⚠️")
    print(" - 2FA bypassed for @test.com emails")
    print(" - Seed endpoint active at /api/dev/seed")
    print(" - Unlimited admin accounts can be created")
else:
    # This includes: production, staging, testing, or if JEGA_ENV is not set
    env_name = JEGA_ENV if JEGA_ENV else "production (default)"
    print(f"🚀 RUNNING IN {env_name.upper()} MODE 🚀")
    print(" - 2FA required for all users")
    print(" - 4 system administrator accounts only (hardcoded)")
    print(" - Cannot create new admin accounts")
    print(" - Cannot modify/delete system admin accounts")

    # Optional: Warn if JEGA_ENV is not explicitly set
    if not JEGA_ENV:
        print("   ⚠️  JEGA_ENV not set, defaulting to production mode")


# --- NEW: Lifespan Context Manager ---
@asynccontextmanager
async def lifespan(app: FastAPI):
    """
    Handles application startup and shutdown events. This is the recommended
    approach instead of the older @app.on_event decorators.
    """
    # --- Startup Logic ---
    print("--- Running Application Startup Logic (JEGA Capstone Server) ---")
    # Database Initialization and Filesystem Sync are now delegated to external health checks
    # or explicit /dev/seed endpoints for faster, more stable server startup.

    print("--- Startup Complete. Application is ready. ---", flush=True)

    yield  # The application runs here

    # --- Shutdown Logic ---
    print("--- Application Shutting Down ---")
    # (No specific cleanup actions are needed for our current use case, but this is where they would go)


app = FastAPI(lifespan=lifespan)

# --- Middleware (CORS) ---
origins = ["http://localhost:3000"]
app.add_middleware(
    CORSMiddleware,
    allow_origins=origins,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


# The Admin User Management Router has been moved to backend/routers/admin.py
# --- Modular Routers ---
from .routers import admin as admin_router
from .routers import sections as sections_router


# Include the router in the main FastAPI application
app.include_router(admin_router.router)
app.include_router(sections_router.router)

# --- END Modular Routers ---

# --- Configuration (Best Practice) ---
# Move constraints to the top to make them easy to change
MAX_FILE_SIZE_BYTES = 50 * 1024 * 1024  # 50 MB


# Set ALLOWED_EXTENSIONS to None to accept ALL file types.
# To re-enable validation, replace 'None' with a set of extensions.
# Example for future use:
# ALLOWED_EXTENSIONS = {
#     ".pdf", ".txt", ".docx", ".jpg", ".jpeg", ".png",
#     ".tar", ".zip", ".c", ".py", ".java", ".cpp",
#     ".cs", ".yml", ".toml", ".json"
# }
ALLOWED_EXTENSIONS = None


@app.get("/health")
async def health_check():
    return {"status": "healthy", "timestamp": datetime.now().isoformat()}


@app.get("/api/mode")
def get_application_mode():
    """DEPRECATED: Use /api/config instead."""
    return get_config()


@app.get("/api/config")
async def get_config():
    """
    Returns the current configuration mode.
    Frontend can use this to show/hide dev-only features.
    """
    return {
        "environment": "development" if IS_DEV else "production",
        "is_development": IS_DEV,
        "features": {
            "allow_admin_creation": IS_DEV,
            "allow_seed_endpoint": IS_DEV,
            "allow_2fa_bypass": IS_DEV,
            "allow_admin_creation": IS_DEV,
            "allow_otp_testing": IS_DEV,
        },
        "restrictions": {
            "max_admin_accounts": 4 if not IS_DEV else None,
            "protected_admin_gwids": (
                ["G49871837", "G33870729", "G28681910", "G26778511"]
                if not IS_DEV
                else []
            ),
        },
        "server_info": {
            "startup_time": datetime.now().isoformat(),
            "jega_env": os.getenv("JEGA_ENV", "not set"),
            "mode": "development" if IS_DEV else "production",
        },
    }


#
# Add this new endpoint function inside backend/main.py.
# A good place is before the file sharing endpoints.


@app.post("/api/login")
def login(request: LogInRequest, db=Depends(database.get_db)):
    """
    Validates credentials. In DEV mode, fully bypasses 2FA for @test.com users.
    """
    print(f"Login attempt for user: {request.email}")

    user = database.get_user_for_auth(db, request.email)

    if not user or not security.verify_password(request.password, user["password"]):
        raise HTTPException(status_code=401, detail="Invalid email or password.")

    # --- DEV MODE: 2FA COMPLETE BYPASS ---
    # If in dev mode and it's a test user, skip OTP and return the full user object,
    # mimicking the final step of a real login.
    if IS_DEV and request.email.endswith("@test.com"):
        print(
            f"⚠️ DEV MODE: Bypassing 2FA for {request.email} and returning full user object."
        )

        # Sanitize the user object (same logic as /api/finalize-login)
        user_data_to_return = {
            "gwid": user["gwid"],
            "id": user["id"],
            "email": user["email"],
            "first_name": user["first_name"],
            "last_name": user["last_name"],
            "user_type": user["user_type"],
            "is_ta": user["is_ta"],
            "permissions": user["permissions"],
        }
        return user_data_to_return

    # --- PRODUCTION: STANDARD OTP FLOW ---
    # For regular users or in production, send the OTP as normal.
    otp = generate_otp()
    store_otp(request.email, otp)
    send_email(request.email, otp)

    return {"status": "ok", "message": "credentials verified"}


@app.post("/api/verify-otp")
async def verify(payload: OTPPayload, db=Depends(database.get_db)):
    """
    Step 2 of 2FA: Verify OTP code and return complete user data.
    """
    if verify_otp(payload.email, payload.otp):
        # Get the user from database after successful OTP verification
        user = database.get_user_by_email(db, payload.email)
        if not user:
            raise HTTPException(status_code=404, detail="User not found")

        # Create JWT token (for future API auth if needed)
        access_token = create_access_token(data={"sub": user["email"]})

        # Get full user data including permissions
        full_user = database.get_user_for_auth(db, payload.email)
        if not full_user:
            raise HTTPException(status_code=404, detail="User details not found")

        return {
            "token": access_token,
            "email": full_user["email"],
            "gwid": full_user["gwid"],
            "first_name": full_user.get("first_name", ""),
            "last_name": full_user.get("last_name", ""),
            "user_type": full_user["user_type"],
            "is_ta": full_user.get("is_ta", False),
            "permissions": full_user.get("permissions", []),
            "message": "Login successful",
        }
    raise HTTPException(status_code=401, detail="Invalid or expired code")


@app.post("/api/finalize-login")
async def finalize_login(request: LogInRequest, db=Depends(database.get_db)):
    # Step 1: Fetch User (Now includes permissions & is_ta automatically)
    user = database.get_user_for_auth(db, request.email)

    # Step 2: Verify Password
    if not user or not security.verify_password(request.password, user["password"]):
        raise HTTPException(status_code=401, detail="Invalid email or password.")

    # Step 3: Sanitize (Remove Password)
    # The 'user' dict from database.py already has 'permissions' and 'is_ta'
    user_data_to_return = {
        "gwid": user["gwid"],
        "id": user["id"],  # Legacy ID
        "email": user["email"],
        "first_name": user["first_name"],
        "last_name": user["last_name"],
        "user_type": user["user_type"],
        "is_ta": user["is_ta"],
        "permissions": user["permissions"],
    }

    print(
        f"Auth Success: {user['email']} (Role: {user['user_type']}, TA: {user['is_ta']})"
    )
    return user_data_to_return


# In backend/main.py


@app.post("/api/sections/{section_id}/enroll/csv")
async def enroll_students_csv(
    section_id: int, file: UploadFile = File(...), db=Depends(database.get_db)
):
    """
    Parses a CSV (headers: first_name, last_name, email).
    Creates accounts for new students (password: 'hardtoguesspassword') and enrolls them.
    """
    try:
        # 1. Reset file pointer (just in case)
        await file.seek(0)

        # 2. Read and decode CSV using 'utf-8-sig' to automatically handle Excel BOM
        decoded_file = codecs.iterdecode(file.file, "utf-8-sig")
        csv_input = csv.DictReader(decoded_file)

        # --- NEW: Upfront Header Validation ---
        normalized_headers = {h.strip().lower() for h in csv_input.fieldnames if h}
        has_gwid = any(h in normalized_headers for h in ["gwid", "student_id", "id"])
        has_email = any(h in normalized_headers for h in ["email", "email_address"])

        if not has_gwid or not has_email:
            missing = []
            if not has_gwid:
                missing.append("'gwid' (or 'student_id')")
            if not has_email:
                missing.append("'email'")
            raise HTTPException(
                status_code=400,
                detail=f"CSV is missing required columns: {', '.join(missing)}. Detected headers were: {csv_input.fieldnames}",
            )

        # 3. Extract Data
        students_to_add = []
        rows_processed = 0

        for row in csv_input:
            rows_processed += 1
            # Normalize keys: strip whitespace and lowercase
            clean_row = {k.strip().lower(): v.strip() for k, v in row.items() if k}

            # Map standard keys (Robust matching)
            gwid = (
                clean_row.get("gwid")
                or clean_row.get("student_id")
                or clean_row.get("id")
            )
            f_name = (
                clean_row.get("first_name")
                or clean_row.get("firstname")
                or clean_row.get("fname")
            )
            l_name = (
                clean_row.get("last_name")
                or clean_row.get("lastname")
                or clean_row.get("lname")
            )
            email = clean_row.get("email") or clean_row.get("email_address")

            # Strict validation: We need Email AND GWID
            if email and gwid:
                students_to_add.append(
                    {
                        "gwid": gwid.upper(),  # Normalize GWID
                        "first_name": f_name or "Unknown",
                        "last_name": l_name or "Unknown",
                        "email": email,
                    }
                )
            # Suppress log for skipped rows

        # 4. Process in Database
        if not students_to_add:
            # detailed error for the frontend
            raise HTTPException(
                status_code=400,
                detail=f"CSV parsed successfully but no valid rows found. Detected headers: {csv_input.fieldnames}. Ensure columns 'gwid' and 'email' exist.",
            )

        result = database.import_roster_data(db, section_id, students_to_add)
        return result

    except HTTPException as he:
        # Re-raise HTTP exceptions so the frontend gets the specific message
        raise he
    except Exception as e:
        raise HTTPException(
            status_code=500, detail=f"Server failed to process file: {str(e)}"
        )


# --- File Sharing API Endpoints ---


@app.post("/api/upload")
async def upload_files(
    files: List[UploadFile] = File(...),
    content_length: Optional[int] = Header(None),
    section_id: Optional[int] = Form(None),
    db=Depends(database.get_db),
):
    """
    Handles uploading multiple files. Supports strictly scoped section uploads.
    If section_id is provided, files are saved to instructor_files/{section_id}/.
    """
    if content_length is None:
        raise HTTPException(
            status_code=411, detail="Content-Length header is required."
        )
    if content_length > MAX_FILE_SIZE_BYTES * len(files):
        raise HTTPException(
            status_code=413,
            detail=f"Total upload size exceeds the server limit.",
        )

    saved_file_records = []

    try:
        for file in files:
            # Validate file extension IF the allow-list is configured
            original_ext = os.path.splitext(file.filename)[1].lower()
            if ALLOWED_EXTENSIONS and original_ext not in ALLOWED_EXTENSIONS:
                raise HTTPException(
                    status_code=400,  # 400 Bad Request
                    detail=f"File extension '{original_ext}' for file '{file.filename}' is not allowed.",
                )

            # --- NEW: Section-Aware Directory Logic ---
            uuid_name = f"{uuid.uuid4()}{original_ext}"

            if section_id:
                # Create section-specific subfolder (e.g., instructor_files/101/)
                section_dir = os.path.join(UPLOAD_DIRECTORY, str(section_id))
                os.makedirs(section_dir, exist_ok=True)

                # Physical path on disk
                file_path = os.path.join(section_dir, uuid_name)

                # Relative path for DB (e.g., "101/uuid.pdf") - Ensures download URL works
                stored_filename = f"{section_id}/{uuid_name}"
            else:
                # Global file (Legacy behavior or intentional global share)
                file_path = os.path.join(UPLOAD_DIRECTORY, uuid_name)
                stored_filename = uuid_name

            with open(file_path, "wb") as buffer:
                shutil.copyfileobj(file.file, buffer)

            # Validate individual file size *after* saving (most reliable way)
            file_size = os.path.getsize(file_path)
            if file_size > MAX_FILE_SIZE_BYTES:
                os.remove(file_path)  # Clean up the oversized file immediately
                raise HTTPException(
                    status_code=413,
                    detail=f"File '{file.filename}' exceeds the {MAX_FILE_SIZE_BYTES // 1024 // 1024}MB size limit.",
                )

            new_file_id = database.add_file_record_and_get_id(
                conn=db,
                original_filename=file.filename,
                stored_filename=stored_filename,
                file_type=file.content_type,
                file_size=file_size,
                section_id=section_id,  # Pass section_id to DB
            )

            if not new_file_id:
                raise HTTPException(
                    status_code=500,
                    detail=f"Failed to write metadata for {file.filename}.",
                )

            saved_file_records.append(
                {
                    "id": new_file_id,
                    "path": file_path,
                    "original_filename": file.filename,
                    "stored_filename": stored_filename,
                }
            )

        final_files_metadata = [
            {"original": rec["original_filename"], "stored": rec["stored_filename"]}
            for rec in saved_file_records
        ]

        return JSONResponse(
            status_code=201,
            content={
                "message": f"{len(saved_file_records)} file(s) uploaded successfully.",
                "files": final_files_metadata,
            },
        )
    except Exception as e:
        # ...
        for record in saved_file_records:
            if os.path.exists(record["path"]):
                os.remove(record["path"])
            database.delete_file_record(conn=db, file_id=record["id"])

        if isinstance(e, HTTPException):
            raise e
        else:
            print(f"Unexpected error during file upload: {e}")
            raise HTTPException(
                status_code=500, detail=f"An unexpected error occurred."
            )


@app.get("/api/files")
def list_files(section_id: Optional[int] = Query(None), db=Depends(database.get_db)):
    """
    Lists shared files.
    If section_id is provided, strictly returns only [Global Files] + [Section Specific Files].
    """
    all_files = database.get_all_shared_files(db)
    if all_files is None:
        raise HTTPException(
            status_code=500, detail="Could not fetch files from database."
        )

    # Server-Side Filtering for Students
    if section_id:
        filtered_files = [
            f
            for f in all_files
            if f.get("section_id") is None  # Global
            or str(f.get("section_id")) == str(section_id)  # Specific to this section
        ]
        return filtered_files

    # If no section_id is provided (e.g. Instructor View), return everything
    return all_files


# --- INSTRUCTOR SPECIFIC ENDPOINTS (Resources) ---


@app.post("/api/upload/instructor")
async def upload_instructor_files(
    files: List[UploadFile] = File(...),
    email: str = Form(
        ...
    ),  # Instructor email (used for context/auth logging if needed)
    section_id: int = Form(...),
    db=Depends(database.get_db),
):
    """
    Handles instructor resource uploads.
    Saves files into strict section-based subdirectories:
    instructor_files/{section_id}/{uuid}.ext
    """
    # 1. Look up the User's GWID based on the provided email (optional, for logging purposes)
    # Note: We rely on the frontend to ensure the user uploading is an Instructor/TA.
    # The uploaded file record itself does NOT require a user_id here.

    # 2. Save Files with Strict Directory Structure
    try:
        saved_count = 0
        section_dir = os.path.join(UPLOAD_DIRECTORY, str(section_id))
        os.makedirs(section_dir, exist_ok=True)

        for file in files:
            ext = os.path.splitext(file.filename)[1].lower()
            filename_only = f"{uuid.uuid4()}{ext}"
            file_path = os.path.join(section_dir, filename_only)

            with open(file_path, "wb") as buffer:
                shutil.copyfileobj(file.file, buffer)

            file_size = os.path.getsize(file_path)
            stored_relative_path = f"{section_id}/{filename_only}"

            database.add_file_record_and_get_id(
                conn=db,
                original_filename=file.filename,
                stored_filename=stored_relative_path,
                file_type=file.content_type,
                file_size=file_size,
                section_id=section_id,
                # Note: user_id is omitted as this is a shared resource.
            )
            saved_count += 1

        return {
            "message": f"Successfully uploaded {saved_count} resource(s) to Section {section_id}."
        }
    except Exception as e:
        # Log via standard system logging, not print.
        raise HTTPException(
            status_code=500, detail="Resource upload failed during processing."
        )


# --- STUDENT SPECIFIC ENDPOINTS ---


@app.get("/api/files/student")
def list_student_files(
    section_id: Optional[int] = Query(None),
    db=Depends(database.get_db),
):
    """
    Returns submission records for a SPECIFIC section.
    Gracefully handles missing section_id (returns empty list)
    to prevent the frontend from crashing on initial load.
    """
    if not section_id:
        return []
    return database.get_student_submissions_view(db, section_id=section_id)


@app.post("/api/upload/student")
async def upload_student_files(
    files: List[UploadFile] = File(...),
    email: str = Form(...),
    section_id: int = Form(...),
    db=Depends(database.get_db),
):
    """
    Handles student assignment submissions.
    Saves files into strict section-based subdirectories:
    student_submissions/{section_id}/{uuid}.ext
    """
    # 1. CRITICAL FIX: Look up the User's GWID based on the provided email.
    user_id = database.get_student_gwid_by_email(db, email)

    if not user_id:
        raise HTTPException(
            status_code=400,
            detail=f"Student email '{email}' not found (or user is not a student).",
        )

    # 2. Save Files with Strict Directory Structure
    try:
        saved_count = 0
        section_dir = os.path.join(STUD_UPLOAD_DIRECTORY, str(section_id))
        os.makedirs(section_dir, exist_ok=True)

        for file in files:
            ext = os.path.splitext(file.filename)[1].lower()
            filename_only = f"{uuid.uuid4()}{ext}"
            file_path = os.path.join(section_dir, filename_only)

            with open(file_path, "wb") as buffer:
                shutil.copyfileobj(file.file, buffer)

            file_size = os.path.getsize(file_path)
            stored_relative_path = f"{section_id}/{filename_only}"

            # SYNTAX ERROR IS NOW CORRECTED
            database.add_file_record_and_get_id(
                conn=db,
                original_filename=file.filename,
                stored_filename=stored_relative_path,
                file_type=file.content_type,
                file_size=file_size,
                user_id=user_id,
                section_id=section_id,
            )
            saved_count += 1

        return {
            "message": f"Successfully submitted {saved_count} assignment(s) to Section {section_id}."
        }
    except Exception as e:
        # Log via standard system logging, not print.
        raise HTTPException(status_code=500, detail="Upload failed during processing.")


@app.post("/api/files/zip")
def download_zip(request: ZipFileRequest, db=Depends(database.get_db)):
    """
    Packs requested student files into a ZIP archive and streams it back.
    Renames files inside the ZIP to: 'FirstName_LastName_OriginalFilename' for easy grading.
    """
    # 1. Fetch Metadata to map UUIDs -> Real Names
    all_subs = database.get_student_submissions_view(db)

    # Map stored_filename -> formatted name
    # Format: "John_Doe_homework.pdf"
    name_map = {}
    for row in all_subs:
        if row["stored_filename"] and row["original_filename"]:
            # Sanitize names to avoid path issues
            f_name = "".join(x for x in row["first_name"] if x.isalnum())
            l_name = "".join(x for x in row["last_name"] if x.isalnum())
            clean_orig = os.path.basename(row["original_filename"])

            friendly_name = f"{f_name}_{l_name}_{clean_orig}"
            name_map[row["stored_filename"]] = friendly_name

    # 2. Create Zip in Memory
    zip_buffer = io.BytesIO()

    with zipfile.ZipFile(zip_buffer, "w", zipfile.ZIP_DEFLATED) as zip_file:
        for filename in request.filenames:
            # We trust the filename from the DB (e.g. "1/uuid.pdf")
            # Do NOT strip the directory with basename, or we lose the section folder.
            file_path = os.path.join(STUD_UPLOAD_DIRECTORY, filename)

            if os.path.exists(file_path):
                # Use the friendly name if available, else the UUID
                # (We map based on the full stored path "1/uuid.pdf")
                arcname = name_map.get(filename, os.path.basename(filename))
                zip_file.write(file_path, arcname=arcname)
            else:
                pass  # Skipping missing file log (noise reduction)

    zip_buffer.seek(0)

    return StreamingResponse(
        zip_buffer,
        media_type="application/zip",
        headers={"Content-Disposition": "attachment; filename=class_submissions.zip"},
    )


# When the frontend makes a DELETE request to /api/files/all,
# FastAPI's router first encounters the path @app.delete("/api/files/{file_id}").
#  It incorrectly interprets "all" as the value for the file_id path parameter.
@app.delete("/api/files/all")
def delete_all_files(db=Depends(database.get_db)):
    """
    Deletes ALL file records from the database and ALL corresponding files
    from the filesystem. A highly destructive operation.
    """
    try:
        # Step 1: Clear all records from the database.
        # This is done first so if the disk cleanup fails, the app state is still clean
        # and our startup sync can clean the disk later if needed.
        database.clear_all_shared_files_records(conn=db)

        # Step 2: Delete all files AND directories from the upload directory.
        cleared_files_count = 0
        for filename in os.listdir(UPLOAD_DIRECTORY):
            file_path = os.path.join(UPLOAD_DIRECTORY, filename)
            try:
                if os.path.isfile(file_path) or os.path.islink(file_path):
                    os.unlink(file_path)
                    cleared_files_count += 1
                elif os.path.isdir(file_path):
                    shutil.rmtree(file_path)  # Recursively delete directories
                    cleared_files_count += 1
            except Exception as e:
                # Log an error but continue trying to delete other files
                pass

        # Production cleanup log suppressed

        return JSONResponse(
            status_code=200,
            content={
                "message": "All shared files and their records have been deleted successfully."
            },
        )

    except Exception as e:
        # This will catch errors from the database operation or other unexpected issues
        raise HTTPException(
            status_code=500,
            detail=f"An unexpected server error occurred during file cleanup: {str(e)}",
        )


@app.delete("/api/files/{file_id}")
def delete_file(file_id: int, db=Depends(database.get_db)):
    """
    Deletes a file's metadata from the database and the corresponding file from the filesystem.
    """
    # Step 1: Delete from database and get the unique filename
    stored_filename = database.delete_file_record_and_get_filename(
        conn=db, file_id=file_id
    )

    # Handle case where the file ID doesn't exist in the database
    if not stored_filename:
        raise HTTPException(status_code=404, detail="File not found.")

    # Step 2: Delete the actual file from the filesystem
    file_path = os.path.join(UPLOAD_DIRECTORY, stored_filename)

    if os.path.exists(file_path):
        try:
            os.remove(file_path)
        except OSError as e:
            # If deletion fails, we raise an error. The DB record is already gone.
            # print(f"Error removing file from disk: {e}")
            raise HTTPException(
                status_code=500, detail=f"Failed to remove file from disk: {e}"
            )
    else:
        # This is a warning case: the DB record existed but the file didn't.
        # We proceed with success, but log it server-side.
        pass  # Suppress warning log

    return JSONResponse(
        status_code=200, content={"message": "File deleted successfully."}
    )


# --- Student Activity API Endpoint ---
@app.get("/api/activity/students")
def get_student_activity(db=Depends(database.get_db)):
    """
    Provides the data for the live student activity dashboard.
    Fetches only students who are currently marked as 'online'.
    """
    online_students = database.get_online_students(db)

    # Unlike the /get_devices endpoint, we don't need to rename the keys.
    # The frontend component has already been updated to expect the snake_case
    # names directly from the database (e.g., computer_name, risk_level).
    # FastAPI will automatically convert the list of dictionaries to a JSON array.

    return online_students


# --- STRICT SECTION DOWNLOAD (New Standard) ---
@app.get("/api/download/student/{section_id}/{filename}")
async def download_student_file_strict(section_id: str, filename: str):
    """
    Strictly downloads a file from 'student_submissions/{section_id}/{filename}'.
    This prevents cross-section leakage and enforces directory structure.
    """
    # 1. Security: Prevent traversal
    if ".." in filename or "/" in filename or "\\" in filename:
        raise HTTPException(status_code=400, detail="Invalid filename security check")

    # 2. Construct Path
    file_path = os.path.join(STUD_UPLOAD_DIRECTORY, section_id, filename)

    # 3. Verify Existence
    if not os.path.exists(file_path):
        raise HTTPException(status_code=404, detail="File not found in section storage")

    # 4. Serve
    return FileResponse(path=file_path, filename=filename)


@app.get("/api/download/{filename:path}")
async def download_file(filename: str):
    """
    Dynamic download handler. Checks both Instructor and Student directories.
    Note: {filename:path} allows slashes, supporting section subfolders (e.g. '1/file.pdf').
    """
    # 1. Check Instructor Directory
    path_instructor = os.path.join(UPLOAD_DIRECTORY, filename)
    if os.path.exists(path_instructor):
        return FileResponse(path_instructor)

    # 2. Check Student Directory
    path_student = os.path.join(STUD_UPLOAD_DIRECTORY, filename)
    if os.path.exists(path_student):
        return FileResponse(path_student)

    raise HTTPException(status_code=404, detail="File not found")


# (Duplicate mount removed here. We only keep the mounts at the very bottom of the file)

# --- Original Endpoints (Now correctly implemented) ---


@app.get("/get_devices")
def get_devices(section_id: Optional[int] = None, db=Depends(database.get_db)):
    """
    Fetches devices/students.
    Maps database columns directly to the new frontend Interface.
    """
    devices_from_db = database.get_all_devices_with_status(db, section_id)

    formatted_devices = []
    for device in devices_from_db:
        formatted_devices.append(
            {
                # 1. Numeric ID (Used for Map logic 1-40)
                "id": device["id"],
                # 2. Display Name ("LAB-01")
                "name": device["name"],
                # 3. Matching Frontend snake_case interface
                "mac_address": device["mac_address"],
                "student_email": device["student_email"],
                "first_name": device["first_name"],
                "last_name": device["last_name"],
                # 4. Boolean conversion
                "is_online": bool(device["is_online"]),
            }
        )

    return {"devices": formatted_devices}


@app.get("/api/layout")
def get_room_layout(db=Depends(database.get_db)):
    """
    Returns the configured visual layout of the lab (Tables with Coords).
    """
    return {"layout": database.get_lab_layout(db)}


@app.post("/api/layout/update")
def update_room_layout(payload: List[LayoutTableUpdate], db=Depends(database.get_db)):
    """
    Manager Mode: Overwrites the physical room configuration.
    Now accepts a flat list of table objects with coordinates.
    """
    # Convert Pydantic models to list of dicts for the DB helper
    data = [item.dict() for item in payload]

    result = database.update_lab_layout(db, data)

    if not result["success"]:
        raise HTTPException(status_code=500, detail=result["message"])

    return result


@app.post("/api/simulate/event")
def trigger_simulation(section_id: int = 1, db=Depends(database.get_db)):
    """
    Chaos Button: Randomly logs a student in or out.
    Useful for testing frontend live updates.
    """
    result = database.simulate_live_activity(conn=db, section_id=section_id)
    return result


@app.post("/api/simulate/bulk")
def trigger_bulk_simulation(
    action: str = "random",
    count: int = 5,
    section_id: int = 1,
    db=Depends(database.get_db),
):
    """
    Triggers mass events.
    Options for 'action':
    - 'login_surge': Adds 'count' students.
    - 'logout_surge': Removes 'count' students.
    - 'clear_all': Empties the lab (count ignored).
    - 'random': chaos mode.
    """
    result = database.simulate_bulk_activity(
        conn=db, action_type=action, count=count, section_id=section_id
    )
    return result


@app.post("/device_uplink")
async def device_uplink(payload: DeviceUplinkRequest, db=Depends(database.get_db)):
    # Extract data
    data = payload.dict()

    print("Received device uplink:", data)

    if data['action'] == 'login':
        result = database.add_active_connection(conn=db, user_id=data['student_gwid'], device_id=data['mac_address'])
    elif data['action'] == 'logout':
        result = database.remove_active_connection(conn=db, user_id=data['student_gwid'], device_id=data['mac_address'])

    return result


@app.get("/api/admin/stats", response_model=SystemHealthStats)
def get_admin_dashboard_stats(db=Depends(database.get_db)):
    """
    Returns system-wide metrics for the Admin Dashboard.
    """
    stats = database.get_system_health_stats(conn=db)
    if stats is None:
        raise HTTPException(status_code=500, detail="Failed to fetch system stats.")
    return stats


@app.get("/api/admin/data/{table_name}")
def get_admin_table_data(table_name: str, db=Depends(database.get_db)):
    """
    Fetches raw data for the Admin 'Data Explorer' view.
    Strictly whitelists tables to prevent SQL Injection.
    """
    # Security: Only allow specific table names
    ALLOWED_TABLES = [
        "users",
        "sections",
        "devices",
        "enrollments",
        "active_connections",
        "shared_files",
        "layout_tables",
        "audit_logs",
    ]

    if table_name not in ALLOWED_TABLES:
        raise HTTPException(status_code=400, detail="Invalid table requested.")

    # Note: We need to add 'get_dynamic_table_data' to database.py next
    data = database.get_dynamic_table_data(conn=db, table_name=table_name)

    if data is None:
        return []

    return data


@app.post("/api/dev/seed")
def seed_dev_env(db=Depends(database.get_db)):
    """
    DEV MODE ONLY: Wipes the DB and creates a full class setup.
    Instructor: prof@test.com / password
    Students: student_a@test.com / password
    """
    if not IS_DEV:
        raise HTTPException(status_code=403, detail="Not in Development Mode")

    database.seed_development_data(db)
    return {
        "message": "Development environment seeded. Login with prof@test.com (pass: password)"
    }


# --- DEVELOPMENT-ONLY ROUTES (Law 6) ---
@app.get("/api/dev/get-otp")
def get_otp_for_testing(email: str = Query(...)):
    """
    Exposes the stored OTP code for automated testing.
    Strictly only enabled when JEGA_ENV is 'development'.
    """
    if not IS_DEV:
        # Hide endpoint completely if not in development mode
        raise HTTPException(
            status_code=404, detail="Endpoint not found (Development mode required)."
        )

    # Use the helper function created in otp_service.py
    otp_code = get_stored_otp(email)

    if not otp_code:
        raise HTTPException(status_code=404, detail=f"No active OTP found for {email}")

    return {"otp": otp_code}


# --- END DEVELOPMENT-ONLY ROUTES ---


# --- ADMIN ACTION ENDPOINTS ---
@app.post("/api/admin/actions/flush_room")
def force_flush_lab_room(db=Depends(database.get_db)):
    """
    ADMIN ACTION: Immediately clears all entries from the active_connections table.
    This is an emergency override to reset the lab state.
    """
    try:
        # This function needs to be created in database.py
        cleared_count = database.force_room_flush(conn=db)
        return {
            "status": "success",
            "message": f"Successfully flushed the lab. {cleared_count} active connections cleared.",
        }
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


@app.post("/api/admin/actions/purge_all_files")
def purge_all_files(
    # FOOLPROOF HEADER FIX: Inject the raw Request object
    request: Request,
    db=Depends(database.get_db),
):
    """
    ADMIN ACTION: Wipes all instructor and student files from the database and filesystem.
    This is a highly destructive operation for system resets.
    """
    # Manually read the header from the request object to bypass FastAPI magic
    actor_gwid = request.headers.get("x-actor-gwid")

    # Auditing is handled inside the database functions (Law 5)
    try:
        # Step 1: Purge records from the database first.
        # FIX (Dec 16): Reversed the order to ensure student submissions (user_id IS NOT NULL)
        # are purged, logged, and counted *before* orphaned files (user_id IS NULL)
        # are caught by the instructor purge.
        db_stud_deleted_count = database.purge_student_submissions(
            conn=db, actor_gwid=actor_gwid
        )
        db_inst_deleted_count = database.purge_instructor_files(
            conn=db, actor_gwid=actor_gwid
        )

        # Step 2: Wipe the contents of the instructor files directory.
        fs_inst_deleted_count = 0
        for filename in os.listdir(UPLOAD_DIRECTORY):
            file_path = os.path.join(UPLOAD_DIRECTORY, filename)
            try:
                if os.path.isfile(file_path) or os.path.islink(file_path):
                    os.unlink(file_path)
                    fs_inst_deleted_count += 1
                elif os.path.isdir(file_path):
                    shutil.rmtree(file_path)
                    fs_inst_deleted_count += 1
            except Exception as e:
                pass  # Suppress file delete failure log in production

        # Step 3: Wipe the contents of the student submissions directory.
        fs_stud_deleted_count = 0
        for filename in os.listdir(STUD_UPLOAD_DIRECTORY):
            file_path = os.path.join(STUD_UPLOAD_DIRECTORY, filename)
            try:
                if os.path.isfile(file_path) or os.path.islink(file_path):
                    os.unlink(file_path)
                    fs_stud_deleted_count += 1
                elif os.path.isdir(file_path):
                    shutil.rmtree(file_path)
                    fs_stud_deleted_count += 1
            except Exception as e:
                pass  # Suppress file delete failure log in production

        return {
            "status": "success",
            "db_records_deleted": {
                "instructor": db_inst_deleted_count,
                "student": db_stud_deleted_count,
            },
            "fs_files_deleted": {
                "instructor": fs_inst_deleted_count,
                "student": fs_stud_deleted_count,
            },
        }

    except Exception as e:
        raise HTTPException(
            status_code=500, detail=f"An error occurred during file purge: {str(e)}"
        )

# Algorithm alerts receiver:

# Create a queue for alerts sent by the external algorithm script
alert_queue = asyncio.Queue()

@app.post("/alerts/push")
async def push_alert(request: Request):
    # Receives JSON alerts (in list of dicts form) from algorithm using requests.post()
    data = await request.json()
    if isinstance(data, list):
        for alert in data:
            await alert_queue.put(alert)
    else:
        await alert_queue.put(data)
    return {"status": "ok"}


@app.get("/alerts/stream")
async def stream_alerts():
    # Streams alerts to frontend via server-sent events (SSE).
    # Frontend example:
    #    const es = new EventSource("http://localhost:8000/alerts/stream");
    #    es.onmessage = (e) => console.log(JSON.parse(e.data));
    
    async def event_generator():
        while True:
            alert = await alert_queue.get()
            yield f"data: {json.dumps(alert)}\n\n"

    return StreamingResponse(event_generator(), media_type="text/event-stream")


# Root endpoint
@app.get("/")
def read_root():
    return {"message": "Welcome to the Testing Facility API"}


# --- NEW LOCATION FOR STATIC MOUNTS ---
# --- Static File Mounting (Place at the very end) ---
# CRITICAL: Mount specific sub-paths BEFORE general paths to prevent route shadowing.

# 1. Student Submissions (/api/downloads/student/...)
app.mount(
    "/api/downloads/student",
    StaticFiles(directory=STUD_UPLOAD_DIRECTORY),
    name="student_downloads",
)

# 2. Instructor Materials (/api/downloads/...)
app.mount("/api/downloads", StaticFiles(directory=UPLOAD_DIRECTORY), name="downloads")


# [Fix] Guard against double-execution when using 'uvicorn main:app --reload'
if __name__ == "__main__":
    # This block only runs if you execute 'python main.py' directly.
    # It is skipped when run via 'uvicorn' command line to prevent recursion errors.
    uvicorn.run("main:app", host="0.0.0.0", port=8000, reload=True)
