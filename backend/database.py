# backend/database.py
import mysql.connector
from mysql.connector import Error
from fastapi import HTTPException
from datetime import datetime
import os
from dotenv import load_dotenv  # Import load_dotenv
import mimetypes
from typing import Set, Optional
import random  # <--- Make sure to add this at the top of the file
import security  # <-- IMPORT THE NEW MODULE
import ldap_control

# --- LDAP TOGGLE --- (For development/testing environments)
# Set to True to enable LDAP authentication
TOGGLE_LDAP = True

# Load environment variables from .env file
load_dotenv()

# --- Environment Configuration ---
DB_CONFIG = {
    "host": os.getenv("SQL_HOST", "localhost"),
    "user": os.getenv("SQL_USER", "root"),
    "password": os.getenv("SQL_PASS", ""),
    "database": os.getenv("SQL_DB", "testing_facility_database"),
    "autocommit": False,
    "charset": "utf8mb4",  # <-- FIX: Prevents ENUM-related encoding errors
    "collation": "utf8mb4_unicode_ci",  # <-- FIX: Ensures consistent string comparison
}

print(f"[DB CONFIG] Connecting to {DB_CONFIG['host']} as {DB_CONFIG['user']}")


def get_db_connection():
    """Establishes and returns a database connection."""
    try:
        conn_init = mysql.connector.connect(
            host=DB_CONFIG["host"],
            user=DB_CONFIG["user"],
            password=DB_CONFIG["password"],
        )
        cursor_init = conn_init.cursor()
        cursor_init.execute(f"CREATE DATABASE IF NOT EXISTS {DB_CONFIG['database']}")
        cursor_init.close()
        conn_init.close()

        connection = mysql.connector.connect(**DB_CONFIG)
        return connection
    except Error as e:
        print(f"Error connecting to MySQL database: {e}")
        return None


# --- NEW: FastAPI Dependency for Database Sessions ---
def get_db():
    """
    FastAPI dependency that provides a database connection per request.
    Crucially, it guarantees the connection is closed using a `finally` block.
    """
    conn = get_db_connection()
    if not conn:
        raise HTTPException(
            status_code=503, detail="Database connection could not be established."
        )
    try:
        yield conn
    finally:
        if conn and conn.is_connected():
            conn.close()


def log_audit_action(
    conn,
    actor_gwid: str,
    action_type: str,
    target_gwid: str = None,
    details: str = None,
):
    """
    Logs administrative or critical actions to the audit_logs table.
    """
    if not conn:
        return

    try:
        # Default to SYSTEM if no actor provided (e.g. automated tasks)
        final_actor = actor_gwid if actor_gwid else "SYSTEM"

        query = """
            INSERT INTO audit_logs (actor_gwid, target_gwid, action_type, details)
            VALUES (%s, %s, %s, %s)
        """
        with conn.cursor() as cursor:
            cursor.execute(query, (final_actor, target_gwid, action_type, details))
            conn.commit()
    except Error as e:
        print(f"AUDIT LOG FAILURE: {e}")


def _recreate_tables(cursor):
    """
    PRIVATE HELPER: Contains only the DDL to drop and recreate the entire schema.
    """
    print("Executing Schema Reset (DROP/CREATE)...")
    cursor.execute("SET FOREIGN_KEY_CHECKS = 0;")

    tables_to_drop = [
        "audit_logs",  # <--- Added
        "layout_tables",
        "layout_zones",
        "active_connections",
        "enrollments",  # Order matters for foreign keys
        "sections",
        "users",
        "devices",
        "shared_files",
    ]
    for table in tables_to_drop:
        cursor.execute(f"DROP TABLE IF EXISTS {table}")
    # --- 1. RECREATE TABLES ---
    cursor.execute(
        """
        CREATE TABLE IF NOT EXISTS audit_logs (
            id INT AUTO_INCREMENT PRIMARY KEY,
            actor_gwid VARCHAR(50) NOT NULL,
            target_gwid VARCHAR(50),
            action_type VARCHAR(50) NOT NULL,
            details TEXT,
            created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
        )
    """
    )
    cursor.execute(
        """
        CREATE TABLE IF NOT EXISTS users(
            gwid VARCHAR(20) PRIMARY KEY, 
            email VARCHAR(100) NOT NULL UNIQUE, 
            password VARCHAR(255) NOT NULL,
            first_name VARCHAR(50) NOT NULL, 
            last_name VARCHAR(50) NOT NULL,
            role ENUM('admin', 'instructor', 'student') NOT NULL
        )
    """
    )
    cursor.execute(
        """
        CREATE TABLE IF NOT EXISTS sections (
            section_id INT AUTO_INCREMENT PRIMARY KEY,
            course_name VARCHAR(255) NOT NULL,
            section_number VARCHAR(50) NOT NULL,
            instructor_id VARCHAR(20) NOT NULL,
            FOREIGN KEY (instructor_id) REFERENCES users(gwid) ON DELETE CASCADE
        )
    """
    )
    cursor.execute(
        """
        CREATE TABLE IF NOT EXISTS devices (
            id INT AUTO_INCREMENT PRIMARY KEY,
            name VARCHAR(50) NOT NULL,
            mac_address VARCHAR(50) NOT NULL UNIQUE
        )
    """
    )
    cursor.execute(
        """
        CREATE TABLE IF NOT EXISTS enrollments (
            enrollment_id INT AUTO_INCREMENT PRIMARY KEY,
            user_id VARCHAR(20) NOT NULL,
            section_id INT NOT NULL,
            role ENUM('student', 'ta') NOT NULL DEFAULT 'student',
            FOREIGN KEY (user_id) REFERENCES users(gwid) ON DELETE CASCADE,
            FOREIGN KEY (section_id) REFERENCES sections(section_id) ON DELETE CASCADE
        )
    """
    )
    cursor.execute(
        """
        CREATE TABLE IF NOT EXISTS active_connections (
            id INT AUTO_INCREMENT PRIMARY KEY,
            user_id VARCHAR(20) NOT NULL,
            section_id INT NOT NULL,
            device_id VARCHAR(50) NOT NULL,
            is_active TINYINT DEFAULT 1,
            timestamp DATETIME DEFAULT CURRENT_TIMESTAMP,
            FOREIGN KEY (user_id) REFERENCES users(gwid),
            FOREIGN KEY (section_id) REFERENCES sections(section_id),
            FOREIGN KEY (device_id) REFERENCES devices(mac_address)
        )
    """
    )
    cursor.execute(
        """
        CREATE TABLE IF NOT EXISTS shared_files (
            id INT AUTO_INCREMENT PRIMARY KEY, 
            user_id VARCHAR(20) DEFAULT NULL,
            section_id INT DEFAULT NULL,
            original_filename VARCHAR(255) NOT NULL,
            stored_filename VARCHAR(255) NOT NULL,
            file_type VARCHAR(100) DEFAULT 'application/octet-stream',
            file_size BIGINT DEFAULT 0,
            upload_timestamp DATETIME DEFAULT CURRENT_TIMESTAMP,
            FOREIGN KEY (user_id) REFERENCES users(gwid) ON DELETE SET NULL,
            FOREIGN KEY (section_id) REFERENCES sections(section_id) ON DELETE SET NULL
        )
    """
    )
    cursor.execute(
        """
        CREATE TABLE IF NOT EXISTS layout_tables (
            id INT AUTO_INCREMENT PRIMARY KEY,
            label VARCHAR(50) NOT NULL,
            start_device_id INT NOT NULL,
            end_device_id INT NOT NULL,
            ui_x INT DEFAULT 50,
            ui_y INT DEFAULT 50,
            width INT DEFAULT 200,
            height INT DEFAULT 120,
            rotation INT DEFAULT 0,
            grid_rows INT DEFAULT 2,
            grid_cols INT DEFAULT 5
        )
    """
    )
    cursor.execute("SET FOREIGN_KEY_CHECKS = 1;")
    print("Schema Reset Complete.")


