# Alpha Testing Event Itinerary

**Date:** [Date]
**Location:** [Location]
**Participants:** Admin, Instructors, Sudents (Simulated or Real)

## Objectives
1. Verify system stability under load.
2. Validate the "Device Management" workflow (CRUD, Bulk Upload, Ansible Generation).
3. Confirm Real-time Lab Overview accuracy.
4. Test Authentication and Role-based Access Control (RBAC).

## Prerequisites
- Server running (`make run`).
- Database seeded with initial users (`make clean` then `make run` implies seeding if configured, or manual seed).
- Admin credentials: `admin@test.com` / `hardtoguesspassword` (Development).
- `config.json` configured in `backend/`.

---

## Phase 1: Infrastructure & Admin Setup
**Goal:** Ensure the foundation is solid and devices can be managed.

1. **System Health Check**
   - Access `http://localhost:8000/health` -> JSON "healthy".
   - Access `http://localhost:8000/api/config` -> Verify Environment Mode.

2. **Authentication**
   - Login as **Admin**.
   - Test "Logout" functionality.
   - Login with invalid credentials (verify error message).

3. **Device Management (New Features)**
   - Navigate to **Admin Dashboard > Device Management**.
   - **Delete All Devices**: Click "Remove All Devices". Confirm dialog. Verify list is empty.
   - **Bulk Upload**:
     - Upload `inventory.csv`.
     - Verify success message.
     - **Verify Ansible**: Check backend logs or file system for `hosts` inventory generation (if accessible/logged).
   - **Manual Add**: Add a single device (e.g., "Test Laptop", MAC: `AA:BB:CC:DD:EE:FF`).
   - **Edit**: Rename "Test Laptop" to "Spare Laptop".
   - **Delete**: Delete "Spare Laptop".

4. **User Management**
   - Create a new Instructor account.
   - Create a new Student account.

---

## Phase 2: Instructor Workflow
**Goal:** Validate Class/Section management.

1. **Section Management**
   - Login as **Instructor**.
   - Create a new Section (CRN: 99999).
   - Edit Section details.

2. **Lab Layout Configuration**
   - Go to **Lab Overview**.
   - Switch to **Map View**.
   - Click **Config** (Gear icon).
   - Rearrange tables/benches.
   - **Save Layout**.
   - Refresh page to verify persistence.

---

## Phase 3: Real-time Lab Monitoring (Simulation)
**Goal:** Test the core value proposition—seeing who is online.

1. **Student Login Simulation**
   - *Requires physical devices or simulated scripts.*
   - If using `simulate_live_activity` endpoint (Dev Tool):
     - Trigger "Student Login".
     - Verify Lab Overview updates count (e.g., "1/40 Devices Online").
     - Verify the specific device card turns Green.

2. **Device Details**
   - Click on an **Online Device**.
   - Verify Modal appears with:
     - Student Name/Photo.
     - IP Address & MAC Address.
     - "Disconnect User" button.
   - Click "Disconnect User". Verify user is kicked (simulated).

3. **Offline Device**
   - Click on an **Offline Device**.
   - Verify Modal shows "Device is currently empty" or similar.

---

## Phase 4: Edge Cases & Stability
1. **Network Disconnect**: Stop the backend container (`make stop`) and verify Frontend handles the error gracefully (e.g., error toast or "Reconnecting...").
2. **Bulk Load**: Upload a CSV with 100+ devices.
3. **Invalid Data**: Try creating a device with an invalid MAC address format.

## Notes & Feedback Collection
*Record any bugs, UI glitches, or latency issues below.*

- [ ] 
- [ ] 
