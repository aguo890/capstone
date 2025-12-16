# backend/routers/sections.py

from fastapi import APIRouter, Depends, HTTPException, File, UploadFile
from typing import List
from ..database import get_db
from ..crud import section_crud
from ..schemas import (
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
        request.crn,  # Add this
        request.subject,  # Add this
        request.section_number,
        request.course_name,  # This now holds full course title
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


@router.get(
    "/api/student/{gwid}/sections", response_model=List[StudentSectionResponse]
)  # ADD response_model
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


@router.delete("/api/admin/sections/{section_id}")
def delete_section(section_id: int, db=Depends(get_db)):
    """
    ADMIN ACTION: Deletes a section, recursively cleaning up enrollments, TA status,
    and associated files (Law 2 & Law 5).
    """
    result = section_crud.delete_section_fully(db, section_id)

    if not result["success"]:
        raise HTTPException(status_code=500, detail=result["message"])

    return {"message": result["message"]}
