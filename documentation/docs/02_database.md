# Database Schema & Data Model

**Engine:** MySQL 8.0
**Driver:** `mysql-connector-python`
**Charset:** `utf8mb4`

## Overview
The database serves as the single source of truth for three distinct domains:
1.  **User & Roster Management:** Storing static user accounts and dynamic class enrollments.
2.  **Physical Lab Topography:** Mapping logical devices (MAC addresses) to physical coordinates (X/Y) and furniture layouts.
3.  **Live Session State:** Tracking active user connections with strict exclusivity constraints (one user, one seat).

---

## 1. Entity Relationship Definitions

### Users (`users`)
The central identity table. Supports RBAC via the `role` enum.
*   **PK:** `id` (INT Auto-Increment)
*   **Unique:** `email`

| Field      | Type    | Description                                        |
| :--------- | :------ | :------------------------------------------------- |
| `role`     | ENUM    | `'student'`, `'instructor'`, `'admin'`             |
| `password` | VARCHAR | Plaintext in prototype; hash recommended for prod. |

### Sections (`sections`)
Represents a specific class instance (e.g., "CS101 - Fall 2025").
*   **PK:** `section_id`
*   **FK:** `instructor_id` -> `users.id` (Cascade Delete)

### Enrollments (`enrollments`)
The many-to-many link between Students and Sections.
*   **PK:** `enrollment_id`
*   **FK:** `user_id` -> `users.id`
*   **FK:** `section_id` -> `sections.section_id`
*   **Constraint:** Unique (`user_id`, `section_id`) logic handled in application layer.

### Devices (`devices`)
Represents the fixed hardware in the lab.
*   **PK:** `id` (INT)
*   **Unique:** `mac_address` (Hardware ID)
*   **Unique:** `name` (e.g., "LAB-01")

### Active Connections (`active_connections`)
The volatile session table. If a row exists here, the user is "Online".
*   **PK:** `id`
*   **FK:** `user_id` -> `users.id`
*   **FK:** `section_id` -> `sections.section_id`
*   **FK:** `device_id` -> `devices.mac_address`
*   **Constraint:** **Session Exclusivity.** The application ensures a User can only have one active row, and a Device can only have one active row.

### Shared Files (`shared_files`)
Unified storage for Instructor Materials and Student Submissions.
*   **PK:** `id`
*   **FK:** `user_id` -> `users.id` (Nullable)
    *   **Logic:** If `NULL`, the file is **Instructor Material** (Public to class).
    *   **Logic:** If `NOT NULL`, the file is a **Student Submission** (Private to instructor).
*   **Unique:** `stored_filename` (UUID)

---

## 2. Physical Layout & Visualization
The database stores the configuration of the drag-and-drop map editor.

### Layout Tables (`layout_tables`)
Defines the furniture (tables) in the room.
| Field              | Type | Description                                           |
| :----------------- | :--- | :---------------------------------------------------- |
| `ui_x` / `ui_y`    | INT  | CSS Grid coordinates (1-100 scale).                   |
| `width` / `height` | INT  | Pixel dimensions for the React component.             |
| `rotation`         | INT  | Orientation in degrees (0, 90, 180).                  |
| `start_device_id`  | INT  | The ID of the first computer on this table (e.g., 1). |
| `end_device_id`    | INT  | The ID of the last computer on this table (e.g., 5).  |

---

## 3. Key Query Logic & Constraints

### Strict SQL Mode Compliance
Early versions of the system failed on MySQL 8.x due to `ONLY_FULL_GROUP_BY`.
**Solution:** The query `get_online_students()` uses aggregation:
```sql
SELECT 
    u.id, 
    MAX(ac.start_time), -- Aggregated non-grouped column
    u.first_name
FROM active_connections ac
JOIN users u ON ac.user_id = u.id
GROUP BY u.id
```

### Session Exclusivity ("The Flush")
To prevent "Ghost Logins" (where a student appears in two classes at once), the `simulate_bulk_activity` function enforces a **Room Flush** before a login surge:
1.  **Delete:** Remove all `active_connections` where `section_id` != current section.
2.  **Commit:** Frees up MAC addresses immediately.
3.  **Insert:** Log in the new batch of students.

### Data Life-Cycle Management
*   **Student Submissions:** Files are linked to `users`. If a user is deleted, the file record is set to `NULL` (via `ON DELETE SET NULL`) rather than deleted, preserving the file for audit purposes.
*   **Logouts:** Logging out performs a hard `DELETE` from `active_connections` rather than a soft delete (updating a flag). This keeps the table size small and performance high during polling.

---

## 4. Seeding & Defaults
The `initialize_database()` function automatically populates the system if empty:
*   **Users:** 1 Professor (`prof@gwu.edu`), 1 TA, 26 Students.
*   **Hardware:** 40 Desktop machines (`LAB-01` to `LAB-40`).
*   **Roster:** Students are distributed into 3 sections with varying enrollment counts (20, 11, 18).