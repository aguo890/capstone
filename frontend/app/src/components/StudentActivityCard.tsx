import React from 'react';
import './StudentActivityCard.css'; // This now imports the correctly named CSS

export interface Student {
    id: number;
    name: string;
    computer_name: string;
    risk_level: 'Low' | 'Medium' | 'High' | 'Critical';
    current_browsed_url: string;
    last_screenshot_url: string;
}

interface StudentActivityCardProps {
    student: Student;
}

export const StudentActivityCard: React.FC<StudentActivityCardProps> = ({ student }) => {

    // This helper function now only returns the modifier class for colors
    const getRiskClass = (level: string) => {
        return `risk-${level.toLowerCase()}`;
    };

    return (
        <div className="activity-card">
            <img
                src={student.last_screenshot_url}
                alt={`Screenshot of ${student.name}'s screen`}
                className="activity-card__screenshot"
            />
            {/* The risk class is applied here for the top border color */}
            <div className={`activity-card__info-container`}>
                <div className="activity-card__details">
                    <div>
                        <div className="activity-card__name">{student.name}</div>
                        <div className="activity-card__computer">{student.computer_name}</div>
                    </div>
                    {/* The risk class is applied here for the badge background/text color */}
                    <div className={`activity-card__risk-badge ${getRiskClass(student.risk_level)}`}>
                        {student.risk_level}
                    </div>
                </div>
            </div>

            <div className="activity-card__url-container">
                <i className="fa-solid fa-globe"></i>
                <a
                    href={student.current_browsed_url}
                    className="activity-card__url"
                    title={student.current_browsed_url}
                    target="_blank"
                    rel="noopener noreferrer"
                >
                    {student.current_browsed_url}
                </a>
            </div>
        </div>
    );
};