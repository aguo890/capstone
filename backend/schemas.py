# backend\schemas.py
from pydantic import BaseModel
from typing import List, Optional


# 1. The Shape of a Single Section
class Section(BaseModel):
    section_id: int
    course_name: str
    section_number: str
    instructor_id: int


# 2. The Response Container (Clean JSON Structure)
class SectionListResponse(BaseModel):
    instructor_id: int
    sections: List[Section]
