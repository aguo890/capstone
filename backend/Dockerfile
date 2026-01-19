FROM python:3.11-slim

# Install system dependencies required for python-ldap + TLS
RUN apt-get update && \
    apt-get install -y --no-install-recommends \
    gcc \
    libldap2-dev \
    libsasl2-dev \
    libssl-dev \
    openssl \
    ca-certificates \
    slapd \
    ansible \
    openssh-client \
    ldap-utils && \
    rm -rf /var/lib/apt/lists/*

WORKDIR /app

# Add LDAP CA certificate
COPY ./server.crt /usr/local/share/ca-certificates/ldap_ca.crt

# Register CA certificate for LDAPS trust
RUN update-ca-certificates

# Install python dependencies (includes python-ldap)
COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

# Environment variables
ENV SQL_USER=root
ENV SQL_HOST=192.168.0.54
ENV SQL_DB=testing_facility_database

# Copy application code
COPY . .

# Create SSH directory for Ansible
RUN mkdir -p /root/.ssh && chmod 700 /root/.ssh


# Run FastAPI
CMD ["python", "-m", "uvicorn", "app.main:app", "--host", "0.0.0.0", "--reload"]

