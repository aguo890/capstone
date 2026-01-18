# backend/tests/test_auth_diagnostic.py

import requests
import json
import base64
import time
from datetime import datetime


def decode_token(token):
    """Decode JWT token"""
    try:
        parts = token.split(".")
        payload = parts[1]
        # Add padding
        padding = 4 - len(payload) % 4
        if padding != 4:
            payload += "=" * padding
        decoded = base64.b64decode(payload)
        return json.loads(decoded)
    except:
        return None


def test_current_state(api_url="http://localhost:8000"):
    """Test current authentication state"""
    print("🔍 DIAGNOSTIC AUTH TEST")
    print("=" * 60)

    test_users = [
        {"email": "admin@test.com", "password": "hardtoguesspassword", "role": "admin"},
        {
            "email": "prof@test.com",
            "password": "hardtoguesspassword",
            "role": "instructor",
        },
        {
            "email": "student_a@test.com",
            "password": "hardtoguesspassword",
            "role": "student",
        },
    ]

    current_time = int(time.time())
    print(f"Current timestamp: {current_time}")
    print(f"Current UTC time: {datetime.utcnow()}")

    for user in test_users:
        print(f"\n👤 Testing {user['email']} ({user['role']})...")

        # Login
        response = requests.post(
            f"{api_url}/api/login",
            json={"email": user["email"], "password": user["password"]},
        )

        print(f"  Status: {response.status_code}")

        if response.status_code == 200:
            data = response.json()
            token = data.get("token")
            user_data = data.get("user", {})

            if token:
                payload = decode_token(token)

                print(f"  ✅ Token obtained")
                print(f"  User type: {user_data.get('user_type')}")
                print(f"  User permissions: {user_data.get('permissions', [])}")

                if payload:
                    print(f"  Token payload:")
                    for key, value in payload.items():
                        if key == "exp":
                            # Convert timestamp to readable time
                            exp_time = datetime.fromtimestamp(value)
                            time_diff = value - current_time
                            print(
                                f"    {key}: {value} ({exp_time}) - {time_diff/60:.1f} minutes from now"
                            )
                        else:
                            print(f"    {key}: {value}")
                else:
                    print(f"  ❌ Could not decode token")
            else:
                print(f"  ❌ No token in response")
        else:
            print(f"  ❌ Login failed: {response.text}")

    print("\n" + "=" * 60)
    print("📋 ISSUES FOUND:")
    print("1. Check if tokens have 'role' field (they should)")
    print("2. Check expiration timestamps (should be ~30 minutes in future)")
    print("3. Verify permissions match expected roles")
    print("=" * 60)


if __name__ == "__main__":
    test_current_state()
