// frontend/app/src/components/admin/UserFormModal.tsx

import React, { useState, useEffect } from 'react';
import { User, UserUpdatePayload } from '../../types';
import './UserFormModal.css';

interface UserFormModalProps {
    isOpen: boolean;
    onClose: () => void;
    userToEdit: User | null;
    onCreateUser: (userData: Omit<User, 'created_at'>) => Promise<boolean>;
    onUpdateUser: (gwid: string, userData: UserUpdatePayload) => Promise<boolean>;
}

const UserFormModal: React.FC<UserFormModalProps> = ({
    isOpen,
    onClose,
    userToEdit,
    onCreateUser,
    onUpdateUser,
}) => {
    // Determine the mode based on whether a user object was passed
    const isEditMode = userToEdit !== null;

    // Initialize form state
    const [formData, setFormData] = useState({
        gwid: '',
        first_name: '',
        last_name: '',
        email: '',
        user_type: 'student' as 'student' | 'instructor' | 'admin',
        password: '',
    });

    // When the modal opens or the userToEdit changes, populate the form
    useEffect(() => {
        if (isEditMode) {
            setFormData({
                gwid: userToEdit.gwid,
                first_name: userToEdit.first_name,
                last_name: userToEdit.last_name,
                email: userToEdit.email,
                user_type: userToEdit.user_type,
                password: '', // Password is not sent from backend, so keep it empty
            });
        } else {
            // Reset form for creating a new user
            setFormData({
                gwid: '',
                first_name: '',
                last_name: '',
                email: '',
                user_type: 'student',
                password: '',
            });
        }
    }, [userToEdit, isOpen, isEditMode]);

    if (!isOpen) {
        return null; // Don't render anything if the modal is closed
    }

    const handleSubmit = async (e: React.FormEvent) => {
        e.preventDefault();

        let success = false;

        if (isEditMode && userToEdit) {
            // In edit mode, only send fields that are being changed.
            // The password is only included if a new one has been entered.
            const updatedData: UserUpdatePayload = {
                first_name: formData.first_name,
                last_name: formData.last_name,
                email: formData.email,
                user_type: formData.user_type,
            };

            if (formData.password) {
                updatedData.password = formData.password;
            }

            success = await onUpdateUser(userToEdit.gwid, updatedData);
        } else {
            // In create mode, all fields are required and sent.
            // FIX: Append default empty permissions/TA status to satisfy strict type
            success = await onCreateUser({
                ...formData,
                is_ta: false,
                permissions: []
            });
        }

        if (success) {
            onClose(); // Close modal on successful API call
        }
    };

    const handleInputChange = (e: React.ChangeEvent<HTMLInputElement | HTMLSelectElement>) => {
        const { name, value } = e.target;
        setFormData(prev => ({ ...prev, [name]: value }));
    };

    return (
        <div className="modal-backdrop">
            <div className="modal-content">
                <div className="modal-header">
                    <h2>{isEditMode ? 'Edit User' : 'Add New User'}</h2>
                    <button onClick={onClose} className="close-btn">&times;</button>
                </div>
                <form onSubmit={handleSubmit} className="user-form">
                    <div className="form-group">
                        <label htmlFor="gwid">GWID (G********)</label>
                        <input
                            type="text"
                            id="gwid"
                            name="gwid"
                            value={formData.gwid}
                            onChange={handleInputChange}
                            required
                            disabled={isEditMode} // GWID cannot be changed after creation
                            pattern="^G\d{8}$"
                            title="GWID must be in the format Gxxxxxxxx."
                        />
                    </div>
                    <div className="form-group">
                        <label htmlFor="first_name">First Name</label>
                        <input type="text" id="first_name" name="first_name" value={formData.first_name} onChange={handleInputChange} required />
                    </div>
                    <div className="form-group">
                        <label htmlFor="last_name">Last Name</label>
                        <input type="text" id="last_name" name="last_name" value={formData.last_name} onChange={handleInputChange} required />
                    </div>
                    <div className="form-group">
                        <label htmlFor="email">Email</label>
                        <input type="email" id="email" name="email" value={formData.email} onChange={handleInputChange} required />
                    </div>
                    <div className="form-group">
                        <label htmlFor="user_type">Role</label>
                        <select id="user_type" name="user_type" value={formData.user_type} onChange={handleInputChange}>
                            <option value="student">Student</option>
                            <option value="instructor">Instructor</option>
                            <option value="admin">Admin</option>
                        </select>
                    </div>
                    <div className="form-group">
                        <label htmlFor="password">Password</label>
                        <input type="password" id="password" name="password" value={formData.password} onChange={handleInputChange} required={!isEditMode} placeholder={isEditMode ? "Leave blank to keep current" : "Required for new user"} />
                    </div>
                    <div className="modal-actions">
                        <button type="button" className="action-btn cancel" onClick={onClose}>Cancel</button>
                        <button type="submit" className="action-btn save">
                            {isEditMode ? 'Save Changes' : 'Create User'}
                        </button>
                    </div>
                </form>
            </div>
        </div>
    );
};

export default UserFormModal;