def initialize_database(conn):
    """
    REFACTORED: Sets up the database for an ALPHA DEMO (real admins, empty lab).
    """
    if not conn:
        print("Initialize DB called with no connection.")
        return

    print("Initializing Phase 12 (Alpha Demo Clean Slate)...")
    try:
        with conn.cursor() as cursor:
            _recreate_tables(cursor)  # Call the private helper

            # --- SEED ALPHA DEMO DATA ---
            print("Seeding 4 Alpha Admin Accounts...")
            admins = [
                ("G49871837", "londonogustavo@gwmail.gwu.edu", "Gustavo", "Londono"),
                ("G33870729", "aguo890@gwmail.gwu.edu", "Aaron", "Guo"),
                ("G28681910", "enaumovich@gwmail.gwu.edu", "Evelina", "Naumovich"),
                ("G26778511", "joe.staller@gwmail.gwu.edu", "Joe", "Staller"),
            ]
            hashed_pwd = security.hash_password("hardtoguesspassword")
            for gwid, email, first, last in admins:
                cursor.execute(
                    """INSERT IGNORE INTO users (gwid, email, password, first_name, last_name, role) 
                       VALUES (%s, %s, %s, %s, %s, 'admin')""",
                    (gwid, email, hashed_pwd, first, last),
                )

            print("Seeding 40 Physical Devices...")
            device_list = [
                (f"LAB-{i:02d}", f"00:00:00:00:00:{i:02X}") for i in range(1, 41)
            ]
            cursor.executemany(
                "INSERT IGNORE INTO devices (name, mac_address) VALUES (%s, %s)",
                device_list,
            )

            print("Seeding Developer Sandbox Section (Empty)...")
            cursor.execute(
                "INSERT INTO sections (course_name, section_number, instructor_id) VALUES (%s, %s, %s)",
                ("Alpha Diagnostics", "SANDBOX-001", "G33870729"),
            )

            conn.commit()
            print("Database Initialized: Clean Slate. Admins Ready. Lab Empty.")
    except Error as e:
        print(f"Error initializing database schema: {e}")
        conn.rollback()


# --- ENDPOINT HELPERS ---


# In backend/database.py


def get_instructor_sections(conn, user_id):
    """
    Returns sections where the user is either the primary instructor
    OR is enrolled with a 'ta' role.
    """
    # The 'conn' object is now passed in and managed by FastAPI's dependency injection.
    # No need for get_db_connection() or conn.close() here.
    with conn.cursor(dictionary=True) as cursor:
        query = """
            SELECT DISTINCT
                s.section_id, 
                s.course_name, 
                s.section_number, 
                s.instructor_id,
                (SELECT COUNT(*) FROM enrollments e_count 
                 WHERE e_count.section_id = s.section_id AND e_count.role = 'student') as student_count
            FROM sections s
            LEFT JOIN enrollments e ON s.section_id = e.section_id
            WHERE s.instructor_id = %s OR (e.user_id = %s AND e.role = 'ta')
        """
        cursor.execute(query, (user_id, user_id))
        sections_list = cursor.fetchall()
        return sections_list


# ADD THIS NEW FUNCTION AFTER get_instructor_sections
def get_student_sections(conn, student_gwid):
    """
    Returns sections where the user is specifically enrolled as a STUDENT.
    Excludes sections where they are a TA (they access those via Admin Sidebar).
    """
    with conn.cursor(dictionary=True) as cursor:
        query = """
            SELECT 
                s.section_id, 
                s.course_name, 
                s.section_number,
                u.first_name as instructor_first,
                u.last_name as instructor_last
            FROM sections s
            JOIN enrollments e ON s.section_id = e.section_id
            JOIN users u ON s.instructor_id = u.gwid
            WHERE e.user_id = %s AND e.role = 'student'
            ORDER BY s.course_name ASC
        """
        cursor.execute(query, (student_gwid,))
        return cursor.fetchall()


