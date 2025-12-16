from fastapi import APIRouter, Depends, HTTPException
import os
from ..crud import user_crud
from ..schemas import UserCreate, UserUpdate
from ..database import get_db

router = APIRouter(
    prefix="/api/admin/users",
    tags=["Admin - User Management"],
)

# ✅ INDUSTRY STANDARD: Only check for development
# Everything else (production, staging, testing, etc.) is treated as production-like
IS_DEV = os.getenv("JEGA_ENV") == "development"
PRODUCTION_ADMIN_GWIDS = {"G49871837", "G33870729", "G28681910", "G26778511"}


@router.get("/")
def get_all_users(db=Depends(get_db)):
    """Fetches a list of all users in the system."""
    users = user_crud.get_all_users(conn=db)
    return users


@router.post("/", status_code=201)
def create_new_user(user: UserCreate, db=Depends(get_db)):
    """
    Creates a new user account.

    Industry Standard: In production, prevent creating admin users.
    Only the 4 hardcoded admin accounts are allowed in production.
    """
    if user.user_type not in ["student", "instructor", "admin"]:
        raise HTTPException(status_code=400, detail="Invalid user_type specified.")

    # Production Protection: No new admin accounts
    if not IS_DEV and user.user_type == "admin":
        raise HTTPException(
            status_code=403,
            detail="Cannot create admin users in production mode. "
            "Only the 4 system administrator accounts are permitted.",
        )

    # Protect the production admin GWIDs from being reused
    if user.gwid in PRODUCTION_ADMIN_GWIDS:
        raise HTTPException(
            status_code=409,
            detail=f"GWID {user.gwid} is reserved for system administrators. "
            "Please use a different GWID.",
        )

    result = user_crud.create_user(
        conn=db,
        gwid=user.gwid,
        first_name=user.first_name,
        last_name=user.last_name,
        email=user.email,
        user_type=user.user_type,
        password=user.password,
    )
    if not result["success"]:
        raise HTTPException(status_code=409, detail=result["message"])
    return result


@router.put("/{user_gwid}")
def update_user(user_gwid: str, user_update: UserUpdate, db=Depends(get_db)):
    """
    Updates an existing user's details.

    Industry Standard: In production, protect system admin accounts.
    """
    update_data = user_update.dict(exclude_unset=True)

    if "user_type" in update_data and update_data["user_type"] not in [
        "student",
        "instructor",
        "admin",
    ]:
        raise HTTPException(status_code=400, detail="Invalid user_type specified.")

    # Production Protection: Can't modify system admin accounts
    if user_gwid in PRODUCTION_ADMIN_GWIDS and not IS_DEV:
        raise HTTPException(
            status_code=403,
            detail=f"Cannot modify system administrator account {user_gwid} in production mode.",
        )

    # Production Protection: Can't promote to admin
    if (
        "user_type" in update_data
        and update_data["user_type"] == "admin"
        and not IS_DEV
    ):
        raise HTTPException(
            status_code=403,
            detail="Cannot promote users to administrator in production mode. "
            "Only the 4 system administrators are permitted.",
        )

    result = user_crud.update_user_details(
        conn=db, gwid=user_gwid, update_data=update_data
    )
    if not result["success"]:
        status_code = 404 if "not found" in result["message"] else 409
        raise HTTPException(status_code=status_code, detail=result["message"])
    return result


@router.delete("/{user_gwid}")
def delete_existing_user(user_gwid: str, db=Depends(get_db)):
    """
    Deletes a user account.

    Industry Standard: Never delete system admin accounts in production.
    """
    # Never delete system admin accounts
    if user_gwid in PRODUCTION_ADMIN_GWIDS:
        raise HTTPException(
            status_code=403,
            detail=f"Cannot delete system administrator account {user_gwid}. "
            "These accounts are required for system operation.",
        )

    result = user_crud.delete_user(conn=db, gwid=user_gwid)
    if not result["success"]:
        raise HTTPException(status_code=404, detail=result["message"])
    return result


@router.get("/system-status")
def get_system_status(db=Depends(get_db)):
    """
    Returns system status including environment mode and admin accounts.
    Useful for frontend to conditionally show/hide admin features.
    """
    with db.cursor(dictionary=True) as cursor:
        cursor.execute(
            """
            SELECT gwid, email, first_name, last_name, role 
            FROM users 
            WHERE role = 'admin'
            ORDER BY gwid
        """
        )
        admin_users = cursor.fetchall()

    return {
        "environment": "development" if IS_DEV else "production",
        "is_development": IS_DEV,
        "admin_users": admin_users,
        "production_admin_count": 4,
        "notes": (
            {
                "development": "Full flexibility: Create/update/delete any user type",
                "production": "Protected: Only 4 system admins, no new admins allowed",
            }
            if not IS_DEV
            else {"development": "Development mode: All features enabled for testing"}
        ),
    }
