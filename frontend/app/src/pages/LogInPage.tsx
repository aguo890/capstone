// frontend/app/src/pages/LogInPage.tsx

import React, { useState } from 'react';
import { useNavigate } from 'react-router-dom';
import axios from 'axios';
import './LogInPage.css'; 

const API_BASE_URL = 'http://localhost:8000';

export const LogInPage = () => {
    const [email, setEmail] = useState('');
    const [password, setPassword] = useState('');
    const [error, setError] = useState<string | null>(null);
    const [isLoading, setIsLoading] = useState(false);

    const navigate = useNavigate();

    const handleSubmit = async (e: React.FormEvent) => {
        e.preventDefault();
        setError(null);
        setIsLoading(true);

        try {
            const response = await axios.post(`${API_BASE_URL}/api/login`, {
                email,
                password,
            });


            // Check if we got valid user data back
            const user = response.data;
            
            if (user && user.user_id && user.user_type) {
                console.log("Authentication successful! User type:", user.user_type);
                // Successfully authenticated
                localStorage.setItem('user', JSON.stringify(user));
                
                // Redirect based on user_type
                if (user.user_type === 'student') {
                    navigate('/student');
                } else if (user.user_type === 'instructor') {
                    navigate('/');
                }
            } else {
                // Backend returned 200 but no valid user data
                setError('Invalid email or password.');
            }
        } catch (err: any) {
            
            // Handle different error scenarios
            if (err.response) {
                // Server responded with error status
                const msg = err.response?.data?.detail || 'Invalid email or password.';
                setError(msg);
            } else if (err.request) {
                // Request made but no response
                setError('Cannot connect to server. Please try again.');
            } else {
                // Something else happened
                setError('An unexpected error occurred.');
            }
        } finally {
            setIsLoading(false);
        }
    };

    return (
        <div className="login-container">
            <div className="login-card">
                <h2>Sign In</h2>
                <form onSubmit={handleSubmit}>
                    <div className="form-group">
                        <label htmlFor="email">Email</label>
                        <input
                            id="email"
                            type="email"
                            placeholder="example@domain.com"
                            value={email}
                            onChange={(e) => setEmail(e.target.value)}
                            required
                        />
                    </div>

                    <div className="form-group">
                        <label htmlFor="password">Password</label>
                        <input
                            id="password"
                            type="password"
                            placeholder="Enter your password"
                            value={password}
                            onChange={(e) => setPassword(e.target.value)}
                            required
                        />
                    </div>

                    {error && <p className="error-message">{error}</p>}

                    <button type="submit" className="btn btn-primary" disabled={isLoading}>
                        {isLoading ? 'Logging in...' : 'Login'}
                    </button>
                </form>
            </div>
        </div>
    );
};

export default LogInPage;