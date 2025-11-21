import React from 'react';
import { NavLink, useNavigate } from 'react-router-dom';
import gwLogo from '../assets/gw_white.png';
import '../homepage.css';

export const StudentSidebar = () => {
    const navigate = useNavigate();

    // Logic to handle logout
    const handleSignOut = () => {
        localStorage.clear();
        sessionStorage.clear();
        navigate('/');
    };

    const getNavLinkClass = ({ isActive }: { isActive: boolean }) =>
        isActive ? 'nav-link active' : 'nav-link';

    return (
        <div className="sidebar">
            {/* Header */}
            <header className="sidebar-header">
                <img src={gwLogo} alt="GWU Logo" className="sidebar-logo" />
                <h3>Student</h3>
            </header>

            {/* User Info Block */}
            <div className="user-info">
                <span>Welcome, Student</span>
                <div className="context-badge active">
                    <i className="fa-solid fa-circle-check" style={{ marginRight: '5px' }}></i>
                    Online
                </div>
            </div>

            <ul className="nav-links">
                {/* Main Dashboard Link */}
                <li>
                    <NavLink to="/student/dashboard" className={getNavLinkClass}>
                        <i className="fa-solid fa-house"></i>
                        <span>Dashboard</span>
                    </NavLink>
                </li>

                <div className="nav-subgroup">
                    {/* NEW BUTTON: Download Shared Files */}
                    {/* Evelina will implement the file logic at this route later */}
                    <li>
                        <NavLink to="/student/files" className={getNavLinkClass}>
                            <i className="fa-solid fa-folder-open"></i>
                            <span>Class Files</span>
                        </NavLink>
                    </li>

                    {/* NEW BUTTON: Submit Work */}
                    <li>
                        <NavLink to="/student/submit" className={getNavLinkClass}>
                            <i className="fa-solid fa-file-arrow-up"></i>
                            <span>Submit Work</span>
                        </NavLink>
                    </li>
                </div>
            </ul>

            <footer className="sidebar-footer">
                <button onClick={handleSignOut} className="nav-link sign-out">
                    <i className="fa-solid fa-arrow-right-from-bracket"></i>
                    <span>Sign Out</span>
                </button>
            </footer>
        </div>
    );
};