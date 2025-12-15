// frontend/app/src/components/RosterModal.tsx

import React, { useState, useEffect, useRef } from 'react';
import axios from 'axios';
import { useAuth } from '../context/AuthContext';

export interface Student {
    id: string;
    first_name: string;
    last_name: string;
    email: string;
    role: 'student' | 'ta';
}

interface RosterModalProps {
    sectionId: number;
    onClose: () => void;
    onRosterChange: () => void;
}

const API_BASE_URL = 'http://localhost:8000';

export const RosterModal: React.FC<RosterModalProps> = ({ sectionId, onClose, onRosterChange }) => {
    const { user } = useAuth();
    const csvInputRef = useRef<HTMLInputElement>(null);

    const [students, setStudents] = useState<Student[]>([]);
    const [loading, setLoading] = useState(true);
    const [newStudentEmail, setNewStudentEmail] = useState("");

    // Feedback State
    const [msg, setMsg] = useState("");
    const [msgType, setMsgType] = useState<'success' | 'warning' | 'error' | null>(null);

    // 1. Fetch Roster
    const fetchRoster = async () => {
        setLoading(true);
        try {
            const res = await axios.get<Student[]>(`${API_BASE_URL}/api/sections/${sectionId}/roster`);
            setStudents(res.data);
        } catch (e) {
            console.error("Failed to load roster", e);
            setMsg("Failed to load student list.");
            setMsgType('error');
        } finally {
            setLoading(false);
        }
    };

    useEffect(() => {
        fetchRoster();
    }, [sectionId]);

    // 2. Actions
    const handleEnrollStudent = async () => {
        if (!newStudentEmail) return;
        setMsg("");

        try {
            await axios.post(`${API_BASE_URL}/api/sections/${sectionId}/enroll`, {
                email: newStudentEmail
            });
            setMsg("Student added successfully.");
            setMsgType('success');
            setNewStudentEmail("");
            await fetchRoster();
            onRosterChange();
        } catch (err: any) {
            setMsg(err.response?.data?.detail || "Failed to enroll.");
            setMsgType('error');
        }
    };

    const handlePromote = async (gwid: string) => {
        try {
            await axios.post(`${API_BASE_URL}/api/sections/${sectionId}/promote`, { student_gwid: gwid });
            setMsg("Promoted to Teaching Assistant.");
            setMsgType('success');
            await fetchRoster();
        } catch (err: any) {
            setMsg(err.response?.data?.detail || "Failed to promote.");
            setMsgType('error');
        }
    };

    const handleDemote = async (gwid: string) => {
        if (!window.confirm("Remove TA privileges?")) return;
        try {
            await axios.post(`${API_BASE_URL}/api/sections/${sectionId}/demote`, { student_gwid: gwid });
            setMsg("TA demoted to Student.");
            setMsgType('success');
            await fetchRoster();
        } catch (err: any) {
            setMsg(err.response?.data?.detail || "Failed to demote.");
            setMsgType('error');
        }
    };

    // 3. CSV Upload
    const handleCsvUpload = async (e: React.ChangeEvent<HTMLInputElement>) => {
        if (!e.target.files || e.target.files.length === 0) return;
        const file = e.target.files[0];

        const formData = new FormData();
        formData.append("file", file);

        setMsg("Uploading and processing...");
        setMsgType(null);

        try {
            const res = await axios.post(`${API_BASE_URL}/api/sections/${sectionId}/enroll/csv`, formData, {
                headers: { 'Content-Type': 'multipart/form-data' }
            });

            const { message, skipped_or_invalid } = res.data;

            await fetchRoster();
            onRosterChange();

            setMsg(message || "Import complete.");
            setMsgType(skipped_or_invalid > 0 ? 'warning' : 'success');

        } catch (err: any) {
            console.error("CSV Upload Error:", err);
            setMsg(err.response?.data?.detail || "Failed to upload CSV. Check format.");
            setMsgType('error');
        } finally {
            if (csvInputRef.current) csvInputRef.current.value = '';
        }
    };

    // Filters for sections
    const taList = students.filter(s => s.role === 'ta');
    const studentList = students.filter(s => s.role === 'student');

    return (
        <div className="roster-modal-overlay">
            <div className="roster-modal-content">
                <div className="roster-header">
                    <h2>Class Roster</h2>
                    <button onClick={onClose} className="close-roster-btn">✕</button>
                </div>

                <div className="roster-body">
                    {/* Add Student Form */}
                    <div className="enrollment-form">
                        <input
                            type="email"
                            placeholder="Student Email (must exist in system)"
                            className="enrollment-input"
                            value={newStudentEmail}
                            onChange={e => setNewStudentEmail(e.target.value)}
                        />
                        <button onClick={handleEnrollStudent} className="add-student-btn">Add</button>
                    </div>

                    {/* CSV Upload */}
                    <div style={{ textAlign: 'center', margin: '10px 0', padding: '10px 0', borderTop: '1px solid #eee', borderBottom: '1px solid #eee' }}>
                        <p style={{ marginBottom: '5px', fontSize: '0.9em' }}>Or import roster (CSV)</p>
                        <button
                            className="enter-section-btn"
                            style={{ fontSize: '0.85em', padding: '5px 10px', backgroundColor: '#666' }}
                            onClick={() => csvInputRef.current?.click()}
                        >
                            <i className="fa-solid fa-file-csv"></i> Upload CSV
                        </button>
                        <input type="file" ref={csvInputRef} accept=".csv" style={{ display: 'none' }} onChange={handleCsvUpload} />
                        <p style={{ fontSize: '0.75em', color: '#888', marginTop: '4px' }}>Required Headers: gwid, email</p>
                    </div>

                    {/* Messages */}
                    {msg && <p className={`roster-message ${msgType || ''}`}>{msg}</p>}

                    {/* List */}
                    {loading ? <p>Loading...</p> : (
                        <div className="student-list-container">
                            {students.length === 0 ? <p style={{ color: '#666' }}>No students enrolled.</p> : (
                                <>
                                    {/* --- 1. Teaching Assistants Section --- */}
                                    {taList.length > 0 && (
                                        <>
                                            <h4 style={{ margin: '10px 0 5px', color: '#d97706', fontSize: '0.9em', textTransform: 'uppercase' }}>
                                                Teaching Assistants
                                            </h4>
                                            {taList.map(ta => (
                                                <div key={ta.id} className="student-row" style={{ borderLeft: '3px solid #d97706', backgroundColor: '#fffbf0', display: 'flex', justifyContent: 'space-between', alignItems: 'center' }}>
                                                    <div>
                                                        <span className="student-name" style={{ fontWeight: 'bold' }}>{ta.last_name}, {ta.first_name}</span>
                                                        <span className="student-email" style={{ marginLeft: '10px', color: '#666', fontSize: '0.9em' }}>{ta.email}</span>
                                                    </div>
                                                    <div style={{ display: 'flex', gap: '10px', alignItems: 'center' }}>
                                                        <span title="Teaching Assistant">👑</span>
                                                        {user?.permissions.includes('roster:manage') && (
                                                            <button
                                                                className="icon-btn"
                                                                onClick={() => handleDemote(ta.id)}
                                                                title="Remove TA Status"
                                                                style={{ background: 'none', border: 'none', cursor: 'pointer', color: '#c0392b', fontSize: '1rem' }}
                                                            >
                                                                <i className="fa-solid fa-user-minus"></i>
                                                            </button>
                                                        )}
                                                    </div>
                                                </div>
                                            ))}
                                        </>
                                    )}

                                    {/* --- 2. Students Section --- */}
                                    <h4 style={{ margin: '15px 0 5px', color: '#666', fontSize: '0.9em', textTransform: 'uppercase' }}>
                                        Students
                                    </h4>
                                    {studentList.map(student => (
                                        <div key={student.id} className="student-row" style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center' }}>
                                            <div>
                                                <span className="student-name">{student.last_name}, {student.first_name}</span>
                                                <span className="student-email" style={{ marginLeft: '10px', color: '#666', fontSize: '0.9em' }}>{student.email}</span>
                                            </div>
                                            {user?.permissions.includes('roster:manage') && (
                                                <button
                                                    className="icon-btn"
                                                    onClick={() => handlePromote(student.id)}
                                                    title="Promote to TA"
                                                    style={{ background: 'none', border: 'none', cursor: 'pointer', color: '#d97706', fontSize: '1rem' }}
                                                >
                                                    <i className="fa-solid fa-crown"></i>
                                                </button>
                                            )}
                                        </div>
                                    ))}
                                </>
                            )}
                        </div>
                    )}
                </div>
            </div>
        </div>
    );
};