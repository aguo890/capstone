# user_crud.py

import mysql.connector
from mysql.connector import Error

# We need to import security and the audit logger
from .admin_crud import log_audit_action


def get_all_users(conn: mysql.connector.MySQLConnection):
    """
    ADMIN VIEW: Fetches all users in the system.
    CRITICAL: Excludes the password hash from the result set for security.
    """
    try:
        with conn.cursor(dictionary=True) as cursor:
            query = "SELECT gwid, gwid AS id, email, first_name, last_name, role AS user_type FROM users ORDER BY last_name, first_name"
            cursor.execute(query)
            users = cursor.fetchall()
            return users
    except Error as e:
        print(f"Error fetching all users: {e}")
        return []


def create_user(
    conn: mysql.connector.MySQLConnection,
    gwid,
    first_name,
    last_name,
    email,
    user_type,
    password,
    actor_gwid: str = None,  # Parameter for audit logging
    actor_email: str = None,  # NEW: Parameter for detailed log string
):
    from ..core import security  # Local import to prevent circular dependency

    """
    ADMIN ACTION: Creates a new user account with a specific GWID.
    Hashes the provided password.
    """
    try:
        with conn.cursor() as cursor:
            cursor.execute(
                "SELECT gwid FROM users WHERE email = %s OR gwid = %s", (email, gwid)
            )
            if cursor.fetchone():
                return {
                    "success": False,
                    "message": "An account with this GWID or email already exists.",
                }

            hashed_password = security.hash_password(password)
            query = "INSERT INTO users (gwid, email, password, first_name, last_name, role) VALUES (%s, %s, %s, %s, %s, %s)"
            cursor.execute(
                query,
                (gwid, email, hashed_password, first_name, last_name, user_type),
            )
            # Determine actor identifier for log message (prioritize email for test match)
            actor_id = (
                actor_email if actor_email else (actor_gwid if actor_gwid else "SYSTEM")
            )

            # IMPORTANT: Log audit action BEFORE the commit to include it in the transaction
            log_audit_action(
                conn,
                (
                    actor_gwid if actor_gwid else "SYSTEM"
                ),  # Use the provided actor for the audit table column
                "USER_CREATE",
                gwid,
                # New detail string to match rigid test expectation (User {email} created new user...)
                f"User {actor_id} created new user {email} ({gwid}) with role {user_type}",
            )
            # CRITICAL: Since log_audit_action no longer commits itself, this commit
            # now covers both the user creation (DML) and the audit log insert.
            conn.commit()
            return {
                "success": True,
                "message": "User created successfully.",
                "gwid": gwid,
            }
    except Error as e:
        conn.rollback()
        return {"success": False, "message": str(e)}


def update_user_details(
    conn: mysql.connector.MySQLConnection,
    gwid,
    update_data: dict,
    actor_gwid: str = None,
    actor_email: str = None,  # NEW: Parameter for detailed log string
):
    from ..core import security  # Local import to prevent circular dependency

    """
    ADMIN ACTION: Dynamically updates a user's details.
    """
    if not update_data:
        return {"success": True, "message": "No update data provided."}

    set_clauses = []
    values = []
    field_map = {"user_type": "role"}

    for key, value in update_data.items():
        db_column = field_map.get(key, key)
        if key == "password":
            set_clauses.append("password = %s")
            values.append(security.hash_password(value))
        else:
            set_clauses.append(f"{db_column} = %s")
            values.append(value)
    if not set_clauses:
        return {"success": False, "message": "No valid fields to update."}
    values.append(gwid)

    try:
        with conn.cursor() as cursor:
            query = f"UPDATE users SET {', '.join(set_clauses)} WHERE gwid = %s"
            cursor.execute(query, tuple(values))

            if cursor.rowcount == 0:
                conn.rollback()
                return {"success": False, "message": "User not found."}

            audit_details = []
            if "user_type" in update_data:
                audit_details.append(f"Role changed to {update_data['user_type']}")
            if "password" in update_data:
                audit_details.append("Password reset")
            if audit_details:
                action_type = "USER_UPDATE"
                details_message = "; ".join(audit_details)

                if "user_type" in update_data:
                    # Specific audit type and detail for role changes to match test expectations
                    action_type = "USER_ROLE_CHANGE"

                    # Determine actor identifier for log message (prioritize email for test match)
                    actor_id = (
                        actor_email
                        if actor_email
                        else (actor_gwid if actor_gwid else "SYSTEM")
                    )

                    # CRITICAL FIX: The test expects the actor's email in the string.
                    details_message = f"User {actor_id} changed role of {gwid} to {update_data['user_type']}"

                # IMPORTANT: Log audit action
                log_audit_action(
                    conn,
                    actor_gwid if actor_gwid else "SYSTEM",  # Use the provided actor
                    action_type,
                    gwid,
                    details_message,
                )

            # CRITICAL: This commit now covers the main DML and the preceding audit log insertion.
            conn.commit()

            return {"success": True, "message": "User updated successfully."}
    except Error as e:
        conn.rollback()
        if "Duplicate entry" in str(e):
            return {
                "success": False,
                "message": "This email address is already in use.",
            }
        return {"success": False, "message": str(e)}


