// frontend/app/src/pages/LabSectionPage.tsx

import React, { useEffect, useState } from 'react';
import axios from 'axios';
import { useAuth } from '../context/AuthContext';
import { useNavigate } from 'react-router-dom';
import './LabSectionPage.css';
import { RosterModal } from '../components/RosterModal';

interface Section {
    section_id: number;
    course_name: string;
    section_number: string;
    instructor_id: string;
    student_count: number;
}

interface SectionResponse {
    instructor_id: string;
    sections: Section[];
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

    // --- Create Section Modal State ---
    const [isCreateModalOpen, setIsCreateModalOpen] = useState(false);
    const [newCourseName, setNewCourseName] = useState("");
    const [newSectionNumber, setNewSectionNumber] = useState("");
    const [createMsg, setCreateMsg] = useState("");

    // --- Roster Modal State ---
    const [rosterSectionId, setRosterSectionId] = useState<number | null>(null);

    // 1. Initial Fetch
    useEffect(() => {
        const fetchSections = async () => {
            if (!user) return;
            try {
                setLoading(true);
                const storedId = localStorage.getItem('activeSectionId');
                if (storedId) setActiveId(parseInt(storedId));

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

    // 2. Refresher Callback (Passed to RosterModal)
    const refreshSections = async () => {
        if (!user) return;
        try {
            const response = await axios.get<SectionResponse>(
                `http://localhost:8000/api/sections/${user.gwid}`
            );
            setSections(response.data.sections);
        } catch (err) {
            console.error("Failed to refresh sections", err);
        }
    };

    // --- Actions ---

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
    };

    const navigateToDashboard = (id: number) => {
        const targetSection = sections.find(s => s.section_id === id);
        if (targetSection) {
            localStorage.setItem('activeCourseName', targetSection.section_number);
            localStorage.setItem('activeSectionId', id.toString());
        }
        navigate(`/lab-overview/${id}`);
    };

    // Simplified Roster Handler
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

                {/* --- ROSTER MODAL (REFACTORED) --- */}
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