def get_section_roster(conn, section_id: int):
    """
    Fetches the specific students enrolled in a section.
    """
    # Connection is now passed in. No more get_db_connection() or conn.close().
    with conn.cursor(dictionary=True) as cursor:
        # Alias GWID as id for compatibility with frontend components expecting 'id'
        # FIX: Include 'ta' role and sort by role DESC (so 'ta' comes before 'student')
        query = """
            SELECT u.gwid as id, u.gwid, u.first_name, u.last_name, u.email, e.role
            FROM users u
            JOIN enrollments e ON u.gwid = e.user_id
            WHERE e.section_id = %s AND (e.role = 'student' OR e.role = 'ta')
            ORDER BY e.role DESC, u.last_name ASC
        """
        cursor.execute(query, (section_id,))
        roster = cursor.fetchall()
        return roster


def enroll_student_by_email(conn, section_id: int, student_email: str):
    """
    Finds a student by email and adds an enrollment record.
    """
    try:
        with conn.cursor() as cursor:
            # 1. Verify User Exists
            cursor.execute(
                "SELECT gwid FROM users WHERE email = %s AND role='student'",
                (student_email,),
            )
            user_row = cursor.fetchone()

            if not user_row:
                return {
                    "success": False,
                    "message": "Student email not found in system.",
                }

            user_id = user_row[0]

            # 2. Check for Duplicate
            cursor.execute(
                "SELECT enrollment_id FROM enrollments WHERE user_id = %s AND section_id = %s",
                (user_id, section_id),
            )
            if cursor.fetchone():
                return {"success": False, "message": "Student is already enrolled."}

            # 3. Enroll
            cursor.execute(
                "INSERT INTO enrollments (user_id, section_id) VALUES (%s, %s)",
                (user_id, section_id),
            )
            conn.commit()
            return {"success": True, "message": "Student successfully enrolled."}

    except Exception as e:
        conn.rollback()  # Good practice to rollback on error
        return {"success": False, "message": str(e)}


def create_new_section(conn, course_name, section_number, instructor_id):
    """
    Creates a new section in the database and returns the generated section_id.
    """
    try:
        with conn.cursor() as cursor:
            query = "INSERT INTO sections (course_name, section_number, instructor_id) VALUES (%s, %s, %s)"
            cursor.execute(query, (course_name, section_number, instructor_id))
            section_id = cursor.lastrowid
            conn.commit()

            return {
                "success": True,
                "section_id": section_id,
                "message": "Section created successfully.",
            }
    except Error as e:
        conn.rollback()
        return {"success": False, "message": str(e)}


# --- FRONTEND COMPATIBILITY LAYERS ---


def get_online_students(conn):
    try:
        with conn.cursor(dictionary=True) as cursor:
            # Fixed query with Hardcoded URLs to prevent frontend crashes
            # Logic: Parse integer from GWID 'G1234...' -> 1234... for modulo calculation
            query = """
                SELECT 
                    u.gwid as id, 
                    CONCAT(u.first_name, ' ', u.last_name) as name,
                    CONCAT('LAB-0', (CAST(SUBSTR(u.gwid, 2) AS UNSIGNED) % 20) + 1) as computer_name,
                    'Low' as risk_level,
                    'https://canvas.gwu.edu/courses/123' as current_browsed_url,
                    'https://via.placeholder.com/400x250.png?text=Student+Screen' as last_screenshot_url,
                    ac.is_active as is_online
                FROM active_connections ac
                JOIN users u ON ac.user_id = u.gwid
                WHERE ac.is_active = 1
                GROUP BY u.gwid
            """
            cursor.execute(query)
            return cursor.fetchall()
    except Error as e:
        print(f"Error in get_online_students: {e}")
        return []


def get_all_devices_with_status(conn, section_id=None):
    try:
        with conn.cursor(dictionary=True) as cursor:
            # PHYSICAL LAB QUERY:
            # 1. Start with 'devices' (So we get all 40 computers, even empty ones)
            # 2. LEFT JOIN active_connections to see if anyone is logged in.
            # 3. Filter by section in the ON clause to ensure we see empty seats properly.

            # REFACTOR: Return plain 'id' (INT) for React logic, 'name' (STR) for display
            query = """
                SELECT 
                    d.id,                         
                    d.name,                       
                    d.mac_address, 
                    u.gwid as student_gwid,
                    u.gwid as student_id,
                    u.email as student_email,
                    u.first_name,
                    u.last_name, 
                    COALESCE(ac.is_active, 0) as is_online
                FROM devices d
                LEFT JOIN active_connections ac 
                    ON d.mac_address = ac.device_id 
                    AND ac.is_active = 1
                    AND (%s IS NULL OR ac.section_id = %s)
                LEFT JOIN users u ON ac.user_id = u.gwid
                ORDER BY d.id ASC
            """

            cursor.execute(query, (section_id, section_id))
            return cursor.fetchall()

    except Error as e:
        print(f"Error fetching devices: {e}")
        return []


# --- (Below functions retained for Auth and Files) ---


# backend/database.py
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


def promote_student_to_ta(
    conn, section_id: int, student_gwid: str, actor_gwid: str = None
):
    """
    INSTRUCTOR ACTION: Promotes a student to a TA for a SPECIFIC section.
    """
    try:
        with conn.cursor() as cursor:
            # 1. Verify the user is currently a student in this section
            check_query = """
                SELECT enrollment_id FROM enrollments 
                WHERE user_id = %s AND section_id = %s
            """
            cursor.execute(check_query, (student_gwid, section_id))
            if not cursor.fetchone():
                return {
                    "success": False,
                    "message": "Student not found in this section.",
                }

            # 2. Update the role
            update_query = """
                UPDATE enrollments 
                SET role = 'ta' 
                WHERE user_id = %s AND section_id = %s
            """
            cursor.execute(update_query, (student_gwid, section_id))
            conn.commit()

            # 3. Audit Log
            log_audit_action(
                conn,
                actor_gwid,
                "TA_PROMOTE",
                student_gwid,
                f"Promoted to TA in Section {section_id}",
            )

            return {"success": True, "message": "Student promoted to TA successfully."}

    except Error as e:
        conn.rollback()
        return {"success": False, "message": str(e)}


