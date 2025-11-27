import requests
from datetime import datetime

url = "http://192.168.0.54:8001/device_uplink"

payload = {
    "mac_address": "AA:BB:CC:DD:EE:FF",
    "ip_address": "192.168.1.54",
    "student_gwid": "G12345678",
    "device": "MacBook Pro",
    "login_time": datetime.now().isoformat()  # auto timestamp
}

response = requests.post(url, json=payload)
print(response.status_code)
print(response.json())