import io
import os
import time
import shutil

# Change these lines at the top of test_files.py:
BASE_DIR = os.path.abspath(
    os.path.join(os.path.dirname(__file__), "..")
)  # <-- Changed from "..", ".." to just ".."
BASE_DATA_DIR = os.path.join(BASE_DIR, "data")
UPLOAD_DIRECTORY_INSTRUCTOR = os.path.join(BASE_DATA_DIR, "instructor_files")
UPLOAD_DIRECTORY_STUDENT = os.path.join(BASE_DATA_DIR, "student_submissions")
# --- NEW: Ensure /data structure exists before application logic runs ---
os.makedirs(UPLOAD_DIRECTORY_INSTRUCTOR, exist_ok=True)
os.makedirs(UPLOAD_DIRECTORY_STUDENT, exist_ok=True)
# -------------------------------------------------------------------------


def test_file_upload_and_isolation(
    admin_session, student_session, api_url, managed_test_session
):
    """
    Test 1: Verifies student & instructor file upload and list isolation (Law #4).
    """
    section_id = managed_test_session["section_id"]
    student_email = managed_test_session["student_email"]
    instructor_email = managed_test_session["instructor_email"]

    # --- 1. Instructor Upload ---
    instructor_filename = f"instructor_resource_{int(time.time())}.pdf"
    files_i = {"files": (instructor_filename, b"pdf content", "application/pdf")}
    data_i = {"email": instructor_email, "section_id": section_id}
    r_up_i = admin_session.post(
        f"{api_url}/api/upload/instructor", files=files_i, data=data_i
    )
    assert r_up_i.status_code == 200, "Instructor file upload failed."

    # --- 2. Student Upload ---
    student_filename = f"student_submission_{int(time.time())}.txt"
    files_s = {"files": (student_filename, b"student txt content", "text/plain")}
    # NOTE: 'email' is no longer required by the router, identity is from JWT
    data_s = {"section_id": section_id}
    r_up_s = student_session.post(  # CRITICAL FIX: Use student's authenticated session
        f"{api_url}/api/upload/student", files=files_s, data=data_s
    )
    assert r_up_s.status_code == 200, "Student file upload failed."

    # --- 3. Verify List Isolation ---
    r_list_i = admin_session.get(f"{api_url}/api/files?section_id={section_id}")
    assert r_list_i.status_code == 200
    instructor_files = r_list_i.json()
    assert any(f["original_filename"] == instructor_filename for f in instructor_files)
    assert not any(f["original_filename"] == student_filename for f in instructor_files)

    r_list_s = admin_session.get(f"{api_url}/api/files/student?section_id={section_id}")
    assert r_list_s.status_code == 200
    student_files = r_list_s.json()
    assert any(f["original_filename"] == student_filename for f in student_files)
    assert not any(f["original_filename"] == instructor_filename for f in student_files)


def ad_download_and_deletion_lifecycle(admin_session, api_url, managed_test_session):
    """
    Test 2: Verifies the full lifecycle: upload, download, verify content, delete, verify deletion.
    """
    section_id = managed_test_session["section_id"]
    instructor_email = managed_test_session["instructor_email"]

    # 1. Upload a file to get a valid file ID
    filename = "lifecycle_test.txt"
    file_content = b"Verify this exact content."
    files = {"files": (filename, file_content, "text/plain")}
    data = {"email": instructor_email, "section_id": section_id}
    r_up = admin_session.post(
        f"{api_url}/api/upload/instructor", files=files, data=data
    )
    assert r_up.status_code == 200

    # 2. List files to find the ID of the uploaded file
    r_list = admin_session.get(f"{api_url}/api/files?section_id={section_id}")
    uploaded_file = next(
        (f for f in r_list.json() if f["original_filename"] == filename), None
    )
    assert uploaded_file is not None, "Uploaded file not found in list."
    file_id = uploaded_file["id"]

    # 3. Download the file using the secure ID-based endpoint
    r_download = admin_session.get(f"{api_url}/api/download/{file_id}")
    assert r_download.status_code == 200
    assert (
        r_download.content == file_content
    ), "Downloaded content does not match uploaded content."
    assert (
        r_download.headers["content-disposition"]
        == f'attachment; filename="{filename}"'
    )

    # 4. Delete the file by ID
    r_delete = admin_session.delete(f"{api_url}/api/files/{file_id}")
    assert r_delete.status_code == 200
    assert r_delete.json()["message"] == "File deleted."

    # 5. Verify it's gone from the list
    r_list_after = admin_session.get(f"{api_url}/api/files?section_id={section_id}")
    assert not any(f["id"] == file_id for f in r_list_after.json())

    # 6. Verify attempting to download it again results in a 404
    r_download_after = admin_session.get(f"{api_url}/api/download/{file_id}")
    assert r_download_after.status_code == 404


