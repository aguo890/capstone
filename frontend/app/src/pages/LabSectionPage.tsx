// frontend/app/src/pages/LabSectionPage.tsx

import React, { useEffect, useState } from 'react';
import axios from 'axios';
import { useAuth } from '../context/AuthContext';
import { useNavigate } from 'react-router-dom';
import './LabSectionPage.css';

interface Section {
    section_id: number;
    course_name: string;
    section_number: string;
    instructor_id: string;
    student_count: number;
}

// FIX 1: Strict Interface Match (Backend sends GWID as 'id' which is a string)
interface Student {
    id: string;
    first_name: string;
    last_name: string;
    email: string;
    role: 'student' | 'ta'; // <-- Added Role
}

interface SectionResponse {
    instructor_id: string;
    sections: Section[];
}

export const LabSectionPage = () => {

    const { user } = useAuth();
    const navigate = useNavigate();
    const csvInputRef = React.useRef<HTMLInputElement>(null);

    const [sections, setSections] = useState<Section[]>([]);
    const [loading, setLoading] = useState<boolean>(true);
    const [error, setError] = useState<string | null>(null);

    // --- Create Section Modal State ---
    const [isCreateModalOpen, setIsCreateModalOpen] = useState(false);
    const [newCourseName, setNewCourseName] = useState("");
    const [newSectionNumber, setNewSectionNumber] = useState("");
    const [createMsg, setCreateMsg] = useState("");

    // --- Roster Modal State ---
    const [rosterSectionId, setRosterSectionId] = useState<number | null>(null);
    const [rosterStudents, setRosterStudents] = useState<Student[]>([]);
    const [rosterLoading, setRosterLoading] = useState(false);
    const [newStudentEmail, setNewStudentEmail] = useState("");
    const [enrollMsg, setEnrollMsg] = useState("");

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

                // Backend Auth check: Ensure we use the correct user ID from context
                // FIX: Use 'gwid' which is strictly typed as string, unlike 'id' which is optional
                const response = await axios.get<SectionResponse>(
                    `http://localhost:8000/api/sections/${user.gwid}`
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

    const handleCreateSectionClick = () => {
        setIsCreateModalOpen(true);
        setCreateMsg("");
        setNewCourseName("");
        setNewSectionNumber("");
    };

    const submitNewSection = async () => {
        if (!user || !newCourseName || !newSectionNumber) {
            setCreateMsg("Please fill out all fields.");
            return;
        }

        try {
            setCreateMsg("Creating...");
            const response = await axios.post("http://localhost:8000/api/sections", {
                course_name: newCourseName,
                section_number: newSectionNumber,
                instructor_id: user.gwid
            });

            if (response.data.success) {
                const newSection: Section = {
                    section_id: response.data.section_id,
                    course_name: newCourseName,
                    section_number: newSectionNumber,
                    instructor_id: user.gwid,
                    student_count: 0
                };

                setSections([...sections, newSection]);
                setIsCreateModalOpen(false);
            }
        } catch (err) {
            console.error(err);
            setCreateMsg("Failed to create section.");
        }
    };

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
            handleOpenRoster(rosterSectionId); // Refresh UI

            // Update Student Count immediately
            setSections(prev => prev.map(s =>
                s.section_id === rosterSectionId
                    ? { ...s, student_count: s.student_count + 1 }
                    : s
            ));

        } catch (err: any) {
            setEnrollMsg(err.response?.data?.detail || "Failed to enroll.");
        }
    };



    const handlePromoteStudent = async (studentGwid: string) => {
        if (!rosterSectionId) return;
        try {
            await axios.post(`http://localhost:8000/api/sections/${rosterSectionId}/promote`, {
                student_gwid: studentGwid
            });
            setEnrollMsg("Student promoted to Teaching Assistant.");

            // FIX: Refresh the list immediately so they move to the TA section
            handleOpenRoster(rosterSectionId);

        } catch (err: any) {
            console.error(err);
            setEnrollMsg(err.response?.data?.detail || "Failed to promote student.");
        }
    };

    const handleDemoteStudent = async (studentGwid: string) => {
        if (!rosterSectionId) return;

        // Confirmation Prompt
        if (!window.confirm("Are you sure you want to remove TA privileges from this student?")) {
            return;
        }

        try {
            await axios.post(`http://localhost:8000/api/sections/${rosterSectionId}/demote`, {
                student_gwid: studentGwid
            });
            setEnrollMsg("TA demoted back to Student.");

            // Refresh list immediately
            handleOpenRoster(rosterSectionId);

        } catch (err: any) {
            console.error(err);
            setEnrollMsg(err.response?.data?.detail || "Failed to demote TA.");
        }
    };

    const handleCsvUpload = async (e: React.ChangeEvent<HTMLInputElement>) => {
        if (!e.target.files || e.target.files.length === 0 || !rosterSectionId) return;
        const file = e.target.files[0];

        const formData = new FormData();
        formData.append("file", file);

        setEnrollMsg("Uploading and processing...");

        try {
            const res = await axios.post(`http://localhost:8000/api/sections/${rosterSectionId}/enroll/csv`, formData, {
                headers: { 'Content-Type': 'multipart/form-data' }
            });

            setEnrollMsg(res.data.message || "Import complete.");
            handleOpenRoster(rosterSectionId);

            // FIX 2: Clear input so same file can be uploaded again if needed
            if (csvInputRef.current) {
                csvInputRef.current.value = '';
            }

            // Trigger a section refresh to update student counts
            const secRes = await axios.get<SectionResponse>(`http://localhost:8000/api/sections/${user?.gwid}`);
            setSections(secRes.data.sections);

        } catch (err: any) {
            console.error("CSV Upload Error:", err);
            setEnrollMsg(err.response?.data?.detail || "Failed to upload CSV. Check file format.");
            if (csvInputRef.current) {
                csvInputRef.current.value = '';
            }
        }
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

                        {user && user.permissions.includes('course:create') && (
                            <div className="section-card create-section-card" onClick={handleCreateSectionClick}>
                                <div className="create-section-content">
                                    <div className="upload-icon"><i className="fa-solid fa-plus-circle"></i></div>
                                    <h4>Create New Section</h4>
                                    <p className="upload-prompt">Click to add class</p>
                                </div>
                            </div>
                        )}
                    </div>
                </div>

                {/* --- CREATE SECTION MODAL --- */}
                {isCreateModalOpen && (
                    <div className="roster-modal-overlay">
                        <div className="roster-modal-content" style={{ maxWidth: '400px' }}>
                            <div className="roster-header">
                                <h2>Create New Section</h2>
                                <button onClick={() => setIsCreateModalOpen(false)} className="close-roster-btn">✕</button>
                            </div>
                            <div className="roster-body">
                                <div className="enrollment-form" style={{ flexDirection: 'column', gap: '15px' }}>
                                    <div>
                                        <label style={{ display: 'block', marginBottom: '5px', fontWeight: 'bold' }}>Course Code</label>
                                        <input
                                            type="text"
                                            placeholder="e.g. CSCI 1111"
                                            className="enrollment-input"
                                            style={{ width: '100%' }}
                                            value={newSectionNumber}
                                            onChange={e => setNewSectionNumber(e.target.value)}
                                        />
                                    </div>
                                    <div>
                                        <label style={{ display: 'block', marginBottom: '5px', fontWeight: 'bold' }}>Course Name</label>
                                        <input
                                            type="text"
                                            placeholder="e.g. Intro to Java"
                                            className="enrollment-input"
                                            style={{ width: '100%' }}
                                            value={newCourseName}
                                            onChange={e => setNewCourseName(e.target.value)}
                                        />
                                    </div>
                                    <button onClick={submitNewSection} className="add-student-btn" style={{ width: '100%', marginTop: '10px' }}>
                                        Create Class
                                    </button>
                                </div>
                                {createMsg && <p className={`roster-message ${createMsg.includes('Failed') ? 'error' : 'success'}`}>{createMsg}</p>}
                            </div>
                        </div>
                    </div>
                )}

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

                                {/* CSV Import Section */}
                                <div style={{ textAlign: 'center', marginTop: '10px', marginBottom: '10px', fontSize: '0.9em', borderTop: '1px solid #eee', borderBottom: '1px solid #eee', paddingTop: '10px', paddingBottom: '10px' }}>
                                    <p style={{ marginBottom: '5px' }}>Or import class roster (CSV)</p>
                                    <button
                                        className="enter-section-btn"
                                        style={{ fontSize: '0.85em', padding: '5px 10px', backgroundColor: '#666' }}
                                        onClick={() => csvInputRef.current?.click()}
                                    >
                                        <i className="fa-solid fa-file-csv"></i> Upload CSV
                                    </button>
                                    <input
                                        type="file"
                                        ref={csvInputRef}
                                        accept=".csv"
                                        style={{ display: 'none' }}
                                        onChange={handleCsvUpload}
                                    />
                                    <p style={{ fontSize: '0.75em', color: '#888', marginTop: '4px' }}>
                                        Headers: gwid, first_name, last_name, email
                                    </p>
                                </div>

                                {enrollMsg && (
                                    <p className={`roster-message ${enrollMsg.includes('added') || enrollMsg.includes('Import') ? 'success' : 'error'}`}>
                                        {enrollMsg}
                                    </p>
                                )}

                                {/* Student List */}
                                {rosterLoading ? <p>Loading...</p> : (
                                    <div className="student-list-container">
                                        {rosterStudents.length === 0 ? <p style={{ color: '#666' }}>No students enrolled.</p> : (
                                            <>
                                                {/* 1. RENDER TAs FIRST */}
                                                {rosterStudents.filter(s => s.role === 'ta').length > 0 && (
                                                    <>
                                                        <h4 style={{ margin: '10px 0 5px', color: '#d97706', fontSize: '0.9em', textTransform: 'uppercase' }}>Teaching Assistants</h4>
                                                        {rosterStudents.filter(s => s.role === 'ta').map(ta => (
                                                            <div key={ta.id} className="student-row" style={{ display: 'flex', alignItems: 'center', justifyContent: 'space-between', borderLeft: '3px solid #d97706', backgroundColor: '#fffbf0' }}>
                                                                <div>
                                                                    <span className="student-name" style={{ fontWeight: 'bold' }}>{ta.last_name}, {ta.first_name}</span>
                                                                    <span className="student-email" style={{ marginLeft: '10px', color: '#666', fontSize: '0.9em' }}>{ta.email}</span>
                                                                </div>

                                                                <div style={{ display: 'flex', alignItems: 'center', gap: '10px' }}>
                                                                    <span title="Teaching Assistant">👑</span>

                                                                    {/* DEMOTE BUTTON */}
                                                                    {user?.permissions.includes('roster:manage') && (
                                                                        <button
                                                                            className="icon-btn"
                                                                            title="Remove TA Status"
                                                                            onClick={() => handleDemoteStudent(ta.id)}
                                                                            style={{ background: 'none', border: 'none', cursor: 'pointer', color: '#c0392b', fontSize: '0.9em' }}
                                                                        >
                                                                            <i className="fa-solid fa-user-minus"></i>
                                                                        </button>
                                                                    )}
                                                                </div>
                                                            </div>
                                                        ))}
                                                    </>
                                                )}

                                                {/* 2. RENDER STUDENTS */}
                                                <h4 style={{ margin: '15px 0 5px', color: '#666', fontSize: '0.9em', textTransform: 'uppercase' }}>Students</h4>
                                                {rosterStudents.filter(s => s.role === 'student').map(student => (
                                                    <div key={student.id} className="student-row" style={{ display: 'flex', alignItems: 'center', justifyContent: 'space-between' }}>
                                                        <div>
                                                            <span className="student-name">{student.last_name}, {student.first_name}</span>
                                                            <span className="student-email" style={{ marginLeft: '10px', color: '#666', fontSize: '0.9em' }}>{student.email}</span>
                                                        </div>

                                                        {/* INSTRUCTOR ONLY ACTION */}
                                                        {user?.permissions.includes('roster:manage') && (
                                                            <button
                                                                className="icon-btn"
                                                                title="Promote to TA"
                                                                onClick={() => handlePromoteStudent(student.id)}
                                                                style={{ background: 'none', border: 'none', cursor: 'pointer', color: '#d97706' }}
                                                            >
                                                                <i className="fa-solid fa-crown"></i>
                                                            </button>
                                                        )}
                                                    </div>
                                                ))}
                                            </>
                                        )}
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