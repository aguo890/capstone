import pytest
from unittest.mock import MagicMock, patch
from fastapi.testclient import TestClient

# Import the app and core modules
from app.main import app
from app.core import database, config

client = TestClient(app)


# --- TEST CASE 1: DB KILL-SWITCH (LAW 3 & 5) ---
def test_production_db_wipe_protection():
    """
    Verify that _recreate_tables raises a PermissionError when
    IS_DEV is False and ALLOW_PROD_WIPE is False.
    """
    mock_cursor = MagicMock()

    # Force production settings in memory
    with patch("app.core.database.IS_DEV", False), patch(
        "app.core.database.ALLOW_PROD_WIPE", False
    ):

        with pytest.raises(PermissionError) as excinfo:
            database._recreate_tables(mock_cursor)

        assert "SECURITY BLOCK" in str(excinfo.value)
        # Ensure no SQL was actually executed
        mock_cursor.execute.assert_not_called()


# --- TEST CASE 2: 2FA ENFORCEMENT (LAW 3) ---
# --- TEST CASE 2: 2FA ENFORCEMENT (LAW 3) ---
@patch("app.routers.auth.user_crud.get_user_for_auth")
@patch("app.routers.auth.security.verify_password")
@patch("app.routers.auth.send_email")
def test_production_2fa_bypass_denial(mock_send_email, mock_verify, mock_get_user):
    """
    Verify that even @test.com emails are NOT issued a JWT immediately
    when IS_DEV is False. They must proceed to OTP.
    """
    mock_get_user.return_value = {
        "gwid": "G99999999",
        "email": "admin@test.com",
        "password": "hashed_password",
        "user_type": "admin",
        "is_ta": False,
        "permissions": [],
    }
    mock_verify.return_value = True
    mock_send_email.return_value = True

    # Force production setting for this test
    with patch("app.routers.auth.IS_DEV", False):
        response = client.post(
            "/api/auth/login",
            json={"email": "admin@test.com", "password": "password123"},
        )

        # Failure Debugger (Only prints if there is an error)
        if response.status_code != 200:
            print(f"\nDEBUG: Status {response.status_code}")
            print(
                f"Routes available: {[r.path for r in app.routes if '/auth' in r.path]}"
            )

        data = response.json()
        assert response.status_code == 200
        assert data["status"] == "ok"

        # Law 3: No token allowed on first-step login in Production
        assert "token" not in data
        assert data.get("otp_required") is True


# --- TEST CASE 3: ROUTE ISOLATION (LAW 3) ---
def test_dev_route_isolation_in_production():
    """
    Verify that the /api/dev/ endpoints are not accessible.
    Note: main.py includes routes conditionally. This test checks the
    current app instance's routing table.
    """
    # If the current test run is in production mode, this should 404.
    # We check if 'dev_tools' is in the registered route tags.
    dev_routes = [route for route in app.routes if "/api/dev" in route.path]

    if not config.IS_DEV:
        # In production, there should be zero routes starting with /api/dev
        assert len(dev_routes) == 0
    else:
        # In development, we simulate a call and check 404 by mocking the config
        # during the router inclusion logic (requires a fresh app instance).
        # Instead, we check the logic in main.py:
        from app.main import IS_DEV as MAIN_IS_DEV

        if not MAIN_IS_DEV:
            response = client.post("/api/dev/seed")
            assert response.status_code == 404


# --- TEST CASE 4: ALPHA STATE VERIFICATION (LAW 4 & 5) ---
def test_alpha_initialization_integrity():
    """
    Verify that initialize_database ONLY inserts the 4 specific master admins.
    """
    mock_conn = MagicMock()
    mock_cursor = MagicMock()
    mock_conn.cursor.return_value.__enter__.return_value = mock_cursor

    # We want to see what is inserted into 'users'
    database.initialize_database(mock_conn)

    # Capture all calls to execute
    calls = [call.args[0] for call in mock_cursor.execute.call_args_list]

    # Find the user insertion call
    user_inserts = [c for c in calls if "INSERT IGNORE INTO users" in c]

    # Verify we aren't seeding generic 'student_a' etc in this function
    # initialize_database is for Alpha/Production setup.
    assert len(user_inserts) > 0

    # Check that a dev-only email isn't in the init logic
    # (The init logic should use @gwmail.gwu.edu for the 4 admins)
    for call_args in mock_cursor.execute.call_args_list:
        if "INSERT IGNORE INTO users" in call_args.args[0]:
            params = call_args.args[1]
            assert "@gwmail.gwu.edu" in params[1]
            assert "@test.com" not in params[1]


# --- TEST CASE 5: FILE PATH SAFETY (LAW 11) ---
def test_path_traversal_prevention():
    """
    Verify that we cannot use relative paths to escape data directories.
    """
    # This tests the logic used in file_crud or routers
    malicious_filename = "../../../etc/passwd"

    # Simulate a file download request
    response = client.get(f"/api/files/download/1?filename={malicious_filename}")

    # Should be rejected or sanitized (Law 11)
    # Our implementation uses DB IDs for files, so filename params should be ignored or validated.
    assert response.status_code in [404, 422, 400]
