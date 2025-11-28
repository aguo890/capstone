# System Architecture & DevOps

**Infrastructure:** Docker & Docker Compose
**Orchestration:** GNU Make
**Isolation Level:** User-Namespaced Containers

## 1. High-Level Architecture
The application runs as a decoupled micro-service pair (Frontend and Backend) orchestrated via Docker Compose. While they run in separate containers, they share a virtual network to facilitate communication, while the database (MySQL) is accessed as an external or host-level resource.

```mermaid
graph LR
    User[Web Browser] -- Port 3000 --> FE[React Container]
    FE -- Axios (HTTP) --> BE[FastAPI Container]
    BE -- TCP/3306 --> DB[(MySQL Database)]
```

---

## 2. Containerization Strategy

### Frontend Container (`frontend`)
*   **Base Image:** Node.js (via `Dockerfile`).
*   **Runtime:** Runs the React Development Server (`npm start`).
*   **Dev Experience (Hot Reloading):**
    *   **Volume Mapping:** The local `./frontend` directory is mounted to `/app` inside the container. This ensures that changes made in the IDE are immediately reflected in the running container without rebuilding.
    *   **Polling:** `CHOKIDAR_USEPOLLING=true` is set to force the file watcher to use polling. This is a critical configuration for ensuring hot-reloading works reliably across different operating systems (Windows/WSL2) or networked file systems.

### Backend Container (`backend`)
*   **Base Image:** Python 3.9+ (via `Dockerfile`).
*   **Runtime:** Uvicorn ASGI Server.
*   **Configuration:** Inject sensitive credentials (like `SQL_PASS`) via environment variables at runtime, adhering to the "12-Factor App" methodology for config separation.

---

## 3. Network Isolation & Shared Server Protocol
A unique constraint of this architecture is the ability to run multiple instances of the application on a single shared server (e.g., a university capstone server) without port or name collisions.

### Dynamic Namespace (`-p ${USER}`)
The `Makefile` uses the `-p ${USER}` flag during build and run commands.
*   **Standard Docker:** Running `docker-compose up` usually creates a project named after the directory (e.g., `jega_default`). If two developers try this, they collide.
*   **JEGA Architecture:** The system uses the shell's active username to prefix resources.
    *   **Network Name:** `username_default`
    *   **Container Name:** `username-fastapi-backend`
*   **Benefit:** Developer A can run their stack while Developer B runs a completely separate stack on the same machine simultaneously.

### Dynamic Port Mapping
To further support shared environments, the `docker-compose.yml` accepts environment variables for port overrides:
*   `${EXT_PORT_FRONT:-3000}`: Defaults to 3000, but can be overridden (e.g., to 3001) if 3000 is in use.
*   `${EXT_PORT_BACK:-8000}`: Defaults to 8000.

---

## 4. Build Automation (Makefile)
The `Makefile` abstracts the verbose Docker commands into simple verbs.

| Command      | Action         | Technical Logic                                                                             |
| :----------- | :------------- | :------------------------------------------------------------------------------------------ |
| `make build` | Build Images   | Compiles the Dockerfiles. Uses the `${USER}` project namespace.                             |
| `make run`   | Start Services | Runs `docker-compose up -d`. Starts containers in detached mode (background).               |
| `make stop`  | Teardown       | Runs `docker-compose down`. Stops and removes containers/networks for *this specific user*. |
| `make all`   | Full Cycle     | Executes a clean Build -> Run sequence.                                                     |

## 5. Deployment Prerequisites
To deploy this architecture, the host machine requires:
1.  **Docker Engine** & **Docker Compose**.
2.  **Make** (Standard on Linux/macOS, requires installation on Windows).
3.  **Environment Variables:** A `.env` file containing:
    *   `CON_SQL_PASS`: The database password.
    *   *(Optional)* `EXT_PORT_FRONT` / `EXT_PORT_BACK` for custom port binding.