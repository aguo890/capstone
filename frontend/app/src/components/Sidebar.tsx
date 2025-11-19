import React, { useState, useEffect } from 'react';
import { NavLink, Link, useNavigate, useLocation } from 'react-router-dom';
import gwLogo from '../assets/gw_white.png';
import '../homepage.css';

export const Sidebar = () => {
    const navigate = useNavigate();
    const location = useLocation();

    const [showToast, setShowToast] = useState(false);

    // 1. State for Active Name
    const [activeCourseName, setActiveCourseName] = useState(localStorage.getItem('activeCourseName'));
    const [savedId, setSavedId] = useState(localStorage.getItem('activeSectionId'));

    // 2. Effect to Listen for Changes from the other page
    useEffect(() => {
        const handleStorageChange = () => {
            setActiveCourseName(localStorage.getItem('activeCourseName'));
            setSavedId(localStorage.getItem('activeSectionId'));
        };
        window.addEventListener("storage", handleStorageChange);
        return () => window.removeEventListener("storage", handleStorageChange);
    }, []);

    const handleSignOut = () => {
        localStorage.clear();     // Clears Active ID settings
        sessionStorage.clear();   // Clears Animation History <-- ADD THIS
        navigate('/');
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
        <div className="sidebar">
            {/* Toast is technically barely needed now since buttons are unclickable, but kept as fallback */}
            {showToast && (
                <div className="toast-notification">
                    <i className="fa-solid fa-triangle-exclamation"></i>
                    <span>Please enter a section first.</span>
                </div>
            )}

            <header className="sidebar-header">
                <img src={gwLogo} alt="GWU Logo" className="sidebar-logo" />
                <h3>Instructor</h3>
            </header>
            <div className="user-info">
                <span>Instructor: Dr. Smith</span>
                {/* --- CONTEXT INDICATOR (Moved Here) --- */}
                {activeCourseName ? (
                    <div className="context-badge active">
                        <i className="fa-solid fa-circle-check" style={{ marginRight: '5px' }}></i>
                        {activeCourseName}
                    </div>
                ) : (
                    <div className="context-badge inactive">
                        No Section Selected
                    </div>
                )}
            </div>



            <ul className="nav-links">
                {/* --- PARENT LEVEL: Course Selection --- */}
                <li>
                    <NavLink to="/course-sections" className={getNavLinkClass}>
                        <i className="fa-solid fa-chalkboard-user"></i>
                        <span>Course Sections</span>
                    </NavLink>
                </li>


                {/* --- SUBGROUP: Context Dependent Tools --- */}
                <div className="nav-subgroup">
                    <li>
                        {/* Lab Overview (Link) */}
                        <Link to={overviewLink} className={overviewClass}>
                            <i className="fa-solid fa-table-list"></i>
                            <span>Lab Overview</span>
                        </Link>
                    </li>

                    <li>
                        <NavLink to="/file-sharing" className={getSubLinkClass}>
                            <i className="fa-solid fa-share-nodes"></i>
                            <span>File Sharing</span>
                        </NavLink>
                    </li>

                    <li>
                        <NavLink to="/student-activity" className={getSubLinkClass}>
                            <i className="fa-solid fa-chart-line"></i>
                            <span>Student Activity</span>
                        </NavLink>
                    </li>

                    <li>
                        <NavLink to="/submitted-files" className={getSubLinkClass}>
                            <i className="fa-solid fa-inbox"></i>
                            <span>Submitted Files</span>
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