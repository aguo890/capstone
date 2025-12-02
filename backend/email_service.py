import os
import smtplib
from dotenv import load_dotenv
from email.message import EmailMessage

load_dotenv()

SMTP_USER = os.getenv("SMTP_USER")
SMTP_PASS = os.getenv("SMTP_PASS")
SMTP_HOST = os.getenv("SMTP_HOST", "smtp.gmail.com")
SMTP_PORT = int(os.getenv("SMTP_PORT", 587))


def send_email(to: str, otp: str):

    print(f"Sending email to {to} with OTP {otp}")  # Debug log

    msg = EmailMessage()
    msg["Subject"] = "Your JEGA Verification Code"
    msg["From"] = SMTP_USER
    msg["To"] = to
    msg.set_content(f"Your one-time JEGA verification code is:\n\n{otp}\n\nExpires in 5 minutes.")

    with smtplib.SMTP(SMTP_HOST, SMTP_PORT) as s:
        s.starttls()
        s.login(SMTP_USER, SMTP_PASS)
        s.send_message(msg)
