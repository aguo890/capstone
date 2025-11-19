# frontend\evelina_implementation\database.py
import mysql.connector
from mysql.connector import Error
from datetime import datetime
import os
import mimetypes
from typing import Set


DB_CONFIG = {
    "host": os.getenv("SQL_HOST", "localhost"),
    "user": os.getenv("SQL_USER", "root"),
    "password": os.getenv("SQL_PASS", ""),
    "database": os.getenv("SQL_DB", "testing_facility_database"),
    "autocommit": False,
}

print(f"[DB CONFIG] Connecting to {DB_CONFIG['host']} as {DB_CONFIG['user']}")


def get_db_connection():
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
    Creates all necessary tables if they do not exist and populates them
    with sample data ONLY if they are empty. This is safe to run on every startup.
    """
    conn = get_db_connection()
    if not conn:
        print("Could not connect to the database for initialization.")
        return

    cursor = conn.cursor()

    print("Checking database schema...")

    cursor.execute("SET FOREIGN_KEY_CHECKS = 0;")

    cursor.execute(
        """
        CREATE TABLE IF NOT EXISTS users(
            user_id int AUTO_INCREMENT, 
            email varchar(100) not null,
            password varchar(50) not null,
            first_name varchar(50) not null, 
            last_name varchar(50) not null,
            user_type ENUM('student', 'instructor', 'admin') not null, 
            lab_id varchar(50),
            PRIMARY KEY (user_id)
        );
        """
    )

    cursor.execute(
        """
        CREATE TABLE IF NOT EXISTS proctors(
            proctor_id int AUTO_INCREMENT, 
            password varchar(50) not null,
            first_name varchar(50) not null, 
            last_name varchar(50) not null,  
            lab_id varchar(50), 
            email varchar(50) not null, 
            PRIMARY KEY (proctor_id)
        );
    """
    )

    cursor.execute(
        """
        CREATE TABLE IF NOT EXISTS devices (
            device_id INT AUTO_INCREMENT,
            MAC_address VARCHAR(17) NOT NULL UNIQUE,
            student_using VARCHAR(255),
            PRIMARY KEY (device_id)
        );
        """
    )

    cursor.execute(
        """
        CREATE TABLE IF NOT EXISTS lab(
            lab_id varchar(50), 
            device_id int, 
            student_email varchar(50), 
            proctor_id int, 
            PRIMARY KEY (lab_id),
            CONSTRAINT fk_lab_device FOREIGN KEY (device_id) REFERENCES devices(device_id),
            CONSTRAINT fk_lab_proctor FOREIGN KEY (proctor_id) REFERENCES proctors(proctor_id)
        );
    """
    )
    cursor.execute(
        """
        CREATE TABLE IF NOT EXISTS session(
            session_id int AUTO_INCREMENT, 
            lab_id varchar(50), 
            student_email varchar(50), 
            proctor_id int, 
            device_id int, 
            date DATETIME, 
            PRIMARY KEY (session_id),
            CONSTRAINT fk_session_lab FOREIGN KEY (lab_id) REFERENCES lab(lab_id),
            CONSTRAINT fk_session_proctor FOREIGN KEY (proctor_id) REFERENCES proctors(proctor_id),
            CONSTRAINT fk_session_device FOREIGN KEY (device_id) REFERENCES devices(device_id)
        );
    """
    )
    cursor.execute(
        """
        CREATE TABLE IF NOT EXISTS lab_template( 
            quiz_test varchar(50), 
            session_id int, 
            student_id varchar(50), 
            PRIMARY KEY (session_id),
            CONSTRAINT fk_lab_template_session FOREIGN KEY (session_id) REFERENCES session(session_id)
        );
    """
    )
    cursor.execute(
        """
        CREATE TABLE IF NOT EXISTS shared_files (
            id int AUTO_INCREMENT, 
            original_filename VARCHAR(255) NOT NULL,
            stored_filename VARCHAR(255) NOT NULL UNIQUE, 
            file_type VARCHAR(100),
            file_size int, 
            upload_timestamp TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
            # user_id int,
            PRIMARY KEY (id)
            # FOREIGN KEY (user_id) REFERENCES users(user_id) ON DELETE CASCADE
        );
    """
    )
    cursor.execute(
        """
        CREATE TABLE IF NOT EXISTS students (
            id INT AUTO_INCREMENT,
            name VARCHAR(100) NOT NULL,
            computer_name VARCHAR(50) NOT NULL,
            is_online BOOLEAN DEFAULT FALSE,
            last_seen TIMESTAMP DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP,
            risk_level ENUM('Low', 'Medium', 'High', 'Critical') DEFAULT 'Low',
            current_browsed_url VARCHAR(2048) DEFAULT '',
            last_screenshot_url VARCHAR(2048) DEFAULT '',
            PRIMARY KEY (id)
        );
    """
    )

    cursor.execute("SET FOREIGN_KEY_CHECKS = 1;")

    cursor.execute("SELECT COUNT(*) FROM proctors")
    if cursor.fetchone()[0] == 0:
        print("Tables are empty. Populating with sample data...")

        users = [
            # Students
            ("aaron.smith@example.com", "pass123", "Aaron", "Smith", "student", "LabA"),
            (
                "gustavo.jones@example.com",
                "pass234",
                "Gustavo",
                "Jones",
                "student",
                "LabB",
            ),
            ("joe.taylor@example.com", "pass345", "Joe", "Taylor", "student", "LabC"),
            (
                "evelina.miller@example.com",
                "pass456",
                "Evelins",
                "Miller",
                "student",
                "LabA",
            ),
            ("jacob.jones@example.com", "pass567", "Jacob", "Jones", "student", "LabB"),
            # Instructors
            (
                "anderson@example.com",
                "prof123",
                "John",
                "Anderson",
                "instructor",
                "LabA",
            ),
            (
                "williams@example.com",
                "prof234",
                "Sarah",
                "Williams",
                "instructor",
                "LabB",
            ),
            ("brown@example.com", "prof345", "Michael", "Brown", "instructor", "LabC"),
        ]

        for user in users:
            cursor.execute(
                """INSERT INTO users (email, password, first_name, last_name, user_type, lab_id) 
                   VALUES (%s, %s, %s, %s, %s, %s)""",
                user,
            )

        # Get user IDs for foreign key references
        cursor.execute("SELECT user_id, email FROM users ORDER BY user_id")
        user_map = {email: uid for uid, email in cursor.fetchall()}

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

        print("Sample data loaded.")
    else:
        print("Database already contains data. Skipping sample data insertion.")

    cursor.close()
    conn.close()


# --- API Functions ---


def user_authentication(email: str, password: str):
    conn, cursor = None, None
    try:
        conn = get_db_connection()
        if not conn:
            return None
        cursor = conn.cursor(dictionary=True)

        query = """SELECT user_id, email, first_name, last_name, user_type, lab_id
                   FROM users WHERE email = %s AND password = %s """
        cursor.execute(query, (email, password))
        user = cursor.fetchone()

        return user
    except Error as e:
        print(f"Authentication error: {e}")
        return None
    finally:
        if cursor:
            cursor.close()
        if conn and conn.is_connected():
            conn.close()


def get_all_shared_files():
    conn, cursor = None, None
    try:
        conn = get_db_connection()
        if not conn:
            return []
        cursor = conn.cursor(dictionary=True)
        query = "SELECT id, original_filename, stored_filename, file_type, file_size, upload_timestamp FROM shared_files ORDER BY upload_timestamp DESC"
        cursor.execute(query)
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
    """
    Fetches all records from the students table where the is_online flag is TRUE.
    This directly powers the Student Activity dashboard.
    """
    conn, cursor = None, None
    try:
        conn = get_db_connection()
        if not conn:
            return []
        # dictionary=True is essential for easy conversion to JSON
        cursor = conn.cursor(dictionary=True)
        # The key of this query is the WHERE clause
        query = "SELECT * FROM students WHERE is_online = TRUE"
        cursor.execute(query)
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
    """
    Fetches all devices and joins them with student data to get their live online status.
    This function will replace the old get_all_devices().
    """
    db = get_db_connection()
    cursor = db.cursor(dictionary=True)

    # This LEFT JOIN query is the core of the solution. It gets all devices
    # and includes the 'is_online' status from the students table if a match is found.
    # COALESCE ensures that if a student doesn't exist for a device, it defaults to FALSE (offline).
    # NOTE: The join condition assumes the student's name can be derived from the email.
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
    devices = cursor.fetchall()
    cursor.close()
    db.close()
    return devices


def add_file_record_and_get_id(
    original_filename, stored_filename, file_type, file_size
) -> int | None:
    """
    Adds a file record and returns the new auto-incremented ID for rollback purposes.
    Returns the new ID on success, None on failure.
    """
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


def delete_file_record_and_get_filename(file_id: int) -> str | None:
    """
    Deletes a file record by its ID, commits the change, and returns the stored_filename.
    Used for the user-initiated DELETE endpoint.
    """
    conn = None
    try:
        conn = get_db_connection()
        cursor = conn.cursor(dictionary=True)

        # First, find the stored filename before deleting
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
    """
    Deletes a file record by its ID. Used internally for rolling back failed uploads.
    """
    conn = None
    try:
        conn = get_db_connection()
        cursor = conn.cursor()
        cursor.execute("DELETE FROM shared_files WHERE id = %s", (file_id,))
        conn.commit()
    except Error as e:
        print(f"Error during rollback deletion of file record (ID: {file_id}): {e}")
        if conn:
            conn.rollback()
    finally:
        if conn and conn.is_connected():
            conn.close()


def sync_db_with_filesystem(upload_dir: str):
    """
    Performs a TWO-WAY sync between the filesystem and the database.
    1.  Deletes orphaned database records for files that no longer exist on disk.
    2.  Creates new database records for files that exist on disk but are not in the database.
    """
    print("Running two-way database and filesystem synchronization...")
    conn, cursor = None, None
    try:
        # Step 1: Get all file records from the database
        conn = get_db_connection()
        if not conn:
            print("Sync failed: could not connect to database.")
            return

        cursor = conn.cursor(dictionary=True)
        cursor.execute("SELECT id, stored_filename FROM shared_files")
        db_files = cursor.fetchall()

        # Step 2: Get all actual files from the filesystem
        try:
            # Use a set for efficient lookup
            disk_files: Set[str] = set(os.listdir(upload_dir))
        except FileNotFoundError:
            print(
                f"Warning: Upload directory '{upload_dir}' not found. Assuming no files exist."
            )
            disk_files = set()

        # Step 3: Find and delete orphaned database records (ONE-WAY SYNC - Existing Logic)
        orphaned_file_ids = []
        db_filenames = set()
        for db_file in db_files:
            db_filenames.add(db_file["stored_filename"])
            if db_file["stored_filename"] not in disk_files:
                orphaned_file_ids.append(db_file["id"])

        if orphaned_file_ids:
            print(
                f"Found {len(orphaned_file_ids)} orphaned file record(s). Removing them..."
            )
            # Using a single transaction cursor for deletion
            del_cursor = conn.cursor()
            query_placeholder = ",".join(["%s"] * len(orphaned_file_ids))
            delete_query = f"DELETE FROM shared_files WHERE id IN ({query_placeholder})"
            del_cursor.execute(delete_query, tuple(orphaned_file_ids))
            conn.commit()
            print(f"{del_cursor.rowcount} record(s) deleted successfully.")
            del_cursor.close()
        else:
            print("No orphaned database records found.")

        # Step 4: Find and add orphaned files from the filesystem
        new_files_on_disk = disk_files - db_filenames

        if new_files_on_disk:
            print(
                f"Found {len(new_files_on_disk)} new file(s) on disk. Adding to database..."
            )
            added_count = 0
            for filename in new_files_on_disk:
                try:
                    full_path = os.path.join(upload_dir, filename)

                    # Protect against discovering directories
                    if not os.path.isfile(full_path):
                        continue

                    # Determine missing metadata based on our strategy
                    file_size = os.path.getsize(full_path)
                    mime_type, _ = mimetypes.guess_type(full_path)
                    if mime_type is None:
                        mime_type = "application/octet-stream"  # Sensible default

                    # Original filename defaults to stored filename
                    original_filename = filename

                    print(
                        f"  -> Adding record for: '{filename}' (Size: {file_size}, Type: {mime_type})"
                    )

                    # Use the existing helper function to add the record
                    new_id = add_file_record_and_get_id(
                        original_filename, filename, mime_type, file_size
                    )

                    if new_id:
                        added_count += 1

                except Exception as e:
                    # Log error for a single file but continue with the rest of the sync
                    print(f"    Error processing and adding file '{filename}': {e}")

            print(f"{added_count} new file record(s) added successfully.")
        else:
            print("No new files found on disk to add.")

    except Error as e:
        print(f"An error occurred during DB-filesystem sync: {e}")
        if conn and conn.is_connected():
            conn.rollback()
    finally:
        if cursor:
            cursor.close()
        if conn and conn.is_connected():
            conn.close()
        print("Synchronization process finished.")


def clear_all_shared_files_records():
    """
    Deletes ALL records from the shared_files table. This is a destructive operation.
    Returns the number of rows deleted.
    """
    conn, cursor = None, None
    try:
        conn = get_db_connection()
        if not conn:
            print("Failed to connect to DB for clearing files.")
            return 0

        cursor = conn.cursor()

        # A simple DELETE is transaction-safe. TRUNCATE is faster but sometimes less safe.
        cursor.execute("DELETE FROM shared_files")

        # Get the count of deleted rows before committing
        deleted_row_count = cursor.rowcount

        conn.commit()

        print(
            f"Cleared all shared files from the database. {deleted_row_count} records removed."
        )
        return deleted_row_count
    except Error as e:
        print(f"Failed to clear shared_files table: {e}")
        if conn:
            conn.rollback()
        return 0
    finally:
        if cursor:
            cursor.close()
        if conn and conn.is_connected():
            conn.close()


def get_files_from_directory(upload_dir: str):
    """
    Gets all files from the database that exist in the specified directory.
    Verifies each file exists on disk before including it in results.
    """
    conn, cursor = None, None
    try:
        conn = get_db_connection()
        if not conn:
            return []
        cursor = conn.cursor(dictionary=True)

        # Get all files from database
        query = "SELECT id, original_filename, stored_filename, file_type, file_size, upload_timestamp FROM shared_files ORDER BY upload_timestamp DESC"
        cursor.execute(query)
        all_files = cursor.fetchall()

        # Filter files that exist in the specified directory
        filtered_files = []
        for file in all_files:
            file_path = os.path.join(upload_dir, file["stored_filename"])
            if os.path.exists(file_path):
                filtered_files.append(file)

        return filtered_files
    except Error as e:
        print(f"Failed to get files from directory: {e}")
        return []
    finally:
        if cursor:
            cursor.close()
        if conn and conn.is_connected():
            conn.close()


def get_instructor_files(instructor_upload_dir: str):
    return get_files_from_directory(instructor_upload_dir)


def get_student_files(student_upload_dir: str):
    return get_files_from_directory(student_upload_dir)
