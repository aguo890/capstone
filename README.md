# Academic Test Facility

An open-source, full-stack application for creating a secure, proctored environment for academic testing. It provides instructors with a real-time dashboard to monitor student status, view file submissions, and manage a shared file space for test materials in a controlled lab setting.

---

### Key Features

*   **Real-Time Lab Dashboard**: An overview of all student stations, showing their current status (Online, Offline, Submitted).
*   **Secure File Submission**: A secure portal for students to submit their work and for proctors to review it.
*   **Proctor-Controlled File Sharing**: A dedicated, secure file directory managed by the proctor for distributing test-related materials.
*   **JWT-Authenticated Proctor Access**: Secure, token-based login system to ensure only authorized instructors can access the dashboard.
*   **Centralized Submission Viewing**: A HubSpot-style dashboard that aggregates all student submissions for easy review and management.

### Application Screenshots

![Lab Overview Dashboard](documentation/assets/laboverview.png)
_A view of the main dashboard showing the real-time status of student stations._

![Student Activity Monitoring](documentation/assets/studentactivity.png)
_A view of the student screens showing the real-time data of student laptops._

![Submitted Files View](documentation/assets/submittedfiles.png)
_A view of the submitted files page where proctors can review submissions._

---

### Tech Stack

*   **Frontend**: React (TypeScript), React Router, Axios
*   **Backend**: FastAPI (Python)
*   **Database**: MySQL
*   **Authentication**: JWT (JSON Web Tokens)
*   **Containerization**: Docker, Docker Compose

---

## Getting Started

This guide provides two methods for running the application. Choose the one that best fits your environment.

*   **[Option A: Dockerized Setup (Recommended)](#option-a-dockerized-setup-recommended)**: Use Docker to run the application in a containerized environment. This is the simplest and most reliable method, especially for a shared server.
*   **[Option B: Local Installation (Manual)](#option-b-local-installation-manual)**: Install and run the frontend and backend services directly on your local machine.

---

### Option A: Dockerized Setup (Recommended)

This method uses Docker Compose and the provided `Makefile` to build and manage the application containers. It's ideal for a standardized development environment.

#### Prerequisites

*   Docker and Docker Compose installed.

#### Initial Setup & Usage

1.  **Clone the Repository**:
    Make sure you are in the root directory of the project where the `docker-compose.yml` and `Makefile` files are located.

2.  **Verify No Other Instances Are Running (Shared Server Note)**:
    On a shared server, your actions can affect other users. Before proceeding, run `docker ps` and ensure no other project containers are running to avoid port conflicts. You should see an empty list:
    ```sh
    CONTAINER ID   IMAGE     COMMAND   CREATED   STATUS    PORTS     NAMES
    ```
    If you see other containers for this project already running, the application is likely already active and you can connect directly.

3.  **Build the Docker Images**:
    If this is your first time setting up the environment, build the Docker images using the Makefile. This only needs to be done once or when dependencies change.
    ```bash
    make build
    ```

4.  **Run the Application**:
    To start the backend and frontend containers in detached mode, run:
    ```bash
    make run
    ```
    You should see output confirming that the network and containers were created and started successfully:
    ```
    ✔ Network USERNAME_default                     Created
    ✔ Container USERNAME-fastapi-backend           Started
    ✔ Container USERNAME-react-frontend            Started
    ```
    The services are now up and running! The frontend is accessible at `http://localhost:3000` and the backend at `http://localhost:8000`.

5.  **Stopping the Application**:
    To stop and remove the running containers, use:
    ```bash
    make stop
    ```
<!-- 
#### Connecting from a Remote Machine (Port Forwarding)

If you are running the Docker containers on a remote server but want to access the application from your local machine's browser, you will need to forward the necessary ports.

**Using VSCode's SSH Configuration:**
1.  Open your VSCode SSH configuration file (e.g., by navigating to `Configure SSH Hosts...`).
2.  Add `LocalForward` directives to your server host entry, replacing `<YOUR-USERNAME>`:
    ```
    Host Gateway
        HostName 161.253.73.112
        User <YOUR-USERNAME>
        LocalForward 3000 localhost:3000
        LocalForward 8000 localhost:8000
    ```
3.  Save the file and reconnect to the server via SSH.

**Using a Terminal Command:**
If you connect to the server via a terminal, use the `-L` flag in your SSH command to forward ports:
```bash
ssh -L 3000:localhost:3000 -L 8000:localhost:8000 <USERNAME>@161.253.73.112
``` -->

---

### Option B: Local Installation (Manual)

Follow these instructions to run the frontend and backend services directly on your local machine.

#### Prerequisites

*   Node.js (v16 or higher)
*   Python (v3.9 or higher)
*   MySQL Server (v8.0 or higher)

#### 1. Backend Setup

First, set up and run the FastAPI server.

```bash
# Navigate to the backend directory
cd backend

# Install Python dependencies
pip install -r requirements.txt

# Create the environment file from the example
# You will need to fill in your database credentials and a secret key.
cp .env.example .env
```

**After creating it, edit the `backend/.env` file with your details:**
```env
SQL_HOST=your_database_host
SQL_USER=your_database_username
SQL_PASS=your_database_password
SQL_DB=your_database_name
SECRET_KEY=a-very-strong-and-secret-key
```

Finally, run the backend server with hot-reloading:
```bash
# Start the Uvicorn server
# Doesn't work, I have been just running fastapi dev main.py when I am in the backend folder
# uvicorn main:app --reload
#backend/
fastapi dev main.py
```
The API will be available at `http://localhost:8000`.

#### 2. Frontend Setup

In a separate terminal, set up and run the React client.

```bash
# Navigate to the frontend directory
cd frontend/app

# Install Node.js dependencies
npm install

# Start the React development server
npm start
```The application frontend will be available at **http://localhost:3000**.

---

## Usage

Once the application is running (using either the Docker or local setup), you can access the proctor dashboard.

# 1.  Navigate to **http://localhost:3000/login** in your web browser.
1.  Navigate to **http://localhost:3000/** in your web browser.
# 2.  Log in with the default proctor credentials:
#     *   **Email**: `proctor@test.com`
#     *   **Password**: `password`
2.  Login has not been implemented yet, right now it is directly in the instructor side.
3.  Upon successful login, you will be redirected to the main lab dashboard where you can monitor student activity and manage files.

---

### Contributing

Pull requests are welcome. For major changes, please open an issue first to discuss what you would like to change. Please make sure to update tests as appropriate.

---

### License

This project is licensed under the **MIT License**.