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
    Form,
    HTTPException,
    Header,
    Depends,
    APIRouter,
)
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse, FileResponse, StreamingResponse
from fastapi.staticfiles import StaticFiles
import uvicorn
import zipfile
import io
from contextlib import asynccontextmanager
from pydantic import BaseModel
import database
from typing import Optional, List
import security  # <-- IMPORT THE NEW MODULE
from schemas import (
    LogInRequest,
    EnrollRequest,
    SectionListResponse,
    LayoutTableUpdate,
    DeviceUplinkRequest,
    SystemHealthStats,
)


# --- LOCALLY DEFINED MODELS ---
class CreateSectionRequest(BaseModel):
    course_name: str
    section_number: str
    instructor_id: str


UPLOAD_DIRECTORY = "./instructor_files"  # Instructor Materials
STUD_UPLOAD_DIRECTORY = "./student_submissions"  # Student Homework
os.makedirs(UPLOAD_DIRECTORY, exist_ok=True)
os.makedirs(STUD_UPLOAD_DIRECTORY, exist_ok=True)


# --- NEW: Lifespan Context Manager ---
@asynccontextmanager
async def lifespan(app: FastAPI):
    """
    Handles application startup and shutdown events. This is the recommended
    approach instead of the older @app.on_event decorators.
    """
    # --- Startup Logic ---
    print("--- Running Application Startup Logic ---")

    # 1. Initialize database schema and populate with dummy data if needed
    database.initialize_database()

    # 2. Synchronize the database with the actual files on disk to remove orphans
    # FOR STABILITY TESTING: We skip this to prevent startup hangs.
    # print("--- Syncing Filesystem... ---")
    # try:
    #     database.sync_db_with_filesystem(UPLOAD_DIRECTORY)
    #     print("--- Filesystem Sync Complete ---")
    # except Exception as e:
    #     print(
    #         f"⚠️ Warning: Filesystem sync failed, but starting server anyway. Error: {e}"
    #     )
    print("--- SKIPPING Filesystem Sync for Stability ---")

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


#
# Add this new endpoint function inside backend/main.py.
# A good place is before the file sharing endpoints.


@app.post("/api/login")
def login(request: LogInRequest):
    """
    Validates user credentials against the database using password hashing.
    """
    print(f"Login attempt for user: {request.email}")

    # Step 1: Fetch the user by email. This function will only return the user
    # data, including the HASHED password, if the user exists.
    # We will need to create this function in `database.py` next.
    user = database.get_user_for_auth(request.email)

    # Step 2: Verify the password.
    # If no user is found OR the password hash doesn't match, it's a failure.
    if not user or not security.verify_password(request.password, user["password"]):
        raise HTTPException(status_code=401, detail="Invalid email or password.")

    # backend/main.py
    # Check for TA privileges
    is_ta = database.check_if_user_is_ta(user["id"])

    # --- NEW: Permissions-Based Logic ---
    # Generate the permissions array based on the user's roles.
    permissions = []
    user_role = user["user_type"]

    if user_role == "admin":
        permissions = [
            "course:create",
            "course:view",
            "roster:manage",
            "system:administer",
        ]
    elif user_role == "instructor":
        permissions = ["course:create", "course:view", "roster:manage"]
    elif user_role == "student":
        if is_ta:
            # Contextual TA Role grants instructor-like view/manage permissions
            permissions = ["course:view", "roster:manage"]
        else:
            # Baseline student permissions
            permissions = ["student:submit", "student:view_files"]
    # --- END NEW LOGIC ---

    # IMPORTANT: Do not return the hashed password to the frontend.
    # Create a new dictionary to explicitly exclude it for security.
    user_data_to_return = {
        "id": user["id"],
        "email": user["email"],
        "first_name": user["first_name"],
        "last_name": user["last_name"],
        "user_type": user["user_type"],
        "is_ta": is_ta,
        "permissions": permissions,  # Add the new permissions array
    }
    print(
        f"Authentication successful for {user_data_to_return['email']} with role {user_data_to_return['user_type']} (TA: {is_ta})."
    )
    return user_data_to_return


@app.post("/api/sections")
def create_section(request: CreateSectionRequest):
    """
    Creates a new academic section.
    """
    result = database.create_new_section(
        request.course_name, request.section_number, request.instructor_id
    )

    if not result["success"]:
        raise HTTPException(status_code=500, detail=result["message"])

    return result


