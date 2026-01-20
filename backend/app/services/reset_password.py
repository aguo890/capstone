import random
import time
import secrets
from typing import Optional  # <--- CRITICAL FIX
from .redis_client import redis_client
import logging
import hashlib

TOKEN_EXPIRY_SECONDS = 1200  # 20 mins


def generate_reset_password_token():
    return secrets.token_urlsafe(32)

logger = logging.getLogger(__name__)


def store_reset_password_token(email: str, token: str):
    try:
        # Hash the token before storing it in redis
        token_hash = hashlib.sha256(token.encode()).hexdigest()
        redis_client.setex(f"token:{token_hash}", TOKEN_EXPIRY_SECONDS, email)
    except Exception as e:
        logger.warning(f"Redis unavailable. Using in-memory fallback. Error: {e}")


def verify_reset_password_token(email: str, token: str) -> bool:
    # 1. Try Redis
    # Hash the token before comparing it with the stored token
    token_hash = hashlib.sha256(token.encode()).hexdigest()
    try:
        stored = redis_client.get(f"token:{token_hash}")
        if stored:
            # Handle bytes vs str decoding if necessary
            if isinstance(stored, bytes):
                stored = stored.decode("utf-8")

            if stored == email:
                redis_client.delete(f"token:{token_hash}")  # one-time use
                return True
            return False
    except Exception:
        pass  # Fall through to memory check

    return False


def get_stored_reset_password_token(email: str) -> Optional[str]:
    """
    Retrieves the current token for an email without verifying/deleting it.
    Used primarily for Development Mode auto-login logic.
    """
    # 1. Try Redis
    try:
        stored = redis_client.get(f"token:{token_hash}")
        if stored:
            if isinstance(stored, bytes):
                return stored.decode("utf-8")
            return stored
    except Exception:
        pass

    return None

def get_user_email_from_token(token: str) -> Optional[str]:
    try:
        token_hash = hashlib.sha256(token.encode()).hexdigest()
        stored = redis_client.get(f"token:{token_hash}")
        if stored:
            if isinstance(stored, bytes):
                return stored.decode("utf-8")
            return stored
    except Exception:
        pass

    return None
