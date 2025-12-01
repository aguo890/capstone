# backend/database.py
import mysql.connector
from mysql.connector import Error
from datetime import datetime
import os
import mimetypes
from typing import Set, Optional
import random  # <--- Make sure to add this at the top of the file
import security  # <-- IMPORT THE NEW MODULE

# --- Environment Configuration ---
DB_CONFIG = {
    "host": os.getenv("SQL_HOST", "localhost"),
    "user": os.getenv("SQL_USER", "root"),
    "password": os.getenv("SQL_PASS", ""),
    "database": os.getenv("SQL_DB", "testing_facility_database"),
    "autocommit": False,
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


def initialize_database():
    """
    PHASE 7 REFACTOR: Adds 'Enrollments' for static rosters.
    """
    conn = get_db_connection()
    if not conn:
        return

    cursor = conn.cursor()
    print("Initializing Phase 7 (Physical Device + Roster Model)...")

    try:
        cursor.execute("SET FOREIGN_KEY_CHECKS = 0;")

        tables_to_drop = [
            "layout_tables",
            "layout_zones",  # <-- Add this
            "active_connections",
            "sections",
            "users",
            "devices",
            "shared_files",
            "enrollments",
        ]
        for table in tables_to_drop:
            cursor.execute(f"DROP TABLE IF EXISTS {table}")

        # --- 1. RECREATE TABLES ---

        # 1. ZONES REMOVED (Use direct coordinates instead)

        # 2. TABLES with Coordinate System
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

        cursor.execute(
            """
            CREATE TABLE IF NOT EXISTS users(
                gwid VARCHAR(20) PRIMARY KEY, 
                email VARCHAR(100) NOT NULL UNIQUE, 
                password VARCHAR(255) NOT NULL,
                first_name VARCHAR(50) NOT NULL, 
                last_name VARCHAR(50) NOT NULL,
                role ENUM('student', 'instructor', 'admin') NOT NULL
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

        # RE-ADDED MISSING TABLE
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
        # REFACTOR: Explicitly track Original Name vs System UUID Name
        cursor.execute(
            """
            CREATE TABLE IF NOT EXISTS shared_files (
                id INT AUTO_INCREMENT PRIMARY KEY, 
                user_id VARCHAR(20) DEFAULT NULL,
                original_filename VARCHAR(255) NOT NULL,
                stored_filename VARCHAR(255) NOT NULL,
                file_type VARCHAR(100) DEFAULT 'application/octet-stream',
                file_size BIGINT DEFAULT 0,
                upload_timestamp DATETIME DEFAULT CURRENT_TIMESTAMP,
                FOREIGN KEY (user_id) REFERENCES users(gwid) ON DELETE SET NULL
            )
        """
        )
        cursor.execute("SET FOREIGN_KEY_CHECKS = 1;")

        # --- 2. SEED DATA ---
        cursor.execute("SELECT COUNT(*) FROM users")
        if cursor.fetchone()[0] == 0:
            print("Seeding Physical Lab Data...")
            # --- PHASE 11 PATCH: Ensure Admin Exists ---
        cursor.execute("SELECT COUNT(*) FROM users WHERE role='admin'")
        if cursor.fetchone()[0] == 0:
            print("Seeding Missing Admin Account (Phase 11)...")
            cursor.execute(
                "INSERT INTO users (gwid, email, password, first_name, last_name, role) VALUES (%s, %s, %s, %s, %s, %s)",
                (
                    "G99999999",
                    "admin@gwu.edu",
                    security.hash_password("hardtoguesspassword"),
                    "System",
                    "Admin",
                    "admin",
                ),
            )
            conn.commit()

        # --- PHASE 11.1 PATCH: Ensure Admin Has a Sandbox Class ---
        cursor.execute(
            "SELECT COUNT(*) FROM sections WHERE instructor_id = 'G99999999'"
        )
        if cursor.fetchone()[0] == 0:
            print("Seeding Admin Sandbox Section...")
            cursor.execute(
                "INSERT INTO sections (course_name, section_number, instructor_id) VALUES (%s, %s, %s)",
                ("System Diagnostics", "ADMIN-001", "G99999999"),
            )
            conn.commit()

            # A. Instructors
            cursor.execute(
                "INSERT INTO users (gwid, email, password, first_name, last_name, role) VALUES (%s, %s, %s, %s, %s, %s)",
                (
                    "G99999991",
                    "prof@gwu.edu",
                    security.hash_password("hardtoguesspassword"),
                    "Alan",
                    "Turing",
                    "instructor",
                ),
            )
            prof_id = "G99999991"
            cursor.execute(
                "INSERT INTO users (gwid, email, password, first_name, last_name, role) VALUES (%s, %s, %s, %s, %s, %s)",
                (
                    "G99999992",
                    "ta@gwu.edu",
                    security.hash_password("hardtoguesspassword"),
                    "Grace",
                    "Hopper",
                    "student",
                ),
            )
            ta_id = "G99999992"

            # B. Sections
            sections_data = [
                ("Intro to Software Development", "CSCI 1111", prof_id),
                ("Operating Systems", "CS 3411", prof_id),
                ("Senior Capstone Project", "CSCI 424W/4244", prof_id),
                # Removed duplicate TA section; TA will be added to Section 2 via enrollments
            ]
            cursor.executemany(
                "INSERT INTO sections (course_name, section_number, instructor_id) VALUES (%s, %s, %s)",
                sections_data,
            )

            # C. Devices (40 Fixed Machines)
            device_list = [
                (f"LAB-{i:02d}", f"00:00:00:00:00:{i:02X}") for i in range(1, 41)
            ]
            cursor.executemany(
                "INSERT INTO devices (name, mac_address) VALUES (%s, %s)", device_list
            )

            # D. Students & Enrollment
            student_names = [
                ("Alice", "Anderson"),
                ("Bob", "Brown"),
                ("Charlie", "Clark"),
                ("David", "Davis"),
                ("Eva", "Edwards"),
                ("Frank", "Foster"),
                ("George", "Green"),
                ("Hannah", "Harris"),
                ("Ian", "Ingram"),
                ("Julia", "Jones"),
                ("Kevin", "King"),
                ("Liam", "Lewis"),
                ("Mia", "Moore"),
                ("Noah", "Nelson"),
                ("Olivia", "Owens"),
                ("Paul", "Parker"),
                ("Quinn", "Quincy"),
                ("Rachel", "Roberts"),
                ("Sam", "Smith"),
                ("Tina", "Turner"),
                ("Ursula", "Underwood"),
                ("Victor", "Vance"),
                ("Wendy", "Wilson"),
                ("Xander", "Xavier"),
                ("Yara", "Young"),
                ("Zach", "Zimmerman"),
            ]

            enroll_pairs = []

            for i, (first, last) in enumerate(student_names):
                email = f"{first.lower()}.{last.lower()}@gwu.edu"
                gwid_gen = f"G{12340000 + i}"  # G followed by 8 integers
                cursor.execute(
                    "INSERT INTO users (gwid, email, password, first_name, last_name, role) VALUES (%s, %s, %s, %s, %s, 'student')",
                    (
                        gwid_gen,
                        email,
                        security.hash_password("hardtoguesspassword"),
                        first,
                        last,
                    ),
                )

                # Enrollment logic
                if i <= 19:
                    enroll_pairs.append((gwid_gen, 2))  # Intro (20 Students)
                if i <= 10:
                    enroll_pairs.append((gwid_gen, 3))  # OS (11 Students)
                if i >= 8:
                    enroll_pairs.append((gwid_gen, 4))  # Capstone (18 Students)

            if enroll_pairs:
                cursor.executemany(
                    "INSERT INTO enrollments (user_id, section_id) VALUES (%s, %s)",
                    enroll_pairs,
                )

        # --- PHASE 11 PATCH: Ensure Admin Exists ---
        # This runs even if the DB is already seeded with students.
        cursor.execute("SELECT COUNT(*) FROM users WHERE role='admin'")
        if cursor.fetchone()[0] == 0:
            print("Seeding Missing Admin Account (Phase 11)...")
            cursor.execute(
                "INSERT INTO users (gwid, email, password, first_name, last_name, role) VALUES (%s, %s, %s, %s, %s, %s)",
                (
                    "G99999999",
                    "admin@gwu.edu",
                    "hardtoguesspassword",
                    "System",
                    "Admin",
                    "admin",
                ),
            )
            conn.commit()

        # --- NEW: Independent Device Seeder (Fix for partial data state) ---
        cursor.execute("SELECT COUNT(*) FROM devices")

        if cursor.fetchone()[0] == 0:
            print("Seeding Missing Devices...")
            device_list = [
                (f"LAB-{i:02d}", f"00:00:00:00:00:{i:02X}") for i in range(1, 41)
            ]
            cursor.executemany(
                "INSERT INTO devices (name, mac_address) VALUES (%s, %s)", device_list
            )
            conn.commit()
            print("Devices seeded successfully.")

        # E. Layout Configuration (Seed a default Classroom map)
        cursor.execute("SELECT COUNT(*) FROM layout_tables")

        if cursor.fetchone()[0] == 0:
            print("Seeding Floor Plan (Default Layout)...")

            # Default: Empty Layout (Blank Slate) per request
            layout_data = []

            if layout_data:
                cursor.executemany(
                    "INSERT INTO layout_tables (label, start_device_id, end_device_id, ui_x, ui_y, width, height, rotation, grid_rows, grid_cols) VALUES (%s, %s, %s, %s, %s, %s, %s, %s, %s, %s)",
                    layout_data,
                )

            # MANUAL ENROLLMENT: Add Grace Hopper as a TA to OS (Section 3)
            cursor.execute(
                "INSERT INTO enrollments (user_id, section_id, role) VALUES (%s, %s, %s)",
                (ta_id, 3, "ta"),
            )

            conn.commit()
            print("Database Initialized: Rosters Created, Devices Empty.")

    except Error as e:
        print(f"Error initializing database schema: {e}")
    finally:
        cursor.close()
        conn.close()


# --- ENDPOINT HELPERS ---


# In backend/database.py


def get_instructor_sections(user_id):
    """
    Returns sections where the user is either the primary instructor
    OR is enrolled with a 'ta' role.
    """
    conn = get_db_connection()
    sections_list = []
    if not conn:
        return sections_list
    try:
        cursor = conn.cursor(dictionary=True)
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
    finally:
        if conn:
            conn.close()
    return sections_list


def get_section_roster(section_id: int):
    """
    Fetches the specific students enrolled in a section.
    """
    conn = get_db_connection()
    if not conn:
        return []

    cursor = conn.cursor(dictionary=True)
    try:
        # Alias GWID as id for compatibility with frontend components expecting 'id'
        query = """
            SELECT u.gwid as id, u.gwid, u.first_name, u.last_name, u.email
            FROM users u
            JOIN enrollments e ON u.gwid = e.user_id
            WHERE e.section_id = %s AND e.role = 'student'
            ORDER BY u.last_name ASC
        """
        cursor.execute(query, (section_id,))
        return cursor.fetchall()
    finally:
        conn.close()


def enroll_student_by_email(section_id: int, student_email: str):
    """
    Finds a student by email and adds an enrollment record.
    """
    conn = get_db_connection()
    if not conn:
        return {"success": False, "message": "DB Connection Failed"}

    cursor = conn.cursor()
    try:
        # 1. Verify User Exists
        cursor.execute(
            "SELECT gwid FROM users WHERE email = %s AND role='student'",
            (student_email,),
        )
        user_row = cursor.fetchone()

        if not user_row:
            return {"success": False, "message": "Student email not found in system."}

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
        return {"success": False, "message": str(e)}
    finally:
        conn.close()


def create_new_section(course_name, section_number, instructor_id):
    """
    Creates a new section in the database and returns the generated section_id.
    """
    conn = get_db_connection()
    if not conn:
        return {"success": False, "message": "DB Connection Failed"}

    cursor = conn.cursor()
    try:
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
        return {"success": False, "message": str(e)}
    finally:
        conn.close()


# --- FRONTEND COMPATIBILITY LAYERS ---


def get_online_students():
    conn = get_db_connection()
    if not conn:
        return []

    cursor = conn.cursor(dictionary=True)
    try:
        # Fixed query with Hardcoded URLs to prevent frontend crashes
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
    finally:
        if conn and conn.is_connected():
            cursor.close()
            conn.close()


def get_all_devices_with_status(section_id=None):
    conn = get_db_connection()
    if not conn:
        return []

    cursor = conn.cursor(dictionary=True)
    try:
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
    finally:
        conn.close()


# --- (Below functions retained for Auth and Files) ---


# backend/database.py
def get_user_for_auth(email: str):
    """
    Fetches user data required for authentication, including the hashed password.
    This function DOES NOT verify the password.
    """
    conn = get_db_connection()
    if not conn:
        return None
    try:
        cursor = conn.cursor(dictionary=True)
        # Select all fields needed by main.py for both verification and response
        query = """
            SELECT 
                gwid as id, 
                email, 
                password, 
                first_name, 
                last_name, 
                role as user_type 
            FROM users 
            WHERE email = %s
        """
        cursor.execute(query, (email,))
        return cursor.fetchone()
    finally:
        conn.close()


def check_if_user_is_ta(user_id: str):
    """
    Checks if a user has at least one TA enrollment. Returns True/False.
    """
    conn = get_db_connection()
    if not conn:
        return False
    try:
        cursor = conn.cursor()
        query = "SELECT 1 FROM enrollments WHERE user_id = %s AND role = 'ta' LIMIT 1"
        cursor.execute(query, (user_id,))
        return cursor.fetchone() is not None
    finally:
        if conn:
            conn.close()


def get_all_shared_files():
    conn = get_db_connection()
    if not conn:
        return []
    try:
        cursor = conn.cursor(dictionary=True)
        # Filter: Only return files where user_id IS NULL (Instructor uploads)
        cursor.execute(
            "SELECT id, original_filename, stored_filename, file_type, file_size, upload_timestamp FROM shared_files WHERE user_id IS NULL ORDER BY upload_timestamp DESC"
        )
        return cursor.fetchall()
    finally:
        conn.close()


def add_file_record_and_get_id(
    original_filename, stored_filename, file_type, file_size, user_id=None
):
    conn = get_db_connection()
    if not conn:
        return None
    try:
        cursor = conn.cursor()
        cursor.execute(
            "INSERT INTO shared_files (original_filename, stored_filename, file_type, file_size, user_id) VALUES (%s, %s, %s, %s, %s)",
            (original_filename, stored_filename, file_type, file_size, user_id),
        )
        uid = cursor.lastrowid
        conn.commit()
        return uid
    except Error as e:
        print(f"File Insert Error: {e}")
        conn.rollback()
        return None
    finally:
        conn.close()


def get_student_submissions_view():
    """Combined view for StudentSubmissionPage and Instructor view"""
    conn = get_db_connection()
    if not conn:
        return []

    try:
        cursor = conn.cursor(dictionary=True)
        # Added sf.stored_filename
        # REFACTOR: Fixed missing quotes and ensured join uses gwid (u.gwid)
        query = """
            SELECT u.gwid as user_id, u.gwid, u.first_name, u.last_name, u.email, 
                   sf.id as file_id, sf.original_filename, sf.stored_filename, sf.file_size, sf.upload_timestamp
            FROM users u
            LEFT JOIN shared_files sf ON u.gwid = sf.user_id
            WHERE u.role = 'student' AND sf.id IS NOT NULL
            ORDER BY sf.upload_timestamp DESC
        """
        cursor.execute(query)
        return cursor.fetchall()
    except Exception as e:
        print(f"Error fetching submissions: {e}")
        return []
    finally:
        # Ensure connection is ALWAYS closed, even on error.
        conn.close()


def get_student_gwid_by_email(email: str):
    """
    Validates a student email and returns their GWID.
    Returns None if not found or not a student.
    """
    conn = get_db_connection()
    if not conn:
        return None

    try:
        cursor = conn.cursor(dictionary=True)
        # Fix: Select 'gwid' not 'id', enforce Role = 'student'
        cursor.execute(
            "SELECT gwid FROM users WHERE email = %s AND role = 'student'", (email,)
        )
        row = cursor.fetchone()
        return row["gwid"] if row else None
    except Exception as e:
        print(f"Error fetching student GWID: {e}")
        return None
    finally:
        if conn:
            conn.close()


def delete_file_record_and_get_filename(file_id):
    conn = get_db_connection()
    if not conn:
        return None
    try:
        cursor = conn.cursor(dictionary=True)
        cursor.execute(
            "SELECT stored_filename FROM shared_files WHERE id = %s", (file_id,)
        )
        res = cursor.fetchone()
        if res:
            cursor.execute("DELETE FROM shared_files WHERE id = %s", (file_id,))
            conn.commit()
            return res["stored_filename"]
    except:
        conn.rollback()
    finally:
        conn.close()


def delete_file_record(file_id):
    conn = get_db_connection()
    try:
        cursor = conn.cursor()
        cursor.execute("DELETE FROM shared_files WHERE id = %s", (file_id,))
        conn.commit()
    except:
        pass
    finally:
        conn.close()


def clear_all_shared_files_records():
    conn = get_db_connection()
    try:
        cursor = conn.cursor()
        # Only delete files where user_id is NULL (Instructor uploads).
        # This prevents deleting Student Submissions (which have user_id set).
        cursor.execute("DELETE FROM shared_files WHERE user_id IS NULL")
        count = cursor.rowcount
        conn.commit()
        return count
    except:
        return 0
    finally:
        conn.close()


def import_roster_data(section_id: int, student_list: list):
    """
    Batch processes a list of students:
    1. If Email doesn't exist -> Create User (GWID = G + random, Password=default).
    2. If Email exists -> Get GWID.
    3. Enrolls GWID in section if not already present.
    """
    conn = get_db_connection()
    if not conn:
        return {"success": False, "message": "DB Error"}

    cursor = conn.cursor()
    added_count = 0
    try:
        for stud in student_list:
            email = stud["email"]
            first = stud["first_name"]
            last = stud["last_name"]
            input_gwid = stud["gwid"]

            # 1. Check if User Exists (by Email OR GWID) to avoid duplicates
            cursor.execute(
                "SELECT gwid FROM users WHERE email = %s OR gwid = %s",
                (email, input_gwid),
            )
            existing = cursor.fetchone()

            gwid = None
            if existing:
                # User exists in DB, use THEIR existing ID (even if input was slightly off, we trust DB)
                gwid = existing[0]
            else:
                # User is new: Insert with the SPECIFIC GWID provided
                gwid = input_gwid
                try:
                    cursor.execute(
                        "INSERT INTO users (gwid, email, password, first_name, last_name, role) VALUES (%s, %s, %s, %s, %s, 'student')",
                        (
                            gwid,
                            email,
                            security.hash_password("change_me"),
                            first,
                            last,
                        ),
                    )
                except Error as user_err:
                    print(f"Skipping user {email} due to insert error: {user_err}")
                    continue

            # 2. Check Enrollment
            cursor.execute(
                "SELECT enrollment_id FROM enrollments WHERE user_id = %s AND section_id = %s",
                (gwid, section_id),
            )
            if not cursor.fetchone():
                cursor.execute(
                    "INSERT INTO enrollments (user_id, section_id) VALUES (%s, %s)",
                    (gwid, section_id),
                )
                added_count += 1

        conn.commit()
        return {
            "success": True,
            "message": f"Processed list. Added {added_count} new enrollments.",
        }
    except Error as e:
        conn.rollback()
        return {"success": False, "message": str(e)}
    finally:
        conn.close()


def sync_db_with_filesystem(upload_dir):
    conn = get_db_connection()
    if not conn:
        return
    try:
        cursor = conn.cursor(dictionary=True)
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
            cur2 = conn.cursor()
            cur2.execute(f"DELETE FROM shared_files WHERE id IN ({fmt})", tuple(to_del))
            conn.commit()
        to_add = disk_files - db_files.keys()
        for f in to_add:
            path = os.path.join(upload_dir, f)
            if os.path.isfile(path):
                sz = os.path.getsize(path)
                mime, _ = mimetypes.guess_type(path)
                add_file_record_and_get_id(f, f, mime, sz)
    finally:
        conn.close()


def simulate_live_activity(section_id=1):
    """
    Testing Utility:
    Randomly picks an action:
    1. Takes an OFFLINE student and logs them into an EMPTY computer.
    2. Takes an ONLINE student and logs them out.
    Returns a message describing what happened.
    """
    conn = get_db_connection()
    if not conn:
        return {"status": "error", "message": "No DB Connection"}

    cursor = conn.cursor(dictionary=True)
    try:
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

        # Find Offline Students
        # REFACTOR: Select gwid (aliased as id) instead of deleted 'id' column
        cursor.execute(
            """
            SELECT gwid as id, first_name FROM users 
            WHERE role = 'student' 
            AND gwid NOT IN (
                SELECT user_id FROM active_connections WHERE is_active = 1
            )
        """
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
            message = f"Student {student['first_name']} logged into {device['name']}"

        elif action == "logout" and active_sessions:
            session = random.choice(active_sessions)

            # CLEANUP: Remove row entirely (prevents history table bloat)
            cursor.execute(
                "DELETE FROM active_connections WHERE id = %s",
                (session["connection_id"],),
            )
            conn.commit()

            message = (
                f"Student {session['first_name']} logged off {session['device_name']}"
            )

        return {"status": "success", "action": action, "message": message}

    except Error as e:
        return {"status": "error", "message": str(e)}
    finally:
        conn.close()


# backend/database.py
def simulate_bulk_activity(action_type="login_surge", count=5, section_id=2):
    """
    Performs bulk operations (Fixed Logic):
    - 'login_surge': Logs in 'count' students (Enforces Single Session + Clean Roster).
    - 'logout_surge': DELETE 'count' students (Prevents Table Bloat).
    - 'clear_all': DELETE everyone in THIS section.
    """
    conn = get_db_connection()
    if not conn:
        return {"status": "error", "message": "No DB Connection"}

    cursor = conn.cursor(dictionary=True)
    message = ""
    changes_made = 0

    try:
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
                "DELETE FROM active_connections WHERE section_id != %s", (section_id,)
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

            # 3. Find offline students belonging specifically to THIS ROSTER
            cursor.execute(
                """
                SELECT u.gwid 
                FROM users u
                JOIN enrollments e ON u.gwid = e.user_id
                WHERE u.role='student' 
                AND e.section_id = %s
                AND u.gwid NOT IN (SELECT user_id FROM active_connections WHERE is_active = 1)
                ORDER BY RAND()
                LIMIT %s
            """,
                (section_id, len(empty_devs)),
            )
            offline_users = [row["gwid"] for row in cursor.fetchall()]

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
                query = f"DELETE FROM active_connections WHERE id IN ({placeholders})"
                cursor.execute(query, tuple(victim_ids))
                conn.commit()

                changes_made = cursor.rowcount
                message = f"{changes_made} students left Section {section_id}."
            else:
                message = f"No online students found in Section {section_id}."

        else:  # Random loop
            for _ in range(count):
                simulate_live_activity(section_id)
            message = f"Executed {count} random events in Section {section_id}."

        return {"status": "success", "message": message, "changes": changes_made}

    except Error as e:
        print(f"Simulate Error: {e}")
        return {"status": "error", "message": str(e)}
    finally:
        conn.close()


def get_lab_layout():
    """
    Returns the floor plan flat list.
    """
    conn = get_db_connection()
    if not conn:
        return []

    cursor = conn.cursor(dictionary=True)
    try:
        cursor.execute(
            "SELECT id, label, start_device_id as start, end_device_id as end, ui_x, ui_y, width, height, rotation, grid_rows, grid_cols FROM layout_tables"
        )
        return cursor.fetchall()
    finally:
        conn.close()


def update_lab_layout(layout_tables):
    """
    Replaces the entire physical layout.
    Expects a flat list of table dicts.
    """
    conn = get_db_connection()
    if not conn:
        return {"success": False, "message": "Database connection failed"}

    cursor = conn.cursor()
    try:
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
    finally:
        cursor.close()
        conn.close()


# --- ADMIN DASHBOARD & ANALYTICS ---


def get_system_health_stats():
    """
    ADMIN VIEW: Efficient single-query aggregation of system health.
    Counts Users by Role, Active Sections, Online Sessions, and Storage usage.
    """
    conn = get_db_connection()
    if not conn:
        return None

    try:
        cursor = conn.cursor(dictionary=True)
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
    finally:
        if conn and conn.is_connected():
            cursor.close()
            conn.close()


def get_dynamic_table_data(table_name: str):
    """
    Fetches all rows from a requested table.
    SECURITY: The 'table_name' must be whitelisted in main.py before reaching here.
    """
    conn = get_db_connection()
    if not conn:
        return []

    cursor = conn.cursor(dictionary=True)
    try:
        # We use an f-string here because table names cannot be parameterized in SQL.
        # This is safe ONLY because main.py validates 'table_name' against a strict whitelist.
        query = f"SELECT * FROM {table_name} LIMIT 100"
        cursor.execute(query)
        return cursor.fetchall()
    except Error as e:
        print(f"Dynamic Table Error ({table_name}): {e}")
        return []
    finally:
        if conn and conn.is_connected():
            cursor.close()
            conn.close()


def force_room_flush():
    """
    ADMIN ACTION: Deletes all records from the active_connections table.
    Returns the number of rows deleted.
    """
    conn = get_db_connection()
    if not conn:
        raise Exception("Database connection failed")

    try:
        cursor = conn.cursor()
        cursor.execute("DELETE FROM active_connections")
        cleared_count = cursor.rowcount
        conn.commit()
        return cleared_count
    except Error as e:
        conn.rollback()
        print(f"Force Flush Error: {e}")
        raise e  # Re-raise the exception to be handled by the API endpoint
    finally:
        if conn and conn.is_connected():
            cursor.close()
            conn.close()


def purge_instructor_files():
    """
    ADMIN ACTION: Deletes all instructor file records and returns the count of deleted rows.
    """
    conn = get_db_connection()
    if not conn:
        raise Exception("Database connection failed")
    try:
        cursor = conn.cursor()
        cursor.execute("DELETE FROM shared_files WHERE user_id IS NULL")
        count = cursor.rowcount
        conn.commit()
        return count
    except Error as e:
        conn.rollback()
        raise e
    finally:
        if conn and conn.is_connected():
            cursor.close()
            conn.close()


def purge_student_submissions():
    """
    ADMIN ACTION: Deletes all student submission records and returns the count of deleted rows.
    """
    conn = get_db_connection()
    if not conn:
        raise Exception("Database connection failed")
    try:
        cursor = conn.cursor()
        cursor.execute("DELETE FROM shared_files WHERE user_id IS NOT NULL")
        count = cursor.rowcount
        conn.commit()
        return count
    except Error as e:
        conn.rollback()
        raise e
    finally:
        if conn and conn.is_connected():
            cursor.close()
            conn.close()
