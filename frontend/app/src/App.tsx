// frontend/app/src/App.tsx

import React from 'react';
// We no longer need to import BrowserRouter here
import { Routes, Route } from 'react-router-dom';

import './homepage.css';
import { Sidebar } from './components/Sidebar';
import { LabOverview } from './components/LabOverview';
import { FileSharingPage } from './pages/FileSharingPage';
import { StudentActivityPage } from './pages/StudentActivityPage';
import { SubmittedFilesPage } from './pages/SubmittedFilesPage';
import { StudentMainPage } from './pages/StudentMainPage';
import { StudentSubmissionPage } from './pages/StudentSubmissionPage';
import { LogInPage } from './pages/LogInPage';


function App() {
  return (
    // The <BrowserRouter> has been removed from this file
    <div className="App">
      <Sidebar /> {/* Now correctly inside the Router context provided by index.tsx */}

      <main className="main-content">
        <Routes>
          <Route path="/" element={<LabOverview />} />
          <Route path="/login" element={<LogInPage />} />
          <Route path="/file-sharing" element={<FileSharingPage />} />
          <Route path="/student-activity" element={<StudentActivityPage />} />
          <Route path="/submitted-files" element={<SubmittedFilesPage />} />
          <Route path="/student" element={<StudentMainPage />} />
          <Route path="/student-submission" element={<StudentSubmissionPage />} />
        </Routes>
      </main>
    </div>
  );
}

export default App;