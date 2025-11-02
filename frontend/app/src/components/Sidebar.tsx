import React from 'react';
// Import NavLink and the useNavigate hook
import { NavLink, useNavigate } from 'react-router-dom';
import gwLogo from '../assets/gw_white.png';

import '../homepage.css';

export const Sidebar = () => {
    const navigate = useNavigate();

    // Helper function to dynamically set class names
    const getNavLinkClass = ({ isActive }: { isActive: boolean }) => {
        return isActive ? 'nav-link active' : 'nav-link';
    };

    // Function to handle the sign-out action
    const handleSignOut = () => {
        // Here you would clear user session/tokens.
        // For the mockup, we just redirect to the login page.
        navigate('/');
    };

    return (
        <div className="sidebar">
            <header className="sidebar-header">
                <img
                    src={gwLogo}
                    alt="George Washington University Logo"
                    className="sidebar-logo"
                />
                <h3>Instructor</h3>
            </header>
            <div className="user-info">
                <span>Instructor: Dr. Smith</span>
            </div>

            <ul className="nav-links">
                <li>
                    <NavLink to="/lab-sections" className={getNavLinkClass}>
                        <i className="fa-solid fa-chalkboard-user"></i>
                        <span>Course Sections</span>
                    </NavLink>
                </li>
                <li>
                    <NavLink to="/lab-overview" className={getNavLinkClass} end>
                        <i className="fa-solid fa-table-list"></i>
                        <span>Lab Overview</span>
                    </NavLink>
                </li>
                <li>
                    <NavLink to="/file-sharing" className={getNavLinkClass}>
                        <i className="fa-solid fa-share-nodes"></i>
                        <span>File Sharing</span>
                    </NavLink>
                </li>
                <li>
                    <NavLink to="/student-activity" className={getNavLinkClass}>
                        <i className="fa-solid fa-chart-line"></i>
                        <span>Student Activity</span>
                    </NavLink>
                </li>
                <li>
                    <NavLink to="/submitted-files" className={getNavLinkClass}>
                        <i className="fa-solid fa-inbox"></i>
                        <span>Submitted Files</span>
                    </NavLink>
                </li>
            </ul>

            <footer className="sidebar-footer">
                {/* The link is now a button with an onClick handler */}
                <button onClick={handleSignOut} className="nav-link sign-out">
                    <i className="fa-solid fa-arrow-right-from-bracket"></i>
                    <span>Sign Out</span>
                </button>
            </footer>
        </div>
    );
};