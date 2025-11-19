// frontend\app\src\components\ProtectedRoute.tsx
import React from 'react';
import { Navigate, Outlet } from 'react-router-dom';
import { useAuth } from '../context/AuthContext';

interface ProtectedRouteProps {
    /**
     * An array of roles allowed to access this route.
     * Example: ['instructor', 'admin']
     */
    allowedRoles: string[];
    /**
     * Optional children to render. If not provided, uses <Outlet />
     * to render nested routes (standard for Layouts).
     */
    children?: React.ReactNode;
}

export const ProtectedRoute: React.FC<ProtectedRouteProps> = ({ allowedRoles, children }) => {
    const { user, isLoading } = useAuth();

    // 1. Handle Loading State
    // While checking localStorage/API, we don't want to redirect yet.
    // You can replace this <div> with a proper LoadingSpinner component later.
    if (isLoading) {
        return <div className="loading-screen">Loading authentication...</div>;
    }

    // 2. Check if User is Authenticated
    // If user is null, they aren't logged in. Redirect to Login Page.
    if (!user) {
        return <Navigate to="/" replace />;
    }

    // 3. Check Role Authorization
    // If the user exists but their role isn't in the allowed list, redirect.
    if (!allowedRoles.includes(user.user_type)) {
        // Option: You could redirect to a specific "Unauthorized" page here.
        // For now, we send them back to Login/Home.
        return <Navigate to="/" replace />;
    }

    // 4. Access Granted
    // Render the child component (if provided) or the nested routes (Outlet).
    return children ? <>{children}</> : <Outlet />;
};