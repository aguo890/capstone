# backend/crud/section_crud.py
from mysql.connector import Error
from ..database import log_audit_action
import os
import shutil
from .. import main as app_config
from typing import Optional  # <-- MAKE SURE THIS IS HERE
import re
import random


def get_instructor_sections(conn, user_id: str):
    with conn.cursor(dictionary=True) as cursor:
        query = """
            SELECT DISTINCT
                s.section_id, 
                s.crn,                -- Add CRN
                s.subject,            -- Add subject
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
                s.crn,                -- ADD THIS
                s.subject,            -- ADD THIS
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
    """
    Creates a new section with the new academic structure.
    """
    try:
        # Validate inputs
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

        # Validate CRN length (should be 5 digits typically)
        if len(crn) > 10:
            return {"success": False, "message": "CRN cannot exceed 10 characters."}

        # Validate subject format (should be like "CSCI 1012")
        if len(subject) > 20:
            return {"success": False, "message": "Subject cannot exceed 20 characters."}

        # Validate section number
        if len(section_number) > 10:
            return {
                "success": False,
                "message": "Section number cannot exceed 10 characters.",
            }

        # Validate course name
        if len(course_name) > 255:
            return {
                "success": False,
                "message": "Course name cannot exceed 255 characters.",
            }

        with conn.cursor() as cursor:
            # Check if instructor exists
            cursor.execute("SELECT 1 FROM users WHERE gwid = %s", (instructor_id,))
            if not cursor.fetchone():
                return {"success": False, "message": "Instructor not found."}

            # Insert new section
            cursor.execute(
                "INSERT INTO sections (crn, subject, section_number, course_name, instructor_id) VALUES (%s, %s, %s, %s, %s)",
                (crn, subject, section_number, course_name, instructor_id),
            )
            section_id = cursor.lastrowid
            conn.commit()

            # Log audit action
            log_audit_action(
                conn,
                "ADMIN",  # Default actor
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
    Requires external knowledge of file directories (STUD_UPLOAD_DIRECTORY, UPLOAD_DIRECTORY).
    """
    try:
        # 1. ORCHESTRATE FILE SYSTEM CLEANUP (Law 2)
        # Use main.py's directory constants via the app_config import.
        # Student Submissions (student_submissions/{section_id}/)
        stud_dir = os.path.join(app_config.STUD_UPLOAD_DIRECTORY, str(section_id))
        if os.path.exists(stud_dir):
            shutil.rmtree(stud_dir)

        # Instructor Files (instructor_files/{section_id}/)
        inst_dir = os.path.join(app_config.UPLOAD_DIRECTORY, str(section_id))
        if os.path.exists(inst_dir):
            shutil.rmtree(inst_dir)

        # 2. DATABASE CLEANUP
        with conn.cursor() as cursor:
            # Delete file records associated with the section
            cursor.execute(
                "DELETE FROM shared_files WHERE section_id = %s", (section_id,)
            )

            # Delete enrollments (students/TAs)
            cursor.execute(
                "DELETE FROM enrollments WHERE section_id = %s", (section_id,)
            )

            # Delete the section record itself
            cursor.execute("DELETE FROM sections WHERE section_id = %s", (section_id,))

            # 3. AUDIT LOGGING (Law 5)
            # NOTE: We assume the actor_gwid is passed in via the caller or context if needed,
            # but for the health check simplicity, we log the action type.
            # Ideally, the router should fetch the actor. Since it doesn't, we skip actor here.

            # In production, we'd use X-Actor-GWID from the request header.
            # Since the router can't easily access the request header here, we log a generic ADMIN action.
            log_audit_action(
                conn,
                actor_gwid="ADMIN",  # Placeholder
                action_type="SECTION_DELETE",
                target_gwid=None,
                details=f"Section {section_id} ({inst_dir}) deleted, including {stud_dir} files.",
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
        # Catches file system errors (shutil.rmtree)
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
    """
    Wrapper for backward compatibility during transition.
    Generates placeholder values if CRN/subject not provided.
    """
    # Generate placeholder CRN if not provided
    if not crn:
        crn = f"{random.randint(10000, 99999)}"

    # Parse subject from course_name or use default
    if not subject:
        # Try to extract subject code from course_name
        # e.g., "CSCI 1012 - Introduction to Programming" -> "CSCI 1012"
        match = re.match(r"^([A-Z]{4}\s\d{4})", course_name)
        if match:
            subject = match.group(1)
        else:
            subject = "UNKNOWN"

    return create_new_section(
        conn, crn, subject, section_number, course_name, instructor_id
    )
