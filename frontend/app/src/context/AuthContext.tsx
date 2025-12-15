import React, { createContext, useContext, useState, ReactNode, useEffect } from 'react';
import axios from 'axios';
import { useNavigate } from 'react-router-dom';
import { User } from '../types'; // <-- IMPORT FROM GLOBAL SOURCE OF TRUTH

// Define the context's value shape
type AuthContextType = {
    user: User | null; // Explicitly allow null for logged-out state
    isLoading: boolean;
    login: (email: string, password: string) => Promise<void>;
    loginWithUserObject: (userData: User) => void; // <-- ADD THIS
    logout: () => void;
};

// --- API Configuration ---
const API_BASE_URL = 'http://localhost:8000';

const AuthContext = createContext<AuthContextType>({} as AuthContextType);

type AuthProviderProps = {
    children: ReactNode;
};

export const AuthProvider: React.FC<AuthProviderProps> = ({ children }) => {
    const [user, setUser] = useState<User | null>(null); // Explicitly handle null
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
            // Instead of duplicating code, just call our new function!
            loginWithUserObject(authenticatedUser);
        } else {
            throw new Error('Invalid authentication response from server.');
        }
    };

    // --- NEW FUNCTION FOR DEV MODE BYPASS ---
    const loginWithUserObject = (authenticatedUser: User) => {
        // 1. Strict Hygiene: Wipe any stale section data immediately
        localStorage.removeItem('activeSectionId');
        localStorage.removeItem('activeCourseName');

        // This function handles the final steps for ANY successful login
        setUser(authenticatedUser);
        localStorage.setItem('jega_user', JSON.stringify(authenticatedUser));

        // Centralized redirect logic
        if (authenticatedUser.user_type === 'admin') {
            navigate('/admin-dashboard');
        } else if (authenticatedUser.user_type === 'instructor' || (authenticatedUser.user_type === 'student' && authenticatedUser.is_ta)) {
            navigate('/course-sections');
        } else {
            navigate('/student-dashboard');
        }
    };

    const logout = () => {
        setUser(null);
        localStorage.removeItem('jega_user');

        // Context Cleanup: Remove active class selection
        localStorage.removeItem('activeSectionId');
        localStorage.removeItem('activeCourseName');

        // 2. Event Dispatch: Notify Sidebars to lock immediately
        window.dispatchEvent(new Event("storage"));

        // On logout, always redirect to the login page.
        navigate('/');
    };



    // This allows the whole app to know about the user and the login/logout functions
    const value = { user, isLoading, login, loginWithUserObject, logout }; // <-- ADD loginWithUserObject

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