// frontend/app/src/App.tsx

import React from 'react';
import { Routes, Route } from 'react-router-dom';

import './homepage.css';
import { Sidebar } from './components/Sidebar';
import { StudentSidebar } from './components/StudentSidebar';
import { LabOverview } from './components/LabOverview';
import { FileSharingPage } from './pages/FileSharingPage';
import { StudentActivityPage } from './pages/StudentActivityPage';
import { SubmittedFilesPage } from './pages/SubmittedFilesPage';
import { StudentMainPage } from './pages/StudentMainPage';
import { StudentSubmissionPage } from './pages/StudentSubmissionPage';
import { LogInPage } from './pages/LogInPage';


function App() {
  // get the user type for proper log in
  const userString = localStorage.getItem('user');
  const user = userString ? JSON.parse(userString) : null;
  const userType = user?.user_type;

  return (
    <Routes>
      {/* Login route - no sidebar */}
      <Route path="/login" element={<LogInPage />} />
      
      {/* All other routes */}
      <Route path="/*" element={
        <div className="App">
          {/* check the user type  */}
          {userType === 'student' ? <StudentSidebar /> : <Sidebar />}
          <main className="main-content">
            <Routes>
              <Route path="/" element={<LabOverview />} />
              <Route path="/file-sharing" element={<FileSharingPage />} />
              <Route path="/student-activity" element={<StudentActivityPage />} />
              <Route path="/submitted-files" element={<SubmittedFilesPage />} />
              <Route path="/student" element={<StudentMainPage />} />
              <Route path="/student-submission" element={<StudentSubmissionPage />} />
            </Routes>
          </main>
        </div>
      } />
    </Routes>
  );
}

export default App;