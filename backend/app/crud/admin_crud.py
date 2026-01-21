# backend\app\crud\admin_crud.py

import mysql.connector
from mysql.connector import Error
import os
import random
import shutil
from pathlib import Path
from fastapi import HTTPException
import sys
from datetime import datetime

# --- ANALYTICS & STATS ---


def get_system_status(conn):
    """
    Aggregates high-level system metrics (Users, Sections, Sessions, Storage).
    """
    if not conn:
        return None
    try:
        with conn.cursor(dictionary=True) as cursor:
            query = """
                SELECT 
                    (SELECT COUNT(*) FROM users WHERE role='student') as count_students,
                    (SELECT COUNT(*) FROM users WHERE role='instructor') as count_instructors,
                    (SELECT COUNT(*) FROM users WHERE role='admin') as count_admins,
                    (SELECT COUNT(DISTINCT user_id) FROM enrollments WHERE role='ta') as count_tas,
                    (SELECT COUNT(*) FROM sections) as active_sections,
                    (SELECT COUNT(*) FROM active_connections WHERE is_active=1) as online_sessions,
                    (SELECT COUNT(*) FROM devices) as total_devices,
                    (SELECT COALESCE(SUM(file_size), 0) FROM shared_files) as storage_bytes
            """
            cursor.execute(query)
            return cursor.fetchone()
    except Error:
        return None


def get_all_sections_with_instructor_names(conn):
    """
    Fetches all sections and joins with the users table to get instructor names.
    This provides the rich data needed by the Admin UI.
    """
    try:
        with conn.cursor(dictionary=True) as cursor:
            query = """
                SELECT 
                    s.section_id, 
                    s.crn, 
                    s.subject, 
                    s.section_number, 
                    s.course_name,
                    u.first_name as instructor_first, u.last_name as instructor_last,
                    s.instructor_id,
                    (SELECT COUNT(*) FROM enrollments en WHERE en.section_id = s.section_id AND en.role = 'student') as student_count
                FROM sections s
                JOIN users u ON s.instructor_id = u.gwid
                ORDER BY s.course_name, s.section_number
            """
            cursor.execute(query)
            return cursor.fetchall()
    except Error as e:
        print(f"Error fetching sections with instructor names: {e}")
        return []


def get_dynamic_table_data(conn, table_name: str):
    """
    Fetches raw table data for the Admin Data Explorer.
    Handles the 'sections' table as a special case to include instructor names.
    """
    if not conn:
        return []

    # Special handling for sections to provide richer data to the UI
    if table_name == "sections":
        return get_all_sections_with_instructor_names(conn)

    try:
        with conn.cursor(dictionary=True) as cursor:
            # f-string is safe here because table_name is strictly validated in the router
            query = f"SELECT * FROM {table_name} LIMIT 100"
            cursor.execute(query)
            return cursor.fetchall()
    except Error as e:
        print(f"Dynamic Table Error ({table_name}): {e}")
        return []


# --- ADMIN USER MANAGEMENT ---


def count_admin_users(conn):
    """Returns total number of admins (used for Production limits)."""
    try:
        with conn.cursor() as cursor:
            cursor.execute("SELECT COUNT(*) FROM users WHERE role = 'admin'")
            res = cursor.fetchone()
            return res[0] if res else 0
    except Error:
        return 0


def create_production_admin(
    conn, email, first_name, last_name, hashed_password, user_type="admin", is_dev=False
):
    """
    Creates an admin user. Enforces 4-Admin Limit in Production.
    """
    env = os.getenv("JEGA_ENV", "development")
    is_development = (env == "development") or is_dev

    if not is_development:
        if count_admin_users(conn) >= 4:
            print(f"PRODUCTION LIMIT: Cannot create admin {email}.")
            return None

    try:
        with conn.cursor() as cursor:
            gwid = f"G{random.randint(1000000, 9999999)}"
            cursor.execute(
                "INSERT INTO users (gwid, email, password, first_name, last_name, role) VALUES (%s, %s, %s, %s, %s, %s)",
                (gwid, email, hashed_password, first_name, last_name, user_type),
            )
            conn.commit()
            return gwid
    except Error as e:
        conn.rollback()
        print(f"Error creating admin {email}: {e}")
        return None


# --- AUDIT LOGGING ---


