# backend\app\core\database.py
import mysql.connector
from mysql.connector import Error
import os
from dotenv import load_dotenv
from fastapi import HTTPException
from typing import List, Optional
import random
import datetime
from .config import IS_DEV, ALLOW_PROD_WIPE

load_dotenv()

# --- CONFIGURATION ---
DB_HOST = os.getenv("SQL_HOST", "db")
DB_PORT = int(os.getenv("SQL_PORT", 3306))  # Default MySQL port
DB_USER = os.getenv("SQL_USER", "user")
DB_PASSWORD = os.getenv("SQL_PASS", "password")
DB_NAME = os.getenv("SQL_DB", "jega_db")


# --- DATABASE CONNECTION ---
def get_db_connection():
    """Creates and returns a new database connection."""
    try:
        connection = mysql.connector.connect(
            host=DB_HOST,
            port=DB_PORT,
            user=DB_USER,
            password=DB_PASSWORD,
            database=DB_NAME,
        )
        if connection.is_connected():
            return connection
    except Error as e:
        print(f"Error connecting to database: {e}")
        return None


def get_db():
    """Dependency for FastAPI routes to manage database sessions."""
    conn = get_db_connection()
    if conn is None:
        raise HTTPException(
            status_code=503, detail="Could not connect to the database."
        )
    try:
        yield conn
    finally:
        if conn and conn.is_connected():
            conn.close()


