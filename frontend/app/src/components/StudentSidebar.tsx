import React, { useState, useEffect } from 'react';
import { NavLink, useNavigate } from 'react-router-dom';
import gwLogo from '../assets/gw_white.png';
import '../homepage.css'; // Required for color variables if not imported globally in App.tsx
import './Sidebar.css';   // New dedicated styles

export const StudentSidebar = () => {
    const navigate = useNavigate();

    // 1. ADD: Collapsed State
    const [isCollapsed, setIsCollapsed] = useState(false);

    // 2. State for User Name
    const [userName, setUserName] = useState(localStorage.getItem('userName') || 'Welcome, Student');

    // 2. Effect to Listen for Changes
    useEffect(() => {
        const handleStorageChange = () => {
            setUserName(localStorage.getItem('userName') || 'Welcome, Student');
        };
        window.addEventListener("storage", handleStorageChange);
        return () => window.removeEventListener("storage", handleStorageChange);
    }, []);

    // Logic to handle logout
    const handleSignOut = () => {
        localStorage.clear();
        sessionStorage.clear();
        navigate('/');
    };

    const getNavLinkClass = ({ isActive }: { isActive: boolean }) =>
        isActive ? 'nav-link active' : 'nav-link';

    return (
        // 3. Dynamic Class Name
        <div className={`sidebar ${isCollapsed ? 'collapsed' : ''}`}>
            {/* Header */}
            <header className="sidebar-header">
                <img src={gwLogo} alt="GWU Logo" className="sidebar-logo" />
                {!isCollapsed && <h3>Student</h3>}

                {/* 4. ADD: Toggle Button */}
                <button
                    className="collapse-toggle"
                    onClick={() => setIsCollapsed(!isCollapsed)}
                >
                    <i className={`fa-solid ${isCollapsed ? 'fa-chevron-right' : 'fa-chevron-left'}`}></i>
                </button>
            </header>

            {/* User Info Block */}
            <div className="user-info">
                {!isCollapsed && <span>{userName}</span>}

                <div className="context-badge active" title="Online">
                    <i className="fa-solid fa-circle-check"></i>
                    {!isCollapsed && <span style={{ marginLeft: '5px' }}>Online</span>}
                </div>
            </div>

            <ul className="nav-links">
                {/* Main Dashboard Link */}
                <li>
                    <NavLink to="/student/dashboard" className={getNavLinkClass} title="Dashboard">
                        <i className="fa-solid fa-house"></i>
                        {!isCollapsed && <span>Dashboard</span>}
                    </NavLink>
                </li>

                <div className="nav-subgroup">
                    <li>
                        <NavLink to="/student/files" className={getNavLinkClass} title="Class Files">
                            <i className="fa-solid fa-folder-open"></i>
                            {!isCollapsed && <span>Class Files</span>}
                        </NavLink>
                    </li>

                    <li>
                        <NavLink to="/student/submit" className={getNavLinkClass} title="Submit Work">
                            <i className="fa-solid fa-file-arrow-up"></i>
                            {!isCollapsed && <span>Submit Work</span>}
                        </NavLink>
                    </li>
                </div>
            </ul>

            <footer className="sidebar-footer">
                <button onClick={handleSignOut} className="nav-link sign-out" title="Sign Out">
                    <i className="fa-solid fa-arrow-right-from-bracket"></i>
                    {!isCollapsed && <span>Sign Out</span>}
                </button>
            </footer>
        </div>
    );
};