def demote_ta_to_student(conn, section_id: int, student_gwid: str):
    """
    INSTRUCTOR ACTION: Demotes a TA back to a regular Student.
    """
    try:
        with conn.cursor() as cursor:
            # 1. Check current status first
            check_query = (
                "SELECT role FROM enrollments WHERE user_id = %s AND section_id = %s"
            )
            cursor.execute(check_query, (student_gwid, section_id))
            row = cursor.fetchone()

            if not row:
                return {
                    "success": False,
                    "message": f"User {student_gwid} is not enrolled in this section.",
                }

            current_role = row[
                0
            ]  # Access by index or dictionary key depending on cursor type

            # 2. Handle Logic
            if current_role == "student":
                # They are already a student, so technically "success", but we can warn the user
                return {
                    "success": False,
                    "message": "This user is already a student (not a TA). Refresh the roster.",
                }

            if current_role == "ta":
                update_query = "UPDATE enrollments SET role = 'student' WHERE user_id = %s AND section_id = %s"
                cursor.execute(update_query, (student_gwid, section_id))
                conn.commit()
                return {
                    "success": True,
                    "message": "TA demoted to Student successfully.",
                }

            return {
                "success": False,
                "message": f"Cannot demote user with role: {current_role}",
            }

    except Error as e:
        conn.rollback()
        return {"success": False, "message": str(e)}


def check_if_user_is_ta(conn, user_id: str):
    """
    Checks if a user has at least one TA enrollment. Returns True/False.
    """
    with conn.cursor() as cursor:
        query = "SELECT 1 FROM enrollments WHERE user_id = %s AND role = 'ta' LIMIT 1"
        cursor.execute(query, (user_id,))
        is_ta = cursor.fetchone() is not None
        return is_ta


def get_all_shared_files(conn):
    try:
        with conn.cursor(dictionary=True) as cursor:
            # Filter: Only return files where user_id IS NULL (Instructor uploads)
            cursor.execute(
                "SELECT id, section_id, original_filename, stored_filename, file_type, file_size, upload_timestamp FROM shared_files WHERE user_id IS NULL ORDER BY upload_timestamp DESC"
            )
            files = cursor.fetchall()
            return files
    except Error as e:
        print(f"Error fetching shared files: {e}")
        return []


def add_file_record_and_get_id(
    conn,
    original_filename,
    stored_filename,
    file_type,
    file_size,
    user_id=None,
    section_id=None,
):
    try:
        with conn.cursor() as cursor:
            cursor.execute(
                "INSERT INTO shared_files (original_filename, stored_filename, file_type, file_size, user_id, section_id) VALUES (%s, %s, %s, %s, %s, %s)",
                (
                    original_filename,
                    stored_filename,
                    file_type,
                    file_size,
                    user_id,
                    section_id,
                ),
            )
            uid = cursor.lastrowid
            conn.commit()
            return uid
    except Error as e:
        print(f"File Insert Error: {e}")
        conn.rollback()
        return None


def get_student_submissions_view(conn, section_id: int):
    """
    Combined view for StudentSubmissionPage and Instructor view.
    NOW FILTERS BY A REQUIRED section_id.
    """
    try:
        with conn.cursor(dictionary=True) as cursor:
            query = """
                SELECT u.gwid as user_id, u.gwid, u.first_name, u.last_name, u.email, 
                       sf.id as file_id, sf.section_id, sf.original_filename, sf.stored_filename, sf.file_size, sf.upload_timestamp
                FROM users u
                JOIN shared_files sf ON u.gwid = sf.user_id
                WHERE sf.section_id = %s
                ORDER BY sf.upload_timestamp DESC
            """
            cursor.execute(query, (section_id,))
            submissions = cursor.fetchall()
            return submissions
    except Exception as e:
        print(f"Error fetching submissions for section {section_id}: {e}")
        return []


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


def delete_file_record_and_get_filename(conn, file_id):
    try:
        with conn.cursor(dictionary=True) as cursor:
            cursor.execute(
                "SELECT stored_filename FROM shared_files WHERE id = %s", (file_id,)
            )
            res = cursor.fetchone()
            if res:
                cursor.execute("DELETE FROM shared_files WHERE id = %s", (file_id,))
                conn.commit()
                return res["stored_filename"]
    except Error:
        conn.rollback()


def delete_file_record(conn, file_id):
    try:
        with conn.cursor() as cursor:
            cursor.execute("DELETE FROM shared_files WHERE id = %s", (file_id,))
            conn.commit()
    except Error:
        conn.rollback()


def clear_all_shared_files_records(conn):
    try:
        with conn.cursor() as cursor:
            # Only delete files where user_id is NULL (Instructor uploads).
            # This prevents deleting Student Submissions (which have user_id set).
            cursor.execute("DELETE FROM shared_files WHERE user_id IS NULL")
            count = cursor.rowcount
            conn.commit()
            return count
    except Error:
        conn.rollback()
        return 0


def sync_db_with_filesystem(conn, upload_dir):
    try:
        with conn.cursor(dictionary=True) as cursor:
            cursor.execute("SELECT id, stored_filename FROM shared_files")
            db_rec = cursor.fetchall()
            db_files = {f["stored_filename"]: f["id"] for f in db_rec}
            try:
                disk_files = set(os.listdir(upload_dir))
            except:
                disk_files = set()
            to_del = [id for name, id in db_files.items() if name not in disk_files]
            if to_del:
                fmt = ",".join(["%s"] * len(to_del))
                with conn.cursor() as cur2:
                    cur2.execute(
                        f"DELETE FROM shared_files WHERE id IN ({fmt})", tuple(to_del)
                    )
                    conn.commit()

            to_add = disk_files - db_files.keys()
            for f in to_add:
                path = os.path.join(upload_dir, f)
                if os.path.isfile(path):
                    sz = os.path.getsize(path)
                    mime, _ = mimetypes.guess_type(path)
                    # CRITICAL: Pass the connection object to the helper function
                    add_file_record_and_get_id(conn, f, f, mime, sz)
    except Error as e:
        print(f"Error during DB sync with filesystem: {e}")
        conn.rollback()


