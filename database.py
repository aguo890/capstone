# database.py

import mysql.connector
from mysql.connector import Error
from datetime import datetime
import os
from dotenv import load_dotenv


load_dotenv() # This line loads the variables from .env into os.environ


# Get the password from an environment variable
db_password = os.environ.get('SQL_PASS')

# CRITICAL: Check if the variable was actually found.
# This makes your app fail FAST and LOUD if configuration is missing.
if not db_password:
    raise ValueError("FATAL ERROR: The 'SQL_PASS' environment variable is not set. The application cannot start.")

# --- Your Configuration ---
DB_CONFIG = {
    'host': "localhost",
    'user': "root",
    'password': db_password,
    'database': "testing_facility_database",
    'autocommit': True
}

# ... rest of your database code

def get_db_connection():
    """Establishes and returns a database connection."""
    try:
        # Create database if it doesn't exist
        conn_init = mysql.connector.connect(host=DB_CONFIG['host'], user=DB_CONFIG['user'], password=DB_CONFIG['password'])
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
    cursor.execute("""
        CREATE TABLE IF NOT EXISTS proctors(
            proctor_id int AUTO_INCREMENT, 
            password varchar(50) not null,
            first_name varchar(50) not null, 
            last_name varchar(50) not null,  
            lab_id varchar(50), 
            email varchar(50) not null, 
            PRIMARY KEY (proctor_id)
        );
    """)
    cursor.execute(""" 
        CREATE TABLE IF NOT EXISTS device( 
            device_id int AUTO_INCREMENT, 
            MAC_address varchar(50),
            student_using varchar(50), 
            PRIMARY KEY (device_id)
        );
    """)
    cursor.execute("""
        CREATE TABLE IF NOT EXISTS lab(
            lab_id varchar(50), 
            device_id int, 
            student_email varchar(50), 
            proctor_id int, 
            PRIMARY KEY (lab_id),
            CONSTRAINT fk_lab_device FOREIGN KEY (device_id) REFERENCES device(device_id),
            CONSTRAINT fk_lab_proctor FOREIGN KEY (proctor_id) REFERENCES proctors(proctor_id)
        );
    """)
    cursor.execute("""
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
            CONSTRAINT fk_session_device FOREIGN KEY (device_id) REFERENCES device(device_id)
        );
    """)
    cursor.execute("""
        CREATE TABLE IF NOT EXISTS lab_template( 
            quiz_test varchar(50), 
            session_id int, 
            student_id varchar(50), 
            PRIMARY KEY (session_id),
            CONSTRAINT fk_lab_template_session FOREIGN KEY (session_id) REFERENCES session(session_id)
        );
    """)
    cursor.execute("""
        CREATE TABLE IF NOT EXISTS shared_files (
            file_id INT AUTO_INCREMENT, 
            original_filename VARCHAR(255) NOT NULL,
            stored_filename VARCHAR(255) NOT NULL UNIQUE, 
            file_type VARCHAR(100),
            file_size INT, 
            upload_timestamp TIMESTAMP DEFAULT CURRENT_TIMESTAMP, 
            PRIMARY KEY(file_int)
        );
    """)
    
    cursor.execute("SET FOREIGN_KEY_CHECKS = 1;")
    
    cursor.execute("SELECT COUNT(*) FROM proctors")
    if cursor.fetchone()[0] == 0:
        #... (All your sample data insertion logic remains the same)
        print("Tables are empty. Populating with sample data...")
        proctors = [("pass123", "Alice", "Smith", "LabA", "alice.smith@example.com"), ("pass234", "Bob", "Jones", "LabB", "bob.jones@example.com"), ("pass345", "Carol", "Taylor", "LabC", "carol.taylor@example.com")]
        for p in proctors: cursor.execute("INSERT INTO proctors (password, first_name, last_name, lab_id, email) VALUES (%s, %s, %s, %s, %s)", p)
        
        devices = [("00:11:22:33:44:55", "alice.smith@example.com"), ("66:77:88:99:AA:BB", "bob.jones@example.com"), ("CC:DD:EE:FF:00:11", "carol.taylor@example.com")]
        for d in devices: cursor.execute("INSERT INTO device (MAC_address, student_using) VALUES (%s, %s)", d)
        
        labs = [("LabA", 1, "alice.smith@example.com", 1), ("LabB", 2, "bob.jones@example.com", 2), ("LabC", 3, "carol.taylor@example.com", 3)]
        for lab in labs: cursor.execute("INSERT INTO lab (lab_id, device_id, student_email, proctor_id) VALUES (%s, %s, %s, %s)", lab)

        sessions = [("LabA", "alice.smith@example.com", 1, 1, datetime.now()),("LabB", "bob.jones@example.com", 2, 2, datetime.now()),("LabC", "carol.taylor@example.com", 3, 3, datetime.now())]
        for i, session in enumerate(sessions, 1): cursor.execute("INSERT INTO session (session_id, lab_id, student_email, proctor_id, device_id, date) VALUES (%s, %s, %s, %s, %s, %s)", (i, *session))
        
        lab_templates = [("Quiz1", 1, "alice.smith@example.com"),("Quiz2", 2, "bob.jones@example.com"),("Quiz3", 3, "carol.taylor@example.com")]
        for lt in lab_templates: cursor.execute("INSERT INTO lab_template (quiz_test, session_id, student_id) VALUES (%s, %s, %s)", lt)

        print("Sample data loaded.")
    else:
        print("Database already contains data. Skipping sample data insertion.")

    cursor.close()
    conn.close()

