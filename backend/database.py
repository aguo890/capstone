import mysql.connector
from mysql.connector import Error
from datetime import datetime
import os
import mimetypes
from typing import Set, Optional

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
    PHASE 4b: COMPLEX OVERLAP SCENARIO
    Seeds:
    - Intro Class: Alice->Paul (Section 1)
    - OS Class: Alice->Kevin (Section 2) <--- NEWLY ADDED
    - Capstone: Ian->Paul + Quinn->Zach (Section 3)
    """
    conn = get_db_connection()
    if not conn:
        print("Could not connect to the database for initialization.")
        return

    cursor = conn.cursor()
    print("Upgrading database schema...")

    try:
        cursor.execute("SET FOREIGN_KEY_CHECKS = 0;")

        # 1. Clean Slate
        tables_to_drop = [
            "session",
            "students",
            "lab_template",
            "lab",
            "devices",
            "proctors",
            "active_connections",
            "sections",
            "users",
        ]
        for table in tables_to_drop:
            cursor.execute(f"DROP TABLE IF EXISTS {table}")

        # 2. Users Table
        cursor.execute(
            """
        CREATE TABLE IF NOT EXISTS users(
            id INT AUTO_INCREMENT PRIMARY KEY, 
            email VARCHAR(100) NOT NULL UNIQUE, 
            password VARCHAR(100) NOT NULL,
            first_name VARCHAR(50) NOT NULL, 
            last_name VARCHAR(50) NOT NULL,
            role ENUM('student', 'instructor', 'admin') NOT NULL
        );
        """
        )

        # 3. Sections Table
        cursor.execute(
            """
        CREATE TABLE IF NOT EXISTS sections (
            section_id INT AUTO_INCREMENT PRIMARY KEY,
            course_name VARCHAR(255) NOT NULL,
            section_number VARCHAR(50) NOT NULL,
            instructor_id INT NOT NULL,
            FOREIGN KEY (instructor_id) REFERENCES users(id) ON DELETE CASCADE
        )
        """
        )

        # 4. Active Connections
        cursor.execute(
            """
        CREATE TABLE IF NOT EXISTS active_connections (
            id INT AUTO_INCREMENT PRIMARY KEY,
            user_id INT NOT NULL,
            section_id INT NOT NULL,
            device_id VARCHAR(100), 
            ip_address VARCHAR(50) DEFAULT '127.0.0.1',
            start_time DATETIME DEFAULT CURRENT_TIMESTAMP,
            is_active BOOLEAN DEFAULT TRUE,
            FOREIGN KEY (user_id) REFERENCES users(id),
            FOREIGN KEY (section_id) REFERENCES sections(section_id)
        )
        """
        )

        # 5. Shared Files
        cursor.execute(
            """
            CREATE TABLE IF NOT EXISTS shared_files (
                id INT AUTO_INCREMENT PRIMARY KEY, original_filename VARCHAR(255) NOT NULL,
                stored_filename VARCHAR(255) NOT NULL UNIQUE, file_type VARCHAR(100),
                file_size INT, upload_timestamp TIMESTAMP DEFAULT CURRENT_TIMESTAMP
            );
        """
        )

        cursor.execute("SET FOREIGN_KEY_CHECKS = 1;")

        # --- SEED DATA ---
        cursor.execute("SELECT COUNT(*) FROM users")
        if cursor.fetchone()[0] == 0:
            print("Seeding Instructor & Overlapping Class Data...")

            # 1. Instructors
            cursor.execute(
                "INSERT INTO users (email, password, first_name, last_name, role) VALUES (%s, %s, %s, %s, %s)",
                ("prof@gwu.edu", "hardtoguesspassword", "Alan", "Turing", "instructor"),
            )  # ID 1
            prof_id = cursor.lastrowid

            cursor.execute(
                "INSERT INTO users (email, password, first_name, last_name, role) VALUES (%s, %s, %s, %s, %s)",
                ("ta@gwu.edu", "hardtoguesspassword", "Grace", "Hopper", "instructor"),
            )  # ID 2
            ta_id = cursor.lastrowid

            # 2. Sections
            # Note ID Auto Increments:
            # 1 = Intro (Prof)
            # 2 = OS (Prof)
            # 3 = Capstone (Prof)
            # 4 = OS (TA)
            sections_data = [
                ("Intro to Software Development", "CSCI 1111", prof_id),
                ("Operating Systems", "CS 3411", prof_id),
                ("Senior Capstone Project", "CSCI 424W/4244", prof_id),
                ("Operating Systems", "CS 3411", ta_id),
            ]
            cursor.executemany(
                "INSERT INTO sections (course_name, section_number, instructor_id) VALUES (%s, %s, %s)",
                sections_data,
            )

            # 3. Realistic Student Pool (A-Z) - indices 0 to 25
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

            # 4. DISTRIBUTE AND CREATE CONNECTIONS
            for i, (first, last) in enumerate(student_names):
                # Create User Account
                email = f"{first.lower()}.{last.lower()}@uni.edu"
                cursor.execute(
                    "INSERT INTO users (email, password, first_name, last_name, role) VALUES (%s, 'hardtoguesspassword', %s, %s, 'student')",
                    (email, first, last),
                )
                uid = cursor.lastrowid

                # MAC generation (Derived from index)
                base_mac = f"AA:BB:CC:DD:EE:{i:02d}"

                # RULE 1: INTRO TO SOFTWARE (Section 1)
                # "Alice (0) ... Paul (15)"
                if i <= 19:
                    cursor.execute(
                        "INSERT INTO active_connections (user_id, section_id, device_id, is_active) VALUES (%s, 1, %s, 1)",
                        (uid, base_mac),
                    )

                # RULE 2: OPERATING SYSTEMS (Section 2)
                # "Alice (0) ... Kevin (10)" -> Students for Operating Systems
                if i <= 10:
                    cursor.execute(
                        "INSERT INTO active_connections (user_id, section_id, device_id, is_active) VALUES (%s, 2, %s, 1)",
                        (uid, base_mac),
                    )

                # RULE 3: CAPSTONE (Section 3)
                # "Ian (8) ... Zach (25)" -> Overlap Group
                if i >= 8:
                    cursor.execute(
                        "INSERT INTO active_connections (user_id, section_id, device_id, is_active) VALUES (%s, 3, %s, 1)",
                        (uid, base_mac),
                    )

            conn.commit()
            print(
                "Database seeded: 26 Students with multi-class overlaps created (Intro, OS, Capstone)."
            )

    except Error as e:
        print(f"Error initializing database schema: {e}")
    finally:
        cursor.close()
        conn.close()


# --- ENDPOINT HELPERS ---


# In backend/database.py


def get_instructor_sections(instructor_id: int):
    conn = get_db_connection()
    sections_list = []
    if conn:
        cursor = conn.cursor(dictionary=True)
        # UPDATED QUERY: Counts students per section
        query = """
            SELECT 
                s.section_id, 
                s.course_name, 
                s.section_number, 
                s.instructor_id,
                COUNT(ac.user_id) as student_count
            FROM sections s
            LEFT JOIN active_connections ac ON s.section_id = ac.section_id
            WHERE s.instructor_id = %s
            GROUP BY s.section_id, s.course_name, s.section_number, s.instructor_id
        """
        cursor.execute(query, (instructor_id,))
        sections_list = cursor.fetchall()
        conn.close()
    return sections_list


# --- FRONTEND COMPATIBILITY LAYERS ---


def get_online_students():
    conn = get_db_connection()
    if not conn:
        return []

    cursor = conn.cursor(dictionary=True)
    try:
        # Fixed query with Hardcoded URLs to prevent frontend crashes
        query = """
            SELECT 
                u.id, 
                CONCAT(u.first_name, ' ', u.last_name) as name,
                CONCAT('LAB-0', (u.id % 20) + 1) as computer_name,
                'Low' as risk_level,
                'https://canvas.gwu.edu/courses/123' as current_browsed_url,
                'https://via.placeholder.com/400x250.png?text=Student+Screen' as last_screenshot_url,
                ac.is_active as is_online
            FROM active_connections ac
            JOIN users u ON ac.user_id = u.id
            WHERE ac.is_active = 1
            GROUP BY u.id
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


