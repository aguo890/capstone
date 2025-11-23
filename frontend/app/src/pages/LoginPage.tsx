import React, { useState } from 'react';
import { useAuth } from '../context/AuthContext';
import { useNavigate } from 'react-router-dom';
import './LoginPage.css';
import logo from '../assets/logobnb.png';

export const LoginPage = () => {
    const auth = useAuth();
    const navigate = useNavigate();

    // State
    const [email, setEmail] = useState('');
    const [password, setPassword] = useState('hardtoguesspassword');
    const [error, setError] = useState<string | null>(null);
    const [isLoading, setIsLoading] = useState(false);

    // 2FA State
    const [is2FAStep, setIs2FAStep] = useState(false);
    // const [otpCode, setOtpCode] = useState('');
    const [otpCode, setOtpCode] = useState('123456'); // Pre-fill for demo purposes


    // Step 1: Validate Username/Password via API (Bypasses Global State)
    const handleLoginStep1 = async (event: React.FormEvent) => {
        event.preventDefault();
        setError(null);
        setIsLoading(true);


        try {
            // Check credentials directly against backend
            const response = await fetch('http://localhost:8000/api/login', {
                method: 'POST',
                headers: { 'Content-Type': 'application/json' },
                body: JSON.stringify({ email, password }),
            });

            if (!response.ok) {
                const data = await response.json();
                throw new Error(data.detail || 'Invalid credentials');
            }

            // Credentials OK -> Show 2FA Screen (Do not redirect yet)
            setIsLoading(false);
            setIs2FAStep(true);

        } catch (err: any) {
            setIsLoading(false);
            const msg = err.message || 'Login failed. Please check your credentials.';
            setError(msg);
        }
    };

    // Step 2: Validate Code, THEN update Global State & Redirect
    const handleLoginStep2 = async (event: React.FormEvent) => {
        event.preventDefault();
        setIsLoading(true);



        // MOCK VERIFICATION: For demo, we accept '123456'
        if (otpCode === '123456') {
            try {
                // NOW we call the context login to set the global user state
                await auth.login(email, password);

                // Navigate based on Role
                const storedUser = localStorage.getItem('user');
                const userObj = storedUser ? JSON.parse(storedUser) : null;

                // --- NEW: Save Formatted Name for Sidebar ---
                if (userObj) {
                    const prefix = userObj.user_type === 'instructor' ? 'Instructor:' : 'Student:';
                    const fullName = `${prefix} ${userObj.first_name} ${userObj.last_name}`;
                    localStorage.setItem('userName', fullName);
                }
                // --------------------------------------------

                if (userObj?.user_type === 'student') {
                    navigate('/student/dashboard');
                } else {
                    navigate('/course-sections');
                }

            } catch (e) {
                setIsLoading(false);
                setError("System error finishing login.");
            }
        } else {
            setIsLoading(false);
            setError("Invalid Authentication Code.");
        }
    };

    // Grid Helper
    const tiles = Array.from({ length: 3000 });

    return (
        <div className="login-container">
            {/* Background Grid */}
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
                                <label htmlFor="email">Email</label>
                                <input
                                    type="email"
                                    id="email"
                                    placeholder="UserId@gwu.edu"
                                    value={email}
                                    onChange={(e) => setEmail(e.target.value)}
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
                        </form>
                    </div>
                ) : (
                    // --- VIEW 2: MICROSOFT/GW STYLE 2FA ---
                    <div className="gw-2fa-container">
                        <div className="current-email">{email}</div>
                        <h2>Enter code: 123456 </h2>

                        <div className="auth-instruction">
                            {/* Using a unicode Key symbol to mimic the keypad icon */}
                            <div className="auth-icon">&#128290;</div>
                            <p>Enter the code displayed in the authenticator app on your mobile device</p>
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
        </div >
    );
}