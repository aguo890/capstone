import React, { useState } from 'react';
import { useAuth } from '../context/AuthContext'; // 1. Import the useAuth hook
import './LoginPage.css';
import logo from '../assets/logobnb.png';

export const LoginPage = () => {
    // 2. Access the login function and other state from our central context
    const auth = useAuth();

    // State for form inputs and local errors remains here
    const [email, setEmail] = useState('instructor@gwu.edu');
    const [password, setPassword] = useState('passwordisthecool');
    const [error, setError] = useState<string | null>(null);
    const [isLoading, setIsLoading] = useState(false);

    const handleLogin = async (event: React.FormEvent) => {
        event.preventDefault();
        setError(null);
        setIsLoading(true);

        try {
            // 3. This is the only change to the logic. Call the centralized login function.
            await auth.login(email, password);
            // No need for navigate() here, the context handles it!
        } catch (err: any) {
            // The context will throw an error if login fails, which we catch here to show the user.
            const msg = err.response?.data?.detail || 'Login failed. Please check your credentials.';
            setError(msg);
        } finally {
            setIsLoading(false);
        }
    };

    // The JSX is updated to use our controlled components (value + onChange)
    return (
        <div className="login-container">
            <div className="login-box">
                <img src={logo} alt="Academic Test Facility Logo" className="login-logo" />
                <h2>Instructor Portal</h2>
                <p>Please sign in to continue</p>
                <form onSubmit={handleLogin} className="login-form">
                    <div className="input-group">
                        <label htmlFor="email">Email</label>
                        <input
                            type="email"
                            id="email"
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
                            value={password}
                            onChange={(e) => setPassword(e.target.value)}
                            required
                        />
                    </div>

                    {error && <p className="error-message" style={{ color: 'red', textAlign: 'center' }}>{error}</p>}

                    <button type="submit" className="login-button" disabled={isLoading}>
                        {isLoading ? 'Signing In...' : 'Sign In'}
                    </button>
                </form>
            </div>
        </div>
    );
};