@app.get("/api/sections/{instructor_id}", response_model=SectionListResponse)
async def get_instructor_sections(instructor_id: str):
    """
    Fetches all sections assigned to a specific instructor.
    Uses the shared database logic to ensure static counts are accurate.
    """
    try:
        # Use the centralized function from database.py
        # This ensures we count ENROLLMENTS, not active logins.
        results = database.get_instructor_sections(instructor_id)

        return {
            "instructor_id": instructor_id,
            "sections": results,
        }

    except Exception as e:
        print(f"Error fetching sections: {e}")
        raise HTTPException(
            status_code=500, detail="Internal Server Error fetching sections"
        )


@app.get("/api/sections/{section_id}/roster")
def get_roster(section_id: int):
    """
    Returns list of students in a class.
    """
    return database.get_section_roster(section_id)


@app.post("/api/sections/{section_id}/enroll")
def enroll_student(section_id: int, request: EnrollRequest):
    """
    Adds a student to a class by email.
    """
    result = database.enroll_student_by_email(section_id, request.email)
    if not result["success"]:
        # We return 400 for logic errors (not found/duplicate) so frontend can display message
        raise HTTPException(status_code=400, detail=result["message"])

    return result


@app.post("/api/sections/{section_id}/enroll/csv")
async def enroll_students_csv(section_id: int, file: UploadFile = File(...)):
    """
    Parses a CSV (headers: first_name, last_name, email).
    Creates accounts for new students (password: 'change_me') and enrolls them.
    """
    try:
        # 1. Read and decode CSV
        csv_input = csv.DictReader(codecs.iterdecode(file.file, "utf-8"))

        # 2. Extract Data (sanitize headers)
        students_to_add = []
        for row in csv_input:
            # Handle potentially messy headers (BOMs, spaces) by normalizing keys
            clean_row = {k.strip().lower(): v.strip() for k, v in row.items() if k}

            # Map standard keys
            gwid = clean_row.get(
                "gwid", clean_row.get("id", clean_row.get("student_id", ""))
            )
            f_name = clean_row.get("first_name", clean_row.get("firstname", ""))
            l_name = clean_row.get("last_name", clean_row.get("lastname", ""))
            email = clean_row.get("email", "")

            # Strict validation: We need Email AND GWID now
            if email and gwid:
                students_to_add.append(
                    {
                        "gwid": gwid.upper(),  # Normalize
                        "first_name": f_name or "Unknown",
                        "last_name": l_name or "Unknown",
                        "email": email,
                    }
                )

        # 3. Process in Database
        if not students_to_add:
            raise HTTPException(
                status_code=400,
                detail="CSV file appears empty or missing 'email' or 'gwid' column.",
            )

        result = database.import_roster_data(section_id, students_to_add)
        return result

    except Exception as e:
        print(f"CSV Import Error: {e}")
        raise HTTPException(status_code=500, detail="Failed to process CSV file.")


# --- File Sharing API Endpoints ---


