// frontend/app/src/components/StudentSidebar.tsx

import React from 'react';
import { NavLink, useNavigate } from 'react-router-dom';

import '../homepage.css';

export const StudentSidebar = () => {

    // Helper function to dynamically set class names
    const getNavLinkClass = ({ isActive }: { isActive: boolean }) => {
        return isActive ? 'nav-link active' : 'nav-link';
    };

    const navigate = useNavigate();
     const handleSignOut = () => {
        localStorage.removeItem('user');
        navigate('/login');
        window.location.reload();
    };

    return (
        <div className="sidebar">
            <header className="sidebar-header">
                <h3>Testing Facility</h3>
            </header>
            <div className="user-info">
                <span>Student: Bobby</span>
            </div>

            <ul className="nav-links">
                <li>
                    <NavLink to="/student" className={getNavLinkClass}>
                        <i className="fa-solid fa-inbox"></i>
                        <span>Student Assigment</span>
                    </NavLink>
                </li>
                <li>
                    <NavLink to="/student-submission" className={getNavLinkClass}>
                        <i className="fa-solid fa-inbox"></i>
                        <span>Student File Submission</span>
                    </NavLink>
                </li>
            </ul>

            <footer className="sidebar-footer">
                <button className="nav-link sign-out" onClick={handleSignOut}>
                    <i className="fa-solid fa-arrow-right-from-bracket"></i>
                    <span>Sign Out</span>
                </button>
            </footer>
        </div>
    );
};