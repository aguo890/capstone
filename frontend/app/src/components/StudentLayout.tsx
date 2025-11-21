import React from 'react';
import { Outlet } from 'react-router-dom';
import { StudentSidebar } from './StudentSidebar';
import '../homepage.css';

const StudentLayout = () => {
    return (
        <div className="App">
            {/* We insert the specific Student version of the sidebar here */}
            <StudentSidebar />
            <main className="main-content">
                <Outlet />
            </main>
        </div>
    );
};

export default StudentLayout;