import requests
import random
import string
import socket
from datetime import datetime, timedelta
import time

URL = "http://localhost:8000/device_uplink"
NUM_REQUESTS = 25  # change this to however many devices you want to simulate

def random_mac():
    return ":".join(f"{random.randint(0, 255):02X}" for _ in range(6))

def random_ip():
    return f"192.168.{random.randint(0, 255)}.{random.randint(2, 254)}"

def random_gwid():
    # GWID format: G + 8 digits
    return "G" + "".join(random.choices(string.digits, k=8))

def random_device_name():
    devices = ["MacBook Pro", "Dell Latitude", "Lenovo ThinkPad", "Surface Pro", "iMac", "Custom PC"]
    return random.choice(devices)

def random_login_time():
    # Random timestamp within last 24 hours
    delta = timedelta(minutes=random.randint(0, 1440))
    return (datetime.now() - delta).isoformat()

for i in range(NUM_REQUESTS):
    payload = {
        "mac_address": random_mac(),
        "ip_address": random_ip(),
        "student_gwid": random_gwid(),
        "device": random_device_name(),
        "login_time": random_login_time()
    }

    print(f"[{i+1}/{NUM_REQUESTS}] Sending:", payload)

    try:
        response = requests.post(URL, json=payload)
        print("Status:", response.status_code, "Response:", response.json())
    except Exception as e:
        print("Error:", e)

    time.sleep(0.2)  # slight delay between requests (optional)
