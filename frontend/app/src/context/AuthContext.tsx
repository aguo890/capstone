import React, { createContext, useContext, useState, ReactNode, useEffect } from 'react';
import axios from 'axios';
import { useNavigate } from 'react-router-dom';

// Define the shape of the user object from your /api/login endpoint
type User = {
    id: string; // DESIGN FIX: Updated to 'string' (GWID) for Phase 10.1
    email: string;
    first_name: string;
    last_name: string;
    user_type: 'instructor' | 'student' | 'admin';
    is_ta: boolean;
    permissions: string[]; // <-- NEW: Add permissions array
} | null;

// Define the context's value shape
type AuthContextType = {
    user: User;
    isLoading: boolean;
    login: (email: string, password: string) => Promise<void>;
    logout: () => void;
};

// --- API Configuration ---
const API_BASE_URL = 'http://localhost:8000';

const AuthContext = createContext<AuthContextType>({} as AuthContextType);

type AuthProviderProps = {
    children: ReactNode;
};

export const AuthProvider: React.FC<AuthProviderProps> = ({ children }) => {
    const [user, setUser] = useState<User>(null);
    const [isLoading, setIsLoading] = useState(true);
    const navigate = useNavigate();

    // On initial app load, check localStorage for a saved user session
    useEffect(() => {
        try {
            // Using distinct key 'jega_user' to avoid collisions
            const storedUser = localStorage.getItem('jega_user');
            if (storedUser) {
                setUser(JSON.parse(storedUser));
            }
        } catch (error) {
            console.error("Failed to parse user from localStorage", error);
            localStorage.removeItem('jega_user');
        } finally {
            setIsLoading(false);
        }
    }, []);

    const login = async (email: string, password: string) => {
        // This is the core logic, now centralized.
        const response = await axios.post(`${API_BASE_URL}/api/finalize-login`, {
            email,
            password,
        });

        const authenticatedUser = response.data as User;
        if (authenticatedUser?.user_type) {
            setUser(authenticatedUser);
            localStorage.setItem('jega_user', JSON.stringify(authenticatedUser));

            // *** CRITICAL FIX: The redirect logic is corrected here ***
            if (authenticatedUser.user_type === 'admin') {
                navigate('/admin-dashboard');
            } else if (authenticatedUser.user_type === 'instructor' || (authenticatedUser.user_type === 'student' && authenticatedUser.is_ta)) {
                // A primary instructor OR a student-TA should go to the instructor dashboard.
                navigate('/course-sections');
            } else {
                // This now correctly handles only non-TA students
                navigate('/student-dashboard');
            }
        } else {
            throw new Error('Invalid authentication response from server.');
        }
    };

    const logout = () => {
        setUser(null);
        localStorage.removeItem('jega_user');
        // On logout, always redirect to the login page.
        navigate('/');
    };

    // This allows the whole app to know about the user and the login/logout functions
    const value = { user, isLoading, login, logout };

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