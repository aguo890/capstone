# Base image
FROM python:3.11-slim

# Set working directory
WORKDIR /app

# Copy requirements first (for caching)
COPY requirements.txt .

# Environment variables (better to override with docker-compose or run -e)
ENV SQL_USER=root
ENV SQL_HOST=192.168.0.54
ENV SQL_DB=testing_facility_database

# Install dependencies
RUN pip install --no-cache-dir -r requirements.txt

# Copy rest of the code
COPY main.py .
COPY database.py .
COPY schemas.py . 
COPY backend_health_check.py .
COPY requirements.txt .

# Default command
CMD ["python3", "main.py"]
