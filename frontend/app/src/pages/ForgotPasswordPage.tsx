import React, { useState } from 'react';
import { Link } from 'react-router-dom';
import api from '../api/axiosConfig';
import './PasswordReset.css';
import logo from '../assets/logobnb.png';

export const ForgotPasswordPage = () => {
    const [email, setEmail] = useState('');
    const [error, setError] = useState<string | null>(null);
    const [success, setSuccess] = useState<string | null>(null);
    const [isLoading, setIsLoading] = useState(false);

    const handleSubmit = async (event: React.FormEvent) => {
        event.preventDefault();
        setError(null);
        setSuccess(null);
        setIsLoading(true);

        try {
            // Call the backend password reset request endpoint
            const response = await api.post('http://localhost:8000/api/auth/request-reset', { email });

            if (response.data.success) {
                setSuccess('Password reset link has been sent to your email.');
                setEmail(''); // Clear the form
            }
        } catch (err: any) {
            const message = err.response?.data?.detail ||
                err.response?.data?.message ||
                'Failed to send reset email. Please try again.';
            setError(message);
        } finally {
            setIsLoading(false);
        }
    };

    // Grid Helper
    const tiles = Array.from({ length: 2000 });

    return (
        <div className="split-screen-container">
            {/* LEFT PANE: INFO & WELCOME */}
            <div className="left-info-pane">
                <div className="info-content">
                    <h1>Password Recovery</h1>
                    <h3>Reset Your Password</h3>
                    <hr />
                    <p>
                        Enter your email address and we'll send you instructions
                        to reset your password.
                    </p>
                    <p>
                        <strong>Need Help?</strong><br />
                        Contact it-support@gwu.edu
                    </p>
                    <div className="info-footer">
                        &copy; 2025 George Washington University
                    </div>
                </div>
            </div>

            {/* RIGHT PANE: RESET REQUEST FORM */}
            <div className="right-login-pane">
                {/* Background Grid */}
                <div className="tile-grid">
                    {tiles.map((_, index) => (
                        <div key={index} className="tile"></div>
                    ))}
                </div>

                <div className="login-box">
                    <img src={logo} alt="Academic Test Facility Logo" className="login-logo" />
                    <h2>Forgot Your Password?</h2>
                    <p>Enter your email to receive reset instructions</p>

                    <form onSubmit={handleSubmit} className="login-form">
                        <div className="input-group">
                            <label htmlFor="email">Email Address</label>
                            <input
                                type="email"
                                id="email"
                                placeholder="your.email@gwu.edu"
                                value={email}
                                onChange={(e) => setEmail(e.target.value)}
                                required
                                autoFocus
                            />
                        </div>

                        {error && <p className="error-message">{error}</p>}
                        {success && <p className="success-message">{success}</p>}

                        <button type="submit" className="login-button" disabled={isLoading}>
                            {isLoading ? 'Sending...' : 'Send Reset Link'}
                        </button>

                        <div className="forgot-password-link" style={{ marginTop: '1rem' }}>
                            <Link to="/">Back to Login</Link>
                        </div>
                    </form>
                </div>
            </div>
        </div>
    );
};
