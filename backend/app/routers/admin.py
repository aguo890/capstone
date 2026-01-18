# backend\app\routers\admin.py
import os
from typing import List, Optional, Any
from fastapi import APIRouter, Depends, HTTPException, Query, Request, status
from fastapi.responses import JSONResponse
import mysql.connector

from ..core import database
from ..crud import user_crud
from ..crud import admin_crud
from ..crud import section_crud  # <--- ADDED
from ..models import schemas
from ..core.database import get_db  # <--- ADDED
from ..core.security import require_admin

# No changes needed here if it matches the above, but ensure
# require_admin is imported correctly from ..core.security
# The prefix is handled by main.py (app.include_router).
# Removing it here prevents the "Double-Prefix" bug.
router = APIRouter(
    tags=["Admin"],
    dependencies=[Depends(require_admin)],
)

# === System & Data Endpoints ===


@router.get("/system-status", response_model=schemas.SystemHealthStats)
def get_system_status(db: mysql.connector.MySQLConnection = Depends(database.get_db)):
    """
    Provides a snapshot of system-wide statistics.
    Requires admin privileges.
    """
    return admin_crud.get_system_status(db)


@router.delete("/sections/{section_id}")
def delete_section(section_id: int, db=Depends(get_db)):
    """
    ADMIN ACTION: Deletes a section and all associated files/enrollments.
    """
    result = section_crud.delete_section_fully(db, section_id)
    if not result["success"]:
        raise HTTPException(status_code=500, detail=result["message"])
    return {"message": result["message"]}


@router.get("/audit-logs", response_model=dict)
def get_audit_logs(
    db: mysql.connector.MySQLConnection = Depends(database.get_db),
    skip: int = 0,
    limit: int = 100,
    sort_by: Optional[str] = Query(None, description="Sort by column name"),
    sort_dir: Optional[str] = Query(
        "desc", description="Sort direction: 'asc' or 'desc'"
    ),
    filter_by: Optional[str] = Query(None, description="Filter by column name"),
    filter_query: Optional[str] = Query(None, description="Filter query string"),
    actor_gwid: Optional[str] = Query(None, description="Filter by actor GWID"),
    action_type: Optional[str] = Query(None, description="Filter by action type"),
    start_date: Optional[str] = Query(None, description="Start date (YYYY-MM-DD)"),
    end_date: Optional[str] = Query(None, description="End date (YYYY-MM-DD)"),
):
    """
    Retrieves audit logs with optional sorting and filtering.
    Returns paginated response with total count.
    """
    result = admin_crud.get_audit_logs(
        db,
        skip=skip,
        limit=limit,
        sort_by=sort_by,
        sort_dir=sort_dir,
        filter_by=filter_by,
        filter_query=filter_query,
        actor_gwid=actor_gwid,
        action_type=action_type,
        start_date=start_date,
        end_date=end_date,
    )

    return result


@router.get("/data/{table_name}", response_model=List[dict[str, Any]])
def get_table_data(
    table_name: str, db: mysql.connector.MySQLConnection = Depends(database.get_db)
):
    """
    ADMIN: Fetches raw data from whitelisted tables for the Data Explorer.
    """
    # Security: Whitelist tables to prevent arbitrary table access
    ALLOWED_TABLES = [
        "active_connections",
        "audit_logs",
        "devices",
        "enrollments",
        "layout_tables",
        "sections",
        "shared_files",
        "users",
    ]
    if table_name not in ALLOWED_TABLES:
        raise HTTPException(
            status_code=404, detail="Table not found or access is denied."
        )

    return admin_crud.get_dynamic_table_data(db, table_name)


@router.get("/data-explorer")
def get_data_explorer_data(
    db: mysql.connector.MySQLConnection = Depends(database.get_db),
):
    """
    DEPRECATED/Placeholder: Provides data for administrative charts.
    Requires admin privileges.
    """
    try:
        with db.cursor() as cursor:
            cursor.execute("SELECT COUNT(*) FROM users")
            user_count = cursor.fetchone()[0]
            cursor.execute("SELECT COUNT(*) FROM sections")
            section_count = cursor.fetchone()[0]
            db.commit()  # Ensure transaction is closed if any
            return {
                "user_count": user_count,
                "section_count": section_count,
                "active_simulations": 0,  # Placeholder
            }
    except Exception as e:
        print(f"Error in get_data_explorer_data: {e}")
        raise HTTPException(status_code=500, detail="Error fetching explorer data.")


# === User Management Endpoints ===


@router.get("/users", response_model=List[schemas.User])
@router.get("/users", response_model=List[schemas.User])
def read_users(
    role: Optional[str] = Query(None, description="Filter users by role (e.g., 'instructor')"),
    db: mysql.connector.MySQLConnection = Depends(database.get_db)
):
    """
    ADMIN: Retrieves a list of all users.
    Optionally filter by role.
    """
    if role:
        users = user_crud.get_users_by_role(db, role)
    else:
        users = user_crud.get_all_users(db)
    return users