def _recreate_tables(cursor):

    """
    PRIVATE: Drops and recreates the database schema.
    Strictly gated by Law 3 and Safety Overrides.
    """
    if not IS_DEV and not ALLOW_PROD_WIPE:
        error_msg = "🛑 SECURITY BLOCK: Database wipe attempted in PRODUCTION. Operation aborted for safety."
        print(error_msg)
        raise PermissionError(error_msg)

    print(
        f"⚠️  Executing Schema Reset (DROP/CREATE) - Mode: {'DEV' if IS_DEV else 'PROD-FORCE'}"
    )
    print("Executing Schema Reset (DROP/CREATE)...")
    cursor.execute("SET FOREIGN_KEY_CHECKS = 0;")
    tables = [
        "audit_logs",
        "layout_tables",
        "active_connections",
        "enrollments",
        "sections",
        "users",
        "devices",
        "shared_files",
    ]
    for table in tables:
        cursor.execute(f"DROP TABLE IF EXISTS {table}")

    cursor.execute(
        """
        CREATE TABLE IF NOT EXISTS users(
            posix_uid INT AUTO_INCREMENT UNIQUE,
            gwid VARCHAR(20) PRIMARY KEY,
            email VARCHAR(100) NOT NULL UNIQUE, 
            password VARCHAR(255) NOT NULL,
            first_name VARCHAR(50) NOT NULL, 
            last_name VARCHAR(50) NOT NULL,
            role ENUM('student', 'instructor', 'admin') NOT NULL
        ) AUTO_INCREMENT = 1000
        """
    )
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
        CREATE TABLE IF NOT EXISTS devices (
            id INT AUTO_INCREMENT PRIMARY KEY,
            name VARCHAR(50) NOT NULL,
            mac_address VARCHAR(50) NOT NULL UNIQUE,
            ip_address VARCHAR(20) DEFAULT NULL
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
            ui_x INT DEFAULT 50, ui_y INT DEFAULT 50,
            width INT DEFAULT 200, height INT DEFAULT 120,
            rotation INT DEFAULT 0,
            grid_rows INT DEFAULT 2, grid_cols INT DEFAULT 5
        )
    """
    )
    cursor.execute(
        """
        CREATE TABLE IF NOT EXISTS sections (
            section_id INT AUTO_INCREMENT PRIMARY KEY,
            crn VARCHAR(10) NOT NULL UNIQUE,
            subject VARCHAR(20) NOT NULL,
            section_number VARCHAR(10) NOT NULL,
            course_name VARCHAR(255) NOT NULL,
            instructor_id VARCHAR(20) NOT NULL,
            FOREIGN KEY (instructor_id) REFERENCES users(gwid) ON DELETE CASCADE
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
            uploaded_at DATETIME DEFAULT CURRENT_TIMESTAMP,
            FOREIGN KEY (user_id) REFERENCES users(gwid) ON DELETE SET NULL,
            FOREIGN KEY (section_id) REFERENCES sections(section_id) ON DELETE SET NULL
        )
    """
    )
    cursor.execute("SET FOREIGN_KEY_CHECKS = 1;")
    print("Schema Reset Complete.")


# --- SEEDING & INITIALIZATION ---


def initialize_database(conn):
    """
    Sets up the database for an ALPHA DEMO (Real admins only, empty lab).
    """
    from . import security  # Local import to prevent circular dependency

    if not conn:
        return
    try:
        with conn.cursor() as cursor:
            _recreate_tables(cursor)

            prod_admins = [
                ("G49871837", "londonogustavo@gwmail.gwu.edu", "Gustavo", "Londono"),
                ("G33870729", "aguo890@gwmail.gwu.edu", "Aaron", "Guo"),
                ("G28681910", "enaumovich@gwmail.gwu.edu", "Evelina", "Naumovich"),
                ("G26778511", "joe.staller@gwmail.gwu.edu", "Joe", "Staller"),
            ]
            hashed_pwd = security.hash_password("hardtoguesspassword")
            for gwid, email, first, last in prod_admins:
                cursor.execute(
                    "INSERT IGNORE INTO users (gwid, email, password, first_name, last_name, role) VALUES (%s, %s, %s, %s, %s, 'admin')",
                    (gwid, email, hashed_pwd, first, last),
                )

            # C. Devices (40 Fixed Machines)
                device_list = [
                    (f"LAB-{i:02d}", f"00:00:00:00:00:{i:02X}") for i in range(1, 38)
                ]

                #FOR TESTING ONLY
                #This hardcodes three student laptops from the test environment
                
                #Student1
                device_list.append(("LAB-38", "10:65:30:2E:D8:20"))
                #Student2
                device_list.append(("LAB-39", "10:65:30:25:84:18"))
                #Student3
                device_list.append(("LAB-40", "C8:F7:50:27:BD:FF"))
            
            cursor.executemany(
                "INSERT IGNORE INTO devices (name, mac_address) VALUES (%s, %s)",
                device_list,
            )

            cursor.execute("SELECT COUNT(*) FROM sections")
            if cursor.fetchone()[0] == 0:
                cursor.execute(
                    "INSERT INTO sections (crn, subject, section_number, course_name, instructor_id) VALUES (%s, %s, %s, %s, %s)",
                    ("00000", "ALPHA", "001", "Alpha Diagnostics", "G33870729"),
                )
            conn.commit()
    except Error as e:
        print(f"Init Error: {e}")
        conn.rollback()


def seed_development_data(conn):
    """
    REFACTORED: Wipes DB and creates the "GWU Simulation" Test Environment.
    Now independent of initialize_database.
    """
    from . import security  # Local import to prevent circular dependency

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
            # C. Devices (40 Fixed Machines)
            device_list = [
                (f"LAB-{i:02d}", f"00:00:00:00:00:{i:02X}") for i in range(1, 38)
            ]

            #FOR TESTING ONLY
            #This hardcodes the two student laptops from the test environment
            
            #Student1
            device_list.append(("LAB-38", "10:65:30:2E:D8:20"))
            #Student2
            device_list.append(("LAB-39", "10:65:30:25:84:18"))
            #Student3
            device_list.append(("LAB-40", "C8:F7:50:27:BD:FF"))
            
            cursor.executemany(
                "INSERT IGNORE INTO devices (name, mac_address) VALUES (%s, %s)",
                device_list,
            )

            # 4. Create Courses and Sections
            print("  - Creating courses and sections...")
            section_ids = {}
            sections = [
                # Format: (crn, subject, section_number, course_name, instructor_id)
                (
                    "43685",
                    "CSCI 1111",
                    "10",
                    "Introduction to Software Development",
                    user_gwids["prof"],
                ),
                (
                    "43686",
                    "CSCI 1111",
                    "11",
                    "Introduction to Software Development",
                    user_gwids["prof"],
                ),
                (
                    "44900",
                    "CSCI 1012",
                    "10",
                    "Introduction to Programming with Python",
                    user_gwids["prof"],
                ),
                (
                    "46084",
                    "CSCI 1012",
                    "12",
                    "Introduction to Programming with Python",
                    user_gwids["prof"],
                ),
                (
                    "43428",
                    "CSCI 1022",
                    "10",
                    "Introduction to Internet Technology",
                    user_gwids["prof"],
                ),
                (
                    "43433",
                    "CSCI 1023",
                    "10",
                    "Introduction to Web Software Development",
                    user_gwids["prof"],
                ),
                (
                    "43687",
                    "CSCI 2113",
                    "10",
                    "Data Structures and Algorithms",
                    user_gwids["prof"],
                ),
                (
                    "43688",
                    "CSCI 4531",
                    "10",
                    "Operating Systems",
                    user_gwids["other_prof"],
                ),
            ]

            section_ids = {}  # Reset section_ids

            for crn, subject, sect, course_name, prof_id in sections:
                cursor.execute(
                    "INSERT INTO sections (crn, subject, section_number, course_name, instructor_id) VALUES (%s, %s, %s, %s, %s)",
                    (crn, subject, sect, course_name, prof_id),
                )
                # Use a unique key that includes subject and section number
                section_key = f"{subject}-{sect}"
                section_ids[section_key] = cursor.lastrowid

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


# --- LAB MANAGEMENT & SIMULATION CRUD ---


def get_lab_layout(conn):
    """Retrieves all entries from the layout_tables."""
    try:
        with conn.cursor(dictionary=True) as cursor:
            # Standardize on DB column names (label, ui_x, ui_y) to match Frontend & Pydantic
            cursor.execute(
                "SELECT id, label, start_device_id AS start, end_device_id AS end, ui_x, ui_y, width, height, rotation, grid_rows, grid_cols FROM layout_tables ORDER BY id"
            )
            layout = cursor.fetchall()
            if not layout:
                # Provide a default layout if none exists (required for robust tests)
                return [
                    {
                        "id": 1,
                        "label": "Bench 1-10",
                        "start": 1,
                        "end": 10,
                        "ui_x": 50,
                        "ui_y": 50,
                        "width": 200,
                        "height": 120,
                        "rotation": 0,
                        "grid_rows": 2,
                        "grid_cols": 5,
                    },
                    {
                        "id": 2,
                        "label": "Bench 11-20",
                        "start": 11,
                        "end": 20,
                        "ui_x": 300,
                        "ui_y": 50,
                        "width": 200,
                        "height": 120,
                        "rotation": 0,
                        "grid_rows": 2,
                        "grid_cols": 5,
                    },
                ]
            return layout
    except Error as e:
        print(f"Error retrieving layout: {e}")
        return []


def update_lab_layout(conn, data: List[dict]):
    """Clears and inserts new layout configuration."""
    if not data:
        return {"success": False, "message": "No layout data provided."}

    try:
        with conn.cursor() as cursor:
            # 1. Clear existing layout
            cursor.execute("TRUNCATE TABLE layout_tables")

            # 2. Insert new layout
            insert_query = """
            INSERT INTO layout_tables (label, start_device_id, end_device_id, ui_x, ui_y, width, height, rotation, grid_rows, grid_cols)
            VALUES (%s, %s, %s, %s, %s, %s, %s, %s, %s, %s)
            """
            insert_data = []

            for item in data:
                # FIX: We use the raw Pydantic model dump (label, ui_x, ui_y), which matches the SQL columns.
                insert_data.append(
                    (
                        item.get("label"),  # Maps to SQL 'label'
                        item.get("start"),
                        item.get("end"),
                        item.get("ui_x"),  # Maps to SQL 'ui_x'
                        item.get("ui_y"),  # Maps to SQL 'ui_y'
                        item.get("width", 200),
                        item.get("height", 120),
                        item.get("rotation", 0),
                        item.get("grid_rows", 2),
                        item.get("grid_cols", 5),
                    )
                )

            if insert_data:
                cursor.executemany(insert_query, insert_data)

            conn.commit()
            return {
                "success": True,
                "message": f"Successfully updated lab layout with {len(insert_data)} benches.",
            }
    except Error as e:
        conn.rollback()
        print(f"Error updating layout: {e}")
        return {"success": False, "message": f"Database Error: {e}"}


def add_active_connection(conn, user_id, device_id):
    """
    Adds a new active connection for *only* this user + device.
    Rules:
    - User must be a student
    - User must NOT already be active
    - Section is determined from enrollments
    """

    if user_id == "admin":
        return {
            "status": "error",
            "message": "Admin cannot log in."
        }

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
              AND NOT EXISTS (
                    SELECT 1
                    FROM active_connections ac
                    WHERE ac.user_id = %s
                      AND ac.is_active = 1
              )
            """,
            (user_id, user_id),
        )

        row = cursor.fetchone()
        if not row:
            return {
                "status": "error",
                "message": f"User {user_id} is already active or not a student."
            }

        section_id = row["section_id"]

        # 2. Insert new active connection ONLY IF ONE DOES NOT EXIST ALREADY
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
    Deactivates an active connection for a specific user and device.
    """

    if user_id == "admin":
        print("Admin is logging out")
        try:
            cursor = conn.cursor(dictionary=True)

            cursor.execute(
                """
                DELETE FROM active_connections
                WHERE device_id = %s
                AND is_active = 1
                """,
                (device_id,)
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

    try:
        cursor = conn.cursor(dictionary=True)

        cursor.execute(
            """
            DELETE FROM active_connections
            WHERE user_id = %s
              AND device_id = %s
              AND is_active = 1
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


