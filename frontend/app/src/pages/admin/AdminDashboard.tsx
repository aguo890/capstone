import React, { useEffect, useState, useCallback } from 'react';
import api from '../../api/axiosConfig';
import { SystemHealthStats, User, UserUpdatePayload, Section } from '../../types';
import { UserManagement } from '../../components/admin/UserManagement';
import { AuditLogViewer } from '../../components/admin/AuditLogViewer';
import { AdminCharts } from '../../components/admin/AdminCharts';
import './AdminDashboard.css';

// --- NEW COMPONENT FOR SECTION CREATION MODAL ---
interface CreateSectionModalProps {
    isOpen: boolean;
    onClose: () => void;
    onCreate: (sectionData: {
        crn: string;
        subject: string;
        section_number: string;
        course_name: string;
        instructor_id: string;
    }) => Promise<boolean>; // Returns true on success to signal closure
}

const CreateSectionModal: React.FC<CreateSectionModalProps> = ({ isOpen, onClose, onCreate }) => {
    const [formData, setFormData] = useState({
        crn: '',
        subject: '',
        section_number: '',
        course_name: '',
        instructor_id: '',
    });
    const [isSubmitting, setIsSubmitting] = useState(false);
    const [formError, setFormError] = useState<string | null>(null);

    const handleChange = (e: React.ChangeEvent<HTMLInputElement>) => {
        const { name, value } = e.target;
        setFormData(prev => ({ ...prev, [name]: value }));
    };

    const handleSubmit = async (e: React.FormEvent) => {
        e.preventDefault();
        setFormError(null);
        setIsSubmitting(true);
        try {
            const success = await onCreate(formData);
            if (success) {
                // Clear form for next use
                setFormData({ crn: '', subject: '', section_number: '', course_name: '', instructor_id: '' });
                onClose();
            }
        } catch (err: any) {
            setFormError(err.message || "An unexpected error occurred.");
        } finally {
            setIsSubmitting(false);
        }
    };

    // Reset form when modal is opened
    useEffect(() => {
        if (isOpen) {
            setFormError(null);
            setFormData({ crn: '', subject: '', section_number: '', course_name: '', instructor_id: '' });
        }
    }, [isOpen]);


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
                        <label htmlFor="crn">CRN</label>
                        <input type="text" id="crn" name="crn" value={formData.crn} onChange={handleChange} required />
                    </div>
                    <div className="form-group">
                        <label htmlFor="subject">Subject (e.g., CSCI)</label>
                        <input type="text" id="subject" name="subject" value={formData.subject} onChange={handleChange} required />
                    </div>
                    <div className="form-group">
                        <label htmlFor="section_number">Section Number</label>
                        <input type="text" id="section_number" name="section_number" value={formData.section_number} onChange={handleChange} required />
                    </div>
                    <div className="form-group">
                        <label htmlFor="course_name">Course Name</label>
                        <input type="text" id="course_name" name="course_name" value={formData.course_name} onChange={handleChange} required />
                    </div>
                    <div className="form-group">
                        <label htmlFor="instructor_id">Instructor GWID</label>
                        <input type="text" id="instructor_id" name="instructor_id" value={formData.instructor_id} onChange={handleChange} required placeholder="G12345678" />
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
// --- END OF NEW COMPONENT ---

// Configuration: Adjust this to change the visual progress bar scale
const STORAGE_QUOTA_GB = 50;   // 50 GB quota
const STORAGE_QUOTA_BYTES = STORAGE_QUOTA_GB * 1024 * 1024 * 1024;

export const AdminDashboard: React.FC = () => {
    // Analytics State
    const [stats, setStats] = useState<SystemHealthStats | null>(null);
    const [loading, setLoading] = useState<boolean>(true);
    const [error, setError] = useState<string | null>(null);
    const [lastUpdated, setLastUpdated] = useState<Date>(new Date());

    // Admin Actions State
    const [actionStatus, setActionStatus] = useState<{ message: string; type: 'success' | 'error' } | null>(null);
    const [isFlushing, setIsFlushing] = useState<boolean>(false);
    const [isPurging, setIsPurging] = useState<boolean>(false);
    const [isResetting, setIsResetting] = useState<boolean>(false);

    // Data Explorer State
    const [viewMode, setViewMode] = useState<'stats' | 'data' | 'users' | 'sections' | 'audit'>('stats');
    const [selectedTable, setSelectedTable] = useState<string>('users');
    const [tableData, setTableData] = useState<Record<string, any>[]>([]);
    const [tableLoading, setTableLoading] = useState<boolean>(false);

    // User Management State
    const [users, setUsers] = useState<User[]>([]);
    const [usersLoading, setUsersLoading] = useState<boolean>(false);
    const [usersError, setUsersError] = useState<string | null>(null);
    const [activeGwids, setActiveGwids] = useState<Set<string>>(new Set());

    // Section Management State
    const [sections, setSections] = useState<Section[]>([]);
    const [sectionsLoading, setSectionsLoading] = useState<boolean>(false);
    const [sectionsError, setSectionsError] = useState<string | null>(null);
    const [isCreateModalOpen, setCreateModalOpen] = useState(false);

    // Auto-Dismiss Toast Notification after 4 seconds
    useEffect(() => {
        if (actionStatus) {
            const timer = setTimeout(() => {
                setActionStatus(null);
            }, 4000);
            return () => clearTimeout(timer);
        }
    }, [actionStatus]);

    // Format Bytes to Readable String (MB/GB)
    const formatStorage = (bytes: number) => {
        if (bytes === 0) return "0 MB";
        const k = 1024;
        const sizes = ['Bytes', 'KB', 'MB', 'GB'];
        const i = Math.floor(Math.log(bytes) / Math.log(k));
        return parseFloat((bytes / Math.pow(k, i)).toFixed(2)) + ' ' + sizes[i];
    };

    const fetchStats = async () => {
        try {
            const response = await api.get('/api/admin/system-status');
            setStats(response.data);
            setLastUpdated(new Date());
            setError(null);
        } catch (err) {
            console.error("Admin Stats Error:", err);
            setError("Failed to load system analytics.");
        } finally {
            setLoading(false);
        }
    };

    const handleForceFlush = async () => {
        if (!window.confirm("Are you sure you want to clear ALL active lab sessions? This will immediately log out every user.")) {
            return;
        }

        setIsFlushing(true);
        setActionStatus(null);
        try {
            const response = await api.post('/api/admin/actions/flush_room');
            setActionStatus({ message: response.data.message, type: 'success' });
            await fetchStats();
        } catch (err: any) {
            const errorMessage = err.response?.data?.detail || "An unexpected error occurred.";
            setActionStatus({ message: errorMessage, type: 'error' });
            console.error("Force Flush Error:", err);
        } finally {
            setIsFlushing(false);
        }
    };

    const handlePurgeAllFiles = async () => {
        if (!window.confirm("ARE YOU ABSOLUTELY SURE? This will permanently delete ALL instructor-shared files and ALL student submissions. This action cannot be undone.")) {
            return;
        }
        if (!window.confirm("Final confirmation. There is no going back. Proceed with deleting all files?")) {
            return;
        }

        setIsPurging(true);
        setActionStatus(null);
        try {
            const response = await api.post('http://localhost:8000/api/admin/actions/purge_all_files');
            const { db_records_deleted } = response.data;
            const totalDeleted = (db_records_deleted?.instructor || 0) + (db_records_deleted?.student || 0);
            setActionStatus({ message: `Purge complete. ${totalDeleted} file records deleted.`, type: 'success' });
            await fetchStats();
        } catch (err: any) {
            const errorMessage = err.response?.data?.detail || "An unexpected error occurred during file purge.";
            setActionStatus({ message: errorMessage, type: 'error' });
            console.error("Purge All Files Error:", err);
        } finally {
            setIsPurging(false);
        }
    };
    const handleSystemReset = async () => {
        // Triple Confirmation Flow
        if (!window.confirm("🛑 CRITICAL SYSTEM WARNING 🛑\n\nThis will PERMANENTLY WIPE the database.\n- All Sections will be deleted.\n- All Student/TA accounts will be deleted.\n- All Files will be erased.\n- Only Admin accounts will remain.")) {
            return;
        }
        if (!window.confirm("FINAL WARNING: This action is irreversible. Are you 100% certain?")) {
            return;
        }

        const verification = window.prompt("To proceed, please type 'RESET' in the box below:");
        if (verification !== 'RESET') {
            alert("Reset cancelled. Verification text did not match.");
            return;
        }

        setIsResetting(true);
        setActionStatus(null);
        try {
            const response = await api.post('http://localhost:8000/api/admin/system-reset');
            setActionStatus({
                message: response.data.message || "System successfully reset to production state.",
                type: 'success'
            });
            // Refresh stats to show zeros
            await fetchStats();
            // Switch to stats view to see the impact
            setViewMode('stats');
        } catch (err: any) {
            const errorMessage = err.response?.data?.detail || "An error occurred during system reset.";
            setActionStatus({ message: errorMessage, type: 'error' });
            console.error("System Reset Error:", err);
        } finally {
            setIsResetting(false);
        }
    };
    // --- User Management API Handlers ---
    const fetchUsers = useCallback(async (silent = false) => {
        if (!silent) setUsersLoading(true);
        setUsersError(null);
        try {
            const [usersResponse, activeResponse] = await Promise.all([
                api.get<User[]>('/api/admin/users/'),
                api.get<any[]>('/api/admin/data/active_connections')
            ]);


            setUsers(usersResponse.data);

            const onlineSet = new Set<string>();
            if (Array.isArray(activeResponse.data)) {
                activeResponse.data.forEach((conn: any) => {
                    if (conn.user_gwid) onlineSet.add(conn.user_gwid);
                    else if (conn.gwid) onlineSet.add(conn.gwid);
                });
            }
            setActiveGwids(onlineSet);

        } catch (err) {
            console.error("Fetch Users Error:", err);
            setUsersError("Failed to load user data. Please try again.");
        } finally {
            setUsersLoading(false);
        }
    }, []);

    const handleCreateUser = async (userData: Omit<User, 'created_at'>) => {
        try {
            await api.post('/api/admin/users/', userData);
            await fetchUsers(true);
            setActionStatus({ message: `User ${userData.gwid} created successfully.`, type: 'success' });
            return true;
        } catch (err: any) {
            const errorMessage = err.response?.data?.detail || 'An unexpected server error occurred.';
            console.error("Create User Error:", err);
            setActionStatus({ message: `Create failed: ${errorMessage}`, type: 'error' });
            return false;
        }
    };

    const handleUpdateUser = async (gwid: string, userData: UserUpdatePayload) => {
        try {
            await api.put(`http://localhost:8000/api/admin/users/${gwid}`, userData);
            await fetchUsers(true);
            setActionStatus({ message: `User ${gwid} updated successfully.`, type: 'success' });
            return true;
        } catch (err: any) {
            const errorMessage = err.response?.data?.detail || 'An unexpected server error occurred.';
            console.error("Update User Error:", err);
            setActionStatus({ message: `Update failed: ${errorMessage}`, type: 'error' });
            return false;
        }
    };

    const handleDeleteUser = async (gwid: string) => {
        if (!window.confirm(`Are you sure you want to delete user ${gwid}? This action cannot be undone.`)) {
            return;
        }
        try {
            await api.delete(`http://localhost:8000/api/admin/users/${gwid}`);
            await fetchUsers(true);
            setActionStatus({ message: `User ${gwid} deleted successfully.`, type: 'success' });
        } catch (err: any) {
            const errorMessage = err.response?.data?.detail || 'An unexpected server error occurred.';
            console.error("Delete User Error:", err);
            setActionStatus({ message: `Delete failed: ${errorMessage}`, type: 'error' });
        }
    };

    // Section Management API Handlers
    const fetchSections = useCallback(async () => {
        setSectionsLoading(true);
        setSectionsError(null);
        try {
            // Added /api/ prefix for routing alignment
            const response = await api.get('/api/admin/data/sections');
            setSections(response.data);
        } catch (err) {
            console.error("Fetch Sections Error:", err);
            setSectionsError("Failed to load sections data. Please try again.");
        } finally {
            setSectionsLoading(false);
        }
    }, []);

    // Section Create Handler
    const handleCreateSection = async (sectionData: Omit<Section, 'section_id' | 'instructor_first' | 'instructor_last' | 'student_count' | 'enrollment_role'>) => {
        try {
            await api.post('/api/sections', sectionData);
            await fetchSections(); // Refresh the list
            setActionStatus({ message: `Section ${sectionData.crn} created successfully.`, type: 'success' });
            return true; // Indicate success to the modal
        } catch (err: any) {
            const errorMessage = err.response?.data?.detail || 'An unexpected error occurred.';
            console.error("Create Section Error:", err);
            // Throw error so modal can display it to the user
            throw new Error(errorMessage);
        }
    };

    // Section Delete Handler
    const handleDeleteSection = async (sectionId: number, courseName: string, sectionNumber: string) => {
        if (!window.confirm(`⚠️ DESTRUCTIVE ACTION ⚠️\n\nAre you sure you want to delete "${courseName} - ${sectionNumber}"?\n\nThis will permanently:\n• Delete the section record\n• Remove all student enrollments\n• Delete ALL associated files (instructor and student)\n• This action cannot be undone!`)) {
            return;
        }

        try {
            // Added /api/ prefix for routing alignment
            await api.delete(`/api/admin/sections/${sectionId}`);
            setSections(prev => prev.filter(section => section.section_id !== sectionId));
            await fetchStats();
            setActionStatus({
                message: `Section "${courseName} - ${sectionNumber}" deleted successfully. All associated files and records have been removed.`,
                type: 'success'
            });
        } catch (err: any) {
            const errorMessage = err.response?.data?.detail || "An unexpected error occurred while deleting the section.";
            console.error("Delete Section Error:", err);
            setActionStatus({ message: `Delete failed: ${errorMessage}`, type: 'error' });
        }
    };

    // Auto-refresh Analytics when switching to the stats tab
    useEffect(() => {
        if (viewMode === 'stats') {
            fetchStats();
        }
    }, [viewMode]);

    // Effect: Fetch data for the active view
    useEffect(() => {
        if (viewMode === 'data') {
            const fetchTable = async () => {
                setTableLoading(true);
                try {
                    const response = await api.get(`/api/admin/data/${selectedTable}`);
                    setTableData(response.data);
                } catch (err) {
                    console.error("Table Fetch Error:", err);
                } finally {
                    setTableLoading(false);
                }
            };
            fetchTable();
        } else if (viewMode === 'users') {
            fetchUsers();
        } else if (viewMode === 'sections') {
            fetchSections();
        }
    }, [viewMode, selectedTable, fetchUsers, fetchSections]);

    if (loading) return <div className="admin-dashboard">Loading Admin Analytics...</div>;
    if (error) return <div className="admin-dashboard text-orange">{error}</div>;

    return (
        <div className="admin-dashboard">
            {/* GLOBAL TOAST NOTIFICATION */}
            {actionStatus && (
                <div className="toast-wrapper">
                    <div className={`toast-notification ${actionStatus.type}`}>
                        <div className="toast-content">
                            <span className="toast-icon">
                                {actionStatus.type === 'success' ? '✔' : '⚠'}
                            </span>
                            <span className="toast-message">{actionStatus.message}</span>
                        </div>
                        <button className="toast-close" onClick={() => setActionStatus(null)}>&times;</button>
                    </div>
                </div>
            )}

            <header className="admin-header">
                <div className="header-content">
                    <div>
                        <h1>System Administration</h1>
                        <p>
                            JEGA Facility - Health & Utilization Metrics
                            <span style={{ fontSize: '0.8rem', marginLeft: '15px', color: '#666' }}>
                                (Updated: {lastUpdated.toLocaleTimeString()})
                                <button
                                    onClick={() => fetchStats()}
                                    style={{ marginLeft: '10px', cursor: 'pointer', background: 'none', border: '1px solid #ccc', borderRadius: '4px', padding: '2px 8px' }}
                                    title="Refresh Data"
                                >
                                    ↻
                                </button>
                            </span>
                        </p>
                    </div>
                    <div className="admin-tabs">
                        <button className={`tab-btn ${viewMode === 'stats' ? 'active' : ''}`} onClick={() => setViewMode('stats')}>Analytics</button>
                        <button className={`tab-btn ${viewMode === 'data' ? 'active' : ''}`} onClick={() => setViewMode('data')}>Data Explorer</button>
                        <button className={`tab-btn ${viewMode === 'users' ? 'active' : ''}`} onClick={() => setViewMode('users')}>User Management</button>
                        <button className={`tab-btn ${viewMode === 'sections' ? 'active' : ''}`} onClick={() => setViewMode('sections')}>Section Management</button>
                        <button className={`tab-btn ${viewMode === 'audit' ? 'active' : ''}`} onClick={() => setViewMode('audit')}>Audit Logs</button>
                    </div>
                </div>
            </header>

            {viewMode === 'stats' ? (
                /* ANALYTICS VIEW */
                <>
                    <AdminCharts stats={stats} />
                    <div className="stats-grid">
                        <div className="stat-card border-blue">
                            <span className="stat-label">Total Enrollment</span>
                            <span className="stat-value text-blue">{stats?.count_students || 0}</span>
                            <span className="stat-hint">Active Student Accounts</span>
                        </div>
                        <div className="stat-card border-green">
                            <span className="stat-label">Live Activity</span>
                            <span className="stat-value text-green">{stats?.online_sessions || 0}</span>
                            <span className="stat-hint">Currently Logged In Sessions</span>
                        </div>
                        <div className="stat-card border-purple">
                            <span className="stat-label">Infrastructure</span>
                            <div style={{ display: 'flex', alignItems: 'baseline', gap: '10px' }}>
                                <span className="stat-value">{stats?.total_devices}</span>
                                <span className="stat-hint">PCs Configured</span>
                            </div>
                            <span className="stat-hint text-purple"><b>{stats?.active_sections}</b> Active Classes</span>
                        </div>
                        <div className="stat-card border-orange">
                            <span className="stat-label">Storage Consumption</span>
                            <span className="stat-value text-orange">{formatStorage(stats?.storage_bytes || 0)}</span>
                            <div style={{ width: '100%', height: '8px', background: '#eee', borderRadius: '4px', marginTop: '10px', overflow: 'hidden' }}>
                                <div style={{ height: '100%', background: '#ff9800', width: `${Math.min(((stats?.storage_bytes || 0) / STORAGE_QUOTA_BYTES) * 100, 100)}%`, transition: 'width 0.5s ease-in-out' }} />
                            </div>
                            <span className="stat-hint" style={{ marginTop: '5px' }}>{((stats?.storage_bytes || 0) / STORAGE_QUOTA_BYTES * 100).toFixed(1)}% of {STORAGE_QUOTA_GB}GB quota</span>
                        </div>
                    </div>
                    <div className="admin-section-container">
                        <h2 className="admin-section-title">User Directory Overview</h2>
                        <div className="role-pills">
                            <div className="role-pill">Instructors <b>{stats?.count_instructors}</b></div>
                            <div className="role-pill">Teaching Assistants <b>{stats?.count_tas}</b></div>
                            <div className="role-pill">System Admins <b>{stats?.count_admins}</b></div>
                        </div>
                    </div>
                    <div className="admin-section-container">
                        <h2 className="admin-section-title">Administrative Actions</h2>
                        <div className="action-card">
                            <div className="action-info">
                                <h3>Force Room Flush</h3>
                                <p>Immediately clears all active sessions from the lab. Use this action if the simulation state appears stuck or unresponsive. This will log out all currently active users.</p>
                            </div>
                            <div className="action-controls">
                                <button className="action-btn-danger" onClick={handleForceFlush} disabled={isFlushing || isPurging}>
                                    {isFlushing ? 'Flushing...' : 'Flush Active Sessions'}
                                </button>
                            </div>
                        </div>
                        <div className="action-card">
                            <div className="action-info">
                                <h3>Purge All User Files</h3>
                                <p>Permanently deletes ALL instructor-shared files and ALL student submissions. This clears storage without removing user accounts or sections.</p>
                            </div>
                            <div className="action-controls">
                                <button className="action-btn-danger" onClick={handlePurgeAllFiles} disabled={isFlushing || isPurging || isResetting}>
                                    {isPurging ? 'Purging...' : 'Purge All Files'}
                                </button>
                            </div>
                        </div>

                        <div className="action-card border-red-thick">
                            <div className="action-info">
                                <h3 className="text-red">Full System Reset</h3>
                                <p>The "Nuclear Option". Wipes all sections, enrollments, files, and non-admin users. This restores the platform to a clean state for a new academic cycle. <b>This cannot be undone.</b></p>
                            </div>
                            <div className="action-controls">
                                <button className="action-btn-nuclear" onClick={handleSystemReset} disabled={isFlushing || isPurging || isResetting}>
                                    {isResetting ? 'Resetting System...' : 'Perform System Reset'}
                                </button>
                            </div>
                        </div>
                    </div>
                </>
            ) : viewMode === 'users' ? (
                <div className="user-management-wrapper">
                    <UserManagement
                        users={users}
                        isLoading={usersLoading}
                        error={usersError}
                        onCreateUser={handleCreateUser}
                        onUpdateUser={handleUpdateUser}
                        onDeleteUser={handleDeleteUser}
                        actionStatus={actionStatus}
                        clearActionStatus={() => setActionStatus(null)}
                        activeGwids={activeGwids}
                    />
                </div>
            ) : viewMode === 'sections' ? (
                /* SECTION MANAGEMENT VIEW */
                <div className="section-management-wrapper">
                    <div className="admin-section-container">
                        <div className="section-header">
                            <div>
                                <h2 className="admin-section-title">Section Management</h2>
                                <p className="section-description">
                                    Manage academic sections. Deleting a section will permanently remove all associated data, including enrollments and files.
                                </p>
                            </div>
                            <button className="create-btn-primary" onClick={() => setCreateModalOpen(true)}>
                                + Create Section
                            </button>
                        </div>

                        {sectionsLoading ? (
                            <div className="loading-spinner">Loading sections...</div>
                        ) : sectionsError ? (
                            <div className="error-message">{sectionsError}</div>
                        ) : sections.length === 0 ? (
                            <div className="empty-state">No sections found. Click 'Create Section' to begin.</div>
                        ) : (
                            <div className="sections-table-container">
                                <table className="data-table">
                                    <thead>
                                        <tr>
                                            <th>CRN</th>
                                            <th>Subject</th>
                                            <th>Section</th>
                                            <th>Course Name</th>
                                            <th>Instructor</th>
                                            <th>Actions</th>
                                        </tr>
                                    </thead>
                                    <tbody>
                                        {sections.map((section) => (
                                            <tr key={section.section_id}>
                                                <td>{section.crn}</td>
                                                <td>{section.subject}</td>
                                                <td>{section.section_number}</td>
                                                <td>{section.course_name}</td>
                                                <td>{section.instructor_first} {section.instructor_last}</td>
                                                <td>
                                                    <button
                                                        className="delete-btn-danger"
                                                        onClick={() => handleDeleteSection(
                                                            section.section_id,
                                                            section.course_name,
                                                            section.section_number
                                                        )}
                                                        title="Delete Section"
                                                    >
                                                        Delete
                                                    </button>
                                                </td>
                                            </tr>
                                        ))}
                                    </tbody>
                                </table>
                            </div>
                        )}
                    </div>
                    {/* MODAL FOR CREATING A NEW SECTION */}
                    <CreateSectionModal
                        isOpen={isCreateModalOpen}
                        onClose={() => setCreateModalOpen(false)}
                        onCreate={handleCreateSection}
                    />
                </div>
            ) : viewMode === 'audit' ? (
                <AuditLogViewer />
            ) : (
                /* DATA EXPLORER VIEW */
                <div className="data-explorer-container">
                    <div className="explorer-controls">
                        <label>Select Table: </label>
                        <select
                            value={selectedTable}
                            onChange={(e) => setSelectedTable(e.target.value)}
                            className="table-select"
                        >
                            <option value="users">Users (Global Registry)</option>
                            <option value="sections">Sections (Classes)</option>
                            <option value="enrollments">Enrollments (Rosters)</option>
                            <option value="active_connections">Active Connections (Live)</option>
                            <option value="devices">Devices (Physical)</option>
                            <option value="shared_files">Shared Files (Instructor)</option>
                            <option value="layout_tables">Lab Layouts</option>
                            <option value="audit_logs">Audit Logs (Raw)</option>
                        </select>
                    </div>

                    {tableLoading ? (
                        <div className="loading-spinner">Loading Table Data...</div>
                    ) : (
                        <div className="table-wrapper">
                            <table className="data-table">
                                <thead>
                                    <tr>
                                        {tableData.length > 0 && Object.keys(tableData[0]).map((key) => (
                                            <th key={key}>{key}</th>
                                        ))}
                                    </tr>
                                </thead>
                                <tbody>
                                    {tableData.map((row, idx) => (
                                        <tr key={idx}>
                                            {Object.values(row).map((val: any, i) => (
                                                <td key={i}>
                                                    {typeof val === 'object' ? JSON.stringify(val) : String(val)}
                                                </td>
                                            ))}
                                        </tr>
                                    ))}
                                    {tableData.length === 0 && (
                                        <tr><td colSpan={5}>No records found or Backend API missing.</td></tr>
                                    )}
                                </tbody>
                            </table>
                        </div>
                    )}
                </div>
            )}
        </div>
    );
};