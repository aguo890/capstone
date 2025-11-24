from pydantic import BaseModel
from typing import List, Optional


# --- Authentication Models ---
class LogInRequest(BaseModel):
    email: str
    password: str


class EnrollRequest(BaseModel):
    email: str


# --- Section/Roster Models ---
class Section(BaseModel):
    section_id: int
    course_name: str
    section_number: str
    instructor_id: int
    student_count: int = 0


class SectionListResponse(BaseModel):
    instructor_id: int
    sections: List[Section]


# --- Layout/Map Models ---
class LayoutTableUpdate(BaseModel):
    id: Optional[int] = None
    label: str
    start: int
    end: int
    ui_x: int = 0
    ui_y: int = 0
    width: int = 200
    height: int = 120
    rotation: int = 0
    grid_rows: int = 2
    grid_cols: int = 5