def get_all_devices_with_status(conn, section_id: Optional[int] = None):
    """
    Retrieves all physical devices and checks their online status, linking them to a user if active.
    This query handles the core lab dashboard view.
    """
    try:
        with conn.cursor(dictionary=True) as cursor:
            # Base query: Get all devices
            query = """
            SELECT
                d.id,
                d.name,
                d.mac_address,
                d.ip_address,
                CASE WHEN ac.device_id IS NOT NULL THEN 1 ELSE 0 END AS is_online,
                u.email AS student_email,
                u.first_name,
                u.last_name
            FROM devices d
            LEFT JOIN active_connections ac ON d.mac_address = ac.device_id
            LEFT JOIN users u ON ac.user_id = u.gwid
            """
            params = []

            if section_id is not None:
                # If section_id is provided, filter the active connections associated with the section
                # We need to filter based on students enrolled in that section
                query += """
                    LEFT JOIN enrollments e ON u.gwid = e.user_id
                """
                # Filtering devices linked to students enrolled in the section, OR devices that are offline
                query += " WHERE (e.section_id = %s AND ac.device_id IS NOT NULL) OR ac.device_id IS NULL"
                params.append(section_id)

            cursor.execute(query, params)
            return cursor.fetchall()
    except Error as e:
        print(f"Error getting devices: {e}")
        return []


