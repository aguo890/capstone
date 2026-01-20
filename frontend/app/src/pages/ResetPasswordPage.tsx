import React, { useState, useEffect } from 'react';
import { useNavigate, useSearchParams } from 'react-router-dom';
import api from '../api/axiosConfig';
import './PasswordReset.css';
import logo from '../assets/logobnb.png';

export const ResetPasswordPage = () => {
    const [searchParams] = useSearchParams();
    const navigate = useNavigate();

    const [token, setToken] = useState<string | null>(null);
    const [newPassword, setNewPassword] = useState('');
    const [confirmPassword, setConfirmPassword] = useState('');
    const [error, setError] = useState<string | null>(null);
    const [success, setSuccess] = useState<string | null>(null);
    const [isLoading, setIsLoading] = useState(false);

    // Password strength indicators
    const [passwordStrength, setPasswordStrength] = useState({
        length: false,
        uppercase: false,
        lowercase: false,
        number: false,
        special: false
    });

    // Extract token from URL on component mount
    useEffect(() => {
        const tokenFromUrl = searchParams.get('token');
        if (!tokenFromUrl) {
            setError('Invalid or missing reset token. Please request a new password reset link.');
        } else {
            setToken(tokenFromUrl);
        }
    }, [searchParams]);

    // Validate password strength in real-time
    useEffect(() => {
        setPasswordStrength({
            length: newPassword.length >= 8,
            uppercase: /[A-Z]/.test(newPassword),
            lowercase: /[a-z]/.test(newPassword),
            number: /[0-9]/.test(newPassword),
            special: /[!@#$%^&*(),.?":{}|<>]/.test(newPassword)
        });
    }, [newPassword]);

    const isPasswordValid = () => {
        return Object.values(passwordStrength).every(v => v === true);
    };

    const handleSubmit = async (event: React.FormEvent) => {
        event.preventDefault();
        setError(null);
        setSuccess(null);

        // Validation
        if (!token) {
            setError('Invalid reset token.');
            return;
        }

        if (!isPasswordValid()) {
            setError('Password does not meet all requirements.');
            return;
        }

        if (newPassword !== confirmPassword) {
            setError('Passwords do not match.');
            return;
        }

        setIsLoading(true);

        try {
            // Call the backend password reset endpoint
            const response = await api.post('http://localhost:8000/api/auth/reset-password', {
                token,
                new_password: newPassword,
            });

            if (response.data.success) {
                setSuccess('Password reset successful! Redirecting to login...');
                // Redirect to login after 2 seconds
                setTimeout(() => {
                    navigate('/');
                }, 2000);
            }
        } catch (err: any) {
            const message = err.response?.data?.detail ||
                err.response?.data?.message ||
                'Failed to reset password. Please try again or request a new reset link.';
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
                    <h1>Reset Password</h1>
                    <h3>Create a New Password</h3>
                    <hr />
                    <p>
                        Choose a strong password to protect your account.
                        Your new password must meet all security requirements.
                    </p>
                    <p>
                        <strong>Security Tips:</strong><br />
                        Use a mix of letters, numbers, and symbols.<br />
                        Avoid common words or personal information.
                    </p>
                    <div className="info-footer">
                        &copy; 2025 George Washington University
                    </div>
                </div>
            </div>

            {/* RIGHT PANE: PASSWORD RESET FORM */}
            <div className="right-login-pane">
                {/* Background Grid */}
                <div className="tile-grid">
                    {tiles.map((_, index) => (
                        <div key={index} className="tile"></div>
                    ))}
                </div>

                <div className="login-box">
                    <img src={logo} alt="Academic Test Facility Logo" className="login-logo" />
                    <h2>Create New Password</h2>
                    <p>Enter your new password below</p>

                    <form onSubmit={handleSubmit} className="login-form">
                        <div className="input-group">
                            <label htmlFor="newPassword">New Password</label>
                            <input
                                type="password"
                                id="newPassword"
                                placeholder="Enter new password"
                                value={newPassword}
                                onChange={(e) => setNewPassword(e.target.value)}
                                required
                                autoFocus
                                disabled={!token}
                            />
                        </div>

                        <div className="input-group">
                            <label htmlFor="confirmPassword">Confirm Password</label>
                            <input
                                type="password"
                                id="confirmPassword"
                                placeholder="Confirm new password"
                                value={confirmPassword}
                                onChange={(e) => setConfirmPassword(e.target.value)}
                                required
                                disabled={!token}
                            />
                        </div>

                        {/* Password Strength Indicator */}
                        {newPassword && (
                            <div className="password-requirements">
                                <p className="requirements-title">Password must contain:</p>
                                <ul>
                                    <li className={passwordStrength.length ? 'valid' : 'invalid'}>
                                        {passwordStrength.length ? '✓' : '○'} At least 8 characters
                                    </li>
                                    <li className={passwordStrength.uppercase ? 'valid' : 'invalid'}>
                                        {passwordStrength.uppercase ? '✓' : '○'} One uppercase letter
                                    </li>
                                    <li className={passwordStrength.lowercase ? 'valid' : 'invalid'}>
                                        {passwordStrength.lowercase ? '✓' : '○'} One lowercase letter
                                    </li>
                                    <li className={passwordStrength.number ? 'valid' : 'invalid'}>
                                        {passwordStrength.number ? '✓' : '○'} One number
                                    </li>
                                    <li className={passwordStrength.special ? 'valid' : 'invalid'}>
                                        {passwordStrength.special ? '✓' : '○'} One special character
                                    </li>
                                </ul>
                            </div>
                        )}

                        {/* Password Match Indicator */}
                        {confirmPassword && (
                            <div className={`password-match ${newPassword === confirmPassword ? 'match' : 'no-match'}`}>
                                {newPassword === confirmPassword ? '✓ Passwords match' : '✗ Passwords do not match'}
                            </div>
                        )}

                        {error && <p className="error-message">{error}</p>}
                        {success && <p className="success-message">{success}</p>}

                        <button
                            type="submit"
                            className="login-button"
                            disabled={isLoading || !token || !isPasswordValid() || newPassword !== confirmPassword}
                        >
                            {isLoading ? 'Resetting...' : 'Reset Password'}
                        </button>
                    </form>
                </div>
            </div>
        </div>
    );
};
