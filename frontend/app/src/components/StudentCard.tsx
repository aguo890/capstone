import React from 'react';
// FaUser import removed

// Define the type for the data this component will receive
export interface Device {
    id: number;
    macAddress: string;
    studentEmail: string;
}

interface StudentCardProps {
    device: Device;
    isOnline: boolean;
}

export const StudentCard: React.FC<StudentCardProps> = ({ device, isOnline }) => {
    // const emailPrefix = (device.studentEmail || 'unknown.user@example.com').split('@')[0];

    // const name = emailPrefix
    //     .replace('.', ' ')
    //     .replace(/(^\w|\s\w)/g, m => m.toUpperCase());

    const name = (device.studentEmail || '') // Use empty string as a fallback
        .split('@')[0]
        .replace('.', ' ')
        .replace(/(^\w|\s\w)/g, m => m.toUpperCase());

    const statusClass = isOnline ? 'status-online' : 'status-offline';
    const statusText = isOnline ? 'Online' : 'Offline';

    return (
        <div className={`student-card ${statusClass}`}>
            {/* FaUser component removed */}
            <div className="student-info" style={{ marginLeft: '15px' }}> {/* Added margin for alignment */}
                <span className="student-name">{name}</span>
                <span className="student-gwid">MAC: {device.macAddress}</span>
            </div>
            <div className="student-status">
                <span className="status-indicator"></span>
                <span className="status-text">{statusText}</span>
            </div>
        </div>
    );
};