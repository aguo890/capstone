// src/components/LabOverview.tsx
import React, { useState, useEffect } from 'react';
import { StudentCard, Device } from './StudentCard';

interface ApiResponse {
    devices: Device[]; // It's an array of Device objects
}
export const LabOverview = () => {
    const [devices, setDevices] = useState<Device[]>([]);
    const [loading, setLoading] = useState<boolean>(true);
    const [error, setError] = useState<string | null>(null);

    useEffect(() => {
        const fetchDevices = async () => {
            try {
                // This part is perfect, no changes needed
                const response = await fetch('http://127.0.0.1:8000/get_devices');
                if (!response.ok) {
                    throw new Error(`HTTP Error: ${response.status}`);
                }
                const data: ApiResponse = await response.json();

                // --- THIS IS THE FIX ---
                // The data is ALREADY in the correct format. No mapping needed!
                // Just set the state directly from the API response.
                setDevices(data.devices);

            } catch (err: any) {
                setError(`Failed to fetch devices. Is the backend server running? \n${err.message}`);
            } finally {
                setLoading(false);
            }
        };

        fetchDevices();
    }, []);

    const totalStudents = 30; // Static class size for the progress bar
    const onlineCount = devices.length;
    const progress = (onlineCount / totalStudents) * 100;

    return (
        <main className="main-content">
            <div className="content-card">
                <h1>Lab Overview: CS 101 - Section 12</h1>

                <div className="lab-summary">
                    <div className="stats-text">
                        <strong>{onlineCount} / {totalStudents}</strong> Students Online
                    </div>
                    <div className="progress-bar-container">
                        <div className="progress-bar-fill" style={{ width: `${progress}%` }}></div>
                    </div>
                </div>

                <div className="student-grid">
                    {loading && <p>Loading device data...</p>}
                    {error && <p style={{ color: 'red' }}>{error}</p>}
                    {!loading && !error && devices.map((device, index) => (
                        <StudentCard
                            key={device.id}
                            device={device}
                            // Just for visual variety, we make every 3rd one offline
                            isOnline={index % 3 !== 1}
                        />
                    ))}
                </div>
            </div>
        </main>
    );
};