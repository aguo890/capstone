import csv
import codecs
from typing import List
from fastapi import APIRouter, Depends, HTTPException, File, UploadFile

# Go up to app, then down to core
from ..core import database
from ..core.database import get_db

# Go up to app, then down to crud
from ..crud import section_crud, file_crud

# Go up to app, then down to models
from ..models.schemas import (
    CreateSectionRequest,
    PromoteRequest,
    SectionListResponse,
    EnrollRequest,
    StudentSectionResponse,
)

router = APIRouter(
    tags=["Sections & Roster"],
)


@router.post("/api/sections", status_code=201)
def create_section(request: CreateSectionRequest, db=Depends(get_db)):
    result = section_crud.create_new_section(
        db,
        request.crn,
        request.subject,
        request.section_number,
        request.course_name,
        request.instructor_id,
    )
    if not result["success"]:
        raise HTTPException(status_code=500, detail=result["message"])
    return result


@router.post("/api/sections/{section_id}/promote")
def promote_ta(section_id: int, request: PromoteRequest, db=Depends(get_db)):
    result = section_crud.promote_student_to_ta(db, section_id, request.student_gwid)
    if not result["success"]:
        raise HTTPException(status_code=400, detail=result["message"])
    return result


@router.post("/api/sections/{section_id}/demote")
def demote_ta(section_id: int, request: PromoteRequest, db=Depends(get_db)):
    result = section_crud.demote_ta_to_student(db, section_id, request.student_gwid)
    if not result["success"]:
        raise HTTPException(status_code=400, detail=result["message"])
    return result


@router.get("/api/sections/{instructor_id}", response_model=SectionListResponse)
async def get_instructor_sections(instructor_id: str, db=Depends(get_db)):
    try:
        results = section_crud.get_instructor_sections(db, instructor_id)
        return {"instructor_id": instructor_id, "sections": results}
    except Exception as e:
        print(f"Error fetching sections: {e}")
        raise HTTPException(status_code=500, detail="Internal Server Error")


@router.get("/api/student/{gwid}/sections", response_model=List[StudentSectionResponse])
def get_student_sections_route(gwid: str, db=Depends(get_db)):
    return section_crud.get_student_sections(db, gwid)


@router.get("/api/sections/{section_id}/roster")
def get_roster(section_id: int, db=Depends(get_db)):
    return section_crud.get_section_roster(db, section_id)


@router.post("/api/sections/{section_id}/enroll")
def enroll_student(section_id: int, request: EnrollRequest, db=Depends(get_db)):
    result = section_crud.enroll_student_by_email(db, section_id, request.email)
    if not result["success"]:
        raise HTTPException(status_code=400, detail=result["message"])
    return result


@router.post("/api/sections/{section_id}/enroll/csv")
async def enroll_students_csv(
    section_id: int, file: UploadFile = File(...), db=Depends(get_db)
):
    """
    Parses a CSV (headers: first_name, last_name, email).
    Creates accounts for new students and enrolls them.
    MOVED FROM MAIN.PY
    """
    try:
        # 1. Reset file pointer
        await file.seek(0)

        # 2. Read and decode CSV
        decoded_file = codecs.iterdecode(file.file, "utf-8-sig")
        csv_input = csv.DictReader(decoded_file)

        # 3. Header Validation
        normalized_headers = {h.strip().lower() for h in csv_input.fieldnames if h}
        has_gwid = any(h in normalized_headers for h in ["gwid", "student_id", "id"])
        has_email = any(h in normalized_headers for h in ["email", "email_address"])

        if not has_gwid or not has_email:
            missing = []
            if not has_gwid:
                missing.append("'gwid'")
            if not has_email:
                missing.append("'email'")
            raise HTTPException(
                status_code=400,
                detail=f"CSV missing required columns: {', '.join(missing)}.",
            )

        # 4. Extract Data
        students_to_add = []
        for row in csv_input:
            clean_row = {k.strip().lower(): v.strip() for k, v in row.items() if k}
            gwid = (
                clean_row.get("gwid")
                or clean_row.get("student_id")
                or clean_row.get("id")
            )
            email = clean_row.get("email") or clean_row.get("email_address")
            f_name = (
                clean_row.get("first_name")
                or clean_row.get("firstname")
                or clean_row.get("fname")
                or "Unknown"
            )
            l_name = (
                clean_row.get("last_name")
                or clean_row.get("lastname")
                or clean_row.get("lname")
                or "Unknown"
            )

            if email and gwid:
                students_to_add.append(
                    {
                        "gwid": gwid.upper(),
                        "first_name": f_name,
                        "last_name": l_name,
                        "email": email,
                    }
                )

        if not students_to_add:
            raise HTTPException(
                status_code=400, detail="CSV parsed but no valid rows found."
            )

        # 5. Process in Database
        result = database.import_roster_data(db, section_id, students_to_add)
        return result

    except HTTPException as he:
        raise he
    except Exception as e:
        raise HTTPException(
            status_code=500, detail=f"Server failed to process file: {str(e)}"
        )


@router.delete("/api/admin/sections/{section_id}")
def delete_section(section_id: int, db=Depends(get_db)):
    """
    ADMIN ACTION: Deletes a section, recursively cleaning up enrollments, TA status,
    and associated files.
    """
    result = section_crud.delete_section_fully(db, section_id)

    if not result["success"]:
        raise HTTPException(status_code=500, detail=result["message"])

    return {"message": result["message"]}
