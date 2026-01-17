import React, { useState, useEffect } from 'react';
import './DeviceManagement.css'; // Reuse or share styles

interface DeviceModalProps {
    isOpen: boolean;
    onClose: () => void;
    onSave: (device: { name: string; mac_address: string; ip_address?: string }) => Promise<boolean>;
    initialData?: { name: string; mac_address: string; ip_address?: string } | null;
}

export const DeviceModal: React.FC<DeviceModalProps> = ({ isOpen, onClose, onSave, initialData }) => {
    const [name, setName] = useState('');
    const [macAddress, setMacAddress] = useState('');
    const [ipAddress, setIpAddress] = useState('');
    const [isLoading, setIsLoading] = useState(false);
    const [error, setError] = useState<string | null>(null);

    // Reset or populate form when modal opens/changes
    useEffect(() => {
        if (isOpen) {
            if (initialData) {
                setName(initialData.name);
                setMacAddress(initialData.mac_address);
                setIpAddress(initialData.ip_address || '');
            } else {
                setName('');
                setMacAddress('');
                setIpAddress('');
            }
            setError(null);
        }
    }, [isOpen, initialData]);

    if (!isOpen) return null;

    const handleSubmit = async (e: React.FormEvent) => {
        e.preventDefault();
        setIsLoading(true);
        setError(null);

        // Basic Validation
        const macRegex = /^([0-9A-Fa-f]{2}[:-]){5}([0-9A-Fa-f]{2})$/;
        if (!macRegex.test(macAddress)) {
            setError("Invalid MAC Address format. Use XX:XX:XX:XX:XX:XX");
            setIsLoading(false);
            return;
        }

        try {
            const success = await onSave({
                name,
                mac_address: macAddress,
                // Only send IP if it's not empty, otherwise undefined (or backend handles empty string)
                ip_address: ipAddress.trim() === '' ? undefined : ipAddress
            });
            if (success) {
                onClose();
            }
        } catch (err: any) {
            // Parent usually handles the error toast, but we catch here just in case parent throws
            setError(err.message || 'Failed to save device.');
        } finally {
            setIsLoading(false);
        }
    };

    return (
        <div className="modal-overlay">
            <div className="modal-container">
                <div className="modal-header">
                    <h2>{initialData ? 'Edit Device' : 'Add New Device'}</h2>
                    <button className="modal-close-btn" onClick={onClose}>&times;</button>
                </div>
                <form onSubmit={handleSubmit} className="modal-form">
                    <div className="form-group">
                        <label htmlFor="devName">Device Name</label>
                        <input
                            id="devName"
                            type="text"
                            value={name}
                            onChange={(e) => setName(e.target.value)}
                            placeholder="e.g. LAB-01"
                            required
                        />
                    </div>
                    <div className="form-group">
                        <label htmlFor="devMac">MAC Address</label>
                        <input
                            id="devMac"
                            type="text"
                            value={macAddress}
                            onChange={(e) => setMacAddress(e.target.value)}
                            placeholder="00:1A:2B:3C:4D:5E"
                            required
                        />
                    </div>
                    <div className="form-group">
                        <label htmlFor="devIp">IP Address (Optional)</label>
                        <input
                            id="devIp"
                            type="text"
                            value={ipAddress}
                            onChange={(e) => setIpAddress(e.target.value)}
                            placeholder="192.168.1.10"
                        />
                    </div>

                    {error && <div className="form-error-message">{error}</div>}

                    <div className="modal-actions">
                        <button type="button" className="btn-secondary" onClick={onClose} disabled={isLoading}>
                            Cancel
                        </button>
                        <button type="submit" className="btn-primary" disabled={isLoading}>
                            {isLoading ? 'Saving...' : (initialData ? 'Update Device' : 'Add Device')}
                        </button>
                    </div>
                </form>
            </div>
        </div>
    );
};
