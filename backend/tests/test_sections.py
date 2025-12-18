# backend/tests/test_sections.py

import pytest
import random

# --- Test Data ---
# Use the existing seeded instructor for creating sections.
# From the health check script, this is SEED_ADMIN.
INSTRUCTOR_GWID = "G88888888"

# We will create and clean up these users for our section tests.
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
    "user_type": "student",  # TAs are created as students first
}


@pytest.fixture(scope="module")
def setup_section_with_users(admin_session, api_url):
    """
    A powerful pytest fixture for modular setup and teardown.
    This fixture ensures a clean environment for section-related tests.
    It runs ONCE for this entire test file ('module' scope).

    1. Creates a test student and a test TA.
    2. Creates a new test section.
    3. Enrolls both users into the section.
    4. Yields the IDs for the tests to use.
    5. After all tests in the module run, it cleans up by deleting the
       section and both users, guaranteeing test isolation.
    """
    users_url = f"{api_url}/api/admin/users/"
    sections_url = f"{api_url}/api/sections"

    # --- Setup Phase ---
    created_user_gwids = []
    created_section_id = None
    try:
        # 1. Create users
        for user in [TEST_STUDENT, TEST_TA]:
            admin_session.delete(f"{users_url}{user['gwid']}")  # Pre-cleanup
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
            "ta_gwid": TEST_TA["gwid"],
        }

    finally:
        # --- Teardown Phase (runs after all tests complete) ---
        print("\n✓ Tearing down test section and users...")
        if created_section_id:
            admin_session.delete(f"{api_url}/api/admin/sections/{created_section_id}")
        for gwid in created_user_gwids:
            admin_session.delete(f"{users_url}{gwid}")


def test_get_instructor_sections(admin_session, api_url):
    """Test 3A: Verifies an instructor's sections can be listed."""
    response = admin_session.get(f"{api_url}/api/sections/{INSTRUCTOR_GWID}")
    assert response.status_code == 200
    data = response.json()
    assert "sections" in data
    assert isinstance(data["sections"], list)


def test_get_section_roster(admin_session, api_url, setup_section_with_users):
    """Test 3B: Verifies the roster contains the correctly enrolled users."""
    section_id = setup_section_with_users["section_id"]
    student_gwid = setup_section_with_users["student_gwid"]
    ta_gwid = setup_section_with_users["ta_gwid"]

    roster_url = f"{api_url}/api/sections/{section_id}/roster"
    response = admin_session.get(roster_url)
    assert response.status_code == 200

    roster = response.json()
    roster_gwids = {user["gwid"] for user in roster}

    assert student_gwid in roster_gwids
    assert ta_gwid in roster_gwids


def test_promote_student_to_ta(admin_session, api_url, setup_section_with_users):
    """Test 3C: Verifies the TA promotion functionality."""
    section_id = setup_section_with_users["section_id"]
    ta_gwid = setup_section_with_users["ta_gwid"]

    # 1. Promote the user
    promote_url = f"{api_url}/api/sections/{section_id}/promote"
    promote_payload = {"student_gwid": ta_gwid}
    response = admin_session.post(promote_url, json=promote_payload)
    assert response.status_code == 200
    assert response.json()["message"] == "Student promoted to TA successfully."

    # 2. Verify the role change in the roster
    roster_url = f"{api_url}/api/sections/{section_id}/roster"
    response_roster = admin_session.get(roster_url)
    roster = response_roster.json()
    promoted_user = next((user for user in roster if user["gwid"] == ta_gwid), None)

    assert promoted_user is not None, "Promoted TA not found in roster."
    assert (
        promoted_user["role"].upper() == "TA"
    ), "User's role was not updated to TA in the roster."
