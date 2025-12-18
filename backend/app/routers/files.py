# backend/app/routers/files
import os
import shutil
import uuid
import zipfile
import io
from typing import List, Optional, Set
from fastapi import (
    APIRouter,
    Depends,
    HTTPException,
    UploadFile,
    File,
    Form,
    Header,
    Query,
    Request,
)
from fastapi.responses import JSONResponse, FileResponse, StreamingResponse
import mysql.connector  # <--- ADD THIS IMPORT
from ..core import database
from ..models.schemas import ZipFileRequest
from ..models import schemas
from ..crud import user_crud
from ..crud import file_crud  # ADDED: Import dedicated file CRUD functions
from ..crud import section_crud  # Added for enrollment verification
from ..core.security import (
    get_current_user,
)  # Added security dependency for file uploads

router = APIRouter()

# --- Configuration & Constants ---
# Re-define paths relative to this file to ensure isolation
BASE_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
UPLOAD_DIRECTORY = os.path.join(BASE_DIR, "instructor_files")
STUD_UPLOAD_DIRECTORY = os.path.join(BASE_DIR, "student_submissions")

# Ensure directories exist
os.makedirs(UPLOAD_DIRECTORY, exist_ok=True)
os.makedirs(STUD_UPLOAD_DIRECTORY, exist_ok=True)

MAX_FILE_SIZE_BYTES = 50 * 1024 * 1024  # 50 MB
ALLOWED_EXTENSIONS: Optional[Set[str]] = None  # Set to None to allow all

# --- SHARED FILE ENDPOINTS ---


@router.post("/api/upload")
async def upload_files(
    files: List[UploadFile] = File(...),
    content_length: Optional[int] = Header(None),
    section_id: Optional[int] = Form(None),
    db=Depends(database.get_db),
):
    if content_length is None:
        raise HTTPException(
            status_code=411, detail="Content-Length header is required."
        )
    if content_length > MAX_FILE_SIZE_BYTES * len(files):
        raise HTTPException(
            status_code=413, detail="Total upload size exceeds the server limit."
        )

    saved_file_records = []
    try:
        for file in files:
            original_ext = os.path.splitext(file.filename)[1].lower()
            if ALLOWED_EXTENSIONS and original_ext not in ALLOWED_EXTENSIONS:
                raise HTTPException(
                    status_code=400, detail=f"Extension '{original_ext}' not allowed."
                )

            uuid_name = f"{uuid.uuid4()}{original_ext}"
            if section_id:
                section_dir = os.path.join(UPLOAD_DIRECTORY, str(section_id))
                os.makedirs(section_dir, exist_ok=True)
                file_path = os.path.join(section_dir, uuid_name)
                stored_filename = f"{section_id}/{uuid_name}"
            else:
                file_path = os.path.join(UPLOAD_DIRECTORY, uuid_name)
                stored_filename = uuid_name

            with open(file_path, "wb") as buffer:
                shutil.copyfileobj(file.file, buffer)

            file_size = os.path.getsize(file_path)
            if file_size > MAX_FILE_SIZE_BYTES:
                os.remove(file_path)
                raise HTTPException(status_code=413, detail=f"File exceeds limit.")

            new_file_id = file_crud.add_file_record_and_get_id(
                conn=db,
                original_filename=file.filename,
                stored_filename=stored_filename,
                file_type=file.content_type,
                file_size=file_size,
                section_id=section_id,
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
            content={"message": "Upload successful", "files": final_files_metadata},
        )
    except Exception as e:
        for record in saved_file_records:
            if os.path.exists(record["path"]):
                os.remove(record["path"])
            database.delete_file_record(conn=db, file_id=record["id"])
        raise HTTPException(status_code=500, detail=str(e))


@router.get("/api/files", response_model=List[schemas.SharedFile])
def list_files(
    section_id: int, db: mysql.connector.MySQLConnection = Depends(database.get_db)
):
    # This now correctly and efficiently fetches ONLY instructor files for the section.
    # NOTE: Using the standard name get_instructor_files_for_section from file_crud.
    instructor_files = file_crud.get_instructor_files_for_section(
        conn=db, section_id=section_id
    )
    if instructor_files is None:
        return []  # Return empty list if DB error or none found
    return instructor_files


# --- INSTRUCTOR SPECIFIC ---


@router.post("/api/upload/instructor")
async def upload_instructor_files(
    files: List[UploadFile] = File(...),
    email: str = Form(...),
    section_id: int = Form(...),
    db=Depends(database.get_db),
):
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

            file_crud.add_file_record_and_get_id(
                conn=db,
                original_filename=file.filename,
                stored_filename=f"{section_id}/{filename_only}",
                file_type=file.content_type,
                file_size=os.path.getsize(file_path),
                section_id=section_id,
            )
            saved_count += 1
        return {"message": f"Uploaded {saved_count} resources."}
    except Exception:
        raise HTTPException(status_code=500, detail="Resource upload failed.")


# --- STUDENT SPECIFIC ---


@router.get("/api/files/student")
def list_student_files(
    section_id: Optional[int] = Query(None), db=Depends(database.get_db)
):
    if not section_id:
        return []
    return file_crud.get_student_submissions_view(db, section_id=section_id)


