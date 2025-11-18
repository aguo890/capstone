// frontend/app/src/components/Sidebar.tsx

import React from 'react';
// CORRECTED: Import NavLink from 'react-router-dom'
import { NavLink, useNavigate } from 'react-router-dom';
import gwLogo from '../assets/gw_white.png';

import '../homepage.css';
import LogInPage from '../pages/LogInPage';

export const Sidebar = () => {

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
                {/* frontend/app/src/assets/gw_white.png */}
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
                    <NavLink to="/" className={getNavLinkClass} end>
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
                <button className="nav-link sign-out" onClick={handleSignOut}>
                    <i className="fa-solid fa-arrow-right-from-bracket"></i>
                    <span>Sign Out</span>
                </button>
            </footer>
        </div>
    );
};