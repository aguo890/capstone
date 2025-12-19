import React, { useState, useEffect, useRef, ChangeEvent } from 'react';
import axios, { CancelTokenSource } from 'axios';
import { useNavigate } from 'react-router-dom';
import './FileSharingPage.css';

// SVG Icon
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
    uploaded_at: string;
}

const API_BASE_URL = 'http://localhost:8000';

interface SubmissionRequirement {
    id: number;
    filename: string;
    filetype: string;
}

const isValidExtension = (ext: string): boolean => /^\.[a-zA-Z0-9]+$/.test(ext);

export const FileSharingPage = () => {
    const navigate = useNavigate();
    const [courseName, setCourseName] = useState<string>("");
    const [isConfigPanelOpen, setIsConfigPanelOpen] = useState(false);

    // Config State
    const [isConfigurationActive, setIsConfigurationActive] = useState(false);
    const [requirements, setRequirements] = useState<SubmissionRequirement[]>([]);

    const [selectedFiles, setSelectedFiles] = useState<File[]>([]);
    const [files, setFiles] = useState<SharedFile[]>([]);
    const [isDragging, setIsDragging] = useState(false);
    const [uploadProgress, setUploadProgress] = useState(0);
    const [error, setError] = useState<string | null>(null);
    const [isLoading, setIsLoading] = useState(true);

    const cancelTokenSourceRef = useRef<CancelTokenSource | null>(null);
    const fileInputRef = useRef<HTMLInputElement | null>(null);

    // Initial Load
    useEffect(() => {
        const sid = localStorage.getItem('activeSectionId');
        const cName = localStorage.getItem('activeCourseName');
        if (!sid) {
            navigate('/instructor/dashboard');
            return;
        }
        setCourseName(cName || "Selected Course");
    }, [navigate]);

    // Data Fetching
    const fetchFiles = async () => {
        setIsLoading(true);
        setError(null);
        const activeSectionId = localStorage.getItem('activeSectionId');
        const token = localStorage.getItem('token');

        if (!activeSectionId || !token) {
            navigate('/login'); // Redirect if essential info is missing
            return;
        }

        try {
            const response = await axios.get(`${API_BASE_URL}/api/files/`, {
                params: { section_id: activeSectionId },
                headers: {
                    Authorization: `Bearer ${token}`
                }
            });
            setFiles(response.data);
        } catch (err: any) {
            console.error("Error fetching files:", err);
            if (err.response?.status === 401) {
                // Token is expired or invalid, force re-login
                navigate('/login');
            } else {
                setError('Failed to fetch files.');
            }
        } finally {
            setIsLoading(false);
        }
    };

    useEffect(() => { fetchFiles(); }, []);

    // Handlers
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

    const chooseFile = () => fileInputRef.current?.click();

    const handleDragOver = (e: React.DragEvent<HTMLDivElement>) => {
        e.preventDefault(); e.stopPropagation(); setIsDragging(true);
    };
    const handleDragLeave = (e: React.DragEvent<HTMLDivElement>) => {
        e.preventDefault(); e.stopPropagation(); setIsDragging(false);
    };
    const handleDrop = (e: React.DragEvent<HTMLDivElement>) => {
        e.preventDefault(); e.stopPropagation(); setIsDragging(false);
        if (e.dataTransfer.files) handleFilesSelected(e.dataTransfer.files);
    };
    const handleRemoveFile = (index: number) => {
        setSelectedFiles(prev => prev.filter((_, i) => i !== index));
    };

    const handleUpload = async () => {
        if (selectedFiles.length === 0) return;
        cancelTokenSourceRef.current = axios.CancelToken.source();

        const formData = new FormData();
        selectedFiles.forEach(file => formData.append('files', file));

        const activeSectionId = localStorage.getItem('activeSectionId');
        if (activeSectionId) formData.append('section_id', activeSectionId);

        try {
            // FIXED: Path matches router @router.post("/upload/instructor")
            await axios.post(`${API_BASE_URL}/api/files/upload/instructor`, formData, {
                headers: {
                    'Content-Type': 'multipart/form-data',
                    'Authorization': `Bearer ${localStorage.getItem('token')}`
                },
                cancelToken: cancelTokenSourceRef.current.token,
                onUploadProgress: (ev) => {
                    const percent = Math.round((ev.loaded * 100) / (ev.total || 1));
                    setUploadProgress(percent);
                },
            });
            await fetchFiles();
            setSelectedFiles([]);
            setUploadProgress(0);
        } catch (error: any) {
            if (!axios.isCancel(error)) {
                setError(error.response?.data?.detail || 'Upload failed.');
            }
        }
    };

    const handleCancel = () => {
        if (cancelTokenSourceRef.current) cancelTokenSourceRef.current.cancel();
        setSelectedFiles([]);
        setUploadProgress(0);
    };

    const handleDelete = async (fileId: number, filename: string) => {
        if (!window.confirm(`Delete "${filename}"?`)) return;
        try {
            // FIXED: Path matches @router.delete("/{file_id}")
            await axios.delete(`${API_BASE_URL}/api/files/${fileId}`, {
                headers: { Authorization: `Bearer ${localStorage.getItem('token')}` }
            });
            setFiles(prev => prev.filter(f => f.id !== fileId));
        } catch (err: any) {
            alert(`Error: ${err.response?.data?.detail}`);
        }
    };

    const handleClearAll = async () => {
        if (!window.confirm("Delete ALL files? This cannot be undone.")) return;
        try {
            // FIXED: Path matches @router.delete("/all")
            await axios.delete(`${API_BASE_URL}/api/files/all`, {
                headers: { Authorization: `Bearer ${localStorage.getItem('token')}` }
            });
            setFiles([]);
        } catch (err: any) {
            alert(`Error: ${err.response?.data?.detail}`);
        }
    };

    const formatBytes = (bytes: number) => {
        if (bytes === 0) return '0 Bytes';
        const k = 1024, sizes = ['Bytes', 'KB', 'MB', 'GB'];
        const i = Math.floor(Math.log(bytes) / Math.log(k));
        return parseFloat((bytes / Math.pow(k, i)).toFixed(2)) + ' ' + sizes[i];
    };

    // Config Handlers (Stubs for now)
    const handleAddRequirement = () => {
        setRequirements(p => [...p, { id: Date.now(), filename: '', filetype: '.pdf' }]);
    };
    const handleRemoveRequirement = (id: number) => {
        setRequirements(p => p.filter(r => r.id !== id));
    };
    const handleRequirementChange = (id: number, field: keyof SubmissionRequirement, val: string) => {
        setRequirements(p => p.map(r => r.id === id ? { ...r, [field]: val } : r));
    };

    return (
        <div className="content-card" style={{ padding: '1.5rem' }}>
            <div className="page-header">
                <div className="header-title-group">
                    <h2>Share Class Files</h2>
                    <p>Uploading to: <strong>{courseName}</strong></p>
                </div>
                <div className="header-actions">
                    <button className="btn btn-tertiary" onClick={() => setIsConfigPanelOpen(!isConfigPanelOpen)}>
                        {isConfigPanelOpen ? 'Close Configuration' : 'Configure Submissions'}
                    </button>
                </div>
            </div>

            <div className={`main-content-area ${isConfigPanelOpen ? 'panel-open' : ''}`}>
                <div className="content-column">
                    <div className="file-uploader-card">
                        {selectedFiles.length === 0 ? (
                            <div className={`drop-zone ${isDragging ? 'drag-active' : ''}`}
                                onDragOver={handleDragOver} onDragLeave={handleDragLeave} onDrop={handleDrop}>
                                <FileIcon />
                                <p>Drag and Drop files or <strong onClick={chooseFile} className="file-browse-link"><u>Choose Files</u></strong></p>
                                <input type="file" ref={fileInputRef} onChange={handleFileChange} style={{ display: 'none' }} multiple />
                            </div>
                        ) : (
                            <div className="file-selected-info-list">
                                <ul>
                                    {selectedFiles.map((file, idx) => (
                                        <li key={idx}>
                                            <div className="file-details">
                                                <span className="file-name">{file.name}</span>
                                                <span className="file-size">{formatBytes(file.size)}</span>
                                            </div>
                                            <button onClick={() => handleRemoveFile(idx)} className="remove-file-btn">&times;</button>
                                        </li>
                                    ))}
                                </ul>
                            </div>
                        )}

                        <div className="upload-info">
                            <span>Supported: All</span><span>Max: 50MB</span>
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
                                        {uploadProgress > 0 ? `Uploading ${uploadProgress}%` : 'Upload'}
                                    </button>
                                </div>
                            </>
                        )}
                    </div>

                    <div className="file-list-section">
                        <div className="file-list-header">
                            <h3>Currently Shared Files</h3>
                            <div className="file-list-actions">
                                {files.length > 0 && !isLoading && (
                                    <button className="btn btn-danger" onClick={handleClearAll}>Clear All</button>
                                )}
                            </div>
                        </div>
                        {isLoading && <p>Loading...</p>}
                        {!isLoading && files.length === 0 && <p className="text-center p-4">No files shared yet.</p>}

                        {files.length > 0 && (
                            <table>
                                <thead>
                                    <tr>
                                        <th>File Name</th>
                                        <th>Size</th>
                                        <th>Date</th>
                                        <th>Actions</th>
                                    </tr>
                                </thead>
                                <tbody>
                                    {files.map((file) => (
                                        <tr key={file.id}>
                                            <td title={file.original_filename}>{file.original_filename}</td>
                                            <td>{formatBytes(file.file_size)}</td>
                                            <td>{new Date(file.uploaded_at).toLocaleDateString()}</td>
                                            <td>
                                                {/* FIXED: Download link points to secure ID-based route with Token */}
                                                <button
                                                    className="download-link"
                                                    onClick={() => {
                                                        const token = localStorage.getItem('token');
                                                        fetch(`${API_BASE_URL}/api/files/download/${file.id}`, {
                                                            headers: { Authorization: `Bearer ${token}` }
                                                        })
                                                            .then(resp => resp.blob())
                                                            .then(blob => {
                                                                const url = window.URL.createObjectURL(blob);
                                                                const a = document.createElement('a');
                                                                a.href = url;
                                                                a.download = file.original_filename;
                                                                a.click();
                                                            })
                                                            .catch(e => alert("Download failed"));
                                                    }}
                                                >
                                                    Download
                                                </button>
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

                {/* Config Panel (Visual only for now) */}
                <div className="config-panel-placeholder">
                    <div className="config-header">
                        <h3>Configuration</h3>
                        <div className={`config-toggle-group ${isConfigurationActive ? 'is-active' : ''}`}>
                            <div className={`toggle-active-bg ${isConfigurationActive ? 'enforced' : 'disabled'}`}></div>
                            <button className={!isConfigurationActive ? 'active' : ''} onClick={() => setIsConfigurationActive(false)}>Disabled</button>
                            <button className={isConfigurationActive ? 'active' : ''} onClick={() => setIsConfigurationActive(true)}>Enforced</button>
                        </div>
                    </div>
                    <div className={`config-form-area ${!isConfigurationActive ? 'is-disabled' : ''}`}>
                        {requirements.map((req) => (
                            <div className="requirement-row" key={req.id}>
                                <input value={req.filename} onChange={(e) => handleRequirementChange(req.id, 'filename', e.target.value)} placeholder="Filename" />
                                <input value={req.filetype} onChange={(e) => handleRequirementChange(req.id, 'filetype', e.target.value)} className="extension-input" />
                                <button className="remove-row-btn" onClick={() => handleRemoveRequirement(req.id)}>&times;</button>
                            </div>
                        ))}
                        <div className="panel-actions">
                            <button className="btn btn-secondary" onClick={handleAddRequirement}>+ Add</button>
                            <button className="btn btn-primary" onClick={() => console.log(requirements)}>Save</button>
                        </div>
                    </div>
                </div>
            </div>
        </div>
    );
};