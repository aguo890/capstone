import React, { useState, useEffect, useRef } from 'react'; // Add useRef
import { useParams } from 'react-router-dom';
// RE-ADD 'Device' here to use the shared definition
import { StudentCard, Device } from './StudentCard';
import { LabLayoutEditor } from '../components/LabLayoutEditor';
import { DeviceDetailsModal } from '../components/DeviceDetailsModal';
import { LabLayoutViewer } from '../components/LabLayoutViewer';
import './LabOverview.css';

// (Deleted local Device interface to prevent conflict)

interface ApiResponse {
    devices: Device[];
}
// 1. CLEANUP: Only keep one definition (The detailed one)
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
    grid_rows: number; // Added this
    grid_cols: number; // Added this
}

export const LabOverview = () => {
    const { sectionId } = useParams<{ sectionId: string }>();

    const [devices, setDevices] = useState<Device[]>([]);
    const [roomLayout, setRoomLayout] = useState<LayoutTable[]>([]);
    const [selectedDevice, setSelectedDevice] = useState<Device | null>(null); // Added

    // New Handlers
    const handleDeviceClick = (device: Device) => {
        setSelectedDevice(device);
    };

    const handleDisconnectUser = (id: number) => {
        alert(`Disconnection request sent for Device #${id} (Simulation)`);
        setSelectedDevice(null);
    };

    const [loading, setLoading] = useState<boolean>(true);
    const [error, setError] = useState<string | null>(null);

    // Initialize from LocalStorage, default to false (Simplified) if not set
    const [isMapLayout, setIsMapLayout] = useState<boolean>(() => {
        return localStorage.getItem('labOverview_isMapLayout') === 'true';
    });

    // Save to LocalStorage whenever it changes
    useEffect(() => {
        localStorage.setItem('labOverview_isMapLayout', String(isMapLayout));
    }, [isMapLayout]);

    const [showLayoutEditor, setShowLayoutEditor] = useState<boolean>(false);

    // --- Dynamic Scaling for Room Map ---
    const LAB_CANONICAL_WIDTH = 2200; // The "true" width of the lab layout
    const LAB_CANONICAL_HEIGHT = 1104; // The "true" height
    const wrapperRef = useRef<HTMLDivElement>(null);
    const [scale, setScale] = useState(1);

    useEffect(() => {
        // We only need the observer when the map is visible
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

        // Cleanup observer on unmount or when view toggles
        return () => resizeObserver.disconnect();
    }, [isMapLayout, loading, devices.length]); // Re-run when layout, loading state, or data changes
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

    const fetchLayout = async () => {
        try {
            const layoutRes = await fetch(`http://127.0.0.1:8000/api/layout`);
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
            try {
                const deviceRes = await fetch(`http://127.0.0.1:8000/get_devices?section_id=${sectionId}`);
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
    }, [sectionId]);

    const handleSaveLayout = () => {
        fetchLayout();
        setShowLayoutEditor(false);
    };

    const totalCapacity = devices.length;
    const onlineCount = devices.filter(d => d.is_online).length;
    const progress = totalCapacity > 0 ? (onlineCount / totalCapacity) * 100 : 0;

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
                            {/* View 1: Simplified Priority Grid */}
                            {!isMapLayout && (
                                <div className="student-grid">
                                    {activeFirstDevices.map((device) => (
                                        <StudentCard key={device.id} device={device} isOnline={device.is_online} />
                                    ))}
                                </div>
                            )}
                            {/* View 2: Sleek Physical Map */}
                            {isMapLayout && (
                                <>
                                    <button
                                        className="map-config-overlay-btn"
                                        onClick={() => setShowLayoutEditor(true)}
                                    >
                                        {/* ⚙ Configure Layout */}
                                        ⚙ Config
                                    </button>
                                    <LabLayoutViewer
                                        layout={roomLayout}
                                        devices={devices}
                                        onDeviceClick={handleDeviceClick}
                                        scale={scale} // Pass the calculated scale down
                                        canonicalWidth={LAB_CANONICAL_WIDTH}
                                        canonicalHeight={LAB_CANONICAL_HEIGHT}
                                    />
                                </>
                            )}
                        </div>

                        {showLayoutEditor && (
                            // ...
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
                )
                }
            </div >
        </div>
    );
};