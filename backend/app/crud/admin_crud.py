import mysql.connector
from mysql.connector import Error
import os
import random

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
                    s.section_id, s.crn, s.subject, s.section_number, s.course_name,
                    u.first_name as instructor_first, u.last_name as instructor_last,
                    s.instructor_id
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
            print(f"❌ PRODUCTION LIMIT: Cannot create admin {email}.")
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
    params = []

    # Apply filtering
    if filter_by and filter_query and filter_by in allowed_columns:
        query += f" WHERE {filter_by} LIKE %s"
        params.append(f"%{filter_query}%")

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
            cursor.execute(query, tuple(params))
            return cursor.fetchall()
    except Error as e:
        print(f"Error fetching audit logs: {e}")
        return []  # Return empty list on failure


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
