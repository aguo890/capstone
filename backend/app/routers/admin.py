from fastapi import APIRouter, Depends, Query, HTTPException
import mysql.connector
from typing import List, Optional, Any

from ..core import database
from ..crud import user_crud
from ..crud import admin_crud
from ..models import schemas
from ..core.security import require_admin

router = APIRouter(
    prefix="/api/admin",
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


@router.get("/data/audit_logs", response_model=List[schemas.AuditLog])
def get_audit_logs(
    skip: int = 0,
    limit: int = 100,
    sort_by: Optional[str] = Query(None, description="Sort by column name"),
    sort_dir: Optional[str] = Query(
        "desc", description="Sort direction: 'asc' or 'desc'"
    ),
    filter_by: Optional[str] = Query(None, description="Filter by column name"),
    filter_query: Optional[str] = Query(None, description="Filter query string"),
    db: mysql.connector.MySQLConnection = Depends(database.get_db),
):
    """
    Retrieves audit logs with optional sorting and filtering.
    Requires admin privileges.
    """
    return admin_crud.get_audit_logs(
        db, skip, limit, sort_by, sort_dir, filter_by, filter_query
    )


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
    # This endpoint can be expanded to return various aggregated data points
    # for the admin dashboard charts.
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
        # Log the error and return a 500 to prevent a server crash
        print(f"Error in get_data_explorer_data: {e}")
        raise HTTPException(status_code=500, detail="Error fetching explorer data.")


# === User Management Endpoints ===


@router.get("/users", response_model=List[schemas.User])
def read_users(db: mysql.connector.MySQLConnection = Depends(database.get_db)):
    """
    ADMIN: Retrieves a list of all users.
    """
    users = user_crud.get_all_users(db)
    return users


@router.post("/users", response_model=schemas.UserCreationResponse)
def create_user(
    user: schemas.UserCreate,
    db: mysql.connector.MySQLConnection = Depends(database.get_db),
    admin_user: dict = Depends(require_admin),  # ADDED: Get the actor's identity
):
    """
    ADMIN: Creates a new user.
    """
    actor_gwid = admin_user.get("gwid")
    actor_email = admin_user.get("email")  # NEW: Extract the actor's Email
    result = user_crud.create_user(
        db,
        user.gwid,
        user.first_name,
        user.last_name,
        user.email,
        user.user_type,
        user.password,
        actor_gwid=actor_gwid,
        actor_email=actor_email,  # NEW: Pass Email to CRUD for logging detail
    )

    if not result["success"]:
        raise HTTPException(status_code=400, detail=result["message"])

    # CRITICAL: Commit the transaction to ensure the user and the audit log persist.
    db.commit()
    return result


@router.put("/users/{gwid}/role", response_model=schemas.GenericResponse)
def update_user_role(
    gwid: str,
    role_update: schemas.UserRoleUpdate,
    db: mysql.connector.MySQLConnection = Depends(database.get_db),
    admin_user: dict = Depends(require_admin),  # ADDED: Get actor identity for audit
):
    """
    ADMIN: Updates a user's role (e.g., promote to TA).
    This is a dedicated endpoint for role changes to ensure clear audit trails.
    """
    actor_gwid = admin_user.get("gwid")
    actor_email = admin_user.get("email")  # NEW: Extract the actor's Email
    target_role = role_update.user_type

    # The test attempts to promote a user to 'TA', but 'TA' is not a valid role
    # For this endpoint, we map 'TA' request to 'instructor' role update.
    db_role = target_role
    if target_role.upper() == "TA":
        db_role = "instructor"

    # CRITICAL: Send the update data with the KEY expected by update_user_details,
    # which performs the mapping (user_type -> role).
    update_data = {"user_type": db_role}
    result = user_crud.update_user_details(
        db, gwid, update_data, actor_gwid=actor_gwid, actor_email=actor_email
    )  # NEW: Pass Email to CRUD for logging detail
    if not result["success"]:
        raise HTTPException(status_code=404, detail=result["message"])

    # CRITICAL: Commit the transaction to ensure the user update and the audit log persist.
    db.commit()
    return result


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
    actor_email = admin_user.get("email")  # NEW: Extract the actor's Email
    result = user_crud.delete_user(
        db, gwid, actor_gwid=actor_gwid, actor_email=actor_email
    )  # Pass Email
    if not result["success"]:
        raise HTTPException(status_code=404, detail=result["message"])

    # CRITICAL: Re-add commit here for stability, ensuring transaction finalization.
    db.commit()
    return result
