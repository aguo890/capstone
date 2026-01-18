import React, { useState, useEffect } from 'react';
import { NavLink, Link, useLocation } from 'react-router-dom';
import { useAuth } from '../context/AuthContext';
import gwLogo from '../assets/gw_white.png';
import '../homepage.css';
import './Sidebar.css';

export const InstructorSidebar = () => {
    const { user, logout } = useAuth();
    const location = useLocation();

    const [isCollapsed, setIsCollapsed] = useState(false);
    const [activeCourseName, setActiveCourseName] = useState(localStorage.getItem('activeCourseName'));
    const [savedId, setSavedId] = useState(localStorage.getItem('activeSectionId'));

    const displayName = user ? `${user.first_name} ${user.last_name}` : 'Instructor';

    useEffect(() => {
        const updateSidebarData = () => {
            setActiveCourseName(localStorage.getItem('activeCourseName'));
            setSavedId(localStorage.getItem('activeSectionId'));
        };
        window.addEventListener("storage", updateSidebarData);
        updateSidebarData();
        return () => window.removeEventListener("storage", updateSidebarData);
    }, [location.pathname]);

    // --- NEW: Context Clearing Helper ---
    const handleContextClear = () => {
        localStorage.removeItem('activeSectionId');
        localStorage.removeItem('activeCourseName');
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
        if (!savedId) {
            classes += ' disabled';
        }
        return classes;
    };

    const isOverviewActive = location.pathname.includes('/lab-overview');
    const overviewClass = !savedId
        ? 'nav-link disabled'
        : isOverviewActive
            ? 'nav-link active'
            : 'nav-link';

    const overviewLink = savedId ? `/lab-overview/${savedId}` : '#';

    return (
        <div className={`sidebar ${isCollapsed ? 'collapsed' : ''}`}>
            <header className="sidebar-header">
                <img src={gwLogo} alt="GWU Logo" className="sidebar-logo" />
                {!isCollapsed && <h3>Instructor</h3>}
                <button
                    className="collapse-toggle"
                    onClick={() => setIsCollapsed(!isCollapsed)}
                >
                    <i className={`fa-solid ${isCollapsed ? 'fa-chevron-right' : 'fa-chevron-left'}`}></i>
                </button>
            </header>

            <div className="user-info">
                {!isCollapsed && <span>{displayName}</span>}
                {activeCourseName ? (
                    <div className="context-badge active" title={activeCourseName}>
                        <i className="fa-solid fa-circle-check"></i>
                        {!isCollapsed && <span style={{ marginLeft: '5px' }}>{activeCourseName}</span>}
                    </div>
                ) : (
                    <div className="context-badge inactive" title="No Section Selected">
                        {!isCollapsed ? 'No Section Selected' : <i className="fa-solid fa-circle-xmark"></i>}
                    </div>
                )}
            </div>

            <ul className="nav-links">
                {/* Admin Return - CLEARS CONTEXT */}
                {user?.user_type === 'admin' && (
                    <li className="admin-return-link">
                        <NavLink
                            to="/admin-dashboard"
                            className="nav-link"
                            onClick={handleContextClear}
                            title="Back to Admin Dashboard"
                        >
                            <i className="fa-solid fa-shield-halved"></i>
                            {!isCollapsed && <span>Back to Admin</span>}
                        </NavLink>
                    </li>
                )}

                {/* Student View Switch - CLEARS CONTEXT */}
                {user?.user_type === 'student' && user.is_ta && (
                    <li className="ta-switch-link">
                        <NavLink
                            to="/student-dashboard"
                            className="nav-link"
                            onClick={handleContextClear}
                            title="Return to Student Dashboard"
                        >
                            <i className="fa-solid fa-user-graduate"></i>
                            {!isCollapsed && <span>Student View</span>}
                        </NavLink>
                    </li>
                )}

                {/* Course Sections (Dashboard) - CLEARS CONTEXT */}
                <li>
                    {/* CORRECTED LOGIC: Check only if a section is active */}
                    {savedId ? (
                        // If a section is selected ANYWHERE in the app, this link acts as an exit.
                        <NavLink
                            to="/course-sections"
                            className="nav-link" // Let NavLink handle active state normally
                            onClick={handleContextClear}
                            title="Return to Sections List"
                        >
                            <i className="fa-solid fa-door-open"></i>
                            {!isCollapsed && <span>Leave Section</span>}
                        </NavLink>
                    ) : (
                        // Default state: No section is active, this is the main entry point.
                        <NavLink
                            to="/course-sections"
                            className={getNavLinkClass}
                            onClick={handleContextClear}
                            title="Course Sections"
                        >
                            <i className="fa-solid fa-chalkboard-user"></i>
                            {!isCollapsed && <span>Course Sections</span>}
                        </NavLink>
                    )}
                </li>

                {/* Subgroup */}
                <div className="nav-subgroup">
                    <li>
                        <Link to={overviewLink} className={overviewClass} title="Lab Overview">
                            <i className="fa-solid fa-table-list"></i>
                            {!isCollapsed && <span>Lab Overview</span>}
                        </Link>
                    </li>

                    <li>
                        <NavLink to="/file-sharing" className={getSubLinkClass} title="File Sharing">
                            <i className="fa-solid fa-folder-open"></i>
                            {!isCollapsed && <span>File Sharing</span>}
                        </NavLink>
                    </li>

                    <li>
                        <NavLink to="/student-activity" className={getSubLinkClass} title="Student Activity">
                            <i className="fa-solid fa-chart-line"></i>
                            {!isCollapsed && <span>Student Activity</span>}
                        </NavLink>
                    </li>

                    <li>
                        <NavLink to="/submitted-files" className={getSubLinkClass} title="Submitted Files">
                            <i className="fa-solid fa-inbox"></i>
                            {!isCollapsed && <span>Submitted Files</span>}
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