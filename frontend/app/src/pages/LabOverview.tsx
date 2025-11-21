// frontend/app/src/components/LabOverview.tsx
import React, { useState, useEffect } from 'react';
import { useParams } from 'react-router-dom'; // <--- KEY IMPORT
import { StudentCard, Device } from './StudentCard';
import './LabOverview.css';

interface ApiResponse {
    devices: Device[];
}

export const LabOverview = () => {
    // 1. GET ID FROM URL (Defined in App.tsx route: /lab-overview/:sectionId)
    const { sectionId } = useParams<{ sectionId: string }>();

    const [devices, setDevices] = useState<Device[]>([]);
    const [loading, setLoading] = useState<boolean>(true);
    const [error, setError] = useState<string | null>(null);
    // --- FIX START ---
    // 1. Initialize State ONLY once using the value we saved in LabSectionPage.
    // No need for "setSectionName" because we don't change it once loaded here.
    const [sectionName] = useState<string>(() => {
        const storedName = localStorage.getItem('activeCourseName');
        return storedName ? storedName : `Section ${sectionId}`;
    });
    // --- FIX END ---

    // 2. FETCH LOGIC - Now tied to the URL ID
    useEffect(() => {
        if (!sectionId) return;

        const fetchDevices = async () => {
            setLoading(true);
            try {
                // Pass the ID to backend
                const response = await fetch(`http://127.0.0.1:8000/get_devices?section_id=${sectionId}`);
                if (!response.ok) {
                    throw new Error(`HTTP Error: ${response.status}`);
                }
                const data: ApiResponse = await response.json();
                setDevices(data.devices);
                setError(null);
            } catch (err: any) {
                setError(`Failed to fetch devices. \n${err.message}`);
            } finally {
                setLoading(false);
            }
        };

        fetchDevices();
    }, [sectionId]); // <--- RE-RUNS IF URL CHANGES

    // 3. CALCS
    const totalStudents = 30;
    const onlineCount = devices.length;
    const progress = (onlineCount / totalStudents) * 100;

    return (
        <div className="content-card">
            <h1>Lab Overview: {sectionName}</h1>

            <div className="lab-summary">
                <div className="stats-text">
                    <strong>{onlineCount}</strong> Students Online
                </div>
                <div className="progress-bar-container">
                    <div className="progress-bar-fill" style={{ width: `${progress}%` }}></div>
                </div>
            </div>

            <div className="student-grid">
                {loading && <p>Loading section data...</p>}
                {error && <p style={{ color: 'red' }}>{error}</p>}

                {!loading && !error && devices.length === 0 && (
                    <div style={{ gridColumn: "1 / -1", textAlign: "center", padding: "20px" }}>
                        <p><strong>No Active Connections Found</strong></p>
                        <small>Check if students are assigned to Section {sectionId} in database.</small>
                    </div>
                )}

                {!loading && !error && devices.map((device) => (
                    <StudentCard
                        key={device.id}
                        device={device}
                        isOnline={device.is_online}
                    />
                ))}
            </div>
        </div>
    );
};