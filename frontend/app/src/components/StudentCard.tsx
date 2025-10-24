// frontend/app/src/components/StudentCard.tsx

import React from 'react';
import './StudentCard.css';

export interface Device {
    id: number;
    macAddress: string;
    studentEmail: string;
    is_online: boolean; // <-- ADD THIS PROPERTY
}

interface StudentCardProps {
    device: Device;
    isOnline: boolean;
}

export const StudentCard: React.FC<StudentCardProps> = ({ device, isOnline }) => {
    const name = (device.studentEmail || '')
        .split('@')[0]
        .replace('.', ' ')
        .replace(/(^\w|\s\w)/g, m => m.toUpperCase());

    const statusClass = isOnline ? 'status-online' : 'status-offline';
    const statusText = isOnline ? 'Online' : 'Offline';

    return (
        <div className={`student-card ${statusClass}`}>

            {/* --- FIX: RE-ADD THE ICON --- */}
            {/* This icon acts as the first flex item, which restores the layout. */}
            <i className="fa-solid fa-user student-avatar"></i>

            {/* --- FIX: REMOVE THE INLINE STYLE --- */}
            {/* The margin is now correctly handled by the .student-avatar class in the CSS file. */}
            <div className="student-info">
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