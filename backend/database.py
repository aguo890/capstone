import mysql.connector
from mysql.connector import Error
from datetime import datetime
import os
import mimetypes  # For determining file content types
from typing import Set  # For type hinting a set of strings


# --- Environment Configuration ---
DB_CONFIG = {
    "host": os.getenv("SQL_HOST", "localhost"),  # e.g., "db" if using Docker Compose
    "user": os.getenv("SQL_USER", "root"),
    "password": os.getenv("SQL_PASS", ""),
    "database": os.getenv("SQL_DB", "testing_facility_database"),
    "autocommit": False,
}

# Validate configuration
# if not DB_CONFIG["password"]:
#     raise ValueError("FATAL ERROR: 'SQL_PASS' environment variable is not set.")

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
    # ... (all your CREATE TABLE statements remain the same) ...
    # --- Create All Application Tables (if they don't exist) ---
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
    # Create devices table
    cursor.execute(
        """
        CREATE TABLE IF NOT EXISTS devices (
            device_id INT AUTO_INCREMENT PRIMARY KEY,
            MAC_address VARCHAR(17) NOT NULL UNIQUE,
            student_using VARCHAR(255)
        );
        """
    )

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
    cursor.execute(
        """
        CREATE TABLE IF NOT EXISTS lab_template( 
            quiz_test varchar(50), session_id int, student_id varchar(50), 
            PRIMARY KEY (session_id),
            CONSTRAINT fk_lab_template_session FOREIGN KEY (session_id) REFERENCES session(session_id)
        );
    """
    )
    cursor.execute(
        """
        CREATE TABLE IF NOT EXISTS shared_files (
            id INT AUTO_INCREMENT PRIMARY KEY, original_filename VARCHAR(255) NOT NULL,
            stored_filename VARCHAR(255) NOT NULL UNIQUE, file_type VARCHAR(100),
            file_size INT, upload_timestamp TIMESTAMP DEFAULT CURRENT_TIMESTAMP
        );
    """
    )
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

    cursor.execute("SELECT COUNT(*) FROM proctors")
    if cursor.fetchone()[0] == 0:
        # ... (All your sample data insertion logic remains the same)
        print("Tables are empty. Populating with sample data...")

        cursor.execute(
            """
            INSERT INTO students (name, computer_name, is_online, risk_level, current_browsed_url, last_screenshot_url) VALUES
            ('Alice Smith', 'LAB-PC-01', TRUE, 'Low', 'https://www.university.edu/testing-portal', 'https://via.placeholder.com/400x225.png/008000/FFFFFF?text=Activity+Looks+OK'),
            ('Bob Jones', 'LAB-PC-02', TRUE, 'Critical', 'https://www.social-network.com/feed', 'https://via.placeholder.com/400x225.png/DC143C/FFFFFF?text=CRITICAL:+Social+Media'),
            ('Carol Taylor', 'LAB-PC-03', FALSE, 'Medium', 'https://www.news-website.com/article', 'https://via.placeholder.com/400x225.png/FFD700/000000?text=MEDIUM:+News+Site'),
            ('Diana Miller', 'LAB-PC-04', TRUE, 'High', 'https://stackoverflow.com/questions/ask', 'https://via.placeholder.com/400x225.png/FF8C00/FFFFFF?text=HIGH:+Stack+Overflow'),
            ('Ethan Jones', 'LAB-PC-05', FALSE, 'Low', 'https://www.university.edu/testing-portal/section-2', 'https://via.placeholder.com/400x225.png/008000/FFFFFF?text=OK:+Testing+Portal');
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
            # --- NEW DUMMY DATA ---
            ("1A:2B:3C:4D:5E:6F", "diana.miller@example.com"),  # <-- ADD THIS LINE
            ("F6:E5:D4:C3:B2:A1", "ethan.jones@example.com"),  # <-- ADD THIS LINE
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

        conn.commit()  # <-- ADD THIS LINE HERE to save the data

        print("Sample data loaded.")
    else:
        print("Database already contains data. Skipping sample data insertion.")

    cursor.close()
    conn.close()


# --- API Helper Functions ---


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


# Add this function to the bottom of your database.py file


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


# In backend/database.py


# REPLACEMENT for add_file_record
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

        new_id = cursor.lastrowid  # Get the ID of the row we just inserted
        conn.commit()  # MODIFIED: Explicitly commit the transaction

        return new_id
    except Error as e:
        print(f"Failed to add file record: {e}")
        if conn:
            conn.rollback()  # MODIFIED: Rollback changes if an error occurs
        return None
    finally:
        if conn and conn.is_connected():
            cursor.close()
            conn.close()


# In backend/database.py


# FIXED version of your existing delete function
def delete_file_record_and_get_filename(file_id: int) -> str | None:
    """
    Deletes a file record by its ID, commits the change, and returns the stored_filename.
    Used for the user-initiated DELETE endpoint.
    """
    conn = None
    try:
        conn = get_db_connection()
        cursor = conn.cursor(dictionary=True)  # Using dictionary=True is often easier

        # First, find the stored filename before deleting
        cursor.execute(
            "SELECT stored_filename FROM shared_files WHERE id = %s", (file_id,)
        )
        result = cursor.fetchone()

        if not result:
            return None  # File ID does not exist

        stored_filename = result["stored_filename"]

        # Now, delete the record
        cursor.execute("DELETE FROM shared_files WHERE id = %s", (file_id,))
        conn.commit()  # MODIFIED: This is critical to make the deletion permanent!

        return stored_filename
    except Error as e:
        print(f"Failed to delete file record (ID: {file_id}): {e}")
        if conn:
            conn.rollback()  # Good practice to rollback on error
        return None
    finally:
        if conn and conn.is_connected():
            cursor.close()
            conn.close()


# In backend/database.py


# NEW function required for the upload rollback logic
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


# In backend/database.py

# ... (add this new function at the end of the file) ...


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
        db_filenames = set()  # Keep track of filenames that are in the DB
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

        # --- NEW LOGIC FOR TWO-WAY SYNC ---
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
                    # NOTE: This function opens and closes its own connection. In a high-performance
                    # scenario, you might pass the existing `conn` object to it.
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
            conn.rollback()  # Rollback changes if any part of the main transaction fails
    finally:
        if cursor:
            cursor.close()
        if conn and conn.is_connected():
            conn.close()
        print("Synchronization process finished.")


# In backend/database.py

# ... (add this new function at the end of the file, after sync_db_with_filesystem) ...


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
        return 0  # Indicate failure
    finally:
        if cursor:
            cursor.close()
        if conn and conn.is_connected():
            conn.close()
