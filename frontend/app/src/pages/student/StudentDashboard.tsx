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
    // Add these fields if available in API response
    subject?: string;
    crn?: string;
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
                console.log('API Response:', response.data); // Log to check structure
                setSections(response.data);
            } catch (err) {
                console.error("Failed to load sections", err);
            } finally {
                setLoading(false);
            }
        };
        fetchSections();
    }, [user]);

    // Helper function to extract subject from course_name or use provided subject
    const getFormattedHeader = (section: Section): string => {
        // Use subject from API response
        if (section.subject && section.subject.trim() !== '') {
            return `${section.subject}-${section.section_number}`;
        }
        // Fallback during transition
        return `Section ${section.section_number}`;
    };

    // Helper function to get clean course name (without subject code)
    const getCleanCourseName = (courseName: string) => {
        // Remove subject code prefix if present
        return courseName.replace(/^[A-Z]+\s*\d+\s*[-–]\s*/, '');
    };

    const handleSwitchContext = (section: Section) => {
        // 1. Set Global Client State with formatted name
        localStorage.setItem('activeSectionId', section.section_id.toString());
        localStorage.setItem('activeCourseName', getFormattedHeader(section));

        // 2. Dispatch Event so Sidebar updates immediately
        window.dispatchEvent(new Event("section-change"));

        // 3. Update local state to trigger UI refresh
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
                                <h3>{getFormattedHeader(activeSectionData)}</h3>
                                <span className="active-badge">SELECTED</span>
                            </div>
                            <p className="course-name">{getCleanCourseName(activeSectionData.course_name)}</p>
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
                    {/* <p style={{ marginBottom: '20px', color: '#666' }}>
                        Select a course below to view its files and submit work.
                    </p> */}

                    <div className="sections-grid intro-sequence">
                        {availableSections.map(section => (
                            <div key={section.section_id} className="section-card">
                                <div className="section-card-header">
                                    <h3>{getFormattedHeader(section)}</h3>
                                </div>
                                <p className="course-name">{getCleanCourseName(section.course_name)}</p>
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