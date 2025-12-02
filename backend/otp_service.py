import random
from redis_client import redis_client

OTP_EXPIRY_SECONDS = 300  # 5 mins

def generate_otp():
    return str(random.randint(100000, 999999))  # 6 digits

def store_otp(email: str, otp: str):
    redis_client.setex(f"otp:{email}", OTP_EXPIRY_SECONDS, otp)

def verify_otp(email: str, otp: str) -> bool:
    stored = redis_client.get(f"otp:{email}")
    if stored and stored == otp:
        redis_client.delete(f"otp:{email}")  # one-time use
        return True
    return False
