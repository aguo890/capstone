import React, { useState, useEffect } from 'react';
import axios from 'axios'; // Make sure axios is imported
import { StudentActivityCard } from '../components/StudentActivityCard';
import './StudentActivityPage.css';

// TypeScript interface for the student data from the API
interface Student {
    id: number;
    name: string;
    computer_name: string; // Snake_case from the database
    risk_level: 'Low' | 'Medium' | 'High' | 'Critical';
    current_browsed_url: string;
    last_screenshot_url: string;
    // last_seen is available from the API but not used in the card, which is fine
}

export const StudentActivityPage = () => {
    // State to hold the list of online students
    const [students, setStudents] = useState<Student[]>([]);
    // State to manage loading UI
    const [loading, setLoading] = useState<boolean>(true);
    // State to handle any errors during the fetch
    const [error, setError] = useState<string | null>(null);

    useEffect(() => {
        // Function to fetch data from the backend
        const fetchStudentActivity = async () => {
            try {
                // The API endpoint we defined in main.py
                const response = await axios.get<Student[]>('http://127.0.0.1:8000/api/activity/students');
                setStudents(response.data); // Set the state with the fetched data
            } catch (err) {
                console.error("Failed to fetch student activity:", err);
                setError("Could not load student data. Please ensure the backend server is running and accessible.");
            } finally {
                setLoading(false); // Stop loading, whether successful or not
            }
        };

        fetchStudentActivity();
    }, []); // The empty array [] ensures this effect runs only once on component mount

    return (
        <div className="content-card">
            <h1>Student Activity Dashboard</h1>
            <p>Live monitoring of student screens and application usage.</p>
            <div className="activity-controls">{/* Future filters */}</div>

            {/* --- Conditional Rendering Logic --- */}
            <div className="activity-grid">
                {loading && <p>Loading student activity...</p>}

                {error && <p style={{ color: 'red' }}>{error}</p>}

                {!loading && !error && students.length === 0 && (
                    <p>No students are currently online.</p>
                )}

                {!loading && !error && students.length > 0 && (
                    students.map((student) => (
                        <StudentActivityCard key={student.id} student={student} />
                    ))
                )}
            </div>
        </div>
    );
};