// Define Strict Roles
export type UserRole = 'instructor' | 'student' | 'admin';

// Unified User Identity (Strict GWID)
export interface User {
    id: string; // "Gxxxxxxxx"
    email: string;
    first_name: string;
    last_name: string;
    user_type: UserRole;
}

// Admin Dashboard Analytics Interface
export interface SystemHealthStats {
    count_students: number;
    count_instructors: number;
    count_admins: number;
    count_tas: number;
    active_sections: number;
    online_sessions: number;
    total_devices: number;
    storage_bytes: number;
}