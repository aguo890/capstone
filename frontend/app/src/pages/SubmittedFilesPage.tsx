import React, { useState, useEffect, useMemo } from 'react';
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
            row.email.toLowerCase().includes(lowerTerm)
        );
    }, [submissionData, searchTerm]);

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
                    <button className="btn btn-secondary">
                        <i className="icon fa-solid fa-download"></i> Download All (.zip)
                    </button>
                    <div className="dropdown-container">
                        <button className="btn btn-primary" onClick={() => setDropdownOpen(!isDropdownOpen)}>
                            Export
                            <i className={`icon fa-solid fa-caret-down ${isDropdownOpen ? 'open' : ''}`}></i>
                        </button>
                        {isDropdownOpen && (
                            <ul className="dropdown-menu">
                                <li>Export as .CSV</li>
                                <li>Export as Excel</li>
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
                                <th className="sortable col-student">Student <i className="icon fa-solid fa-sort"></i></th>
                                <th className="sortable col-center col-gwid">GWID/ID<i className="icon fa-solid fa-sort"></i></th>
                                <th className="sortable col-email">Email<i className="icon fa-solid fa-sort"></i></th>
                                <th className="sortable col-center col-computer">Computer<i className="icon fa-solid fa-sort"></i></th>
                                <th className="sortable col-name">File Name<i className="icon fa-solid fa-sort"></i></th>
                                <th className="sortable col-center col-size">Size<i className="icon fa-solid fa-sort"></i></th>
                                <th className="sortable col-center col-date">Uploaded On<i className="icon fa-solid fa-sort"></i></th>
                                <th className="col-center col-actions">Actions</th>
                            </tr>
                        </thead>
                        <tbody>
                            {filteredData.map((row) => (
                                <tr key={row.user_id}>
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
    );
};