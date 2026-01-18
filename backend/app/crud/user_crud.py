# user_crud.py

import mysql.connector
from mysql.connector import Error

# We need to import security and the audit logger
from .admin_crud import log_audit_action

from ..services import ldap_control

# --- LDAP TOGGLE --- (For development/testing environments)
# Set to True to enable LDAP authentication
TOGGLE_LDAP = True


def get_all_users(conn: mysql.connector.MySQLConnection):
    """
    ADMIN VIEW: Fetches all users in the system.
    CRITICAL: Excludes the password hash from the result set for security.
    """
    try:
        with conn.cursor(dictionary=True) as cursor:
            # FIX: Removed 'gwid AS id'. Schema expects 'gwid'.
            query = "SELECT gwid, email, first_name, last_name, role AS user_type FROM users ORDER BY last_name, first_name"
            cursor.execute(query)
            users = cursor.fetchall()
            return users
    except Error as e:
        print(f"Error fetching all users: {e}")
        return []


def get_users_by_role(conn: mysql.connector.MySQLConnection, role: str):
    """
    ADMIN VIEW: Fetches users filtered by their role (e.g., 'instructor').
    """
    try:
        with conn.cursor(dictionary=True) as cursor:
            # FIX: Alias role as user_type to match Pydantic schema
            query = "SELECT gwid, email, first_name, last_name, role AS user_type FROM users WHERE role = %s ORDER BY last_name, first_name"
            cursor.execute(query, (role,))
            users = cursor.fetchall()
            return users
    except Error as e:
        print(f"Error fetching users by role {role}: {e}")
        return []


def get_user_by_gwid(conn: mysql.connector.MySQLConnection, gwid: str):
    """
    Retrieves a single user by GWID.
    """
    try:
        with conn.cursor(dictionary=True) as cursor:
            query = "SELECT gwid, email, first_name, last_name, role AS user_type FROM users WHERE gwid = %s"
            cursor.execute(query, (gwid,))
            user = cursor.fetchone()
            if user:
                # Add default fields to satisfy Pydantic User model if not present in DB result
                user["is_ta"] = False
                user["permissions"] = []
            return user
    except Error as e:
        print(f"Error fetching user by gwid {gwid}: {e}")
        return None

def get_last_posix_uid(conn: mysql.connector.MySQLConnection):
    """
    ADMIN VIEW: Fetches the highest POSIX UID currently assigned in LDAP.
    Used to assign the next available UID for new users.
    """
    try:
        with conn.cursor() as cursor:
            cursor.execute("SELECT MAX(posix_uid) FROM users WHERE posix_uid IS NOT NULL")
            row = cursor.fetchone()
            return row[0] if row and row[0] is not None else 10000  # Default start UID
    except Error as e:
        print(f"Error fetching last POSIX UID: {e}")
        return 10000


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

            #Check if the LDAP flag is enabled
            if TOGGLE_LDAP:

                #Get next POSIX UID
                posix_uid = get_last_posix_uid(conn) + 1

                # Create LDAP user BEFORE db commit
                ldap_result = ldap_control.create_ldap_user(gwid, posix_uid, first_name, last_name, email, password)
                if not ldap_result["success"]:
                    #rollback database changes to maintain consistency
                    conn.rollback()
                    return ldap_result  # Stop, do not create MySQL user
            else:
                pass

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

            #Check if the LDAP flag is enabled
            if TOGGLE_LDAP:
                # Update LDAP user
                ldap_result = ldap_control.update_ldap_user(
                    gwid,
                    first_name=update_data.get("first_name"),
                    last_name=update_data.get("last_name"),
                    email=update_data.get("email"),
                    password=update_data.get("password"),
                )
                if not ldap_result["success"]:
                    #rollback database changes to maintain consistency
                    conn.rollback()
                    return ldap_result
            else:
                pass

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

            #Check if the LDAP flag is enabled
            if TOGGLE_LDAP:
                # Delete LDAP user
                ldap_result = ldap_control.delete_ldap_user(gwid)
                if not ldap_result["success"]:
                    #rollback database changes to maintain consistency
                    conn.rollback()
                    return ldap_result 
            else:
                pass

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
    """Basic retrieval for OTP/Login checks."""
    try:
        with conn.cursor(dictionary=True) as cursor:
            # CRITICAL FIX: Alias 'role' to 'user_type' to match Pydantic schema and prevent latent bugs.
            cursor.execute(
                "SELECT gwid, email, role AS user_type, first_name, last_name FROM users WHERE email = %s",
                (email,),
            )
            result = cursor.fetchone()
            return result
    except Error as e:
        print(f"Error retrieving user by email {email}: {e}")
        return None