def simulate_live_activity(conn, section_id=1):
    """
    Testing Utility:
    Randomly picks an action:
    1. Takes an OFFLINE student and logs them into an EMPTY computer.
    2. Takes an ONLINE student and logs them out.
    Returns a message describing what happened.
    """
    if not conn:
        return {"status": "error", "message": "No DB Connection"}

    try:
        with conn.cursor(dictionary=True) as cursor:
            # 1. Identify Potential Actions

            # Find Empty Devices (Devices not currently referenced in an active connection)
            cursor.execute(
                """
                SELECT mac_address, name FROM devices 
                WHERE mac_address NOT IN (
                    SELECT device_id FROM active_connections WHERE is_active = 1
                )
            """
            )
            empty_devices = cursor.fetchall()

            # Find Offline Students (Who are actually enrolled in this section)
            cursor.execute(
                """
                SELECT u.gwid as id, u.first_name 
                FROM users u
                JOIN enrollments e ON u.gwid = e.user_id
                WHERE u.role = 'student' 
                AND e.section_id = %s
                AND u.gwid NOT IN (
                    SELECT user_id FROM active_connections WHERE is_active = 1
                )
            """,
                (section_id,),
            )
            offline_students = cursor.fetchall()

            # Find Online Sessions (to log out)
            cursor.execute(
                """
                SELECT ac.id as connection_id, u.first_name, d.name as device_name
                FROM active_connections ac
                JOIN users u ON ac.user_id = u.gwid
                JOIN devices d ON ac.device_id = d.mac_address
                WHERE ac.is_active = 1
            """
            )
            active_sessions = cursor.fetchall()

            # 2. DECIDE ACTION
            # Default to logging IN if there are people waiting and empty seats
            # If the lab is full, force a logout.
            action = "none"

            if not active_sessions and offline_students:
                action = "login"
            elif not offline_students and active_sessions:
                action = "logout"
            elif offline_students and active_sessions:
                # 50/50 Chance
                action = random.choice(["login", "logout"])

            # 3. EXECUTE
            message = "No action possible (Lab might be stagnant)."

            if action == "login" and empty_devices and offline_students:
                student = random.choice(offline_students)
                device = random.choice(empty_devices)

                cursor.execute(
                    """
                    INSERT INTO active_connections (user_id, section_id, device_id, is_active)
                    VALUES (%s, %s, %s, 1)
                """,
                    (student["id"], section_id, device["mac_address"]),
                )
                conn.commit()
                message = (
                    f"Student {student['first_name']} logged into {device['name']}"
                )

            elif action == "logout" and active_sessions:
                session = random.choice(active_sessions)

                # CLEANUP: Remove row entirely (prevents history table bloat)
                cursor.execute(
                    "DELETE FROM active_connections WHERE id = %s",
                    (session["connection_id"],),
                )
                conn.commit()

                message = f"Student {session['first_name']} logged off {session['device_name']}"

            return {"status": "success", "action": action, "message": message}

    except Error as e:
        conn.rollback()
        return {"status": "error", "message": str(e)}


# backend/database.py
def simulate_bulk_activity(conn, action_type="login_surge", count=5, section_id=2):
    """
    Performs bulk operations (Fixed Logic):
    - 'login_surge': Logs in 'count' students (Enforces Single Session + Clean Roster).
    - 'logout_surge': DELETE 'count' students (Prevents Table Bloat).
    - 'clear_all': DELETE everyone in THIS section.
    """
    if not conn:
        return {"status": "error", "message": "No DB Connection"}

    message = ""
    changes_made = 0

    try:
        with conn.cursor(dictionary=True) as cursor:
            if action_type == "clear_all":
                # CLEANUP: Delete all active sessions for this section
                cursor.execute(
                    "DELETE FROM active_connections WHERE section_id = %s",
                    (section_id,),
                )
                changes_made = cursor.rowcount
                conn.commit()
                message = f"Class dismissed for Section {section_id}. {changes_made} students logged out."

            elif action_type == "login_surge":
                # --- SESSION EXCLUSIVITY ---
                # 1. Kick any student NOT in the current section (Clear the room for the new class)
                cursor.execute(
                    "DELETE FROM active_connections WHERE section_id != %s",
                    (section_id,),
                )
                conn.commit()  # Commit immediately to free up the MAC addresses

                # 2. Find globally empty devices
                cursor.execute(
                    """
                    SELECT mac_address FROM devices 
                    WHERE mac_address NOT IN (SELECT device_id FROM active_connections WHERE is_active = 1)
                    ORDER BY RAND()
                    LIMIT %s
                """,
                    (count,),
                )
                empty_devs = [row["mac_address"] for row in cursor.fetchall()]


                # 4. Pair them up INTO the current section
                pairs = []
                for i in range(min(len(empty_devs), len(offline_users))):
                    pairs.append((offline_users[i], section_id, empty_devs[i]))

                if pairs:
                    cursor.executemany(
                        """
                        INSERT INTO active_connections (user_id, section_id, device_id, is_active)
                        VALUES (%s, %s, %s, 1)
                    """,
                        pairs,
                    )
                    conn.commit()
                    changes_made = cursor.rowcount
                    message = f"Rush hour! {changes_made} students logged into Section {section_id}."
                else:
                    message = "Lab is fully occupied or no students available."

            elif action_type == "logout_surge":
                # LOGIC: Select victims strictly from the current section
                cursor.execute(
                    """
                    SELECT id FROM active_connections 
                    WHERE section_id = %s
                    ORDER BY RAND() 
                    LIMIT %s
                """,
                    (section_id, count),
                )
                victims = cursor.fetchall()

                if victims:
                    victim_ids = [v["id"] for v in victims]
                    placeholders = ", ".join(["%s"] * len(victim_ids))

                    # CLEANUP: Hard Delete (Stops DB Bloat)
                    query = (
                        f"DELETE FROM active_connections WHERE id IN ({placeholders})"
                    )
                    cursor.execute(query, tuple(victim_ids))
                    conn.commit()

                    changes_made = cursor.rowcount
                    message = f"{changes_made} students left Section {section_id}."
                else:
                    message = f"No online students found in Section {section_id}."

            else:  # Random loop
                for _ in range(count):
                    simulate_live_activity(conn, section_id)
                message = f"Executed {count} random events in Section {section_id}."

        return {"status": "success", "message": message, "changes": changes_made}

    except Error as e:
        print(f"Simulate Error: {e}")
        conn.rollback()
        return {"status": "error", "message": str(e)}

