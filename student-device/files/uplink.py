import requests
import uuid
import socket
import platform
from datetime import datetime
import os

def get_mac_address():
    mac = uuid.getnode()
    return mac_hex.upper()

def get_ip_address():
    hostname = socket.gethostname()
    return socket.gethostbyname(hostname)

def get_device_name():
    return platform.node()

def get_student_gwid():
    # Reads the current OS username
    return os.getenv("USER") or os.getenv("USERNAME")  # Linux/macOS OR Windows

url = "http://192.168.0.54:8001/device_uplink"

payload = {
    "mac_address": get_mac_address(),
    "ip_address": get_ip_address(),
    "student_gwid": get_student_gwid(),  # <-- automatically pulled
    "device": get_device_name(),
    "login_time": datetime.now().isoformat()
}

response = requests.post(url, json=payload)
print(response.status_code)
print(response.json())