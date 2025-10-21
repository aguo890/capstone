// src/components/LabOverview.tsx
import React, { useState, useEffect } from 'react';
import { StudentCard, Device } from './StudentCard';

// This is the expected structure of the API response
interface ApiResponse {
    devices: [number, string, string][]; // An array of arrays
}

export const LabOverview = () => {
    const [devices, setDevices] = useState<Device[]>([]);
    const [loading, setLoading] = useState<boolean>(true);
    const [error, setError] = useState<string | null>(null);

    useEffect(() => {
        const fetchDevices = async () => {
            try {
                const response = await fetch('http://127.0.0.1:7000/get_devices');
                if (!response.ok) {
                    throw new Error(`HTTP Error: ${response.status}`);
                }
                const data: ApiResponse = await response.json();

                // The API returns an array of arrays. We need to transform it
                // into an array of objects for easier use in React.
                const formattedDevices = data.devices.map(deviceArr => ({
                    id: deviceArr[0],
                    macAddress: deviceArr[1],
                    studentEmail: deviceArr[2],
                }));

                setDevices(formattedDevices);
            } catch (err: any) {
                setError(`Failed to fetch devices. Is the backend server running? \n${err.message}`);
            } finally {
                setLoading(false);
            }
        };

        fetchDevices();
    }, []); // The empty array [] means this effect runs only once when the component mounts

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