def add_active_connection(conn, user_id, device_id):
    """
    Adds a new active connection for *only* this user + device.
    Preserves all original logic:
    - User must be a student
    - User must NOT already be active
    - Section is determined from enrollments
    """
    try:
        cursor = conn.cursor(dictionary=True)

        # 1. Get the student's section IF they are not already active
        cursor.execute(
            """
            SELECT e.section_id
            FROM enrollments e
            JOIN users u ON e.user_id = u.gwid
            WHERE u.role = 'student'
              AND u.gwid = %s
              AND u.gwid NOT IN (
                    SELECT user_id 
                    FROM active_connections 
                    WHERE is_active = 1
              )
            """,
            (user_id,),
        )

        row = cursor.fetchone()
        if not row:
            return {
                "status": "error",
                "message": f"User {user_id} is already active or not a student."
            }

        section_id = row["section_id"]

        # 2. Insert the *new* active connection for this device alone
        cursor.execute(
            """
            INSERT INTO active_connections (user_id, section_id, device_id, is_active)
            VALUES (%s, %s, %s, 1)
            """,
            (user_id, section_id, device_id)
        )

        conn.commit()

        return {
            "status": "success",
            "message": f"User {user_id} logged into Section {section_id} on device {device_id}.",
            "changes": cursor.rowcount
        }

    except Error as e:
        conn.rollback()
        print(f"Error adding active connection: {e}")
        return {"status": "error", "message": f"Error adding active connection: {e}"}

def remove_active_connection(conn, user_id, device_id):
    """
    Removes an active connection for a specific user and device.
    """
    try:
        cursor = conn.cursor(dictionary=True)
        cursor.execute(
            """
            DELETE FROM active_connections
            WHERE user_id = %s AND device_id = %s
            """,
            (user_id, device_id)
        )
        conn.commit()
        return {
            "status": "success",
            "message": f"User {user_id} logged out from device {device_id}.",
            "changes": cursor.rowcount
        }
    except Error as e:
        conn.rollback()
        print(f"Error removing active connection: {e}")
        return {"status": "error", "message": f"Error removing active connection: {e}"}


def get_lab_layout(conn):
    """
    Returns the floor plan flat list.
    """
    with conn.cursor(dictionary=True) as cursor:
        cursor.execute(
            "SELECT id, label, start_device_id as start, end_device_id as end, ui_x, ui_y, width, height, rotation, grid_rows, grid_cols FROM layout_tables"
        )
        return cursor.fetchall()


def update_lab_layout(conn, layout_tables):
    """
    Replaces the entire physical layout.
    Expects a flat list of table dicts.
    """
    try:
        with conn.cursor() as cursor:
            # 1. Clear existing tables
            cursor.execute("TRUNCATE TABLE layout_tables")

            # 2. Insert new structure
            inserts = []
            for t in layout_tables:
                # Safe defaults if key missing
                rows = t.get("grid_rows", 2)
                cols = t.get("grid_cols", 5)

                inserts.append(
                    (
                        t["label"],
                        t["start"],
                        t["end"],
                        t["ui_x"],
                        t["ui_y"],
                        t["width"],
                        t["height"],
                        t["rotation"],
                        rows,
                        cols,
                    )
                )

            if inserts:
                cursor.executemany(
                    """INSERT INTO layout_tables 
                       (label, start_device_id, end_device_id, ui_x, ui_y, width, height, rotation, grid_rows, grid_cols) 
                       VALUES (%s, %s, %s, %s, %s, %s, %s, %s, %s, %s)""",
                    inserts,
                )

            conn.commit()
            return {"success": True, "message": "Floor plan updated successfully"}

    except Error as e:
        conn.rollback()
        return {"success": False, "message": str(e)}


