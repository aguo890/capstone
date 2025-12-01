import React from 'react';
import { Outlet } from 'react-router-dom';
import { InstructorSidebar } from './InstructorSidebar';
import '../homepage.css';

export const InstructorLayout = () => {
    return (
        <div className="App">
            <InstructorSidebar />
            <main className="main-content">
                <div className="content-wrapper">
                    <Outlet />
                </div>
            </main>
        </div>
    );
};