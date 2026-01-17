import React, { useState, useRef } from 'react';
import './DeviceManagement.css';

interface DeviceCsvUploadModalProps {
    isOpen: boolean;
    onClose: () => void;
    onUpload: (file: File) => Promise<{ success: boolean; message: string; errors?: string[] }>;
}

export const DeviceCsvUploadModal: React.FC<DeviceCsvUploadModalProps> = ({ isOpen, onClose, onUpload }) => {
    const [file, setFile] = useState<File | null>(null);
    const [isLoading, setIsLoading] = useState(false);
    const [error, setError] = useState<string | null>(null);
    const [uploadResult, setUploadResult] = useState<{ success: boolean; message: string; errors?: string[] } | null>(null);
    const fileInputRef = useRef<HTMLInputElement>(null);

    if (!isOpen) return null;

    const handleFileChange = (e: React.ChangeEvent<HTMLInputElement>) => {
        if (e.target.files && e.target.files.length > 0) {
            setFile(e.target.files[0]);
            setError(null);
            setUploadResult(null);
        }
    };

    const handleUpload = async () => {
        if (!file) {
            setError("Please select a CSV file first.");
            return;
        }

        setIsLoading(true);
        setError(null);
        setUploadResult(null);

        try {
            const result = await onUpload(file);
            setUploadResult(result);
            if (result.success && (!result.errors || result.errors.length === 0)) {
                // If perfect success, close after short delay or let user see message?
                // Let's let user see functionality message.
                setTimeout(() => {
                    onClose();
                    // Reset state
                    setFile(null);
                    setUploadResult(null);
                }, 1500);
            }
        } catch (err: any) {
            setError(err.message || "Upload failed.");
        } finally {
            setIsLoading(false);
        }
    };

    const handleDrop = (e: React.DragEvent) => {
        e.preventDefault();
        if (e.dataTransfer.files && e.dataTransfer.files.length > 0) {
            setFile(e.dataTransfer.files[0]);
            setError(null);
        }
    };

    return (
        <div className="modal-overlay">
            <div className="modal-container">
                <div className="modal-header">
                    <h2>Bulk Upload Devices</h2>
                    <button className="modal-close-btn" onClick={onClose}>&times;</button>
                </div>

                <div className="modal-body">
                    <div className="csv-instructions">
                        <h4>Strict CSV Format Required:</h4>
                        <p>The file must contain columns in this specific order:</p>
                        <code>Device IP, Device Mac Address, Device Name</code>
                        <p style={{ marginTop: '10px', fontSize: '0.85rem', color: '#666' }}>
                            No specific header is required, but the order acts as the schema.
                        </p>
                    </div>

                    <div
                        className={`file-upload-area ${file ? 'active' : ''}`}
                        onClick={() => fileInputRef.current?.click()}
                        onDragOver={(e) => e.preventDefault()}
                        onDrop={handleDrop}
                    >
                        <input
                            type="file"
                            ref={fileInputRef}
                            onChange={handleFileChange}
                            accept=".csv"
                            style={{ display: 'none' }}
                        />
                        <p>
                            {file ? (
                                <span className="selected-file">Selected: {file.name}</span>
                            ) : (
                                "Click to browse or Drag & Drop CSV here"
                            )}
                        </p>
                    </div>

                    {error && <div className="form-error-message">{error}</div>}

                    {uploadResult && (
                        <div className={`form-error-message`} style={{
                            backgroundColor: uploadResult.success ? '#dcfce7' : '#fee2e2',
                            borderColor: uploadResult.success ? '#bbf7d0' : '#fecaca',
                            color: uploadResult.success ? '#166534' : '#b91c1c'
                        }}>
                            <p><strong>{uploadResult.message}</strong></p>
                            {uploadResult.errors && uploadResult.errors.length > 0 && (
                                <div className="error-list">
                                    {uploadResult.errors.map((err, idx) => (
                                        <div key={idx} className="error-item">• {err}</div>
                                    ))}
                                </div>
                            )}
                        </div>
                    )}
                </div>

                <div className="modal-actions">
                    <button className="btn-secondary" onClick={onClose} disabled={isLoading}>
                        Cancel
                    </button>
                    <button className="btn-primary" onClick={handleUpload} disabled={!file || isLoading}>
                        {isLoading ? 'Uploading...' : 'Upload CSV'}
                    </button>
                </div>
            </div>
        </div>
    );
};
