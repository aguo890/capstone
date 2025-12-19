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
    Query,
)
from fastapi.responses import JSONResponse, FileResponse, StreamingResponse
from ..core import database
from ..models import schemas
from ..crud import file_crud, section_crud, admin_crud
from ..core.security import get_current_user, require_admin, require_instructor
from ..core.config import UPLOAD_DIRECTORY, STUD_UPLOAD_DIRECTORY

router = APIRouter(tags=["Files"])

# --- 1. SHARED FILE LISTING ---


@router.get("/", response_model=List[schemas.SharedFile])
def list_files(
    section_id: int,
    user: dict = Depends(get_current_user),
    db=Depends(database.get_db),
):
    """Lists instructor files for a section."""
    if not section_crud.can_user_access_section(db, user.get("gwid"), section_id):
        # Allow admins bypass
        if user.get("user_type") != "admin":
            raise HTTPException(status_code=403, detail="Forbidden.")

    return file_crud.get_instructor_files_for_section(db, section_id)


@router.get("/my-submissions", response_model=List[schemas.SharedFile])
def list_my_submissions(
    section_id: int,
    user: dict = Depends(get_current_user),
    db=Depends(database.get_db),
):
    """Student view: Lists only their own submissions."""
    actor_gwid = user.get("gwid")
    try:
        with db.cursor(dictionary=True) as cursor:
            query = """
                SELECT id, original_filename, stored_filename, file_type, file_size, 
                       upload_timestamp AS uploaded_at, section_id
                FROM shared_files
                WHERE section_id = %s AND user_id = %s
                ORDER BY upload_timestamp DESC
            """
            cursor.execute(query, (section_id, actor_gwid))
            return cursor.fetchall()
    except Exception:
        return []


@router.get("/student", response_model=List[schemas.SharedFile])
def list_student_files(
    section_id: int,
    user: dict = Depends(require_instructor),
    db=Depends(database.get_db),
):
    """Instructor view: List all student submissions for a section."""
    return file_crud.get_student_submissions_view(db, section_id=section_id)


# --- 2. UPLOADS ---


@router.post("/upload/instructor")
async def upload_instructor_files(
    files: List[UploadFile] = File(...),
    section_id: int = Form(...),
    user: dict = Depends(require_instructor),
    db=Depends(database.get_db),
):
    try:
        section_dir = os.path.join(UPLOAD_DIRECTORY, str(section_id))
        os.makedirs(section_dir, exist_ok=True)

        for file in files:
            ext = os.path.splitext(file.filename)[1].lower()
            filename_only = f"{uuid.uuid4()}{ext}"
            stored_filename = f"{section_id}/{filename_only}"
            file_path = os.path.join(section_dir, filename_only)

            with open(file_path, "wb") as buffer:
                shutil.copyfileobj(file.file, buffer)

            file_crud.add_file_record_and_get_id(
                db,
                file.filename,
                stored_filename,
                file.content_type,
                os.path.getsize(file_path),
                None,
                section_id,
            )

        return {"message": "Upload successful"}
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


@router.post("/upload/student")
async def upload_student_files(
    files: List[UploadFile] = File(...),
    section_id: int = Form(...),
    user: dict = Depends(get_current_user),
    db=Depends(database.get_db),
):
    user_id = user.get("gwid")
    # Verify enrollment
    if not section_crud.is_user_enrolled(db, user_id, section_id):
        raise HTTPException(status_code=403, detail="Not enrolled.")

    try:
        # Path: data/student_submissions/{section_id}/
        section_dir = STUD_UPLOAD_DIRECTORY / str(section_id)
        os.makedirs(section_dir, exist_ok=True)

        for file in files:
            ext = os.path.splitext(file.filename)[1].lower()
            filename_only = f"{uuid.uuid4()}{ext}"
            file_path = os.path.join(section_dir, filename_only)

            with open(file_path, "wb") as buffer:
                shutil.copyfileobj(file.file, buffer)

            file_crud.add_file_record_and_get_id(
                db,
                file.filename,
                f"{section_id}/{filename_only}",
                file.content_type,
                os.path.getsize(file_path),
                user_id,
                section_id,
            )
        return {"message": "Submission successful"}
    except Exception as e:
        print(f"Upload Error: {e}")
        raise HTTPException(status_code=500, detail="Upload failed.")


