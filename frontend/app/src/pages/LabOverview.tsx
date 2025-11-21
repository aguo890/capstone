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

    // 2. FETCH LOGIC - Auto-refreshes every 2 seconds
    useEffect(() => {
        if (!sectionId) return;

        // Define the fetch function
        const fetchDevices = async () => {
            try {
                const response = await fetch(`http://127.0.0.1:8000/get_devices?section_id=${sectionId}`);
                if (!response.ok) {
                    throw new Error(`HTTP Error: ${response.status}`);
                }
                const data: ApiResponse = await response.json();
                setDevices(data.devices);
                setError(null);
            } catch (err: any) {
                console.error("Background fetch failed:", err);
                // We generally don't want to wipe the screen on a single failed background pulse,
                // but we can set error if you prefer.
            } finally {
                // Only turn off initial loading spinner
                setLoading(false);
            }
        };

        // Run immediately so we don't wait 2 seconds for the first render
        fetchDevices();

        // Set up the interval (2000ms = 2 seconds)
        const intervalId = setInterval(fetchDevices, 2000);

        // CLEANUP FUNCTION: Stops the timer if user leaves the page
        return () => clearInterval(intervalId);

    }, [sectionId]); // <--- Re-creates timer if Section ID changes

    // 3. CALCS
    // Use the array length dynamically instead of hardcoding 30
    // Note: Backend Phase 7 logic always returns 30 devices (Lab Capacity)
    const totalCapacity = devices.length;

    // Fix: Only count devices that are actually active (is_online = 1 or true)
    const onlineCount = devices.filter(d => d.is_online).length;

    // Prevent divide by zero while loading
    const progress = totalCapacity > 0 ? (onlineCount / totalCapacity) * 100 : 0;

    return (
        <div className="content-card">
            <h1>Lab Overview: {sectionName}</h1>

            <div className="lab-summary">
                <div className="stats-text">
                    {/* Shows "20/30 Devices Online" */}
                    <strong>{onlineCount}/{totalCapacity}</strong> Devices Online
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