def get_online_students(conn):
    """Retrieves all students currently logged into a device."""
    try:
        with conn.cursor(dictionary=True) as cursor:
            # FIX: The query has been completely rewritten to match the frontend's `Student` interface.
            # This resolves the crash by providing all required fields with the correct names.
            query = """
            SELECT
                u.gwid AS id,
                CONCAT(u.first_name, ' ', u.last_name) AS name,
                d.name AS computer_name,
                'Low' AS risk_level, -- FIX: Mocking risk_level data as it does not exist in the DB. THIS IS THE DIRECT FIX FOR THE CRASH.
                'https://www.gwu.edu/' AS current_browsed_url, -- FIX: Mocking browsed URL data.
                'https://placehold.co/600x400/EEE/31343C?text=Screenshot+Pending' AS last_screenshot_url -- FIX: Mocking screenshot URL.
            FROM active_connections ac
            JOIN users u ON ac.user_id = u.gwid
            JOIN devices d ON ac.device_id = d.mac_address
            JOIN sections s ON ac.section_id = s.section_id
            ORDER BY ac.timestamp DESC
            """
            cursor.execute(query)
            return cursor.fetchall()
    except Error as e:
        print(f"Error getting online students: {e}")
        return []


def simulate_live_activity(conn, section_id: int):
    """
    Simulates a random log-in or log-out event for a student in the given section.
    """

    try:
        with conn.cursor() as cursor:
            # 1. Get available students and devices

            # Find a random student NOT currently logged in, but enrolled in the section
            cursor.execute(
                """
                SELECT u.gwid
                FROM users u
                JOIN enrollments e ON u.gwid = e.user_id
                LEFT JOIN active_connections ac ON u.gwid = ac.user_id
                WHERE e.section_id = %s AND ac.user_id IS NULL
                ORDER BY RAND()
                LIMIT 1
            """,
                (section_id,),
            )
            available_student = cursor.fetchone()

            # Find a random student CURRENTLY logged in in that section
            cursor.execute(
                """
                SELECT user_id, device_id
                FROM active_connections
                WHERE section_id = %s
                ORDER BY RAND()
                LIMIT 1
            """,
                (section_id,),
            )
            online_student = cursor.fetchone()

            action_performed = "none"

            # 2. Decide action (weighted towards login if students are available)
            if available_student and (
                not online_student or random.choice([True, False])
            ):
                # Action: Log in
                gwid = available_student[0]

                # Find an available device (not currently in active_connections)
                cursor.execute(
                    """
                    SELECT mac_address FROM devices d
                    LEFT JOIN active_connections ac ON d.mac_address = ac.device_id
                    WHERE ac.device_id IS NULL
                    ORDER BY RAND() LIMIT 1
                """
                )
                available_device = cursor.fetchone()

                if available_device:
                    mac = available_device[0]
                    insert_query = """
                    INSERT INTO active_connections (user_id, section_id, device_id, timestamp)
                    VALUES (%s, %s, %s, %s)
                    """
                    # Use current time for timestamp simulation
                    current_ts = datetime.datetime.now().strftime("%Y-%m-%d %H:%M:%S")
                    cursor.execute(insert_query, (gwid, section_id, mac, current_ts))
                    conn.commit()
                    action_performed = f"Logged in user {gwid} to device {mac}"
                else:
                    action_performed = "Failed to log in: No free device."

            elif online_student:
                # Action: Log out
                user_id, device_id = online_student
                delete_query = "DELETE FROM active_connections WHERE user_id = %s AND device_id = %s"
                cursor.execute(delete_query, (user_id, device_id))
                conn.commit()
                action_performed = f"Logged out user {user_id} from device {device_id}"

            return {
                "status": "success",
                "message": f"Simulation event complete: {action_performed}",
            }

    except Error as e:
        conn.rollback()
        print(f"Simulation Error: {e}")
        # Note: Raised as a standard HTTP 500 in the router
        raise e


