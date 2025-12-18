import mysql.connector
from mysql.connector import Error
from fastapi import HTTPException
import os
from dotenv import load_dotenv
from typing import Generator, Optional  # <-- Added Optional

# Load environment variables from .env file
load_dotenv()

# --- Environment Configuration ---
DB_CONFIG = {
    "host": os.getenv("SQL_HOST", "localhost"),
    "user": os.getenv("SQL_USER", "root"),
    "password": os.getenv("SQL_PASS", ""),
    "database": os.getenv("SQL_DB", "testing_facility_database"),
    "autocommit": False,
    "charset": "utf8mb4",
    "collation": "utf8mb4_unicode_ci",
}


def get_db_connection() -> Optional[mysql.connector.MySQLConnection]:
    """
    Establishes and returns a database connection.
    Ensures the target database exists before connecting to it.
    """
    try:
        # Step 1: Ensure the database exists by connecting without specifying the DB name first
        conn_init = mysql.connector.connect(
            host=DB_CONFIG["host"],
            user=DB_CONFIG["user"],
            password=DB_CONFIG["password"],
        )
        cursor_init = conn_init.cursor()
        # Create database if it doesn't exist
        cursor_init.execute(f"CREATE DATABASE IF NOT EXISTS {DB_CONFIG['database']}")
        cursor_init.close()
        conn_init.close()

        # Step 2: Establish the final connection to the specific database
        connection = mysql.connector.connect(**DB_CONFIG)
        return connection
    except Error as e:
        print(f"Error connecting to MySQL database: {e}")
        return None


def get_db() -> Generator[mysql.connector.MySQLConnection, None, None]:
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
