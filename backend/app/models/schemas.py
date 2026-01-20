from pydantic import BaseModel, Field, ConfigDict
from typing import List, Optional
from datetime import datetime


# --- Authentication Models ---
class LogInRequest(BaseModel):
    identifier: str = Field(..., alias="email")  # Accepts email OR GWID
    password: str

    model_config = ConfigDict(populate_by_name=True)  # Allow both 'identifier' and 'email'


class EnrollRequest(BaseModel):
    email: str


# --- Section/Roster Models ---
class PromoteRequest(BaseModel):
    student_gwid: str


class SectionCreate(BaseModel):  # RENAMED for consistency (like UserCreate)
    crn: str
    subject: str
    section_number: str
    course_name: str
    instructor_id: str


class SectionDirectoryEntry(BaseModel):
    section_id: int
    crn: str
    subject: str
    course_name: str
    section_number: str
    instructor_first: str
    instructor_last: str


class Section(BaseModel):
    section_id: int
    crn: str
    subject: str
    course_name: str
    section_number: str
    instructor_id: str
    instructor_first: Optional[str] = None
    instructor_last: Optional[str] = None
    student_count: int = 0
    enrollment_role: Optional[str] = "student"
    model_config = ConfigDict(from_attributes=True)


class StudentSectionResponse(BaseModel):
    section_id: int
    crn: str
    subject: str
    course_name: str
    section_number: str
    instructor_first: str
    instructor_last: str
    # HYBRID VIEW UPDATES
    enrollment_role: str  # 'student' or 'ta'
    student_count: int = 0  # Defaults to 0 if not calculated
    model_config = ConfigDict(from_attributes=True)


class SectionResponse(BaseModel):
    section_id: int
    crn: str
    subject: str
    section_number: str
    # FIX: Rename to match Frontend 'course_name'
    course_name: str
    # FIX: Split instructor name to match Frontend 'instructor_first/last'
    instructor_first: Optional[str] = "Unknown"
    instructor_last: Optional[str] = "Instructor"

    # NEW FIELDS: For TA Hybrid View and UI Cards
    student_count: int = 0
    enrollment_role: Optional[str] = "student"

    model_config = ConfigDict(from_attributes=True)


class SectionListResponse(BaseModel):
    instructor_id: str
    sections: List[Section] = []


# --- Layout/Map Models ---
class LayoutTableUpdate(BaseModel):
    id: Optional[int] = 0
    label: str
    start: int = 1
    end: int = 10
    ui_x: int
    ui_y: int
    width: int = 200
    height: int = 120
    rotation: int = 0
    grid_rows: int = 2
    grid_cols: int = 5
    model_config = ConfigDict(populate_by_name=True)


# --- Device Uplink Models ---
class DeviceCreate(BaseModel):
    name: str
    mac_address: str
    ip_address: Optional[str] = None


class DeviceUpdate(BaseModel):
    name: Optional[str] = None
    mac_address: Optional[str] = None
    ip_address: Optional[str] = None
    
    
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
    gwid: str
    is_ta: bool = False
    permissions: List[str] = []
    model_config = ConfigDict(from_attributes=True)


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
    uploaded_at: datetime
    section_id: Optional[int] = None

    # Extra fields for Instructor View (Student Details)
    gwid: Optional[str] = None
    first_name: Optional[str] = None
    last_name: Optional[str] = None
    email: Optional[str] = None

    model_config = ConfigDict(from_attributes=True)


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
    model_config = ConfigDict(from_attributes=True)


# --- OTP Models ---
class OTPPayload(BaseModel):
    email: str
    otp: str

# --- Reset Password Models ---
class RequestResetPayload(BaseModel):
    email: str

class ResetPasswordPayload(BaseModel):
    token: str
    new_password: str

