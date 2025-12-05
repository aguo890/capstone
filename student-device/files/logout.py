import requests
import uuid
import socket
import platform
import os
from datetime import datetime

def get_mac_address():
    mac_hex = uuid.getnode()
    mac = ":".join(f"{(mac_hex >> ele) & 0xff:02x}" for ele in range(40, -1, -8))
    return mac.upper()

def get_ip_address():
    hostname = socket.gethostname()
    return socket.gethostbyname(hostname)

def get_device_name():
    return platform.node()

def get_student_gwid():
    return os.getenv("USER") or os.getenv("USERNAME")

url = "http://192.168.0.54:8001/device_uplink"

payload = {
    "action": "logout",
    "mac_address": get_mac_address(),
    "ip_address": get_ip_address(),
    "student_gwid": get_student_gwid(),
    "device": get_device_name(),
    "logout_time": datetime.now().isoformat()
}

response = requests.post(url, json=payload)
print(response.status_code)
print(response.json())
