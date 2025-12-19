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
from ..core.security import require_admin, hash_password

router = APIRouter(prefix="/api/dev", tags=["Development Tools"])
fake = Faker()

# --- SEEDER CONFIGURATION ---
NUM_INSTRUCTORS = 20
NUM_STUDENTS = 400
NUM_SECTIONS = 25
# --- END CONFIGURATION ---


def comprehensive_seed_database_v3(conn: mysql.connector.MySQLConnection):
    """
    JEGA COMPREHENSIVE SEED v3.0 (Optimized High-Volume)
    Wipes and programmatically rebuilds the database using a single transaction for maximum speed.
    """
    print("--- 🚀 Starting Optimized High-Volume Seeding v3.0 🚀 ---")
    cursor = conn.cursor()

    try:
        # --- 1. PRE-SEED PREPARATION: WIPE DATA & DISABLE CONSTRAINTS ---
        print("  - Step 1: Wiping data and preparing for bulk load...")
        base_data_dir = Path(__file__).resolve().parent.parent / "data"
        instructor_files_path = base_data_dir / "instructor_files"
        student_submissions_path = base_data_dir / "student_submissions"

        if instructor_files_path.exists():
            shutil.rmtree(instructor_files_path)
        if student_submissions_path.exists():
            shutil.rmtree(student_submissions_path)
        os.makedirs(instructor_files_path, exist_ok=True)
        os.makedirs(student_submissions_path, exist_ok=True)

        tables_to_truncate = [
            "audit_logs",
            "enrollments",
            "shared_files",
            "active_connections",
            "layout_tables",
            "devices",
            "sections",
            "users",
        ]

        # OPTIMIZATION: Disable checks for the entire operation
        cursor.execute("SET FOREIGN_KEY_CHECKS = 0;")
        for table in tables_to_truncate:
            cursor.execute(f"TRUNCATE TABLE {table};")
        print("  - ✅ Step 1 Complete: Wipe successful, constraints disabled.")

        # --- DATA GENERATION (IN-MEMORY) ---
        print("  - Step 2: Generating all data in-memory...")
        hashed_pw = hash_password("hardtoguesspassword")

        # Generate Users
        users_to_seed = [
            ("G00000001", "admin@test.com", hashed_pw, "Admin", "User", "admin"),
            ("G99999999", "s_ta_hybrid@test.com", hashed_pw, "Hybrid", "TA", "student"),
        ]
        instructor_gwids = [f"G1{i:07d}" for i in range(NUM_INSTRUCTORS)]
        student_gwids = [f"G2{i:07d}" for i in range(NUM_STUDENTS)] + ["G99999999"]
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
        for i, gwid in enumerate([g for g in student_gwids if g != "G99999999"]):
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

        # Generate Sections
        course_templates = {
            "1000": [("CSCI", "Intro to Programming")],
            "2000": [("CSCI", "Data Structures")],
            "3000": [("CSCI", "Algorithms")],
            "4000": [("CSCI", "Computer Security")],
            "6000": [("CSCI", "Advanced Software Paradigms")],
        }
        sections_to_seed = []
        section_ids = list(range(1, NUM_SECTIONS + 1))
        for i, section_id in enumerate(section_ids):
            level = random.choice(list(course_templates.keys()))
            subject, name = random.choice(course_templates[level])
            sections_to_seed.append(
                (
                    section_id,
                    f"2{i:04d}",
                    subject,
                    f"{random.randint(int(level), int(level)+999)}-10",
                    name,
                    random.choice(instructor_gwids),
                )
            )

        # Generate Enrollments
        enrollments_to_seed = []
        ta_section, student_section = random.sample(section_ids, 2)
        enrollments_to_seed.extend(
            [("G99999999", ta_section, "ta"), ("G99999999", student_section, "student")]
        )
        for gwid in [g for g in student_gwids if g != "G99999999"]:
            for section_id in random.sample(section_ids, random.randint(1, 4)):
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
        devices_to_seed = [
            (i, f"DEV-{i:03d}", f"00:00:00:00:00:{i:02x}") for i in range(1, 41)
        ]
        cursor.executemany(
            "INSERT INTO devices (id, name, mac_address) VALUES (%s, %s, %s)",
            devices_to_seed,
        )
        layout_table_to_seed = [(1, "Front Table", 1, 10, 50, 50, 200, 120, 0, 2, 5)]
        cursor.executemany(
            "INSERT INTO layout_tables (id, label, start_device_id, end_device_id, ui_x, ui_y, width, height, rotation, grid_rows, grid_cols) VALUES (%s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s)",
            layout_table_to_seed,
        )

        # Only create a few files to keep seeding fast
        # (This part is I/O bound to disk, not DB)
        shared_files_to_insert = []
        for section_id in section_ids[:5]:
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
def seed_dev_env(db=Depends(database.get_db)):
    """DEV ONLY: Wipes DB and performs an optimized, high-volume data seed."""
    if not IS_DEV:
        raise HTTPException(status_code=403, detail="Not in Development Mode")
    try:
        comprehensive_seed_database_v3(db)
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
    admin_user: dict = Depends(require_admin),
):
    return database.simulate_live_activity(conn=db, section_id=section_id)


@router.post("/simulate/bulk", summary="Simulate multiple device events")
def trigger_bulk_simulation(
    action: str = "login_surge",
    count: int = 5,
    section_id: int = 1,
    db=Depends(database.get_db),
    admin_user: dict = Depends(require_admin),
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
