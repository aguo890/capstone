# Base image
FROM python:3.11-slim

# Set working directory
WORKDIR /app

# Copy requirements first (for caching)
COPY requirements.txt .

# Install dependencies
RUN pip install --no-cache-dir -r requirements.txt

# Environment variables
ENV SQL_USER=root
ENV SQL_HOST=192.168.0.54
ENV SQL_DB=testing_facility_database

# Copy the application code
COPY main.py .
COPY database.py .
COPY schemas.py .
COPY backend_health_check.py .
COPY security.py .
COPY email_service.py .
COPY otp_service.py .
COPY redis_client.py .
# Start FastAPI
CMD ["uvicorn", "main:app", "--host", "0.0.0.0", "--reload"]
