import React, { useState, useEffect, useRef, ChangeEvent, useCallback } from 'react';
import axios, { CancelTokenSource } from 'axios';
import { useAuth } from '../../context/AuthContext';
import { useNavigate } from 'react-router-dom';
import '../FileSharingPage.css';
import { FilePreviewModal } from '../../components/FilePreviewModal';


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
    student_email: string;
    section_id?: number; // <-- NEW: Allow filtering by section
}

const API_BASE_URL = 'http://localhost:8000';
export const StudentSubmissionPage = () => {
    const { user } = useAuth();
    const navigate = useNavigate();

    const [selectedFiles, setSelectedFiles] = useState<File[]>([]);
    const [myFiles, setMyFiles] = useState<SharedFile[]>([]);
    const [isDragging, setIsDragging] = useState(false);
    const [uploadProgress, setUploadProgress] = useState(0);
    const [error, setError] = useState<string | null>(null);
    const [isLoading, setIsLoading] = useState(true);

    // --- NEW: State to control the modal ---
    const [fileToPreview, setFileToPreview] = useState<File | null>(null);
    const [previewedFiles, setPreviewedFiles] = useState<Set<string>>(new Set());

    const [activeSectionId, setActiveSectionId] = useState<string | null>(null);
    const [courseName, setCourseName] = useState<string>("");

    const cancelTokenSourceRef = useRef<CancelTokenSource | null>(null);
    const fileInputRef = useRef<HTMLInputElement | null>(null);

    // 1. VALIDATION: Ensure a class is selected
    useEffect(() => {
        const sid = localStorage.getItem('activeSectionId');
        const cName = localStorage.getItem('activeCourseName');

        if (!sid) {
            // No class selected? Go back to lobby.
            navigate('/student/dashboard');
            return;
        }
        setActiveSectionId(sid);
        setCourseName(cName || "Unknown Course");
    }, [navigate]);

    // 2. FETCH: Filter by Email AND Section
    const fetchMyFiles = useCallback(async () => {
        if (!user?.email) return;

        // Wait for activeSectionId to load
        const currentSid = localStorage.getItem('activeSectionId');
        if (!currentSid) return;

        setIsLoading(true);
        setError(null);
        setPreviewedFiles(new Set());

        try {
            // FIX: Pass section_id to the backend as a query param.
            // Without this, the backend returns [] to prevent crashes.
            const response = await axios.get(`${API_BASE_URL}/api/files/student`, {
                params: { section_id: currentSid }
            });

            const allFiles = response.data as SharedFile[];

            // FILTER: The backend returns ALL submissions for the section (for instructors).
            // We must filter client-side to only show the CURRENT student's files.
            const filteredFiles = allFiles.filter((f: any) => {
                // The backend joins on the user table returning 'email'
                return f.email === user.email || f.student_email === user.email;
            });

            setMyFiles(filteredFiles);
        } catch (err) {
            console.error("Error fetching files:", err);
            setMyFiles([]);
        } finally {
            setIsLoading(false);
        }
    }, [user]);

    useEffect(() => {
        if (activeSectionId) {
            fetchMyFiles();
        }
    }, [fetchMyFiles, activeSectionId]);

    const handleFilesSelected = (uploadedFiles: FileList | null) => {
        if (!uploadedFiles) return;
        setUploadProgress(0);
        cancelTokenSourceRef.current = null;
        setSelectedFiles(Array.from(uploadedFiles));
        setError(null);
        // --- NEW: Reset preview tracking when files change ---
        setPreviewedFiles(new Set());
    };

    const handleFileChange = (event: ChangeEvent<HTMLInputElement>) => {
        handleFilesSelected(event.target.files);
    };

    const chooseFile = () => { fileInputRef.current?.click(); };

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
        setPreviewedFiles(new Set());
    };
    const handlePreview = (file: File) => {
        setPreviewedFiles(prev => new Set(prev).add(file.name));
        setFileToPreview(file);
    };
    // --- UPLOAD LOGIC (UPDATED) ---
    const handleUpload = async () => {
        if (selectedFiles.length === 0) { setError("No files selected."); return; }
        if (!user?.email || !activeSectionId) { setError("Session error. Please return to dashboard."); return; }

        cancelTokenSourceRef.current = axios.CancelToken.source();
        const formData = new FormData();

        formData.append('email', user.email);

        // NEW: Attach the Section ID so the instructor knows where this goes
        formData.append('section_id', activeSectionId);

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

            await fetchMyFiles();
            resetState();

        } catch (error: any) {
            if (axios.isCancel(error)) return;
            const msg = error.response?.data?.detail || 'Upload failed.';
            setError(msg);
        }
    };

    const isSubmitDisabled = selectedFiles.length === 0 ||
        selectedFiles.length !== previewedFiles.size ||
        (uploadProgress > 0 && uploadProgress < 100);

    // ... (handleCancel, resetState, formatBytes, handleDownload - SAME AS BEFORE) ...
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

    if (!user) return null;

    return (
        <div className="content-card">
            {/* Header: Show Context */}
            <div style={{ marginBottom: '20px', borderBottom: '1px solid #eee', paddingBottom: '10px' }}>
                <h2 style={{ margin: 0 }}>Submit Work</h2>
                <p style={{ color: '#666', marginTop: '5px' }}>
                    Uploading to: <strong>{courseName}</strong>
                </p>
            </div>

            <div className="file-uploader-card">
                {/* ... Drag and Drop Zone (Same as before) ... */}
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
                    // ... File List (Same as before) ...
                    <div className="file-selected-info-list">
                        <ul>
                            {selectedFiles.map((file, index) => (
                                <li key={index}>
                                    <div className="file-details">
                                        {previewedFiles.has(file.name) && <span className="preview-checkmark">✔</span>}
                                        <span className="file-name" title={file.name}>{file.name}</span>
                                        <span className="file-size">{formatBytes(file.size)}</span>
                                    </div>
                                    {/* --- NEW: Actions with Preview Button --- */}
                                    <div className="file-actions">
                                        <button onClick={() => handlePreview(file)} className="btn-preview">Preview</button>
                                        <button onClick={() => handleRemoveFile(index)} className="remove-file-btn">&times;</button>
                                    </div>
                                </li>
                            ))}
                        </ul>
                    </div>
                )}

                {/* Upload Buttons */}
                {selectedFiles.length > 0 && (
                    <>
                        {error && <div className="error-message upload-error">{error}</div>}
                        <div className="progress-bar-container">
                            <div className="progress-bar" style={{ width: `${uploadProgress}%` }} />
                        </div>
                        <div className="action-buttons">
                            <button className="btn btn-secondary" onClick={handleCancel}>Cancel</button>
                            <button
                                className="btn btn-primary"
                                onClick={handleUpload}
                                disabled={isSubmitDisabled}
                                title={isSubmitDisabled && selectedFiles.length > 0 ? "You must preview all selected files before submitting." : ""}
                            >
                                {uploadProgress > 0 && uploadProgress < 100 ? `Uploading...` : `Submit to ${courseName}`}
                            </button>
                        </div>
                    </>
                )}
            </div>

            {/* My Files List */}
            <div className="file-list-section">
                <div className="file-list-header">
                    <h3>Submission History ({courseName})</h3>
                </div>
                {isLoading && <p>Loading history...</p>}
                {!isLoading && myFiles.length === 0 && (
                    <div style={{ textAlign: 'center', padding: '20px', color: '#666' }}>
                        <i className="fa-solid fa-folder-open" style={{ fontSize: '40px', marginBottom: '10px' }}></i>
                        <p>No files submitted for this class yet.</p>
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

            {/* --- NEW: Use the modular component --- */}
            <FilePreviewModal
                file={fileToPreview}
                onClose={() => setFileToPreview(null)}
            />
        </div>
    );
};