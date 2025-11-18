# main.py
from dotenv import load_dotenv

load_dotenv()  # This line reads the .env file and loads the variables

import os
import uuid
import shutil
from fastapi import FastAPI, UploadFile, File, HTTPException, Request, Header, Depends
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse, StreamingResponse
from fastapi.staticfiles import StaticFiles
import uvicorn
import asyncio
import json
from contextlib import asynccontextmanager 
from pydantic import BaseModel
from database import user_authentication , get_db_connection

#Add Header and Depends for validation
from typing import Optional, List  # Make sure List is imported from typing

# Import our unified database module
import database

#for instructor uploads. They will do into the project_uploads folder
UPLOAD_DIRECTORY = "./project_uploads"

#for student uploads 
STUD_UPLOAD_DIR = "./stud_submission_uploads"

os.makedirs(UPLOAD_DIRECTORY, exist_ok=True)
os.makedirs(STUD_UPLOAD_DIR, exist_ok=True)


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
    database.sync_db_with_filesystem(UPLOAD_DIRECTORY)
    database.sync_db_with_filesystem(STUD_UPLOAD_DIR)

    print("--- Startup Complete. Application is ready. ---")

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

# --- File Sharing API Endpoints ---

#file uploads for instructors ONLY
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


#file uploads for students ONLY
@app.post("/api/upload/student")
async def upload_student_files(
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
            file_path = os.path.join(STUD_UPLOAD_DIR, stored_filename)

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




# @app.get("/api/files")
# def list_files():
#     files = database.get_all_shared_files()
#     if files is None:
#         raise HTTPException(
#             status_code=500, detail="Could not fetch files from database."
#         )
#     return files


# In backend/main.py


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

@app.get("/api/files/student")
async def get_student_files():
    conn, cursor = None, None
    try:
        conn = get_db_connection()
        if not conn:
            raise HTTPException(status_code=500, detail="Database connection failed")
        
        cursor = conn.cursor(dictionary=True)
        #get files for the user 
        query = """
            SELECT 
                sf.id,
                sf.original_filename,
                sf.stored_filename,
                sf.file_type,
                sf.file_size,
                sf.upload_timestamp,
                u.email as student_email
            FROM shared_files sf
            LEFT JOIN users u 
              ON sf.original_filename LIKE CONCAT('%', u.email, '%')
                 OR sf.original_filename LIKE CONCAT(u.first_name, '.', u.last_name, '%')
        """
        cursor.execute(query)
        files = cursor.fetchall()
        student_files = [
            f for f in files
            if os.path.exists(os.path.join(STUD_UPLOAD_DIR, f["stored_filename"]))
        ]
        return student_files
        
    except Error as e:
        print(f"Database error: {e}")
        raise HTTPException(status_code=500, detail="Failed to fetch student files")
    finally:
        if cursor:
            cursor.close()
        if conn and conn.is_connected():
            conn.close()


@app.get("/api/files")
async def get_instructor_files():
    """
    Returns only files uploaded by instructors (course materials).
    Used by StudentMainPage to show course materials.
    """
    conn, cursor = None, None
    try:
        conn = get_db_connection()
        if not conn:
            raise HTTPException(status_code=500, detail="Database connection failed")
        
        cursor = conn.cursor(dictionary=True)
        query = """
            SELECT 
                id, 
                original_filename, 
                stored_filename, 
                file_type, 
                file_size, 
                upload_timestamp
            FROM shared_files 
            ORDER BY upload_timestamp DESC
        """
        cursor.execute(query)
        files = cursor.fetchall()
        instructor_files = [
            f for f in files
            if os.path.exists(os.path.join(UPLOAD_DIRECTORY, f["stored_filename"]))
        ]
        return instructor_files
        
    except Error as e:
        print(f"Database error: {e}")
        raise HTTPException(status_code=500, detail="Failed to fetch instructor files")
    finally:
        if cursor:
            cursor.close()
        if conn and conn.is_connected():
            conn.close()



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
app.mount("/api/downloads", StaticFiles(directory=UPLOAD_DIRECTORY), name="instructor_downloads")
app.mount("/api/downloads/student", StaticFiles(directory=STUD_UPLOAD_DIR), name="student_downloads")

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


# Validate the login. make sure the email and password are correct 
class LogInRequest(BaseModel):
    email: str
    password: str

@app.post("/api/login")
def login(request: LogInRequest):
    print(f"Login attempt for: {request.email}")
    
    user = user_authentication(request.email, request.password)
    
    if user is None:
        print("Authentication failed")
        raise HTTPException(status_code=401, detail="Invalid email or password")
    
    print(f"Authentication successful for: {user['email']}")
    return user


@app.get("/api/students")
def student_roster():
    print("I am in the FUNCTION")
    conn, cursor = None, None
    try:
        conn = get_db_connection()
        print("TEST")
        cursor = conn.cursor(dictionary=True)
        query = """
            SELECT 
                user_id, 
                email,
                first_name,
                last_name,
                lab_id
            FROM users
            WHERE user_type = 'student' 
        """
        cursor.execute(query)
        students = cursor.fetchall()

        try:
            with open('out_log.txt', 'w') as file:
                file.write(students)
        except Exception as e:
            print("messed up")



        print(f"DEBUG: Fetched {len(students)} students from DB.")
        print(f"DEBUG: Students data: {students}")
        return JSONResponse(content=students)
    finally:
        if cursor:
            cursor.close()
        if conn and conn.is_connected():
            conn.close()


# Root endpoint
@app.get("/")
def read_root():
    return {"message": "Welcome to the Testing Facility API"}


uvicorn.run(app, host="0.0.0.0", port=8000)