# main.py

import os
import uuid
import shutil
from fastapi import FastAPI, UploadFile, File, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse
from fastapi.staticfiles import StaticFiles

# Import our unified database module
import database

UPLOAD_DIRECTORY = "./project_uploads"
os.makedirs(UPLOAD_DIRECTORY, exist_ok=True)

app = FastAPI()

# --- Middleware (CORS) ---
origins = [ "http://localhost:3000" ]
app.add_middleware(
    CORSMiddleware,
    allow_origins=origins, allow_credentials=True,
    allow_methods=["*"], allow_headers=["*"],
)

# --- Application Startup Event ---
@app.on_event("startup")
def on_startup():
    # This single function handles all table creation and initial data loading safely.
    database.initialize_database()
    print("FastAPI application started and database initialization complete.")

# --- File Sharing API Endpoints ---
@app.post("/api/upload")
async def upload_file(file: UploadFile = File(...)):
    original_ext = os.path.splitext(file.filename)[1]
    stored_filename = f"{uuid.uuid4()}{original_ext}"
    file_path = os.path.join(UPLOAD_DIRECTORY, stored_filename)

    try:
        with open(file_path, "wb") as buffer:
            shutil.copyfileobj(file.file, buffer)
        
        file_size = os.path.getsize(file_path)
        success = database.add_file_record(
            original_filename=file.filename,
            stored_filename=stored_filename,
            file_type=file.content_type,
            file_size=file_size,
        )

        if not success:
            raise HTTPException(status_code=500, detail="Failed to write file metadata to database.")

        return JSONResponse(status_code=201, content={ "message": "File uploaded", "stored_filename": stored_filename })
    except Exception as e:
        if os.path.exists(file_path):
            os.remove(file_path)
        raise HTTPException(status_code=500, detail=f"An error occurred: {str(e)}")

@app.get("/api/files")
def list_files():
    files = database.get_all_files()
    if files is None:
        raise HTTPException(status_code=500, detail="Could not fetch files from database.")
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
            raise HTTPException(status_code=500, detail=f"Failed to remove file from disk: {e}")
    else:
        # This is a warning case: the DB record existed but the file didn't.
        # We proceed with success, but log it server-side.
        print(f"Warning: File '{stored_filename}' was not found on disk but its DB record was deleted.")

    return JSONResponse(status_code=200, content={"message": "File deleted successfully."})


# Mounts the '/api/downloads' route to serve files from the UPLOAD_DIRECTORY.
app.mount("/api/downloads", StaticFiles(directory=UPLOAD_DIRECTORY), name="downloads")

#Let the students dowload the uploaded file on the database
@app.get("/api/files/{file_id}")
def dowload_file():
    if not os.path.exists(file_path):
        raise HTTPException(status_code=404, detail="File not found.")
    
    # Get original filename from database for better download experience
    file_record = database.get_file_by_stored_filename(stored_filename)
    
    if file_record:
        original_filename = file_record.get('original_filename', stored_filename)
    else:
        # Fallback if database lookup fails
        original_filename = stored_filename
    
    # Return file with original filename
    return FileResponse(
        path=file_path,
        filename=original_filename,
        media_type='application/octet-stream'
    )


# --- Original Endpoints (Now correctly implemented) ---

@app.get("/get_devices")
def get_devices():
    """Fetches and formats all devices for the frontend."""
    devices_from_db = database.get_all_devices()

    # --- THIS IS THE FIX ---
    # Transform the list to match the frontend's camelCase expectation.
    formatted_devices = []
    for device in devices_from_db:
        formatted_devices.append({
            "id": device['device_id'],
            "macAddress": device['MAC_address'],
            "studentEmail": device['student_using']
        })
    # --- END OF FIX ---

    # Return the newly formatted list inside the "devices" key
    return {"devices": formatted_devices}


# Root endpoint
@app.get("/")
def read_root():
    return {"message": "Welcome to the Testing Facility API"}