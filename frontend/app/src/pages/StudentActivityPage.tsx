import React, { useState, useEffect } from 'react';
import axios from 'axios';
import { StudentActivityCard } from './StudentActivityCard';
import { StudentListItem } from './StudentListItem';
import './StudentActivityPage.css';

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

    // State for the view toggle (Persisted)
    const [viewMode, setViewMode] = useState<'grid' | 'list'>(() => {
        const saved = localStorage.getItem('studentActivity_viewMode');
        return (saved === 'list' || saved === 'grid') ? saved : 'grid';
    });

    // Save preference
    useEffect(() => {
        localStorage.setItem('studentActivity_viewMode', viewMode);
    }, [viewMode]);

    useEffect(() => {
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

        // Initial fetch
        fetchStudentActivity();

        // Auto-refresh every 2 seconds (Live Activity Pulse)
        const intervalId = setInterval(fetchStudentActivity, 2000);

        // Cleanup interval on component unmount
        return () => clearInterval(intervalId);
    }, []);

    return (
        <div className="content-card">
            {/* --- Mockup Activity Controls --- */}
            <div className="activity-controls">
                <div className="controls-left">
                    <button className="btn btn-primary">Freeze All Screens</button>
                    <button className="btn btn-secondary">Update All Screens</button>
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