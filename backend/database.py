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
        # Create database if it doesn't exist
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
    Creates all necessary tables and populates them with sample data ONLY if they are empty.
    """
    conn = get_db_connection()
    if not conn:
        print("Could not connect to the database for initialization.")
        return

    cursor = conn.cursor()
    print("Checking database schema...")

    try:
        cursor.execute("SET FOREIGN_KEY_CHECKS = 0;")

        # 1. Create Users Table
        cursor.execute(
            """
        CREATE TABLE IF NOT EXISTS users(
            user_id INT AUTO_INCREMENT PRIMARY KEY, 
            email VARCHAR(100) NOT NULL UNIQUE,
            password VARCHAR(100) NOT NULL,
            first_name VARCHAR(50) NOT NULL, 
            last_name VARCHAR(50) NOT NULL,
            user_type ENUM('student', 'instructor', 'admin') NOT NULL
        );
        """
        )

        # 2. Create Sections Table
        cursor.execute(
            """
        CREATE TABLE IF NOT EXISTS sections (
            section_id INT AUTO_INCREMENT PRIMARY KEY,
            course_name VARCHAR(255) NOT NULL,
            section_number VARCHAR(50) NOT NULL,
            instructor_id INT NOT NULL,
            FOREIGN KEY (instructor_id) REFERENCES users(user_id) ON DELETE CASCADE
        )
        """
        )

        # 3. Create Proctors Table
        cursor.execute(
            """
            CREATE TABLE IF NOT EXISTS proctors(
                proctor_id int AUTO_INCREMENT, password varchar(50) not null,
                first_name varchar(50) not null, last_name varchar(50) not null,  
                lab_id varchar(50), email varchar(50) not null, 
                PRIMARY KEY (proctor_id)
            );
        """
        )

        # 4. Create Devices Table
        cursor.execute(
            """
            CREATE TABLE IF NOT EXISTS devices (
                device_id INT AUTO_INCREMENT PRIMARY KEY,
                MAC_address VARCHAR(17) NOT NULL UNIQUE,
                student_using VARCHAR(255)
            );
        """
        )

        # 5. Create Lab Table
        cursor.execute(
            """
            CREATE TABLE IF NOT EXISTS lab(
                lab_id varchar(50), device_id int, student_email varchar(50), 
                proctor_id int, PRIMARY KEY (lab_id),
                CONSTRAINT fk_lab_device FOREIGN KEY (device_id) REFERENCES devices(device_id),
                CONSTRAINT fk_lab_proctor FOREIGN KEY (proctor_id) REFERENCES proctors(proctor_id)
            );
        """
        )

        # 6. Create Session Table
        # Get rid of this, this is so redudant. We already have section table
        cursor.execute(
            """
            CREATE TABLE IF NOT EXISTS session(
                session_id int AUTO_INCREMENT, lab_id varchar(50), student_email varchar(50), 
                proctor_id int, device_id int, date DATETIME, 
                PRIMARY KEY (session_id),
                CONSTRAINT fk_session_lab FOREIGN KEY (lab_id) REFERENCES lab(lab_id),
                CONSTRAINT fk_session_proctor FOREIGN KEY (proctor_id) REFERENCES proctors(proctor_id),
                CONSTRAINT fk_session_device FOREIGN KEY (device_id) REFERENCES devices(device_id)
            );
        """
        )

        # 7. Create Lab Template Table
        # I dont think we even neeed this for now
        cursor.execute(
            """
            CREATE TABLE IF NOT EXISTS lab_template( 
                quiz_test varchar(50), session_id int, student_id varchar(50), 
                PRIMARY KEY (session_id),
                CONSTRAINT fk_lab_template_session FOREIGN KEY (session_id) REFERENCES session(session_id)
            );
        """
        )

        # 8. Create Shared Files Table
        cursor.execute(
            """
            CREATE TABLE IF NOT EXISTS shared_files (
                id INT AUTO_INCREMENT PRIMARY KEY, original_filename VARCHAR(255) NOT NULL,
                stored_filename VARCHAR(255) NOT NULL UNIQUE, file_type VARCHAR(100),
                file_size INT, upload_timestamp TIMESTAMP DEFAULT CURRENT_TIMESTAMP
            );
        """
        )

        # 9. Create Students Activity Table
        # I should probably rename this to "computer_activity" later
        cursor.execute(
            """
            CREATE TABLE IF NOT EXISTS students (
                id INT AUTO_INCREMENT PRIMARY KEY,
                name VARCHAR(100) NOT NULL,
                computer_name VARCHAR(50) NOT NULL,
                is_online BOOLEAN DEFAULT FALSE,
                last_seen TIMESTAMP DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP,
                risk_level ENUM('Low', 'Medium', 'High', 'Critical') DEFAULT 'Low',
                current_browsed_url VARCHAR(2048) DEFAULT '',
                last_screenshot_url VARCHAR(2048) DEFAULT ''
            );
        """
        )

        cursor.execute("SET FOREIGN_KEY_CHECKS = 1;")
        print("Tables confirmed.")

        # --- DATA POPULATION (DUMMY DATA) ---

        # A. Populate Users, Proctors, Labs
        cursor.execute("SELECT COUNT(*) FROM proctors")
        if cursor.fetchone()[0] == 0:
            print("Tables are empty. Populating core sample data...")

            # Users
            users_data = [
                (
                    "instructor@gwu.edu",
                    "passwordisthecool",
                    "John",
                    "Smith",
                    "instructor",
                ),
                ("prof.williams@gwu.edu", "prof234", "Sarah", "Williams", "instructor"),
                ("student.a@gwu.edu", "studentpass", "Aaron", "Smith", "student"),
                ("student.b@gwu.edu", "studentpass", "Evelina", "Miller", "student"),
            ]
            user_insert_query = "INSERT INTO users (email, password, first_name, last_name, user_type) VALUES (%s, %s, %s, %s, %s)"
            for user in users_data:
                cursor.execute(user_insert_query, user)

            # Proctors
            proctors = [
                ("pass123", "Alice", "Smith", "LabA", "alice.smith@example.com"),
                ("pass234", "Bob", "Jones", "LabB", "bob.jones@example.com"),
                ("pass345", "Carol", "Taylor", "LabC", "carol.taylor@example.com"),
            ]
            for p in proctors:
                cursor.execute(
                    "INSERT INTO proctors (password, first_name, last_name, lab_id, email) VALUES (%s, %s, %s, %s, %s)",
                    p,
                )

            # Student Activity
            cursor.execute(
                """
                INSERT INTO students (name, computer_name, is_online, risk_level, current_browsed_url, last_screenshot_url) VALUES
                ('Alice Smith', 'LAB-PC-01', TRUE, 'Low', 'https://www.university.edu/testing-portal', 'screenshots/image1.png'),
                ('Bob Jones', 'LAB-PC-02', TRUE, 'Critical', 'https://www.social-network.com/feed', 'screenshots/image2.png'),
                ('Carol Taylor', 'LAB-PC-03', TRUE, 'Medium', 'https://www.news-website.com/article', 'screenshots/image3.png'),
                ('Diana Miller', 'LAB-PC-04', TRUE, 'High', 'https://stackoverflow.com/questions/ask', 'screenshots/image4.png'),
                ('Ethan Jones', 'LAB-PC-05', TRUE, 'Low', 'https://www.university.edu/testing-portal/section-2', 'screenshots/image5.png');
            """
            )

            # Devices
            devices = [
                ("00:11:22:33:44:55", "alice.smith@example.com"),
                ("66:77:88:99:AA:BB", "bob.jones@example.com"),
                ("CC:DD:EE:FF:00:11", "carol.taylor@example.com"),
                ("1A:2B:3C:4D:5E:6F", "diana.miller@example.com"),
                ("F6:E5:D4:C3:B2:A1", "ethan.jones@example.com"),
            ]
            for device in devices:
                cursor.execute(
                    "INSERT INTO devices (MAC_address, student_using) VALUES (%s, %s)",
                    device,
                )

            # Labs
            labs = [
                ("LabA", 1, "alice.smith@example.com", 1),
                ("LabB", 2, "bob.jones@example.com", 2),
                ("LabC", 3, "carol.taylor@example.com", 3),
            ]
            for lab in labs:
                cursor.execute(
                    "INSERT INTO lab (lab_id, device_id, student_email, proctor_id) VALUES (%s, %s, %s, %s)",
                    lab,
                )

            # Sessions
            sessions = [
                ("LabA", "alice.smith@example.com", 1, 1, datetime.now()),
                ("LabB", "bob.jones@example.com", 2, 2, datetime.now()),
                ("LabC", "carol.taylor@example.com", 3, 3, datetime.now()),
            ]
            for i, session in enumerate(sessions, 1):
                cursor.execute(
                    "INSERT INTO session (session_id, lab_id, student_email, proctor_id, device_id, date) VALUES (%s, %s, %s, %s, %s, %s)",
                    (i, *session),
                )

            # Templates
            lab_templates = [
                ("Quiz1", 1, "alice.smith@example.com"),
                ("Quiz2", 2, "bob.jones@example.com"),
                ("Quiz3", 3, "carol.taylor@example.com"),
            ]
            for lt in lab_templates:
                cursor.execute(
                    "INSERT INTO lab_template (quiz_test, session_id, student_id) VALUES (%s, %s, %s)",
                    lt,
                )

            conn.commit()

        # B. Populate Sections (New Logic)
        cursor.execute("SELECT COUNT(*) FROM sections")
        if cursor.fetchone()[0] == 0:
            print("Sections table empty. Adding sections...")
            cursor.execute(
                "SELECT user_id FROM users WHERE user_type='instructor' LIMIT 1"
            )
            instructor_result = cursor.fetchone()
            if instructor_result:
                instr_id = instructor_result[0]
                cursor.execute(
                    """
                INSERT INTO sections (course_name, section_number, instructor_id) 
                VALUES 
                ('Introduction to Software Development', 'CS-1111', %s),
                ('Senior Capstone Project', 'CSCI 4243W/4244', %s)
                """,
                    (instr_id, instr_id),
                )
                conn.commit()

    except Error as e:
        print(f"Error initializing database schema: {e}")
    finally:
        cursor.close()
        conn.close()


# --- API Helper Functions ---


def user_authentication(email: str, password: str):
    """Authenticates a user by email and password."""
    conn, cursor = None, None
    try:
        conn = get_db_connection()
        if not conn:
            return None
        cursor = conn.cursor(dictionary=True)
        cursor.execute(
            "SELECT user_id, email, first_name, last_name, user_type FROM users WHERE email = %s AND password = %s",
            (email, password),
        )
        return cursor.fetchone()
    except Error as e:
        print(f"Authentication error: {e}")
        return None
    finally:
        if cursor:
            cursor.close()
        if conn and conn.is_connected():
            conn.close()


def get_all_shared_files():
    """Fetches all files from the database."""
    conn, cursor = None, None
    try:
        conn = get_db_connection()
        if not conn:
            return []
        cursor = conn.cursor(dictionary=True)
        cursor.execute(
            "SELECT id, original_filename, stored_filename, file_type, file_size, upload_timestamp FROM shared_files ORDER BY upload_timestamp DESC"
        )
        return cursor.fetchall()
    except Error as e:
        print(f"Failed to get files: {e}")
        return []
    finally:
        if cursor:
            cursor.close()
        if conn and conn.is_connected():
            conn.close()


def get_online_students():
    """Fetches active students for the Activity Dashboard."""
    conn, cursor = None, None
    try:
        conn = get_db_connection()
        if not conn:
            return []
        cursor = conn.cursor(dictionary=True)
        cursor.execute("SELECT * FROM students WHERE is_online = TRUE")
        return cursor.fetchall()
    except Error as e:
        print(f"Failed to get online students: {e}")
        return []
    finally:
        if cursor:
            cursor.close()
        if conn and conn.is_connected():
            conn.close()


def get_all_devices_with_status():
    """Fetches devices joined with their live student status."""
    conn, cursor = None, None
    try:
        conn = get_db_connection()
        if not conn:
            return []
        cursor = conn.cursor(dictionary=True)
        query = """
            SELECT 
                d.device_id, 
                d.MAC_address, 
                d.student_using,
                COALESCE(s.is_online, FALSE) AS is_online
            FROM devices d
            LEFT JOIN students s ON s.name LIKE CONCAT(REPLACE(SUBSTRING_INDEX(d.student_using, '@', 1), '.', ' '), '%')
        """
        cursor.execute(query)
        return cursor.fetchall()
    except Error as e:
        print(f"Failed to get devices: {e}")
        return []
    finally:
        if cursor:
            cursor.close()
        if conn and conn.is_connected():
            conn.close()


def add_file_record_and_get_id(
    original_filename, stored_filename, file_type, file_size
) -> Optional[int]:
    """Adds a file record and returns the new ID."""
    conn = None
    try:
        conn = get_db_connection()
        cursor = conn.cursor()
        query = "INSERT INTO shared_files (original_filename, stored_filename, file_type, file_size) VALUES (%s, %s, %s, %s)"
        cursor.execute(
            query, (original_filename, stored_filename, file_type, file_size)
        )
        new_id = cursor.lastrowid
        conn.commit()
        return new_id
    except Error as e:
        print(f"Failed to add file record: {e}")
        if conn:
            conn.rollback()
        return None
    finally:
        if conn and conn.is_connected():
            cursor.close()
            conn.close()


def delete_file_record_and_get_filename(file_id: int) -> Optional[str]:
    """Deletes a file record and returns its stored filename."""
    conn = None
    try:
        conn = get_db_connection()
        cursor = conn.cursor(dictionary=True)
        cursor.execute(
            "SELECT stored_filename FROM shared_files WHERE id = %s", (file_id,)
        )
        result = cursor.fetchone()
        if not result:
            return None

        stored_filename = result["stored_filename"]
        cursor.execute("DELETE FROM shared_files WHERE id = %s", (file_id,))
        conn.commit()
        return stored_filename
    except Error as e:
        print(f"Failed to delete file record (ID: {file_id}): {e}")
        if conn:
            conn.rollback()
        return None
    finally:
        if conn and conn.is_connected():
            cursor.close()
            conn.close()


def delete_file_record(file_id: int):
    """Silent delete for internal rollback usage."""
    conn = None
    try:
        conn = get_db_connection()
        cursor = conn.cursor()
        cursor.execute("DELETE FROM shared_files WHERE id = %s", (file_id,))
        conn.commit()
    except Error as e:
        if conn:
            conn.rollback()
    finally:
        if conn and conn.is_connected():
            conn.close()


def sync_db_with_filesystem(upload_dir: str):
    """Synchronizes database records with files on disk."""
    print("Running database <-> filesystem synchronization...")
    conn, cursor = None, None
    try:
        conn = get_db_connection()
        if not conn:
            return

        cursor = conn.cursor(dictionary=True)
        cursor.execute("SELECT id, stored_filename FROM shared_files")
        db_files = cursor.fetchall()

        try:
            disk_files: Set[str] = set(os.listdir(upload_dir))
        except FileNotFoundError:
            disk_files = set()

        # ONE-WAY SYNC: Remove DB records for missing files
        orphaned_ids = [
            f["id"] for f in db_files if f["stored_filename"] not in disk_files
        ]
        db_filenames = {f["stored_filename"] for f in db_files}

        if orphaned_ids:
            del_cursor = conn.cursor()
            format_strings = ",".join(["%s"] * len(orphaned_ids))
            del_cursor.execute(
                f"DELETE FROM shared_files WHERE id IN ({format_strings})",
                tuple(orphaned_ids),
            )
            conn.commit()
            del_cursor.close()

        # TWO-WAY SYNC: Add DB records for new files
        new_files = disk_files - db_filenames
        for filename in new_files:
            full_path = os.path.join(upload_dir, filename)
            if os.path.isfile(full_path):
                f_size = os.path.getsize(full_path)
                mime, _ = mimetypes.guess_type(full_path)
                add_file_record_and_get_id(
                    filename, filename, mime or "application/octet-stream", f_size
                )

    except Error as e:
        print(f"Sync error: {e}")
    finally:
        if cursor:
            cursor.close()
        if conn and conn.is_connected():
            conn.close()
        print("Sync finished.")


def clear_all_shared_files_records():
    """Deletes ALL shared file records."""
    conn = None
    try:
        conn = get_db_connection()
        if not conn:
            return 0
        cursor = conn.cursor()
        cursor.execute("DELETE FROM shared_files")
        count = cursor.rowcount
        conn.commit()
        return count
    except Error as e:
        if conn:
            conn.rollback()
        return 0
    finally:
        if conn and conn.is_connected():
            conn.close()
