from typing import Union
import mysql.connector
import os
from fastapi import FastAPI

app = FastAPI()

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