# --- API Helper Functions ---

def get_all_devices():
    """Fetches all records from the device table."""
    conn, cursor = None, None
    try:
        conn = get_db_connection()
        if not conn: return []
        cursor = conn.cursor(dictionary=True)
        cursor.execute("SELECT * FROM device")
        return cursor.fetchall()
    except Error as e:
        print(f"Failed to get devices: {e}")
        return []
    finally:
        if cursor: cursor.close()
        if conn and conn.is_connected(): conn.close()

def add_file_record(original_filename, stored_filename, file_type, file_size):
    conn, cursor = None, None
    try:
        conn = get_db_connection()
        if not conn: return False
        cursor = conn.cursor()
        query = "INSERT INTO shared_files (original_filename, stored_filename, file_type, file_size) VALUES (%s, %s, %s, %s)"
        cursor.execute(query, (original_filename, stored_filename, file_type, file_size))
        # No need for conn.commit() anymore due to autocommit=True
        return True
    except Error as e:
        print(f"Failed to add file record: {e}")
        return False
    finally:
        if cursor: cursor.close()
        if conn and conn.is_connected(): conn.close()

def get_all_files():
    conn, cursor = None, None
    try:
        conn = get_db_connection()
        if not conn: return []
        cursor = conn.cursor(dictionary=True)
        query = "SELECT id, original_filename, stored_filename, file_type, file_size, upload_timestamp FROM shared_files ORDER BY upload_timestamp DESC"
        cursor.execute(query)
        return cursor.fetchall()
    except Error as e:
        print(f"Failed to get files: {e}")
        return []
    finally:
        if cursor: cursor.close()
        if conn and conn.is_connected(): conn.close()



# Add this function to the bottom of your database.py file

def delete_file_record_and_get_filename(file_id: int):
    """
    Deletes a file record by its ID and returns the stored_filename for filesystem deletion.
    Returns: The stored_filename on success, None on failure or if not found.
    """
    conn, cursor = None, None
    try:
        conn = get_db_connection()
        if not conn: return None
        cursor = conn.cursor()
        
        # First, find the stored filename before deleting the record
        cursor.execute("SELECT stored_filename FROM shared_files WHERE id = %s", (file_id,))
        result = cursor.fetchone()
        
        if not result:
            return None # File ID does not exist
        
        stored_filename = result[0]
        
        # Now, delete the record
        cursor.execute("DELETE FROM shared_files WHERE id = %s", (file_id,))
        
        return stored_filename
    except Error as e:
        print(f"Failed to delete file record (ID: {file_id}): {e}")
        return None
    finally:
        if cursor: cursor.close()
        if conn and conn.is_connected(): conn.close()

def get_file_for_student(file_id: int):
    conn = get_db_connection()
    if not conn:
        return None
    
    try:
        cursor = conn.cursor()
        cursor.execute("SELECT stored_filename FROM shared_files WHERE id = %s", (file_id,))
        
        row = cursor.fetchone()
        conn.close()
        
        if row:
            return {
                'file_id': row[0],
                'original_filename': row[1],
                'stored_filename': row[2],
                'file_type': row[3],
                'file_size': row[4],
                'upload_timestamp': row[5]
            }
        return None
        
    except Exception as e:
        print(f"Error fetching file by stored filename: {e}")
        conn.close()
        return None