@app.post("/api/upload")
async def upload_files(
    files: List[UploadFile] = File(...),
    content_length: Optional[int] = Header(None),
):
    """
    Handles uploading multiple files. Includes size validation and full transactional rollback.
    File type validation is currently disabled but can be re-enabled in the config.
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

            # File processing logic is the same...
            stored_filename = f"{uuid.uuid4()}{original_ext}"
            file_path = os.path.join(UPLOAD_DIRECTORY, stored_filename)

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
                original_filename=file.filename,
                stored_filename=stored_filename,
                file_type=file.content_type,
                file_size=file_size,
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
        for record in saved_file_records:
            if os.path.exists(record["path"]):
                os.remove(record["path"])
            database.delete_file_record(record["id"])

        if isinstance(e, HTTPException):
            raise e
        else:
            print(f"Unexpected error during file upload: {e}")
            raise HTTPException(
                status_code=500, detail=f"An unexpected error occurred."
            )


@app.get("/api/files")
def list_files():
    files = database.get_all_shared_files()
    if files is None:
        raise HTTPException(
            status_code=500, detail="Could not fetch files from database."
        )
    return files


# --- STUDENT SPECIFIC ENDPOINTS ---


@app.get("/api/files/student")
def list_student_files():
    """Returns all submission records; client filters by their email."""
    # This View handles both the Student Page (filtered on client)
    # and Instructor Page (shows all).
    return database.get_student_submissions_view()


@app.post("/api/upload/student")
async def upload_student_files(
    files: List[UploadFile] = File(...),
    email: str = Form(...),
):
    """
    Handles student assignment submissions.
    Links the file to the user_id corresponding to the email.
    """
    # 1. Lookup User ID based on Email (Using Database Helper)
    user_id = database.get_student_gwid_by_email(email)

    if not user_id:
        raise HTTPException(
            status_code=400,
            detail="Student email not found (or user is not a student).",
        )

    # 2. Save Files
    try:
        saved_count = 0
        for file in files:
            ext = os.path.splitext(file.filename)[1].lower()
            stored_filename = f"{uuid.uuid4()}{ext}"
            file_path = os.path.join(STUD_UPLOAD_DIRECTORY, stored_filename)

            with open(file_path, "wb") as buffer:
                shutil.copyfileobj(file.file, buffer)

            file_size = os.path.getsize(file_path)

            # Insert with USER ID linkage
            database.add_file_record_and_get_id(
                original_filename=file.filename,
                stored_filename=stored_filename,
                file_type=file.content_type,
                file_size=file_size,
                user_id=user_id,
            )
            saved_count += 1

        return {"message": f"Successfully submitted {saved_count} assignment(s)."}

    except Exception as e:
        print(f"Student Upload Error: {e}")
        raise HTTPException(status_code=500, detail="Upload failed during processing.")


class ZipFileRequest(BaseModel):
    filenames: List[str]


@app.post("/api/files/zip")
def download_zip(request: ZipFileRequest):
    """
    Packs requested student files into a ZIP archive and streams it back.
    Renames files inside the ZIP to: 'FirstName_LastName_OriginalFilename' for easy grading.
    """
    # 1. Fetch Metadata to map UUIDs -> Real Names
    all_subs = database.get_student_submissions_view()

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
            clean_stored = os.path.basename(filename)
            file_path = os.path.join(STUD_UPLOAD_DIRECTORY, clean_stored)

            if os.path.exists(file_path):
                # Use the friendly name if available, else the UUID
                arcname = name_map.get(clean_stored, clean_stored)
                zip_file.write(file_path, arcname=arcname)
            else:
                print(f"Skipping missing file: {clean_stored}")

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
def delete_all_files():
    """
    Deletes ALL file records from the database and ALL corresponding files
    from the filesystem. A highly destructive operation.
    """
    try:
        # Step 1: Clear all records from the database.
        # This is done first so if the disk cleanup fails, the app state is still clean
        # and our startup sync can clean the disk later if needed.
        database.clear_all_shared_files_records()

        # Step 2: Delete all files from the upload directory.
        cleared_files_count = 0
        for filename in os.listdir(UPLOAD_DIRECTORY):
            file_path = os.path.join(UPLOAD_DIRECTORY, filename)
            try:
                if os.path.isfile(file_path) or os.path.islink(file_path):
                    os.unlink(file_path)
                    cleared_files_count += 1
            except Exception as e:
                # Log an error but continue trying to delete other files
                print(f"Failed to delete {file_path}. Reason: {e}")

        print(f"Cleared {cleared_files_count} files from the upload directory.")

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
def delete_file(file_id: int):
    """
    Deletes a file's metadata from the database and the corresponding file from the filesystem.
    """
    # Step 1: Delete from database and get the unique filename
    stored_filename = database.delete_file_record_and_get_filename(file_id)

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
            print(f"Error removing file from disk: {e}")
            raise HTTPException(
                status_code=500, detail=f"Failed to remove file from disk: {e}"
            )
    else:
        # This is a warning case: the DB record existed but the file didn't.
        # We proceed with success, but log it server-side.
        print(
            f"Warning: File '{stored_filename}' was not found on disk but its DB record was deleted."
        )

    return JSONResponse(
        status_code=200, content={"message": "File deleted successfully."}
    )


# --- Student Activity API Endpoint ---
@app.get("/api/activity/students")
def get_student_activity():
    """
    Provides the data for the live student activity dashboard.
    Fetches only students who are currently marked as 'online'.
    """
    online_students = database.get_online_students()

    # Unlike the /get_devices endpoint, we don't need to rename the keys.
    # The frontend component has already been updated to expect the snake_case
    # names directly from the database (e.g., computer_name, risk_level).
    # FastAPI will automatically convert the list of dictionaries to a JSON array.

    return online_students


@app.get("/api/download/{filename}")
async def download_file(filename: str):
    """
    Dynamic download handler. Checks both Instructor and Student directories.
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
def get_devices(section_id: Optional[int] = None):
    """
    Fetches devices/students.
    Maps database columns directly to the new frontend Interface.
    """
    devices_from_db = database.get_all_devices_with_status(section_id)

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
def get_room_layout():
    """
    Returns the configured visual layout of the lab (Tables with Coords).
    """
    return {"layout": database.get_lab_layout()}


