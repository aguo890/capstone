import csv
import codecs
from typing import List
from fastapi import APIRouter, Depends, HTTPException, File, UploadFile
from ..core.security import get_current_user, require_instructor
from ..core.database import get_db
from ..crud import section_crud
from ..models.schemas import (
    CreateSectionRequest,
    PromoteRequest,
    SectionListResponse,
    EnrollRequest,
    StudentSectionResponse,
)

router = APIRouter(tags=["Sections & Roster"])


@router.post("/", status_code=201)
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


@router.get("/my-instructor", response_model=SectionListResponse)
async def get_my_instructor_sections(
    current_user: dict = Depends(get_current_user), db=Depends(get_db)
):
    instructor_id = current_user.get("gwid")
    print(f"🎓 ROUTE HIT: /api/sections/my-instructor for {instructor_id}")

    results = section_crud.get_instructor_sections(db, instructor_id)

    # Explicitly calculate permissions or valid sections if needed,
    # but the SQL should handle it.

    return {"instructor_id": instructor_id, "sections": results}


@router.get("/my-student", response_model=List[StudentSectionResponse])
async def get_my_student_sections(
    current_user: dict = Depends(get_current_user), db=Depends(get_db)
):
    gwid = current_user.get("gwid")
    print(f"🔵 ROUTE HIT: /api/sections/my-student for GWID: {gwid}")

    sections = section_crud.get_student_sections(db, gwid)

    print(
        f"   ✅ Returning {len(sections)} sections. First record role: {sections[0]['enrollment_role'] if sections else 'N/A'}"
    )
    return sections


@router.get("/{section_id}/roster")
def get_roster(section_id: int, db=Depends(get_db)):
    return section_crud.get_section_roster(db, section_id)


@router.post("/{section_id}/promote")
def promote_ta(section_id: int, request: PromoteRequest, db=Depends(get_db)):
    result = section_crud.promote_student_to_ta(db, section_id, request.student_gwid)
    if not result["success"]:
        raise HTTPException(status_code=400, detail=result["message"])
    return result


@router.post("/{section_id}/demote")
def demote_ta(section_id: int, request: PromoteRequest, db=Depends(get_db)):
    result = section_crud.demote_ta_to_student(db, section_id, request.student_gwid)
    if not result["success"]:
        raise HTTPException(status_code=400, detail=result["message"])
    return result


@router.post("/{section_id}/enroll")
def enroll_student(section_id: int, request: EnrollRequest, db=Depends(get_db)):
    result = section_crud.enroll_student_by_email(db, section_id, request.email)
    if not result["success"]:
        raise HTTPException(status_code=400, detail=result["message"])
    return result


@router.post("/{section_id}/enroll/csv")
async def enroll_students_csv(
    section_id: int, file: UploadFile = File(...), db=Depends(get_db)
):
    """
    Parses CSV and bulk enrolls students.
    """
    try:
        await file.seek(0)
        decoded_file = codecs.iterdecode(file.file, "utf-8-sig")
        csv_input = csv.DictReader(decoded_file)

        # Normalize headers
        if not csv_input.fieldnames:
            raise HTTPException(400, "Empty CSV.")

        normalized_headers = {h.strip().lower() for h in csv_input.fieldnames if h}
        has_gwid = any(h in normalized_headers for h in ["gwid", "student_id", "id"])

        # We allow email to be missing in validation if GWID is strong, but code uses it

        students_to_add = []
        for row in csv_input:
            clean_row = {k.strip().lower(): v.strip() for k, v in row.items() if k}
            gwid = (
                clean_row.get("gwid")
                or clean_row.get("student_id")
                or clean_row.get("id")
            )
            email = clean_row.get("email") or clean_row.get("email_address")

            if gwid:
                students_to_add.append({"gwid": gwid.upper(), "email": email})

        if not students_to_add:
            raise HTTPException(status_code=400, detail="No valid data found.")

        result = section_crud.import_roster_data(db, section_id, students_to_add)
        return result

    except Exception as e:
        raise HTTPException(status_code=500, detail=f"CSV Error: {str(e)}")
