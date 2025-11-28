# Backend API Reference

**Service:** JEGA Academic Test Facility API
**Version:** 1.0.0
**Framework:** FastAPI (Python 3.9+)
**Base URL:** `http://localhost:8000`

## Overview
The JEGA Backend acts as the central orchestrator for the testing facility. It handles three primary domains:
1.  **Session Management:** Authentication and Role-Based Access Control (RBAC).
2.  **File Operations:** Secure upload/download pipelines for both Instructors (Course Materials) and Students (Submissions), including bulk archive generation.
3.  **Real-Time Telemetry:** Aggregating data from student stations and physical lab layout visualization.

---

## 1. Authentication & Users
The system uses a custom authentication flow backed by the MySQL database.

### Login
Validates credentials and initializes the session state.
*   **Endpoint:** `POST /api/login`
*   **Why it exists:** Authenticates the user and returns their role (`user_type`) which the frontend uses to determine whether to render the `InstructorDashboard` or `StudentPortal`.
*   **Request Body:** `LogInRequest` (JSON)
    ```json
    {
      "email": "prof@gwu.edu",
      "password": "secret_password"
    }
    ```
*   **Response:** JSON User Object (includes `id`, `user_type`, `first_name`, `last_name`).

---

## 2. File System & I/O
The file system implements **Atomic Transaction Logic**. If a file upload fails midway, or if the database metadata insertion fails, the system automatically rolls back changes (deletes partial files) to prevent "Orphaned Files" on the server disk.

### Instructor Material Upload
Allows instructors to distribute test materials.
*   **Endpoint:** `POST /api/upload`
*   **Type:** `multipart/form-data`
*   **Constraints:**
    *   Max Total Size: 50MB
    *   Requires `Content-Length` header for pre-validation.
*   **Parameters:** `files` (List of binary objects).

### Student Submission Upload
Allows students to submit assignments securely.
*   **Endpoint:** `POST /api/upload/student`
*   **Type:** `multipart/form-data`
*   **Logic:** Files are renamed to a UUID on disk to prevent overwriting, but linked to the student's User ID in the database.
*   **Parameters:**
    *   `files`: List of binary objects.
    *   `email`: string (Used to look up User ID).

### Unified Smart Download
A "Smart Route" that abstracts the underlying directory structure from the frontend.
*   **Endpoint:** `GET /api/download/{filename}`
*   **Logic:** The server checks the **Instructor Directory** first. If the file is not found, it checks the **Student Submission Directory**.
*   **Returns:** `FileResponse` (Binary stream).

### Bulk Submission Download (Zip Stream)
Generates a downloadable ZIP archive of selected student submissions on the fly.
*   **Endpoint:** `POST /api/files/zip`
*   **Request Body:** `ZipFileRequest`
    ```json
    {
      "filenames": ["uuid-1.pdf", "uuid-2.pdf"]
    }
    ```
*   **Key Feature:** **Automatic Renaming**. Inside the ZIP, files are renamed from their UUID system names to `FirstName_LastName_OriginalName.ext` to facilitate easier grading for the instructor.

---

## 3. Lab Monitoring & Layout
These endpoints power the real-time dashboard and the physical map visualization.

### Get Room Layout
Retrieves the coordinate data for the physical map editor.
*   **Endpoint:** `GET /api/layout`
*   **Response:** JSON object containing table dimensions, rotation, and grid coordinates (`ui_x`, `ui_y`).

### Update Room Layout
Manager endpoint to save changes made in the Drag-and-Drop Map Editor.
*   **Endpoint:** `POST /api/layout/update`
*   **Request Body:** List of `LayoutTableUpdate` objects.

### Live Student Activity
Fetches the status of currently connected workstations.
*   **Endpoint:** `GET /api/activity/students`
*   **Filter:** Returns only students with `is_online = true`.
*   **Use Case:** Polled by the "Student Activity" view to show live CPU/Network risk levels.

### Device Uplink (Agent)
The endpoint that the client-side Python agents hit to report their status.
*   **Endpoint:** `POST /device_uplink`
*   **Request Body:** `DeviceUplinkRequest`
    ```json
    {
      "mac_address": "AA:BB:CC:DD:EE:FF",
      "ip_address": "192.168.1.50",
      "student_gwid": "G12345678",
      "device": "MacBook Pro",
      "login_time": "2025-11-26T14:32:00"
    }
    ```

---

## 4. Simulation & Testing
These endpoints are used to demonstrate system capabilities without needing 40 physical laptops.

### Bulk Simulation
Simulates mass student movement (Logins/Logouts).
*   **Endpoint:** `POST /api/simulate/bulk`
*   **Parameters:**
    *   `action`: `login_surge` | `logout_surge` | `clear_all` | `random`
    *   `count`: Integer (Number of students to simulate)
    *   `section_id`: Integer
*   **Logic:** Enforces **Session Exclusivity**. A "Login Surge" will physically evict previous connections from the database to ensure accurate seat counts.

---

## 5. Data Models (Schemas)

### `LayoutTableUpdate`
Used for mapping physical furniture to the UI.
| Field              | Type      | Description                           |
| :----------------- | :-------- | :------------------------------------ |
| `id`               | int (opt) | Database Primary Key                  |
| `label`            | string    | Table Name (e.g., "Row A")            |
| `ui_x` / `ui_y`    | int       | CSS Grid Coordinates                  |
| `width` / `height` | int       | Pixel dimensions for rendering        |
| `rotation`         | int       | Degrees of rotation (0, 90, 180, 270) |

### `Section`
Represents a class roster.
| Field           | Type   | Description                         |
| :-------------- | :----- | :---------------------------------- |
| `section_id`    | int    | Unique ID                           |
| `course_name`   | string | e.g., "Intro to CS"                 |
| `student_count` | int    | **Live** count of enrolled students |