
import React, { useState, useEffect, useMemo } from 'react';
import axios from 'axios'; // Import Axios
import { useAuth } from '../context/AuthContext'; // Access User Context
import './FileSharingPage.css'; // Import the Golden Standard CSS
import './SubmittedFilesPage.css'; // Import only the special overrides

// --- STRICT TYPES ---
interface StudentSubmissionRow {
    user_id: string; // GWIDs are strings
    first_name: string;
    last_name: string;
    email: string;
    file_id: number | null;
    original_filename: string | null;
    stored_filename: string | null;
    file_size: number | null;
    upload_timestamp: string | null;
    computer_name: string | null;
}

const API_BASE_URL = 'http://localhost:8000';

const formatBytes = (bytes: number, decimals = 2) => {
    if (bytes === 0) return '0 Bytes';
    const k = 1024;
    const dm = decimals < 0 ? 0 : decimals;
    const sizes = ['Bytes', 'KB', 'MB', 'GB', 'TB'];
    const i = Math.floor(Math.log(bytes) / Math.log(k));
    return parseFloat((bytes / Math.pow(k, i)).toFixed(dm)) + ' ' + sizes[i];
};

// --- HELPER HOOK: Makes localStorage reactive ---
// This polls localStorage so the table updates immediately when you use the Sidebar
function useActiveSectionId() {
    const [sectionId, setSectionId] = useState<string | null>(localStorage.getItem('activeSectionId'));

    useEffect(() => {
        const intervalId = setInterval(() => {
            const current = localStorage.getItem('activeSectionId');
            if (current !== sectionId) {
                setSectionId(current);
            }
        }, 500); // Check every 500ms for sidebar changes

        return () => clearInterval(intervalId);
    }, [sectionId]);

    return sectionId;
}

