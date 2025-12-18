import io
import os
import time
import shutil

# Define upload directories at the top to mirror router logic
BASE_DIR = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", "app"))
UPLOAD_DIRECTORY_INSTRUCTOR = os.path.join(BASE_DIR, "instructor_files")
UPLOAD_DIRECTORY_STUDENT = os.path.join(BASE_DIR, "student_submissions")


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


def test_download_and_deletion_lifecycle(admin_session, api_url, managed_test_session):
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

    # 1. Ensure some files exist by uploading them
    admin_session.post(
        f"{api_url}/api/upload/instructor",
        files={"files": ("purge_test_1.txt", b"content", "text/plain")},
        data={"email": "any@test.com", "section_id": section_id},
    )
    student_session.post(
        f"{api_url}/api/upload/student",
        files={"files": ("purge_test_2.txt", b"content", "text/plain")},
        data={"section_id": section_id},
    )

    # Verify directories are not empty
    assert (
        len(os.listdir(os.path.join(UPLOAD_DIRECTORY_INSTRUCTOR, str(section_id)))) > 0
    )
    assert len(os.listdir(os.path.join(UPLOAD_DIRECTORY_STUDENT, str(section_id)))) > 0

    # 2. Call the purge endpoint (relies on admin_session for auth)
    r_purge = admin_session.post(f"{api_url}/api/admin/actions/purge_all_files")
    assert r_purge.status_code == 200
    assert r_purge.json()["status"] == "success"

    # 3. Verify file system is empty
    # After purge, the section-specific subdirectories will be gone
    assert not os.path.exists(
        os.path.join(UPLOAD_DIRECTORY_INSTRUCTOR, str(section_id))
    )
    assert not os.path.exists(os.path.join(UPLOAD_DIRECTORY_STUDENT, str(section_id)))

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
