// frontend/app/src/pages/LogInPage.tsx

import React from 'react';
import { useNavigate } from 'react-router-dom';
import './LogInPage.css';

// SVG Icon for login
const UserIcon = () => (
    <svg width="60" height="60" viewBox="0 0 24 24" fill="none" stroke="#a0a0a0" strokeWidth="1" strokeLinecap="round" strokeLinejoin="round">
        <path d="M20 21v-2a4 4 0 0 0-4-4H8a4 4 0 0 0-4 4v2"></path>
        <circle cx="12" cy="7" r="4"></circle>
    </svg>
);

export const LogInPage = () => {
    const navigate = useNavigate();

    const handleLogin = (role: 'student' | 'instructor') => {
        // Store the role
        localStorage.setItem('userRole', role);
        
        // Navigate to appropriate page
        if (role === 'student') {
            navigate('/student');
        } else {
            navigate('/');
        }
    };

    return (
        <div className="login-container">
            <div className="content-card">
                <div className="login-card">
                    <UserIcon />
                    <h1>Welcome to Testing Facility</h1>
                    <p className="login-subtitle">Please select your role to continue</p>
                    
                    <div className="login-buttons">
                        <button 
                            className="btn btn-primary login-btn" 
                            onClick={() => handleLogin('student')}
                        >
                            Login as Student
                        </button>
                        <button 
                            className="btn btn-secondary login-btn" 
                            onClick={() => handleLogin('instructor')}
                        >
                            Login as Instructor
                        </button>
                    </div>
                </div>
            </div>
        </div>
    );
};

export default LogInPage;