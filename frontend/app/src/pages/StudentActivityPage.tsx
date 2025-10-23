import React from 'react';
import { StudentActivityCard } from '../components/StudentActivityCard';
import './StudentActivityPage.css'; // New CSS file for the page layout

// A TypeScript interface to define the shape of our student data
interface StudentData {
    id: number;
    name: string;
    computerName: string;
    screenshotUrl: string;
    currentUrl: string;
    riskLevel: 'Low' | 'Medium' | 'High' | 'Critical';
    lastUpdated: string;
}
// This snippet is inside StudentActivityPage.tsx

// VVV --- UPDATE THIS ARRAY --- VVV
const mockStudentData: StudentData[] = [
    {
        id: 1, name: 'Alice Smith', computerName: 'LAB-PC-01', screenshotUrl: 'https://via.placeholder.com/400x225.png/008000/FFFFFF?text=Activity+Looks+OK', currentUrl: 'https://www.university.edu/testing-portal', riskLevel: 'Low', lastUpdated: 'Updated 5s ago'
    }, // <-- CHANGED name to 'Alice Smith'
    {
        id: 2, name: 'Bob Jones', computerName: 'LAB-PC-02', screenshotUrl: 'https://via.placeholder.com/400x225.png/DC143C/FFFFFF?text=CRITICAL:+Social+Media', currentUrl: 'https://www.social-network.com/feed', riskLevel: 'Critical', lastUpdated: 'Updated 8s ago'
    }, // <-- CHANGED name to 'Bob Jones'
    {
        id: 3, name: 'Carol Taylor', computerName: 'LAB-PC-03', screenshotUrl: 'https://via.placeholder.com/400x225.png/FFD700/000000?text=MEDIUM:+News+Site', currentUrl: 'https://www.news-website.com/article', riskLevel: 'Medium', lastUpdated: 'Updated 2s ago'
    }, // <-- CHANGED name to 'Carol Taylor'
    {
        id: 4, name: 'Diana Miller', computerName: 'LAB-PC-04', screenshotUrl: 'https://via.placeholder.com/400x225.png/FF8C00/FFFFFF?text=HIGH:+Stack+Overflow', currentUrl: 'https://stackoverflow.com/questions/ask', riskLevel: 'High', lastUpdated: 'Updated 15s ago'
    }, // <-- Name is already consistent
    {
        id: 5, name: 'Ethan Jones', computerName: 'LAB-PC-05', screenshotUrl: 'https://via.placeholder.com/400x225.png/008000/FFFFFF?text=OK:+Testing+Portal', currentUrl: 'https://www.university.edu/testing-portal/section-2', riskLevel: 'Low', lastUpdated: 'Updated 4s ago'
    }, // <-- Name is already consistent
];
// ^^^ ----------------------- ^^^

export const StudentActivityPage = () => {
    return (
        <div className="content-card">
            <h1>Student Activity Dashboard</h1>
            <p>Live monitoring of student screens and application usage.</p>

            {/* Future: Add controls for sorting and filtering here */}
            <div className="activity-controls">
                {/* Placeholder for future filter buttons, e.g., "Show High Risk Only" */}
            </div>

            <div className="student-grid">
                {mockStudentData.map((student) => (
                    <StudentActivityCard key={student.id} student={student} />
                ))}
            </div>
        </div>
    );
};