# --- USER MANAGEMENT (ADMIN) ---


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
):
    """
    ADMIN ACTION: Creates a new user account with a specific GWID.
    Hashes the provided password.
    """
    try:
        with conn.cursor() as cursor:
            # 1. Check for duplicate email or GWID
            cursor.execute(
                "SELECT gwid FROM users WHERE email = %s OR gwid = %s", (email, gwid)
            )
            existing_user = cursor.fetchone()
            if existing_user:
                return {
                    "success": False,
                    "message": "An account with this GWID or email already exists.",
                }

            # 2. Hash password and insert user
            hashed_password = security.hash_password(password)
            query = """
                INSERT INTO users (gwid, email, password, first_name, last_name, role)
                VALUES (%s, %s, %s, %s, %s, %s)
            """
            cursor.execute(
                query,
                (gwid, email, hashed_password, first_name, last_name, user_type),
            )

            #Since the user was just created, this will be there posix_uid (do not need to +1)
            posix_uid = get_last_posix_uid(conn)
            
            #Check if the LDAP flag is enabled
            if TOGGLE_LDAP:
                # Create LDAP user BEFORE db commit
                ldap_result = ldap_control.create_ldap_user(gwid, posix_uid, first_name, last_name, email, password)
                if not ldap_result["success"]:
                    #rollback database changes to maintain consistency
                    conn.rollback()
                    return ldap_result  # Stop, do not create MySQL user
            else:
                pass

            # 3. Commit transaction
            conn.commit()

            # AUDIT LOG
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
    Can handle partial updates, including password changes.
    """
    if not update_data:
        return {"success": True, "message": "No update data provided."}

    set_clauses = []
    values = []

    # Map frontend field names to database column names
    field_map = {"user_type": "role"}

    for key, value in update_data.items():
        db_column = field_map.get(key, key)

        if key == "password":
            # Hash the password before updating
            set_clauses.append("password = %s")
            values.append(security.hash_password(value))
        else:
            set_clauses.append(f"{db_column} = %s")
            values.append(value)

    if not set_clauses:
        return {"success": False, "message": "No valid fields to update."}

    values.append(gwid)  # Add gwid for the WHERE clause

    try:
        with conn.cursor() as cursor:
            query = f"UPDATE users SET {', '.join(set_clauses)} WHERE gwid = %s"
            cursor.execute(query, tuple(values))

            if cursor.rowcount == 0:
                return {"success": False, "message": "User not found."}

            # AUDIT LOGGING LOGIC
            audit_details = []
            if "role" in update_data or "user_type" in update_data:
                new_role = update_data.get("role") or update_data.get("user_type")
                audit_details.append(f"Role changed to {new_role}")
            if "password" in update_data:
                audit_details.append("Password reset")

            if audit_details:
                log_msg = "; ".join(audit_details)
                log_audit_action(conn, "ADMIN", "USER_UPDATE", gwid, log_msg)

            return {"success": True, "message": "User updated successfully."}

    except Error as e:
        conn.rollback()
        if "Duplicate entry" in str(e) and "for key 'email'" in str(e):
            return {
                "success": False,
                "message": "This email address is already in use by another account.",
            }
        return {"success": False, "message": str(e)}


def delete_user(conn: mysql.connector.MySQLConnection, gwid, actor_gwid: str = None):
    """ADMIN ACTION: Deletes a user from the system."""
    try:
        with conn.cursor() as cursor:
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


# --- ADMIN DASHBOARD & ANALYTICS ---


def get_system_health_stats(conn):
    """
    ADMIN VIEW: Efficient single-query aggregation of system health.
    Counts Users by Role, Active Sections, Online Sessions, and Storage usage.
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
            stats = cursor.fetchone()
            return stats
    except Error as e:
        print(f"Admin Stats Error: {e}")
        return None


def get_dynamic_table_data(conn, table_name: str):
    """
    Fetches all rows from a requested table.
    SECURITY: The 'table_name' must be whitelisted in main.py before reaching here.
    """
    if not conn:
        return []

    try:
        with conn.cursor(dictionary=True) as cursor:
            # We use an f-string here because table names cannot be parameterized in SQL.
            # This is safe ONLY because main.py validates 'table_name' against a strict whitelist.
            query = f"SELECT * FROM {table_name} LIMIT 100"
            cursor.execute(query)
            return cursor.fetchall()
    except Error as e:
        print(f"Dynamic Table Error ({table_name}): {e}")
        return []


def force_room_flush(conn):
    """
    ADMIN ACTION: Deletes all records from the active_connections table.
    Returns the number of rows deleted.
    """
    if not conn:
        raise Exception("Database connection failed")

    try:
        with conn.cursor() as cursor:
            cursor.execute("DELETE FROM active_connections")
            cleared_count = cursor.rowcount
            conn.commit()
            return cleared_count
    except Error as e:
        conn.rollback()
        print(f"Force Flush Error: {e}")
        raise e  # Re-raise the exception to be handled by the API endpoint


def purge_instructor_files(conn, actor_gwid: str = None):
    """
    ADMIN ACTION: Deletes all instructor file records and returns the count of deleted rows.
    """
    if not conn:
        raise Exception("Database connection failed")
    try:
        with conn.cursor() as cursor:
            cursor.execute("DELETE FROM shared_files WHERE user_id IS NULL")
            count = cursor.rowcount
            conn.commit()
            if count > 0:
                log_audit_action(
                    conn,
                    actor_gwid,
                    "PURGE_FILES",
                    None,
                    f"Purged {count} instructor files.",
                )
            return count
    except Error as e:
        conn.rollback()
        raise e


# In backend/database.py


def import_roster_data(
    conn, section_id: int, students_data: list, actor_gwid: str = None
):
    """
    Handles CSV Import logic securely:
    1. Verifies a user exists with the given GWID and has the 'student' role.
    2. Enrolls the verified student into the section, ignoring duplicates.
    3. Skips any records for users who do not exist or are not students.
    """
    enrolled_count = 0
    skipped_count = 0

    try:
        with conn.cursor() as cursor:
            enroll_query = """
                INSERT IGNORE INTO enrollments (user_id, section_id, role)
                VALUES (%s, %s, 'student')
            """

            for student in students_data:
                # Step 1: Verify the user exists AND is a student.
                cursor.execute(
                    "SELECT gwid FROM users WHERE gwid = %s AND role = 'student'",
                    (student["gwid"],),
                )
                user_record = cursor.fetchone()

                if user_record:
                    # Step 2: If they exist, attempt to enroll them.
                    # INSERT IGNORE handles cases where they are already enrolled.
                    cursor.execute(enroll_query, (student["gwid"], section_id))
                    if cursor.rowcount > 0:
                        enrolled_count += 1
                else:
                    # Step 3: If user not found or not a student, skip them.
                    skipped_count += 1

            conn.commit()

            message = f"Roster processed. Enrolled {enrolled_count} new students."
            if skipped_count > 0:
                message += f" Skipped {skipped_count} students because they were not found in the system."

            # AUDIT LOG
            log_details = f"Bulk Enrolled {enrolled_count} students."
            if skipped_count > 0:
                log_details += f" (Skipped {skipped_count})"
            log_audit_action(
                conn, "ADMIN", "ROSTER_IMPORT", f"Section {section_id}", log_details
            )

            return {
                "success": True,
                "message": message,
                "newly_enrolled": enrolled_count,
                "skipped_or_invalid": skipped_count,
            }

    except Error as e:
        conn.rollback()
        print(f"Roster Import Error: {e}")
        return {"success": False, "message": str(e)}


