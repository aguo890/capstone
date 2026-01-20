import React, { useState } from 'react';
import { useAuth } from '../context/AuthContext';
import './LoginPage.css';
import logo from '../assets/logobnb.png';

export const LoginPage = () => {
    const auth = useAuth();
    // Removed unused navigate hook (AuthContext handles routing now)

    // State
    const [identifier, setIdentifier] = useState(''); // Email or GWID
    const [password, setPassword] = useState('hardtoguesspassword');
    const [error, setError] = useState<string | null>(null);
    const [isLoading, setIsLoading] = useState(false);

    // 2FA State
    const [is2FAStep, setIs2FAStep] = useState(false);
    // const [otpCode, setOtpCode] = useState('');
    const [otpCode, setOtpCode] = useState(''); //Empty by default
    const [userEmail, setUserEmail] = useState(''); // Actual email from server (for OTP verification)


    // Step 1: Validate Username/Password via API (Handles Dev Bypass)
    const handleLoginStep1 = async (event: React.FormEvent) => {
        event.preventDefault();
        setError(null);
        setIsLoading(true);

        try {
            const response = await fetch('http://localhost:8000/api/auth/login', {
                method: 'POST',
                headers: { 'Content-Type': 'application/json' },
                body: JSON.stringify({ email: identifier, password }), // 'email' is the alias for identifier
            });

            const data = await response.json(); // Always parse JSON

            if (!response.ok) {
                throw new Error(data.detail || 'Invalid credentials');
            }

            // --- NEW: DEV MODE BYPASS CHECK ---
            // The dev bypass response from the server is now the full LoginPayload: { token, user }
            if (data.token && data.user) {
                console.log("DEV MODE: 2FA Bypassed. Finalizing login.");
                // Use the new, correct function from AuthContext
                auth.handleLoginSuccess(data);
            } else {
                // Production Flow: Credentials OK -> Show 2FA Screen
                // Store the actual email from server for OTP verification
                if (data.email) {
                    setUserEmail(data.email);
                }
                setIsLoading(false);
                setIs2FAStep(true);
            }

        } catch (err: any) {
            setIsLoading(false);
            const msg = err.message || 'Login failed. Please check your credentials.';
            setError(msg);
        }
    };

    // Step 2: Validate Code, THEN update Global State & Redirect
    const handleLoginStep2 = async (event: React.FormEvent) => {
        event.preventDefault();
        setError(null);
        setIsLoading(true);

        try {
            // Updated to modular path: /api/auth/verify-otp
            // Use userEmail (actual email from server) for OTP verification
            const resp = await fetch('http://localhost:8000/api/auth/verify-otp', {
                method: 'POST',
                headers: { 'Content-Type': 'application/json' },
                body: JSON.stringify({ email: userEmail, otp: otpCode })
            });

            const loginPayload = await resp.json(); // The payload is { token, user }

            if (!resp.ok) {
                // Use the detail from the payload, or a default message
                throw new Error(loginPayload.detail || 'Invalid OTP code.');
            }

            // Use the new, correct function from AuthContext to set the global state
            auth.handleLoginSuccess(loginPayload);

        } catch (err: any) {
            setError(err.message);
        } finally {
            setIsLoading(false);
        }
    };


    // Grid Helper
    const tiles = Array.from({ length: 2000 }); // Reduced count slightly for half-width

    return (
        <div className="split-screen-container">
            {/* --- LEFT PANE: INFO & WELCOME --- */}
            <div className="left-info-pane">
                <div className="info-content">
                    <h1>Academic Test Facility</h1>
                    <h3>Secure Testing Environment</h3>
                    <hr />
                    <p>
                        Welcome to the JEGA Capstone Simulation Lab.
                        This facility is monitored for academic integrity.
                    </p>
                    <p>
                        <strong>Operating Hours:</strong> 24/7 Access<br />
                        <strong>Support:</strong> it-support@gwu.edu
                    </p>
                    <div className="info-footer">
                        &copy; 2025 George Washington University
                    </div>
                </div>
            </div>

            {/* --- RIGHT PANE: LOGIN FORM --- */}
            <div className="right-login-pane">
                {/* Background Grid (Scoped to Right Pane) */}
                <div className="tile-grid">
                    {tiles.map((_, index) => (
                        <div key={index} className="tile"></div>
                    ))}
                </div>

                <div className="login-box">
                    <img src={logo} alt="Academic Test Facility Logo" className="login-logo" />

                    {!is2FAStep ? (
                        // --- VIEW 1: STANDARD LOGIN ---
                        <div>
                            <h2>Academic Test Facility</h2>
                            <p>Student & Instructor Login</p>
                            <form onSubmit={handleLoginStep1} className="login-form">
                                <div className="input-group">
                                    <label htmlFor="email">Email or GWID</label>
                                    <input
                                        type="text"
                                        id="email"
                                        placeholder="GWID (G...) or Email"
                                        value={identifier}
                                        onChange={(e) => setIdentifier(e.target.value)}
                                        required
                                    />
                                </div>
                                <div className="input-group">
                                    <label htmlFor="password">Password</label>
                                    <input
                                        type="password"
                                        id="password"
                                        placeholder="Enter your password"
                                        value={password}
                                        onChange={(e) => setPassword(e.target.value)}
                                        required
                                    />
                                </div>

                                {error && <p className="error-message" style={{ color: 'red', textAlign: 'center' }}>{error}</p>}

                                <button type="submit" className="login-button" disabled={isLoading}>
                                    {isLoading ? 'Verifying...' : 'Sign In'}
                                </button>

                                <div className="forgot-password-link">
                                    <a href="/forgot-password">Forgot your password?</a>
                                </div>
                            </form>
                        </div>
                    ) : (
                        // --- VIEW 2: MICROSOFT/GW STYLE 2FA ---
                        <div className="gw-2fa-container">
                            <div className="current-email">{userEmail || identifier}</div>
                            <h2>Enter your verification code</h2>

                            <div className="auth-instruction">
                                {/* Using a unicode Key symbol to mimic the keypad icon */}
                                <div className="auth-icon">&#128290;</div>
                                <p>Enter the code displayed in the email sent to: {userEmail}</p>
                            </div>

                            <form onSubmit={handleLoginStep2}>
                                <input
                                    type="text"
                                    className="microsoft-input"
                                    placeholder="Code"
                                    value={otpCode}
                                    onChange={(e) => setOtpCode(e.target.value)}
                                    autoFocus
                                />

                                {error && <div style={{ color: '#e00', fontSize: '0.9rem', marginBottom: '15px' }}>{error}</div>}

                                {/* Footer Row: Back on Left, Verify on Right */}
                                <div className="button-row">
                                    <button
                                        type="button"
                                        className="back-btn-text"
                                        onClick={(e) => {
                                            e.preventDefault();
                                            setIs2FAStep(false);
                                            setError(null);
                                        }}
                                    >
                                        Back
                                    </button>

                                    <button type="submit" className="verify-btn">
                                        Verify
                                    </button>
                                </div>
                            </form>
                        </div>
                    )}
                </div>
            </div>
        </div>
    );
}