import React, { useEffect, useState, useCallback } from 'react';
import { useNavigate } from 'react-router-dom';
import api from '../../api/axiosConfig';
import { SystemHealthStats, User, UserUpdatePayload, Device } from '../../types';
import { UserManagement } from '../../components/admin/UserManagement';
import { AuditLogViewer } from '../../components/admin/AuditLogViewer';
import { AdminCharts } from '../../components/admin/AdminCharts';
import DataExplorer from '../../components/admin/DataExplorer';
import { DeviceListPage } from '../../components/admin/devices/DeviceListPage';
import { SectionListPage } from '../../components/admin/sections/SectionListPage';
import './AdminDashboard.css';

// Configuration
const STORAGE_QUOTA_GB = 50;
const STORAGE_QUOTA_BYTES = STORAGE_QUOTA_GB * 1024 * 1024 * 1024;

export const AdminDashboard: React.FC = () => {
    const navigate = useNavigate();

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

    // View Management State
    const [viewMode, setViewMode] = useState<'stats' | 'data' | 'users' | 'sections' | 'devices' | 'audit'>('stats');

    // User Management State
    const [users, setUsers] = useState<User[]>([]);
    const [usersLoading, setUsersLoading] = useState<boolean>(false);
    const [usersError, setUsersError] = useState<string | null>(null);
    const [activeGwids, setActiveGwids] = useState<Set<string>>(new Set());

    // Device Management State
    const [devices, setDevices] = useState<Device[]>([]);
    const [devicesLoading, setDevicesLoading] = useState<boolean>(false);
    const [devicesError, setDevicesError] = useState<string | null>(null);

    // Auto-Dismiss Toast Notification
    useEffect(() => {
        if (actionStatus) {
            const timer = setTimeout(() => {
                setActionStatus(null);
            }, 4000);
            return () => clearTimeout(timer);
        }
    }, [actionStatus]);

    // Format Bytes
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
            fetchDevices();
        } catch (err) {
            console.error("Admin Stats Error:", err);
            setError("Failed to load system analytics.");
        } finally {
            setLoading(false);
        }
    };

    const fetchDevices = useCallback(async () => {
        setDevicesLoading(true);
        setDevicesError(null);
        try {
            const response = await api.get('/api/lab/devices');
            setDevices(response.data.devices);
        } catch (err: any) {
            console.error("Fetch Devices Error:", err);
            setDevicesError("Failed to load device list.");
        } finally {
            setDevicesLoading(false);
        }
    }, []);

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

    const handleSystemReset = async () => {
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


    // Auto-refresh Analytics when switching to the stats tab
    useEffect(() => {
        if (viewMode === 'stats') {
            fetchStats();
        }
    }, [viewMode]);

    // Effect: Fetch data for the active view
    useEffect(() => {
        if (viewMode === 'users') {
            fetchUsers();
        }
    }, [viewMode, fetchUsers]);

    useEffect(() => {
        if (viewMode === 'devices') {
            fetchDevices();
        }
    }, [viewMode, fetchDevices]);

    if (loading) return <div className="admin-dashboard">Loading Admin Analytics...</div>;
    if (error) return <div className="admin-dashboard text-orange">{error}</div>;
    if (!stats) return <div className="admin-dashboard">No analytics data available. Please try refreshing.</div>;

    // ARCHITECTURAL IMPROVEMENT: Add a guard against a null stats object.
    // This prevents the child components (like AdminCharts) from crashing if the API
    // returns a successful-but-empty response, which would cause a white screen.
    if (!stats) {
        return <div className="admin-dashboard">No analytics data available. Please try refreshing.</div>;
    }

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
                        <button className={`tab-btn ${viewMode === 'devices' ? 'active' : ''}`} onClick={() => setViewMode('devices')}>Device Management</button>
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
                            <div className="role-pill">Students <b>{stats?.count_students}</b></div>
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
                <SectionListPage setActionStatus={setActionStatus} />
            ) : viewMode === 'devices' ? (
                <DeviceListPage
                    devices={devices}
                    isLoading={devicesLoading}
                    error={devicesError}
                    onRefresh={fetchDevices}
                    setActionStatus={setActionStatus}
                />
            ) : viewMode === 'audit' ? (
                <AuditLogViewer />
            ) : (
                <DataExplorer />
            )}
        </div>
    );
};