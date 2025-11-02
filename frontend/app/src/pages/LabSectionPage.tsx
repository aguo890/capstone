import React from 'react';
import './LabSectionPage.css';

// Mock data for the instructor's lab sections
const labSections = [
    {
        id: 1,
        courseCode: 'CS 101',
        sectionNumber: 12,
        courseName: 'Introduction to Computer Science',
        studentCount: 30,
        isActive: true, // This indicates the section the instructor is "currently in"
    },
    {
        id: 2,
        courseCode: 'CS 101',
        sectionNumber: 11,
        courseName: 'Introduction to Computer Science',
        studentCount: 28,
        isActive: false,
    },
    {
        id: 3,
        courseCode: 'CS 211',
        sectionNumber: 3,
        courseName: 'Data Structures and Algorithms',
        studentCount: 25,
        isActive: false,
    },
];

export const LabSectionPage = () => {
    const currentSection = labSections.find(section => section.isActive);
    const otherSections = labSections.filter(section => !section.isActive);

    // Create a ref for the hidden file input element
    const fileInputRef = React.useRef<HTMLInputElement>(null);

    // This function will be triggered when the "Create New Section" card is clicked
    const handleCreateSectionClick = () => {
        fileInputRef.current?.click();
    };

    // This function handles the file selection logic
    const handleFileChange = (event: React.ChangeEvent<HTMLInputElement>) => {
        const file = event.target.files?.[0];
        if (file) {
            // In a real application, you would handle the file upload here.
            // For this mockup, we'll just show an alert.
            alert(`File selected: ${file.name}. \n\nIn a real app, this would be uploaded and processed.`);
        }
    };


    return (
        <div className="lab-sections-container">
            <header className="lab-sections-header">
                <h1>Course Sections</h1>
                <p>Select a section to view its dashboard, student activity, and submissions.</p>
            </header>

            {currentSection && (
                <div className="current-section-container">
                    <h2>Current Active Section</h2>
                    <div className="section-card active">
                        <div className="section-card-header">
                            <h3>{currentSection.courseCode} - Section {currentSection.sectionNumber}</h3>
                            <span className="active-badge">ACTIVE</span>
                        </div>
                        <p className="course-name">{currentSection.courseName}</p>
                        <div className="section-details">
                            <span>{currentSection.studentCount} Students</span>
                        </div>
                    </div>
                </div>
            )}

            <div className="other-sections-container">
                <h2>Other Available Sections</h2>
                <div className="sections-grid">
                    {/* Maps over the existing "other" sections */}
                    {otherSections.map(section => (
                        <div key={section.id} className="section-card">
                            <div className="section-card-header">
                                <h3>{section.courseCode} - Section {section.sectionNumber}</h3>
                            </div>
                            <p className="course-name">{section.courseName}</p>
                            <div className="section-details">
                                <span>{section.studentCount} Students</span>
                                <button className="enter-section-btn">Enter Section</button>
                            </div>
                        </div>
                    ))}

                    {/* NEW: Card for creating a new section via CSV upload */}
                    <div className="section-card create-section-card" onClick={handleCreateSectionClick}>
                        <div className="create-section-content">
                            <div className="upload-icon">
                                <i className="fa-solid fa-cloud-arrow-up"></i>
                            </div>
                            <h4>Create New Section</h4>
                            <p className="upload-prompt">Click to upload a CSV</p>
                            <p className="csv-format-info">course_code,course_name,section_number</p>

                            {/* This input is hidden but can be triggered programmatically */}
                            <input
                                type="file"
                                ref={fileInputRef}
                                onChange={handleFileChange}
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