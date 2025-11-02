// frontend/app/src/App.tsx
import React from 'react';
import { Routes, Route } from 'react-router-dom';

// Layout and Page Imports
import { DashboardLayout } from './components/DashboardLayout';
import { LoginPage } from './pages/LoginPage';
import { LabOverview } from './pages/LabOverview';
import { FileSharingPage } from './pages/FileSharingPage';
import { StudentActivityPage } from './pages/StudentActivityPage';
import { SubmittedFilesPage } from './pages/SubmittedFilesPage';
import { LabSectionPage } from './pages/LabSectionPage';

function App() {
  return (
    <Routes>
      {/* Route for the Login Page (does not have the sidebar) */}
      <Route path="/" element={<LoginPage />} />

      {/* All other routes are nested under DashboardLayout, which includes the sidebar */}
      <Route element={<DashboardLayout />}>
        <Route path="/lab-sections" element={<LabSectionPage />} />
        <Route path="/lab-overview" element={<LabOverview />} />
        <Route path="/file-sharing" element={<FileSharingPage />} />
        <Route path="/student-activity" element={<StudentActivityPage />} />
        <Route path="/submitted-files" element={<SubmittedFilesPage />} />
      </Route>
    </Routes>
  );
}

export default App;