#
# Find this code (Ctrl-F): The entire contents of backend/app/routers/dev_tools.py
#
# Replace with this:
#
import os
import shutil
import uuid
import random
from pathlib import Path
from fastapi import APIRouter, HTTPException, Depends, Query
import mysql.connector
from mysql.connector import Error
from faker import Faker  # NOTE: Requires `pip install Faker`

from ..core import database
from ..core.config import IS_DEV
from ..services.otp_service import get_stored_otp
from ..core.security import require_admin, require_instructor, hash_password

router = APIRouter(prefix="/api/dev", tags=["Development Tools"])
fake = Faker()

# --- SEEDER CONFIGURATION ---
NUM_INSTRUCTORS = 20
NUM_STUDENTS = 400
NUM_SECTIONS = 25
# --- END CONFIGURATION ---


def _ensure_database_exists():
    """Creates the database if it doesn't exist, then reconnects to it."""
    from ..core.database import DB_HOST, DB_PORT, DB_USER, DB_PASSWORD, DB_NAME
    
    print("  - Checking if database exists...")
    try:
        # Connect without specifying a database
        temp_conn = mysql.connector.connect(
            host=DB_HOST,
            port=DB_PORT,
            user=DB_USER,
            password=DB_PASSWORD,
        )
        temp_cursor = temp_conn.cursor()
        temp_cursor.execute(f"CREATE DATABASE IF NOT EXISTS {DB_NAME}")
        temp_cursor.close()
        temp_conn.close()
        print(f"  - ✅ Database '{DB_NAME}' is ready.")
        
        # Now connect to the actual database
        conn = mysql.connector.connect(
            host=DB_HOST,
            port=DB_PORT,
            user=DB_USER,
            password=DB_PASSWORD,
            database=DB_NAME,
        )
        return conn
    except Error as e:
        print(f"  - ❌ Failed to create/connect to database: {e}")
        raise e


