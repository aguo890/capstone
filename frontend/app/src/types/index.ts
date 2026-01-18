// index.ts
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
    crn: string;           // Course Registration Number (e.g., "43685")
    subject: string;       // Subject code (e.g., "CSCI 1111")
    section_number: string; // Section number (e.g., "10")
    course_name: string;   // Full course name
    instructor_first: string;
    instructor_last: string;
    instructor_id: string; // Add this for completeness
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

export interface Device {
    id: number;
    name: string;
    mac_address: string;
    ip_address?: string;
    student_email?: string;
    first_name?: string;
    last_name?: string;
    is_online: boolean;
}