import React, { useEffect, useState, useCallback } from 'react';
import axios from 'axios';
import { SystemHealthStats, User, UserUpdatePayload } from '../../types'; // Centralized types
import { UserManagement } from '../../components/admin/UserManagement'; // Import the new component
import './AdminDashboard.css';

export const AdminDashboard: React.FC = () => {
    // Analytics State
    const [stats, setStats] = useState<SystemHealthStats | null>(null);
    const [loading, setLoading] = useState<boolean>(true);
    const [error, setError] = useState<string | null>(null);

    // Admin Actions State
    const [actionStatus, setActionStatus] = useState<{ message: string; type: 'success' | 'error' } | null>(null);
    const [isFlushing, setIsFlushing] = useState<boolean>(false);
    const [isPurging, setIsPurging] = useState<boolean>(false);

    // Data Explorer State
    const [viewMode, setViewMode] = useState<'stats' | 'data' | 'users'>('stats');
    const [selectedTable, setSelectedTable] = useState<string>('users');
    const [tableData, setTableData] = useState<Record<string, any>[]>([]);
    const [tableLoading, setTableLoading] = useState<boolean>(false);

    // User Management State
    const [users, setUsers] = useState<User[]>([]);
    const [usersLoading, setUsersLoading] = useState<boolean>(false);
    const [usersError, setUsersError] = useState<string | null>(null);

    // Format Bytes to Readable String (MB/GB)
    const formatStorage = (bytes: number) => {
        if (bytes === 0) return "0 MB";
        const k = 1024;
        const sizes = ['Bytes', 'KB', 'MB', 'GB'];
        const i = Math.floor(Math.log(bytes) / Math.log(k));
        return parseFloat((bytes / Math.pow(k, i)).toFixed(2)) + ' ' + sizes[i];
    };

    const fetchStats = async () => {
        // Now a reusable function
        try {
            const response = await axios.get('http://localhost:8000/api/admin/stats');
            setStats(response.data);
            setError(null);
        } catch (err) {
            console.error("Admin Stats Error:", err);
            setError("Failed to load system analytics.");
        } finally {
            setLoading(false);
        }
    };
    const handleForceFlush = async () => {
        // Use a window.confirm to prevent accidental clicks on a destructive action
        if (!window.confirm("Are you sure you want to clear ALL active lab sessions? This will immediately log out every user.")) {
            return;
        }

        setIsFlushing(true);
        setActionStatus(null);
        try {
            const response = await axios.post('http://localhost:8000/api/admin/actions/flush_room');
            setActionStatus({ message: response.data.message, type: 'success' });
            // On success, refresh the stats to show the updated numbers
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
        // A more severe, double confirmation for this highly destructive action
        if (!window.confirm("ARE YOU ABSOLUTELY SURE? This will permanently delete ALL instructor-shared files and ALL student submissions. This action cannot be undone.")) {
            return;
        }
        if (!window.confirm("Final confirmation. There is no going back. Proceed with deleting all files?")) {
            return;
        }

        setIsPurging(true);
        setActionStatus(null);
        try {
            const response = await axios.post('http://localhost:8000/api/admin/actions/purge_all_files');
            const { db_records_deleted } = response.data;
            const totalDeleted = (db_records_deleted?.instructor || 0) + (db_records_deleted?.student || 0);
            setActionStatus({ message: `Purge complete. ${totalDeleted} file records deleted.`, type: 'success' });
            // Refresh stats to show storage usage is now zero
            await fetchStats();
        } catch (err: any) {
            const errorMessage = err.response?.data?.detail || "An unexpected error occurred during file purge.";
            setActionStatus({ message: errorMessage, type: 'error' });
            console.error("Purge All Files Error:", err);
        } finally {
            setIsPurging(false);
        }
    };

    // --- User Management API Handlers ---

    const fetchUsers = useCallback(async () => {
        setUsersLoading(true);
        setUsersError(null);
        try {
            const response = await axios.get<User[]>('http://localhost:8000/api/admin/users/');
            setUsers(response.data);
        } catch (err) {
            console.error("Fetch Users Error:", err);
            setUsersError("Failed to load user data. Please try again.");
        } finally {
            setUsersLoading(false);
        }
    }, []);

    const handleCreateUser = async (userData: Omit<User, 'created_at'>) => {
        try {
            await axios.post('http://localhost:8000/api/admin/users/', userData);
            await fetchUsers(); // Refresh list on success
            setActionStatus({ message: `User ${userData.gwid} created successfully.`, type: 'success' });
            return true; // Indicate success to the child component
        } catch (err: any) {
            const errorMessage = err.response?.data?.detail || 'An unexpected server error occurred.';
            console.error("Create User Error:", err);
            setActionStatus({ message: `Create failed: ${errorMessage}`, type: 'error' });
            return false; // Indicate failure
        }
    };

    const handleUpdateUser = async (gwid: string, userData: UserUpdatePayload) => {
        try {
            await axios.put(`http://localhost:8000/api/admin/users/${gwid}`, userData);
            await fetchUsers(); // Refresh list on success
            setActionStatus({ message: `User ${gwid} updated successfully.`, type: 'success' });
            return true; // Indicate success
        } catch (err: any) {
            const errorMessage = err.response?.data?.detail || 'An unexpected server error occurred.';
            console.error("Update User Error:", err);
            setActionStatus({ message: `Update failed: ${errorMessage}`, type: 'error' });
            return false; // Indicate failure
        }
    };

    const handleDeleteUser = async (gwid: string) => {
        if (!window.confirm(`Are you sure you want to delete user ${gwid}? This action cannot be undone.`)) {
            return;
        }
        try {
            await axios.delete(`http://localhost:8000/api/admin/users/${gwid}`);
            await fetchUsers(); // Refresh list on success
            setActionStatus({ message: `User ${gwid} deleted successfully.`, type: 'success' });
        } catch (err: any) {
            const errorMessage = err.response?.data?.detail || 'An unexpected server error occurred.';
            console.error("Delete User Error:", err);
            setActionStatus({ message: `Delete failed: ${errorMessage}`, type: 'error' });
        }
    };

    useEffect(() => {
        fetchStats();
    }, []);

    // Effect: Fetch data for the active view (Data Explorer or User Management)
    useEffect(() => {
        if (viewMode === 'data') {
            const fetchTable = async () => {
                setTableLoading(true);
                try {
                    const response = await axios.get(`http://localhost:8000/api/admin/data/${selectedTable}`);
                    setTableData(response.data);
                } catch (err) {
                    console.error("Table Fetch Error:", err);
                    // Non-blocking error for table view
                } finally {
                    setTableLoading(false);
                }
            };
            fetchTable();
        } else if (viewMode === 'users') {
            fetchUsers();
        }
    }, [viewMode, selectedTable, fetchUsers]);

    if (loading) return <div className="admin-dashboard">Loading Admin Analytics...</div>;
    if (error) return <div className="admin-dashboard text-orange">{error}</div>;

    return (
        <div className="admin-dashboard">
            <header className="admin-header">
                <div className="header-content">
                    <div>
                        <h1>System Administration</h1>
                        <p>JEGA Facility - Health & Utilization Metrics</p>
                    </div>
                    <div className="admin-tabs">
                        <button
                            className={`tab-btn ${viewMode === 'stats' ? 'active' : ''}`}
                            onClick={() => setViewMode('stats')}
                        >
                            Analytics
                        </button>
                        <button
                            className={`tab-btn ${viewMode === 'data' ? 'active' : ''}`}
                            onClick={() => setViewMode('data')}
                        >
                            Data Explorer
                        </button>
                        <button
                            className={`tab-btn ${viewMode === 'users' ? 'active' : ''}`}
                            onClick={() => setViewMode('users')}
                        >
                            User Management
                        </button>
                    </div>
                </div>
            </header>

            {viewMode === 'stats' ? (
                /* ANALYTICS VIEW */
                <>
                    {/* Top Level Metric Cards Grid */}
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
                            <span className="stat-hint text-purple">
                                <b>{stats?.active_sections}</b> Active Classes
                            </span>
                        </div>

                        <div className="stat-card border-orange">
                            <span className="stat-label">Storage Consumption</span>
                            <span className="stat-value text-orange">
                                {formatStorage(stats?.storage_bytes || 0)}
                            </span>
                            <span className="stat-hint">Shared Files & Submissions</span>
                        </div>
                    </div>

                    {/* Section 2: Administrative Overview */}
                    <div className="admin-section-container">
                        <h2 className="admin-section-title">User Directory Overview</h2>
                        <div className="role-pills">
                            <div className="role-pill">
                                Instructors <b>{stats?.count_instructors}</b>
                            </div>
                            <div className="role-pill">
                                Teaching Assistants <b>{stats?.count_tas}</b>
                            </div>
                            <div className="role-pill">
                                System Admins <b>{stats?.count_admins}</b>
                            </div>
                        </div>
                    </div>

                    {/* Section 3: Administrative Actions */}
                    <div className="admin-section-container">
                        <h2 className="admin-section-title">Administrative Actions</h2>
                        <div className="action-card">
                            <div className="action-info">
                                <h3>Force Room Flush</h3>
                                <p>Immediately clears all active sessions from the lab. Use this action if the simulation state appears stuck or unresponsive. This will log out all currently active users.</p>
                            </div>
                            <div className="action-controls">
                                <button
                                    className="action-btn-danger"
                                    onClick={handleForceFlush}
                                    disabled={isFlushing || isPurging}
                                >
                                    {isFlushing ? 'Flushing...' : 'Flush Active Sessions'}
                                </button>
                                {actionStatus && (
                                    <span className={`action-status ${actionStatus.type}`}>
                                        {actionStatus.message}
                                    </span>
                                )}
                            </div>
                        </div>
                        <div className="action-card">
                            <div className="action-info">
                                <h3>Purge All User Files</h3>
                                <p>Permanently deletes ALL instructor-shared files and ALL student submissions from the server. This is a hard reset for the file system, ideal for preparing for a new semester.</p>
                            </div>
                            <div className="action-controls">
                                <button
                                    className="action-btn-danger"
                                    onClick={handlePurgeAllFiles}
                                    disabled={isFlushing || isPurging}
                                >
                                    {isPurging ? 'Purging...' : 'Purge All Files'}
                                </button>
                            </div>
                        </div>
                    </div>
                </>
            ) : viewMode === 'users' ? (
                /* USER MANAGEMENT VIEW */
                <UserManagement
                    users={users}
                    isLoading={usersLoading}
                    error={usersError}
                    onCreateUser={handleCreateUser}
                    onUpdateUser={handleUpdateUser}
                    onDeleteUser={handleDeleteUser}
                    actionStatus={actionStatus}
                    clearActionStatus={() => setActionStatus(null)}
                />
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