// frontend/app/src/pages/FileSharingPage.tsx (COMPLETE REPLACEMENT)
import React, { useState, useEffect, useRef, ChangeEvent } from 'react';
import axios, { CancelTokenSource } from 'axios';
import { useNavigate } from 'react-router-dom'; // NEW: For navigation
import './FileSharingPage.css';


// SVG Icon for the upload area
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
    file_size: number;
    upload_timestamp: string;
}


const API_BASE_URL = 'http://localhost:8000';


// --- Type Definition for a Submission Requirement ---
interface SubmissionRequirement {
    id: number;       // Unique ID for React key and stable updates
    filename: string; // e.g., "final_report"
    filetype: string; // e.g., ".pdf"
}

// --- NEW: Validation function for file extensions ---
const isValidExtension = (ext: string): boolean => {
    // Must start with a dot, followed by 1 or more alphanumeric characters.
    return /^\.[a-zA-Z0-9]+$/.test(ext);
};


export const FileSharingPage = () => {
    // --- Navigation & Context Hooks ---
    const navigate = useNavigate();
    const [courseName, setCourseName] = useState<string>("");
    // --- State Management ---
    const [isConfigPanelOpen, setIsConfigPanelOpen] = useState(false);

    // --- NEW: State for Submission Configuration ---
    const [isConfigurationActive, setIsConfigurationActive] = useState(false); // Master switch
    const [requirements, setRequirements] = useState<SubmissionRequirement[]>([]);

    const [selectedFiles, setSelectedFiles] = useState<File[]>([]);
    const [files, setFiles] = useState<SharedFile[]>([]);
    const [isDragging, setIsDragging] = useState(false);
    const [uploadProgress, setUploadProgress] = useState(0);
    const [error, setError] = useState<string | null>(null);
    const [isLoading, setIsLoading] = useState(true);

    const cancelTokenSourceRef = useRef<CancelTokenSource | null>(null);
    const fileInputRef = useRef<HTMLInputElement | null>(null);

    // --- Context Validation Effect ---
    useEffect(() => {
        const sid = localStorage.getItem('activeSectionId');
        const cName = localStorage.getItem('activeCourseName');

        if (!sid) {
            // If no section is active, the instructor shouldn't be here.
            // Redirect them to the dashboard to select a course first.
            console.warn("No active section ID found. Redirecting to dashboard.");
            navigate('/instructor/dashboard');
            return;
        }
        // Set the course name for display in the header
        setCourseName(cName || "Selected Course");
    }, [navigate]);


    // --- Data Fetching & Handling ---
    const fetchFiles = async () => {
        setIsLoading(true); // Set loading to true at the start of the fetch
        setError(null);     // Clear any previous errors

        try {
            // RETRIEVE SECTION ID
            const activeSectionId = localStorage.getItem('activeSectionId');

            // SEND SECTION ID IN PARAMS
            const response = await axios.get(`${API_BASE_URL}/api/files`, {
                params: { section_id: activeSectionId }
            });
            // Assuming the backend returns the array of files directly
            setFiles(response.data);
        } catch (err) {
            console.error("Error fetching files:", err);
            setError('Failed to fetch files. Please ensure the backend server is running and accessible.');
        } finally {
            // This is crucial: always set loading to false after the attempt,
            // whether it succeeded or failed.
            setIsLoading(false);
        }
    };
    useEffect(() => { fetchFiles(); }, []);


    // --- Submission Requirement Handlers ---
    const handleAddRequirement = () => {
        const newRequirement: SubmissionRequirement = {
            id: Date.now(), // Simple unique ID
            filename: '',
            filetype: '.pdf', // A sensible default
        };
        setRequirements(prev => [...prev, newRequirement]);
    };

    const handleRemoveRequirement = (idToRemove: number) => {
        setRequirements(prev => prev.filter(req => req.id !== idToRemove));
    };

    const handleRequirementChange = (id: number, field: 'filename' | 'filetype', value: string) => {
        setRequirements(prev =>
            prev.map(req =>
                req.id === id ? { ...req, [field]: value } : req
            )
        );
    };

    const handleSaveConfiguration = () => {
        // This is where the API call to the backend will go.
        // For now, we'll log the data to the console to verify it.
        console.log("Saving configuration:", requirements);
        alert("Configuration saved! (See console for data)");
        // You might want to close the panel after saving
        // setIsConfigPanelOpen(false); 
    };


    // --- File Selection Handlers ---
    const handleFilesSelected = (uploadedFiles: FileList | null) => {
        if (!uploadedFiles) return;
        setUploadProgress(0);
        cancelTokenSourceRef.current = null;
        setSelectedFiles(Array.from(uploadedFiles)); // MODIFIED: Convert FileList to array and store
        setError(null);
    };


    const handleFileChange = (event: ChangeEvent<HTMLInputElement>) => {
        handleFilesSelected(event.target.files);
    };


    const chooseFile = () => { fileInputRef.current?.click(); };


    // --- Drag and Drop Handlers ---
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
    const handleRemoveFile = (fileIndexToRemove: number) => {
        setSelectedFiles(prevFiles =>
            prevFiles.filter((_, index) => index !== fileIndexToRemove)
        );
    };


    // --- Upload and Cancel ---
    const handleUpload = async () => {
        if (selectedFiles.length === 0) { setError("No files selected."); return; }

        cancelTokenSourceRef.current = axios.CancelToken.source();
        const formData = new FormData();

        // MODIFIED: Append all selected files to the form data.
        selectedFiles.forEach(file => {
            formData.append('files', file);
        });

        // ADD SECTION ID TO UPLOAD
        const activeSectionId = localStorage.getItem('activeSectionId');
        if (activeSectionId) {
            formData.append('section_id', activeSectionId);
        }

        try {
            await axios.post(`${API_BASE_URL}/api/upload`, formData, {
                headers: { 'Content-Type': 'multipart/form-data' },
                cancelToken: cancelTokenSourceRef.current.token,
                onUploadProgress: (progressEvent) => {
                    const percentCompleted = Math.round((progressEvent.loaded * 100) / (progressEvent.total || 1));
                    setUploadProgress(percentCompleted);
                },
            });
            await fetchFiles();
            resetState();
        } catch (error) {
            if (axios.isCancel(error)) {
                console.log('Upload canceled');
            } else if (axios.isAxiosError(error) && error.response) {
                // This is an error from the server (e.g., 4xx or 5xx status)
                // We extract the 'detail' message from the backend's JSON response.
                const serverMessage = error.response.data.detail || 'An unknown server error occurred.';
                setError(serverMessage);
            } else {
                // This handles network errors, etc., where no response was received.
                setError('Upload failed. A network error may have occurred.');
            }
        }
    };


    const handleCancel = () => {
        if (cancelTokenSourceRef.current) {
            cancelTokenSourceRef.current.cancel("Upload canceled by user.");
        }
        resetState();
    };

    const resetState = () => {
        setSelectedFiles([]); // MODIFIED: Reset to empty array
        setUploadProgress(0);
        cancelTokenSourceRef.current = null;
        if (fileInputRef.current) { fileInputRef.current.value = ""; }
    };


    // Suggested replacement for handleDelete to be consistent
    const handleDelete = async (fileId: number, filename: string) => {
        if (!window.confirm(`Are you sure you want to delete the file "${filename}"? This cannot be undone.`)) {
            return;
        }
        try {
            await axios.delete(`${API_BASE_URL}/api/files/${fileId}`);
            setFiles(currentFiles => currentFiles.filter(file => file.id !== fileId));
            alert('File deleted successfully.');
        } catch (err: any) {
            const errorMsg = err.response?.data?.detail || err.message;
            alert(`Error: ${errorMsg}`);
        }
    };

    // --- NEW: All Files Deletion Handler ---
    const handleClearAll = async () => {
        if (!window.confirm("ARE YOU SURE you want to delete ALL shared files?\nThis action cannot be undone.")) {
            return;
        }

        try {
            const response = await axios.delete(`${API_BASE_URL}/api/files/all`);
            if (response.status !== 200) {
                const errorData = response.data;
                throw new Error(errorData.detail || 'Failed to clear files.');
            }
            // If successful, clear the files from the frontend state
            setFiles([]);
            alert('All shared files have been deleted successfully.');
        } catch (err: any) {
            // Display error from backend or a generic message
            const errorMsg = err.response?.data?.detail || err.message;
            alert(`An error occurred: ${errorMsg}`);
            // Optional: refetch files to get the current state from the server
            fetchFiles();
        }
    };


    // ** FIX IS HERE: The full implementation of the function **
    // ** FIX IS HERE: The full implementation of the function **
    const formatBytes = (bytes: number, decimals = 2): string => {
        if (bytes === 0) return '0 Bytes';
        const k = 1024;
        const dm = decimals < 0 ? 0 : decimals;
        const sizes = ['Bytes', 'KB', 'MB', 'GB', 'TB'];
        const i = Math.floor(Math.log(bytes) / Math.log(k));
        return parseFloat((bytes / Math.pow(k, i)).toFixed(dm)) + ' ' + sizes[i];
    };
    return (
        <div className="content-card" style={{ padding: '1.5rem' }}>
            {/* PHASE 1 REFACTOR: Header now uses flexbox for future actions */}
            <div className="page-header">
                <div className="header-title-group">
                    <h2>Share Class Files</h2>
                    <p>Uploading to: <strong>{courseName}</strong></p>
                </div>
                <div className="header-actions">
                    {/* NEW: Button to toggle the configuration panel */}
                    <button className="btn btn-tertiary" onClick={() => setIsConfigPanelOpen(!isConfigPanelOpen)}>
                        {isConfigPanelOpen ? 'Close Configuration' : 'Configure Submissions'}
                    </button>
                </div>
            </div>

            {/* PHASE 1 REFACTOR: Main content wrapped for future two-column layout */}
            <div className={`main-content-area ${isConfigPanelOpen ? 'panel-open' : ''}`}>
                {/* This new div acts as the left column for existing content */}
                <div className="content-column">
                    <div className="file-uploader-card">

                        {/* --- 1. Drop Zone & Selected File Display (MODIFIED LOGIC) --- */}
                        {selectedFiles.length === 0 ? (
                            <div
                                className={`drop-zone ${isDragging ? 'drag-active' : ''}`}
                                onDragOver={handleDragOver} onDragLeave={handleDragLeave} onDrop={handleDrop}
                            >
                                <FileIcon />
                                <p>Drag and Drop files here or <strong onClick={chooseFile} className="file-browse-link"><u>Choose Files</u></strong></p>
                                {/* MODIFIED: Added `multiple` attribute */}
                                <input type="file" ref={fileInputRef} onChange={handleFileChange} style={{ display: 'none' }} multiple />
                            </div>
                        ) : (
                            <div className="file-selected-info-list">
                                {/* <h4>Files Ready for Upload:</h4> */}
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

                        {/* --- 3. Progress Bar & Action Buttons (MODIFIED CONDITION) --- */}
                        {selectedFiles.length > 0 && (
                            <>
                                {/* ADD THIS LINE for displaying upload-specific errors */}
                                {error && <div className="error-message upload-error">{error}</div>}
                                <div className="progress-bar-container">
                                    <div className="progress-bar" style={{ width: `${uploadProgress}%` }} />
                                </div>
                                <div className="action-buttons">
                                    <button className="btn btn-secondary" onClick={handleCancel}>Cancel</button>
                                    <button className="btn btn-primary" onClick={handleUpload} disabled={uploadProgress > 0 && uploadProgress < 100}>
                                        {uploadProgress > 0 && uploadProgress < 100 ? `Uploading... ${uploadProgress}%` : `Upload ${selectedFiles.length} File(s)`}
                                    </button>
                                </div>
                            </>
                        )}
                    </div>

                    {/* Existing File List Section (largely unchanged) */}
                    <div className="file-list-section">
                        <div className="file-list-header">
                            <h3>Currently Shared Files</h3>
                            {/* NEW: Wrapper for action buttons */}
                            <div className="file-list-actions">
                                {files.length > 0 && !isLoading && (
                                    <button className="btn btn-danger" onClick={handleClearAll}>
                                        Clear All Files
                                    </button>
                                )}
                                {/* Future buttons can be added here */}
                            </div>
                        </div>
                        {isLoading && <p>Loading files...</p>}
                        {/* {error && <p className="error-message">{error}</p>} */}

                        {!isLoading && !error && files.length === 0 && (
                            <div style={{ textAlign: 'center', padding: '20px', color: '#666' }}>
                                <i className="fa-solid fa-folder-open" style={{ fontSize: '40px', marginBottom: '10px' }}></i>
                                <p>No files have been shared yet</p>
                            </div>
                        )}

                        {files.length > 0 && (
                            <table>
                                <thead>
                                    <tr>
                                        <th className="col-name">File Name</th>
                                        <th className="col-center col-size">Size</th>
                                        <th className="col-center col-date">Uploaded On</th>
                                        <th className="col-center col-actions">Actions</th>
                                    </tr>
                                </thead>
                                <tbody>
                                    {files.map((file) => (
                                        <tr key={file.id}>
                                            <td className="filename-cell" title={file.original_filename}>{file.original_filename}</td>
                                            <td className="col-center">{formatBytes(file.file_size)}</td>
                                            <td className="col-center">{new Date(file.upload_timestamp).toLocaleString()}</td>
                                            <td className="col-center">
                                                <a href={`${API_BASE_URL}/api/downloads/${file.stored_filename}`}
                                                    className="download-link" target="_blank" rel="noopener noreferrer">
                                                    Download
                                                </a>
                                                <button className="delete-button" onClick={() => handleDelete(file.id, file.original_filename)}>
                                                    Delete
                                                </button>
                                            </td>
                                        </tr>
                                    ))}
                                </tbody>
                            </table>
                        )}
                    </div>
                </div>

                {/* This panel is now ALWAYS in the DOM. Its visibility is controlled by CSS. */}
                <div className="config-panel-placeholder">
                    {/* Header */}
                    <div className="config-header">
                        <div>
                            <h3>Submission Configuration</h3>
                            <p>Enforce specific file submissions from students.</p>
                        </div>
                        {/* NEW: Segmented Control for Activation */}
                        <div className={`config-toggle-group ${isConfigurationActive ? 'is-active' : ''}`}>
                            {/* The background now gets a class to change its color */}
                            <div className={`toggle-active-bg ${isConfigurationActive ? 'enforced' : 'disabled'}`}></div>
                            <button
                                className={!isConfigurationActive ? 'active' : ''}
                                onClick={() => setIsConfigurationActive(false)}
                            >
                                <i className="fa-solid fa-lock-open"></i> Disabled
                            </button>
                            <button
                                className={isConfigurationActive ? 'active' : ''}
                                onClick={() => setIsConfigurationActive(true)}
                            >
                                <i className="fa-solid fa-lock"></i> Enforced
                            </button>
                        </div>
                    </div>

                    {/* NEW: Wrapper to disable form area when inactive */}
                    <div className={`config-form-area ${!isConfigurationActive ? 'is-disabled' : ''}`}>
                        {/* List of Requirement Rows */}
                        <div className="requirement-rows-list">
                            {requirements.length === 0 ? (
                                <div className="empty-state-message">
                                    <p>No requirements defined. Click "Add Requirement" to begin.</p>
                                </div>
                            ) : (
                                requirements.map((req) => (
                                    <div className="requirement-row" key={req.id}>
                                        <input
                                            type="text"
                                            placeholder="Required Filename (no extension)"
                                            value={req.filename}
                                            onChange={(e) => handleRequirementChange(req.id, 'filename', e.target.value)}
                                        />
                                        {/* MODIFIED: Changed from <select> to <input> */}
                                        <input
                                            type="text"
                                            placeholder=".ext"
                                            value={req.filetype}
                                            onChange={(e) => handleRequirementChange(req.id, 'filetype', e.target.value)}
                                            className={`extension-input ${!isValidExtension(req.filetype) ? 'input-invalid' : ''}`}
                                            title="Must start with a '.' and contain only letters/numbers."
                                        />
                                        <button
                                            className="remove-row-btn"
                                            onClick={() => handleRemoveRequirement(req.id)}
                                            title="Remove requirement"
                                        >
                                            &times;
                                        </button>
                                    </div>
                                ))
                            )}
                        </div>

                        {/* Panel Actions */}
                        <div className="panel-actions">
                            <button className="btn btn-secondary" onClick={handleAddRequirement}>
                                + Add Requirement
                            </button>
                            <button
                                className="btn btn-primary"
                                onClick={handleSaveConfiguration}
                                disabled={
                                    requirements.length === 0 ||
                                    requirements.some(req => !isValidExtension(req.filetype) || req.filename.trim() === '')
                                }
                            >
                                Save Configuration
                            </button>
                        </div>
                    </div>
                </div>
            </div>
        </div>
    );
};
