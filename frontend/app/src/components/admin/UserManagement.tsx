// frontend/app/src/components/admin/UserManagement.tsx

import React, { useState, useRef } from 'react';
import { User, UserRole } from '../../types'; // Import our centralized User type
import UserFormModal from './UserFormModal'; // Import the new modal component
import './UserManagement.css';

// Define the props this component will receive from its parent (AdminDashboard)
interface UserManagementProps {
    users: User[];
    isLoading: boolean;
    error: string | null;
    onCreateUser: (userData: Omit<User, 'created_at'>) => Promise<boolean>;
    onUpdateUser: (gwid: string, userData: Partial<User>) => Promise<boolean>;
    onDeleteUser: (gwid: string) => Promise<void>;
    actionStatus: { message: string; type: 'success' | 'error' } | null;
    clearActionStatus: () => void;
    activeGwids?: Set<string>; // New Prop: Set of currently online user IDs
}

export const UserManagement: React.FC<UserManagementProps> = ({
    users,
    isLoading,
    error,
    onCreateUser,
    onUpdateUser,
    onDeleteUser,
    actionStatus,
    clearActionStatus,
    activeGwids = new Set(), // Default to empty set if not provided
}) => {
    // State for modal visibility and the user being edited/created
    const [isModalOpen, setIsModalOpen] = useState(false);
    const [editingUser, setEditingUser] = useState<User | null>(null);
    const fileInputRef = useRef<HTMLInputElement>(null);
    const [isUploading, setIsUploading] = useState(false);

    // Handler: Bulk Upload via CSV
    const handleFileUpload = async (e: React.ChangeEvent<HTMLInputElement>) => {
        const file = e.target.files?.[0];
        if (!file) return;

        if (!window.confirm(`Upload and process "${file.name}"? This will attempt to create accounts for all rows.`)) {
            if (fileInputRef.current) fileInputRef.current.value = '';
            return;
        }

        setIsUploading(true);
        const text = await file.text();
        const lines = text.split('\n');

        let successCount = 0;
        let failCount = 0;

        // Start at index 1 to skip Header row
        for (let i = 1; i < lines.length; i++) {
            const line = lines[i].trim();
            if (!line) continue;

            // Expected CSV: GWID, First, Last, Email, Role, Password(Optional)
            const cols = line.split(',');
            if (cols.length < 5) {
                failCount++;
                continue;
            }

            const [gwid, first, last, email, role, password] = cols.map(c => c.trim());

            // Simple validation
            if (!gwid.startsWith('G')) { failCount++; continue; }

            const newUserPayload = {
                gwid,
                first_name: first,
                last_name: last,
                email,
                user_type: role as UserRole, // Assumes CSV has valid 'student'/'instructor' strings
                password: password || 'password123', // Default password if missing
                // FIX: Satisfy Strict User Interface
                is_ta: false,
                permissions: []
            };

            const success = await onCreateUser(newUserPayload);
            if (success) successCount++;
            else failCount++;
        }

        alert(`Bulk Upload Complete.\nSuccessfully Created: ${successCount}\nFailed: ${failCount}\n(Check console for specific errors)`);
        setIsUploading(false);
        if (fileInputRef.current) fileInputRef.current.value = '';
    };

    // Handler to open the modal in "Create" mode
    // Handler: Export Users to CSV
    const handleExportCSV = () => {
        if (users.length === 0) {
            alert("No users to export.");
            return;
        }

        const headers = ["GWID", "First Name", "Last Name", "Email", "Role"];
        const rows = users.map(u => [
            u.gwid,
            u.first_name,
            u.last_name,
            u.email,
            u.user_type
        ]);

        const csvContent = [
            headers.join(","),
            ...rows.map(row => row.join(","))
        ].join("\n");

        const blob = new Blob([csvContent], { type: 'text/csv;charset=utf-8;' });
        const url = URL.createObjectURL(blob);
        const link = document.createElement("a");
        link.setAttribute("href", url);
        link.setAttribute("download", `jega_users_export_${new Date().toISOString().slice(0, 10)}.csv`);
        document.body.appendChild(link);
        link.click();
        document.body.removeChild(link);
    };

    const handleOpenCreateModal = () => {
        setEditingUser(null); // No user data for creation
        setIsModalOpen(true);
    };

    // Handler to open the modal in "Edit" mode
    const handleOpenEditModal = (user: User) => {
        setEditingUser(user); // Pass the user data to be edited
        setIsModalOpen(true);
    };

    // Handler to close the modal
    const handleCloseModal = () => {
        setIsModalOpen(false);
        setEditingUser(null); // Reset editing state
    };

    if (isLoading) {
        return <div className="loading-spinner">Loading User Data...</div>;
    }

    if (error) {
        return <div className="error-message">{error}</div>;
    }

    return (
        <div className="user-management-container">
            <div className="um-header">
                <h2 className="admin-section-title">Manage System Users</h2>
                <div style={{ display: 'flex', gap: '10px' }}>
                    {/* Hidden File Input for CSV Upload */}
                    <input
                        type="file"
                        ref={fileInputRef}
                        style={{ display: 'none' }}
                        accept=".csv"
                        onChange={handleFileUpload}
                    />
                    <button
                        className="action-btn"
                        style={{ backgroundColor: '#27ae60' }} // Green for Excel-like feel
                        onClick={() => fileInputRef.current?.click()}
                        disabled={isUploading}
                    >
                        {isUploading ? 'Uploading...' : '📂 Bulk Upload (CSV)'}
                    </button>

                    <button className="action-btn" onClick={handleExportCSV}>
                        ⬇ Export CSV
                    </button>

                    <button className="action-btn" onClick={handleOpenCreateModal}>Add New User</button>
                </div>
            </div>
            <p>From here, you can add, edit, and remove user accounts. (CSV Format: GWID, First, Last, Email, Role)</p>

            <div className="table-wrapper">
                <table className="user-table">
                    <thead>
                        <tr>
                            <th>GWID</th>
                            <th>Full Name</th>
                            <th>Email</th>
                            <th>Role</th>
                            <th>Actions</th>
                        </tr>
                    </thead>
                    <tbody>
                        {users.map((user) => (
                            <tr key={user.gwid}>
                                <td><code>{user.gwid}</code></td>
                                <td>
                                    {user.first_name} {user.last_name}
                                    {/* Live Status Indicator */}
                                    {activeGwids.has(user.gwid) && (
                                        <span
                                            title="Online Now"
                                            style={{ color: '#2ecc71', marginLeft: '8px', fontSize: '0.8em', verticalAlign: 'middle' }}
                                        >
                                            ●
                                        </span>
                                    )}
                                </td>
                                <td>{user.email}</td>
                                <td>
                                    <span className={`role-pill role-${user.user_type}`}>
                                        {user.user_type}
                                    </span>
                                </td>
                                <td>
                                    <div className="actions-cell">
                                        <button className="action-btn edit" onClick={() => handleOpenEditModal(user)}>Edit</button>
                                        <button
                                            className="action-btn delete"
                                            onClick={() => onDeleteUser(user.gwid)}
                                        >
                                            Delete
                                        </button>
                                    </div>
                                </td>
                            </tr>
                        ))}
                    </tbody>
                </table>
            </div>

            {/* Render the modal and pass down the state and handlers */}
            <UserFormModal
                isOpen={isModalOpen}
                onClose={handleCloseModal}
                userToEdit={editingUser}
                onCreateUser={onCreateUser}
                onUpdateUser={onUpdateUser}
            />
        </div>
    );
};