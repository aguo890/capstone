# Project Board: JEGA Production Readiness

>**Status**: 🔴 Alpha / Not Production Ready
>**Last Updated**: 2025-12-25

## 🚨 Critical Blockers (Must Fix for Production)

- [ ] **[Security] Disable Production DB Wipe** <!-- id: crit-1 -->
  - **Issue**: `ALLOW_PROD_WIPE` logic in `database.py` exists.
  - **Fix**: Hard-disable this in production builds or remove the code path entirely to prevent accidental data loss.

- [ ] **[Backend] Implement Database Migrations** <!-- id: crit-2 -->
  - **Issue**: Database schema is managed via raw `CREATE/DROP` SQL in `_recreate_tables`. No version control for schema changes.
  - **Fix**: Integrate **Alembic** to manage schema migrations safely.

- [ ] **[Security] Secrets Management** <!-- id: crit-3 -->
  - **Issue**: `auth.py` has a default `JWT_SECRET_KEY` ("change-in-production") which could be committed.
  - **Fix**: Enforce loading from environment variables; fail startup if missing in production.

- [ ] **[Frontend] Fix Hardcoded API URLs** <!-- id: crit-4 -->
  - **Issue**: `frontend/app/src/services/api.ts` hardcodes `http://localhost:8000/api`.
  - **Fix**: Refactor to use the configured axios instance in `axiosConfig.ts` which respects `REACT_APP_API_URL`.

- [ ] **[Data] Remove Mock Data from Live Queries** <!-- id: crit-5 -->
  - **Issue**: `get_online_students` in `database.py` returns hardcoded values for `risk_level`, `current_browsed_url`, etc.
  - **Fix**: Either implement real tracking or explicitly label these fields as "DEMO ONLY" in the API response.

## 🚧 Technical Debt (High Priority)

- [ ] **[Frontend] Consolidate API Clients** <!-- id: debt-1 -->
  - **Issue**: Some services use `axiosConfig` (good), others import `axios` directly (bad).
  - **Fix**: Standardize all API calls to use the single configured client.

- [ ] **[Backend] Unifiy Configuration Logic** <!-- id: debt-2 -->
  - **Issue**: Config logic is split between `config.py`, `.env`, and inline conditional checks (`IS_DEV`).
  - **Fix**: Centralize all config loading in `config.py` using Pydantic `BaseSettings`.

- [ ] **[Documentation] Align Docs with Code** <!-- id: doc-1 -->
  - **Issue**: `README.md` claims "Status: Alpha" but instructions and screenshots are outdated.
  - **Fix**: Update README to reflect current architectural reality (Manual SQL, etc.).

- [ ] **[Testing] Update & Modernize Test Suite** <!-- id: debt-3 -->
  - **Issue**: Test files (`backend/tests/*`) are outdated and do not match current features/schemas.
  - **Fix**: comprehensive audit of all tests; remove deprecated ones; update integration tests to match current API.

- [ ] **[Auth] Implement Sliding Session / Refresh Tokens** <!-- id: auth-1 -->
  - **Issue**: Users get logged out while active because JWTs have a hard fixed expiration and no auto-refresh.
  - **Fix**: Implement "Refresh Token" flow or "Sliding Window" expiration (issue new token on activity).

## 🔮 Future Improvements

- [ ] **[Backend] Refactor to ORM (SQLAlchemy)** <!-- id: feat-1 -->
  - *Current*: Raw SQL strings are fragile and prone to errors.
  - *Goal*: Move to full SQLAlchemy ORM usage (which is already in `requirements.txt`).

- [ ] **[Security] Role-Based Access Control (RBAC)** <!-- id: feat-2 -->
  - *Current*: Basic role checks in Auth token.
  - *Goal*: Middleware-level enforcement of permissions.

## 🚀 Scalability & Performance (New)

- [ ] **[Backend] Implement DB Connection Pooling** <!-- id: scale-1 -->
  - **Issue**: `database.py` opens a new TCP connection for *every request*. This will crash MySQL under load.
  - **Fix**: Use `mysql.connector.pooling.MySQLConnectionPool` or SQLAlchemy's built-in pool (QueuePool).

- [ ] **[Backend] Replace `print()` with Logger** <!-- id: scale-2 -->
  - **Issue**: Blocking `print()` statements are used universally for logging.
  - **Fix**: Replace with Python's `logging` module (or `structlog`) to avoid blocking the main thread/event loop.

- [ ] **[Backend] Async Database Driver** <!-- id: scale-3 -->
  - **Issue**: Synchronous MySQL driver limits concurrency even with FastAPI's threadpool.
  - **Fix**: Migrate to `asyncmy` or `aiomysql` for true non-blocking database I/O.

- [ ] **[Backend] Redis Caching Strategy** <!-- id: scale-4 -->
  - **Issue**: Redis client exists (`redis_client.py`) but is underutilized. Complex dashboard queries (e.g. `get_online_students`) run against DB every time.
  - **Fix**: Implement specific caching for high-read, low-write endpoints (e.g. Lab Layout).

