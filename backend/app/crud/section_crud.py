from mysql.connector import Error
from .admin_crud import log_audit_action
import os
import shutil
from typing import Optional
import re
import random
from pathlib import Path

# --- DIRECTORY CONFIGURATION ---
# Assumes structure: backend/app/crud/section_crud.py -> Base is backend/app/data/
BASE_DIR = Path(__file__).resolve().parent.parent / "data"

INSTRUCTOR_DIR = BASE_DIR / "instructor_files"
STUDENT_DIR = BASE_DIR / "student_submissions"

# Ensure directories exist
os.makedirs(INSTRUCTOR_DIR, exist_ok=True)
os.makedirs(STUDENT_DIR, exist_ok=True)
# ------------------------------


def is_user_enrolled(conn, gwid: str, section_id: int) -> bool:
    """Checks if a user is currently enrolled (student or TA) in a specific section."""
    if not conn:
        return False
    try:
        with conn.cursor() as cursor:
            query = "SELECT 1 FROM enrollments WHERE user_id = %s AND section_id = %s LIMIT 1"
            cursor.execute(query, (gwid, section_id))
            return cursor.fetchone() is not None
    except Error as e:
        print(f"Database error during enrollment check: {e}")
        return False


def is_user_instructor_or_ta(conn, gwid: str, section_id: int) -> bool:
    """Checks if a user is the instructor OR a TA for a specific section."""
    if not conn:
        return False
    try:
        with conn.cursor() as cursor:
            query = """
                SELECT 1 FROM sections s
                LEFT JOIN enrollments e ON s.section_id = e.section_id 
                    AND e.user_id = %s AND e.role = 'ta'
                WHERE s.section_id = %s 
                AND (s.instructor_id = %s OR e.enrollment_id IS NOT NULL)
                LIMIT 1
            """
            cursor.execute(query, (gwid, section_id, gwid))
            return cursor.fetchone() is not None
    except Error as e:
        print(f"❌ SECTION CRUD Error: {e}")
        return False


def can_user_access_section(conn, gwid: str, section_id: int) -> bool:
    """
    Returns True if the user is Instructor, Student, or TA.
    """
    if not conn:
        return False
    try:
        with conn.cursor() as cursor:
            query = """
                SELECT 1 FROM sections s
                LEFT JOIN enrollments e ON s.section_id = e.section_id AND e.user_id = %s
                WHERE s.section_id = %s 
                AND (s.instructor_id = %s OR e.enrollment_id IS NOT NULL)
                LIMIT 1
            """
            cursor.execute(query, (gwid, section_id, gwid))
            return cursor.fetchone() is not None
    except Error:
        return False


def get_instructor_sections(conn, user_id: str):
    """
    Retrieves sections where the user is EITHER:
    1. The Instructor of Record.
    2. An enrolled TA.
    Strictly EXCLUDES sections where the user is just a 'student'.
    """
    print(f"🕵️‍♀️ DEBUG CRUD: Fetching INSTRUCTOR/TA sections for {user_id}")

    with conn.cursor(dictionary=True) as cursor:
        query = """
            SELECT DISTINCT
                s.section_id, 
                s.crn,
                s.subject,
                s.course_name, 
                s.section_number, 
                s.instructor_id,
                u.first_name as instructor_first,
                u.last_name as instructor_last,
                (SELECT COUNT(*) FROM enrollments e_count 
                 WHERE e_count.section_id = s.section_id AND e_count.role = 'student') as student_count,
                e.role as enrollment_role
            FROM sections s
            JOIN users u ON s.instructor_id = u.gwid
            LEFT JOIN enrollments e ON s.section_id = e.section_id AND e.user_id = %s
            WHERE s.instructor_id = %s OR (e.user_id = %s AND e.role = 'ta')
        """
        # Note: Added `AND e.user_id = %s` to the JOIN ON clause for cleaner filtering,
        # though the WHERE clause handles the logic efficiently too.

        cursor.execute(query, (user_id, user_id, user_id))
        results = cursor.fetchall()

        print(f"   found {len(results)} qualifying sections.")
        for r in results:
            role = r.get("my_role")
            inst_id = r.get("instructor_id")
            reason = "INSTRUCTOR" if inst_id == user_id else f"ROLE={role}"
            print(f"   -> [{r['subject']}] included because: {reason}")

        return results


def get_student_sections(conn, student_gwid: str):
    """
    Retrieves all sections a user is enrolled in.
    HYBRID UPDATE:
    1. Returns both Student and TA enrollments (removed 'AND e.role = student').
    2. Includes 'enrollment_role' so the UI knows if the user is a TA.
    3. Includes 'student_count' for the UI card stats.
    """
    with conn.cursor(dictionary=True) as cursor:
        query = """
            SELECT 
                s.section_id, 
                s.crn,
                s.subject,
                s.course_name, 
                s.section_number,
                u.first_name as instructor_first, 
                u.last_name as instructor_last,
                e.role as enrollment_role,
                (SELECT COUNT(*) FROM enrollments en WHERE en.section_id = s.section_id AND en.role = 'student') as student_count
            FROM sections s
            JOIN enrollments e ON s.section_id = e.section_id
            LEFT JOIN users u ON s.instructor_id = u.gwid
            WHERE e.user_id = %s
            ORDER BY s.course_name ASC
        """
        cursor.execute(query, (student_gwid,))
        results = cursor.fetchall()

        # Ensure older frontend versions don't crash if they expect pure student lists,
        # though the Hybrid UI handles this via 'enrollment_role'.
        return results