def get_audit_logs(
    conn,
    skip: int = 0,
    limit: int = 100,
    sort_by: str = None,
    sort_dir: str = "desc",
    filter_by: str = None,
    filter_query: str = None,
    actor_gwid: str = None,
    action_type: str = None,
    start_date: str = None,
    end_date: str = None,
):
    """
    Retrieves audit logs from the database with dynamic sorting and filtering.
    """
    # Whitelist of columns to prevent SQL injection
    allowed_columns = [
        "id",
        "actor_gwid",
        "target_gwid",
        "action_type",
        "created_at",
    ]

    query = "SELECT id, actor_gwid, target_gwid, action_type, details, created_at FROM audit_logs"
    count_query = "SELECT COUNT(*) FROM audit_logs"
    params = []
    conditions = []

    # Apply filtering by column if provided
    if filter_by and filter_query and filter_by in allowed_columns:
        conditions.append(f"{filter_by} LIKE %s")
        params.append(f"%{filter_query}%")

    # Apply actor_gwid filter if provided
    if actor_gwid:
        conditions.append("actor_gwid = %s")
        params.append(actor_gwid)

    # Apply action_type filter if provided
    if action_type:
        conditions.append("action_type = %s")
        params.append(action_type)

    # Apply date range filtering if provided
    if start_date:
        conditions.append("DATE(created_at) >= %s")
        params.append(start_date)

    if end_date:
        conditions.append("DATE(created_at) <= %s")
        params.append(end_date)

    # Build WHERE clause if we have conditions
    if conditions:
        where_clause = " WHERE " + " AND ".join(conditions)
        query += where_clause
        count_query += where_clause

    # Apply sorting
    if sort_by and sort_by in allowed_columns:
        direction = "DESC" if sort_dir and sort_dir.lower() == "desc" else "ASC"
        query += f" ORDER BY {sort_by} {direction}"
    else:
        query += " ORDER BY created_at DESC"  # Default sort

    # Apply pagination
    query += " LIMIT %s OFFSET %s"
    params.extend([limit, skip])

    try:
        with conn.cursor(dictionary=True) as cursor:
            # First, get total count
            cursor.execute(count_query, tuple(params[:-2] if len(params) > 2 else ()))
            total = cursor.fetchone()["COUNT(*)"]

            # Then get paginated results
            cursor.execute(query, tuple(params))
            logs = cursor.fetchall()

            return {
                "success": True,
                "data": logs,
                "total": total,
                "skip": skip,
                "limit": limit,
            }
    except Error as e:
        print(f"Error fetching audit logs: {e}")
        return {
            "success": False,
            "data": [],
            "total": 0,
            "skip": skip,
            "limit": limit,
            "error": str(e),
        }


def get_audit_logs_count(
    conn,
    filter_by: str = None,
    filter_query: str = None,
    actor_gwid: str = None,
    action_type: str = None,
    start_date: str = None,
    end_date: str = None,
):
    """
    Returns the total count of audit logs for the given filters.
    """
    # Whitelist of columns for filter_by
    allowed_columns = [
        "id",
        "actor_gwid",
        "target_gwid",
        "action_type",
        "created_at",
    ]

    query = "SELECT COUNT(*) as count FROM audit_logs"
    conditions = []
    params = []

    # Apply filtering by column if provided
    if filter_by and filter_query and filter_by in allowed_columns:
        conditions.append(f"{filter_by} LIKE %s")
        params.append(f"%{filter_query}%")

    # Apply actor_gwid filter if provided
    if actor_gwid:
        conditions.append("actor_gwid = %s")
        params.append(actor_gwid)

    # Apply action_type filter if provided
    if action_type:
        conditions.append("action_type = %s")
        params.append(action_type)

    # Apply date range filtering if provided
    if start_date:
        conditions.append("DATE(created_at) >= %s")
        params.append(start_date)

    if end_date:
        conditions.append("DATE(created_at) <= %s")
        params.append(end_date)

    # Build WHERE clause if we have conditions
    if conditions:
        where_clause = " WHERE " + " AND ".join(conditions)
        query += where_clause

    try:
        with conn.cursor(dictionary=True) as cursor:
            cursor.execute(query, tuple(params))
            result = cursor.fetchone()
            return result["count"] if result else 0
    except Error as e:
        print(f"Error counting audit logs: {e}")
        return 0


