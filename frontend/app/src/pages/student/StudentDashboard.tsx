import React from 'react';
import { useNavigate } from 'react-router-dom';
import { useAuth } from '../../context/AuthContext';

const StudentDashboard = () => {
    const { user } = useAuth();
    const navigate = useNavigate();

    return (
        <div className="dashboard-container" style={{ padding: '40px', maxWidth: '1200px', margin: '0 auto' }}>

            {/* Header Section */}
            <header style={{ marginBottom: '40px', borderBottom: '1px solid #eee', paddingBottom: '20px' }}>
                <h1 style={{ fontSize: '2.5rem', color: '#333', marginBottom: '10px' }}>Student Terminal</h1>
                <p style={{ color: '#666', fontSize: '1.1rem' }}>
                    Welcome back, <strong>{user?.first_name} {user?.last_name}</strong>.
                </p>
            </header>

            {/* Main Action Grid */}
            <div style={{ display: 'grid', gridTemplateColumns: 'repeat(auto-fit, minmax(300px, 1fr))', gap: '30px' }}>

                {/* Card 1: File Submissions */}
                <div
                    className="dashboard-card"
                    // onClick={() => navigate('/submitted-files')}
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
                        Upload your lab reports, configurations, and logs. View feedback on previous submissions.
                    </p>
                </div>

                {/* Card 2: Lab Resources (Mockup) */}
                <div
                    className="dashboard-card"
                    // onClick={() => navigate('/resources')}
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
                        Access PDF manuals, network topologies, and starter code. (Locked by Instructor)
                    </p>
                </div>

            </div>
        </div>
    );
};

export default StudentDashboard;