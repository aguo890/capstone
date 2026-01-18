# backend/tests/conftest.py

import pytest
import requests
import os
import random  # <-- Added

# --- CONFIGURATION ---
# Use an environment variable for the API URL, with a sensible default.
# This makes the test suite more flexible for CI/CD environments.
API_URL = os.getenv("API_URL", "http://127.0.0.1:8000")

# The primary admin user for running tests that require admin privileges.
# This user bypasses 2FA because it has a @test.com email.
ADMIN_CREDENTIALS = {
    "email": "admin@test.com",
    "password": "hardtoguesspassword",
}


@pytest.fixture(scope="session")
def api_url():
    """Provides the base API URL as a fixture."""
    return API_URL


@pytest.fixture(scope="session")
def admin_session(api_url):
    """
    Establishes an authenticated session for an admin user.
    This fixture has 'session' scope, meaning it will run only once for
    the entire test run, and the authenticated session will be reused.
    """
    session = requests.Session()
    try:
        # The /api/finalize-login endpoint is the dev-mode-friendly,
        # single-step login that bypasses 2FA for @test.com users.
        response = session.post(
            f"{api_url}/api/auth/finalize-login",
            json=ADMIN_CREDENTIALS,
        )
        response.raise_for_status()  # Fail test run if login fails

        auth_data = response.json()
        token = auth_data.get("token")
        if not token:
            pytest.fail("Failed to retrieve auth token during login.", pytrace=False)

        session.headers.update({"Authorization": f"Bearer {token}"})
        print(f"\n✓ Logged in as {ADMIN_CREDENTIALS['email']} for test session.")
        yield session

    except requests.exceptions.RequestException as e:
        pytest.fail(
            f"Failed to connect or log in to the API at {api_url}. Is the server running? Details: {e}",
            pytrace=False,
        )


@pytest.fixture(scope="session")
def student_session(api_url):
    """
    Establishes an authenticated session for the default test student user.
    """
    session = requests.Session()
    student_creds = {
        "email": TEST_STUDENT["email"],
        "password": TEST_STUDENT["password"],
    }
    try:
        response = session.post(
            f"{api_url}/api/auth/finalize-login",
            json=student_creds,
        )
        response.raise_for_status()

        auth_data = response.json()
        token = auth_data.get("token")
        if not token:
            pytest.fail("Failed to retrieve student auth token.", pytrace=False)

        session.headers.update({"Authorization": f"Bearer {token}"})
        print(f"\n✓ Logged in as {TEST_STUDENT['email']} for test session.")
        yield session

    except requests.exceptions.RequestException as e:
        pytest.fail(
            f"Failed to connect or log in student session. Details: {e}",
            pytrace=False,
        )


# --- Test Data for Shared Fixtures ---
INSTRUCTOR_GWID = "G88888888"
TEST_STUDENT = {
    "gwid": "G99900001",
    "email": "auto.student@test.com",
    "password": "hardtoguesspassword",
    "first_name": "Auto",
    "last_name": "Student",
    "user_type": "student",
}
TEST_TA = {
    "gwid": "G99900002",
    "email": "auto.ta@test.com",
    "password": "hardtoguesspassword",
    "first_name": "Auto",
    "last_name": "Assistant",
    "user_type": "student",
}


@pytest.fixture(scope="session")
def managed_test_session(admin_session, api_url):
    """
    A powerful fixture that creates a consistent environment for the entire test session.
    1. Creates a test student and a test TA.
    2. Creates a new test section.
    3. Enrolls both users into the section.
    4. Yields the IDs for the tests to use.
    5. After all tests in the session run, it cleans up everything.
    """
    users_url = f"{api_url}/api/admin/users/"
    sections_url = f"{api_url}/api/sections"
    created_user_gwids = []
    created_section_id = None

    try:
        # 1. Create users
        for user in [TEST_STUDENT, TEST_TA]:
            admin_session.delete(f"{users_url}{user['gwid']}")
            res = admin_session.post(users_url, json=user)
            assert res.status_code in [200, 201]
            created_user_gwids.append(user["gwid"])

        # 2. Create a section
        section_payload = {
            "crn": f"TEST{random.randint(10000, 99999)}",
            "subject": "TEST 1001",
            "section_number": "01",
            "course_name": "Pytest Automated Test Section",
            "instructor_id": INSTRUCTOR_GWID,
        }
        res = admin_session.post(sections_url, json=section_payload)
        assert res.status_code in [200, 201]
        created_section_id = res.json()["section_id"]

        # 3. Enroll users
        enroll_url = f"{sections_url}/{created_section_id}/enroll"
        for user in [TEST_STUDENT, TEST_TA]:
            res = admin_session.post(enroll_url, json={"email": user["email"]})
            assert res.status_code == 200

        # 4. Yield control to the tests
        yield {
            "section_id": created_section_id,
            "student_gwid": TEST_STUDENT["gwid"],
            "student_email": TEST_STUDENT["email"],
            "instructor_email": "prof@test.com",  # Seeded instructor email
            "admin_email": ADMIN_CREDENTIALS["email"],  # Add this line
            "ta_gwid": TEST_TA["gwid"],
        }

    finally:
        print("\n✓ Tearing down session-wide test section and users...")
        if created_section_id:
            admin_session.delete(f"{api_url}/api/admin/sections/{created_section_id}")
        for gwid in created_user_gwids:
            admin_session.delete(f"{users_url}{gwid}")
