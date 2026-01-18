import React from 'react';
import { useParams, useNavigate } from 'react-router-dom';
import { useAuth } from '../../context/AuthContext';

const StudentCourseView = () => {
    const { sectionId } = useParams(); // URL Parameter
    const { user } = useAuth();
    const navigate = useNavigate();

    // Retrieve active course name for display, similar to how Instructors see it
    const courseName = localStorage.getItem('activeCourseName') || `Section ${sectionId}`;

    return (
        <div className="dashboard-container" style={{ padding: '40px', maxWidth: '1200px', margin: '0 auto' }}>

            {/* Header with Back Button */}
            <header style={{ marginBottom: '40px', borderBottom: '1px solid #eee', paddingBottom: '20px' }}>
                <button
                    onClick={() => navigate('/student-dashboard')}
                    style={{ marginBottom: '10px', background: 'none', border: 'none', color: '#666', cursor: 'pointer', display: 'flex', alignItems: 'center', gap: '5px' }}
                >
                    <i className="fa-solid fa-arrow-left"></i> Back to Course List
                </button>
                <h1 style={{ fontSize: '2.5rem', color: '#333', marginBottom: '5px' }}>{courseName}</h1>
                <p style={{ color: '#666', fontSize: '1.1rem' }}>
                    Student Terminal &bull; <strong>{user?.first_name} {user?.last_name}</strong>
                </p>
            </header>

            {/* Main Action Grid */}
            <div style={{ display: 'grid', gridTemplateColumns: 'repeat(auto-fit, minmax(300px, 1fr))', gap: '30px' }}>

                {/* Card 1: File Submissions */}
                <div
                    className="dashboard-card"
                    onClick={() => navigate(`/student/course/${sectionId}/files`)} // Future Route
                    style={{
                        backgroundColor: 'white',
                        padding: '30px',
                        borderRadius: '12px',
                        boxShadow: '0 4px 12px rgba(0,0,0,0.1)',
                        cursor: 'pointer',
                        transition: 'transform 0.2s',
                        borderLeft: '5px solid #6c5ce7'
                    }}
                    onMouseOver={(e) => e.currentTarget.style.transform = 'translateY(-5px)'}
                    onMouseOut={(e) => e.currentTarget.style.transform = 'translateY(0)'}
                >
                    <div style={{ display: 'flex', alignItems: 'center', marginBottom: '15px' }}>
                        <i className="fa-solid fa-cloud-arrow-up" style={{ fontSize: '24px', color: '#6c5ce7', marginRight: '15px' }}></i>
                        <h2 style={{ margin: 0, fontSize: '1.4rem' }}>File Submissions</h2>
                    </div>
                    <p style={{ color: '#666', lineHeight: '1.5' }}>
                        Upload your lab reports and view feedback for <strong>{courseName}</strong>.
                    </p>
                </div>

                {/* Card 2: Lab Resources */}
                <div
                    className="dashboard-card"
                    // onClick={() => navigate(`/student/course/${sectionId}/resources`)}
                    style={{
                        backgroundColor: 'white',
                        padding: '30px',
                        borderRadius: '12px',
                        boxShadow: '0 4px 12px rgba(0,0,0,0.1)',
                        cursor: 'pointer',
                        transition: 'transform 0.2s',
                        borderLeft: '5px solid #00b894'
                    }}
                    onMouseOver={(e) => e.currentTarget.style.transform = 'translateY(-5px)'}
                    onMouseOut={(e) => e.currentTarget.style.transform = 'translateY(0)'}
                >
                    <div style={{ display: 'flex', alignItems: 'center', marginBottom: '15px' }}>
                        <i className="fa-solid fa-book" style={{ fontSize: '24px', color: '#00b894', marginRight: '15px' }}></i>
                        <h2 style={{ margin: 0, fontSize: '1.4rem' }}>Lab Resources</h2>
                    </div>
                    <p style={{ color: '#666', lineHeight: '1.5' }}>
                        Access PDF manuals and starter code for <strong>{courseName}</strong>.
                    </p>
                </div>

            </div>
        </div>
    );
};

export default StudentCourseView;