def get_user_for_auth(conn, identifier: str):
    """
    THE SOURCE OF TRUTH FOR IDENTITY.
    Fetches user data, resolves 'user_type', checks TA status, and generates permissions.
    Supports lookup by either email OR GWID.
    """
    import re
    
    # Detect if identifier is a GWID (G followed by exactly 8 digits)
    is_gwid = bool(re.match(r'^G\d{8}$', identifier, re.IGNORECASE))
    
    print(f"DEBUG : USER CRUD: Getting auth data for {'GWID' if is_gwid else 'email'}: {identifier}")

    with conn.cursor(dictionary=True) as cursor:
        # 1. Get Core User Identity
        # CRITICAL: Alias 'role' as 'user_type' to match security.py expectations
        if is_gwid:
            query = """
                SELECT gwid as id, gwid, email, password, first_name, last_name, role as user_type 
                FROM users WHERE UPPER(gwid) = UPPER(%s)
            """
        else:
            query = """
                SELECT gwid as id, gwid, email, password, first_name, last_name, role as user_type 
                FROM users WHERE email = %s
            """
        cursor.execute(query, (identifier,))
        user = cursor.fetchone()

        if not user:
            print(f"❌ USER CRUD: No user found with {'GWID' if is_gwid else 'email'}: {identifier}")
            return None

        # 2. Check Contextual TA Status
        # Checks if user is a TA in ANY section
        ta_query = (
            "SELECT 1 FROM enrollments WHERE user_id = %s AND role = 'ta' LIMIT 1"
        )
        cursor.execute(ta_query, (user["gwid"],))
        is_ta = cursor.fetchone() is not None

        # 3. Generate Permissions List
        permissions = []
        role = user["user_type"]  # This is now safely populated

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
                permissions.extend(["dashboard:view_ta", "roster:view", "lab:monitor"])

        # 4. Attach metadata
        user["is_ta"] = is_ta
        user["permissions"] = list(set(permissions))

        print(
            f"✅ USER CRUD: Auth object built for {user['gwid']} ({user['user_type']})"
        )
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


def get_user_sections(conn: mysql.connector.MySQLConnection, gwid: str):
    """
    Retrieves all sections a specific user (student or TA) is enrolled in.
    INCLUDES:
    1. enrollment_role (to distinguish TA vs Student view per section)
    2. student_count (calculated field for UI cards)
    """
    print(f"  🔶 DEBUG CRUD: get_user_sections called for GWID: {gwid}")

    try:
        with conn.cursor(dictionary=True) as cursor:
            # UPDATED SQL: Adds 'e.role' and a subquery for 'student_count'
            sql = """
            SELECT 
                s.section_id, 
                s.crn, 
                s.subject, 
                s.section_number, 
                s.course_name, 
                u.first_name as instructor_first, 
                u.last_name as instructor_last,
                e.role as enrollment_role,
                (SELECT COUNT(*) FROM enrollments en WHERE en.section_id = s.section_id AND en.role = 'student') as student_count
            FROM enrollments e
            JOIN sections s ON e.section_id = s.section_id
            LEFT JOIN users u ON s.instructor_id = u.gwid
            WHERE e.user_id = %s
            """
            print(f"  🔶 DEBUG CRUD: Executing SQL with param: {gwid}")
            cursor.execute(sql, (gwid,))
            result = cursor.fetchall()

            print(f"  🔶 DEBUG CRUD: Found {len(result)} raw rows.")
            return result
    except Error as e:
        print(f"  🛑 DEBUG CRUD ERROR: {e}")
        return []