def comprehensive_seed_database_v3(conn: mysql.connector.MySQLConnection = None):
    """
    JEGA COMPREHENSIVE SEED v3.0 (Optimized High-Volume)
    Wipes and programmatically rebuilds the database using a single transaction for maximum speed.
    Creates the database if it doesn't exist.
    """
    print("--- 🚀 Starting Optimized High-Volume Seeding v3.0 🚀 ---")
    
    # If no connection provided or database doesn't exist, create it
    if conn is None:
        conn = _ensure_database_exists()
    
    cursor = conn.cursor()

    try:
        # --- 1. PRE-SEED PREPARATION: WIPE DATA & RECREATE SCHEMA ---
        print("  - Step 1: Recreating database schema...")
        base_data_dir = Path(__file__).resolve().parent.parent / "data"
        instructor_files_path = base_data_dir / "instructor_files"
        student_submissions_path = base_data_dir / "student_submissions"

        if instructor_files_path.exists():
            shutil.rmtree(instructor_files_path)
        if student_submissions_path.exists():
            shutil.rmtree(student_submissions_path)
        os.makedirs(instructor_files_path, exist_ok=True)
        os.makedirs(student_submissions_path, exist_ok=True)

        # Use _recreate_tables from database.py to properly drop and recreate schema
        database._recreate_tables(cursor)
        conn.commit()
        print("  - ✅ Step 1 Complete: Schema recreated successfully.")

        # --- DATA GENERATION (IN-MEMORY) ---
        print("  - Step 2: Generating all data in-memory...")
        
        # ENFORCE DETERMINISM
        Faker.seed(42)
        random.seed(42)
        
        hashed_pw = hash_password("hardtoguesspassword")

        # Generate Users
        # --- Core Test Accounts (Standardized Ranges) ---
        users_to_seed = [
            # Primary Test Admin (G9 Series)
            ("G99999999", "admin@test.com", hashed_pw, "Super", "Admin", "admin"),
            # Real Admin
            ("G33870729", "aguo890@gwmail.gwu.edu", hashed_pw, "Aaron", "Guo", "admin"),
            
            # Test Instructors (G8 Series)
            ("G88888888", "prof@test.com", hashed_pw, "Jega", "Capstone", "instructor"),
            ("G88888887", "other_prof@test.com", hashed_pw, "John", "Doe", "instructor"),
        ]

        # --- Test Students A-Z (G2 Series - Fixed) ---
        # Predictable GWIDs for testing (G20000000 - G20000025)
        test_student_gwids = set()
        for i, char in enumerate("abcdefghijklmnopqrstuvwxyz"):
            gwid = f"G{20000000 + i}"
            email = f"student_{char}@test.com"
            first_name = char.upper()
            last_name = f"Student_{char.upper()}"
            users_to_seed.append((gwid, email, hashed_pw, first_name, last_name, "student"))
            test_student_gwids.add(gwid)

        # --- Dynamically Generated Instructors and Students ---
        # INSTRUCTORS: G8 Series (Start at G80000000)
        # We skip the ones we manually added above (G88888888, G88888887 are high, so 0-19 are safe)
        instructor_gwids = [f"G8{i:07d}" for i in range(NUM_INSTRUCTORS)]
        
        # STUDENTS: G2 Series (Start at G20001000 to leave room for manual A-Z)
        dynamic_student_gwids = [f"G2{i+1000:07d}" for i in range(NUM_STUDENTS)]
        
        # For enrollments, include both dynamic and test students
        student_gwids = dynamic_student_gwids + list(test_student_gwids)
        
        for i, gwid in enumerate(instructor_gwids):
            last_name = fake.last_name()
            users_to_seed.append(
                (
                    gwid,
                    f"prof.{last_name.lower()}{i}@test.com",
                    hashed_pw,
                    fake.first_name(),
                    last_name,
                    "instructor",
                )
            )
            
        # Generate dynamic students (G2XXXXXXX)
        for i, gwid in enumerate(dynamic_student_gwids):
            last_name = fake.last_name()
            users_to_seed.append(
                (
                    gwid,
                    f"{fake.first_name()[0].lower()}.{last_name.lower()}{i}@test.com",
                    hashed_pw,
                    fake.first_name(),
                    last_name,
                    "student",
                )
            )

        # --- Generate Sections ---
        # Create a lookup for test student GWIDs by letter
        user_gwids = {f"student_{char}": f"G{20000000 + i}" for i, char in enumerate("abcdefghijklmnopqrstuvwxyz")}
        user_gwids["admin"] = "G99999999"
        user_gwids["prof"] = "G88888888"
        user_gwids["other_prof"] = "G88888887"

        # Specific GWU courses from seed_development_data
        gw_sections = [
            # (crn, subject, section_number, course_name, instructor_gwid)
            ("43685", "CSCI 1111", "10", "Introduction to Software Development", user_gwids["prof"]),
            ("43686", "CSCI 1111", "11", "Introduction to Software Development", user_gwids["prof"]),
            ("44900", "CSCI 1012", "10", "Introduction to Programming with Python", user_gwids["prof"]),
            ("46084", "CSCI 1012", "12", "Introduction to Programming with Python", user_gwids["prof"]),
            ("43428", "CSCI 1022", "10", "Introduction to Internet Technology", user_gwids["prof"]),
            ("43433", "CSCI 1023", "10", "Introduction to Web Software Development", user_gwids["prof"]),
            ("43687", "CSCI 2113", "10", "Data Structures and Algorithms", user_gwids["prof"]),
            ("43688", "CSCI 4531", "10", "Operating Systems", user_gwids["other_prof"]),
        ]

        # Build sections_to_seed with auto-incrementing section_id, track IDs by key
        sections_to_seed = []
        section_id_map = {}  # Maps "CSCI 1111-10" -> section_id
        next_section_id = 1

        for crn, subject, sect_num, course_name, prof_id in gw_sections:
            section_key = f"{subject}-{sect_num}"
            sections_to_seed.append((next_section_id, crn, subject, sect_num, course_name, prof_id))
            section_id_map[section_key] = next_section_id
            next_section_id += 1

        # Also add dynamically generated sections for high-volume testing
        course_templates = {
            "1000": [("CSCI", "Intro to Programming")],
            "2000": [("CSCI", "Data Structures")],
            "3000": [("CSCI", "Algorithms")],
            "4000": [("CSCI", "Computer Security")],
            "6000": [("CSCI", "Advanced Software Paradigms")],
        }
        for i in range(NUM_SECTIONS):
            level = random.choice(list(course_templates.keys()))
            subject, name = random.choice(course_templates[level])
            sections_to_seed.append((
                next_section_id,
                f"9{i:04d}",  # CRN starting with 9 to avoid collision
                subject,
                f"{random.randint(int(level), int(level)+999)}-{10 + i}",
                name,
                random.choice(instructor_gwids),
            ))
            next_section_id += 1

        # All section IDs for random enrollment purposes
        all_section_ids = list(range(1, next_section_id))

        # --- Generate Enrollments ---
        enrollments_to_seed = []

        # Specific enrollments from seed_development_data (for predictable testing)
        # CSCI 1111-10: student_a is TA, students b-m are enrolled
        enrollments_to_seed.append((user_gwids["student_a"], section_id_map["CSCI 1111-10"], "ta"))
        for char in "bcdefghijklm":
            enrollments_to_seed.append((user_gwids[f"student_{char}"], section_id_map["CSCI 1111-10"], "student"))

        # CSCI 1111-11: student_n is TA, students a,o-z are enrolled
        enrollments_to_seed.append((user_gwids["student_n"], section_id_map["CSCI 1111-11"], "ta"))
        for char in "aopqrstuvwxyz":
            enrollments_to_seed.append((user_gwids[f"student_{char}"], section_id_map["CSCI 1111-11"], "student"))

        # CSCI 2113-10: student_c is TA, students a,d,e,f,g are enrolled
        enrollments_to_seed.append((user_gwids["student_c"], section_id_map["CSCI 2113-10"], "ta"))
        for char in "adefg":
            enrollments_to_seed.append((user_gwids[f"student_{char}"], section_id_map["CSCI 2113-10"], "student"))

        # CSCI 4531-10: prof is enrolled as student, students x,y,z are enrolled
        enrollments_to_seed.append((user_gwids["prof"], section_id_map["CSCI 4531-10"], "student"))
        for char in "xyz":
            enrollments_to_seed.append((user_gwids[f"student_{char}"], section_id_map["CSCI 4531-10"], "student"))

        # Also add random enrollments for dynamic students (high-volume testing)
        for gwid in dynamic_student_gwids:
            for section_id in random.sample(all_section_ids, random.randint(1, 4)):
                enrollments_to_seed.append((gwid, section_id, "student"))

        print("  - ✅ Step 2 Complete: Data generated.")

        # --- 3. DATABASE BULK INSERT (SINGLE TRANSACTION) ---
        print("  - Step 3: Starting single transaction bulk insert...")

        # OPTIMIZATION: Start a single transaction for all inserts
        conn.start_transaction()

        cursor.executemany(
            "INSERT INTO users (gwid, email, password, first_name, last_name, role) VALUES (%s, %s, %s, %s, %s, %s)",
            users_to_seed,
        )
        print(f"    - Inserted {cursor.rowcount} users.")
        cursor.executemany(
            "INSERT INTO sections (section_id, crn, subject, section_number, course_name, instructor_id) VALUES (%s, %s, %s, %s, %s, %s)",
            sections_to_seed,
        )
        print(f"    - Inserted {cursor.rowcount} sections.")
        cursor.executemany(
            "INSERT INTO enrollments (user_id, section_id, role) VALUES (%s, %s, %s)",
            enrollments_to_seed,
        )
        print(f"    - Inserted {cursor.rowcount} enrollments.")

        # Seed supporting tables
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

        layout_table_to_seed = [(1, "Front Table", 1, 10, 50, 50, 200, 120, 0, 2, 5)]
        cursor.executemany(
            "INSERT INTO layout_tables (id, label, start_device_id, end_device_id, ui_x, ui_y, width, height, rotation, grid_rows, grid_cols) VALUES (%s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s)",
            layout_table_to_seed,
        )

        # Only create a few files to keep seeding fast
        # (This part is I/O bound to disk, not DB)
        shared_files_to_insert = []
        for section_id in all_section_ids[:5]:
            section_path = instructor_files_path / str(section_id)
            os.makedirs(section_path, exist_ok=True)
            original_name, stored_name = (
                f"Syllabus_{section_id}.pdf",
                f"{uuid.uuid4()}.pdf",
            )
            with open(section_path / stored_name, "w") as f:
                f.write("Syllabus")
            shared_files_to_insert.append(
                (
                    random.choice(instructor_gwids),
                    section_id,
                    original_name,
                    stored_name,
                    "application/pdf",
                    1024,
                )
            )
        cursor.executemany(
            "INSERT INTO shared_files (user_id, section_id, original_filename, stored_filename, file_type, file_size) VALUES (%s, %s, %s, %s, %s, %s)",
            shared_files_to_insert,
        )

        # OPTIMIZATION: Commit the transaction after all inserts are successful
        conn.commit()
        print("  - ✅ Step 3 Complete: Bulk insert transaction committed.")

    except Error as e:
        print(f"  - ❌ FATAL ERROR during seeding: {e}")
        print("  - Rolling back transaction...")
        conn.rollback()  # Rollback on any failure
        raise e  # Re-raise the exception to report it to FastAPI
    finally:
        # OPTIMIZATION: Always re-enable checks, even if the script fails
        print("  - Finalizing: Re-enabling foreign key checks.")
        cursor.execute("SET FOREIGN_KEY_CHECKS = 1;")
        cursor.close()
        print("--- ✅ Seeding Complete. Database is ready. ---")