export const SubmittedFilesPage = () => {
    // 1. Use the helper hook to get the REAL active section
    const activeSectionId = useActiveSectionId();
    const { user } = useAuth(); // Get the current user state

    // NEW: Read the active course name directly from localStorage, like the sidebar
    const [activeCourseName, setActiveCourseName] = useState<string | null>(localStorage.getItem('activeCourseName'));

    // This effect keeps the course name synchronized with the sidebar
    useEffect(() => {
        const handleStorageChange = () => {
            setActiveCourseName(localStorage.getItem('activeCourseName'));
        };

        // Listen for the custom 'storage' event dispatched by the sidebar
        window.addEventListener('storage', handleStorageChange);

        // Clean up the listener when the component unmounts
        return () => {
            window.removeEventListener('storage', handleStorageChange);
        };
    }, []);

    const [submissionData, setSubmissionData] = useState<StudentSubmissionRow[]>([]);
    const [isLoading, setIsLoading] = useState(false);
    const [isZipping, setIsZipping] = useState(false);
    const [zipProgress, setZipProgress] = useState(0);
    const [error, setError] = useState<string | null>(null);
    const [isDropdownOpen, setDropdownOpen] = useState(false);
    const [searchTerm, setSearchTerm] = useState('');

    // 3. Fetch Data whenever activeSectionId changes
    useEffect(() => {
        if (!activeSectionId) {
            setSubmissionData([]);
            setIsLoading(false);
            return;
        }

        setIsLoading(true);
        setError(null);

        const token = localStorage.getItem('token');
        if (!token) {
            setError("Authentication error. Please log in again.");
            setIsLoading(false);
            return;
        }

        fetch(`${API_BASE_URL}/api/files/student?section_id=${activeSectionId}`, {
            headers: {
                'Authorization': `Bearer ${token}`
            }
        })
            .then(res => {
                if (res.status === 401) {
                    throw new Error("Your session has expired. Please log in again.");
                }
                if (!res.ok) {
                    throw new Error("Failed to fetch data from the server.");
                }
                return res.json();
            })
            .then(data => {
                if (Array.isArray(data)) {
                    setSubmissionData(data);
                } else {
                    console.error("API returned non-array data:", data);
                    setSubmissionData([]);
                }
            })
            .catch(err => {
                console.error("Failed to load submissions", err);
                setError(err.message || "Failed to load submissions.");
            })
            .finally(() => setIsLoading(false));
    }, [activeSectionId]); // <--- CRITICAL: Re-run when sidebar changes section

    // --- Filtering Logic ---
    const filteredData = useMemo(() => {
        if (!searchTerm) return submissionData;

        const lowerTerm = searchTerm.toLowerCase();
        return submissionData.filter(row =>
            row.last_name.toLowerCase().includes(lowerTerm) ||
            row.first_name.toLowerCase().includes(lowerTerm) ||
            row.email.toLowerCase().includes(lowerTerm) ||
            (row.original_filename && row.original_filename.toLowerCase().includes(lowerTerm)) ||
            (row.user_id && row.user_id.toLowerCase().includes(lowerTerm))
        );
    }, [submissionData, searchTerm]);

    // --- Sorting Logic ---
    const [sortConfig, setSortConfig] = useState<{ key: string; direction: 'asc' | 'desc' } | null>(null);

    const sortedData = useMemo(() => {
        let sortableItems = [...filteredData];
        if (sortConfig !== null) {
            sortableItems.sort((a, b) => {
                let aValue: any = a[sortConfig.key as keyof StudentSubmissionRow];
                let bValue: any = b[sortConfig.key as keyof StudentSubmissionRow];

                if (sortConfig.key === 'student') {
                    aValue = `${a.first_name} ${a.last_name}`.toLowerCase();
                    bValue = `${b.first_name} ${b.last_name}`.toLowerCase();
                }
                else if (typeof aValue === 'string') {
                    aValue = aValue.toLowerCase();
                    bValue = bValue?.toLowerCase();
                }

                if (aValue === bValue) return 0;
                if (aValue === null || aValue === undefined) return 1;
                if (bValue === null || bValue === undefined) return -1;

                if (aValue < bValue) return sortConfig.direction === 'asc' ? -1 : 1;
                if (aValue > bValue) return sortConfig.direction === 'asc' ? 1 : -1;
                return 0;
            });
        }
        return sortableItems;
    }, [filteredData, sortConfig]);

    const requestSort = (key: string) => {
        let direction: 'asc' | 'desc' = 'asc';
        if (sortConfig && sortConfig.key === key && sortConfig.direction === 'asc') {
            direction = 'desc';
        }
        setSortConfig({ key, direction });
    };

    const getSortIcon = (key: string) => {
        if (!sortConfig || sortConfig.key !== key) return 'fa-sort';
        return sortConfig.direction === 'asc' ? 'fa-sort-up' : 'fa-sort-down';
    };

    const handleExportCSV = () => {
        const headers = ['Student Name', 'GWID', 'Email', 'Computer', 'File Name', 'Size (Bytes)', 'Uploaded On'];
        const rows = filteredData.map(row => [
            `"${row.first_name} ${row.last_name}"`,
            `"${row.user_id}"`,
            `"${row.email}"`,
            `"${row.computer_name || 'Offline'}"`,
            `"${row.original_filename || 'No Submission'}"`,
            `"${row.file_size || 0}"`,
            `"${row.upload_timestamp ? new Date(row.upload_timestamp).toLocaleString() : '-'}"`
        ]);

        const csvContent = [headers.join(','), ...rows.map(r => r.join(','))].join('\n');
        const blob = new Blob([csvContent], { type: 'text/csv;charset=utf-8;' });
        const url = URL.createObjectURL(blob);
        const link = document.createElement('a');
        link.href = url;
        link.setAttribute('download', `student_submissions_${new Date().toISOString().split('T')[0]}.csv`);
        document.body.appendChild(link);
        link.click();
        document.body.removeChild(link);
        setDropdownOpen(false);
    };

    const handleDownloadZip = async () => {
        const filesToZip = filteredData
            .map(r => r.stored_filename)
            .filter((f): f is string => f !== null && f !== "");

        if (filesToZip.length === 0) {
            alert("No files available to zip in the current view.");
            return;
        }

        setIsZipping(true);
        setZipProgress(0);

        try {
            const token = localStorage.getItem('token');
            const response = await axios.post(`${API_BASE_URL}/api/files/zip`,
                { filenames: filesToZip, section_id: activeSectionId },
                {
                    headers: { Authorization: `Bearer ${token}` },
                    responseType: 'blob',
                    onDownloadProgress: (progressEvent) => {
                        const total = progressEvent.total || 0;
                        const current = progressEvent.loaded;
                        if (total > 0) {
                            const percent = Math.round((current / total) * 100);
                            setZipProgress(percent);
                        } else {
                            setZipProgress((prev) => (prev < 90 ? prev + 10 : prev));
                        }
                    }
                }
            );

            const blob = new Blob([response.data], { type: 'application/zip' });
            const url = window.URL.createObjectURL(blob);
            const link = document.createElement('a');
            link.href = url;
            link.setAttribute('download', `class_submissions_${new Date().toISOString().split('T')[0]}.zip`);
            document.body.appendChild(link);
            link.click();
            document.body.removeChild(link);
            window.URL.revokeObjectURL(url);
        } catch (err) {
            console.error("Zip Download Error:", err);
            alert("Failed to download ZIP. Please try again.");
        } finally {
            setIsZipping(false);
            setZipProgress(0);
        }
    };

    const handleDownloadFile = async (fileId: number, originalName: string) => {
        try {
            const token = localStorage.getItem('token'); // Get your JWT
            const response = await axios.get(
                `${API_BASE_URL}/api/files/download/${fileId}`,
                {
                    headers: { Authorization: `Bearer ${token}` },
                    responseType: 'blob', // Important for files
                }
            );

            // Create a hidden link to trigger the download
            const url = window.URL.createObjectURL(new Blob([response.data]));
            const link = document.createElement('a');
            link.href = url;
            link.setAttribute('download', originalName);
            document.body.appendChild(link);
            link.click();
            link.parentNode?.removeChild(link);
        } catch (err) {
            console.error("Download failed", err);
            alert("Could not download file. You may need to log in again.");
        }
    };

    return (
        <div className="content-card">
            {/* Context Header */}
            <div className="toolbar" style={{ justifyContent: 'space-between', alignItems: 'center', borderBottom: '2px solid #f0f0f0', marginBottom: '15px', paddingBottom: '15px' }}>
                <div style={{ display: 'flex', flexDirection: 'column' }}>
                    {!activeSectionId ? (
                        <h2 style={{ margin: 0, color: '#dc3545', fontSize: '1.2rem' }}>
                            <i className="fa-solid fa-triangle-exclamation"></i> No Class Selected
                        </h2>
                    ) : (
                        <>
                            <h2 style={{ margin: 0, color: '#333', fontSize: '1.5rem', display: 'flex', alignItems: 'center', gap: '10px' }}>
                                <i className="fa-solid fa-chalkboard-user" style={{ color: '#007bff' }}></i>
                                {activeCourseName ? activeCourseName : `Section #${activeSectionId}`}
                            </h2>
                        </>
                    )}
                </div>
                {activeSectionId && (
                    <div style={{ textAlign: 'right' }}>
                        <span className="badge badge-success" style={{ padding: '8px 12px', fontSize: '0.85rem', borderRadius: '20px', backgroundColor: '#e6f4ea', color: '#1e7e34', border: '1px solid #c3e6cb' }}>
                            <i className="fa-solid fa-signal"></i> Live Connection
                        </span>
                    </div>
                )}
            </div>

            <div className="toolbar">
                <div className="search-container">
                    <i className="icon fa-solid fa-magnifying-glass"></i>
                    <input
                        type="search"
                        placeholder="Search by student, file name, or GWID..."
                        value={searchTerm}
                        onChange={(e) => setSearchTerm(e.target.value)}
                    />
                </div>
                <div className="page-actions">
                    <button
                        className="btn btn-secondary"
                        onClick={handleDownloadZip}
                        disabled={isZipping || !activeSectionId || filteredData.length === 0}
                        style={{ minWidth: '200px', position: 'relative', overflow: 'hidden' }}
                    >
                        {isZipping && (
                            <div style={{
                                position: 'absolute', left: 0, top: 0, bottom: 0, width: `${zipProgress}%`,
                                backgroundColor: 'rgba(0, 0, 0, 0.1)', transition: 'width 0.2s ease-in-out', zIndex: 0
                            }} />
                        )}
                        <div style={{ position: 'relative', zIndex: 1 }}>
                            {isZipping ? (
                                zipProgress === 0 ? <><i className="fa-solid fa-circle-notch fa-spin"></i> Archiving...</> : <><i className="fa-solid fa-download"></i> {zipProgress}%</>
                            ) : (
                                <><i className="icon fa-solid fa-download"></i> Download All (.zip)</>
                            )}
                        </div>
                    </button>
                    <div className="dropdown-container">
                        <button className="btn btn-primary" onClick={() => setDropdownOpen(!isDropdownOpen)}>
                            Export <i className={`icon fa-solid fa-caret-down ${isDropdownOpen ? 'open' : ''}`}></i>
                        </button>
                        {isDropdownOpen && (
                            <ul className="dropdown-menu">
                                <li onClick={handleExportCSV}>Export as .CSV</li>
                            </ul>
                        )}
                    </div>
                </div>
            </div>

            <div className="file-list-section">
                {isLoading && (
                    <div style={{ textAlign: 'center', padding: '20px' }}>
                        <i className="fa-solid fa-spinner fa-spin"></i> Loading data...
                    </div>
                )}

                {!isLoading && !error && filteredData.length === 0 && (
                    <div style={{ textAlign: 'center', padding: '20px', color: '#666' }}>
                        <i className="fa-solid fa-folder-open" style={{ fontSize: '40px', marginBottom: '10px' }}></i>
                        <p>{activeSectionId ? "No files have been submitted yet" : "Select a class to view submissions"}</p>
                    </div>
                )}

                {filteredData.length > 0 && (
                    <table>
                        <thead>
                            <tr>
                                <th className="sortable col-student" onClick={() => requestSort('student')}>
                                    Student <i className={`icon fa-solid ${getSortIcon('student')}`}></i>
                                </th>
                                <th className="sortable col-center col-gwid" onClick={() => requestSort('user_id')}>
                                    GWID <i className={`icon fa-solid ${getSortIcon('user_id')}`}></i>
                                </th>
                                <th className="sortable col-email" onClick={() => requestSort('email')}>
                                    Email <i className={`icon fa-solid ${getSortIcon('email')}`}></i>
                                </th>
                                <th className="sortable col-center col-computer" onClick={() => requestSort('computer_name')}>
                                    Computer <i className={`icon fa-solid ${getSortIcon('computer_name')}`}></i>
                                </th>
                                <th className="sortable col-name" onClick={() => requestSort('original_filename')}>
                                    File Name <i className={`icon fa-solid ${getSortIcon('original_filename')}`}></i>
                                </th>
                                <th className="sortable col-center col-size" onClick={() => requestSort('file_size')}>
                                    Size <i className={`icon fa-solid ${getSortIcon('file_size')}`}></i>
                                </th>
                                <th className="sortable col-center col-date" onClick={() => requestSort('upload_timestamp')}>
                                    Uploaded <i className={`icon fa-solid ${getSortIcon('upload_timestamp')}`}></i>
                                </th>
                                <th className="col-center col-actions">Actions</th>
                            </tr>
                        </thead>
                        <tbody>
                            {sortedData.map((row) => (
                                <tr key={row.file_id ? `file-${row.file_id}` : `student-${row.user_id}`}>
                                    <td className="col-student">{row.first_name} {row.last_name}</td>
                                    <td className="col-center">{row.user_id}</td>
                                    <td>{row.email}</td>
                                    <td className="col-center">{row.computer_name || <span className="offline">Offline</span>}</td>
                                    <td className="filename-cell" title={row.original_filename || ""}>
                                        {row.original_filename || <span className="no-submission">No Submission</span>}
                                    </td>
                                    <td className="col-center">{row.file_size !== null ? formatBytes(row.file_size) : "-"}</td>
                                    <td className="col-center">{row.upload_timestamp ? new Date(row.upload_timestamp).toLocaleString() : "-"}</td>
                                    <td className="col-center">
                                        {row.file_id && row.stored_filename && activeSectionId ? (
                                            <button
                                                onClick={() => handleDownloadFile(
                                                    row.file_id!,
                                                    row.original_filename || 'download'
                                                )}
                                                className="btn-link-style"
                                                style={{
                                                    background: 'none',
                                                    border: 'none',
                                                    color: '#007bff',
                                                    textDecoration: 'underline',
                                                    cursor: 'pointer',
                                                    padding: 0
                                                }}
                                            >
                                                Download
                                            </button>
                                        ) : (
                                            <span className="text-muted">-</span>
                                        )}
                                    </td>
                                </tr>
                            ))}
                        </tbody>
                    </table>
                )}
            </div>
        </div>
    );
};