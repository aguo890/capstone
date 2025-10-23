import React from 'react';
import './StudentActivityCard.css';

// Reuse or import the StudentData interface
interface StudentData {
    id: number;
    name: string;
    computerName: string;
    screenshotUrl: string;
    currentUrl: string;
    riskLevel: 'Low' | 'Medium' | 'High' | 'Critical';
    lastUpdated: string;
}

interface StudentActivityCardProps {
    student: StudentData;
}
// ... imports and interfaces remain the same

export const StudentActivityCard: React.FC<StudentActivityCardProps> = ({ student }) => {
    const getRiskClass = (level: string) => `risk-badge risk-${level.toLowerCase()}`;

    return (
        <div className="student-card">
            <div className="card-screenshot">
                {/* The risk badge is NO LONGER here */}
                <img src={student.screenshotUrl} alt={`Screenshot of ${student.name}'s screen`} />
            </div>
            <div className="card-info">
                {/* MOVED: The risk badge is now the first item here */}
                <div className={getRiskClass(student.riskLevel)}>{student.riskLevel} Risk</div>

                <h3>{student.name}</h3>
                <p className="computer-name">{student.computerName}</p>
                <div className="current-activity">
                    <span>Active URL:</span>
                    <a href={student.currentUrl} target="_blank" rel="noopener noreferrer">
                        {student.currentUrl}
                    </a>
                </div>
                <small className="last-updated">{student.lastUpdated}</small>
            </div>
            <div className="card-actions">
                {/* ... action buttons remain unchanged */}
                <button className="action-btn">View Details</button>
                <button className="action-btn action-warn">Send Message</button>
                <button className="action-btn action-danger">Lock Screen</button>
            </div>
        </div>
    );
};