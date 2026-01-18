import React, { useState, useEffect } from 'react';
import { NavLink, useLocation } from 'react-router-dom';
import { useAuth } from '../context/AuthContext';
import gwLogo from '../assets/gw_white.png';
import '../homepage.css';
import './Sidebar.css';

export const StudentSidebar = () => {
    const { user, logout } = useAuth();
    const location = useLocation();
    const [isCollapsed, setIsCollapsed] = useState(false);

    // State for Active Context
    const [activeCourseName, setActiveCourseName] = useState(localStorage.getItem('activeCourseName'));
    const [activeSectionId, setActiveSectionId] = useState(localStorage.getItem('activeSectionId'));

    const displayName = user ? `${user.first_name} ${user.last_name}` : 'Welcome, Student';

    useEffect(() => {
        const updateSidebarData = () => {
            setActiveCourseName(localStorage.getItem('activeCourseName'));
            setActiveSectionId(localStorage.getItem('activeSectionId'));
        };

        window.addEventListener('storage', updateSidebarData);
        window.addEventListener('section-change', updateSidebarData);
        updateSidebarData();

        return () => {
            window.removeEventListener('storage', updateSidebarData);
            window.removeEventListener('section-change', updateSidebarData);
        };
    }, [location.pathname]);

    // --- NEW: Context Clearing Helper ---
    // Clears the active class when navigating to generic pages (Dashboard, Admin, TA View)
    const handleContextClear = () => {
        localStorage.removeItem('activeSectionId');
        localStorage.removeItem('activeCourseName');
        // Trigger a storage event manually so the UI updates immediately
        window.dispatchEvent(new Event('storage'));
    };

    const handleSignOut = () => {
        handleContextClear();
        logout();
    };

    const getNavLinkClass = ({ isActive }: { isActive: boolean }) =>
        isActive ? 'nav-link active' : 'nav-link';

    const getSubLinkClass = ({ isActive }: { isActive: boolean }) => {
        let classes = isActive ? 'nav-link active' : 'nav-link';
        if (!activeSectionId) {
            classes += ' disabled';
        }
        return classes;
    };

    return (
        <div className={`sidebar ${isCollapsed ? 'collapsed' : ''}`}>
            <header className="sidebar-header">
                <img src={gwLogo} alt="GWU Logo" className="sidebar-logo" />
                {!isCollapsed && <h3>Student</h3>}
                <button
                    className="collapse-toggle"
                    onClick={() => setIsCollapsed(!isCollapsed)}
                >
                    <i className={`fa-solid ${isCollapsed ? 'fa-chevron-right' : 'fa-chevron-left'}`}></i>
                </button>
            </header>

            <div className="user-info">
                {!isCollapsed && <div>{displayName}</div>}
                {activeCourseName ? (
                    <div className="context-badge active" title={activeCourseName}>
                        <i className="fa-solid fa-circle-check"></i>
                        {!isCollapsed && <span style={{ marginLeft: '5px' }}>{activeCourseName}</span>}
                    </div>
                ) : (
                    <div className="context-badge inactive" title="No Class Selected">
                        {!isCollapsed ? 'No Class Selected' : <i className="fa-solid fa-circle-xmark"></i>}
                    </div>
                )}
            </div>

            <div className="nav-links">
                {/* Admin Return - CLEARS CONTEXT */}
                {user?.user_type === 'admin' && (
                    <div className="admin-return-link">
                        <NavLink
                            to="/admin-dashboard"
                            className="nav-link"
                            onClick={handleContextClear}
                            title="Back to Admin Dashboard"
                        >
                            <i className="fa-solid fa-shield-halved"></i>
                            {!isCollapsed && <span>Back to Admin</span>}
                        </NavLink>
                    </div>
                )}

                {/* TA Dashboard Switch - CLEARS CONTEXT */}
                {user?.is_ta && (
                    <div className="ta-switch-link">
                        <NavLink
                            to="/course-sections"
                            className="nav-link"
                            onClick={handleContextClear}
                            title="Go to TA Dashboard"
                        >
                            <i className="fa-solid fa-chalkboard-user"></i>
                            {!isCollapsed && <span>TA Dashboard</span>}
                        </NavLink>
                    </div>
                )}
                {/* Class Selection / Exit - CLEARS CONTEXT */}
                {activeSectionId ? (
                    // If a class is selected, this link becomes an exit button
                    <NavLink
                        to="/student/dashboard"
                        className={getNavLinkClass}
                        onClick={handleContextClear}
                        title="Return to Class List"
                    >
                        <i className="fa-solid fa-door-open"></i>
                        {!isCollapsed && <span>Switch Class</span>}
                    </NavLink>
                ) : (
                    // Default state: Go to the main class selection page
                    <NavLink
                        to="/student/dashboard"
                        className={getNavLinkClass}
                        onClick={handleContextClear}
                        title="My Classes"
                    >
                        <i className="fa-solid fa-layer-group"></i>
                        {!isCollapsed && <span>My Classes</span>}
                    </NavLink>
                )}

                {/* Subgroup (Requires Active Context) */}
                <div className="nav-subgroup">
                    <NavLink to="/student/files" className={getSubLinkClass} title="Class Files">
                        <i className="fa-solid fa-folder-open"></i>
                        {!isCollapsed && <span>Class Files</span>}
                    </NavLink>

                    <NavLink to="/student/submit" className={getSubLinkClass} title="Submit Work">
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