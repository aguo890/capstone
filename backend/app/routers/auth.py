import os
from datetime import datetime, timedelta
from typing import Optional
from fastapi import APIRouter, Depends, HTTPException
from ..crud import user_crud
from jose import jwt
from ..core import database, security
from ..models.schemas import LogInRequest, OTPPayload
from ..services.otp_service import generate_otp, store_otp, verify_otp
from ..services.email_service import send_email

router = APIRouter()

# --- Configuration ---
# Re-evaluating environment here to avoid circular dependency with main.py
JEGA_ENV = os.getenv("JEGA_ENV", "").lower()
IS_DEV = JEGA_ENV == "development"

SECRET_KEY = os.getenv("JWT_SECRET_KEY", "your-secret-key-here-change-in-production")
ALGORITHM = "HS256"
ACCESS_TOKEN_EXPIRE_MINUTES = 30


def create_access_token(data: dict):
    to_encode = data.copy()
    expire = datetime.utcnow() + timedelta(minutes=ACCESS_TOKEN_EXPIRE_MINUTES)
    to_encode.update({"exp": expire})
    encoded_jwt = jwt.encode(to_encode, SECRET_KEY, algorithm=ALGORITHM)
    return encoded_jwt


@router.post("/api/login")
def login(request: LogInRequest, db=Depends(database.get_db)):
    """
    Validates credentials. In DEV mode, fully bypasses 2FA for @test.com users.
    """
    print(f"Login attempt for user: {request.email}")

    user = user_crud.get_user_for_auth(db, request.email)

    if not user or not security.verify_password(request.password, user["password"]):
        raise HTTPException(status_code=401, detail="Invalid email or password.")

    # --- DEV MODE: 2FA COMPLETE BYPASS ---
    if IS_DEV and request.email.endswith("@test.com"):
        print(
            f"⚠️ DEV MODE: Bypassing 2FA for {request.email}, creating token and returning payload."
        )

        # THE FIX: Create a token, just like in the OTP path
        access_token = create_access_token(data={"sub": user["email"]})

        # Assemble the user object
        user_object = {
            "gwid": user["gwid"],
            "id": user["id"],
            "email": user["email"],
            "first_name": user["first_name"],
            "last_name": user["last_name"],
            "user_type": user["user_type"],
            "is_ta": user["is_ta"],
            "permissions": user["permissions"],
        }

        # Return the new, nested payload that the frontend expects
        return {"token": access_token, "user": user_object}

    # --- PRODUCTION: STANDARD OTP FLOW ---
    otp = generate_otp()
    store_otp(request.email, otp)
    send_email(request.email, otp)

    return {"status": "ok", "message": "credentials verified"}


@router.post("/api/verify-otp")
async def verify(payload: OTPPayload, db=Depends(database.get_db)):
    """
    Step 2 of 2FA: Verify OTP code and return complete user data.
    """
    if verify_otp(payload.email, payload.otp):
        # Get the user from database after successful OTP verification
        user = user_crud.get_user_by_email(db, payload.email)
        if not user:
            raise HTTPException(status_code=404, detail="User not found")

        # Create JWT token
        access_token = create_access_token(data={"sub": user["email"]})

        # Get full user data including permissions
        full_user = user_crud.get_user_for_auth(db, payload.email)
        if not full_user:
            raise HTTPException(status_code=404, detail="User details not found")

        # Assemble the nested user object
        user_object = {
            "email": full_user["email"],
            "gwid": full_user["gwid"],
            "first_name": full_user.get("first_name", ""),
            "last_name": full_user.get("last_name", ""),
            "user_type": full_user["user_type"],
            "is_ta": full_user.get("is_ta", False),
            "permissions": full_user.get("permissions", []),
        }

        # Return the new, nested payload that the frontend expects
        return {"token": access_token, "user": user_object}
    raise HTTPException(status_code=401, detail="Invalid or expired code")


@router.post("/api/finalize-login")
async def finalize_login(request: LogInRequest, db=Depends(database.get_db)):
    # Step 1: Fetch User
    user = user_crud.get_user_for_auth(db, request.email)

    # Step 2: Verify Password
    if not user or not security.verify_password(request.password, user["password"]):
        raise HTTPException(status_code=401, detail="Invalid email or password.")

    # Step 3: Create JWT Token (THE FIX)
    access_token = create_access_token(data={"sub": user["email"]})

    # Step 4: Sanitize and prepare response
    user_data_to_return = {
        "token": access_token,  # Add the token to the response
        "gwid": user["gwid"],
        "id": user["id"],
        "email": user["email"],
        "first_name": user["first_name"],
        "last_name": user["last_name"],
        "user_type": user["user_type"],
        "is_ta": user["is_ta"],
        "permissions": user["permissions"],
    }

    print(
        f"Auth Success: {user['email']} (Role: {user['user_type']}, TA: {user['is_ta']})"
    )
    return user_data_to_return
