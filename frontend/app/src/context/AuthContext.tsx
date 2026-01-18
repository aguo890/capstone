import React, { createContext, useContext, useState, ReactNode, useEffect } from 'react';
import axios from 'axios';
import { useNavigate } from 'react-router-dom';
import { User } from '../types'; // <-- IMPORT FROM GLOBAL SOURCE OF TRUTH

// Define the context's value shape
// Define the expected shape of a successful login payload from the server
interface LoginPayload {
    token: string;
    user: User;
}

// Define the context's value shape
type AuthContextType = {
    user: User | null;
    isLoading: boolean;
    token: string | null;
    login: (email: string, password: string) => Promise<any>; // Returns OTP data
    handleLoginSuccess: (payload: LoginPayload) => void; // New handler
    logout: () => void;
};

// --- API Configuration ---
const API_BASE_URL = 'http://localhost:8000';

const AuthContext = createContext<AuthContextType>({} as AuthContextType);

type AuthProviderProps = {
    children: ReactNode;
};
export const AuthProvider: React.FC<AuthProviderProps> = ({ children }) => {
    const [user, setUser] = useState<User | null>(null);
    const [token, setToken] = useState<string | null>(localStorage.getItem('token')); // Load token on init
    const [isLoading, setIsLoading] = useState(true);
    const navigate = useNavigate();

    // On initial app load, check localStorage for a saved user session
    useEffect(() => {
        try {
            const storedUser = localStorage.getItem('jega_user');
            const storedToken = localStorage.getItem('token');

            if (storedUser && storedToken) {
                setUser(JSON.parse(storedUser));
                setToken(storedToken);
            }
        } catch (error) {
            console.error("Failed to parse user from localStorage", error);
            // If anything fails, clear everything for safety
            localStorage.removeItem('jega_user');
            localStorage.removeItem('token');
        } finally {
            setIsLoading(false);
        }
    }, []);

    // This function only handles the initial credentials check
    const login = async (email: string, password: string) => {
        const response = await axios.post(`${API_BASE_URL}/api/login`, {
            email,
            password,
        });
        // This response is now just for the OTP step, we return it to the UI
        return response.data;
    };

    // This is the new, definitive function to call after a successful OTP/dev bypass
    const handleLoginSuccess = (payload: LoginPayload) => {
        const { user, token } = payload;

        // 1. Set state
        setUser(user);
        setToken(token);

        // 2. Persist to localStorage under the correct keys
        localStorage.setItem('token', token);
        localStorage.setItem('jega_user', JSON.stringify(user));

        // 3. Clean up any old state
        localStorage.removeItem('activeSectionId');
        localStorage.removeItem('activeCourseName');

        // 4. Navigate based on role
        if (user.user_type === 'admin') {
            navigate('/admin-dashboard');
        } else if (user.user_type === 'instructor' || (user.user_type === 'student' && user.is_ta)) {
            navigate('/course-sections');
        } else {
            navigate('/student-dashboard');
        }
    };



    const logout = () => {
        setUser(null);
        setToken(null);
        localStorage.removeItem('token'); // <-- MUST REMOVE THE TOKEN
        localStorage.removeItem('jega_user');
        localStorage.removeItem('activeSectionId');
        localStorage.removeItem('activeCourseName');
        window.dispatchEvent(new Event("storage"));
        navigate('/');
    };

    const value = { user, isLoading, token, login, handleLoginSuccess, logout };

    // Don't render the rest of the app until we have checked for an existing session
    if (isLoading) {
        return null; // Or render a global spinner
    }

    return <AuthContext.Provider value={value}>{children}</AuthContext.Provider>;
};

// The custom hook that components will use to access the context
export const useAuth = () => {
    const context = useContext(AuthContext);
    if (context === undefined) {
        throw new Error('useAuth must be used within an AuthProvider');
    }
    return context;
};