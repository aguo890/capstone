import mysql.connector
from mysql.connector import Error
from datetime import datetime
import os
import mimetypes
from typing import Set, Optional
import random  # <--- Make sure to add this at the top of the file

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
        cursor.execute(
            """
            CREATE TABLE IF NOT EXISTS users(
                id INT AUTO_INCREMENT PRIMARY KEY, 
                email VARCHAR(100) NOT NULL UNIQUE, 
                password VARCHAR(100) NOT NULL,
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
                instructor_id INT NOT NULL,
                FOREIGN KEY (instructor_id) REFERENCES users(id) ON DELETE CASCADE
            )
        """
        )

        # NEW: Roster Table
        cursor.execute(
            """
            CREATE TABLE IF NOT EXISTS enrollments (
                enrollment_id INT AUTO_INCREMENT PRIMARY KEY,
                user_id INT NOT NULL,
                section_id INT NOT NULL,
                FOREIGN KEY (user_id) REFERENCES users(id) ON DELETE CASCADE,
                FOREIGN KEY (section_id) REFERENCES sections(section_id) ON DELETE CASCADE
            )
        """
        )

        cursor.execute(
            """
            CREATE TABLE IF NOT EXISTS devices (
                id INT AUTO_INCREMENT PRIMARY KEY,
                name VARCHAR(50) NOT NULL UNIQUE,
                mac_address VARCHAR(20) NOT NULL UNIQUE
            )
        """
        )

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

        cursor.execute(
            """
            CREATE TABLE IF NOT EXISTS shared_files (
                id INT AUTO_INCREMENT PRIMARY KEY, original_filename VARCHAR(255) NOT NULL,
                stored_filename VARCHAR(255) NOT NULL UNIQUE, file_type VARCHAR(100),
                file_size INT, upload_timestamp TIMESTAMP DEFAULT CURRENT_TIMESTAMP
            )
        """
        )

        cursor.execute("SET FOREIGN_KEY_CHECKS = 1;")

        # --- 2. SEED DATA ---
        cursor.execute("SELECT COUNT(*) FROM users")
        if cursor.fetchone()[0] == 0:
            print("Seeding Physical Lab Data...")

            # A. Instructors
            cursor.execute(
                "INSERT INTO users (email, password, first_name, last_name, role) VALUES (%s, %s, %s, %s, %s)",
                ("prof@gwu.edu", "hardtoguesspassword", "Alan", "Turing", "instructor"),
            )
            prof_id = cursor.lastrowid
            cursor.execute(
                "INSERT INTO users (email, password, first_name, last_name, role) VALUES (%s, %s, %s, %s, %s)",
                ("ta@gwu.edu", "hardtoguesspassword", "Grace", "Hopper", "instructor"),
            )
            ta_id = cursor.lastrowid

            # B. Sections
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

            # C. Devices (30 Fixed Machines)
            device_list = [
                (f"LAB-{i:02d}", f"00:00:00:00:00:{i:02X}") for i in range(1, 31)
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

            for i, (first, last) in enumerate(student_names):
                email = f"{first.lower()}.{last.lower()}@gwu.edu"
                cursor.execute(
                    "INSERT INTO users (email, password, first_name, last_name, role) VALUES (%s, 'hardtoguesspassword', %s, %s, 'student')",
                    (email, first, last),
                )
                uid = cursor.lastrowid

                # Seed Enrollment (Permanent Roster) instead of Active Connection
                enroll_pairs = []
                if i <= 19:
                    enroll_pairs.append((uid, 1))  # Intro (20 Students)
                if i <= 10:
                    enroll_pairs.append((uid, 2))  # OS (11 Students)
                if i >= 8:
                    enroll_pairs.append((uid, 3))  # Capstone (18 Students)

                if enroll_pairs:
                    cursor.executemany(
                        "INSERT INTO enrollments (user_id, section_id) VALUES (%s, %s)",
                        enroll_pairs,
                    )

            conn.commit()
            print("Database Initialized: Rosters Created, Devices Empty.")

    except Error as e:
        print(f"Error initializing database schema: {e}")
    finally:
        cursor.close()
        conn.close()
    conn = get_db_connection()
    if not conn:
        return

    cursor = conn.cursor()
    print("Initializing Phase 7 (Physical Device Model)...")

    try:
        cursor.execute("SET FOREIGN_KEY_CHECKS = 0;")

        tables_to_drop = [
            "active_connections",
            "sections",
            "users",
            "devices",
            "shared_files",
            "enrollments",  # <--- Added this
        ]
        for table in tables_to_drop:
            cursor.execute(f"DROP TABLE IF EXISTS {table}")

        # --- RECREATE TABLES ---
        cursor.execute(
            """
            CREATE TABLE IF NOT EXISTS users(
                id INT AUTO_INCREMENT PRIMARY KEY, 
                email VARCHAR(100) NOT NULL UNIQUE, 
                password VARCHAR(100) NOT NULL,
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
                instructor_id INT NOT NULL,
                FOREIGN KEY (instructor_id) REFERENCES users(id) ON DELETE CASCADE
            )
        """
        )

        # NEW: Permanent Roster Table
        cursor.execute(
            """
            CREATE TABLE IF NOT EXISTS enrollments (
                enrollment_id INT AUTO_INCREMENT PRIMARY KEY,
                user_id INT NOT NULL,
                section_id INT NOT NULL,
                FOREIGN KEY (user_id) REFERENCES users(id) ON DELETE CASCADE,
                FOREIGN KEY (section_id) REFERENCES sections(section_id) ON DELETE CASCADE
            )
        """
        )

        cursor.execute(
            """
            CREATE TABLE IF NOT EXISTS devices (
                id INT AUTO_INCREMENT PRIMARY KEY,
                name VARCHAR(50) NOT NULL UNIQUE,
                mac_address VARCHAR(20) NOT NULL UNIQUE
            )
        """
        )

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

        cursor.execute(
            """
            CREATE TABLE IF NOT EXISTS shared_files (
                id INT AUTO_INCREMENT PRIMARY KEY, original_filename VARCHAR(255) NOT NULL,
                stored_filename VARCHAR(255) NOT NULL UNIQUE, file_type VARCHAR(100),
                file_size INT, upload_timestamp TIMESTAMP DEFAULT CURRENT_TIMESTAMP
            )
        """
        )

        cursor.execute("SET FOREIGN_KEY_CHECKS = 1;")

        # --- SEED DATA ---
        cursor.execute("SELECT COUNT(*) FROM users")
        if cursor.fetchone()[0] == 0:
            print("Seeding Physical Lab Data...")

            # Instructors
            cursor.execute(
                "INSERT INTO users (email, password, first_name, last_name, role) VALUES (%s, %s, %s, %s, %s)",
                ("prof@gwu.edu", "hardtoguesspassword", "Alan", "Turing", "instructor"),
            )
            prof_id = cursor.lastrowid
            cursor.execute(
                "INSERT INTO users (email, password, first_name, last_name, role) VALUES (%s, %s, %s, %s, %s)",
                ("ta@gwu.edu", "hardtoguesspassword", "Grace", "Hopper", "instructor"),
            )
            ta_id = cursor.lastrowid

            # Sections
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

            # Devices
            device_list = [
                (f"LAB-{i:02d}", f"00:00:00:00:00:{i:02X}") for i in range(1, 31)
            ]
            cursor.executemany(
                "INSERT INTO devices (name, mac_address) VALUES (%s, %s)", device_list
            )

            # Students & Enrollment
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

            for i, (first, last) in enumerate(student_names):
                email = f"{first.lower()}.{last.lower()}@gwu.edu"
                cursor.execute(
                    "INSERT INTO users (email, password, first_name, last_name, role) VALUES (%s, 'hardtoguesspassword', %s, %s, 'student')",
                    (email, first, last),
                )
                uid = cursor.lastrowid

                # SEAT/ENROLL THEM PERMANENTLY (This fixes your issue):
                enroll_pairs = []
                if i <= 19:
                    enroll_pairs.append((uid, 1))  # Intro
                if i <= 10:
                    enroll_pairs.append((uid, 2))  # OS
                if i >= 8:
                    enroll_pairs.append((uid, 3))  # Capstone

                if enroll_pairs:
                    cursor.executemany(
                        "INSERT INTO enrollments (user_id, section_id) VALUES (%s, %s)",
                        enroll_pairs,
                    )

            conn.commit()
            print("Database Initialized: Rosters created, Devices Empty.")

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
        # FIX: Now counts permanent ENROLLMENTS, not active connections.
        query = """
            SELECT 
                s.section_id, 
                s.course_name, 
                s.section_number, 
                s.instructor_id,
                COUNT(e.user_id) as student_count
            FROM sections s
            LEFT JOIN enrollments e ON s.section_id = e.section_id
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


def get_all_devices_with_status(section_id=None):
    conn = get_db_connection()
    if not conn:
        return []

    cursor = conn.cursor(dictionary=True)
    try:
        # PHYSICAL LAB QUERY:
        # 1. Start with 'devices' (So we get all 30 computers, even empty ones)
        # 2. LEFT JOIN active_connections to see if anyone is logged in.
        # 3. Filter by section in the ON clause to ensure we see empty seats properly.

        query = """
            SELECT 
                d.name as device_id,          -- Use 'LAB-01' as the visible ID for Frontend
                d.mac_address as MAC_address, 
                u.email as student_using, 
                COALESCE(ac.is_active, 0) as is_online
            FROM devices d
            LEFT JOIN active_connections ac 
                ON d.mac_address = ac.device_id 
                AND ac.is_active = 1
                AND (%s IS NULL OR ac.section_id = %s)
            LEFT JOIN users u ON ac.user_id = u.id
            ORDER BY d.name ASC
        """

        cursor.execute(query, (section_id, section_id))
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
        cursor.execute(
            """
            SELECT id, first_name FROM users 
            WHERE role = 'student' 
            AND id NOT IN (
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
            JOIN users u ON ac.user_id = u.id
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

            # Set is_active = 0 (Offline)
            cursor.execute(
                """
                UPDATE active_connections 
                SET is_active = 0 
                WHERE id = %s
            """,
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


def simulate_bulk_activity(action_type="random", count=5, section_id=1):
    """
    Performs bulk operations (Fixed Logic):
    - 'login_surge': Logs in 'count' students (Global free, Section inserted).
    - 'logout_surge': Logs out 'count' students (Strict Section Isolation).
    - 'clear_all': Kicks everyone in THIS section offline.
    """
    conn = get_db_connection()
    if not conn:
        return {"status": "error", "message": "No DB Connection"}

    cursor = conn.cursor(dictionary=True)
    message = ""
    changes_made = 0

    try:
        if action_type == "clear_all":
            # Updated: Only clear the section we are viewing
            cursor.execute(
                "UPDATE active_connections SET is_active = 0 WHERE is_active = 1 AND section_id = %s",
                (section_id,),
            )
            changes_made = cursor.rowcount
            conn.commit()
            message = f"Class dismissed for Section {section_id}. {changes_made} students logged out."

        elif action_type == "login_surge":
            # 1. Find globally empty devices (RANDOMIZED)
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

            # 2. Find offline students belonging to THIS SECTION
            cursor.execute(
                """
                SELECT u.id 
                FROM users u
                JOIN enrollments e ON u.id = e.user_id
                WHERE u.role='student' 
                AND e.section_id = %s
                AND u.id NOT IN (SELECT user_id FROM active_connections WHERE is_active = 1)
                ORDER BY RAND()
                LIMIT %s
            """,
                (
                    section_id,
                    len(empty_devs),
                ),
            )
            offline_users = [row["id"] for row in cursor.fetchall()]

            # 3. Pair them up INTO the current section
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
            # Updated: Select victims strictly from the current section
            cursor.execute(
                """
                SELECT id FROM active_connections 
                WHERE is_active = 1 
                AND section_id = %s
                ORDER BY RAND() 
                LIMIT %s
            """,
                (section_id, count),
            )
            victims = cursor.fetchall()

            if victims:
                victim_ids = [v["id"] for v in victims]
                placeholders = ", ".join(["%s"] * len(victim_ids))

                # Execute Logout
                query = f"UPDATE active_connections SET is_active = 0 WHERE id IN ({placeholders})"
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
