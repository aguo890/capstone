import React, { useEffect, useState } from 'react';
import axios from 'axios';
import { useAuth } from '../../context/AuthContext';
import { useNavigate } from 'react-router-dom';
import '../LabSectionPage.css';

interface Section {
    section_id: number;
    course_name: string;
    section_number: string;
    instructor_first: string;
    instructor_last: string;
}

const StudentDashboard = () => {
    const { user } = useAuth();
    const navigate = useNavigate();
    const [sections, setSections] = useState<Section[]>([]);
    const [loading, setLoading] = useState<boolean>(true);
    const [activeId, setActiveId] = useState<number | null>(null);

    useEffect(() => {
        const fetchSections = async () => {
            if (!user?.gwid) return;
            try {
                setLoading(true);
                const storedId = localStorage.getItem('activeSectionId');
                if (storedId) setActiveId(parseInt(storedId));

                const response = await axios.get(`http://localhost:8000/api/student/${user.gwid}/sections`);
                setSections(response.data);
            } catch (err) {
                console.error("Failed to load sections", err);
            } finally {
                setLoading(false);
            }
        };
        fetchSections();
    }, [user]);

    const handleSwitchContext = (section: Section) => {
        // 1. Set Global Client State
        localStorage.setItem('activeSectionId', section.section_id.toString());
        localStorage.setItem('activeCourseName', section.section_number);

        // 2. Dispatch Event so Sidebar updates immediately
        window.dispatchEvent(new Event("section-change"));

        // 3. Update local state to trigger UI refresh (Moves card to top, does NOT navigate)
        setActiveId(section.section_id);
    };

    // Calculate Active vs Available
    const activeSectionData = sections.find(s => s.section_id === activeId);
    const availableSections = sections.filter(s => s.section_id !== activeId);

    if (loading) return <div className="p-10">Loading...</div>;

    return (
        <div className="course-sections-container">
            <div className="content-card">

                {/* 1. Active Section (Top Hero Card) */}
                {activeSectionData && (
                    <div className="current-section-container">
                        <h2>Current Session</h2>
                        <div className="section-card active" key={activeSectionData.section_id}>
                            <div className="section-card-header">
                                <h3>{activeSectionData.section_number}</h3>
                                <span className="active-badge">SELECTED</span>
                            </div>
                            <p className="course-name">{activeSectionData.course_name}</p>
                            <div className="section-details">
                                <span>
                                    <i className="fa-solid fa-chalkboard-user"></i> Prof. {activeSectionData.instructor_last}
                                </span>
                                <button
                                    className="enter-section-btn live-btn"
                                    onClick={() => navigate('/student/files')}
                                >
                                    Enter Class
                                </button>
                            </div>
                        </div>
                    </div>
                )}

                {/* 2. Available Sections Grid */}
                <div className="other-sections-container">
                    <h2>{activeSectionData ? "Switch Class" : "Select a Class"}</h2>
                    <p style={{ marginBottom: '20px', color: '#666' }}>
                        Select a course below to view its files and submit work.
                    </p>

                    <div className="sections-grid intro-sequence">
                        {availableSections.map(section => (
                            <div key={section.section_id} className="section-card">
                                <div className="section-card-header">
                                    <h3>{section.section_number}</h3>
                                </div>
                                <p className="course-name">{section.course_name}</p>
                                <div className="section-details">
                                    <span>
                                        Prof. {section.instructor_last}
                                    </span>
                                    <button
                                        className="enter-section-btn"
                                        onClick={() => handleSwitchContext(section)}
                                    >
                                        Set Active
                                    </button>
                                </div>
                            </div>
                        ))}

                        {sections.length === 0 && (
                            <p style={{ fontStyle: 'italic', color: '#999' }}>You are not enrolled in any lab sections.</p>
                        )}
                    </div>
                </div>
            </div>
        </div>
    );
};

export default StudentDashboard;