@router.post("/users", response_model=schemas.UserCreationResponse)
def create_user(
    user: schemas.UserCreate,
    db: mysql.connector.MySQLConnection = Depends(database.get_db),
    admin_user: dict = Depends(require_admin),
):
    """
    ADMIN: Creates a new user.
    """
    actor_gwid = admin_user.get("gwid")
    actor_email = admin_user.get("email")
    result = user_crud.create_user(
        db,
        user.gwid,
        user.first_name,
        user.last_name,
        user.email,
        user.user_type,
        user.password,
        actor_gwid=actor_gwid,
        actor_email=actor_email,
    )

    if not result["success"]:
        raise HTTPException(status_code=400, detail=result["message"])

    db.commit()
    return result


@router.put("/users/{gwid}", response_model=schemas.GenericResponse)
def update_user(
    gwid: str,
    user_update: schemas.UserUpdate,
    db: mysql.connector.MySQLConnection = Depends(database.get_db),
    admin_user: dict = Depends(require_admin),
):
    """
    ADMIN: Updates a user's information.
    """
    actor_gwid = admin_user.get("gwid")
    actor_email = admin_user.get("email")

    update_data = user_update.dict(exclude_unset=True)
    result = user_crud.update_user_details(
        db, gwid, update_data, actor_gwid=actor_gwid, actor_email=actor_email
    )
    if not result["success"]:
        raise HTTPException(status_code=404, detail=result["message"])

    db.commit()
    return result


@router.put("/users/{gwid}/role", response_model=schemas.GenericResponse)
def update_user_role(
    gwid: str,
    role_update: schemas.UserRoleUpdate,
    db: mysql.connector.MySQLConnection = Depends(database.get_db),
    admin_user: dict = Depends(require_admin),
):
    """
    ADMIN: Updates a user's role (e.g., promote to TA).
    """
    actor_gwid = admin_user.get("gwid")
    actor_email = admin_user.get("email")
    target_role = role_update.user_type

    db_role = target_role
    if target_role.upper() == "TA":
        db_role = "instructor"

    update_data = {"user_type": db_role}
    result = user_crud.update_user_details(
        db, gwid, update_data, actor_gwid=actor_gwid, actor_email=actor_email
    )
    if not result["success"]:
        raise HTTPException(status_code=404, detail=result["message"])

    db.commit()
    return result


# === Critical Admin Actions (System Reset) ===


@router.post("/actions/purge-all-files", response_model=schemas.GenericResponse)
def purge_all_files(
    admin_user: dict = Depends(require_admin),
    db: mysql.connector.MySQLConnection = Depends(get_db),
):
    """
    ADMIN ACTION: PERMANENTLY deletes all instructor-uploaded files and
    student submissions from both the filesystem and the database.
    This is a destructive, system-wide operation.
    """
    actor_gwid = admin_user.get("gwid")
    if not actor_gwid:
        raise HTTPException(status_code=401, detail="Could not identify admin actor.")

    result = admin_crud.purge_all_system_files(db, actor_gwid)
    if not result["success"]:
        raise HTTPException(status_code=500, detail=result["message"])

    return result


@router.post("/system-reset")
def system_reset_db(
    admin_user: dict = Depends(require_admin),
    db: mysql.connector.MySQLConnection = Depends(database.get_db),
):
    """
    PERMANENTLY wipes all non-core data and retains only core admins.
    """
    try:
        actor_gwid = admin_user.get("gwid")
        print(f"DEBUG: SYSTEM RESET: Actor GWID from admin_user: {actor_gwid}")

        if not actor_gwid:
            print("❌ SYSTEM RESET: No actor_gwid found in admin_user")
            raise HTTPException(status_code=401, detail="Not authenticated")

        result = admin_crud.system_reset_to_production_state(db, actor_gwid)
        db.commit()

        admin_count = result.get("admin_users_retained", 0)

        return JSONResponse(
            status_code=status.HTTP_200_OK,
            content={
                "success": True,
                "message": f"System database reset successful. Retained {admin_count} production admins.",
                "details": result,
            },
        )
    except Exception as e:
        db.rollback()
        print(f"❌ SYSTEM RESET ERROR in router: {str(e)}")
        import traceback

        traceback.print_exc()
        raise HTTPException(status_code=500, detail=f"System reset failed: {e}")


@router.delete("/users/{gwid}", response_model=schemas.GenericResponse)
def delete_user(
    gwid: str,
    admin_user: dict = Depends(require_admin),
    db: mysql.connector.MySQLConnection = Depends(database.get_db),
):
    """
    ADMIN: Deletes a user.
    """
    actor_gwid = admin_user.get("gwid")
    actor_email = admin_user.get("email")
    result = user_crud.delete_user(
        db, gwid, actor_gwid=actor_gwid, actor_email=actor_email
    )
    if not result["success"]:
        raise HTTPException(status_code=404, detail=result["message"])

    db.commit()
    return result
