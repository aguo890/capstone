# frontend\evelina_implementation\main.py
from dotenv import load_dotenv

load_dotenv()  # This line reads the .env file and loads the variables

import os
import uuid
import shutil
from fastapi import FastAPI, UploadFile, File, HTTPException, Request, Header, Depends
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse, StreamingResponse
from fastapi.staticfiles import StaticFiles
import uvicorn
import asyncio
import json
from contextlib import asynccontextmanager
from pydantic import BaseModel
from frontend.evelina_implementation.database import (
    user_authentication,
    get_db_connection,
)

# Add Header and Depends for validation
from typing import Optional, List  # Make sure List is imported from typing

# Import our unified database module
import frontend.evelina_implementation.database as database

# for instructor uploads. They will do into the project_uploads folder
UPLOAD_DIRECTORY = "./project_uploads"

# for student uploads
STUD_UPLOAD_DIR = "./stud_submission_uploads"

os.makedirs(UPLOAD_DIRECTORY, exist_ok=True)
os.makedirs(STUD_UPLOAD_DIR, exist_ok=True)


app = FastAPI(lifespan=lifespan)

# --- Middleware (CORS) ---
origins = ["http://localhost:3000"]
app.add_middleware(
    CORSMiddleware,
    allow_origins=origins,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# --- Configuration (Best Practice) ---
# Move constraints to the top to make them easy to change
MAX_FILE_SIZE_BYTES = 50 * 1024 * 1024  # 50 MB

# Set ALLOWED_EXTENSIONS to None to accept ALL file types.
# To re-enable validation, replace 'None' with a set of extensions.
# Example for future use:
# ALLOWED_EXTENSIONS = {
#     ".pdf", ".txt", ".docx", ".jpg", ".jpeg", ".png",
#     ".tar", ".zip", ".c", ".py", ".java", ".cpp",
#     ".cs", ".yml", ".toml", ".json"
# }
ALLOWED_EXTENSIONS = None


# Validate the login. make sure the email and password are correct
class LogInRequest(BaseModel):
    email: str
    password: str


@app.post("/api/login")
def login(request: LogInRequest):
    print(f"Login attempt for: {request.email}")

    user = user_authentication(request.email, request.password)

    if user is None:
        print("Authentication failed")
        raise HTTPException(status_code=401, detail="Invalid email or password")

    print(f"Authentication successful for: {user['email']}")
    return user


# Root endpoint
@app.get("/")
def read_root():
    return {"message": "Welcome to the Testing Facility API"}


uvicorn.run(app, host="0.0.0.0", port=8000)
