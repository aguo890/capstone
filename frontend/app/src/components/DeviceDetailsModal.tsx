import React from 'react';
import './DeviceDetailsModal.css'; // Specific styles only
import { Device } from '../pages/StudentCard';

interface DeviceDetailsModalProps {
    device: Device;
    onClose: () => void;
    onDisconnect: (id: number) => void;
}

export const DeviceDetailsModal: React.FC<DeviceDetailsModalProps> = ({ device, onClose, onDisconnect }) => {
    // Generate Display Name
    const studentName = device.first_name
        ? `${device.first_name} ${device.last_name || ''}`
        : "N/A";

    return (
        <div className="modal-overlay" onClick={onClose}>
            <div className="device-modal-card" onClick={(e) => e.stopPropagation()}>
                <div className="modal-header-badge">
                    <h2>{device.name}</h2>
                    <span className={`status-pill ${device.is_online ? 'on' : 'off'}`}>
                        {device.is_online ? 'ACTIVE' : 'OFFLINE'}
                    </span>
                </div>

                <div className="modal-body-content">
                    {/* User Information Section */}
                    <div className="info-group">
                        <label>Current User</label>
                        {device.is_online ? (
                            <div className="user-detail-row">
                                <span className="avatar-circle">{device.first_name?.charAt(0) || 'U'}</span>
                                <div>
                                    <strong>{studentName}</strong>
                                    <p>{device.student_email}</p>
                                </div>
                            </div>
                        ) : (
                            <p className="placeholder-text">Device is currently empty.</p>
                        )}
                    </div>

                    <hr className="divider" />

                    {/* Technical Specs Section */}
                    <div className="info-group">
                        <label>Technical Details</label>
                        <div className="tech-row">
                            <span>MAC Address:</span>
                            <code className="code-badge">{device.mac_address}</code>
                        </div>
                        <div className="tech-row">
                            <span>IP Address:</span>
                            <code className="code-badge">{device.ip_address}</code>
                        </div>
                        <div className="tech-row">
                            <span>System ID:</span>
                            <code>#{device.id}</code>
                        </div>
                        {device.is_online && (
                            <div className="tech-row">
                                <span>Network Status:</span>
                                <span className="connected-text">● Connected via Ethernet</span>
                            </div>
                        )}
                    </div>

                    {/* Action Footer */}
                    <div className="modal-actions">
                        {device.is_online ? (
                            <>
                                <button className="btn-primary" onClick={() => alert('Feature simulated: Opening VNC Viewer...')}>
                                    View Screen
                                </button>
                                <button className="btn-danger" onClick={() => onDisconnect(device.id)}>
                                    Disconnect User
                                </button>
                            </>
                        ) : (
                            <button className="btn-secondary" onClick={onClose} style={{ width: '100%' }}>
                                Close Menu
                            </button>
                        )}
                    </div>
                </div>
            </div>
        </div>
    );
};