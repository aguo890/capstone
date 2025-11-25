// frontend/app/src/components/DashboardLayout.tsx
import React from 'react';
import { Outlet } from 'react-router-dom';
import { Sidebar } from './Sidebar';
import '../homepage.css'; // This styles the .App and .main-content divs

export const DashboardLayout = () => {
    return (
        <div className="App">
            <Sidebar />
            <main className="main-content">
                <div className="content-wrapper">
                    {/* Child routes will be rendered here */}
                    <Outlet />
                </div>
            </main>
        </div>
    );
};