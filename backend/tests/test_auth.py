# backend/tests/test_auth.py

import requests
import pytest

# A real user that MUST go through 2FA, per Law #6.
REAL_ADMIN_FOR_2FA = {
    "email": "aguo890@gwmail.gwu.edu",
    "password": "hardtoguesspassword",
}


def test_api_connectivity(api_url):
    """Test 1A: Verifies that the server is running and reachable."""
    try:
        response = requests.get(f"{api_url}/")
        assert (
            response.status_code == 200
        ), "Server root endpoint is not responding with 200 OK."
    except requests.exceptions.ConnectionError:
        pytest.fail(f"Connection to {api_url} failed. Is the backend server running?")


def test_admin_login_fixture(admin_session, api_url):
    """Test 1B: Verifies that the admin_session fixture successfully authenticates."""
    # The presence of the 'admin_session' fixture already proves login worked.
    # We can add a simple check to a protected endpoint to be certain.
    response = admin_session.get(f"{api_url}/api/admin/system-status")
    assert (
        response.status_code == 200
    ), "Authenticated session could not access a protected admin route."


def retrieve_otp_for_test(api_url, email: str):
    """Helper to get OTP from the temporary development endpoint."""
    response = requests.get(f"{api_url}/api/dev/get-otp?email={email}")
    response.raise_for_status()
    return response.json().get("otp")


def test_two_factor_auth_lifecycle(api_url):
    """
    Test 7: Verifies the full 2FA process for a non-@test.com user.
    This test does not use the admin_session fixture because it must
    test the login process from an unauthenticated state.
    """
    # Step 1: Initiate login to trigger OTP generation
    r_step1 = requests.post(
        f"{api_url}/api/auth/login",
        json={
            "email": REAL_ADMIN_FOR_2FA["email"],
            "password": REAL_ADMIN_FOR_2FA["password"],
        },
    )
    assert r_step1.status_code == 200, "Login Step 1 (credential check) failed."
    # Per Law #6, the response for a real user should NOT contain a token yet.
    assert "token" not in r_step1.json(), "2FA was bypassed for a non-test email."

    # Step 2: Retrieve the generated OTP via the dev endpoint
    otp_code = retrieve_otp_for_test(api_url, REAL_ADMIN_FOR_2FA["email"])
    assert otp_code is not None, "Could not retrieve OTP using dev endpoint."

    # Step 3: Finalize login by verifying the OTP
    r_step2 = requests.post(
        f"{api_url}/api/auth/verify-otp",
        json={"email": REAL_ADMIN_FOR_2FA["email"], "otp": otp_code},
    )
    assert r_step2.status_code == 200, "Login Step 2 (OTP verification) failed."

    # The final response MUST contain the token and user object.
    final_data = r_step2.json()
    assert "token" in final_data
    assert "user" in final_data
    assert final_data["user"]["email"] == REAL_ADMIN_FOR_2FA["email"]
