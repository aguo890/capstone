import React, { useState, useEffect } from 'react';
import { NavLink } from 'react-router-dom';
import { useAuth } from '../context/AuthContext';
import gwLogo from '../assets/gw_white.png';
import '../homepage.css';
import './Sidebar.css';

export const StudentSidebar = () => {
    const { user, logout } = useAuth();
    const [isCollapsed, setIsCollapsed] = useState(false);

    const displayName = user ? `${user.first_name} ${user.last_name}` : 'Welcome, Student';
    const [activeCourse, setActiveCourse] = useState(localStorage.getItem('activeCourseName') || 'No Class Selected');
    const hasActiveCourse = activeCourse !== 'No Class Selected';

    useEffect(() => {
        const handleStorageChange = () => {
            setActiveCourse(localStorage.getItem('activeCourseName') || 'No Class Selected');
        };
        window.addEventListener('storage', handleStorageChange);
        window.addEventListener('section-change', handleStorageChange);
        return () => {
            window.removeEventListener('storage', handleStorageChange);
            window.removeEventListener('section-change', handleStorageChange);
        };
    }, []);

    const handleSignOut = () => {
        logout();
    };

    const getNavLinkClass = ({ isActive }: { isActive: boolean }) =>
        isActive ? 'nav-link active' : 'nav-link';

    return (
        <div className={`sidebar ${isCollapsed ? 'collapsed' : ''}`}>
            {/* Header & Toggle */}
            <header className="sidebar-header">
                <img src={gwLogo} alt="GWU Logo" className="sidebar-logo" />
                {!isCollapsed && <h3>Student</h3>}

                <button
                    className="collapse-toggle"
                    onClick={() => setIsCollapsed(!isCollapsed)}
                    title={isCollapsed ? "Expand" : "Collapse"}
                >
                    <i className={`fa-solid ${isCollapsed ? 'fa-chevron-right' : 'fa-chevron-left'}`}></i>
                </button>
            </header>

            {/* User Info & Context Badge */}
            <div className="user-info">
                {!isCollapsed && <div>{displayName}</div>}

                {/* CSS Class-driven Badge */}
                {!isCollapsed && (
                    <span className={`context-badge ${hasActiveCourse ? 'active' : 'inactive'}`}>
                        {activeCourse}
                    </span>
                )}
            </div>

            {/* Navigation Links (Div structure for flexbox compatibility) */}
            <div className="nav-links">

                {/* Admin Return Link (Wrapper for CSS styling) */}
                {user?.user_type === 'admin' && (
                    <div className="admin-return-link">
                        <NavLink to="/admin-dashboard" className="nav-link" title="Back to Admin Dashboard">
                            <i className="fa-solid fa-shield-halved"></i>
                            {!isCollapsed && <span>Back to Admin</span>}
                        </NavLink>
                    </div>
                )}

                {/* TA Dashboard Switch */}
                {user?.is_ta && (
                    <div className="ta-switch-link">
                        <NavLink to="/course-sections" className="nav-link" title="Go to TA Dashboard">
                            <i className="fa-solid fa-chalkboard-user"></i>
                            {!isCollapsed && <span>TA Dashboard</span>}
                        </NavLink>
                    </div>
                )}

                {/* Main Dashboard */}
                <NavLink to="/student/dashboard" className={getNavLinkClass} title="Class Selection">
                    <i className="fa-solid fa-house"></i>
                    {!isCollapsed && <span>Dashboard</span>}
                </NavLink>

                {/* Subgroup for Class Tools */}
                <div className="nav-subgroup">
                    <NavLink to="/student/files" className={getNavLinkClass} title="Class Files">
                        <i className="fa-solid fa-folder-open"></i>
                        {!isCollapsed && <span>Class Files</span>}
                    </NavLink>

                    <NavLink to="/student/submit" className={getNavLinkClass} title="Submit Work">
                        <i className="fa-solid fa-file-arrow-up"></i>
                        {!isCollapsed && <span>Submit Work</span>}
                    </NavLink>
                </div>
            </div>

            <footer className="sidebar-footer">
                <button onClick={handleSignOut} className="nav-link sign-out" title="Sign Out">
                    <i className="fa-solid fa-arrow-right-from-bracket"></i>
                    {!isCollapsed && <span>Sign Out</span>}
                </button>
            </footer>
        </div>
    );
};