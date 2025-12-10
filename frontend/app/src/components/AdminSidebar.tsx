import React, { useState } from 'react';
import { NavLink } from 'react-router-dom';
import { useAuth } from '../context/AuthContext';
import gwLogo from '../assets/gw_white.png';
import './Sidebar.css'; // We can reuse the same CSS

export const AdminSidebar = () => {
    const { user, logout } = useAuth(); // Destructure user
    const [isCollapsed, setIsCollapsed] = useState(false);

    // Derive Name from Auth Context (Source of Truth)
    const displayName = user ? `${user.first_name} ${user.last_name}` : 'Administrator';

    const handleSignOut = () => {
        logout();
    };

    const getNavLinkClass = ({ isActive }: { isActive: boolean }) =>
        isActive ? 'nav-link active' : 'nav-link';

    return (
        <div className={`sidebar ${isCollapsed ? 'collapsed' : ''}`}>
            <header className="sidebar-header">
                <img src={gwLogo} alt="GWU Logo" className="sidebar-logo" />
                {!isCollapsed && <h3>Admin</h3>}
                <button
                    className="collapse-toggle"
                    onClick={() => setIsCollapsed(!isCollapsed)}
                >
                    <i className={`fa-solid ${isCollapsed ? 'fa-chevron-right' : 'fa-chevron-left'}`}></i>
                </button>
            </header>

            <div className="user-info">
                {!isCollapsed && <span>{displayName}</span>}
            </div>

            <ul className="nav-links">
                {/* ADMIN EXCLUSIVE LINK */}
                <li>
                    <NavLink to="/admin-dashboard" className={getNavLinkClass} title="Admin Dashboard">
                        <i className="fa-solid fa-gauge-high"></i>
                        {!isCollapsed && <span>System Admin</span>}
                    </NavLink>
                </li>
                {/* Future admin links can go here */}
                <li>
                    <NavLink to="/course-sections" className={getNavLinkClass} title="Course Sections">
                        <i className="fa-solid fa-chalkboard-user"></i>
                        {!isCollapsed && <span>View as Instructor</span>}
                    </NavLink>
                </li>
                <li>
                    <NavLink to="/student/dashboard" className={getNavLinkClass} title="View as Student">
                        <i className="fa-solid fa-user-graduate"></i>
                        {!isCollapsed && <span>View as Student</span>}
                    </NavLink>
                </li>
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