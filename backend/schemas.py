# backend/schemas.py
from pydantic import BaseModel, Field
from typing import List, Optional
from datetime import datetime


# --- Authentication Models ---
class LogInRequest(BaseModel):
    email: str
    password: str


class EnrollRequest(BaseModel):
    email: str


# --- Section/Roster Models ---
class PromoteRequest(BaseModel):
    student_gwid: str


class CreateSectionRequest(BaseModel):
    crn: str  # Add this
    subject: str  # Add this
    section_number: str
    course_name: str  # This now holds the full course title
    instructor_id: str


# In backend/schemas.py, update the Section class:
class Section(BaseModel):
    section_id: int
    crn: str  # Add this
    subject: str  # Add this
    course_name: str
    section_number: str
    instructor_id: str
    instructor_first: Optional[str] = None
    instructor_last: Optional[str] = None
    student_count: int = 0


# Add this new schema to your schemas.py file
class StudentSectionResponse(BaseModel):
    section_id: int
    crn: str
    subject: str
    course_name: str
    section_number: str
    instructor_first: str
    instructor_last: str

    class Config:
        from_attributes = True


class SectionListResponse(BaseModel):
    instructor_id: str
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


# --- Device Uplink Models ---
class DeviceUplinkRequest(BaseModel):
    action: str = Field(..., example="login")
    mac_address: str = Field(..., example="AA:BB:CC:DD:EE:FF")
    ip_address: str = Field(..., example="192.168.1.54")
    student_gwid: str = Field(..., example="G12345678")
    device: str = Field(..., example="MacBook Pro")
    login_time: Optional[datetime] = Field(None, example="2025-11-26T14:32:00")
    logout_time: Optional[datetime] = Field(None, example="2025-11-26T15:32:00")


# --- User Management Models ---
class UserBase(BaseModel):
    email: str
    first_name: str
    last_name: str
    user_type: str


class UserCreate(UserBase):
    gwid: str = Field(..., pattern=r"^G\d{8}$")
    password: str


class ZipFileRequest(BaseModel):
    filenames: List[str]


class UserUpdate(BaseModel):
    email: Optional[str] = None
    first_name: Optional[str] = None
    last_name: Optional[str] = None
    user_type: Optional[str] = None
    password: Optional[str] = None


class User(UserBase):
    gwid: str  # Renamed from 'id' for consistency with frontend
    is_ta: bool = False
    permissions: List[str] = []

    class Config:
        from_attributes = True


# --- Admin Dashboard Models ---
class SystemHealthStats(BaseModel):
    count_students: int
    online_sessions: int
    total_devices: int
    active_sections: int
    storage_bytes: int
    count_instructors: int
    count_admins: int
    count_tas: int


# --- OTP Models --- #
class OTPPayload(BaseModel):
    email: str
    otp: str