@router.post("/api/upload/student")
async def upload_student_files(
    files: List[UploadFile] = File(...),
    section_id: int = Form(...),
    user: dict = Depends(get_current_user),  # Identity derived from JWT
    db=Depends(database.get_db),
):
    # Use the GWID directly from the authenticated user object, removing reliance
    # on user_crud lookup and client-provided email form data.
    user_id = user.get("gwid")

    if not user_id:
        # Should be unreachable if authentication passed
        raise HTTPException(status_code=400, detail="Authenticated GWID not found.")

    # CRITICAL SECURITY CHECK: Ensure the authenticated user is enrolled in the section
    if not section_crud.is_user_enrolled(db, user_id, section_id):
        raise HTTPException(
            status_code=403,
            detail="User is not enrolled in this section and cannot submit files.",
        )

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

            file_crud.add_file_record_and_get_id(
                conn=db,
                original_filename=file.filename,
                stored_filename=f"{section_id}/{filename_only}",
                file_type=file.content_type,
                file_size=os.path.getsize(file_path),
                user_id=user_id,
                section_id=section_id,
            )
            saved_count += 1
        return {"message": f"Submitted {saved_count} assignments."}
    except Exception:
        raise HTTPException(status_code=500, detail="Upload failed.")


@router.post("/api/files/zip")
def download_zip(request: ZipFileRequest, db=Depends(database.get_db)):
    all_subs = file_crud.get_student_submissions_view(db)
    name_map = {}
    for row in all_subs:
        if row["stored_filename"] and row["original_filename"]:
            f_name = "".join(x for x in row["first_name"] if x.isalnum())
            l_name = "".join(x for x in row["last_name"] if x.isalnum())
            clean_orig = os.path.basename(row["original_filename"])
            name_map[row["stored_filename"]] = f"{f_name}_{l_name}_{clean_orig}"

    zip_buffer = io.BytesIO()
    with zipfile.ZipFile(zip_buffer, "w", zipfile.ZIP_DEFLATED) as zip_file:
        for filename in request.filenames:
            file_path = os.path.join(STUD_UPLOAD_DIRECTORY, filename)
            if os.path.exists(file_path):
                arcname = name_map.get(filename, os.path.basename(filename))
                zip_file.write(file_path, arcname=arcname)

    zip_buffer.seek(0)
    return StreamingResponse(
        zip_buffer,
        media_type="application/zip",
        headers={"Content-Disposition": "attachment; filename=class_submissions.zip"},
    )


# --- DELETION & PURGE ---


@router.delete("/api/files/all")
def delete_all_files(db=Depends(database.get_db)):
    try:
        file_crud.clear_all_shared_files_records(conn=db)
        for filename in os.listdir(UPLOAD_DIRECTORY):
            file_path = os.path.join(UPLOAD_DIRECTORY, filename)
            try:
                if os.path.isfile(file_path) or os.path.islink(file_path):
                    os.unlink(file_path)
                elif os.path.isdir(file_path):
                    shutil.rmtree(file_path)
            except Exception:
                pass
        return JSONResponse(
            status_code=200, content={"message": "All shared files deleted."}
        )
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


@router.delete("/api/files/{file_id}")
def delete_file(file_id: int, db=Depends(database.get_db)):
    stored_filename = file_crud.delete_file_record_and_get_filename(
        conn=db, file_id=file_id
    )
    if not stored_filename:
        raise HTTPException(status_code=404, detail="File not found.")

    file_path = os.path.join(UPLOAD_DIRECTORY, stored_filename)
    if os.path.exists(file_path):
        try:
            os.remove(file_path)
        except OSError as e:
            raise HTTPException(status_code=500, detail=f"Failed to remove file: {e}")
    return JSONResponse(status_code=200, content={"message": "File deleted."})


@router.post("/api/admin/actions/purge_all_files")
def purge_all_files(request: Request, db=Depends(database.get_db)):
    actor_gwid = request.headers.get("x-actor-gwid")
    try:
        db_stud = file_crud.purge_student_submissions(conn=db, actor_gwid=actor_gwid)
        db_inst = file_crud.purge_instructor_files(conn=db, actor_gwid=actor_gwid)

        fs_inst = 0
        for d, folder in [(UPLOAD_DIRECTORY, fs_inst), (STUD_UPLOAD_DIRECTORY, 0)]:
            for filename in os.listdir(d):
                file_path = os.path.join(d, filename)
                try:
                    if os.path.isfile(file_path) or os.path.islink(file_path):
                        os.unlink(file_path)
                    elif os.path.isdir(file_path):
                        shutil.rmtree(file_path)
                except Exception:
                    pass

        return {
            "status": "success",
            "db_records_deleted": {"instructor": db_inst, "student": db_stud},
        }
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


# --- DOWNLOADS ---


@router.get("/api/download/{file_id}")
def download_file_by_id(file_id: int, db=Depends(database.get_db)):
    """
    Securely downloads a file by its database ID. This prevents path traversal
    attacks by never using user input to construct file paths.
    """
    file_record = file_crud.get_file_by_id(conn=db, file_id=file_id)
    if not file_record:
        raise HTTPException(
            status_code=404, detail="File record not found in database."
        )

    # Determine base path from the file record
    # Student submissions have a user_id, instructor files do not.
    base_path = (
        STUD_UPLOAD_DIRECTORY if file_record.get("user_id") else UPLOAD_DIRECTORY
    )

    # The stored_filename already contains the section subfolder (e.g., "13/uuid.pdf")
    # This is a safe join because the path components come from our trusted database.
    file_path = os.path.join(base_path, file_record["stored_filename"])

    if not os.path.exists(file_path):
        raise HTTPException(status_code=404, detail="File not found on disk.")

    return FileResponse(
        path=file_path,
        filename=file_record["original_filename"],
        media_type=file_record.get("file_type", "application/octet-stream"),
    )