def simulate_bulk_activity(conn, action_type: str, count: int, section_id: int):
    """
    Performs bulk simulation actions (login_surge, logout_surge, clear_all).
    """
    try:
        with conn.cursor() as cursor:
            if action_type == "login_surge":
                # Find 'count' available students in the section
                cursor.execute(
                    """
                    SELECT u.gwid
                    FROM users u
                    JOIN enrollments e ON u.gwid = e.user_id
                    LEFT JOIN active_connections ac ON u.gwid = ac.user_id
                    WHERE e.section_id = %s AND ac.user_id IS NULL AND u.role = 'student'
                    LIMIT %s
                """,
                    (section_id, count),
                )
                students_to_login = [row[0] for row in cursor.fetchall()]

                # Find 'count' available devices
                cursor.execute(
                    """
                    SELECT mac_address FROM devices d
                    LEFT JOIN active_connections ac ON d.mac_address = ac.device_id
                    WHERE ac.device_id IS NULL
                    LIMIT %s
                """,
                    (count,),
                )
                available_devices = [row[0] for row in cursor.fetchall()]

                logins = 0
                current_ts = datetime.datetime.now().strftime("%Y-%m-%d %H:%M:%S")
                for gwid, mac in zip(students_to_login, available_devices):
                    insert_query = "INSERT INTO active_connections (user_id, section_id, device_id, timestamp) VALUES (%s, %s, %s, %s)"
                    cursor.execute(insert_query, (gwid, section_id, mac, current_ts))
                    logins += 1
                conn.commit()
                return {
                    "status": "success",
                    "message": f"Performed {logins} successful logins in section {section_id}.",
                }

            elif action_type == "logout_surge":
                # Log out 'count' students from the target section
                cursor.execute(
                    """
                    SELECT user_id, device_id
                    FROM active_connections
                    WHERE section_id = %s
                    LIMIT %s
                """,
                    (section_id, count),
                )
                students_to_logout = cursor.fetchall()

                logout_count = 0
                for user_id, device_id in students_to_logout:
                    delete_query = "DELETE FROM active_connections WHERE user_id = %s AND device_id = %s"
                    cursor.execute(delete_query, (user_id, device_id))
                    logout_count += 1
                conn.commit()
                return {
                    "status": "success",
                    "message": f"Performed {logout_count} successful logouts in section {section_id}.",
                }

            elif action_type == "clear_all":
                # Clear all connections regardless of section
                cleared = force_room_flush(conn)
                return {
                    "status": "success",
                    "message": f"Cleared all active connections. {cleared} total cleared.",
                }

            else:
                return {"status": "error", "message": "Invalid simulation action type."}

    except Error as e:
        conn.rollback()
        print(f"Bulk Simulation Error: {e}")
        # Note: Raised as a standard HTTP 500 in the router
        raise e


def force_room_flush(conn) -> int:
    """
    Clears all active connections from the lab. Returns the count of cleared records.
    """
    try:
        with conn.cursor() as cursor:
            # Get count before truncate
            cursor.execute("SELECT COUNT(*) FROM active_connections")
            initial_count = cursor.fetchone()[0]

            # TRUNCATE is faster than DELETE FROM
            cursor.execute("TRUNCATE TABLE active_connections")
            conn.commit()
            return initial_count
    except Error as e:
        conn.rollback()
        print(f"Force Flush Error: {e}")
        raise e
