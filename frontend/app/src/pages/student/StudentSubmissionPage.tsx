import React, { useState, useEffect, useRef, ChangeEvent, useCallback } from 'react';
import axios, { CancelTokenSource } from 'axios';
import { useAuth } from '../../context/AuthContext';
import '../FileSharingPage.css';

// --- Icon Component (SVG) ---
const FileIcon = () => (
    <svg width="60" height="60" viewBox="0 0 24 24" fill="none" stroke="#a0a0a0" strokeWidth="1" strokeLinecap="round" strokeLinejoin="round">
        <path d="M14 2H6a2 2 0 0 0-2 2v16a2 2 0 0 0 2 2h12a2 2 0 0 0 2-2V8z"></path>
        <polyline points="14 2 14 8 20 8"></polyline>
        <line x1="12" y1="18" x2="12" y2="12"></line>
        <line x1="9" y1="15" x2="15" y2="15"></line>
    </svg>
);

interface SharedFile {
    id: number;
    original_filename: string;
    stored_filename: string;
    file_type: string;
    file_size: number;
    upload_timestamp: string;
    student_email: string; // The backend provides this via JOIN in 'submissions' view
}

const API_BASE_URL = 'http://localhost:8000';

export const StudentSubmissionPage = () => {
    const { user } = useAuth();
    const [selectedFiles, setSelectedFiles] = useState<File[]>([]);
    const [myFiles, setMyFiles] = useState<SharedFile[]>([]);
    const [isDragging, setIsDragging] = useState(false);
    const [uploadProgress, setUploadProgress] = useState(0);
    const [error, setError] = useState<string | null>(null);
    const [isLoading, setIsLoading] = useState(true);

    const cancelTokenSourceRef = useRef<CancelTokenSource | null>(null);
    const fileInputRef = useRef<HTMLInputElement | null>(null);

    // 1. Fetch files and filter for ONLY this user
    // We hit the 'submissions' view endpoint which gives all details needed for the table
    const fetchMyFiles = useCallback(async () => {
        if (!user?.email) return;

        setIsLoading(true);
        setError(null);
        try {
            // Note: We use the client-filtered 'student' endpoint you specified
            const response = await axios.get(`${API_BASE_URL}/api/files/student`);

            // Client-Side Privacy Filter: Only show files belonging to logged-in user
            const allFiles = response.data as SharedFile[];
            // In the DB View, 'email' maps to 'student_email' on frontend via interface, 
            // OR the backend keys must match exactly.
            // Let's assume the backend 'get_student_submissions_view' returns columns 'email'
            // We'll treat the response flexibly.

            const filteredFiles = allFiles.filter((f: any) => f.email === user.email || f.student_email === user.email);

            setMyFiles(filteredFiles);
        } catch (err) {
            console.error("Error fetching files:", err);
            setMyFiles([]);
        } finally {
            setIsLoading(false);
        }
    }, [user]);

    useEffect(() => {
        fetchMyFiles();
    }, [fetchMyFiles]);

    // --- File Selection Handlers ---
    const handleFilesSelected = (uploadedFiles: FileList | null) => {
        if (!uploadedFiles) return;
        setUploadProgress(0);
        cancelTokenSourceRef.current = null;
        setSelectedFiles(Array.from(uploadedFiles));
        setError(null);
    };

    const handleFileChange = (event: ChangeEvent<HTMLInputElement>) => {
        handleFilesSelected(event.target.files);
    };

    const chooseFile = () => { fileInputRef.current?.click(); };

    // --- Drag & Drop ---
    const handleDragOver = (e: React.DragEvent<HTMLDivElement>) => {
        e.preventDefault(); e.stopPropagation(); setIsDragging(true);
    };
    const handleDragLeave = (e: React.DragEvent<HTMLDivElement>) => {
        e.preventDefault(); e.stopPropagation(); setIsDragging(false);
    };
    const handleDrop = (e: React.DragEvent<HTMLDivElement>) => {
        e.preventDefault(); e.stopPropagation();
        setIsDragging(false);
        if (e.dataTransfer.files && e.dataTransfer.files[0]) {
            handleFilesSelected(e.dataTransfer.files);
        }
    };
    const handleRemoveFile = (index: number) => {
        setSelectedFiles(prev => prev.filter((_, i) => i !== index));
    };

    // --- Upload Logic ---
    const handleUpload = async () => {
        if (selectedFiles.length === 0) { setError("No files selected."); return; }
        if (!user?.email) { setError("Session error. Please log in again."); return; }

        cancelTokenSourceRef.current = axios.CancelToken.source();
        const formData = new FormData();

        // 2. Strict ID Append: Use the AuthContext email
        formData.append('email', user.email);

        selectedFiles.forEach(file => {
            formData.append('files', file);
        });

        try {
            await axios.post(`${API_BASE_URL}/api/upload/student`, formData, {
                headers: { 'Content-Type': 'multipart/form-data' },
                cancelToken: cancelTokenSourceRef.current.token,
                onUploadProgress: (progressEvent) => {
                    const percent = Math.round((progressEvent.loaded * 100) / (progressEvent.total || 1));
                    setUploadProgress(percent);
                },
            });

            // Refresh list and clear selection on success
            await fetchMyFiles();
            resetState();

        } catch (error: any) {
            if (axios.isCancel(error)) return;

            const msg = error.response?.data?.detail || 'Upload failed.';
            setError(msg);
        }
    };

    const handleCancel = () => {
        cancelTokenSourceRef.current?.cancel("User canceled");
        resetState();
    };

    const resetState = () => {
        setSelectedFiles([]);
        setUploadProgress(0);
        if (fileInputRef.current) fileInputRef.current.value = "";
    };

    const formatBytes = (bytes: number) => {
        if (bytes === 0) return '0 B';
        const k = 1024;
        const i = Math.floor(Math.log(bytes) / Math.log(k));
        return parseFloat((bytes / Math.pow(k, i)).toFixed(2)) + ' ' + ['B', 'KB', 'MB', 'GB'][i];
    };

    const handleDownload = async (storedName: string, originalName: string) => {
        try {
            const response = await axios.get(`${API_BASE_URL}/api/download/${storedName}`, {
                responseType: 'blob',
            });
            const url = window.URL.createObjectURL(new Blob([response.data]));
            const link = document.createElement('a');
            link.href = url;
            link.setAttribute('download', originalName);
            document.body.appendChild(link);
            link.click();
            link.parentNode?.removeChild(link);
        } catch (err) {
            console.error("Download failed", err);
            setError("Failed to download file.");
        }
    };

    // If waiting for AuthContext to resolve
    if (!user) return null;

    return (
        <div className="content-card">
            <div className="file-uploader-card">
                {selectedFiles.length === 0 ? (
                    <div
                        className={`drop-zone ${isDragging ? 'drag-active' : ''}`}
                        onDragOver={handleDragOver} onDragLeave={handleDragLeave} onDrop={handleDrop}
                    >
                        <FileIcon />
                        <p>Drag and Drop files here or <strong onClick={chooseFile} className="file-browse-link"><u>Choose Files</u></strong></p>
                        <input type="file" ref={fileInputRef} onChange={handleFileChange} style={{ display: 'none' }} multiple />
                    </div>
                ) : (
                    <div className="file-selected-info-list">
                        <ul>
                            {selectedFiles.map((file, index) => (
                                <li key={index}>
                                    <div className="file-details">
                                        <span className="file-name" title={file.name}>{file.name}</span>
                                        <span className="file-size">{formatBytes(file.size)}</span>
                                    </div>
                                    <button
                                        onClick={() => handleRemoveFile(index)}
                                        className="remove-file-btn"
                                        title="Remove file"
                                    >
                                        &times;
                                    </button>
                                </li>
                            ))}
                        </ul>
                    </div>
                )}

                <div className="upload-info">
                    <span>Supported formats: All </span>
                    <span>Maximum size: 50MB (per file)</span>
                </div>

                {selectedFiles.length > 0 && (
                    <>
                        {error && <div className="error-message upload-error">{error}</div>}
                        <div className="progress-bar-container">
                            <div className="progress-bar" style={{ width: `${uploadProgress}%` }} />
                        </div>
                        <div className="action-buttons">
                            <button className="btn btn-secondary" onClick={handleCancel}>Cancel</button>
                            <button className="btn btn-primary" onClick={handleUpload} disabled={uploadProgress > 0 && uploadProgress < 100}>
                                {uploadProgress > 0 && uploadProgress < 100 ? `Uploading... ${uploadProgress}%` : `Submit ${selectedFiles.length} File(s)`}
                            </button>
                        </div>
                    </>
                )}
            </div>

            <div className="file-list-section">
                <div className="file-list-header">
                    <h3>My Submissions</h3>
                </div>
                {isLoading && <p>Loading history...</p>}
                {!isLoading && !error && myFiles.length === 0 && (
                    <div style={{ textAlign: 'center', padding: '20px', color: '#666' }}>
                        <i className="fa-solid fa-folder-open" style={{ fontSize: '40px', marginBottom: '10px' }}></i>
                        <p>No files have been submitted</p>
                    </div>
                )}
                {myFiles.length > 0 && (
                    <table>
                        <thead>
                            <tr>
                                <th className="col-name">File Name</th>
                                <th className="col-center col-size">Size</th>
                                <th className="col-center col-date">Date Submitted</th>
                            </tr>
                        </thead>
                        <tbody>
                            {myFiles.map((file) => (
                                <tr key={file.id}>
                                    <td className="filename-cell" title={file.original_filename}>
                                        <span
                                            onClick={() => handleDownload(file.stored_filename, file.original_filename)}
                                            style={{ cursor: 'pointer', color: '#007bff', textDecoration: 'underline' }}
                                        >
                                            {file.original_filename}
                                        </span>
                                    </td>
                                    <td className="col-center">{formatBytes(file.file_size)}</td>
                                    <td className="col-center">{new Date(file.upload_timestamp).toLocaleString()}</td>
                                </tr>
                            ))}
                        </tbody>
                    </table>
                )}
            </div>
        </div>
    );
};