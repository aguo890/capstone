// src/components/StudentOverview.tsx
import React, { useState, useEffect } from 'react';

interface SharedFile {
    id: number;
    original_filename: string;
    stored_filename: string;
    file_type: string;
    file_size: number;
    upload_timestamp: string;
}

interface StudentDevice {
    id: number;
    macAddress: string;
    studentEmail: string;
}

const API_BASE_URL = 'http://localhost:8000';

export const StudentOverview = () => {
    const [files, setFiles] = useState<SharedFile[]>([]);
    const [myDevice, setMyDevice] = useState<StudentDevice | null>(null);
    const [loading, setLoading] = useState<boolean>(true);
    const [error, setError] = useState<string | null>(null);

    // For demo purposes - in a real app, this would come from authentication
    const currentStudentEmail = "student@example.com";

    useEffect(() => {
        const fetchData = async () => {
            try {
                // Fetch files
                const filesResponse = await fetch(`${API_BASE_URL}/api/files`);
                if (!filesResponse.ok) {
                    throw new Error('Failed to fetch files from server.');
                }
                const filesData: SharedFile[] = await filesResponse.json();
                setFiles(filesData);

                // Fetch devices to find student's assigned device
                const devicesResponse = await fetch(`${API_BASE_URL}/get_devices`);
                if (!devicesResponse.ok) {
                    throw new Error('Failed to fetch device information.');
                }
                const devicesData = await devicesResponse.json();
                
                // Find the device assigned to current student
                const assignedDevice = devicesData.devices.find(
                    (device: StudentDevice) => device.studentEmail === currentStudentEmail
                );
                setMyDevice(assignedDevice || null);

                setError(null);
            } catch (err: any) {
                setError(err.message);
            } finally {
                setLoading(false);
            }
        };

        fetchData();
    }, []);

    const formatBytes = (bytes: number, decimals = 2): string => {
        if (bytes === 0) return '0 Bytes';
        const k = 1024;
        const dm = decimals < 0 ? 0 : decimals;
        const sizes = ['Bytes', 'KB', 'MB', 'GB', 'TB'];
        const i = Math.floor(Math.log(bytes) / Math.log(k));
        return parseFloat((bytes / Math.pow(k, i)).toFixed(dm)) + ' ' + sizes[i];
    };

    const totalFiles = files.length;
    const recentFiles = files.filter(file => {
        const uploadDate = new Date(file.upload_timestamp);
        const daysSinceUpload = (Date.now() - uploadDate.getTime()) / (1000 * 60 * 60 * 24);
        return daysSinceUpload <= 7;
    }).length;

    return (
        <main className="main-content">
            <div className="content-card">
                <h1>My Lab Dashboard</h1>

                {/* Device Information Section */}
                <div className="lab-summary">
                    <div className="stats-text">
                        <strong>My Device:</strong> {myDevice ? myDevice.macAddress : 'Not Assigned'}
                    </div>
                    <div className="device-status">
                        <span className={myDevice ? 'status-online' : 'status-offline'}>
                            {myDevice ? '● Connected' : '○ Not Connected'}
                        </span>
                    </div>
                </div>

                {/* Files Summary */}
                <div className="lab-summary" style={{ marginTop: '20px' }}>
                    <div className="stats-text">
                        <strong>{totalFiles}</strong> Available Files
                        {recentFiles > 0 && <span style={{ marginLeft: '15px', color: '#28a745' }}>
                            ({recentFiles} new this week)
                        </span>}
                    </div>
                </div>

                {/* Files Grid */}
                <div className="student-grid">
                    {loading && <p>Loading files...</p>}
                    {error && <p style={{ color: 'red' }}>{error}</p>}
                    {!loading && !error && files.length === 0 && (
                        <p>No files are currently available for download.</p>
                    )}
                    {!loading && !error && files.map((file) => (
                        <div key={file.id} className="student-card">
                            <div className="student-card-header">
                                <div className="file-icon">📄</div>
                                <div className="file-info">
                                    <strong>{file.original_filename}</strong>
                                    <div className="file-meta">
                                        {formatBytes(file.file_size)} • {new Date(file.upload_timestamp).toLocaleDateString()}
                                    </div>
                                </div>
                            </div>
                            <div className="student-card-actions">
                                <a 
                                    href={`${API_BASE_URL}/api/downloads/${file.stored_filename}`}
                                    className="download-button"
                                    download
                                >
                                    Download
                                </a>
                            </div>
                        </div>
                    ))}
                </div>
            </div>
        </main>
    );
};