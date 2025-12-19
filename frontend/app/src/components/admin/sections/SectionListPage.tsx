import React, { useState, useEffect, useCallback, useMemo } from 'react';
import { useNavigate } from 'react-router-dom';
import { ColumnDef } from '@tanstack/react-table';
import api from '../../../api/axiosConfig';
import { Section } from '../../../types';
import { DataTable } from '../../common/DataTable';
import AddSectionModal from './AddSectionModal'; // We will create this next
import './SectionManagement.css'; // We will create a small CSS file

// Define props to accept the centralized state handler
interface SectionListPageProps {
    setActionStatus: (status: { message: string; type: 'success' | 'error' } | null) => void;
}

export const SectionListPage: React.FC<SectionListPageProps> = ({ setActionStatus }) => {
    const [sections, setSections] = useState<Section[]>([]);
    const [isLoading, setIsLoading] = useState<boolean>(true);
    const [error, setError] = useState<string | null>(null);
    const [isModalOpen, setModalOpen] = useState(false);
    // REMOVED: Local actionStatus state is no longer needed.
    // const [actionStatus, setActionStatus] = useState<{ message: string; type: 'success' | 'error' } | null>(null);
    const navigate = useNavigate();

    const fetchSections = useCallback(async () => {
        setIsLoading(true);
        setError(null);
        try {
            const response = await api.get('/api/admin/data/sections');
            setSections(response.data);
        } catch (err) {
            console.error("Fetch Sections Error:", err);
            setError("Failed to load sections data. Please try again.");
        } finally {
            setIsLoading(false);
        }
    }, []);

    useEffect(() => {
        fetchSections();
    }, [fetchSections]);

    // REMOVED: Auto-Dismiss Toast Effect is handled by AdminDashboard.

    const handleCreateSection = async (sectionData: any) => {
        try {
            await api.post('/api/sections', sectionData);
            await fetchSections(); // Refresh the list
            // USE PROP: Call the parent's state handler
            setActionStatus({ message: `Section ${sectionData.crn} created successfully.`, type: 'success' });
            return true; // Indicate success to the modal
        } catch (err: any) {
            const errorMessage = err.response?.data?.detail || 'An unexpected error occurred.';
            console.error("Create Section Error:", err);
            throw new Error(errorMessage);
        }
    };

    const handleDeleteSection = useCallback(async (sectionId: number, courseName: string, sectionNumber: string) => {
        if (!window.confirm(`⚠️ DESTRUCTIVE ACTION ⚠️\n\nAre you sure you want to delete "${courseName} - ${sectionNumber}"?\n\nThis will permanently delete the section, all enrollments, and all associated files.`)) {
            return;
        }
        try {
            await api.delete(`/api/admin/sections/${sectionId}`);
            await fetchSections(); // Refresh list
            // USE PROP: Call the parent's state handler
            setActionStatus({ message: `Section "${courseName} - ${sectionNumber}" deleted successfully.`, type: 'success' });
        } catch (err: any) {
            const errorMessage = err.response?.data?.detail || "Delete failed.";
            // USE PROP: Call the parent's state handler
            setActionStatus({ message: errorMessage, type: 'error' });
        }
    }, [fetchSections, setActionStatus]);

    const columns = useMemo<ColumnDef<Section>[]>(() => [
        { accessorKey: 'crn', header: 'CRN' },
        { accessorKey: 'course_name', header: 'Course Name' },
        { accessorFn: row => `${row.subject} ${row.section_number}`, header: 'Section Code' },
        { accessorFn: row => `${row.instructor_first} ${row.instructor_last}`, header: 'Instructor' },
        { accessorKey: 'student_count', header: 'Students' },
        {
            id: 'actions',
            header: 'Actions',
            cell: ({ row }) => (
                <button
                    className="delete-btn-danger"
                    onClick={(e) => {
                        e.stopPropagation(); // Prevent row click navigation
                        handleDeleteSection(row.original.section_id, row.original.course_name, row.original.section_number);
                    }}
                >
                    Delete
                </button>
            ),
        },
    ], [handleDeleteSection]);

    return (
        // UI HARMONIZATION: Use the same container class as other dashboard views for consistency.
        <div className="data-explorer-container">
            {/* REMOVED: Local toast notification is gone. */}

            <div className="um-header">
                <div className="um-header-text">
                    {/* UI HARMONIZATION: Replaced h1 with a more context-appropriate h2 */}
                    <h2>All Academic Sections</h2>
                    <p>Create new sections or manage existing enrollments and files.</p>
                </div>
                <div className="um-header-controls">
                    <button className="btn-primary" onClick={() => setModalOpen(true)}>
                        + Add Section
                    </button>
                </div>
            </div>

            {/* REMOVED: Redundant 'um-content' wrapper. */}
            {isLoading ? (
                <div>Loading sections...</div>
            ) : error ? (
                <div className="error-box">{error}</div>
            ) : (
                <DataTable
                    columns={columns}
                    data={sections}
                />
            )}


            <AddSectionModal
                isOpen={isModalOpen}
                onClose={() => setModalOpen(false)}
                onCreate={handleCreateSection}
            />
        </div>
    );
};

// This line is no longer needed and should be deleted.