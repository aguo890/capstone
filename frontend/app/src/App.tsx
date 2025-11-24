import React from 'react';
import { Routes, Route } from 'react-router-dom';

// NEW: Student Components
import StudentLayout from './components/StudentLayout';
import StudentDashboard from './pages/student/StudentDashboard';

// Components
import { DashboardLayout } from './components/DashboardLayout';
import { ProtectedRoute } from './components/ProtectedRoute';

// Pages
import { LoginPage } from './pages/LoginPage';
import { LabOverview } from './pages/LabOverview';
import { LabSectionPage } from './pages/LabSectionPage';
import { FileSharingPage } from './pages/FileSharingPage';
import { StudentActivityPage } from './pages/StudentActivityPage';
import { SubmittedFilesPage } from './pages/SubmittedFilesPage';

function App() {
  return (
    <Routes>
      {/* PUBLIC ROUTE: Login Page */}
      <Route path="/" element={<LoginPage />} />

      {/* PROTECTED ROUTES: Instructor Dashboard */}
      {/* 
          1. We wrap the DashboardLayout inside ProtectedRoute.
          2. We define specific allowedRoles (instructor, admin).
          3. If the check passes, ProtectedRoute renders DashboardLayout, which renders the child routes.
      */}
      <Route
        element={
          <ProtectedRoute allowedRoles={['instructor', 'admin']}>
            <DashboardLayout />
          </ProtectedRoute>
        }
      >
        <Route path="/course-sections" element={<LabSectionPage />} />
        <Route path="/lab-overview/:sectionId" element={<LabOverview />} />
        <Route path="/file-sharing" element={<FileSharingPage />} />
        <Route path="/student-activity" element={<StudentActivityPage />} />
        <Route path="/submitted-files" element={<SubmittedFilesPage />} />
      </Route>

      {/* PROTECTED ROUTES: Student Dashboard (The Walled Garden) */}
      <Route
        element={
          <ProtectedRoute allowedRoles={['student']}>
            <StudentLayout />
          </ProtectedRoute>
        }
      >
        <Route path="/student/dashboard" element={<StudentDashboard />} />

        {/* Placeholders so sidebar buttons don't crash the app yet */}
        <Route path="/student/files" element={<StudentDashboard />} />
        <Route path="/student/submit" element={<StudentDashboard />} />
      </Route>{/* PROTECTED ROUTES: Student Dashboard (The Walled Garden) */}
      <Route
        element={
          <ProtectedRoute allowedRoles={['student']}>
            <StudentLayout />
          </ProtectedRoute>
        }
      >
        {/* FIX: Aligned path with AuthContext redirect string */}
        <Route path="/student-dashboard" element={<StudentDashboard />} />

        {/* Placeholders */}
        <Route path="/student-files" element={<StudentDashboard />} />
        <Route path="/student-submit" element={<StudentDashboard />} />
      </Route>

      {/* Fallback Route: Redirect unknown URLs to Login */}
      <Route path="*" element={<LoginPage />} />
    </Routes>
  );
}

export default App;