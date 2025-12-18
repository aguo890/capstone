# backend/app/crud/section_crud.py
from mysql.connector import Error
from .admin_crud import log_audit_action
import os
import shutil
from typing import Optional
import re
import random
from pathlib import Path  # <--- CRITICAL FIX: Added this import
from ..core import database
from ..models import schemas

# --- NEW PATH LOGIC ---
# Define base directory relative to this file
# This points to: backend/data/
BASE_DIR = Path(__file__).resolve().parent.parent.parent / "data"

INSTRUCTOR_DIR = BASE_DIR / "instructor_files"
STUDENT_DIR = BASE_DIR / "student_submissions"

# Ensure they exist (Safety Check)
os.makedirs(INSTRUCTOR_DIR, exist_ok=True)
os.makedirs(STUDENT_DIR, exist_ok=True)
# ----------------------


def is_user_enrolled(conn, gwid: str, section_id: int) -> bool:
    """Checks if a user is currently enrolled (student or TA) in a specific section."""
    if not conn:
        return False
    try:
        with conn.cursor() as cursor:
            # We check for enrollment regardless of role (student or TA)
            query = "SELECT 1 FROM enrollments WHERE user_id = %s AND section_id = %s LIMIT 1"
            cursor.execute(query, (gwid, section_id))
            # If fetchone returns a value (e.g., 1), the user is enrolled.
            return cursor.fetchone() is not None
    except Error as e:
        print(f"Database error during enrollment check: {e}")
        return False


