import random
import time
from redis_client import redis_client

OTP_EXPIRY_SECONDS = 300  # 5 mins

# Fallback memory storage for local dev without Redis
_memory_otp_storage = {}


def generate_otp():
    return str(random.randint(100000, 999999))  # 6 digits


def store_otp(email: str, otp: str):
    try:
        redis_client.setex(f"otp:{email}", OTP_EXPIRY_SECONDS, otp)
    except Exception as e:
        print(f"⚠️ Redis unavailable. Using in-memory fallback. Error: {e}")
        # Store tuple: (otp, expiry_timestamp)
        _memory_otp_storage[email] = (otp, time.time() + OTP_EXPIRY_SECONDS)


def verify_otp(email: str, otp: str) -> bool:
    # 1. Try Redis
    try:
        stored = redis_client.get(f"otp:{email}")
        if stored:
            # Handle bytes vs str decoding if necessary
            if isinstance(stored, bytes):
                stored = stored.decode("utf-8")

            if stored == otp:
                redis_client.delete(f"otp:{email}")  # one-time use
                return True
            return False
    except Exception:
        pass  # Fall through to memory check

    # 2. Fallback to Memory
    if email in _memory_otp_storage:
        stored_otp, expiry = _memory_otp_storage[email]
        if time.time() < expiry and stored_otp == otp:
            del _memory_otp_storage[email]  # One-time use
            return True
        # Clean up if expired
        if time.time() > expiry:
            del _memory_otp_storage[email]

    return False
