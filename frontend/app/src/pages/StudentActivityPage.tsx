import React, { useState, useEffect } from 'react';
import axios from 'axios';
import { StudentActivityCard } from './StudentActivityCard';
import { StudentListItem } from './StudentListItem';
import './StudentActivityPage.css';
import api from '../api/axiosConfig';

// TypeScript interface for the student data from the API
interface Student {
    id: number;
    name: string;
    computer_name: string;
    risk_level: 'Low' | 'Medium' | 'High' | 'Critical';
    current_browsed_url: string;
    last_screenshot_url: string;
}

export const StudentActivityPage = () => {
    // State for the student data
    const [students, setStudents] = useState<Student[]>([]);
    const [loading, setLoading] = useState<boolean>(true);
    const [error, setError] = useState<string | null>(null);
    const [actionStatus, setActionStatus] = useState<{ message: string; type: 'success' | 'error' } | null>(null);

    // Auto-Dismiss Toast Notification
    useEffect(() => {
        if (actionStatus) {
            const timer = setTimeout(() => {
                setActionStatus(null);
            }, 4000);
            return () => clearTimeout(timer);
        }
    }, [actionStatus]);

    // State for the view toggle (Persisted)
    const [viewMode, setViewMode] = useState<'grid' | 'list'>(() => {
        const saved = localStorage.getItem('studentActivity_viewMode');
        return (saved === 'list' || saved === 'grid') ? saved : 'grid';
    });

    const fetchStudentActivity = async () => {
        try {
            // --- JEGA SECURITY UPDATE ---
            // 1. Get Token
            const token = localStorage.getItem('token');

            // 2. Updated URL (Added /lab prefix) & Added Auth Headers
            const response = await axios.get<Student[]>('http://127.0.0.1:8000/api/lab/activity/students', {
                headers: {
                    'Authorization': `Bearer ${token}`
                }
            });
            setStudents(response.data);
            // Clear error if successful
            setError(null);
        } catch (err: any) {
            console.error("Failed to fetch student activity:", err);
            // Handle 401 specifically if needed
            if (err.response && err.response.status === 401) {
                setError("Session expired. Please log in again.");
            } else {
                setError("Could not load student data. Please ensure the backend server is running.");
            }
        } finally {
            setLoading(false);
        }
    };

    // Save preference
    useEffect(() => {
        localStorage.setItem('studentActivity_viewMode', viewMode);
    }, [viewMode]);

    useEffect(() => {
        // Initial fetch
        fetchStudentActivity();

        // Auto-refresh every 2 seconds (Live Activity Pulse)
        const intervalId = setInterval(fetchStudentActivity, 2000);

        // Cleanup interval on component unmount
        return () => clearInterval(intervalId);
    }, []);

    const handleRestartAllDevices = async () => {
        if (!window.confirm("Are you sure you want to restart all devices?")) {
            return;
        }
        try {
            await api.post('/api/lab/restart_all');
            setActionStatus({ message: "All devices restarted successfully.", type: 'success' });
            fetchStudentActivity();
        } catch (err: any) {
            const msg = err.response?.data?.detail || "Failed to restart devices.";
            setActionStatus({ message: msg, type: 'error' });
        }
    };

    return (
        <div className="content-card">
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

            {/* --- Mockup Activity Controls --- */}
            <div className="activity-controls">
                <div className="controls-left">
                    <button className="btn btn-primary">Freeze All Screens</button>
                    <button className="btn btn-secondary">Update All Screens</button>
                    <button className="btn btn-restart" onClick={handleRestartAllDevices}>Restart All Devices</button>
                    <span className="last-updated-text">Live Sync Active</span>
                </div>
                <div className="controls-right">
                    <div className="view-toggle">
                        <span>List</span>
                        <label className="switch">
                            <input
                                type="checkbox"
                                checked={viewMode === 'grid'}
                                onChange={() => setViewMode(prev => prev === 'grid' ? 'list' : 'grid')}
                            />
                            <span className="slider round"></span>
                        </label>
                        <span>Grid</span>
                    </div>
                </div>
            </div>

            {/* --- Conditional Rendering Logic --- */}
            <div className={viewMode === 'grid' ? 'activity-grid' : 'activity-list'}>
                {loading && <p>Loading student activity...</p>}

                {error && <p style={{ color: 'red' }}>{error}</p>}

                {!loading && !error && students.length === 0 && (
                    <p>No students are currently online.</p>
                )}

                {!loading && !error && students.length > 0 && (
                    students.map((student) =>
                        viewMode === 'grid' ? (
                            <StudentActivityCard key={student.id} student={student} />
                        ) : (
                            <StudentListItem key={student.id} student={student} />
                        )
                    )
                )}
            </div>
        </div>
    );
};