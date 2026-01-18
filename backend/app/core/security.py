import os
from typing import List, Optional
from passlib.context import CryptContext
from fastapi import Depends, HTTPException, status
from fastapi.security import HTTPBearer, HTTPAuthorizationCredentials  # <-- CHANGE THIS
from jose import JWTError, jwt
from sqlalchemy.orm import Session

# Local imports
from ..core import database
from ..crud import user_crud as user_crud  # Explicit import for clarity

# --- HASHING CONFIG ---
pwd_context = CryptContext(schemes=["bcrypt"], deprecated="auto")


def verify_password(plain_password: str, hashed_password: str) -> bool:
    return pwd_context.verify(plain_password, hashed_password)


def hash_password(password: str) -> str:
    return pwd_context.hash(password)


# --- JWT CONFIG ---
# Must match settings in auth router
SECRET_KEY = os.getenv("JWT_SECRET_KEY", "your-secret-key-here-change-in-production")
ALGORITHM = "HS256"
# This new scheme tells the docs to expect a simple Bearer token, which
# is correct for our multi-step 2FA login flow.
bearer_scheme = HTTPBearer()


def get_current_user(
    credentials: HTTPAuthorizationCredentials = Depends(bearer_scheme),
    db: Session = Depends(database.get_db),
):
    """
    Decodes the JWT and retrieves the authoritative user record from the DB.
    Returns the FLAT DICTIONARY from user_crud.get_user_for_auth.
    """
    credentials_exception = HTTPException(
        status_code=status.HTTP_401_UNAUTHORIZED,
        detail="Could not validate credentials",
        headers={"WWW-Authenticate": "Bearer"},
    )

    try:
        token = credentials.credentials  # <-- ADD THIS LINE to extract the token
        payload = jwt.decode(token, SECRET_KEY, algorithms=[ALGORITHM])
        email: str = payload.get("sub")
        if email is None:
            raise credentials_exception
    except JWTError:
        raise credentials_exception

    # Retrieve authoritative identity (SSoT)
    # This returns a dict: {'gwid':..., 'user_type': 'instructor', 'permissions': [...], ...}
    user = user_crud.get_user_for_auth(db, email)

    if user is None:
        raise credentials_exception

    return user


# --- ROLE CHECKS ---


def require_admin(current_user: dict = Depends(get_current_user)):
    """Check if user_type is admin."""
    # current_user is the dictionary returned by get_current_user -> get_user_for_auth
    role = current_user.get("user_type", "").lower()

    if role != "admin":
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Operation requires administrator privileges",
        )
    return current_user


def require_instructor(current_user: dict = Depends(get_current_user)):
    """Check if user is instructor OR admin."""
    role = current_user.get("user_type", "").lower()

    if role not in ["instructor", "admin"]:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Operation requires instructor privileges",
        )
    return current_user


def require_student(current_user: dict = Depends(get_current_user)):
    """Check if user is student."""
    role = current_user.get("user_type", "").lower()

    if role != "student":
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Operation requires student privileges",
        )
    return current_user


def get_permissions_for_role(role: str) -> List[str]:
    """Helper to return permissions list based on role string."""
    permissions_map = {
        "admin": [
            "system:administer",
            "user:manage",
            "course:create",
            "audit:view",
            "section:manage_all",
        ],
        "instructor": [
            "course:manage",
            "section:create",
            "ta:assign",
            "assignment:create",
            "submission:grade",
            "material:upload",
        ],
        "student": ["assignment:submit", "material:view", "section:join", "grade:view"],
    }
    return permissions_map.get(role, [])
