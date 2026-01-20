# auth.py - Fix imports at the top
import os
from datetime import datetime, timedelta
from typing import Optional, List
from fastapi import APIRouter, Depends, HTTPException
from fastapi.security import OAuth2PasswordRequestForm
from jose import jwt

# Removed SQLAlchemy import to comply with 'NO ORM' Law

from ..crud import user_crud
from ..core import database, security
from ..models.schemas import LogInRequest, OTPPayload, RequestResetPayload, ResetPasswordPayload
from ..services.otp_service import generate_otp, store_otp, verify_otp
from ..services.email_service import send_email, send_reset_password_email
from ..services.reset_password import generate_reset_password_token, store_reset_password_token, verify_reset_password_token, get_user_email_from_token

router = APIRouter()

# --- Configuration (Law 3 Hardening) ---
from ..core.config import IS_DEV

SECRET_KEY = os.getenv("JWT_SECRET_KEY", "your-secret-key-here-change-in-production")
ALGORITHM = "HS256"
ACCESS_TOKEN_EXPIRE_MINUTES = 30


# When creating JWT tokens, include the user's role
def create_access_token(data: dict, expires_delta: Optional[timedelta] = None):
    to_encode = data.copy()
    if expires_delta:
        expire = datetime.utcnow() + expires_delta
    else:
        expire = datetime.utcnow() + timedelta(minutes=15)
    to_encode.update({"exp": expire})
    # Make sure role is included in the token
    encoded_jwt = jwt.encode(to_encode, SECRET_KEY, algorithm=ALGORITHM)
    return encoded_jwt


@router.post("/login")
def login(request: LogInRequest, db=Depends(database.get_db)):
    """
    Validates credentials. In DEV mode, fully bypasses 2FA for @test.com users.
    Supports login via email OR GWID.
    """
    print(f"Login attempt for user: {request.identifier}")

    user = user_crud.get_user_for_auth(db, request.identifier)

    if not user or not security.verify_password(request.password, user["password"]):
        raise HTTPException(status_code=401, detail="Invalid email/GWID or password.")

    # --- DEV MODE: 2FA COMPLETE BYPASS ---
    # Use the user's actual email (from DB) for the dev bypass check
    if IS_DEV and user["email"].endswith("@test.com"):
        print(
            f"⚠️ DEV MODE: Bypassing 2FA for {user['email']}, creating token and returning payload."
        )

        # FIXED: Include user_type in token to match DB field naming
        access_token = create_access_token(
            data={
                "sub": user["email"],
                "role": user["user_type"],  # Changed user_type to role for consistency
                "user_id": str(user["gwid"]),  # Use GWID as the unique sub-ID
                "permissions": user.get("permissions", []),
            }
        )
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
    # Use the user's actual email from the database for OTP
    user_email = user["email"]
    otp = generate_otp()
    store_otp(user_email, otp)
    send_email(user_email, otp)

    return {
        "status": "ok",
        "message": "credentials verified",
        "otp_required": True,
        "email": user_email,  # Return actual email for OTP verification (even when logged in via GWID)
    }


@router.post("/verify-otp")
async def verify(payload: OTPPayload, db=Depends(database.get_db)):
    """
    Step 2 of 2FA: Verify OTP code and return complete user data.
    """
    if verify_otp(payload.email, payload.otp):
        # Get the user from database after successful OTP verification
        full_user = user_crud.get_user_for_auth(db, payload.email)
        if not full_user:
            raise HTTPException(status_code=404, detail="User not found")

        # FIXED: Include role in token
        access_token = create_access_token(
            data={
                "sub": full_user["email"],
                "role": full_user["user_type"],  # Add role
                "user_id": str(full_user["id"]),  # Add user_id
                "permissions": full_user.get("permissions", []),  # Add permissions
            }
        )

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


@router.post("/finalize-login")
async def finalize_login(request: LogInRequest, db=Depends(database.get_db)):
    # Step 1: Fetch User (supports email or GWID)
    user = user_crud.get_user_for_auth(db, request.identifier)

    # Step 2: Verify Password
    if not user or not security.verify_password(request.password, user["password"]):
        raise HTTPException(status_code=401, detail="Invalid email/GWID or password.")

    # Step 3: Create JWT Token (FIXED: Include role)
    access_token = create_access_token(
        data={
            "sub": user["email"],
            "role": user["user_type"],  # Add role
            "user_id": str(user["id"]),  # Add user_id
            "permissions": user.get("permissions", []),  # Add permissions
        }
    )

    # Step 4: Sanitize and prepare response
    user_data_to_return = {
        "token": access_token,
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

@router.post("/request-reset")
def request_reset(payload: RequestResetPayload, db=Depends(database.get_db)):
    """Request a password reset email"""
    # Step 1: Fetch User by email
    user = user_crud.get_user_for_auth(db, payload.email)
    if not user:
        # Security: Don't reveal if email exists or not
        return {"success": True, "message": "If that email exists, a reset link has been sent"}
    
    # Step 2: Generate Reset Token
    reset_token = generate_reset_password_token()
    
    # Step 3: Store Reset Token
    store_reset_password_token(user["email"], reset_token)
    
    # Step 4: Send Reset Email
    send_reset_password_email(user["email"], reset_token)
    
    return {"success": True, "message": "If that email exists, a reset link has been sent"}


@router.post("/reset-password")
def reset_password(payload: ResetPasswordPayload, db=Depends(database.get_db)):
    """Reset password using a valid token"""

    #Get email from token
    email = get_user_email_from_token(payload.token)
    print(f"Email: {email}")
    if not email:
        raise HTTPException(status_code=401, detail="Invalid or expired reset token")

    #Verify the token using verify_reset_password_token
    if not verify_reset_password_token(email, payload.token):
        raise HTTPException(status_code=401, detail="Invalid or expired reset token")
    
    #Find the user by email (you'll need to track email with token)
    user = user_crud.get_user_for_auth(db, email)
    if not user:
        raise HTTPException(status_code=404, detail="User not found")
    
    #Hash and update the user's password
    update_data = {
        "password": payload.new_password
    }
    
    ret = user_crud.update_user_details(db, user["gwid"], update_data)

    if not ret['success']:
        raise HTTPException(status_code=500, detail="Failed to update password")

    #Return success
    return {"success": True, "message": "Password reset successful"}
