# Frontend Architecture

**Framework:** React 18 (TypeScript)
**Build Tool:** Create React App (CRA)
**Routing:** React Router v6
**State Management:** React Context API + LocalStorage
**HTTP Client:** Axios

## 1. Directory Structure & Organization
The application uses a **Feature-Based** architecture inside the `pages/` directory, while keeping shared logic centralized.

```text
src/
├── assets/                 # Static images, fonts, and global logos
├── components/             # Reusable UI widgets and Layout Wrappers
│   ├── DashboardLayout.tsx # Layout for Instructors (Sidebar + Content)
│   ├── StudentLayout.tsx   # Layout for Students (Distinct Sidebar)
│   ├── ProtectedRoute.tsx  # Higher-Order Component for RBAC Security
│   └── ...                 # Modals, Cards, and Atomic Components
├── context/                # Global State Containers
│   └── AuthContext.tsx     # Authentication Logic & Session Persistence
├── pages/                  # View Controllers (One file per Route)
│   ├── student/            # Dedicated subdirectory for Student Portal views
│   ├── LabOverview.tsx     # Complex View: Map & Monitor Logic
│   └── ...
└── App.tsx                 # Main Router & Application Entry Point
```

---

## 2. Authentication & State Management
The application uses a centralized `AuthContext` to manage the user's session lifecycle. This ensures that all components have immediate access to the current user's Identity and Role.

### The Auth Loop
1.  **Login (`LoginPage.tsx`):** Captures credentials and calls `login()`.
2.  **API Validation:** `AuthContext` posts to `/api/login`.
3.  **Token Persistence:**
    *   On success, the user object is saved to `localStorage` (key: `jega_user`).
    *   This allows the session to survive page reloads (Data Persistence).
4.  **Role-Based Redirects:**
    *   **Instructors** are routed to `/course-sections` (Class Management).
    *   **Students** are routed to `/student/dashboard`.

### Code Reference: `AuthContext.tsx`
```typescript
// Initial Session Recovery
useEffect(() => {
    const storedUser = localStorage.getItem('jega_user');
    if (storedUser) {
        setUser(JSON.parse(storedUser));
    }
    setIsLoading(false);
}, []);
```

---

## 3. Routing & Security Architecture
The application employs a **"Walled Garden"** strategy using Nested Routes and Layout Wrappers.

### Public Routes
*   `/` (Login Page) - The only page accessible without a valid session.

### Protected Routes (RBAC)
The `ProtectedRoute.tsx` component wraps sensitive routes. It performs two checks:
1.  **Authentication:** Is `user` non-null?
2.  **Authorization:** Does `user.user_type` match the `allowedRoles` prop?

If either check fails, the user is redirected to the Login page.

```tsx
// Example from App.tsx: Instructor Routes
<Route element={
    <ProtectedRoute allowedRoles={['instructor', 'admin']}>
        <DashboardLayout />
    </ProtectedRoute>
}>
    <Route path="/lab-overview/:sectionId" element={<LabOverview />} />
    ...
</Route>
```

---

## 4. UI Layout Strategy
To handle the distinct workflows of Instructors (Administrative) versus Students (Consumer), the app uses two separate Layout components.

### 4.1 Instructor Layout (`DashboardLayout`)
*   **Sidebar:** Contains "Course Sections", "Lab Overview", and Administrative tools.
*   **Context Awareness:** The Sidebar listens to `localStorage` events to display which "Class Section" is currently active (e.g., "Intro to CS").

### 4.2 Student Layout (`StudentLayout`)
*   **Sidebar:** Simplified menu ("Dashboard", "Files", "Submit").
*   **Isolation:** Uses `StudentSidebar.tsx` to prevent students from accidentally seeing administrative links, even if they tried to force-browse.

### 4.3 Collapsible Navigation
Both sidebars implement a responsive state (`isCollapsed`).
*   **State:** Local `useState` hook.
*   **Visuals:** CSS classes toggle between full width (250px) and icon-only mode (60px) to maximize screen real estate for the Map Editor.

---

## 5. Key UX Patterns
*   **Auto-Redirect:** If a user accesses `/` but is already logged in (found in LocalStorage), they are automatically forwarded to their dashboard.
*   **Deep Linking:** The "Lab Overview" link in the sidebar is dynamic; it remembers the last active `sectionId` to prevent users from landing on an empty map.
*   **Storage Events:** The Sidebar listens for the `storage` event window-wide. This ensures that if an instructor changes the active class in one tab, the sidebar updates instantly in other tabs without a reload.