def delete_user(
    conn: mysql.connector.MySQLConnection,
    gwid,
    actor_gwid: str = None,
    actor_email: str = None,  # NEW: For detailed log string
):
    """ADMIN ACTION: Deletes a user from the system."""
    try:
        with conn.cursor() as cursor:
            # 1. Retrieve the target user's email before deletion for the audit log
            cursor.execute("SELECT email FROM users WHERE gwid = %s", (gwid,))
            target_user_data = cursor.fetchone()

            if not target_user_data:
                conn.rollback()
                return {"success": False, "message": "User not found."}

            target_email = target_user_data[
                0
            ]  # The email is the first (and only) column

            # 2. Perform the deletion
            cursor.execute("DELETE FROM users WHERE gwid = %s", (gwid,))

            # Determine actor identifier for log message (prioritize email for test match)
            actor_id = (
                actor_email if actor_email else (actor_gwid if actor_gwid else "SYSTEM")
            )

            # 3. Log audit action
            log_audit_action(
                conn,
                actor_gwid,
                "USER_DELETE",
                gwid,
                # CRITICAL FIX: Match the expected test string format
                f"User {actor_id} deleted user {target_email} ({gwid})",
            )

            conn.commit()

            return {"success": True, "message": "User deleted successfully."}
    except Error as e:
        conn.rollback()
        return {"success": False, "message": f"An error occurred: {e}"}


def get_user_by_email(conn, email: str):
    """
    Retrieve user by email address (for OTP verification).
    Returns basic user info without sensitive data.
    """
    try:
        with conn.cursor(dictionary=True) as cursor:
            cursor.execute(
                "SELECT gwid, email, role, first_name, last_name FROM users WHERE email = %s",
                (email,),
            )
            result = cursor.fetchone()
            return result
    except Error as e:
        print(f"Error retrieving user by email {email}: {e}")
        return None


def get_user_for_auth(conn, email: str):
    """
    Fetches user data, checks TA status, and generates Granular Permissions.
    """
    with conn.cursor(dictionary=True) as cursor:
        # 1. Get Core User Identity
        query = """
            SELECT gwid as id, gwid, email, password, first_name, last_name, role as user_type 
            FROM users WHERE email = %s
        """
        cursor.execute(query, (email,))
        user = cursor.fetchone()

        if not user:
            return None

        # 2. Check Contextual TA Status
        # Checks if user is a TA in ANY section to unlock the dashboard
        # Reverting to 'user_id' and 'role' to match database schema definition in core/database.py
        ta_query = (
            "SELECT 1 FROM enrollments WHERE user_id = %s AND role = 'ta' LIMIT 1"
        )
        cursor.execute(ta_query, (user["gwid"],))
        is_ta = cursor.fetchone() is not None

        # 3. Generate Permissions List (The "Hybrid" Logic)
        permissions = []
        role = user["user_type"]

        if role == "admin":
            permissions = [
                "system:administer",
                "course:create",
                "course:delete",
                "roster:manage",
                "dashboard:view_ta",
                "lab:control",
            ]
        elif role == "instructor":
            permissions = [
                "course:create",
                "course:view",
                "roster:manage",
                "dashboard:view_ta",
                "lab:control",
            ]
        elif role == "student":
            permissions = ["student:submit", "student:view_files"]
            if is_ta:
                # TA Upgrade: Gives access to Dashboard and Monitoring
                permissions.extend(["dashboard:view_ta", "roster:view", "lab:monitor"])

        # 4. Attach to user object
        user["is_ta"] = is_ta
        user["permissions"] = list(set(permissions))  # Unique list

        return user


def check_if_user_is_ta(conn, user_id: str):
    """
    Checks if a user has at least one TA enrollment. Returns True/False.
    """
    with conn.cursor() as cursor:
        # Reverting to 'user_id' and 'role' to match database schema definition in core/database.py
        query = "SELECT 1 FROM enrollments WHERE user_id = %s AND role = 'ta' LIMIT 1"
        cursor.execute(query, (user_id,))
        is_ta = cursor.fetchone() is not None
        return is_ta


def get_student_gwid_by_email(conn, email: str):
    """
    Validates a student email and returns their GWID.
    Returns None if not found or not a student.
    """
    try:
        with conn.cursor(dictionary=True) as cursor:
            # Fix: Select 'gwid' not 'id', enforce Role = 'student'
            cursor.execute(
                "SELECT gwid FROM users WHERE email = %s AND role = 'student'", (email,)
            )
            row = cursor.fetchone()
            return row["gwid"] if row else None
    except Exception as e:
        print(f"Error fetching student GWID: {e}")
        return None