# --- 3. DOWNLOADS & ZIP ---


@router.get("/download/{file_id}")
def download_file_by_id(
    file_id: int,
    user: dict = Depends(get_current_user),
    db=Depends(database.get_db),
):
    file_record = file_crud.get_file_by_id(conn=db, file_id=file_id)
    if not file_record:
        raise HTTPException(status_code=404, detail="File not found.")

    # Check Access
    actor_gwid = user.get("gwid")
    section_id = file_record["section_id"]
    is_owner = actor_gwid == file_record.get("user_id")
    is_staff = section_crud.is_user_instructor_or_ta(db, actor_gwid, section_id)

    if not (is_owner or is_staff or user.get("user_type") == "admin"):
        # Basic check: if it's instructor file, student must be enrolled
        if not file_record.get("user_id"):
            if not section_crud.is_user_enrolled(db, actor_gwid, section_id):
                raise HTTPException(403, "Forbidden")
        else:
            raise HTTPException(403, "Forbidden")

    # Determine Path
    base_path = (
        STUD_UPLOAD_DIRECTORY if file_record.get("user_id") else UPLOAD_DIRECTORY
    )
    file_path = os.path.join(base_path, file_record["stored_filename"])

    if not os.path.exists(file_path):
        raise HTTPException(status_code=404, detail="File missing on disk.")

    return FileResponse(
        path=file_path,
        filename=file_record["original_filename"],
        media_type=file_record.get("file_type", "application/octet-stream"),
    )


@router.post("/zip")
def download_zip(
    request: schemas.ZipFileRequest,
    user: dict = Depends(require_instructor),
    db=Depends(database.get_db),
):
    """Generates ZIP of Student Submissions."""
    if not request.filenames:
        raise HTTPException(400, "No files selected.")

    zip_buffer = io.BytesIO()
    with zipfile.ZipFile(zip_buffer, "w", zipfile.ZIP_DEFLATED) as zip_file:
        for stored_name in request.filenames:
            # Student files are in STUD_UPLOAD_DIRECTORY
            file_path = os.path.join(STUD_UPLOAD_DIRECTORY, stored_name)

            if os.path.exists(file_path):
                # Simple name: extract unique UUID part or just use base
                arcname = os.path.basename(stored_name)
                zip_file.write(file_path, arcname=arcname)

    zip_buffer.seek(0)
    return StreamingResponse(
        zip_buffer,
        media_type="application/zip",
        headers={"Content-Disposition": "attachment; filename=submissions.zip"},
    )


# --- 4. DELETION ---


@router.delete("/{file_id}")
def delete_file(
    file_id: int, user: dict = Depends(get_current_user), db=Depends(database.get_db)
):
    # Logic: Get file, check ownership/permissions, then delete
    file_record = file_crud.get_file_by_id(db, file_id)
    if not file_record:
        raise HTTPException(404, "Not found.")

    actor_gwid = user.get("gwid")
    is_admin = user.get("user_type") == "admin"
    is_owner = file_record["user_id"] == actor_gwid
    is_instructor = section_crud.is_user_instructor_or_ta(
        db, actor_gwid, file_record["section_id"]
    )

    if not (is_admin or is_owner or (is_instructor and not is_owner)):
        raise HTTPException(403, "Cannot delete this file.")

    base_path = (
        STUD_UPLOAD_DIRECTORY if file_record.get("user_id") else UPLOAD_DIRECTORY
    )
    file_path = os.path.join(base_path, file_record["stored_filename"])

    if os.path.exists(file_path):
        os.remove(file_path)

    file_crud.delete_file_record(db, file_id)
    return {"message": "Deleted."}
