# THIS IS A LEGACY VERSION, for demo purposes only, If you want to see the latest version. I can DEMO it!
# JEGA: Academic Test Facility

**Current Status:** 🟢 Alpha Build (Phase 10 Complete)

An open-source, full-stack application for creating a secure, proctored environment for academic testing. It provides instructors with a real-time dashboard to monitor student status, manage dynamic rosters, and visualize the physical lab layout.

---

### Key Features

*   **Real-Time Lab Dashboard**: Monitor student status (Online, Offline, Submitted) with a new **Spatial Room Map** mirroring the physical lab layout.
*   **Secure Authentication**: Full **RBAC** (Role-Based Access Control) and session exclusivity to prevent login sharing.
*   **Classroom Management**: Dynamic roster tools to enroll students and manage active sections.
*   **Advanced I/O**: Secure file submission for students and **Bulk Zip Streaming** (with auto-renaming) for instructors.
*   **Reporting**: Export student data and submission logs via CSV.

### Tech Stack

*   **Frontend**: React (TypeScript), CSS, Axios
*   **Backend**: FastAPI (Python)
*   **Database**: MySQL
*   **Infrastructure**: Docker, Docker Compose

---

### Application Screenshots

![Lab Overview Dashboard](documentation/assets/laboverview.png)
_Main dashboard showing the real-time status of student stations._

![Student Activity Monitoring](documentation/assets/studentactivity.png)
_Real-time data view of student laptops._

![Submitted Files View](documentation/assets/submittedfiles.png)
_Submission review page with bulk download capabilities._

---

## Quick Start

### Option A: Docker (Recommended)

The easiest way to run the application. Ensure **Docker** and **Make** are installed.

1.  **Build the project:**
    ```bash
    make build
    ```
2.  **Run the application:**
    ```bash
    make run
    ```
    *   **Frontend:** `http://localhost:3000`
    *   **Backend:** `http://localhost:8000`

3.  **Stop the application:**
    ```bash
    make stop
    ```

### Option B: Local Installation

**1. Backend Setup**
```bash
cd backend
pip install -r requirements.txt
cp .env.example .env
# Edit .env with your MySQL credentials
uvicorn main:app --reload
```

**2. Frontend Setup**
```bash
cd frontend/app
npm install
npm start
```

---

## Usage

1.  Navigate to **http://localhost:3000/**.
2.  Log in with default proctor credentials:
    *   **Email**: `prof@gwu.edu`
    *   **Password**: *(Pre-filled)*
3.  Complete the **2FA** screen by entering **123456** to access the dashboard. The 2FA is functional, but requires real emails to be inserted into the database.

---

## Sprint Goals Jan - May

### Jan

- Gustavo: Focus on improving the installation and setup process for student devices. Develop scripts for post-imaging. Help develop testing event.
- Aaron: Finish Modularizing the backend, make sure everything is working properly with authentication aswell as finish integrating with LDAP. Make Layout tables persistent and section based. 
- Joe: Work on connecting the algorithm to the frontend with real-time inputs. Make minor polishes and adjustments to algorithm as needed. Begin shifting focus towards improving our architecture's security and creating test cases.
- Evelina: Create a well defined testing plan. Start working on Ansible.
- Begin review of current status and implementation of refinements for testing event.

### Feb

- Gustavo: Refine testing event planning. Continue to make improvements to code in preperation for testing event.
- Aaron:Add requested QOL features such as the strict file types and names. Aswell as start using ORMs like SQLAlchemy to abstract the mysql.
- Joe: Improve testing environment security. Help others with backend as necessary.
- Evelina: Conduct the test event and make improvemnets. Continue working on Ansible
- Team: Prepare for and execute testing event.

### Mar

- Gustavo: Review results from testing event and make improvements.
- Aaron: Implement Orval and FastAPI to maintain consistent backend to frontend types.
- Joe: Thoroughly pen-test the software and patch any found vulnerabilities. Make polishes.
- Evelina: Final touches. Improvements and bug fixes, more testing.
- Team: Make final changes to codebase (for final demo).

### Apr

- Gustavo: Prepare final demo material and begin preperation for implementing the product into the testing facility.
- Aaron: Switch to DB connection pooling and load test the server.
- Joe: Do final testing to ensure no new vulnerabilities were created.
- Evelina: Finish final presentsation and demos. Prepare for Showcase.
- Team: Stabilize codebase and prepare for full scale implementation.

### May

- Gustavo: Wrap up class requirements and complete installation into the testing facility.
- Aaron: Update the documentation and upgrade the maintainiltiy to make it open source.
- Joe: Finalize everything.
- Evelina: Finilize everything.
- Team: Finished.

  
### License

This project is licensed under the **MIT License**.
