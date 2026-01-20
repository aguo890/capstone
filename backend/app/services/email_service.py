import os
import smtplib
from dotenv import load_dotenv
from email.message import EmailMessage

load_dotenv()

SMTP_USER = "testingfacilityjegagw@gmail.com"
SMTP_PASS = os.getenv("SMTP_PASS")
SMTP_HOST = "smtp.gmail.com"
SMTP_PORT = 587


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

def send_reset_password_email(to: str, reset_token: str):
    print(f"Sending reset password email to {to} with token {reset_token}")  # Debug log
    msg = EmailMessage()
    msg["Subject"] = "Your JEGA Reset Password URL is here!"
    msg["From"] = SMTP_USER
    msg["To"] = to
    msg.set_content(f"Your reset password URL is:\n\nhttp://localhost:3000/reset-password?token={reset_token}\n\nExpires in 20 minutes.")
    with smtplib.SMTP(SMTP_HOST, SMTP_PORT) as s:
        s.starttls()
        s.login(SMTP_USER, SMTP_PASS)
        s.send_message(msg)
