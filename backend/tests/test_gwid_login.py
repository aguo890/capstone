
import pytest
import requests

# Use admin account for testing
USER_EMAIL = "admin@test.com"
USER_GWID = "G99999999"
PASSWORD = "hardtoguesspassword"

def test_login_with_email(api_url):
    """Test login using email address."""
    response = requests.post(f"{api_url}/api/auth/login", json={
        "email": USER_EMAIL,
        "password": PASSWORD
    })
    assert response.status_code == 200, f"Email login failed: {response.text}"
    data = response.json()
    
    # In DEV mode for @test.com, 2FA might be bypassed directly
    if "token" in data:
        print("DEV Bypass active for Email login")
        assert data["user"]["email"] == USER_EMAIL
        assert data["user"]["gwid"] == USER_GWID
    else:
        print("OTP required for Email login")
        assert data["otp_required"] is True
        assert data["email"] == USER_EMAIL

def test_login_with_gwid(api_url):
    """Test login using GWID."""
    response = requests.post(f"{api_url}/api/auth/login", json={
        "email": USER_GWID,  # Sending GWID in the 'email' (identifier) field
        "password": PASSWORD
    })
    assert response.status_code == 200, f"GWID login failed: {response.text}"
    data = response.json()
    
    # In DEV mode for @test.com users, 2FA might be bypassed
    # Even if we login with GWID, the backend finds the user and sees the email ends with @test.com
    if "token" in data:
        print("DEV Bypass active for GWID login")
        assert data["user"]["email"] == USER_EMAIL
        assert data["user"]["gwid"] == USER_GWID
    else:
        print("OTP required for GWID login")
        assert data["otp_required"] is True
        # CRITICAL: Verify the response contains the actual EMAIL, not the GWID we sent
        assert data["email"] == USER_EMAIL

def test_invalid_gwid(api_url):
    """Test login with invalid GWID format/value."""
    response = requests.post(f"{api_url}/api/auth/login", json={
        "email": "G00000000",  # Non-existent GWID
        "password": PASSWORD
    })
    assert response.status_code == 401
