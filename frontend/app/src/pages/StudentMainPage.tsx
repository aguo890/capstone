// frontend/app/src/pages/StudentMainPage.tsx (COMPLETE CODE)

import React, { useState, useEffect, ChangeEvent } from 'react';
import './StudentMainPage.css';

interface SharedFile {
    id: number;
    original_filename: string;
    stored_filename: string;
    file_type: string;
    file_size: number;
    upload_timestamp: string;
}

const API_BASE_URL = 'http://localhost:8000';

export const StudentMainPage = () => {
    const [files, setFiles] = useState<SharedFile[]>([]);
    const [isLoading, setIsLoading] = useState(true);
    const [error, setError] = useState<string | null>(null);

    // Function to fetch the list of files from the backend
        const fetchFiles = async () => {
            setIsLoading(true);
            try {
                const response = await fetch(`${API_BASE_URL}/api/files`);
                if (!response.ok) {
                    throw new Error('Failed to fetch files from server.');
                }
                const data: SharedFile[] = await response.json();
                setFiles(data);
                setError(null);
            } catch (err: any) {
                setError(err.message);
            } finally {
                setIsLoading(false);
            }
        };
    
        // useEffect hook to call fetchFiles() once when the component is first rendered
        useEffect(() => {
            fetchFiles();
        }, []);
    
    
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
                <h1>File Sharing Hub</h1>
                <p>Upload files here. They will be available for distribution to all student machines.</p>
    
    
                <div className="file-list-section">
                    <h3>Currently Shared Files</h3>
                    {isLoading && <p>Loading files...</p>}
                    {error && <p className="error-message">{error}</p>}
                    {!isLoading && !error && files.length === 0 && <p>No files have been shared yet.</p>}
                    {files.length > 0 && (
                        <table>
                            <thead>
                                <tr>
                                    <th>File Name</th>
                                    <th>Size</th>
                                    <th>Uploaded On</th>
                                    <th>Actions</th>
                                </tr>
                            </thead>
                            <tbody>
                                {files.map((file) => (
                                    <tr key={file.id}>
                                        <td>{file.original_filename}</td>
                                        <td>{formatBytes(file.file_size)}</td>
                                        <td>{new Date(file.upload_timestamp).toLocaleString()}</td>
                                        <td>
                                            <a href={`${API_BASE_URL}/api/downloads/${file.stored_filename}`}
                                                className="download-link" target="_blank" rel="noopener noreferrer">
                                                Download
                                            </a>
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