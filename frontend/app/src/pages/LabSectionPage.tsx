import React, { useEffect, useState } from 'react';
import axios from 'axios';
import { useAuth } from '../context/AuthContext';
import { useNavigate } from 'react-router-dom';
import './LabSectionPage.css';
import { RosterModal } from '../components/RosterModal';

// --- Interface Definitions ---

interface Section {
    section_id: number;
    crn: string;
    subject: string;
    course_name: string;
    section_number: string;
    instructor_id: string;
    instructor_first: string;
    instructor_last: string;
    student_count: number;
    enrollment_role?: string;
}

// --- ADDED: Interface for the new directory feature ---
interface SectionDirectoryEntry {
    section_id: number;
    crn: string;
    subject: string;
    course_name: string;
    section_number: string;
    instructor_first: string;
    instructor_last: string;
}

export const LabSectionPage = () => {
    const { user } = useAuth();
    const navigate = useNavigate();

    // --- Data State ---
    const [sections, setSections] = useState<Section[]>([]);
    const [loading, setLoading] = useState<boolean>(true);
    const [error, setError] = useState<string | null>(null);
    const [activeId, setActiveId] = useState<number | null>(null);

    // --- UI State ---
    const [playIntro] = useState(() => {
        const hasVisited = sessionStorage.getItem('hasVisitedSections');
        if (!hasVisited) {
            sessionStorage.setItem('hasVisitedSections', 'true');
            return true;
        }
        return false;
    });

    // --- REMOVED: Create Section Modal State ---
    // No longer needed as this is now an Admin-only feature via the Admin Dashboard.

    // --- ADDED: Section Directory Modal State ---
    const [isDirectoryModalOpen, setIsDirectoryModalOpen] = useState(false);
    const [directorySections, setDirectorySections] = useState<SectionDirectoryEntry[]>([]);
    const [directoryLoading, setDirectoryLoading] = useState(false);
    const [directoryError, setDirectoryError] = useState<string | null>(null);


    // --- Roster Modal State ---
    const [rosterSectionId, setRosterSectionId] = useState<number | null>(null);

    // 1. Initial Fetch (No changes here)
    useEffect(() => {
        const fetchSections = async () => {
            if (!user) return;
            try {
                setLoading(true);
                const storedId = localStorage.getItem('activeSectionId');
                if (storedId) setActiveId(parseInt(storedId));

                const endpoint = (user.user_type === 'student' && !user.is_ta)
                    ? '/api/sections/my-student'
                    : '/api/sections/my-instructor';

                const response = await axios.get(`http://localhost:8000${endpoint}`, {
                    headers: { Authorization: `Bearer ${localStorage.getItem('token')}` }
                });

                const sectionData = Array.isArray(response.data)
                    ? response.data
                    : (response.data.sections || []);
                setSections(sectionData);
            } catch (err) {
                console.error(err);
                setError("Failed to load sections.");
            } finally {
                setLoading(false);
            }
        };
        fetchSections();
    }, [user]);

    // 2. Refresher Callback (No changes here)
    const refreshSections = async () => {
        if (!user) return;
        try {
            const endpoint = user.user_type === 'student'
                ? '/api/sections/my-student'
                : '/api/sections/my-instructor';
            const response = await axios.get(`http://localhost:8000${endpoint}`, {
                headers: { Authorization: `Bearer ${localStorage.getItem('token')}` }
            });
            const sectionData = Array.isArray(response.data) ? response.data : (response.data.sections || []);
            setSections(sectionData);
        } catch (err) {
            console.error("Failed to refresh sections", err);
        }
    };

    // --- Actions ---

    // --- REMOVED: handleCreateSectionClick and submitNewSection ---
    // These functions are no longer relevant to the instructor dashboard.

    // --- ADDED: Handler for opening and fetching data for the Directory Modal ---
    const handleViewDirectoryClick = async () => {
        setIsDirectoryModalOpen(true);
        setDirectoryLoading(true);
        setDirectoryError(null);
        try {
            const response = await axios.get("http://localhost:8000/api/sections/all-directory", {
                headers: { Authorization: `Bearer ${localStorage.getItem('token')}` }
            });
            setDirectorySections(response.data);
        } catch (err) {
            console.error("Failed to fetch section directory:", err);
            setDirectoryError("Could not load the section directory. Please try again later.");
        } finally {
            setDirectoryLoading(false);
        }
    };

    const handleSwitchSection = (section: Section) => {
        localStorage.setItem('activeSectionId', section.section_id.toString());
        localStorage.setItem('activeCourseName', `${section.subject}-${section.section_number}`);
        setActiveId(section.section_id);
        window.dispatchEvent(new Event("storage"));
    };

    const navigateToDashboard = (id: number) => {
        const targetSection = sections.find(s => s.section_id === id);
        if (targetSection) {
            localStorage.setItem('activeCourseName', `${targetSection.subject}-${targetSection.section_number}`);
            localStorage.setItem('activeSectionId', id.toString());
        }
        navigate(`/lab-overview/${id}`);
    };

    const handleOpenRoster = (id: number) => {
        setRosterSectionId(id);
    };

    // --- Render Logic ---
    const activeSectionData = sections.find(s => s.section_id === activeId);
    const availableSections = sections.filter(s => s.section_id !== activeId);

    if (loading) return <div className="p-10">Loading your courses...</div>;
    if (error) return <div className="p-10 text-red-600">{error}</div>;

    return (
        <div className="course-sections-container">
            <div className="content-card">

                {activeSectionData && (
                    <div className="current-section-container">
                        <h2>In Progress</h2>
                        <div className="section-card active" key={activeSectionData.section_id}>
                            <div className="section-card-header">
                                <h3>{activeSectionData.subject}-{activeSectionData.section_number}</h3>
                                <span className="active-badge">LIVE</span>
                            </div>
                            <p className="course-name">{activeSectionData.course_name}</p>
                            <div className="section-details">
                                <span style={{ display: 'flex', alignItems: 'center' }}>
                                    <strong>{activeSectionData.student_count}</strong> &nbsp;Students
                                    {(user?.user_type === 'admin' || user?.user_type === 'instructor' || activeSectionData.enrollment_role === 'ta') && (
                                        <i
                                            className="fa-solid fa-users-viewfinder cursor-pointer"
                                            title="View Roster"
                                            onClick={() => handleOpenRoster(activeSectionData.section_id)}
                                            style={{ marginLeft: '10px' }}
                                        ></i>
                                    )}
                                </span>
                                <button
                                    className="enter-section-btn live-btn"
                                    onClick={() => navigateToDashboard(activeSectionData.section_id)}
                                >
                                    Enter Dashboard
                                </button>
                            </div>
                        </div>
                    </div>
                )}

                <div className="other-sections-container">
                    <h2>{activeSectionData ? "Switch to Section" : "Available Sections"}</h2>
                    <div className={`sections-grid ${playIntro ? 'intro-sequence' : ''}`}>
                        {availableSections.map(section => (
                            <div key={section.section_id} className="section-card">
                                <div className="section-card-header">
                                    <h3>{section.subject}-{section.section_number}</h3>
                                </div>
                                <p className="course-name">{section.course_name}</p>
                                <div className="section-details">
                                    <span className="flex items-center">
                                        {section.student_count} Students
                                        {(user?.user_type === 'admin' || user?.user_type === 'instructor' || section.enrollment_role === 'ta') && (
                                            <i
                                                className="fa-solid fa-users-viewfinder cursor-pointer"
                                                title="View Roster"
                                                onClick={() => handleOpenRoster(section.section_id)}
                                            ></i>
                                        )}
                                    </span>
                                    <button className="enter-section-btn" onClick={() => handleSwitchSection(section)}>
                                        Set Active
                                    </button>
                                </div>
                            </div>
                        ))}

                        {/* --- MODIFIED: This card now opens the directory modal --- */}
                        {user && (user.user_type === 'admin' || user.user_type === 'instructor') && (
                            <div className="section-card create-section-card" onClick={handleViewDirectoryClick}>
                                <div className="create-section-content">
                                    <div className="upload-icon"><i className="fa-solid fa-book-open"></i></div>
                                    <h4>View Section Directory</h4>
                                    <p className="upload-prompt">Browse all courses</p>
                                </div>
                            </div>
                        )}
                    </div>
                </div>

                {/* --- REMOVED: CREATE SECTION MODAL --- */}

                {/* --- ADDED: SECTION DIRECTORY MODAL --- */}
                {isDirectoryModalOpen && (
                    <div className="roster-modal-overlay">
                        <div className="roster-modal-content" style={{ maxWidth: '800px' }}>
                            <div className="roster-header">
                                <h2>System Section Directory</h2>
                                <button onClick={() => setIsDirectoryModalOpen(false)} className="close-roster-btn">✕</button>
                            </div>
                            <div className="roster-body" style={{ maxHeight: '70vh', overflowY: 'auto' }}>
                                {directoryLoading && <p>Loading directory...</p>}
                                {directoryError && <p className="roster-message error">{directoryError}</p>}
                                {!directoryLoading && !directoryError && (
                                    <table className="roster-table">
                                        <thead>
                                            <tr>
                                                <th>Subject</th>
                                                <th>Course Name</th>
                                                <th>CRN</th>
                                                <th>Instructor</th>
                                            </tr>
                                        </thead>
                                        <tbody>
                                            {directorySections.length > 0 ? (
                                                directorySections.map(s => (
                                                    <tr key={s.section_id}>
                                                        <td>{s.subject}-{s.section_number}</td>
                                                        <td>{s.course_name}</td>
                                                        <td>{s.crn}</td>
                                                        <td>{s.instructor_first} {s.instructor_last}</td>
                                                    </tr>
                                                ))
                                            ) : (
                                                <tr>
                                                    <td colSpan={4}>No sections found in the directory.</td>
                                                </tr>
                                            )}
                                        </tbody>
                                    </table>
                                )}
                            </div>
                        </div>
                    </div>
                )}

                {/* --- ROSTER MODAL (Unchanged) --- */}
                {rosterSectionId && (
                    <RosterModal
                        sectionId={rosterSectionId}
                        onClose={() => setRosterSectionId(null)}
                        onRosterChange={refreshSections}
                    />
                )}
            </div>
        </div>
    );
};