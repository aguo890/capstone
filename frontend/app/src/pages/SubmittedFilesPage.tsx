import React, { useState, useEffect, useMemo } from 'react';
import axios from 'axios'; // Import Axios
import './FileSharingPage.css'; // Import the Golden Standard CSS
import './SubmittedFilesPage.css'; // Import only the special overrides

// The strictly typed interface matching the 'get_student_submissions_view' SQL query
interface StudentSubmissionRow {
    user_id: number;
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

export const SubmittedFilesPage = () => {
    const [submissionData, setSubmissionData] = useState<StudentSubmissionRow[]>([]);
    const [isLoading, setIsLoading] = useState(true);
    const [isZipping, setIsZipping] = useState(false);
    const [zipProgress, setZipProgress] = useState(0); // NEW: Track Percentage
    const [error, setError] = useState<string | null>(null);
    const [isDropdownOpen, setDropdownOpen] = useState(false);
    const [searchTerm, setSearchTerm] = useState('');

    useEffect(() => {
        setIsLoading(true);
        fetch(`${API_BASE_URL}/api/files/student`)
            .then(res => res.json())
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
                setError("Failed to load submissions.");
            })
            .finally(() => setIsLoading(false));
    }, []);

    // Filter Logic: Filters the live data based on the search term
    const filteredData = useMemo(() => {
        if (!searchTerm) return submissionData;

        const lowerTerm = searchTerm.toLowerCase();
        return submissionData.filter(row =>
            row.last_name.toLowerCase().includes(lowerTerm) ||
            row.first_name.toLowerCase().includes(lowerTerm) ||
            row.email.toLowerCase().includes(lowerTerm) ||
            (row.original_filename && row.original_filename.toLowerCase().includes(lowerTerm)) ||
            row.user_id.toString().includes(lowerTerm)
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

                // Special handling for composite 'student' column
                if (sortConfig.key === 'student') {
                    aValue = `${a.first_name} ${a.last_name}`.toLowerCase();
                    bValue = `${b.first_name} ${b.last_name}`.toLowerCase();
                }
                // Handle generic strings
                else if (typeof aValue === 'string') {
                    aValue = aValue.toLowerCase();
                    bValue = bValue?.toLowerCase();
                }

                // Push nulls to the bottom
                if (aValue === bValue) return 0;
                if (aValue === null || aValue === undefined) return 1;
                if (bValue === null || bValue === undefined) return -1;

                if (aValue < bValue) {
                    return sortConfig.direction === 'asc' ? -1 : 1;
                }
                if (aValue > bValue) {
                    return sortConfig.direction === 'asc' ? 1 : -1;
                }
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
        if (!sortConfig || sortConfig.key !== key) {
            return 'fa-sort'; // Default neutral icon
        }
        return sortConfig.direction === 'asc' ? 'fa-sort-up' : 'fa-sort-down';
    };

    const handleExportCSV = () => {
        // 1. Define Headers
        const headers = ['Student Name', 'GWID', 'Email', 'Computer', 'File Name', 'Size (Bytes)', 'Uploaded On'];

        // 2. Map Data to Rows (Sanitize with quotes to handle commas within data)
        const rows = filteredData.map(row => [
            `"${row.first_name} ${row.last_name}"`,
            `"${row.user_id}"`,
            `"${row.email}"`,
            `"${row.computer_name || 'Offline'}"`,
            `"${row.original_filename || 'No Submission'}"`,
            `"${row.file_size || 0}"`,
            `"${row.upload_timestamp ? new Date(row.upload_timestamp).toLocaleString() : '-'}"`
        ]);

        // 3. Construct CSV String
        const csvContent = [
            headers.join(','),
            ...rows.map(r => r.join(','))
        ].join('\n');

        // 4. Create Blob & Trigger Download
        const blob = new Blob([csvContent], { type: 'text/csv;charset=utf-8;' });
        const url = URL.createObjectURL(blob);
        const link = document.createElement('a');
        link.href = url;
        link.setAttribute('download', `student_submissions_${new Date().toISOString().split('T')[0]}.csv`);
        document.body.appendChild(link);
        link.click();
        document.body.removeChild(link);
        setDropdownOpen(false); // Close dropdown
    };

    const handleDownloadZip = async () => {
        // 1. Filter valid files from current view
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
            // 2. Request ZIP from Backend using Axios
            // Note: We cannot track "File 1... File 2..." strictly because the server zips in memory.
            // However, we CAN track the exact download percentage of the resulting zip file.
            const response = await axios.post(`${API_BASE_URL}/api/files/zip`,
                { filenames: filesToZip },
                {
                    responseType: 'blob', // CRITICAL: Treat response as binary
                    onDownloadProgress: (progressEvent) => {
                        const total = progressEvent.total || 0;
                        const current = progressEvent.loaded;

                        if (total > 0) {
                            // Standard Progress Calculation
                            const percent = Math.round((current / total) * 100);
                            setZipProgress(percent);
                        } else {
                            // Fallback if server doesn't send Content-Length (Chunked)
                            // We simulate progress to show activity
                            setZipProgress((prev) => (prev < 90 ? prev + 10 : prev));
                        }
                    }
                }
            );

            // 3. Create Blob & Trigger Download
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

    return (
        <div className="content-card">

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
                        disabled={isZipping}
                        style={{
                            minWidth: '200px',
                            position: 'relative',
                            overflow: 'hidden'
                        }}
                    >
                        {/* Background Progress Bar (Fill Effect) */}
                        {isZipping && (
                            <div style={{
                                position: 'absolute',
                                left: 0,
                                top: 0,
                                bottom: 0,
                                width: `${zipProgress}%`,
                                backgroundColor: 'rgba(0, 0, 0, 0.1)', // Subtle darken effect
                                transition: 'width 0.2s ease-in-out',
                                zIndex: 0
                            }} />
                        )}

                        {/* Foreground Text */}
                        <div style={{ position: 'relative', zIndex: 1 }}>
                            {isZipping ? (
                                <>
                                    {zipProgress === 0 ? (
                                        // Phase 1: Waiting for Server (Archiving)
                                        <>
                                            <i className="icon fa-solid fa-circle-notch fa-spin"></i>
                                            Archiving {filteredData.length} Files...
                                        </>
                                    ) : (
                                        // Phase 2: Downloading the Stream
                                        <>
                                            <i className="icon fa-solid fa-download"></i>
                                            Downloading: {zipProgress}%
                                        </>
                                    )}
                                </>
                            ) : (
                                <><i className="icon fa-solid fa-download"></i> Download All (.zip)</>
                            )}
                        </div>
                    </button>
                    <div className="dropdown-container">
                        <button className="btn btn-primary" onClick={() => setDropdownOpen(!isDropdownOpen)}>
                            Export
                            <i className={`icon fa-solid fa-caret-down ${isDropdownOpen ? 'open' : ''}`}></i>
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
                {!isLoading && !error && filteredData.length === 0 && (
                    <div style={{ textAlign: 'center', padding: '20px', color: '#666' }}>
                        <i className="fa-solid fa-folder-open" style={{ fontSize: '40px', marginBottom: '10px' }}></i>
                        <p>No files have been submitted yet</p>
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
                                    GWID/ID <i className={`icon fa-solid ${getSortIcon('user_id')}`}></i>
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
                                    Uploaded On <i className={`icon fa-solid ${getSortIcon('upload_timestamp')}`}></i>
                                </th>
                                <th className="col-center col-actions">Actions</th>
                            </tr>
                        </thead>
                        <tbody>
                            {sortedData.map((row) => (
                                // CRITICAL FIX: Unique key per file, not per student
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
                                        {row.file_id && row.stored_filename ? (
                                            <a
                                                href={`${API_BASE_URL}/api/download/${row.stored_filename}`}
                                                className="download-link"
                                                target="_blank"
                                                rel="noopener noreferrer"
                                                download={row.original_filename || "download"}
                                            >
                                                Download
                                            </a>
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
        // End Content Card
    );
};