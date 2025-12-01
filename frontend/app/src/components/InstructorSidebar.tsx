import React, { useState, useEffect } from 'react';
import { NavLink, Link, useNavigate, useLocation } from 'react-router-dom';
import { useAuth } from '../context/AuthContext'; // Import Context hook
import gwLogo from '../assets/gw_white.png';
import '../homepage.css'; // Required for color variables if not imported globally in App.tsx
import './Sidebar.css';   // New dedicated styles

export const InstructorSidebar = () => {
    const { user, logout } = useAuth(); // Grab user details from Context
    const navigate = useNavigate();
    const location = useLocation();

    // 1. ADD: Collapsed State
    const [isCollapsed, setIsCollapsed] = useState(false);

    // 1. State for Active Name
    const [activeCourseName, setActiveCourseName] = useState(localStorage.getItem('activeCourseName'));
    const [savedId, setSavedId] = useState(localStorage.getItem('activeSectionId'));
    const [userName, setUserName] = useState(localStorage.getItem('userName') || 'Instructor');

    // 2. Effect: Listen for Storage changes AND Location changes (Navigation)
    // Adding location.pathname ensures we re-read storage immediately after redirecting from Login.
    useEffect(() => {
        const updateSidebarData = () => {
            setActiveCourseName(localStorage.getItem('activeCourseName'));
            setSavedId(localStorage.getItem('activeSectionId'));
            setUserName(localStorage.getItem('userName') || 'Instructor');
        };

        // Listen for cross-tab updates
        window.addEventListener("storage", updateSidebarData);
        // Run immediately on route change (like Login -> Dashboard)
        updateSidebarData();

        return () => window.removeEventListener("storage", updateSidebarData);
    }, [location.pathname]);

    const handleSignOut = () => {
        localStorage.removeItem('activeSectionId'); // Specific cleanup
        localStorage.removeItem('activeCourseName');
        sessionStorage.clear();
        logout(); // Use Context Logout (Handles Redirection)
    };

    // Helper: Returns standard active class
    const getNavLinkClass = ({ isActive }: { isActive: boolean }) =>
        isActive ? 'nav-link active' : 'nav-link';

    // Helper: Returns disabled class if no session is active
    // We use this for the subgroup items
    const getSubLinkClass = ({ isActive }: { isActive: boolean }) => {
        let classes = isActive ? 'nav-link active' : 'nav-link';
        // IF NO SAVED ID -> ADD DISABLED CLASS
        if (!savedId) {
            classes += ' disabled';
        }
        return classes;
    };

    // Custom logic for the Lab Overview Link (Combined Disabled + Active Logic)
    const isOverviewActive = location.pathname.includes('/lab-overview');
    const overviewClass = !savedId
        ? 'nav-link disabled' // If no ID, it's strictly disabled
        : isOverviewActive
            ? 'nav-link active'
            : 'nav-link';

    const overviewLink = savedId ? `/lab-overview/${savedId}` : '#';

    return (
        // 2. UPDATE: Dynamic Class Name
        <div className={`sidebar ${isCollapsed ? 'collapsed' : ''}`}>


            <header className="sidebar-header">
                <img src={gwLogo} alt="GWU Logo" className="sidebar-logo" />
                {/* Hide text if collapsed */}
                {!isCollapsed && <h3>Instructor</h3>}

                {/* 3. ADD: Toggle Button */}
                <button
                    className="collapse-toggle"
                    onClick={() => setIsCollapsed(!isCollapsed)}
                >
                    <i className={`fa-solid ${isCollapsed ? 'fa-chevron-right' : 'fa-chevron-left'}`}></i>
                </button>
            </header>

            <div className="user-info">
                {!isCollapsed && <span>{userName}</span>}

                {/* Logic to show/hide badge text */}
                {activeCourseName ? (
                    <div className="context-badge active" title={activeCourseName}>
                        <i className="fa-solid fa-circle-check"></i>
                        {!isCollapsed && <span style={{ marginLeft: '5px' }}>{activeCourseName}</span>}
                    </div>
                ) : (
                    <div className="context-badge inactive" title="No Section Selected">
                        {/* If collapsed, show an 'X' icon instead of text */}
                        {!isCollapsed ? 'No Section Selected' : <i className="fa-solid fa-circle-xmark"></i>}
                    </div>
                )}
            </div>

            <ul className="nav-links">
                {/* CONDITIONAL: Show return link only for admins */}
                {user?.user_type === 'admin' && (
                    <li className="admin-return-link">
                        <NavLink to="/admin-dashboard" className="nav-link" title="Back to Admin Dashboard">
                            <i className="fa-solid fa-shield-halved"></i>
                            {!isCollapsed && <span>Back to Admin</span>}
                        </NavLink>
                    </li>
                )}

                {/* CONDITIONAL: Show return to student view link for TAs */}
                {user?.user_type === 'student' && user.is_ta && (
                    <li className="ta-switch-link">
                        <NavLink to="/student-dashboard" className="nav-link" title="Return to Student Dashboard">
                            <i className="fa-solid fa-user-graduate"></i>
                            {!isCollapsed && <span>Student View</span>}
                        </NavLink>
                    </li>
                )}

                {/* Parent Level */}
                <li>
                    <NavLink to="/course-sections" className={getNavLinkClass} title="Course Sections">
                        <i className="fa-solid fa-chalkboard-user"></i>
                        {!isCollapsed && <span>Course Sections</span>}
                    </NavLink>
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