@app.post("/api/layout/update")
def update_room_layout(payload: List[LayoutTableUpdate]):
    """
    Manager Mode: Overwrites the physical room configuration.
    Now accepts a flat list of table objects with coordinates.
    """
    # Convert Pydantic models to list of dicts for the DB helper
    data = [item.dict() for item in payload]

    result = database.update_lab_layout(data)

    if not result["success"]:
        raise HTTPException(status_code=500, detail=result["message"])

    return result


@app.post("/api/simulate/event")
def trigger_simulation(section_id: int = 1):
    """
    Chaos Button: Randomly logs a student in or out.
    Useful for testing frontend live updates.
    """
    result = database.simulate_live_activity(section_id)
    return result


@app.post("/api/simulate/bulk")
def trigger_bulk_simulation(
    action: str = "random", count: int = 5, section_id: int = 1
):
    """
    Triggers mass events.
    Options for 'action':
    - 'login_surge': Adds 'count' students.
    - 'logout_surge': Removes 'count' students.
    - 'clear_all': Empties the lab (count ignored).
    - 'random': chaos mode.
    """
    result = database.simulate_bulk_activity(action, count, section_id)
    return result


@app.post("/device_uplink")
async def device_uplink(payload: DeviceUplinkRequest):
    # Extract data
    data = payload.dict()

    print("Received device uplink:", data)

    # This is where you'd store the data in a DB, log it, etc.
    # db.insert_device_uplink(data)

    return {"status": "success", "message": "Device uplink received", "data": data}


@app.get("/api/admin/stats", response_model=SystemHealthStats)
def get_admin_dashboard_stats():
    """
    Returns system-wide metrics for the Admin Dashboard.
    """
    stats = database.get_system_health_stats()
    if stats is None:
        raise HTTPException(status_code=500, detail="Failed to fetch system stats.")
    return stats


@app.get("/api/admin/data/{table_name}")
def get_admin_table_data(table_name: str):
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
    ]

    if table_name not in ALLOWED_TABLES:
        raise HTTPException(status_code=400, detail="Invalid table requested.")

    # Note: We need to add 'get_dynamic_table_data' to database.py next
    data = database.get_dynamic_table_data(table_name)

    if data is None:
        return []

    return data


# --- ADMIN ACTION ENDPOINTS ---
@app.post("/api/admin/actions/flush_room")
def force_flush_lab_room():
    """
    ADMIN ACTION: Immediately clears all entries from the active_connections table.
    This is an emergency override to reset the lab state.
    """
    try:
        # This function needs to be created in database.py
        cleared_count = database.force_room_flush()
        return {
            "status": "success",
            "message": f"Successfully flushed the lab. {cleared_count} active connections cleared.",
        }
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


@app.post("/api/admin/actions/purge_all_files")
def purge_all_files():
    """
    ADMIN ACTION: Wipes all instructor and student files from the database and filesystem.
    This is a highly destructive operation for system resets.
    """
    try:
        # Step 1: Purge records from the database first.
        db_inst_deleted_count = database.purge_instructor_files()
        db_stud_deleted_count = database.purge_student_submissions()

        # Step 2: Wipe the contents of the instructor files directory.
        fs_inst_deleted_count = 0
        for filename in os.listdir(UPLOAD_DIRECTORY):
            file_path = os.path.join(UPLOAD_DIRECTORY, filename)
            try:
                if os.path.isfile(file_path) or os.path.islink(file_path):
                    os.unlink(file_path)
                    fs_inst_deleted_count += 1
            except Exception as e:
                print(f"Failed to delete instructor file {file_path}. Reason: {e}")

        # Step 3: Wipe the contents of the student submissions directory.
        fs_stud_deleted_count = 0
        for filename in os.listdir(STUD_UPLOAD_DIRECTORY):
            file_path = os.path.join(STUD_UPLOAD_DIRECTORY, filename)
            try:
                if os.path.isfile(file_path) or os.path.islink(file_path):
                    os.unlink(file_path)
                    fs_stud_deleted_count += 1
            except Exception as e:
                print(f"Failed to delete student file {file_path}. Reason: {e}")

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


# Root endpoint
@app.get("/")
def read_root():
    return {"message": "Welcome to the Testing Facility API"}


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
