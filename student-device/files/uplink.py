import requests
import os

url = "http://192.168.0.54:8001/api/uid"
params = {"uid": os.getenv("USER")}

response = requests.post(url, params=params)

print(response.status_code)
print(response.json())