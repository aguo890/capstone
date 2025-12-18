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
    # Field aliases are used to map test inputs ('name', 'position_x', 'position_y')
    # to the database field names ('label', 'ui_x', 'ui_y').
    id: Optional[int] = None
    label: str = Field(..., alias="name")
    start: int = 1  # Required by DB logic, adding a default to prevent 422
    end: int = 10  # Required by DB logic, adding a default to prevent 422
    ui_x: int = Field(0, alias="position_x")
    ui_y: int = Field(0, alias="position_y")
    width: int = 200
    height: int = 120
    rotation: int = 0
    grid_rows: int = 2
    grid_cols: int = 5

    class Config:
        populate_by_name = True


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


class UserRoleUpdate(BaseModel):
    user_type: str


class User(UserBase):
    gwid: str  # Renamed from 'id' for consistency with frontend
    is_ta: bool = False
    permissions: List[str] = []

    class Config:
        from_attributes = True


class GenericResponse(BaseModel):
    success: bool
    message: str


class UserCreationResponse(BaseModel):
    success: bool
    message: str
    gwid: Optional[str] = None


# --- File Management Models ---
class SharedFile(BaseModel):
    id: int
    original_filename: str
    stored_filename: str
    file_type: Optional[str] = None
    file_size: int
    created_at: datetime
    section_id: Optional[int] = None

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


class AuditLog(BaseModel):
    id: int
    actor_gwid: str
    target_gwid: Optional[str] = None
    action_type: str
    details: Optional[str] = None
    created_at: datetime

    class Config:
        from_attributes = True


# --- OTP Models --- #
class OTPPayload(BaseModel):
    email: str
    otp: str