- [ ] **[Database] Add Indexes for Audit Logs** <!-- id: scale-5 -->
  - **Issue**: `audit_logs` table has no indexes on `actor_gwid` or `action_type`, making filtering slow as data grows.
  - **Fix**: Add SQL indices to frequently queried columns.

## 🛠️ Lab Layout & Data Consistency (User Request)

- [ ] **[Frontend] Add Debug Mode to Lab Layout** <!-- id: lab-1 -->
  - **Issue**: Layout Viewer/Editor lack visibility into data sources and auth states, making debugging hard.
  - **Fix**: Add a toggleable "Debug Overlay" showing: `API Source`, `Current User Role`, `Raw Layout JSON`, and `Last Sync Timestamp`.

- [ ] **[Backend] Fix Lab Authorization & Source of Truth** <!-- id: lab-2 -->
  - **Issue**: `get_room_layout` is public (unsecured). `update_room_layout` checks for Instructor, but acts globally.
  - **Fix**: 
    1. Secure `get_room_layout` (require authenticated user).
    2. Ensure layout data source is consistent (DB vs in-memory).
    3. Verify TA access permissions (should they view or edit?).

- [ ] **[Frontend] Fix Hardcoded URL in Editor** <!-- id: lab-3 -->
  - **Issue**: `LabLayoutEditor.tsx` has `http://127.0.0.1:8000/api/layout/update` hardcoded.
  - **Fix**: Switch to using the global `api` client (axios instance).

## 🤖 AI Agent Friendliness (New)

- [ ] **[Backend] Standardize Naming (`role` vs `user_type`)** <!-- id: ai-1 -->
  - **Issue**: `schemas.py` and `database.py` mix `role` (DB Enum) and `user_type` (Pydantic). This confuses agents inferring context.
  - **Fix**: Standardize on `role` across the entire stack.

- [ ] **[Testing] Enable In-Memory Unit Tests** <!-- id: ai-2 -->
  - **Issue**: `conftest.py` requires a running server (Integration Tests). Agents cannot easily run "unit tests" to verify logic without booting the full stack.
  - **Fix**: Refactor `database.get_db` to support a lighter `sqlite:///:memory:` override for fast logic verification.

- [ ] **[Frontend] Component Modularization** <!-- id: ai-3 -->
  - **Issue**: `LabLayoutEditor.tsx` is ~800 lines of complex logic. Agents struggle to edit huge files without breaking context.
  - **Fix**: Extract sub-components: `TablesLayer`, `SmartGuidesLayer`, `PropertiesPanel`.

---

## Recently Implemented (Gustavo)

- [ ] **[Admin] Admin Login & Logout Hardening** <!-- id: recent-1 -->
  - **Commit**: `2fe2188`
  - **Details**: Added login restrictions and improved logout error handling with transaction rollback.

- [ ] **[Device] Inventory Synchronization** <!-- id: recent-2 -->
  - **Commits**: `ccd1ffe`, `6024834`
  - **Details**: Automatically syncs Ansible inventory after device CRUD operations (create, update, delete).

- [ ] **[Infra] Ansible & SSH Key Scanning** <!-- id: recent-3 -->
  - **Commits**: `c946efd`, `267cf9c`, `4f34a71`
  - **Details**: Decoupled scanning, added SSH keyscan playbook, and removed dependency on static `known_hosts`.

- [ ] **[API] Device Uplink & Sync Endpoints** <!-- id: recent-4 -->
  - **Commits**: `4678826`, `0648f82`, `b24b89a`
  - **Details**: Added `/api/lab/devices/sync` and updated uplink path to `/api/lab/devices/uplink`.

- [ ] **[Infra] Ansible Docker Integration** <!-- id: recent-5 -->
  - **Commit**: `e4a783e`
  - **Details**: Integrated Ansible, SSH client, and playbooks into the backend Docker container.

- [ ] **[Feature] Device Restart UI** <!-- id: recent-6 -->
  - **Commit**: `b31cbe7`
  - **Details**: Added "Restart All" button in UI with backend endpoint `/api/lab/restart_all`.

- [ ] **[Feature] Bulk Device Management** <!-- id: recent-7 -->
  - **Commits**: `3cb3bbd`, `4b6aee0`
  - **Details**: Added bulk delete functionality and integrated Ansible sync into bulk CSV import.

- [ ] **[Infra] Configuration Setup** <!-- id: recent-8 -->
  - **Commit**: `2f0d2ba`
  - **Details**: Added `app_setup.sh` for config generation and Makefile verification.

- [ ] **[UI] Device IP & Volume Fixes** <!-- id: recent-9 -->
  - **Commits**: `cc8a2ab`, `4080223`
  - **Details**: Added IP display in modals and fixed Docker volume mapping for SELinux.

## Completed
- [x] **Initial Codebase Audit** (Analyzed structure, identified critical gaps)
