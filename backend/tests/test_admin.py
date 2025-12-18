# backend/tests/test_admin.py

import pytest

# Test data for dynamically created users
TEST_STUDENT = {
    "gwid": "G99900001",
    "email": "auto.student@test.com",
    "password": "hardtoguesspassword",
    "first_name": "Auto",
    "last_name": "Student",
    "user_type": "student",
}


def test_user_creation_and_cleanup(admin_session, api_url):
    """
    Test 2: Verifies user creation, listing, and deletion via the admin router.
    This test uses a try/finally block to guarantee that test users are
    deleted even if an assertion fails.
    """
    student_gwid = TEST_STUDENT["gwid"]
    users_url = f"{api_url}/api/admin/users/"
    student_url = f"{users_url}{student_gwid}"

    try:
        # PRE-CONDITION: Ensure the test user doesn't exist.
        admin_session.delete(student_url)

        # 1. Test POST endpoint for user creation
        response_create = admin_session.post(users_url, json=TEST_STUDENT)
        assert response_create.status_code in [
            200,
            201,
        ], f"User creation failed: {response_create.text}"

        # 2. Test GET endpoint to verify creation
        response_get = admin_session.get(users_url)
        assert response_get.status_code == 200
        users = response_get.json()
        assert any(
            u["gwid"] == student_gwid for u in users
        ), "Created user not found in user list."

    finally:
        # 3. CLEANUP: Test DELETE endpoint
        response_delete = admin_session.delete(student_url)
        assert (
            response_delete.status_code == 200
        ), f"Cleanup of user {student_gwid} failed."

        # Verify deletion
        response_get_after_delete = admin_session.get(users_url)
        users_after_delete = response_get_after_delete.json()
        assert not any(
            u["gwid"] == student_gwid for u in users_after_delete
        ), "Test user was not properly deleted."


def test_admin_system_status_endpoint(admin_session, api_url):
    """Test 2.5: Verifies the system status endpoint for admins."""
    response = admin_session.get(f"{api_url}/api/admin/system-status")
    assert response.status_code == 200

    data = response.json()
    required_keys = [
        "count_students",
        "count_instructors",
        "count_admins",
        "active_sections",
        "storage_bytes",
    ]
    missing_keys = [key for key in required_keys if key not in data]
    assert (
        not missing_keys
    ), f"System status response missing required keys: {missing_keys}"