def test_admin_purge_action(
    admin_session, student_session, api_url, managed_test_session
):
    """
    Test 3: Verifies that the admin purge endpoint correctly removes all files and records.
    """
    section_id = managed_test_session["section_id"]

    # Use the known test student GWID from test setup
    student_gwid = "G99900001"

    print(f"DEBUG: Using student GWID: {student_gwid}")

    # 1. Ensure some files exist by uploading them (WITH RESPONSE CHECK)
    print(f"DEBUG: Uploading instructor file to section {section_id}")
    resp1 = admin_session.post(
        f"{api_url}/api/upload/instructor",
        files={"files": ("purge_test_1.txt", b"content", "text/plain")},
        data={"email": "any@test.com", "section_id": section_id},
    )
    print(f"DEBUG: Instructor upload response: {resp1.status_code}")
    print(f"DEBUG: Instructor upload response text: {resp1.text}")
    assert resp1.status_code == 200, f"Instructor upload failed: {resp1.text}"
    print(f"DEBUG: Instructor upload succeeded")

    print(f"DEBUG: Uploading student file to section {section_id}")
    resp2 = student_session.post(
        f"{api_url}/api/upload/student",
        files={"files": ("purge_test_2.txt", b"content", "text/plain")},
        data={"section_id": section_id},
    )
    print(f"DEBUG: Student upload response: {resp2.status_code}")
    print(f"DEBUG: Student upload response text: {resp2.text}")
    assert resp2.status_code == 200, f"Student upload failed: {resp2.text}"
    print(f"DEBUG: Student upload succeeded")

    # Check if data directory exists
    print(f"DEBUG: Checking if data directory exists: {BASE_DATA_DIR}")
    print(f"DEBUG: Data directory exists: {os.path.exists(BASE_DATA_DIR)}")

    if os.path.exists(BASE_DATA_DIR):
        print(f"DEBUG: Contents of data directory: {os.listdir(BASE_DATA_DIR)}")

    # Verify directories are not empty
    instructor_dir = os.path.join(UPLOAD_DIRECTORY_INSTRUCTOR, str(section_id))
    student_dir = os.path.join(UPLOAD_DIRECTORY_STUDENT, str(section_id))

    print(f"DEBUG: Instructor dir path: {instructor_dir}")
    print(f"DEBUG: Student dir path: {student_dir}")

    # Check if base upload directories exist
    print(f"DEBUG: Checking base instructor dir: {UPLOAD_DIRECTORY_INSTRUCTOR}")
    print(
        f"DEBUG: Base instructor dir exists: {os.path.exists(UPLOAD_DIRECTORY_INSTRUCTOR)}"
    )
    if os.path.exists(UPLOAD_DIRECTORY_INSTRUCTOR):
        print(
            f"DEBUG: Contents of base instructor dir: {os.listdir(UPLOAD_DIRECTORY_INSTRUCTOR)}"
        )

    print(f"DEBUG: Checking base student dir: {UPLOAD_DIRECTORY_STUDENT}")
    print(f"DEBUG: Base student dir exists: {os.path.exists(UPLOAD_DIRECTORY_STUDENT)}")
    if os.path.exists(UPLOAD_DIRECTORY_STUDENT):
        print(
            f"DEBUG: Contents of base student dir: {os.listdir(UPLOAD_DIRECTORY_STUDENT)}"
        )

    if not os.path.exists(instructor_dir):
        # Try to see if directory was created elsewhere
        print(f"DEBUG: Instructor directory doesn't exist. Let's search for it...")
        # Search for the file in the entire data directory
        for root, dirs, files in os.walk(BASE_DATA_DIR):
            for file in files:
                if "purge_test_1" in file:
                    print(
                        f"DEBUG: Found purge_test_1.txt at: {os.path.join(root, file)}"
                    )
            for dir_name in dirs:
                if str(section_id) in dir_name:
                    print(
                        f"DEBUG: Found section directory at: {os.path.join(root, dir_name)}"
                    )

        raise AssertionError(
            f"Instructor directory {instructor_dir} doesn't exist. Upload may have failed or files are stored elsewhere."
        )

    if not os.path.exists(student_dir):
        print(f"DEBUG: Student directory doesn't exist. Let's search for it...")
        # Search for the file in the entire data directory
        for root, dirs, files in os.walk(BASE_DATA_DIR):
            for file in files:
                if "purge_test_2" in file:
                    print(
                        f"DEBUG: Found purge_test_2.txt at: {os.path.join(root, file)}"
                    )

        raise AssertionError(
            f"Student directory {student_dir} doesn't exist. Upload may have failed or files are stored elsewhere."
        )

    print(f"DEBUG: Instructor dir contents: {os.listdir(instructor_dir)}")
    print(f"DEBUG: Student dir contents: {os.listdir(student_dir)}")

    assert len(os.listdir(instructor_dir)) > 0, "Instructor directory is empty"
    assert len(os.listdir(student_dir)) > 0, "Student directory is empty"

    # 2. Call the purge endpoint (relies on admin_session for auth)
    print(f"DEBUG: Calling purge endpoint")
    r_purge = admin_session.post(f"{api_url}/api/admin/actions/purge_all_files")
    print(f"DEBUG: Purge response: {r_purge.status_code}")
    print(f"DEBUG: Purge response text: {r_purge.text}")
    assert r_purge.status_code == 200
    assert r_purge.json()["status"] == "success"

    # 3. Verify file system is empty
    print(f"DEBUG: Checking if directories still exist after purge")
    print(f"DEBUG: Instructor dir exists after purge: {os.path.exists(instructor_dir)}")
    print(f"DEBUG: Student dir exists after purge: {os.path.exists(student_dir)}")

    assert not os.path.exists(
        instructor_dir
    ), "Instructor directory still exists after purge"
    assert not os.path.exists(student_dir), "Student directory still exists after purge"

    # 4. Verify DB lists are empty
    r_list_i = admin_session.get(f"{api_url}/api/files?section_id={section_id}")
    assert r_list_i.json() == []
    r_list_s = admin_session.get(f"{api_url}/api/files/student?section_id={section_id}")
    assert r_list_s.json() == []


