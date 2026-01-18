// frontend/app/src/components/StudentCard.tsx

import React from 'react';
import './StudentCard.css';

export interface Device {
    id: number;
    name: string;
    mac_address: string;
    ip_address: string;
    student_gwid?: string;    // ADDED: Phase 10 Data Field
    student_email?: string | null;
    first_name?: string | null;
    last_name?: string | null;
    is_online: boolean;
}

interface StudentCardProps {
    device: Device;
    isOnline: boolean;
}

export const StudentCard: React.FC<StudentCardProps> = ({ device, isOnline }) => {

    // Logic: Use real name if logged in, otherwise default to "Empty" or parse email
    let displayName = "Vacant";
    if (device.first_name && device.last_name) {
        displayName = `${device.first_name} ${device.last_name}`;
    } else if (device.student_email) {
        displayName = device.student_email.split('@')[0];
    }

    const statusClass = isOnline ? 'status-online' : 'status-offline';
    const statusText = isOnline ? 'Online' : 'Offline';

    return (
        <div className={`student-card ${statusClass}`}>

            <i className="fa-solid fa-user student-avatar"></i>

            <div className="student-info">
                {/* 1. Show Student Name */}
                <span className="student-name">{displayName}</span>

                {/* 2. Show Computer Name and (GWID if Online / MAC if Offline) */}
                <span className="student-gwid" style={{ fontSize: '0.75rem', color: '#718096' }}>
                    {device.name} <br />
                    <span style={{ fontSize: '0.65rem', opacity: 0.7 }}>
                        {isOnline && device.student_gwid ? device.student_gwid : device.mac_address}
                    </span>
                </span>
            </div>

            <div className="student-status">
                <span className="status-indicator"></span>
                <span className="status-text">{statusText}</span>
            </div>
        </div>
    );
};