// frontend/app/src/pages/FileSharingPage.tsx (COMPLETE REPLACEMENT)
import React, { useState, useEffect, useRef, ChangeEvent } from 'react';
import axios, { CancelTokenSource } from 'axios'; // Import Axios
import './FileSharingPage.css'; // We'll be updating this file extensively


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


export const FileSharingPage = () => {
    // --- State Management ---
    const [selectedFiles, setSelectedFiles] = useState<File[]>([]); // MODIFIED: Handle an array of files
    const [files, setFiles] = useState<SharedFile[]>([]);
    const [isDragging, setIsDragging] = useState(false);
    const [uploadProgress, setUploadProgress] = useState(0);
    const [error, setError] = useState<string | null>(null);
    const [isLoading, setIsLoading] = useState(true);

    const cancelTokenSourceRef = useRef<CancelTokenSource | null>(null);
    const fileInputRef = useRef<HTMLInputElement | null>(null);

    // --- Data Fetching & Handling ---
    const fetchFiles = async () => {
        setIsLoading(true); // Set loading to true at the start of the fetch
        setError(null);     // Clear any previous errors

        try {
            const response = await axios.get(`${API_BASE_URL}/api/files`);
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
        // The key 'files' must match the argument name in the FastAPI endpoint.
        selectedFiles.forEach(file => {
            formData.append('files', file);
        });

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
        <div className="content-card">
            {/* <h1>File Sharing</h1> */}

            <div className="file-uploader-card">
                {/* <h3>Upload Files</h3> */}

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
    );
};