@router.post("/seed")
def seed_dev_env():
    """DEV ONLY: Wipes DB and performs an optimized, high-volume data seed. Creates DB if it doesn't exist."""
    if not IS_DEV:
        raise HTTPException(status_code=403, detail="Not in Development Mode")
    try:
        # Don't use Depends(get_db) - let the seeder create the DB if needed
        comprehensive_seed_database_v3(conn=None)
        return {
            "message": "Development environment seeded successfully with high-volume data."
        }
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Seeding failed: {str(e)}")


@router.get("/get-otp")
def get_otp_for_testing(email: str = Query(...)):
    """DEV ONLY: Exposes OTP for automated testing."""
    if not IS_DEV:
        raise HTTPException(status_code=404, detail="Endpoint not found.")
    otp_code = get_stored_otp(email)
    if not otp_code:
        raise HTTPException(status_code=404, detail=f"No active OTP found for {email}")
    return {"otp": otp_code}


# --- Lab Simulation & Actions (unchanged) ---
@router.post("/simulate/event", summary="Simulate a single device event")
def trigger_simulation(
    section_id: int = 1,
    db=Depends(database.get_db),
    user: dict = Depends(require_instructor),
):
    return database.simulate_live_activity(conn=db, section_id=section_id)


@router.post("/simulate/bulk", summary="Simulate multiple device events")
def trigger_bulk_simulation(
    action: str = "login_surge",
    count: int = 5,
    section_id: int = 1,
    db=Depends(database.get_db),
    user: dict = Depends(require_instructor),
):
    return database.simulate_bulk_activity(
        conn=db, action_type=action, count=count, section_id=section_id
    )


@router.post("/actions/flush_room", summary="Forcefully clear all lab connections")
def force_flush_lab_room(
    db=Depends(database.get_db), admin_user: dict = Depends(require_admin)
):
    try:
        cleared_count = database.force_room_flush(conn=db)
        return {
            "status": "success",
            "message": f"Successfully flushed {cleared_count} connections.",
        }
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))
