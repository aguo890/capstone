import mysql.connector
from mysql.connector import Error
import os
import mimetypes
from .admin_crud import log_audit_action


def get_all_shared_files(conn):
    try:
        with conn.cursor(dictionary=True) as cursor:
            cursor.execute(
                "SELECT id, section_id, original_filename, stored_filename, file_type, file_size, upload_timestamp AS uploaded_at FROM shared_files WHERE user_id IS NULL ORDER BY upload_timestamp DESC"
            )
            return cursor.fetchall()
    except Error:
        return []


def add_file_record_and_get_id(
    conn,
    original_filename,
    stored_filename,
    file_type,
    file_size,
    user_id=None,
    section_id=None,
):
    try:
        with conn.cursor() as cursor:
            cursor.execute(
                "INSERT INTO shared_files (original_filename, stored_filename, file_type, file_size, user_id, section_id) VALUES (%s, %s, %s, %s, %s, %s)",
                (
                    original_filename,
                    stored_filename,
                    file_type,
                    file_size,
                    user_id,
                    section_id,
                ),
            )
            conn.commit()
            return cursor.lastrowid
    except Error as e:
        conn.rollback()
        print(f"File Insert Error: {e}")
        return None


def get_student_submissions_view(conn, section_id: int):
    """
    Returns student submissions joined with User details.
    Used by Instructors to see who submitted what.
    """
    try:
        with conn.cursor(dictionary=True) as cursor:
            # Note: We join on GWID because shared_files.user_id stores the GWID string
            query = """
                SELECT 
                    sf.id, 
                    sf.section_id, 
                    sf.original_filename, 
                    sf.stored_filename, 
                    sf.file_size, 
                    sf.upload_timestamp AS uploaded_at,
                    u.gwid, 
                    u.first_name, 
                    u.last_name, 
                    u.email
                FROM shared_files sf
                JOIN users u ON sf.user_id = u.gwid
                WHERE sf.section_id = %s AND sf.user_id IS NOT NULL
                ORDER BY sf.upload_timestamp DESC
            """
            cursor.execute(query, (section_id,))
            return cursor.fetchall()
    except Exception as e:
        print(f"Submission Fetch Error: {e}")
        return []


def delete_file_record_and_get_filename(conn, file_id):
    try:
        with conn.cursor(dictionary=True) as cursor:
            cursor.execute(
                "SELECT stored_filename FROM shared_files WHERE id = %s", (file_id,)
            )
            res = cursor.fetchone()
            if res:
                cursor.execute("DELETE FROM shared_files WHERE id = %s", (file_id,))
                conn.commit()
                return res["stored_filename"]
    except Error:
        conn.rollback()
    return None


def delete_file_record(conn, file_id):
    try:
        with conn.cursor() as cursor:
            cursor.execute("DELETE FROM shared_files WHERE id = %s", (file_id,))
            conn.commit()
    except Error:
        conn.rollback()


def clear_all_shared_files_records(conn):
    try:
        with conn.cursor() as cursor:
            cursor.execute("DELETE FROM shared_files WHERE user_id IS NULL")
            count = cursor.rowcount
            conn.commit()
            return count
    except Error:
        conn.rollback()
        return 0


def purge_instructor_files(conn, actor_gwid=None):
    try:
        with conn.cursor() as cursor:
            cursor.execute("DELETE FROM shared_files WHERE user_id IS NULL")
            count = cursor.rowcount
            conn.commit()
            if count > 0:
                log_audit_action(
                    conn,
                    actor_gwid,
                    "PURGE_INSTRUCTOR_FILES",
                    None,
                    f"Purged {count} files",
                )
            return count
    except Error:
        conn.rollback()
        raise


def purge_student_submissions(conn, actor_gwid=None):
    try:
        with conn.cursor() as cursor:
            cursor.execute("DELETE FROM shared_files WHERE user_id IS NOT NULL")
            count = cursor.rowcount
            conn.commit()
            if count > 0:
                log_audit_action(
                    conn,
                    actor_gwid,
                    "PURGE_STUDENT_SUBMISSIONS",
                    None,
                    f"Purged {count} submissions",
                )
            return count
    except Error:
        conn.rollback()
        raise


def sync_db_with_filesystem(conn, upload_dir):
    """
    Syncs DB records with actual files on disk.
    """
    try:
        with conn.cursor(dictionary=True) as cursor:
            cursor.execute("SELECT id, stored_filename FROM shared_files")
            db_rec = cursor.fetchall()
            db_files = {f["stored_filename"]: f["id"] for f in db_rec}
            try:
                disk_files = set(os.listdir(upload_dir))
            except:
                disk_files = set()

            # Delete orphans from DB
            to_del = [id for name, id in db_files.items() if name not in disk_files]
            if to_del:
                fmt = ",".join(["%s"] * len(to_del))
                with conn.cursor() as cur2:
                    cur2.execute(
                        f"DELETE FROM shared_files WHERE id IN ({fmt})", tuple(to_del)
                    )
                    conn.commit()

            # Add missing files to DB
            to_add = disk_files - db_files.keys()
            for f in to_add:
                path = os.path.join(upload_dir, f)
                if os.path.isfile(path):
                    sz = os.path.getsize(path)
                    mime, _ = mimetypes.guess_type(path)
                    add_file_record_and_get_id(conn, f, f, mime, sz)
    except Error as e:
        print(f"Sync Error: {e}")
        conn.rollback()


def get_file_by_id(conn, file_id: int):
    """
    Retrieves a single file record by its primary key ID.
    """
    try:
        with conn.cursor(dictionary=True) as cursor:
            query = """
                SELECT id, user_id, section_id, original_filename, stored_filename, file_type, file_size, 
                       upload_timestamp AS uploaded_at 
                FROM shared_files WHERE id = %s
            """
            cursor.execute(query, (file_id,))
            return cursor.fetchone()
    except Error:
        return None


def get_instructor_files_for_section(conn, section_id: int):
    """
    Retrieves only files uploaded by an instructor for a specific section.
    """
    try:
        with conn.cursor(dictionary=True) as cursor:
            query = """
                SELECT id, original_filename, stored_filename, file_type, file_size, section_id, 
                       upload_timestamp AS uploaded_at
                FROM shared_files
                WHERE section_id = %s AND user_id IS NULL
                ORDER BY upload_timestamp DESC
            """
            cursor.execute(query, (section_id,))
            return cursor.fetchall()
    except Error:
        return []
