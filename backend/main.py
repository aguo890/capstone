# main.py
from dotenv import load_dotenv

load_dotenv()  # This line reads the .env file and loads the variables

import os
import uuid
import shutil
from fastapi import FastAPI, UploadFile, File, HTTPException, Header, Depends
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse
from fastapi.staticfiles import StaticFiles
import uvicorn

# NEW: Add Header and Depends for validation
from typing import Optional, List  # Make sure List is imported from typing

# Import our unified database module
import database

UPLOAD_DIRECTORY = "./project_uploads"
os.makedirs(UPLOAD_DIRECTORY, exist_ok=True)

app = FastAPI()

# --- Middleware (CORS) ---
origins = ["http://localhost:3000"]
app.add_middleware(
    CORSMiddleware,
    allow_origins=origins,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


# --- Application Startup Event ---
@app.on_event("startup")
def on_startup():
    # This single function handles all table creation and initial data loading safely.
    database.initialize_database()
    print("FastAPI application started and database initialization complete.")


# --- Configuration (Best Practice) ---
# Move constraints to the top to make them easy to change
MAX_FILE_SIZE_BYTES = 50 * 1024 * 1024  # 50 MB
ALLOWED_EXTENSIONS = {".pdf", ".txt", ".docx", ".jpg", ".jpeg", ".png"}

# --- File Sharing API Endpoints ---


@app.post("/api/upload")
async def upload_files(
    files: List[UploadFile] = File(...),
    # NEW: Add dependency for file size validation
    content_length: Optional[int] = Header(None),
):
    """
    Handles uploading multiple files. Includes size/type validation and full transactional rollback.
    """
    # NEW: Validate total upload size early to prevent large uploads from being processed
    if content_length is None:
        raise HTTPException(
            status_code=411, detail="Content-Length header is required."
        )
    if content_length > MAX_FILE_SIZE_BYTES * len(
        files
    ):  # A rough check on the total batch size
        raise HTTPException(
            status_code=413,  # 413 Payload Too Large
            detail=f"Total upload size exceeds the server limit.",
        )

    saved_file_records = (
        []
    )  # MODIFIED: We will store dicts with path and ID for rollback

    try:
        for file in files:
            # NEW: Validate file extension
            original_ext = os.path.splitext(file.filename)[1].lower()
            if original_ext not in ALLOWED_EXTENSIONS:
                raise HTTPException(
                    status_code=400,  # 400 Bad Request
                    detail=f"File extension '{original_ext}' for file '{file.filename}' is not allowed.",
                )

            # File processing logic is the same...
            stored_filename = f"{uuid.uuid4()}{original_ext}"
            file_path = os.path.join(UPLOAD_DIRECTORY, stored_filename)

            with open(file_path, "wb") as buffer:
                shutil.copyfileobj(file.file, buffer)

            # NEW: Validate individual file size *after* saving (most reliable way)
            file_size = os.path.getsize(file_path)
            if file_size > MAX_FILE_SIZE_BYTES:
                os.remove(file_path)  # Clean up the oversized file immediately
                raise HTTPException(
                    status_code=413,
                    detail=f"File '{file.filename}' exceeds the {MAX_FILE_SIZE_BYTES // 1024 // 1024}MB size limit.",
                )

            # Write to database and get the newly created ID for potential rollback
            new_file_id = (
                database.add_file_record_and_get_id(  # Assumes a new DB function
                    original_filename=file.filename,
                    stored_filename=stored_filename,
                    file_type=file.content_type,
                    file_size=file_size,
                )
            )

            if not new_file_id:
                raise HTTPException(
                    status_code=500,
                    detail=f"Failed to write metadata for {file.filename}.",
                )

            # Add all necessary info for rollback and the final success response
            saved_file_records.append(
                {
                    "id": new_file_id,
                    "path": file_path,
                    "original_filename": file.filename,
                    "stored_filename": stored_filename,
                }
            )

        # Create the final content for the JSON response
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
        # ** THE COMPLETE ROLLBACK **
        for record in saved_file_records:
            # 1. Delete from filesystem
            if os.path.exists(record["path"]):
                os.remove(record["path"])
            # 2. Delete from database
            database.delete_file_record(
                record["id"]
            )  # Assumes a new DB function `delete_file_record`

        # Re-raise the exception for FastAPI to handle
        if isinstance(e, HTTPException):
            raise e
        else:
            # Log the unexpected error for debugging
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


# Mounts the '/api/downloads' route to serve files from the UPLOAD_DIRECTORY.
app.mount("/api/downloads", StaticFiles(directory=UPLOAD_DIRECTORY), name="downloads")

# --- Original Endpoints (Now correctly implemented) ---


@app.get("/get_devices")
def get_devices():
    """Fetches and formats all devices with their online status for the frontend."""
    # Call the new, more powerful database function
    devices_from_db = database.get_all_devices_with_status()

    formatted_devices = []
    for device in devices_from_db:
        formatted_devices.append(
            {
                "id": device["device_id"],
                "macAddress": device["MAC_address"],
                "studentEmail": device["student_using"],
                "is_online": device["is_online"],  # <-- ADD THIS NEW FIELD
            }
        )

    return {"devices": formatted_devices}


# Root endpoint
@app.get("/")
def read_root():
    return {"message": "Welcome to the Testing Facility API"}


uvicorn.run(app, host="0.0.0.0", port=8000)
