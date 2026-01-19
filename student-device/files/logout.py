# Send a logout POST request
# to the server
# Place this script in /opt/, make it executable, and add it to /etc/gdm/PostLogin/Default as `python3 /opt/logout.py`

import requests
import uuid
import socket
import platform
import os
from datetime import datetime

def get_mac_address():

    #grab mac address
    mac_int = uuid.getnode()

    #conver to HEX
    mac_hex = f"{mac_int:012x}"


    #format
    mac_address = ":".join(mac_hex[i:i+2] for i in range(0, 12, 2))

    return mac_address.upper()

def get_ip_address():
    hostname = socket.gethostname()
    return socket.gethostbyname(hostname)

def get_device_name():
    return platform.node()

def get_student_gwid():
    return os.getenv("USER") or os.getenv("USERNAME")

url = "http://192.168.0.54:8001/api/lab/devices/uplink"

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