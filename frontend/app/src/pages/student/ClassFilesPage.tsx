import React, { useState, useEffect } from 'react';
import axios from 'axios';
import { useNavigate } from 'react-router-dom';
// Reusing the instructor styles for consistency
import '../../pages/FileSharingPage.css';

interface SharedFile {
    id: number;
    original_filename: string;
    stored_filename: string;
    file_size: number;
    uploaded_at: string; // Sync with backend schema
    section_id?: number | null;
}

const API_BASE_URL = 'http://localhost:8000';

export const ClassFilesPage = () => {
    // Secure Download Handler
    const handleDownload = async (fileId: number, filename: string) => {
        try {
            const token = localStorage.getItem('token');
            const response = await axios.get(`${API_BASE_URL}/api/download/${fileId}`, {
                headers: { Authorization: `Bearer ${token}` },
                responseType: 'blob'
            });

            const url = window.URL.createObjectURL(new Blob([response.data]));
            const link = document.createElement('a');
            link.href = url;
            link.setAttribute('download', filename);
            document.body.appendChild(link);
            link.click();
            link.remove();
            window.URL.revokeObjectURL(url);
        } catch (err) {
            console.error("Download failed:", err);
            alert("Could not download file. Your session may have expired.");
        }
    };
    const [files, setFiles] = useState<SharedFile[]>([]);
    const [isLoading, setIsLoading] = useState(true);
    const [error, setError] = useState<string | null>(null);
    const navigate = useNavigate();

    // Fetch Files (Read Only)
    useEffect(() => {
        const fetchFiles = async () => {
            const activeSectionId = localStorage.getItem('activeSectionId');
            if (!activeSectionId) {
                navigate('/student/dashboard');
                return;
            }

            setIsLoading(true);
            try {
                // Now strictly requesting files for this section from the backend
                const response = await axios.get(`${API_BASE_URL}/api/files`, {
                    params: { section_id: activeSectionId },
                    headers: {
                        Authorization: `Bearer ${localStorage.getItem('token')}`
                    }
                });

                // Backend now handles the filtering (Global + Section Specific)
                // We use the response directly.
                setFiles(response.data as SharedFile[]);
                setError(null);
            } catch (err) {
                console.error("Error fetching files:", err);
                setError('Unable to load class files.');
            } finally {
                setIsLoading(false);
            }
        };

        fetchFiles();
    }, [navigate]);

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
            <div className="file-list-section" style={{ marginTop: 0 }}>
                <div className="file-list-header">
                    <h3>Class Resources</h3>
                </div>

                {isLoading && <p>Loading resources...</p>}
                {error && <p className="error-message">{error}</p>}

                {!isLoading && !error && files.length === 0 && (
                    <div style={{ textAlign: 'center', padding: '20px', color: '#666' }}>
                        <i className="fa-solid fa-folder-open" style={{ fontSize: '40px', marginBottom: '10px' }}></i>
                        <p>No files have been shared by your instructor yet.</p>
                    </div>
                )}

                {files.length > 0 && (
                    <table>
                        <thead>
                            <tr>
                                <th>File Name</th>
                                <th>Size</th>
                                <th>Date Shared</th>
                                <th>Action</th>
                            </tr>
                        </thead>
                        <tbody>
                            {files.map((file) => (
                                <tr key={file.id}>
                                    <td>
                                        <i className="fa-solid fa-file" style={{ marginRight: '10px', color: '#0073e6' }}></i>
                                        {file.original_filename}
                                    </td>
                                    <td className="col-center">{formatBytes(file.file_size)}</td>
                                    <td className="col-center">
                                        {file.uploaded_at
                                            ? new Date(file.uploaded_at).toLocaleString([], {
                                                year: 'numeric',
                                                month: 'numeric',
                                                day: 'numeric',
                                                hour: '2-digit',
                                                minute: '2-digit'
                                            })
                                            : 'N/A'}
                                    </td>
                                    <td className="col-center">
                                        <button
                                            onClick={() => handleDownload(file.id, file.original_filename)}
                                            className="btn-link"
                                            style={{ background: 'none', border: 'none', color: '#0073e6', cursor: 'pointer', textDecoration: 'underline' }}
                                        >
                                            <i className="fa-solid fa-download"></i> Download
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