def test_upload_for_nonexistent_student_fails(
    admin_session, api_url, managed_test_session
):
    """
    Test 4: Verifies unauthorized user (e.g., Admin, who is not enrolled) cannot submit files.
    The endpoint now uses JWT identity and requires enrollment validation.
    """
    section_id = managed_test_session["section_id"]

    files = {"files": ("should_fail.txt", b"content", "text/plain")}
    # Note: The 'email' field is now ignored, as identity is derived from the JWT.
    data = {"section_id": section_id}

    r_up_s = admin_session.post(f"{api_url}/api/upload/student", files=files, data=data)
    # Expect 403 (Forbidden) because the authenticated Admin is not enrolled
    assert r_up_s.status_code == 403
    assert "User is not enrolled in this section" in r_up_s.json()["detail"]


# NEW TEST: File Integrity (Verifies storage via successful download)
def test_file_upload_integrity(
    admin_session, student_session, api_url, managed_test_session
):
    """
    Test 5: Verifies successful upload, storage integrity (via successful download),
    and checks both instructor and student paths.
    """
    section_id = managed_test_session["section_id"]
    instructor_email = managed_test_session[
        "instructor_email"
    ]  # For instructor metadata

    INSTRUCTOR_TEST_CONTENT = b"Instructor file content."
    STUDENT_TEST_CONTENT = b"Student submission content."

    # 1. Instructor Upload (using admin_session as instructor proxy)
    files_i = {"files": ("test_instructor.txt", INSTRUCTOR_TEST_CONTENT, "text/plain")}
    data_i = {"email": instructor_email, "section_id": section_id}
    r_up_i = admin_session.post(
        f"{api_url}/api/upload/instructor", files=files_i, data=data_i
    )
    assert r_up_i.status_code == 200
    inst_file_id = r_up_i.json().get("file_id")

    # Verification 1a: Functional Download Check (Proves internal path storage works)
    r_down_i = admin_session.get(f"{api_url}/api/download/{inst_file_id}")
    assert r_down_i.status_code == 200
    assert r_down_i.content == INSTRUCTOR_TEST_CONTENT

    # 2. Student Upload (using the student_session for enrollment validation)
    files_s = {
        "files": ("student_submission.pdf", STUDENT_TEST_CONTENT, "application/pdf")
    }
    data_s = {"section_id": section_id}
    r_up_s = student_session.post(
        f"{api_url}/api/upload/student", files=files_s, data=data_s
    )
    assert r_up_s.status_code == 200
    stud_file_id = r_up_s.json().get("file_id")

    # Verification 2a: Functional Download Check (Proves internal path storage works)
    r_down_s = student_session.get(f"{api_url}/api/download/{stud_file_id}")
    assert r_down_s.status_code == 200
    assert r_down_s.content == STUDENT_TEST_CONTENT


# NEW TEST: Audit Log Visibility
def test_audit_logs_contain_file_activity(admin_session, api_url, managed_test_session):
    """Test 6: Verifies that file uploads generate visible audit logs."""
    section_id = managed_test_session["section_id"]
    instructor_email = managed_test_session["instructor_email"]

    # Action: Upload a new file (to guarantee a fresh log entry)
    TEST_CONTENT = b"Audit check content for log."
    filename = f"audit_check_{int(time.time())}_log.txt"
    files = {"files": (filename, TEST_CONTENT, "text/plain")}
    data = {"email": instructor_email, "section_id": section_id}

    # Perform upload action
    r_upload = admin_session.post(
        f"{api_url}/api/upload/instructor", files=files, data=data
    )
    assert r_upload.status_code == 200

    # Verification: Retrieve and inspect audit logs
    audit_response = admin_session.get(f"{api_url}/api/admin/audit-logs")
    assert audit_response.status_code == 200
    logs = audit_response.json()

    # Check if the specific action and filename are mentioned
    upload_logs = [
        log
        for log in logs
        if log["action_type"] == "FILE_UPLOAD_INSTRUCTOR"
        and filename in log.get("details", "")
    ]

    assert (
        len(upload_logs) >= 1
    ), f"Audit log did not contain expected entry for {filename}."