def log_audit_action(
    conn,
    actor_gwid: str,
    action_type: str,
    target_gwid: str = None,
    details: str = None,
):
    """
    Logs administrative or critical actions to the audit_logs table.

    CRITICAL CHANGE: This function now relies on the calling function (e.g., user_crud.create_user)
    to handle the transaction commit, ensuring consistency between the action and its log.
    """
    if not conn:
        return
    try:
        final_actor = actor_gwid if actor_gwid else "SYSTEM"
        # CORRECTED: Table name must be the plural 'audit_logs' to match the schema.
        query = "INSERT INTO audit_logs (actor_gwid, target_gwid, action_type, details) VALUES (%s, %s, %s, %s)"
        with conn.cursor() as cursor:
            cursor.execute(query, (final_actor, target_gwid, action_type, details))
        # conn.commit() is REMOVED. Calling function must commit.
    except Error as e:
        print(f"AUDIT LOG FAILURE: {e}")


def system_reset_to_production_state(conn, actor_gwid: str):
    """
    Wipes all non-core data: users (excluding admin), sections, files, and enrollments.
    Physically removes all uploaded files.
    """
    # Write debug to a file WITH UTF-8 ENCODING
    debug_file = "debug_system_reset.log"
    with open(debug_file, "a", encoding="utf-8") as f:
        f.write(f"\n{'='*50}\n")
        f.write(
            f"DEBUG: SYSTEM RESET STARTED by actor_gwid: {actor_gwid}\n"
        )  # REMOVE 🔍
        f.write(f"Timestamp: {datetime.now().isoformat()}\n")
        f.write(f"Current working directory: {os.getcwd()}\n")

    print(
        f"DEBUG: SYSTEM RESET STARTED by actor_gwid: {actor_gwid}", file=sys.stderr
    )  # REMOVE 🔍
    sys.stderr.flush()

    # Path starts at: backend/app/crud/admin_crud.py
    # .parent -> crud/
    # .parent -> app/
    UPLOAD_DIRECTORY = (
        Path(__file__).resolve().parent.parent / "data" / "instructor_files"
    )
    STUD_UPLOAD_DIRECTORY = (
        Path(__file__).resolve().parent.parent / "data" / "student_submissions"
    )

    print(f"DEBUG: Upload directory: {UPLOAD_DIRECTORY}")  # REMOVE 🔍
    print(f"DEBUG: Student upload directory: {STUD_UPLOAD_DIRECTORY}")  # REMOVE 🔍
    print(
        f"DEBUG: Directories exist - UPLOAD: {os.path.exists(UPLOAD_DIRECTORY)}, STUDENT: {os.path.exists(STUD_UPLOAD_DIRECTORY)}"  # REMOVE 🔍
    )

    try:
        print(
            f"DEBUG: Database connection valid: {conn.is_connected() if hasattr(conn, 'is_connected') else 'Unknown'}"  # REMOVE 🔍
        )
        with conn.cursor() as cursor:
            # 1. First, get the count of admin users before deletion
            cursor.execute("SELECT COUNT(*) FROM users WHERE role = 'admin'")
            admin_count = cursor.fetchone()[0]

            # 2. Delete Non-Admin Users (Students/Instructors/TAs)
            user_delete_query = "DELETE FROM users WHERE role NOT IN ('admin')"
            cursor.execute(user_delete_query)
            deleted_users = cursor.rowcount

            # 3. Clear all major tables associated with non-admin data
            cursor.execute("DELETE FROM sections")
            deleted_sections = cursor.rowcount
            cursor.execute("DELETE FROM active_connections")
            cursor.execute("DELETE FROM shared_files")

            # 3. Log the action
            log_audit_action(
                conn=conn,
                actor_gwid=actor_gwid,
                action_type="SYSTEM_RESET",
                details=f"Wiped {deleted_users} non-admin users, {deleted_sections} sections, and all file records.",
            )

            # 4. Commit DB changes
            conn.commit()

            # 5. Physical File Cleanup
            fs_count = 0
            for d in [UPLOAD_DIRECTORY, STUD_UPLOAD_DIRECTORY]:
                print(f"DEBUG: Cleaning directory: {d}")  # REMOVE 🔍
                if os.path.exists(d):
                    try:
                        items = os.listdir(d)
                        print(f"DEBUG: Found {len(items)} items in {d}")  # REMOVE 🔍
                        for filename in items:
                            file_path = os.path.join(d, filename)
                            try:
                                if os.path.isfile(file_path) or os.path.islink(
                                    file_path
                                ):
                                    print(
                                        f"DEBUG: Deleting file: {file_path}"
                                    )  # REMOVE 🔍
                                    os.unlink(file_path)
                                    fs_count += 1
                                elif os.path.isdir(file_path):
                                    print(
                                        f"DEBUG: Deleting directory: {file_path}"
                                    )  # REMOVE 🔍
                                    shutil.rmtree(file_path)
                                    fs_count += 1
                            except Exception as e:
                                print(
                                    f"ERROR: Failed to delete {file_path}: {e}"
                                )  # REMOVE ❌
                                # Continue with other files
                    except Exception as e:
                        print(f"ERROR: Failed to list directory {d}: {e}")  # REMOVE ❌
                        # Continue with other directories
                else:
                    print(f"DEBUG: Directory does not exist: {d}")  # REMOVE 🔍

        return {
            "status": "success",
            "admin_users_retained": admin_count,
            "db_users_deleted": deleted_users,
            "db_sections_deleted": deleted_sections,
            "fs_items_cleared": fs_count,
        }

    except Error as e:
        conn.rollback()
        import traceback

        error_details = traceback.format_exc()
        print(f"ERROR: SYSTEM RESET ERROR: {str(e)}")  # REMOVE ❌
        print(f"Full traceback:\n{error_details}")

        # Log additional context
        print(
            f"DEBUG: Environment: JEGA_ENV={os.getenv('JEGA_ENV', 'not set')}"
        )  # REMOVE 🔍
        print(f"DEBUG: Upload directory path: {UPLOAD_DIRECTORY}")  # REMOVE 🔍
        print(
            f"DEBUG: Student upload directory path: {STUD_UPLOAD_DIRECTORY}"
        )  # REMOVE 🔍
        print(
            f"DEBUG: Directory exists - UPLOAD_DIRECTORY: {os.path.exists(UPLOAD_DIRECTORY)}"  # REMOVE 🔍
        )
        print(
            f"DEBUG: Directory exists - STUD_UPLOAD_DIRECTORY: {os.path.exists(STUD_UPLOAD_DIRECTORY)}"  # REMOVE 🔍
        )

        raise HTTPException(
            status_code=500, detail=f"Database error during system reset: {str(e)}"
        )


