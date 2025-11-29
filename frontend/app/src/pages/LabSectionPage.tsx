// frontend/app/src/pages/LabSectionPage.tsx
// i want to add functionality to the adding course sections, i am pretty sure the best design is not uploading a csv for course sections, i want to upload a csv to make a roster or something.
import React, { useEffect, useState } from 'react';
import axios from 'axios';
import { useAuth } from '../context/AuthContext';
import { useNavigate } from 'react-router-dom';
import './LabSectionPage.css';
interface Section {
    section_id: number;
    course_name: string;
    section_number: string;
    instructor_id: number;
    student_count: number;
}

interface Student {
    id: number;
    first_name: string;
    last_name: string;
    email: string;
}

interface SectionResponse {
    instructor_id: number;
    sections: Section[];
}
export const LabSectionPage = () => {

    const { user } = useAuth();
    const navigate = useNavigate();
    const fileInputRef = React.useRef<HTMLInputElement>(null);

    const [sections, setSections] = useState<Section[]>([]);
    const [loading, setLoading] = useState<boolean>(true);
    const [error, setError] = useState<string | null>(null);

    // --- Roster Modal State ---
    const [rosterSectionId, setRosterSectionId] = useState<number | null>(null);
    const [rosterStudents, setRosterStudents] = useState<Student[]>([]);
    const [rosterLoading, setRosterLoading] = useState(false);
    const [newStudentEmail, setNewStudentEmail] = useState("");
    const [enrollMsg, setEnrollMsg] = useState("");
    // --------------------------

    const [activeId, setActiveId] = useState<number | null>(null);

    const [playIntro] = useState(() => {
        const hasVisited = sessionStorage.getItem('hasVisitedSections');
        if (!hasVisited) {
            sessionStorage.setItem('hasVisitedSections', 'true');
            return true;
        }
        return false;
    });

    useEffect(() => {
        const fetchSections = async () => {
            if (!user) return;
            try {
                setLoading(true);
                const storedId = localStorage.getItem('activeSectionId');
                if (storedId) setActiveId(parseInt(storedId));

                // FIX: Updated user.user_id to user.id to match the new Strict Auth Schema
                const response = await axios.get<SectionResponse>(
                    `http://localhost:8000/api/sections/${user.id}`
                );
                setSections(response.data.sections);
            } catch (err) {
                setError("Failed to load sections.");
            } finally {
                setLoading(false);
            }
        };
        fetchSections();
    }, [user]);

    const handleCreateSectionClick = () => fileInputRef.current?.click();

    const handleSwitchSection = (section: Section) => {
        localStorage.setItem('activeSectionId', section.section_id.toString());
        localStorage.setItem('activeCourseName', section.section_number);
        setActiveId(section.section_id);
        window.dispatchEvent(new Event("storage"));
    }

    const navigateToDashboard = (id: number) => {
        const targetSection = sections.find(s => s.section_id === id);
        if (targetSection) {
            localStorage.setItem('activeCourseName', targetSection.section_number);
            localStorage.setItem('activeSectionId', id.toString());
        }
        navigate(`/lab-overview/${id}`);
    }

    // --- Roster Handlers ---
    const handleOpenRoster = async (id: number) => {
        setRosterSectionId(id);
        setRosterLoading(true);
        setEnrollMsg("");
        setNewStudentEmail("");
        try {
            const res = await axios.get<Student[]>(`http://localhost:8000/api/sections/${id}/roster`);
            setRosterStudents(res.data);
        } catch (e) {
            console.error("Failed to load roster", e);
        } finally {
            setRosterLoading(false);
        }
    };

    const handleCloseRoster = () => {
        setRosterSectionId(null);
        setRosterStudents([]);
    };

    const handleEnrollStudent = async () => {
        if (!rosterSectionId || !newStudentEmail) return;
        try {
            await axios.post(`http://localhost:8000/api/sections/${rosterSectionId}/enroll`, {
                email: newStudentEmail
            });
            setEnrollMsg("Student added!");
            setNewStudentEmail("");
            // Refresh list
            handleOpenRoster(rosterSectionId);
            // Refresh section counts on main page (optional but good UI)
            window.dispatchEvent(new Event("storage"));
        } catch (err: any) {
            setEnrollMsg(err.response?.data?.detail || "Failed to enroll.");
        }
    };
    // -----------------------

    const activeSectionData = sections.find(s => s.section_id === activeId);
    // 1. ADDED THIS DEFINITION BACK:
    const availableSections = sections.filter(s => s.section_id !== activeId);

    if (loading) return <div className="p-10">Loading your courses...</div>;

    if (error) return <div className="p-10 text-red-600">{error}</div>;

    return (
        <div className="course-sections-container">
            <div className="content-card">

                {/* <header className="course-sections-header"> */}
                {/* <h1>Course Sections</h1>
                <p>Welcome back, {user?.first_name}. Select a section to set as active.</p> */}
                {/* </header> */}

                {activeSectionData && (
                    <div className="current-section-container">
                        <h2>In Progress</h2>
                        <div className="section-card active" key={activeSectionData.section_id}>
                            <div className="section-card-header">
                                <h3>{activeSectionData.section_number}</h3>
                                <span className="active-badge">LIVE</span>
                            </div>
                            <p className="course-name">{activeSectionData.course_name}</p>
                            <div className="section-details">
                                <span style={{ display: 'flex', alignItems: 'center' }}>
                                    <strong>{activeSectionData.student_count}</strong> &nbsp;Students
                                    <i
                                        className="fa-solid fa-users-viewfinder cursor-pointer"
                                        title="View Roster"
                                        onClick={() => handleOpenRoster(activeSectionData.section_id)}
                                        style={{ marginLeft: '10px' }}
                                    ></i>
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
                                    <h3>{section.section_number}</h3>
                                </div>
                                <p className="course-name">{section.course_name}</p>
                                <div className="section-details">
                                    <span className="flex items-center">
                                        {section.student_count} Students
                                        <i
                                            className="fa-solid fa-users-viewfinder cursor-pointer"
                                            title="View Roster"
                                            onClick={() => handleOpenRoster(section.section_id)}
                                        ></i>
                                    </span>
                                    <button
                                        className="enter-section-btn"
                                        onClick={() => handleSwitchSection(section)}
                                    >
                                        Set Active
                                    </button>
                                </div>
                            </div>
                        ))}

                        <div className="section-card create-section-card" onClick={handleCreateSectionClick}>
                            <div className="create-section-content">
                                <div className="upload-icon"><i className="fa-solid fa-cloud-arrow-up"></i></div>
                                <h4>Create New Section</h4>
                                <p className="upload-prompt">Click to upload a CSV</p>
                                <p className="csv-format-info">course_code,course_name,section_number</p>
                                <input
                                    type="file"
                                    ref={fileInputRef}
                                    accept=".csv, application/vnd.ms-excel, text/csv"
                                    style={{ display: 'none' }}
                                />
                            </div>
                        </div>
                    </div>
                </div>

                {/* --- ROSTER MODAL START --- */}
                {rosterSectionId && (
                    <div className="roster-modal-overlay">
                        <div className="roster-modal-content">
                            <div className="roster-header">
                                <h2>Class Roster</h2>
                                <button onClick={handleCloseRoster} className="close-roster-btn">✕</button>
                            </div>

                            <div className="roster-body">
                                {/* Add Student Form */}
                                <div className="enrollment-form">
                                    <input
                                        type="email"
                                        placeholder="Student Email (must exist in system)"
                                        className="enrollment-input"
                                        value={newStudentEmail}
                                        onChange={e => setNewStudentEmail(e.target.value)}
                                    />
                                    <button onClick={handleEnrollStudent} className="add-student-btn">
                                        Add
                                    </button>
                                </div>

                                {enrollMsg && (
                                    <p className={`roster-message ${enrollMsg.includes('added') ? 'success' : 'error'}`}>
                                        {enrollMsg}
                                    </p>
                                )}

                                {/* Student List */}
                                {rosterLoading ? <p>Loading...</p> : (
                                    <div className="student-list-container">
                                        {rosterStudents.length === 0 ? <p style={{ color: '#666' }}>No students enrolled.</p> :
                                            rosterStudents.map(student => (
                                                <div key={student.id} className="student-row">
                                                    <span className="student-name">{student.last_name}, {student.first_name}</span>
                                                    <span className="student-email">{student.email}</span>
                                                </div>
                                            ))
                                        }
                                    </div>
                                )}
                            </div>
                        </div>
                    </div>
                )}
                {/* --- ROSTER MODAL END --- */}
            </div>
        </div>
    );
};