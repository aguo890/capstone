import requests
import mysql.connector
import os
from dotenv import load_dotenv

# Load environment variables
load_dotenv()

# Configuration
API_URL = "http://localhost:8000"
DB_CONFIG = {
    "host": os.getenv("SQL_HOST", "localhost"),
    "user": os.getenv("SQL_USER", "root"),
    "password": os.getenv("SQL_PASS", ""),
    "database": os.getenv("SQL_DB", "testing_facility_database"),
}


def print_pass(msg):
    print(f"✅ PASS: {msg}")


def print_fail(msg):
    print(f"❌ FAIL: {msg}")


def check_server_ping():
    try:
        response = requests.get(f"{API_URL}/")
        if response.status_code == 200:
            print_pass("Server is reachable (Root Endpoint).")
            return True
        else:
            print_fail(f"Server returned {response.status_code}")
            return False
    except Exception as e:
        print_fail(f"Could not connect to server: {e}")
        return False


def check_database_schema():
    try:
        conn = mysql.connector.connect(**DB_CONFIG)
        cursor = conn.cursor()

        # Check if 'shared_files' table exists
        cursor.execute("SHOW TABLES LIKE 'shared_files'")
        if not cursor.fetchone():
            print_fail("Table 'shared_files' does not exist.")
            return False

        # Check if 'user_id' column exists in 'shared_files'
        cursor.execute("DESCRIBE shared_files")
        columns = [row[0] for row in cursor.fetchall()]

        if "user_id" in columns:
            print_pass("Database schema is correct (shared_files has user_id).")
            conn.close()
            return True
        else:
            print_fail(
                "Column 'user_id' missing in 'shared_files'. Run database initialization."
            )
            conn.close()
            return False

    except mysql.connector.Error as err:
        print_fail(f"Database connection error: {err}")
        return False


def check_student_upload_endpoint():
    """
    Checks if the specific student upload endpoint is registered.
    """
    try:
        # We try to hit the GET endpoint for listing student files
        response = requests.get(f"{API_URL}/api/files/student")
        if response.status_code == 200:
            data = response.json()
            print_pass(
                f"Student Files Endpoint is active. (Records found: {len(data)})"
            )
            return True
        else:
            print_fail(f"Student Files Endpoint returned {response.status_code}")
            return False
    except Exception as e:
        print_fail(f"Error checking endpoint: {e}")
        return False


if __name__ == "__main__":
    print("--- JEGA Backend Health Check ---")

    server_ok = check_server_ping()
    db_ok = check_database_schema()

    if server_ok and db_ok:
        endpoint_ok = check_student_upload_endpoint()
        if endpoint_ok:
            print("\n🚀 SYSTEM STATUS: GREEN. Ready for Frontend Integration.")
        else:
            print(
                "\n⚠️ SYSTEM STATUS: YELLOW. Core OK, but endpoints behaving unexpectedly."
            )
    else:
        print("\n🛑 SYSTEM STATUS: RED. Fix Database or Server startup.")
