import mysql.connector
from fastapi import APIRouter, Depends, HTTPException, status
from typing import List

from ..core import database
from ..crud import user as user_crud
from ..models import schemas
from ..core import security  # Need generic security for get_current_user
from ..core.security import require_admin  # Need specific security for admin actions

# NOTE: Removed global dependencies=[Depends(require_admin)] so students can access their own sections
# FIX: Removed prefix here because it is already defined in main.py (Centralized Routing)
router = APIRouter()

# === Public/Authenticated User Endpoints ===


@router.get("/{gwid}/sections", response_model=List[schemas.SectionResponse])
def get_student_sections(
    gwid: str,
    current_user: schemas.User = Depends(security.get_current_user),
    db: mysql.connector.MySQLConnection = Depends(database.get_db),
):
    """
    Get all sections a specific student is enrolled in.
    """
    # FIX: Raw SQL returns a dict. Convert to Pydantic Model immediately to support dot-notation.
    if isinstance(current_user, dict):
        current_user = schemas.User(**current_user)

    print(f"\n🔵 DEBUG ROUTER: HIT /api/users/{gwid}/sections")
    print(f"    ├─ Requester: {current_user.email} ({current_user.user_type})")
    print(f"    └─ Target GWID: {gwid}")

    # Security: Users can only view their own sections unless Admin/Instructor
    if current_user.gwid != gwid and current_user.user_type not in [
        "admin",
        "instructor",
    ]:
        print(
            f"🔴 DEBUG ROUTER: Authorization Denied (User {current_user.gwid} tried to access {gwid})"
        )
        raise HTTPException(
            status_code=403, detail="Not authorized to view these sections"
        )

    print("    ├─ Calling CRUD: user_crud.get_user_sections...")
    sections = user_crud.get_user_sections(db, gwid)

    print(f"    ├─ CRUD Returned: {len(sections)} records")
    for s in sections:
        # Debug Log: Show Role and Count to ensure Hybrid Logic works
        print(
            f"       -> Section: {s.get('subject')}-{s.get('section_number')} | Role: {s.get('enrollment_role')} | Students: {s.get('student_count')}"
        )

    print("🟢 DEBUG ROUTER: Returning Response\n")
    return sections if sections else []


# === Admin Management Endpoints (Explicitly Protected) ===


@router.get(
    "/", response_model=List[schemas.User], dependencies=[Depends(require_admin)]
)
def get_all_users(db: mysql.connector.MySQLConnection = Depends(database.get_db)):
    """
    Retrieves a list of all users in the system.
    Requires admin privileges.
    """
    users = user_crud.get_all_users(db)
    # Ensure default fields for Schema compatibility
    for u in users:
        u.setdefault("is_ta", False)
        u.setdefault("permissions", [])
    return users


@router.post(
    "/",
    response_model=schemas.User,
    status_code=status.HTTP_201_CREATED,
    dependencies=[Depends(require_admin)],
)
def create_new_user(
    user: schemas.UserCreate,
    db: mysql.connector.MySQLConnection = Depends(database.get_db),
):
    """
    Creates a new user.
    Requires admin privileges.
    """
    # Logic: user_crud.create_user handles the duplication check internally
    result = user_crud.create_user(
        db,
        user.gwid,
        user.first_name,
        user.last_name,
        user.email,
        user.user_type,
        user.password,
    )

    if not result["success"]:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=result["message"],
        )

    # Return constructed object matching schemas.User exactly
    return {
        "gwid": user.gwid,
        "email": user.email,
        "first_name": user.first_name,
        "last_name": user.last_name,
        "user_type": user.user_type,
        "is_ta": False,  # Required by Schema
        "permissions": [],  # Required by Schema
    }


@router.put(
    "/{user_gwid}", response_model=schemas.User, dependencies=[Depends(require_admin)]
)
def update_existing_user(
    user_gwid: str,
    user_update: schemas.UserUpdate,
    db: mysql.connector.MySQLConnection = Depends(database.get_db),
):
    """
    Updates a user's information by their GWID.
    Requires admin privileges.
    """
    # Convert Pydantic model to dict, excluding None values
    update_data = user_update.dict(exclude_unset=True)

    result = user_crud.update_user_details(db, user_gwid, update_data)

    if not result["success"]:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=result["message"],
        )

    # Fetch updated user to return compliant response
    updated_user = user_crud.get_user_by_gwid(db, user_gwid)
    if not updated_user:
        raise HTTPException(status_code=404, detail="User not found after update")

    return updated_user


@router.delete(
    "/{user_gwid}",
    status_code=status.HTTP_204_NO_CONTENT,
    dependencies=[Depends(require_admin)],
)
def delete_existing_user(
    user_gwid: str, db: mysql.connector.MySQLConnection = Depends(database.get_db)
):
    """
    Deletes a user by their GWID.
    Requires admin privileges.
    """
    result = user_crud.delete_user(db, gwid=user_gwid)
    if not result["success"]:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND, detail=result["message"]
        )
    return None
