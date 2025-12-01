import React from 'react';
import { Routes, Route, Navigate } from 'react-router-dom';

// NEW: Student Components
import StudentLayout from './components/StudentLayout';
import StudentDashboard from './pages/student/StudentDashboard';
import { ClassFilesPage } from './pages/student/ClassFilesPage';
import { StudentSubmissionPage } from './pages/student/StudentSubmissionPage';

// Components
import { AdminLayout } from './components/AdminLayout';
import { InstructorLayout } from './components/InstructorLayout';
import { ProtectedRoute } from './components/ProtectedRoute';

// Pages  
import { LoginPage } from './pages/LoginPage';
import { LabOverview } from './pages/LabOverview';
import { LabSectionPage } from './pages/LabSectionPage';
import { FileSharingPage } from './pages/FileSharingPage';
import { StudentActivityPage } from './pages/StudentActivityPage';
import { SubmittedFilesPage } from './pages/SubmittedFilesPage';
import { AdminDashboard } from './pages/admin/AdminDashboard';

function App() {
  return (
    <Routes>
      {/* PUBLIC ROUTE: Login Page */}
      <Route path="/" element={<LoginPage />} />

      {/* PROTECTED ROUTES: Admin ONLY */}
      <Route
        element={
          <ProtectedRoute allowedRoles={['admin']}>
            <AdminLayout />
          </ProtectedRoute>
        }
      >
        <Route path="/admin-dashboard" element={<AdminDashboard />} />
      </Route>

      {/* PROTECTED ROUTES: Instructor & Admin Dashboard */}
      <Route
        element={
          <ProtectedRoute allowedRoles={['instructor', 'admin']}>
            <InstructorLayout />
          </ProtectedRoute>
        }
      >
        {/* Shared Routes (Admins inherit Instructor access) */}
        <Route path="/course-sections" element={<LabSectionPage />} />
        <Route path="/lab-overview/:sectionId" element={<LabOverview />} />
        <Route path="/file-sharing" element={<FileSharingPage />} />
        <Route path="/student-activity" element={<StudentActivityPage />} />
        <Route path="/submitted-files" element={<SubmittedFilesPage />} />
      </Route>

      {/* PROTECTED ROUTES: Student Dashboard (The Walled Garden) */}
      <Route
        element={
          <ProtectedRoute allowedRoles={['student', 'admin']}>
            <StudentLayout />
          </ProtectedRoute>
        }
      >
        {/* Fix: Catch legacy flat URL from login and redirect to nested structure */}
        <Route path="/student-dashboard" element={<Navigate to="/student/dashboard" replace />} />

        <Route path="/student/dashboard" element={<StudentDashboard />} />

        {/* Render ClassFilesPage for file viewing */}
        <Route path="/student/files" element={<ClassFilesPage />} />

        {/* Activates the Submission Page */}
        <Route path="/student/submit" element={<StudentSubmissionPage />} />
      </Route>

      {/* Fallback Route: Redirect unknown URLs to Login */}
      <Route path="*" element={<LoginPage />} />
    </Routes>
  );
}

export default App;