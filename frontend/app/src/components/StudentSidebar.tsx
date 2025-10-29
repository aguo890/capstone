// frontend/app/src/components/Sidebar.tsx

import React from 'react';
// CORRECTED: Import NavLink from 'react-router-dom'
import { NavLink } from 'react-router-dom';

import '../homepage.css';

export const Sidebar = () => {

    // Helper function to dynamically set class names
    const getNavLinkClass = ({ isActive }: { isActive: boolean }) => {
        return isActive ? 'nav-link active' : 'nav-link';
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
                <a href="#" className="nav-link sign-out">
                    <i className="fa-solid fa-arrow-right-from-bracket"></i>
                    <span>Sign Out</span>
                </a>
            </footer>
        </div>
    );
};