def get_instructor_sections(conn, user_id: str):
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
                 WHERE e_count.section_id = s.section_id AND e_count.role = 'student') as student_count
            FROM sections s
            JOIN users u ON s.instructor_id = u.gwid
            LEFT JOIN enrollments e ON s.section_id = e.section_id
            WHERE s.instructor_id = %s OR (e.user_id = %s AND e.role = 'ta')
        """
        cursor.execute(query, (user_id, user_id))
        return cursor.fetchall()


def get_student_sections(conn, student_gwid: str):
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
            JOIN enrollments e ON s.section_id = e.section_id
            JOIN users u ON s.instructor_id = u.gwid
            WHERE e.user_id = %s AND e.role = 'student'
            ORDER BY s.course_name ASC
        """
        cursor.execute(query, (student_gwid,))
        return cursor.fetchall()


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
            cursor.execute(
                "SELECT gwid FROM users WHERE email = %s AND role='student'",
                (student_email,),
            )
            user_row = cursor.fetchone()
            if not user_row:
                return {
                    "success": False,
                    "message": "Student email not found in system.",
                }
            user_id = user_row[0]

            cursor.execute(
                "SELECT enrollment_id FROM enrollments WHERE user_id = %s AND section_id = %s",
                (user_id, section_id),
            )
            if cursor.fetchone():
                return {"success": False, "message": "Student is already enrolled."}

            cursor.execute(
                "INSERT INTO enrollments (user_id, section_id) VALUES (%s, %s)",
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
        if not crn or not crn.strip():
            return {"success": False, "message": "CRN cannot be empty."}
        if not subject or not subject.strip():
            return {"success": False, "message": "Subject cannot be empty."}
        if not section_number or not section_number.strip():
            return {"success": False, "message": "Section number cannot be empty."}
        if not course_name or not course_name.strip():
            return {"success": False, "message": "Course name cannot be empty."}
        if not instructor_id or not instructor_id.strip():
            return {"success": False, "message": "Instructor ID cannot be empty."}

        if len(crn) > 10:
            return {"success": False, "message": "CRN cannot exceed 10 characters."}
        if len(subject) > 20:
            return {"success": False, "message": "Subject cannot exceed 20 characters."}
        if len(section_number) > 10:
            return {
                "success": False,
                "message": "Section number cannot exceed 10 characters.",
            }
        if len(course_name) > 255:
            return {
                "success": False,
                "message": "Course name cannot exceed 255 characters.",
            }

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
                f"Created section {crn} - {subject} {section_number}: {course_name}",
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

            log_audit_action(
                conn,
                actor_gwid,
                "TA_PROMOTE",
                student_gwid,
                f"Promoted to TA in Section {section_id}",
            )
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
                return {
                    "success": False,
                    "message": f"User {student_gwid} is not enrolled in this section.",
                }

            current_role = row[0]
            if current_role == "student":
                return {"success": False, "message": "This user is already a student."}

            if current_role == "ta":
                update_query = "UPDATE enrollments SET role = 'student' WHERE user_id = %s AND section_id = %s"
                cursor.execute(update_query, (student_gwid, section_id))
                conn.commit()
                return {
                    "success": True,
                    "message": "TA demoted to Student successfully.",
                }

            return {
                "success": False,
                "message": f"Cannot demote user with role: {current_role}",
            }
    except Error as e:
        conn.rollback()
        return {"success": False, "message": str(e)}


def delete_section_fully(conn, section_id: int):
    """
    Implements Law 2 (Recursive Cleanup) and Law 5 (Audit Log) for section deletion.
    """
    try:
        # 1. ORCHESTRATE FILE SYSTEM CLEANUP (Law 2)
        # Using local path constants (INSTRUCTOR_DIR / STUDENT_DIR)
        stud_dir = os.path.join(STUDENT_DIR, str(section_id))
        if os.path.exists(stud_dir):
            shutil.rmtree(stud_dir)

        inst_dir = os.path.join(INSTRUCTOR_DIR, str(section_id))
        if os.path.exists(inst_dir):
            shutil.rmtree(inst_dir)

        # 2. DATABASE CLEANUP
        with conn.cursor() as cursor:
            cursor.execute(
                "DELETE FROM shared_files WHERE section_id = %s", (section_id,)
            )
            cursor.execute(
                "DELETE FROM enrollments WHERE section_id = %s", (section_id,)
            )
            cursor.execute("DELETE FROM sections WHERE section_id = %s", (section_id,))

            # 3. AUDIT LOGGING (Law 5)
            log_audit_action(
                conn,
                actor_gwid="ADMIN",
                action_type="SECTION_DELETE",
                target_gwid=None,
                details=f"Section {section_id} deleted, files cleaned from {inst_dir}",
            )

            conn.commit()
            return {
                "success": True,
                "message": f"Section {section_id} fully deleted and audited.",
            }

    except Error as e:
        conn.rollback()
        return {
            "success": False,
            "message": f"Database error during section cleanup: {str(e)}",
        }
    except Exception as e:
        conn.rollback()
        return {
            "success": False,
            "message": f"Filesystem error during section cleanup: {str(e)}",
        }


def create_section_backward_compatible(
    conn,
    course_name: str,
    section_number: str,
    instructor_id: str,
    crn: Optional[str] = None,
    subject: Optional[str] = None,
):
    if not crn:
        crn = f"{random.randint(10000, 99999)}"

    if not subject:
        match = re.match(r"^([A-Z]{4}\s\d{4})", course_name)
        if match:
            subject = match.group(1)
        else:
            subject = "UNKNOWN"

    return create_new_section(
        conn, crn, subject, section_number, course_name, instructor_id
    )


def get_instructor_sections(conn, instructor_id: str):
    """
    Get all sections for an instructor with instructor names.
    """
    try:
        with conn.cursor(dictionary=True) as cursor:
            query = """
                SELECT 
                    s.section_id,
                    s.crn,
                    s.subject,
                    s.section_number,
                    s.course_name,
                    s.instructor_id,
                    u.first_name as instructor_first,
                    u.last_name as instructor_last
                FROM sections s
                JOIN users u ON s.instructor_id = u.gwid
                WHERE s.instructor_id = %s
            """
            cursor.execute(query, (instructor_id,))
            return cursor.fetchall()
    except Error as e:
        print(f"Error fetching instructor sections: {e}")
        return []


def promote_student_to_ta(
    conn, section_id: int, student_gwid: str, actor_gwid: str = None
):
    """
    INSTRUCTOR ACTION: Promotes a student to a TA for a SPECIFIC section.
    """
    try:
        with conn.cursor() as cursor:
            # 1. Verify the user is currently a student in this section
            check_query = """
                SELECT enrollment_id FROM enrollments 
                WHERE user_id = %s AND section_id = %s
            """
            cursor.execute(check_query, (student_gwid, section_id))
            if not cursor.fetchone():
                return {
                    "success": False,
                    "message": "Student not found in this section.",
                }

            # 2. Update the role
            update_query = """
                UPDATE enrollments 
                SET role = 'ta' 
                WHERE user_id = %s AND section_id = %s
            """
            cursor.execute(update_query, (student_gwid, section_id))
            conn.commit()

            # 3. Audit Log
            log_audit_action(
                conn,
                actor_gwid,
                "TA_PROMOTE",
                student_gwid,
                f"Promoted to TA in Section {section_id}",
            )

            return {"success": True, "message": "Student promoted to TA successfully."}

    except Error as e:
        conn.rollback()
        return {"success": False, "message": str(e)}


def demote_ta_to_student(conn, section_id: int, student_gwid: str):
    """
    INSTRUCTOR ACTION: Demotes a TA back to a regular Student.
    """
    try:
        with conn.cursor() as cursor:
            # 1. Check current status first
            check_query = (
                "SELECT role FROM enrollments WHERE user_id = %s AND section_id = %s"
            )
            cursor.execute(check_query, (student_gwid, section_id))
            row = cursor.fetchone()

            if not row:
                return {
                    "success": False,
                    "message": f"User {student_gwid} is not enrolled in this section.",
                }

            current_role = row[
                0
            ]  # Access by index or dictionary key depending on cursor type

            # 2. Handle Logic
            if current_role == "student":
                # They are already a student, so technically "success", but we can warn the user
                return {
                    "success": False,
                    "message": "This user is already a student (not a TA). Refresh the roster.",
                }

            if current_role == "ta":
                update_query = "UPDATE enrollments SET role = 'student' WHERE user_id = %s AND section_id = %s"
                cursor.execute(update_query, (student_gwid, section_id))
                conn.commit()
                return {
                    "success": True,
                    "message": "TA demoted to Student successfully.",
                }

            return {
                "success": False,
                "message": f"Cannot demote user with role: {current_role}",
            }

    except Error as e:
        conn.rollback()
        return {"success": False, "message": str(e)}


def import_roster_data(
    conn, section_id: int, students_data: list, actor_gwid: str = None
):
    """
    Handles CSV Import logic securely:
    1. Verifies a user exists with the given GWID and has the 'student' role.
    2. Enrolls the verified student into the section, ignoring duplicates.
    3. Skips any records for users who do not exist or are not students.
    """
    enrolled_count = 0
    skipped_count = 0

    try:
        with conn.cursor() as cursor:
            enroll_query = """
                INSERT IGNORE INTO enrollments (user_id, section_id, role)
                VALUES (%s, %s, 'student')
            """

            for student in students_data:
                # Step 1: Verify the user exists AND is a student.
                cursor.execute(
                    "SELECT gwid FROM users WHERE gwid = %s AND role = 'student'",
                    (student["gwid"],),
                )
                user_record = cursor.fetchone()

                if user_record:
                    # Step 2: If they exist, attempt to enroll them.
                    # INSERT IGNORE handles cases where they are already enrolled.
                    cursor.execute(enroll_query, (student["gwid"], section_id))
                    if cursor.rowcount > 0:
                        enrolled_count += 1
                else:
                    # Step 3: If user not found or not a student, skip them.
                    skipped_count += 1

            conn.commit()

            message = f"Roster processed. Enrolled {enrolled_count} new students."
            if skipped_count > 0:
                message += f" Skipped {skipped_count} students because they were not found in the system."

            # AUDIT LOG
            log_details = f"Bulk Enrolled {enrolled_count} students."
            if skipped_count > 0:
                log_details += f" (Skipped {skipped_count})"
            log_audit_action(
                conn, "ADMIN", "ROSTER_IMPORT", f"Section {section_id}", log_details
            )

            return {
                "success": True,
                "message": message,
                "newly_enrolled": enrolled_count,
                "skipped_or_invalid": skipped_count,
            }

    except Error as e:
        conn.rollback()
        print(f"Roster Import Error: {e}")
        return {"success": False, "message": str(e)}