# ... then the existing get_all_devices_with_status function follows below ...
def get_all_devices_with_status(section_id=None):
    conn = get_db_connection()
    if not conn:
        return []

    cursor = conn.cursor(dictionary=True)
    try:
        # Base query with MAX() logic for strict mode compatibility
        base_query = """
            SELECT 
                MAX(ac.id) as device_id,
                ac.device_id as MAC_address, 
                u.email as student_using, 
                MAX(ac.is_active) as is_online
            FROM active_connections ac
            JOIN users u ON ac.user_id = u.id
        """

        # Dynamic Filtering Logic
        if section_id:
            query = (
                base_query + " WHERE ac.section_id = %s GROUP BY ac.device_id, u.email"
            )
            params = (section_id,)
        else:
            query = base_query + " GROUP BY ac.device_id, u.email"
            params = ()

        cursor.execute(query, params)
        return cursor.fetchall()

    except Error as e:
        print(f"Error fetching devices: {e}")
        return []
    finally:
        conn.close()


# --- (Below functions retained for Auth and Files) ---


def user_authentication(email: str, password: str):
    conn = get_db_connection()
    if not conn:
        return None
    try:
        cursor = conn.cursor(dictionary=True)
        cursor.execute(
            "SELECT id as user_id, email, first_name, last_name, role as user_type FROM users WHERE email = %s AND password = %s",
            (email, password),
        )
        return cursor.fetchone()
    finally:
        conn.close()


def get_all_shared_files():
    conn = get_db_connection()
    if not conn:
        return []
    try:
        cursor = conn.cursor(dictionary=True)
        cursor.execute(
            "SELECT id, original_filename, stored_filename, file_type, file_size, upload_timestamp FROM shared_files ORDER BY upload_timestamp DESC"
        )
        return cursor.fetchall()
    finally:
        conn.close()


def add_file_record_and_get_id(
    original_filename, stored_filename, file_type, file_size
):
    conn = get_db_connection()
    if not conn:
        return None
    try:
        cursor = conn.cursor()
        cursor.execute(
            "INSERT INTO shared_files (original_filename, stored_filename, file_type, file_size) VALUES (%s, %s, %s, %s)",
            (original_filename, stored_filename, file_type, file_size),
        )
        uid = cursor.lastrowid
        conn.commit()
        return uid
    except:
        conn.rollback()
        return None
    finally:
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
        cursor.execute("DELETE FROM shared_files")
        count = cursor.rowcount
        conn.commit()
        return count
    except:
        return 0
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