def purge_all_system_files(db: mysql.connector.MySQLConnection, actor_gwid: str):
    """
    PERMANENTLY DELETES ALL INSTRUCTOR-SHARED AND STUDENT-SUBMITTED FILES.
    1. Deletes all files and subdirectories from the filesystem.
    2. Truncates the shared_files table in the database.
    3. Logs the action to the audit trail.
    """
    # Define paths relative to the app directory
    base_data_dir = Path(__file__).resolve().parent.parent / "data"
    instructor_dir = base_data_dir / "instructor_files"
    student_dir = base_data_dir / "student_submissions"

    deleted_file_count = 0
    deleted_dir_count = 0

    try:
        # --- 1. Filesystem Purge ---
        for dir_path in [instructor_dir, student_dir]:
            if not dir_path.exists():
                print(f"INFO: Directory not found, skipping: {dir_path}")
                continue

            # Iterate over a copy of the list of items to avoid issues with directory changes
            for item in os.listdir(dir_path):
                item_path = dir_path / item
                if item_path.is_dir():
                    shutil.rmtree(item_path)
                    deleted_dir_count += 1
                else:
                    os.remove(item_path)
                    deleted_file_count += 1

        # --- 2. Database Purge ---
        with db.cursor() as cursor:
            cursor.execute("SELECT COUNT(*) FROM shared_files")
            db_record_count = cursor.fetchone()[0]

            # Use TRUNCATE for efficiency on large tables
            cursor.execute("TRUNCATE TABLE shared_files")

            # --- 3. Audit Log ---
            log_audit_action(
                db,
                "ADMIN",
                "PURGE_ALL_FILES",
                actor_gwid,
                f"Purged all system files. Filesystem: {deleted_file_count} files and {deleted_dir_count} directories deleted. Database: {db_record_count} records deleted.",
            )
            db.commit()

        return {
            "success": True,
            "message": f"Successfully purged all {db_record_count} file records and associated filesystem data.",
        }

    except (OSError, Error) as e:
        db.rollback()
        error_message = f"Failed during system-wide file purge: {e}"
        print(f"❌ {error_message}")
        # Log the failure attempt
        log_audit_action(
            db, "ADMIN", "PURGE_ALL_FILES_FAILED", actor_gwid, error_message
        )
        db.commit()
        return {"success": False, "message": error_message}
