# File is deprecated, this has no use.

from dotenv import l

oad_dotenv

load_dotenv()  # <--- CRITICAL: Loads environment variables from .env

import database
import mysql.connector
import os

print(f"--- RESTORING SYSTEM ADMIN ---")
print(f"Connecting as: {os.getenv('SQL_USER', 'root')}")

conn = database.get_db_connection()

if conn:
    cursor = conn.cursor()

    try:
        # 1. Force Delete existing admin to clear conflicts
        print("Cleaning old admin records...")
        cursor.execute("DELETE FROM users WHERE email = 'aguo890@gwmail.gwu.edu'")
        cursor.execute("DELETE FROM users WHERE gwid = 'G33870729'")

        # 2. Re-insert cleanly
        print("Creating new Admin account...")
        cursor.execute(
            """
            INSERT INTO users (gwid, email, password, first_name, last_name, role)
            VALUES (%s, %s, %s, %s, %s, %s)
        """,
            (
                "G33870729",
                "aguo890@gwmail.gwu.edu",
                "hardtoguesspassword",
                "System",
                "Admin",
                "admin",
            ),
        )

        conn.commit()
        print("SUCCESS: Admin reset.")
        print("Login: aguo890@gwmail.gwu.edu")
        print("Pass:  hardtoguesspassword")

    except Exception as e:
        print(f"SQL Error: {e}")
    finally:
        conn.close()
else:
    print("ERROR: Still could not connect. Check your .env file in the backend folder.")
