// LabOverview.tsx
import React, { useState, useEffect, useRef } from 'react';
import { useParams } from 'react-router-dom';
import { StudentCard, Device } from './StudentCard';
import { LabLayoutEditor } from '../components/LabLayoutEditor';
import { DeviceDetailsModal } from '../components/DeviceDetailsModal';
import { LabLayoutViewer } from '../components/LabLayoutViewer';
import './LabOverview.css';

// 1. IMPORT AUTH CONTEXT
import { useAuth } from '../context/AuthContext';

interface ApiResponse {
    devices: Device[];
}

interface LayoutTable {
    id: number;
    label: string;
    start: number;
    end: number;
    ui_x: number;
    ui_y: number;
    width: number;
    height: number;
    rotation: number;
    grid_rows: number;
    grid_cols: number;
}

export const LabOverview = () => {
    const { sectionId } = useParams<{ sectionId: string }>();
    const { user } = useAuth(); // 2. GET USER FOR TOKEN

    const [devices, setDevices] = useState<Device[]>([]);
    const [roomLayout, setRoomLayout] = useState<LayoutTable[]>([]);
    const [selectedDevice, setSelectedDevice] = useState<Device | null>(null);

    const handleDeviceClick = (device: Device) => {
        setSelectedDevice(device);
    };

    const handleDisconnectUser = (id: number) => {
        alert(`Disconnection request sent for Device #${id} (Simulation)`);
        setSelectedDevice(null);
    };

    const [loading, setLoading] = useState<boolean>(true);
    const [error, setError] = useState<string | null>(null);

    const [isMapLayout, setIsMapLayout] = useState<boolean>(() => {
        return localStorage.getItem('labOverview_isMapLayout') === 'true';
    });

    useEffect(() => {
        localStorage.setItem('labOverview_isMapLayout', String(isMapLayout));
    }, [isMapLayout]);

    const [showLayoutEditor, setShowLayoutEditor] = useState<boolean>(false);

    // --- Dynamic Scaling ---
    const LAB_CANONICAL_WIDTH = 2200;
    const LAB_CANONICAL_HEIGHT = 1104;
    const wrapperRef = useRef<HTMLDivElement>(null);
    const [scale, setScale] = useState(1);

    useEffect(() => {
        if (!isMapLayout || !wrapperRef.current) return;

        const resizeObserver = new ResizeObserver(entries => {
            for (let entry of entries) {
                const { width: containerWidth, height: containerHeight } = entry.contentRect;
                const widthScale = containerWidth / LAB_CANONICAL_WIDTH;
                const heightScale = containerHeight / LAB_CANONICAL_HEIGHT;
                const newScale = Math.min(widthScale, heightScale);
                setScale(newScale);
            }
        });

        resizeObserver.observe(wrapperRef.current);
        return () => resizeObserver.disconnect();
    }, [isMapLayout, loading, devices.length]);

    const [sectionName] = useState<string>(() => {
        const storedName = localStorage.getItem('activeCourseName');
        return storedName ? storedName : `Section ${sectionId}`;
    });

    const activeFirstDevices = [...devices].sort((a, b) => {
        if (a.is_online !== b.is_online) {
            return a.is_online ? -1 : 1;
        }
        return a.id - b.id;
    });

    // 3. SECURE FETCH WRAPPER
    const getAuthHeaders = () => {
        const token = localStorage.getItem('token');
        return {
            'Content-Type': 'application/json',
            'Authorization': token ? `Bearer ${token}` : ''
        };
    };

    const fetchLayout = async () => {
        try {
            // Updated URL to modular structure
            const layoutRes = await fetch(`http://localhost:8000/api/lab/layout`, {
                headers: getAuthHeaders()
            });
            if (layoutRes.ok) {
                const layoutData = await layoutRes.json();
                setRoomLayout(layoutData.layout);
            }
        } catch (e) {
            console.error("Layout fetch failed", e);
        }
    };

    useEffect(() => {
        const fetchData = async () => {
            if (!user) return; // Wait for user context
            try {
                // Updated URL to modular structure + Added Headers
                const deviceRes = await fetch(
                    `http://localhost:8000/api/lab/devices?section_id=${sectionId}`,
                    { headers: getAuthHeaders() }
                );

                if (!deviceRes.ok) throw new Error("Failed to load section data");

                const deviceData: ApiResponse = await deviceRes.json();
                setDevices(deviceData.devices);

                setLoading(false);
            } catch (err: any) {
                console.error("Fetch failed:", err);
                setError("Failed to load lab data.");
                setLoading(false);
            }
        };

        fetchLayout();
        fetchData();

        const intervalId = setInterval(fetchData, 2000);
        return () => clearInterval(intervalId);
    }, [sectionId, user]); // Added user dependency

    const handleSaveLayout = () => {
        fetchLayout();
        setShowLayoutEditor(false);
    };

    const totalCapacity = devices.length;
    const onlineCount = devices.filter(d => d.is_online).length;
    const progress = totalCapacity > 0 ? (onlineCount / totalCapacity) * 100 : 0;

    if (!user) return <div className="p-10">Authenticating...</div>; // Safety check

    return (
        <div className="overview-container">
            <div className="content-card">
                <div className="lab-header-row">
                    <div style={{ display: 'flex', alignItems: 'center', gap: '1rem' }}>
                        <h1>{sectionName}</h1>
                    </div>
                    <div className="view-toggle">
                        <span className={!isMapLayout ? "active-view" : ""}>Simplified</span>
                        <label className="switch">
                            <input
                                type="checkbox"
                                checked={isMapLayout}
                                onChange={() => setIsMapLayout(!isMapLayout)}
                            />
                            <span className="slider round"></span>
                        </label>
                        <span className={isMapLayout ? "active-view" : ""}>Room Map</span>
                    </div>
                </div>

                <div className="lab-summary">
                    <div className="stats-text">
                        <strong>{onlineCount}/{totalCapacity}</strong> Devices Online
                    </div>
                    <div className="progress-bar-container">
                        <div className="progress-bar-fill" style={{ width: `${progress}%` }}></div>
                    </div>
                </div>

                {loading && <p>Loading data...</p>}
                {error && <p style={{ color: 'red' }}>{error}</p>}

                {!loading && !error && devices.length === 0 && (
                    <div className="no-data-message">
                        <p><strong>No Active Connections Found</strong></p>
                    </div>
                )}

                {!loading && !error && devices.length > 0 && (
                    <>
                        <div
                            className={`lab-view-wrapper ${isMapLayout ? 'map-mode' : 'grid-mode'}`}
                            ref={wrapperRef}
                        >
                            {!isMapLayout && (
                                <div className="student-grid">
                                    {activeFirstDevices.map((device) => (
                                        <StudentCard key={device.id} device={device} isOnline={device.is_online} />
                                    ))}
                                </div>
                            )}
                            {isMapLayout && (
                                <>
                                    <button
                                        className="map-config-overlay-btn"
                                        onClick={() => setShowLayoutEditor(true)}
                                    >
                                        ⚙ Config
                                    </button>
                                    <LabLayoutViewer
                                        layout={roomLayout}
                                        devices={devices}
                                        onDeviceClick={handleDeviceClick}
                                        scale={scale}
                                        canonicalWidth={LAB_CANONICAL_WIDTH}
                                        canonicalHeight={LAB_CANONICAL_HEIGHT}
                                    />
                                </>
                            )}
                        </div>

                        {showLayoutEditor && (
                            <LabLayoutEditor
                                currentLayout={roomLayout}
                                onCancel={() => setShowLayoutEditor(false)}
                                onSave={handleSaveLayout}
                            />
                        )}

                        {selectedDevice && (
                            <DeviceDetailsModal
                                device={selectedDevice}
                                onClose={() => setSelectedDevice(null)}
                                onDisconnect={handleDisconnectUser}
                            />
                        )}
                    </>
                )}
            </div>
        </div>
    );
};