def get_all_sections_for_directory(conn):
    """
    Retrieves a simplified list of all sections with instructor names for a system-wide directory.
    """
    with conn.cursor(dictionary=True) as cursor:
        query = """
            SELECT 
                s.section_id, 
                s.crn,
                s.subject,
                s.course_name, 
                s.section_number,
                u.first_name as instructor_first, 
                u.last_name as instructor_last
            FROM sections s
            JOIN users u ON s.instructor_id = u.gwid
            ORDER BY s.subject ASC, s.course_name ASC
        """
        cursor.execute(query)
        results = cursor.fetchall()
        return results


def get_section_roster(conn, section_id: int):
    with conn.cursor(dictionary=True) as cursor:
        query = """
            SELECT u.gwid as id, u.gwid, u.first_name, u.last_name, u.email, e.role
            FROM users u
            JOIN enrollments e ON u.gwid = e.user_id
            WHERE e.section_id = %s AND (e.role = 'student' OR e.role = 'ta')
            ORDER BY e.role DESC, u.last_name ASC
        """
        cursor.execute(query, (section_id,))
        return cursor.fetchall()


def enroll_student_by_email(conn, section_id: int, student_email: str):
    try:
        with conn.cursor() as cursor:
            # Check user exists
            cursor.execute(
                "SELECT gwid FROM users WHERE email = %s",
                (student_email,),
            )
            user_row = cursor.fetchone()
            if not user_row:
                return {
                    "success": False,
                    "message": "Student email not found in system.",
                }
            user_id = user_row[0]

            # Check already enrolled
            cursor.execute(
                "SELECT enrollment_id FROM enrollments WHERE user_id = %s AND section_id = %s",
                (user_id, section_id),
            )
            if cursor.fetchone():
                return {"success": False, "message": "Student is already enrolled."}

            # Enroll
            cursor.execute(
                "INSERT INTO enrollments (user_id, section_id, role) VALUES (%s, %s, 'student')",
                (user_id, section_id),
            )
            conn.commit()
            return {"success": True, "message": "Student successfully enrolled."}
    except Exception as e:
        conn.rollback()
        return {"success": False, "message": str(e)}


def create_new_section(
    conn,
    section_data: dict,
    actor_gwid: str,  # MODIFIED: Added actor for audit trail compliance (Law 5)
):
    try:
        with conn.cursor(dictionary=True) as cursor:
            # Check for instructor existence
            cursor.execute(
                "SELECT 1 FROM users WHERE gwid = %s AND role = 'instructor'",
                (section_data["instructor_id"],),
            )
            if not cursor.fetchone():
                raise ValueError("Instructor not found or user is not an instructor.")

            # Check for duplicate CRN (unique constraint)
            cursor.execute(
                "SELECT section_id FROM sections WHERE crn = %s",
                (section_data["crn"],),
            )
            if cursor.fetchone():
                raise ValueError(
                    f"A section with CRN {section_data['crn']} already exists."
                )

            # Insert new section
            insert_query = """
                INSERT INTO sections (crn, subject, section_number, course_name, instructor_id) 
                VALUES (%(crn)s, %(subject)s, %(section_number)s, %(course_name)s, %(instructor_id)s)
            """
            cursor.execute(insert_query, section_data)
            section_id = cursor.lastrowid

            # Log the audit action
            log_audit_action(
                conn,
                actor_gwid,  # MODIFIED: Using the actual admin's GWID
                "SECTION_CREATE",
                target_gwid=section_data["instructor_id"],
                details=f"Admin created section {section_data['crn']}: {section_data['course_name']} for instructor {section_data['instructor_id']}",
            )

            conn.commit()

            # Return the full section object for a rich API response
            section_data["section_id"] = section_id
            return section_data

    except Error as e:
        conn.rollback()
        # Raise a generic exception for database errors
        raise Exception(f"Database error on section creation: {e}")
    except ValueError as e:
        conn.rollback()
        # Raise ValueError for business logic failures (e.g., duplicate CRN)
        raise e


