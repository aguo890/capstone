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
    instructor_id: number;
    student_count: number; // <--- 1. ADDED THIS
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

                const response = await axios.get<SectionResponse>(
                    `http://localhost:8000/api/sections/${user.user_id}`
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

    const activeSectionData = sections.find(s => s.section_id === activeId);
    const availableSections = sections.filter(s => s.section_id !== activeId);

    if (loading) return <div className="p-10">Loading your courses...</div>;
    if (error) return <div className="p-10 text-red-600">{error}</div>;

    return (
        <div className="course-sections-container">
            <header className="course-sections-header">
                <h1>Course Sections</h1>
                <p>Welcome back, {user?.first_name}. Select a section to set as active.</p>
            </header>

            {activeSectionData && (
                <div className="current-section-container">
                    <h2>In Progress</h2>
                    <div className="section-card active"
                        key={activeSectionData.section_id}
                    >
                        <div className="section-card-header">
                            <h3>{activeSectionData.section_number}</h3>
                            <span className="active-badge">LIVE</span>
                        </div>
                        <p className="course-name">{activeSectionData.course_name}</p>
                        <div className="section-details">
                            {/* Uses nowrap so it never breaks line */}
                            <span style={{ whiteSpace: "nowrap" }}>
                                <strong>{activeSectionData.student_count}</strong> Students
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
                                {/* 3. UPDATE DISPLAY HERE */}
                                <span>{section.student_count} Students</span>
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
                            <div className="upload-icon">
                                <i className="fa-solid fa-cloud-arrow-up"></i>
                            </div>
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
        </div>
    );
};