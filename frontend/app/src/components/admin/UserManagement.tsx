// frontend/app/src/components/admin/UserManagement.tsx

import React, { useState } from 'react';
import { User } from '../../types'; // Import our centralized User type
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
}) => {
    // State for modal visibility and the user being edited/created
    const [isModalOpen, setIsModalOpen] = useState(false);
    const [editingUser, setEditingUser] = useState<User | null>(null);

    // Handler to open the modal in "Create" mode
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
                <button className="action-btn" onClick={handleOpenCreateModal}>Add New User</button>
            </div>
            <p>From here, you can add, edit, and remove user accounts.</p>

            {actionStatus && (
                <div className={`action-status-bar ${actionStatus.type}`}>
                    {actionStatus.message}
                    <button onClick={clearActionStatus} className="close-btn">&times;</button>
                </div>
            )}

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
                                <td>{user.first_name} {user.last_name}</td>
                                <td>{user.email}</td>
                                <td>
                                    <span className={`role-pill role-${user.user_type}`}>
                                        {user.user_type}
                                    </span>
                                </td>
                                <td className="actions-cell">
                                    <button className="action-btn edit" onClick={() => handleOpenEditModal(user)}>Edit</button>
                                    <button
                                        className="action-btn delete"
                                        onClick={() => onDeleteUser(user.gwid)}
                                    >
                                        Delete
                                    </button>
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