def promote_student_to_ta(
    conn, section_id: int, student_gwid: str, actor_gwid: str = None
):
    try:
        with conn.cursor() as cursor:
            cursor.execute(
                "SELECT enrollment_id FROM enrollments WHERE user_id = %s AND section_id = %s",
                (student_gwid, section_id),
            )
            if not cursor.fetchone():
                return {
                    "success": False,
                    "message": "Student not found in this section.",
                }

            update_query = "UPDATE enrollments SET role = 'ta' WHERE user_id = %s AND section_id = %s"
            cursor.execute(update_query, (student_gwid, section_id))
            conn.commit()

            return {"success": True, "message": "Student promoted to TA successfully."}
    except Error as e:
        conn.rollback()
        return {"success": False, "message": str(e)}


def demote_ta_to_student(conn, section_id: int, student_gwid: str):
    try:
        with conn.cursor() as cursor:
            cursor.execute(
                "SELECT role FROM enrollments WHERE user_id = %s AND section_id = %s",
                (student_gwid, section_id),
            )
            row = cursor.fetchone()
            if not row:
                return {"success": False, "message": "User not in section."}

            if row[0] == "student":
                return {"success": False, "message": "User is already a student."}

            update_query = "UPDATE enrollments SET role = 'student' WHERE user_id = %s AND section_id = %s"
            cursor.execute(update_query, (student_gwid, section_id))
            conn.commit()
            return {"success": True, "message": "TA demoted to Student successfully."}
    except Error as e:
        conn.rollback()
        return {"success": False, "message": str(e)}


def delete_section_fully(conn, section_id: int):
    """
    Deletes a section and all associated data, including a mandatory filesystem purge.
    This function follows a fail-fast approach: if file cleanup fails, the database
    is left untouched to prevent orphaned records.
    """
    stud_path = STUDENT_DIR / str(section_id)
    inst_path = INSTRUCTOR_DIR / str(section_id)

    # --- STEP 1: Filesystem Purge (MANDATORY & FAIL-FAST) ---
    try:
        print(f"ADMIN PURGE: Targeting instructor directory: {inst_path}")
        if inst_path.exists() and inst_path.is_dir():
            shutil.rmtree(inst_path)
            print(f"ADMIN PURGE: Successfully deleted {inst_path}")

        print(f"ADMIN PURGE: Targeting student submission directory: {stud_path}")
        if stud_path.exists() and stud_path.is_dir():
            shutil.rmtree(stud_path)
            print(f"ADMIN PURGE: Successfully deleted {stud_path}")

    except OSError as e:
        # If file deletion fails, stop immediately and report the error.
        # DO NOT proceed to delete database records, as this would violate Law #2.
        error_message = f"CRITICAL: Filesystem purge failed for section {section_id}. DB records were NOT deleted. Error: {e}"
        print(f"❌ {error_message}")
        return {"success": False, "message": error_message}

    # --- STEP 2: Database Record Deletion ---
    # This step only runs if the filesystem purge was successful.
    try:
        with conn.cursor() as cursor:
            # The order is important to respect foreign key constraints.
            cursor.execute(
                "DELETE FROM shared_files WHERE section_id = %s", (section_id,)
            )
            cursor.execute(
                "DELETE FROM enrollments WHERE section_id = %s", (section_id,)
            )
            cursor.execute("DELETE FROM sections WHERE section_id = %s", (section_id,))

            rows_affected = cursor.rowcount
            if rows_affected == 0:
                # This can happen if the section_id is invalid.
                conn.rollback()
                return {
                    "success": False,
                    "message": f"Section with ID {section_id} not found.",
                }

            log_audit_action(
                conn,
                "ADMIN",
                "SECTION_DELETE",
                None,
                f"Deleted Section {section_id} and all associated files.",
            )
            conn.commit()
            print(
                f"ADMIN PURGE: Successfully deleted DB records for section {section_id}"
            )
            return {
                "success": True,
                "message": "Section and all associated files were successfully deleted.",
            }

    except Error as e:
        conn.rollback()
        # This is a severe state: files were deleted but the DB records remain.
        error_message = f"CRITICAL: DB cleanup failed for section {section_id} AFTER successful file purge. Manual DB cleanup may be required. Error: {e}"
        print(f"❌ {error_message}")
        return {"success": False, "message": error_message}


def import_roster_data(conn, section_id: int, students_data: list):
    """
    Bulk import from CSV. Validates existence of user before enrolling.
    """
    enrolled = 0
    skipped = 0

    try:
        with conn.cursor() as cursor:
            enroll_sql = "INSERT IGNORE INTO enrollments (user_id, section_id, role) VALUES (%s, %s, 'student')"

            for student in students_data:
                # Validate existence
                cursor.execute(
                    "SELECT gwid FROM users WHERE gwid = %s", (student["gwid"],)
                )
                if cursor.fetchone():
                    cursor.execute(enroll_sql, (student["gwid"], section_id))
                    if cursor.rowcount > 0:
                        enrolled += 1
                else:
                    skipped += 1

            conn.commit()
            return {
                "success": True,
                "message": f"Enrolled {enrolled}. Skipped {skipped} (not found).",
                "newly_enrolled": enrolled,
                "skipped_or_invalid": skipped,
            }
    except Error as e:
        conn.rollback()
        return {"success": False, "message": str(e)}
