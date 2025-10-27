import React from 'react';
import './StudentListItem.css'; // We will create this CSS file next

// Interface for the component's props, reusing the same Student type
interface StudentListItemProps {
    student: {
        id: number;
        name: string;
        computer_name: string;
        risk_level: 'Low' | 'Medium' | 'High' | 'Critical';
        current_browsed_url: string;
    };
}

export const StudentListItem = ({ student }: StudentListItemProps) => {
    // A helper function to get the appropriate CSS class for the risk level
    const getRiskClass = (level: string) => {
        return `risk-badge risk-${level.toLowerCase()}`;
    };

    return (
        <div className="student-list-item">
            <div className="item-main-info">
                {/* Online status indicator */}
                <div className="status-indicator-online"></div>
                <div className="item-identity">
                    <div className="item-name">{student.name}</div>
                    <div className="item-computer">{student.computer_name}</div>
                </div>
            </div>
            <div className="item-activity-url">
                {/* Display the URL, which will be truncated by CSS if too long */}
                <span>{student.current_browsed_url}</span>
            </div>
            <div className="item-risk-level">
                <span className={getRiskClass(student.risk_level)}>
                    {student.risk_level}
                </span>
            </div>
        </div>
    );
};