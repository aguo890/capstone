# main.py

from typing import Union
import mysql.connector
import os
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

app = FastAPI()



# ==================== ADD THIS MIDDLEWARE ====================
# Define the list of origins that are allowed to make requests
origins = [
    "http://localhost:3000",  # The default port for React's development server
]

app.add_middleware(
    CORSMiddleware,
    allow_origins=origins,
    allow_credentials=True,
    allow_methods=["*"],  # Allows all methods (GET, POST, etc.)
    allow_headers=["*"],  # Allows all headers
)
# =============================================================


# Database connection setup
mydb = mysql.connector.connect(
  host="localhost",
  user="root",
  password=f"{os.environ['SQL_PASS']}"
)

mycursor = mydb.cursor()
mycursor.execute("USE testing_facility_database")

# Dummy root endpoint
@app.get("/")
def read_root():
    return {"Hello": "World"}

# Endpoint to get devices
@app.get("/get_devices")
def get_devices(q: Union[str, None] = None):

    sql = "SELECT * FROM device"
    mycursor.execute(sql)
    result = mycursor.fetchall()

    print(result)

    return {"devices": result}