def purge_student_submissions(conn, actor_gwid: str = None):
    """
    ADMIN ACTION: Deletes all student submission records and returns the count of deleted rows.
    """
    if not conn:
        raise Exception("Database connection failed")
    try:
        with conn.cursor() as cursor:
            cursor.execute("DELETE FROM shared_files WHERE user_id IS NOT NULL")
            count = cursor.rowcount
            conn.commit()
            if count > 0:
                log_audit_action(
                    conn,
                    actor_gwid,
                    "PURGE_SUBMISSIONS",
                    None,
                    f"Purged {count} student submissions.",
                )
            return count
    except Error as e:
        conn.rollback()
        raise e


def seed_development_data(conn):
    """
    REFACTORED: Wipes DB and creates the "GWU Simulation" Test Environment.
    Now independent of initialize_database.
    """
    print("Seeding 'GWU Simulation' Development Data...")
    try:
        with conn.cursor() as cursor:
            _recreate_tables(cursor)  # Call the private helper for a truly clean slate

            # --- SEED GWU SIMULATION DATA ---
            common_pass = security.hash_password("hardtoguesspassword")
            user_gwids = {}

            # 2. Create Test Users
            print("  - Creating test user accounts...")
            users_to_create = [
                ("G99999999", "admin@test.com", "Super", "Admin", "admin"),
                ("G88888888", "prof@test.com", "Jega", "Capstone", "instructor"),
                ("G77777777", "other_prof@test.com", "John", "Doe", "instructor"),
                # Ensure the Real Admin exists even after a Dev Seed wipe
                ("G33870729", "aguo890@gwmail.gwu.edu", "Aaron", "Guo", "admin"),
            ]
            for i, char in enumerate("abcdefghijklmnopqrstuvwxyz"):
                gwid = f"G{10000000 + i}"
                email = f"student_{char}@test.com"
                first_name = char.upper()
                last_name = f"Student_{char.upper()}"
                users_to_create.append((gwid, email, first_name, last_name, "student"))
                user_gwids[f"student_{char}"] = gwid

            user_gwids["admin"] = "G99999999"
            user_gwids["prof"] = "G88888888"
            user_gwids["other_prof"] = "G77777777"

            user_insert_query = "INSERT INTO users (gwid, email, password, first_name, last_name, role) VALUES (%s, %s, %s, %s, %s, %s)"
            # FIX: Rebuild tuples to insert password into the correct position (3rd)
            # The old code was appending it to the end, causing the ENUM error.
            user_data_with_passwords = [
                (user[0], user[1], common_pass, user[2], user[3], user[4])
                for user in users_to_create
            ]
            cursor.executemany(user_insert_query, user_data_with_passwords)

            # 3. Seed Devices
            print("  - Seeding 40 physical devices for test env...")
            device_list = [
                (f"LAB-{i:02d}", f"00:00:00:00:00:{i:02X}") for i in range(1, 41)
            ]
            cursor.executemany(
                "INSERT IGNORE INTO devices (name, mac_address) VALUES (%s, %s)",
                device_list,
            )

            # 4. Create Courses and Sections
            print("  - Creating courses and sections...")
            section_ids = {}
            sections = [
                ("CSCI 1111", "CSCI 1111-10", user_gwids["prof"]),
                ("CSCI 1111", "CSCI 1111-11", user_gwids["prof"]),
                ("CSCI 2113", "CSCI 2113-10", user_gwids["prof"]),
                ("CSCI 4531", "CSCI 4531-10", user_gwids["other_prof"]),
            ]
            for name, number, prof_id in sections:
                cursor.execute(
                    "INSERT INTO sections (course_name, section_number, instructor_id) VALUES (%s, %s, %s)",
                    (name, number, prof_id),
                )
                section_ids[number] = cursor.lastrowid

            # 5. Create Enrollments
            print("  - Creating complex enrollments...")
            enrollment_data = []

            enrollment_data.append(
                (user_gwids["student_a"], section_ids["CSCI 1111-10"], "ta")
            )
            for char in "bcdefghijklm":
                enrollment_data.append(
                    (
                        user_gwids[f"student_{char}"],
                        section_ids["CSCI 1111-10"],
                        "student",
                    )
                )
            enrollment_data.append(
                (user_gwids["student_n"], section_ids["CSCI 1111-11"], "ta")
            )
            for char in "aopqrstuvwxyz":
                enrollment_data.append(
                    (
                        user_gwids[f"student_{char}"],
                        section_ids["CSCI 1111-11"],
                        "student",
                    )
                )
            enrollment_data.append(
                (user_gwids["student_c"], section_ids["CSCI 2113-10"], "ta")
            )
            for char in "adefg":
                enrollment_data.append(
                    (
                        user_gwids[f"student_{char}"],
                        section_ids["CSCI 2113-10"],
                        "student",
                    )
                )
            enrollment_data.append(
                (user_gwids["prof"], section_ids["CSCI 4531-10"], "student")
            )
            for char in "xyz":
                enrollment_data.append(
                    (
                        user_gwids[f"student_{char}"],
                        section_ids["CSCI 4531-10"],
                        "student",
                    )
                )

            enroll_query = "INSERT INTO enrollments (user_id, section_id, role) VALUES (%s, %s, %s)"
            cursor.executemany(enroll_query, enrollment_data)

            conn.commit()
            print("GWU Simulation Data Seeded Successfully.")
    except Error as e:
        print(f"Dev Seed Error: {e}")
        conn.rollback()
