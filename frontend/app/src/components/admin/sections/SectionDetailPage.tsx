import React, { useState, useEffect, useCallback, useMemo } from 'react';
import { useParams, Link } from 'react-router-dom';
import { ColumnDef } from '@tanstack/react-table';
import api from '../../../api/axiosConfig';
import { Section, User } from '../../../types';
import { DataTable } from '../../common/DataTable';
// import './SectionManagement.css';

// The enrollment record includes user details
type RosterMember = User & { enrollment_id: number };

export const SectionDetailPage: React.FC = () => {
    const { sectionId } = useParams<{ sectionId: string }>();
    const [section, setSection] = useState<Section | null>(null);
    const [roster, setRoster] = useState<RosterMember[]>([]);
    const [isLoading, setIsLoading] = useState(true);
    const [error, setError] = useState<string | null>(null);

    const fetchSectionDetails = useCallback(async () => {
        if (!sectionId) return;
        setIsLoading(true);
        setError(null);
        try {
            const [sectionRes, rosterRes] = await Promise.all([
                api.get(`/api/sections/${sectionId}`),
                api.get(`/api/sections/${sectionId}/students`)
            ]);
            setSection(sectionRes.data);
            setRoster(rosterRes.data);
        } catch (err) {
            console.error("Failed to fetch section details:", err);
            setError("Could not load section data. It may have been deleted.");
        } finally {
            setIsLoading(false);
        }
    }, [sectionId]);

    useEffect(() => {
        fetchSectionDetails();
    }, [fetchSectionDetails]);

    const handleRemoveStudent = async (enrollmentId: number, studentName: string) => {
        if (!window.confirm(`Are you sure you want to remove ${studentName} from this section?`)) {
            return;
        }
        try {
            await api.delete(`/api/enrollments/${enrollmentId}`);
            // Silent refresh of roster
            setRoster(prev => prev.filter(s => s.enrollment_id !== enrollmentId));
        } catch (err) {
            alert("Failed to remove student. Please try again.");
            console.error(err);
        }
    };

    const columns = useMemo<ColumnDef<RosterMember>[]>(() => [
        { accessorKey: 'gwid', header: 'GWID' },
        { accessorFn: row => `${row.first_name} ${row.last_name}`, header: 'Name' },
        { accessorKey: 'email', header: 'Email' },
        {
            id: 'actions',
            header: 'Actions',
            cell: ({ row }) => (
                <button
                    className="delete-btn-danger"
                    onClick={() => handleRemoveStudent(
                        row.original.enrollment_id,
                        `${row.original.first_name} ${row.original.last_name}`
                    )}
                >
                    Remove
                </button>
            ),
        },
    ], [handleRemoveStudent]);

    if (isLoading) return <div>Loading section details...</div>;
    if (error) return <div className="error-box">{error}</div>;
    if (!section) return <div>Section not found.</div>;

    return (
        <div className="section-detail-container">
            <div className="um-header">
                <div className="um-header-text">
                    <Link to="/admin/sections" className="back-link">&larr; All Sections</Link>
                    <h1>{section.course_name}</h1>
                    <p>{section.subject} {section.section_number} &bull; CRN: {section.crn}</p>
                </div>
                <div className="um-header-controls">
                    <button className="btn-primary" disabled>+ Add Student</button>
                </div>
            </div>
            <div className="um-content">
                <h2>Student Roster ({roster.length})</h2>
                <DataTable columns={columns} data={roster} />
            </div>
        </div>
    );
};

