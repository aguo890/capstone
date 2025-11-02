// frontend/app/src/pages/LoginPage.tsx
import React from 'react';
import { useNavigate } from 'react-router-dom';
import './LoginPage.css';
import logo from '../assets/logobnb.png'; // Using the bnb logo

export const LoginPage = () => {
    const navigate = useNavigate();

    const handleLogin = (event: React.FormEvent) => {
        event.preventDefault();
        // In a real app, you'd perform authentication here.
        // For this mockup, we'll navigate directly to the dashboard's default page.
        navigate('/lab-sections');
    };

    return (
        <div className="login-container">
            <div className="login-box">
                <img src={logo} alt="Academic Test Facility Logo" className="login-logo" />
                <h2>Instructor Portal</h2>
                <p>Please sign in to continue</p>
                <form onSubmit={handleLogin} className="login-form">
                    <div className="input-group">
                        <label htmlFor="email">Email</label>
                        <input type="email" id="email" defaultValue="instructor@gwu.edu" required />
                    </div>
                    <div className="input-group">
                        <label htmlFor="password">Password</label>
                        <input type="password" id="password" defaultValue="passwordisthecool" required />
                    </div>
                    <button type="submit" className="login-button">Sign In</button>
                </form>
            </div>
        </div>
    );
};