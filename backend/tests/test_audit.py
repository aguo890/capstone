import pytest
import requests
import time


# Helper function to query the audit log and find a specific entry
def find_audit_log(
    session: requests.Session, url: str, action_type: str, details_substring: str
):
    """Queries the audit log and returns True if a matching log is found."""
    try:
        # Corrected the endpoint from /audit-log to /data/audit_logs
        r = session.get(f"{url}/api/admin/data/audit_logs")
        r.raise_for_status()
        logs = r.json()
        for log in logs:
            # CORRECTED: The schema uses 'action_type', not 'action'.
            if log.get("action_type") == action_type and details_substring in log.get(
                "details", ""
            ):
                return True
        return False
    except (requests.RequestException, ValueError) as e:
        pytest.fail(f"Failed to query or parse audit log: {e}")


def test_ta_promotion_is_audited(admin_session, api_url, managed_test_session):
    """
    Test 10: Verifies that promoting a student to a TA is logged. (Law #5)
    """
    student_gwid = managed_test_session["student_gwid"]
    admin_email = managed_test_session["admin_email"]

    # Action: Promote the student to TA
    # Corrected payload key from 'role' to 'user_type' to match the UserRoleUpdate schema
    payload = {"user_type": "TA"}
    r_promote = admin_session.put(
        f"{api_url}/api/admin/users/{student_gwid}/role", json=payload
    )
    assert r_promote.status_code == 200, "Failed to promote user to TA."

    # Verification: Check the audit log
    # CRITICAL FIX: The router translates 'TA' to 'instructor' for the DB update.
    # The CRUD logs the final DB role change ('instructor').
    details_to_find = f"User {admin_email} changed role of {student_gwid} to instructor"
    log_found = find_audit_log(
        admin_session, api_url, "USER_ROLE_CHANGE", details_to_find
    )

    assert log_found, "TA promotion audit log was not found."


def test_user_create_delete_is_audited(admin_session, api_url):
    """
    Test 11: Verifies the full create/delete user lifecycle is audited. (Law #5)
    """
    # Use a unique identifier to avoid conflicts with other tests
    timestamp = int(time.time())
    new_user_email = f"audit.test.{timestamp}@test.com"
    # The schema requires a GWID in the format "G" followed by exactly 8 digits.
    # We use the last 8 digits of the timestamp to create a valid and unique GWID.
    new_user_gwid = f"G{str(timestamp)[-8:]}"
    admin_email = "admin@test.com"  # The default admin performing the action

    # --- 1. Create User and Verify Audit Log ---
    create_payload = {
        "email": new_user_email,
        "gwid": new_user_gwid,
        "user_type": "student",  # Corrected key from 'role' to 'user_type'
        "first_name": "Audit",
        "last_name": "Test User",
        "password": "a_secure_password",  # Added the required 'password' field
    }
    r_create = admin_session.post(f"{api_url}/api/admin/users", json=create_payload)
    assert r_create.status_code == 200, "Failed to create user for audit test."

    create_details = f"User {admin_email} created new user {new_user_email} ({new_user_gwid}) with role student"
    create_log_found = find_audit_log(
        admin_session, api_url, "USER_CREATE", create_details
    )
    assert create_log_found, "USER_CREATE audit log was not found."

    # --- 2. Delete User and Verify Audit Log ---
    r_delete = admin_session.delete(f"{api_url}/api/admin/users/{new_user_gwid}")
    assert r_delete.status_code == 200, "Failed to delete user for audit test."

    delete_details = (
        f"User {admin_email} deleted user {new_user_email} ({new_user_gwid})"
    )
    delete_log_found = find_audit_log(
        admin_session, api_url, "USER_DELETE", delete_details
    )
    assert delete_log_found, "USER_DELETE audit log was not found."
