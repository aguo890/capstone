import React, { useState, useEffect } from 'react';
import { User } from '../../../types';
import api from '../../../api/axiosConfig';
// Modal-specific CSS can be shared or created separately. Let's assume shared for now.
// import '../../common/Modal.css';

interface AddSectionModalProps {
    isOpen: boolean;
    onClose: () => void;
    onCreate: (sectionData: {
        crn: string;
        subject: string;
        section_number: string;
        course_name: string;
        instructor_id: string;
    }) => Promise<boolean>;
}

const AddSectionModal: React.FC<AddSectionModalProps> = ({ isOpen, onClose, onCreate }) => {
    const [formData, setFormData] = useState({
        crn: '',
        subject: '',
        section_number: '',
        course_name: '',
        instructor_id: '',
    });
    const [instructors, setInstructors] = useState<User[]>([]);
    const [isSubmitting, setIsSubmitting] = useState(false);
    const [formError, setFormError] = useState<string | null>(null);

    useEffect(() => {
        if (isOpen) {
            // Fetch instructors when modal opens
            const fetchInstructors = async () => {
                try {
                    const response = await api.get<User[]>('/api/admin/users?role=instructor');
                    setInstructors(response.data);
                } catch (err) {
                    console.error("Failed to fetch instructors", err);
                    setFormError("Could not load instructor list.");
                }
            };
            fetchInstructors();
            // Reset form
            setFormError(null);
            setFormData({ crn: '', subject: '', section_number: '', course_name: '', instructor_id: '' });
        }
    }, [isOpen]);

    const handleChange = (e: React.ChangeEvent<HTMLInputElement | HTMLSelectElement>) => {
        const { name, value } = e.target;
        setFormData(prev => ({ ...prev, [name]: value }));
    };

    const handleSubmit = async (e: React.FormEvent) => {
        e.preventDefault();
        if (!formData.instructor_id) {
            setFormError("An instructor must be selected.");
            return;
        }
        setFormError(null);
        setIsSubmitting(true);
        try {
            const success = await onCreate(formData);
            if (success) {
                onClose();
            }
        } catch (err: any) {
            setFormError(err.message || "An unexpected error occurred.");
        } finally {
            setIsSubmitting(false);
        }
    };

    if (!isOpen) {
        return null;
    }

    return (
        <div className="modal-overlay">
            <div className="modal-container">
                <div className="modal-header">
                    <h2>Create New Section</h2>
                    <button onClick={onClose} className="modal-close-btn">&times;</button>
                </div>
                <form onSubmit={handleSubmit} className="modal-form">
                    <div className="form-group">
                        <label htmlFor="course_name">Course Name</label>
                        <input type="text" id="course_name" name="course_name" value={formData.course_name} onChange={handleChange} required />
                    </div>
                    <div className="form-group">
                        <label htmlFor="subject">Subject (e.g., CSCI)</label>
                        <input type="text" id="subject" name="subject" value={formData.subject} onChange={handleChange} required />
                    </div>
                    <div className="form-group-row">
                        <div className="form-group">
                            <label htmlFor="crn">CRN</label>
                            <input type="text" id="crn" name="crn" value={formData.crn} onChange={handleChange} required />
                        </div>
                        <div className="form-group">
                            <label htmlFor="section_number">Section Number</label>
                            <input type="text" id="section_number" name="section_number" value={formData.section_number} onChange={handleChange} required />
                        </div>
                    </div>
                    <div className="form-group">
                        <label htmlFor="instructor_id">Assign Instructor</label>
                        <select id="instructor_id" name="instructor_id" value={formData.instructor_id} onChange={handleChange} required>
                            <option value="" disabled>-- Select an Instructor --</option>
                            {instructors.map(inst => (
                                <option key={inst.gwid} value={inst.gwid}>
                                    {inst.first_name} {inst.last_name} ({inst.gwid})
                                </option>
                            ))}
                        </select>
                    </div>
                    {formError && <div className="form-error-message">{formError}</div>}
                    <div className="modal-actions">
                        <button type="button" className="btn-secondary" onClick={onClose} disabled={isSubmitting}>Cancel</button>
                        <button type="submit" className="btn-primary" disabled={isSubmitting}>
                            {isSubmitting ? 'Creating...' : 'Create Section'}
                        </button>
                    </div>
                </form>
            </div>
        </div>
    );
};

export default AddSectionModal;