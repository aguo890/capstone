# main.py

from typing import Union
import mysql.connector
import os
from fastapi import FastAPI, UploadFile, File
from fastapi.middleware.cors import CORSMiddleware

app = FastAPI()

#10MB
MAX_FILE_SIZE = 10 * 1024 * 1024 

# ==================== ADD THIS MIDDLEWARE ====================
# Define the list of origins that are allowed to make requests
origins = [
    "http://localhost:3001",  # The default port for React's development server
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


#file upload
@app.post("/file_upload")
def file_upload(file: UploadFile = File(...)):
    #Upload file to the server and store the path in databse

    #Read file content as bytes
    file_content = await file.read()
    file_size = len(contents)

    #Check the size of the file
    if file_size > MAX_FILE_SIZE:
        raise HTTPException(
            status_code=400, 
            detail=f"File too large. Max size: {MAX_FILE_SIZE / (1024*1024)}MB"
        )

    # Generate unique filename
    file_extension = get_file_extension(filename)
    unique_filename = f"{uuid.uuid4()}.{file_extension}"

    # Save to database
    conn = get_db_connection()
    cursor = conn.cursor()
    
    try:
        query = """
            INSERT INTO files (filename, file_path, file_type, file_size)
            VALUES (%s, %s, %s, %s)
        """
        cursor.execute(query, (
            unique_filename,
            file_path,
            file.content_type or f"application/{file_extension}",
            file_size
        ))
        conn.commit()
        file_id = cursor.lastrowid

    return FileUploadResponse(
        message="File uploaded successfully",
        file_id=file_id,
        filename=original_filename,
        file_size=file_size
    )
    
    # Insert into database
    # sql = "INSERT INTO files (filename, file_data, file_type) VALUES (%s, %s, %s)"
    # values = (file.filename, file_content, file.content_type)
    
    # mycursor.execute(sql, values)
    # mydb.commit()
    
    # return {"message": "File uploaded successfully", "id": mycursor.lastrowid}