import React, { useState, useMemo } from 'react';
import { ColumnDef } from '@tanstack/react-table';
import api from '../../../api/axiosConfig';
import { DataTable } from '../../common/DataTable';
import { DeviceModal } from './DeviceModal';
import { DeviceCsvUploadModal } from './DeviceCsvUploadModal';
import { Device } from '../../../types';
import './DeviceManagement.css';

interface DeviceListPageProps {
    devices: Device[];
    isLoading: boolean;
    error: string | null;
    onRefresh: () => void;
    setActionStatus: (status: { message: string; type: 'success' | 'error' } | null) => void;
}

export const DeviceListPage: React.FC<DeviceListPageProps> = ({
    devices,
    isLoading,
    error,
    onRefresh,
    setActionStatus
}) => {
    // Modal States
    const [isCreateModalOpen, setCreateModalOpen] = useState(false);
    const [isUploadModalOpen, setUploadModalOpen] = useState(false);
    const [editingDevice, setEditingDevice] = useState<Device | null>(null);

    const handleCreateDevice = async (deviceData: any) => {
        try {
            await api.post('/api/lab/devices', deviceData);
            setActionStatus({ message: `Device ${deviceData.name} created successfully.`, type: 'success' });
            onRefresh();
            return true;
        } catch (err: any) {
            const msg = err.response?.data?.detail || "Failed to create device.";
            throw new Error(msg); // Modal will catch this
        }
    };

    const handleUpdateDevice = async (deviceData: any) => {
        if (!editingDevice) return false;
        try {
            await api.put(`/api/lab/devices/${editingDevice.id}`, deviceData);
            setActionStatus({ message: `Device updated successfully.`, type: 'success' });
            onRefresh();
            return true;
        } catch (err: any) {
            const msg = err.response?.data?.detail || "Failed to update device.";
            throw new Error(msg);
        }
    };

    const handleDeleteDevice = async (device: Device) => {
        if (!window.confirm(`Are you sure you want to delete ${device.name} (${device.mac_address})?`)) {
            return;
        }
        try {
            await api.delete(`/api/lab/devices/${device.id}`);
            setActionStatus({ message: "Device deleted successfully.", type: 'success' });
            onRefresh();
        } catch (err: any) {
            const msg = err.response?.data?.detail || "Failed to delete device.";
            setActionStatus({ message: msg, type: 'error' });
        }
    };

    const handleCsvUpload = async (file: File) => {
        const formData = new FormData();
        formData.append('file', file);
        try {
            const response = await api.post('/api/lab/devices/upload-csv', formData, {
                headers: { 'Content-Type': 'multipart/form-data' }
            });
            onRefresh();
            return response.data;
        } catch (err: any) {
            const msg = err.response?.data?.detail || "CSV Upload failed.";
            throw new Error(msg);
        }
    };

    const removeAllDevices = async () => {
        if (!window.confirm("Are you sure you want to delete all devices?")) {
            return;
        }
        try {
            await api.delete('/api/lab/devices');
            setActionStatus({ message: "All devices deleted successfully.", type: 'success' });
            onRefresh();
        } catch (err: any) {
            const msg = err.response?.data?.detail || "Failed to delete devices.";
            setActionStatus({ message: msg, type: 'error' });
        }
    };

    const columns = useMemo<ColumnDef<Device>[]>(() => [
        {
            accessorKey: 'name',
            header: 'Device Name',
            cell: ({ row }) => <span style={{ fontWeight: 600 }}>{row.original.name}</span>
        },
        {
            accessorKey: 'mac_address',
            header: 'MAC Address',
            cell: ({ getValue }) => <span style={{ fontFamily: 'monospace' }}>{getValue() as string}</span>
        },
        {
            accessorKey: 'ip_address',
            header: 'IP Address',
            cell: ({ getValue }) => <span style={{ fontFamily: 'monospace' }}>{getValue() as string || '-'}</span>
        },
        {
            id: 'status',
            header: 'Status',
            cell: ({ row }) => (
                <div className={`device-status ${row.original.is_online ? 'status-online' : 'status-offline'}`}>
                    <span className="status-dot"></span>
                    {row.original.is_online ? 'Online' : 'Offline'}
                </div>
            )
        },
        {
            id: 'user',
            header: 'Current User',
            cell: ({ row }) => row.original.is_online && row.original.first_name
                ? `${row.original.first_name} ${row.original.last_name} (${row.original.student_email})`
                : '-'
        },
        {
            id: 'actions',
            header: 'Actions',
            cell: ({ row }) => (
                <div style={{ display: 'flex', gap: '8px' }}>
                    <button
                        className="btn-secondary"
                        style={{ padding: '4px 8px', fontSize: '0.8rem' }}
                        onClick={() => setEditingDevice(row.original)}
                    >
                        Edit
                    </button>
                    <button
                        className="delete-btn-danger"
                        style={{ padding: '4px 8px', fontSize: '0.8rem' }}
                        onClick={() => handleDeleteDevice(row.original)}
                    >
                        Delete
                    </button>
                </div>
            ),
        },
    ], [onRefresh]); // Correct dependency

    return (
        <div className="data-explorer-container">
            <div className="device-header">
                <div>
                    <h2>Device Management</h2>
                    <p>Manage lab computers, IP configurations, and view live status.</p>
                </div>
                <div className="device-controls">
                    <button className="vote-btn-secondary btn-upload" onClick={() => setUploadModalOpen(true)}>
                        <span>📄</span> Bulk Upload CSV
                    </button>
                    <button className="create-btn-primary" onClick={() => setCreateModalOpen(true)}>
                        + Add Device
                    </button>
                    <button className="delete-btn-danger" onClick={() => removeAllDevices()}>
                        - Remove All Devices
                    </button>
                </div>
            </div>

            {isLoading ? (
                <div>Loading devices...</div>
            ) : error ? (
                <div className="error-box">{error}</div>
            ) : (
                <DataTable
                    columns={columns}
                    data={devices}
                />
            )}

            {/* Create Modal */}
            <DeviceModal
                isOpen={isCreateModalOpen}
                onClose={() => setCreateModalOpen(false)}
                onSave={handleCreateDevice}
            />

            {/* Edit Modal */}
            <DeviceModal
                isOpen={!!editingDevice}
                onClose={() => setEditingDevice(null)}
                onSave={handleUpdateDevice}
                initialData={editingDevice}
            />

            {/* CSV Modal */}
            <DeviceCsvUploadModal
                isOpen={isUploadModalOpen}
                onClose={() => setUploadModalOpen(false)}
                onUpload={handleCsvUpload}
            />
        </div>
    );
};
