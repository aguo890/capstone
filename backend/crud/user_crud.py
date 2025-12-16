import mysql.connector
from mysql.connector import Error

# We need to import security and the audit logger
from .. import security
from ..database import log_audit_action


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
):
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
            conn.commit()
            log_audit_action(
                conn, "ADMIN", "USER_CREATE", gwid, f"Created new {user_type} account"
            )
            return {
                "success": True,
                "message": "User created successfully.",
                "gwid": gwid,
            }
    except Error as e:
        conn.rollback()
        return {"success": False, "message": str(e)}


def update_user_details(conn: mysql.connector.MySQLConnection, gwid, update_data: dict):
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
            conn.commit()

            if cursor.rowcount == 0:
                return {"success": False, "message": "User not found."}

            audit_details = []
            if "user_type" in update_data:
                audit_details.append(f"Role changed to {update_data['user_type']}")
            if "password" in update_data:
                audit_details.append("Password reset")
            if audit_details:
                log_audit_action(
                    conn, "ADMIN", "USER_UPDATE", gwid, "; ".join(audit_details)
                )

            return {"success": True, "message": "User updated successfully."}
    except Error as e:
        conn.rollback()
        if "Duplicate entry" in str(e):
            return {
                "success": False,
                "message": "This email address is already in use.",
            }
        return {"success": False, "message": str(e)}


def delete_user(conn: mysql.connector.MySQLConnection, gwid, actor_gwid: str = None):
    """ADMIN ACTION: Deletes a user from the system."""
    try:
        with conn.cursor() as cursor:
            cursor.execute("DELETE FROM users WHERE gwid = %s", (gwid,))
            conn.commit()
            if cursor.rowcount == 0:
                return {"success": False, "message": "User not found."}
            log_audit_action(
                conn, actor_gwid, "USER_DELETE", gwid, "Admin deleted user."
            )
            return {"success": True, "message": "User deleted successfully."}
    except Error as e:
        conn.rollback()
        return {"success": False, "message": f"An error occurred: {e}"}
