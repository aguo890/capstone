import React, { useEffect, useState } from 'react';
import axios from 'axios';
import { SystemHealthStats } from '../../types'; // Strict typing import
import './AdminDashboard.css';

export const AdminDashboard: React.FC = () => {
    // Analytics State
    const [stats, setStats] = useState<SystemHealthStats | null>(null);
    const [loading, setLoading] = useState<boolean>(true);
    const [error, setError] = useState<string | null>(null);

    // Data Explorer State
    const [viewMode, setViewMode] = useState<'stats' | 'data'>('stats');
    const [selectedTable, setSelectedTable] = useState<string>('users');
    const [tableData, setTableData] = useState<Record<string, any>[]>([]);
    const [tableLoading, setTableLoading] = useState<boolean>(false);

    // Format Bytes to Readable String (MB/GB)
    const formatStorage = (bytes: number) => {
        if (bytes === 0) return "0 MB";
        const k = 1024;
        const sizes = ['Bytes', 'KB', 'MB', 'GB'];
        const i = Math.floor(Math.log(bytes) / Math.log(k));
        return parseFloat((bytes / Math.pow(k, i)).toFixed(2)) + ' ' + sizes[i];
    };

    useEffect(() => {
        const fetchStats = async () => {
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

        fetchStats();
    }, []);

    // Effect: Fetch Table Data when ViewMode or SelectedTable changes
    useEffect(() => {
        if (viewMode === 'data') {
            const fetchTable = async () => {
                setTableLoading(true);
                try {
                    // This endpoint needs to be created in backend/main.py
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
        }
    }, [viewMode, selectedTable]);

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
                                System Admins <b>{stats?.count_admins}</b>
                            </div>
                        </div>
                    </div>
                </>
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