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
    crn: str,
    subject: str,
    section_number: str,
    course_name: str,
    instructor_id: str,
):
    try:
        # Validation
        if not all([crn, subject, section_number, course_name, instructor_id]):
            return {"success": False, "message": "All fields are required."}

        with conn.cursor() as cursor:
            cursor.execute("SELECT 1 FROM users WHERE gwid = %s", (instructor_id,))
            if not cursor.fetchone():
                return {"success": False, "message": "Instructor not found."}

            cursor.execute(
                "INSERT INTO sections (crn, subject, section_number, course_name, instructor_id) VALUES (%s, %s, %s, %s, %s)",
                (crn, subject, section_number, course_name, instructor_id),
            )
            section_id = cursor.lastrowid
            conn.commit()

            log_audit_action(
                conn,
                "ADMIN",
                "SECTION_CREATE",
                instructor_id,
                f"Created section {crn}: {course_name}",
            )

            return {
                "success": True,
                "section_id": section_id,
                "message": "Section created successfully.",
            }
    except Error as e:
        conn.rollback()
        return {"success": False, "message": str(e)}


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
    Deletes section + cleanups files + audit log.
    """
    try:
        # 1. Clean Filesystem
        stud_path = STUDENT_DIR / str(section_id)
        inst_path = INSTRUCTOR_DIR / str(section_id)

        if stud_path.exists():
            shutil.rmtree(stud_path)
        if inst_path.exists():
            shutil.rmtree(inst_path)

        # 2. Clean Database
        with conn.cursor() as cursor:
            cursor.execute(
                "DELETE FROM shared_files WHERE section_id = %s", (section_id,)
            )
            cursor.execute(
                "DELETE FROM enrollments WHERE section_id = %s", (section_id,)
            )
            cursor.execute("DELETE FROM sections WHERE section_id = %s", (section_id,))

            log_audit_action(
                conn, "ADMIN", "SECTION_DELETE", None, f"Deleted Section {section_id}"
            )
            conn.commit()
            return {"success": True, "message": "Section deleted."}

    except Exception as e:
        conn.rollback()
        return {"success": False, "message": str(e)}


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
