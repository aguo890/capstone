// Define Strict Roles
export type UserRole = 'instructor' | 'student' | 'admin';

// Unified User Identity (Strict GWID)
export interface User {
    gwid: string; // "Gxxxxxxxx"
    id?: string;  // BACKWARD COMPAT: Keeps legacy components working
    email: string;
    first_name: string;
    last_name: string;
    user_type: UserRole;
    is_ta: boolean;        // <-- NEW: Contextual Role Flag
    permissions: string[]; // <-- NEW: The Capability List
    created_at?: string;   // ISO 8601 date string from backend
}

// Type for the user update API payload (allows optional password)
export interface UserUpdatePayload extends Partial<Omit<User, 'gwid' | 'created_at'>> {
    password?: string;
}

export interface Section {
    section_id: number;
    course_name: string;
    section_number: string;
    instructor_first: string;
    instructor_last: string;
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