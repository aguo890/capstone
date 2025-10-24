// frontend/app/src/pages/SubmissionPage.tsx (COMPLETE CODE)

import React, { useState, useEffect, ChangeEvent } from 'react';
import './StudentSubmissionPage.css';

interface SharedFile {
    id: number;
    original_filename: string;
    stored_filename: string;
    file_type: string;
    file_size: number;
    upload_timestamp: string;
}

const API_BASE_URL = 'http://localhost:8000';

export const StudentSubmissionPage = () => {
    const [selectedFile, setSelectedFile] = useState<File | null>(null);
    const [files, setFiles] = useState<SharedFile[]>([]);
    const [isLoading, setIsLoading] = useState(true);
    const [error, setError] = useState<string | null>(null);
    const [uploadStatus, setUploadStatus] = useState<string>('');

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

    // Handles the user selecting a file from their computer
    const handleFileChange = (event: ChangeEvent<HTMLInputElement>) => {
        if (event.target.files && event.target.files[0]) {
            setSelectedFile(event.target.files[0]);
            setUploadStatus('');
        }
    };

    // Handles the upload button click
    const handleUpload = async () => {
        if (!selectedFile) {
            setUploadStatus('Please select a file first.');
            return;
        }

        setUploadStatus('Uploading...');
        const formData = new FormData();
        formData.append('file', selectedFile);

        try {
            const response = await fetch(`${API_BASE_URL}/api/upload`, {
                method: 'POST',
                body: formData,
            });

            const result = await response.json();
            if (!response.ok) {
                throw new Error(result.detail || 'Upload failed.');
            }

            setUploadStatus(`File '${selectedFile.name}' uploaded successfully!`);
            setSelectedFile(null);
            const fileInput = document.querySelector('input[type="file"]') as HTMLInputElement;
            if (fileInput) fileInput.value = "";
            fetchFiles();
        } catch (err: any) {
            setUploadStatus(`Error: ${err.message}`);
        }
    };

    const handleDelete = async (fileId: number, filename: string) => {
        if (!window.confirm(`Are you sure you want to delete the file "${filename}"? This cannot be undone.`)) {
            return;
        }
        try {
            const response = await fetch(`${API_BASE_URL}/api/files/${fileId}`, {
                method: 'DELETE',
            });
            if (!response.ok) {
                const errorData = await response.json();
                throw new Error(errorData.detail || 'Failed to delete the file.');
            }
            setFiles(currentFiles => currentFiles.filter(file => file.id !== fileId));
            alert('File deleted successfully.');
        } catch (err: any) {
            alert(`Error: ${err.message}`);
        }
    };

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

            <div className="upload-section">
                <h3>Upload New File</h3>
                <input type="file" onChange={handleFileChange} />
                <button onClick={handleUpload} disabled={!selectedFile || uploadStatus === 'Uploading...'}>
                    {uploadStatus === 'Uploading...' ? 'Uploading...' : 'Upload File'}
                </button>
                {uploadStatus && <p className="upload-status">{uploadStatus}</p>}
            </div>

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