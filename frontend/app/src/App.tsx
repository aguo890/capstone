import React from 'react';
import { Routes, Route, Navigate } from 'react-router-dom';

// NEW: Student Components
import StudentLayout from './components/StudentLayout';
import StudentDashboard from './pages/student/StudentDashboard';
import StudentCourseView from './pages/student/StudentCourseView'; // <-- NEW IMPORT
import { ClassFilesPage } from './pages/student/ClassFilesPage';
import { StudentSubmissionPage } from './pages/student/StudentSubmissionPage';
import { ForgotPasswordPage } from './pages/ForgotPasswordPage';
import { ResetPasswordPage } from './pages/ResetPasswordPage';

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
import { SectionListPage, SectionDetailPage } from './components/admin/sections';
// frontend\app\src\components\admin\sections
function App() {
  return (
    <Routes>
      {/* PUBLIC ROUTE: Login Page */}
      <Route path="/" element={<LoginPage />} />
      <Route path="/forgot-password" element={<ForgotPasswordPage />} />
      <Route path="/reset-password" element={<ResetPasswordPage />} />

      {/* ARCHITECTURAL FIX: Redirect common mistake URL to the correct one */}
      <Route path="/admin-dashboard" element={<Navigate to="/admin/dashboard" replace />} />

      <Route
        path="/admin" // Use a parent path for grouping
        element={
          <ProtectedRoute allowedRoles={['admin']}>
            <AdminLayout />
          </ProtectedRoute>
        }
      >
        {/* The AdminLayout will render these children via an <Outlet /> */}
        <Route path="dashboard" element={<AdminDashboard />} />
        {/* The SectionListPage is now a component within AdminDashboard, so this direct route is removed. */}
        {/* <Route path="sections" element={<SectionListPage />} /> */}
        <Route path="sections/:sectionId" element={<SectionDetailPage />} />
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
        <Route path="/student-dashboard" element={<Navigate to="/student/dashboard" replace />} />

        {/* 1. Pick your Class */}
        <Route path="/student/dashboard" element={<StudentDashboard />} />

        {/* 2. View Files for the ACTIVE Class */}
        <Route path="/student/files" element={<ClassFilesPage />} />

        {/* 3. Submit Work for the ACTIVE Class */}
        <Route path="/student/submit" element={<StudentSubmissionPage />} />
      </Route>
    </Routes>
  );
}

export default App;