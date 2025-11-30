import React, { useEffect, useState } from 'react';
import axios from 'axios';
import { SystemHealthStats } from '../../types'; // Strict typing import
import './AdminDashboard.css';

export const AdminDashboard: React.FC = () => {
    const [stats, setStats] = useState<SystemHealthStats | null>(null);
    const [loading, setLoading] = useState<boolean>(true);
    const [error, setError] = useState<string | null>(null);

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

    if (loading) return <div className="admin-dashboard">Loading Admin Analytics...</div>;
    if (error) return <div className="admin-dashboard text-orange">{error}</div>;

    return (
        <div className="admin-dashboard">
            <header className="admin-header">
                <h1>System Administration</h1>
                <p>JEGA Facility - Health & Utilization Metrics</p>
            </header>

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
        </div>
    );
};