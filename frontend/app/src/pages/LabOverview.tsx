import React, { useState, useEffect, useRef } from 'react';
import { useParams } from 'react-router-dom';
import { StudentCard, Device } from './StudentCard';
import { LabLayoutEditor } from '../components/LabLayoutEditor';
import { DeviceDetailsModal } from '../components/DeviceDetailsModal';
import './LabOverview.css';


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

    const [isMapLayout, setIsMapLayout] = useState<boolean>(false);
    const [showLayoutEditor, setShowLayoutEditor] = useState<boolean>(false);

    // Auto-scale for "Simplified" view as well
    // Auto-scale Logic
    const mapContainerRef = useRef<HTMLDivElement>(null);
    const [mapScale, setMapScale] = useState(1);

    useEffect(() => {
        if (!isMapLayout) return;
        const calcScale = () => {
            if (mapContainerRef.current) {
                // Get the CONTAINER size (650px height fixed in CSS)
                const w = mapContainerRef.current.clientWidth;
                const h = mapContainerRef.current.clientHeight;

                // [Fix] Zero Padding: Map fits tight to the container edges
                const safeW = w;
                const safeH = h;

                // Calculate ratios to fit both dimensions
                const scaleW = safeW / 1400;
                const scaleH = safeH / 900;

                // Since we fixed CSS Aspect Ratio, these two should be nearly identical.
                // We pick Min to respect the 'max-height' CSS rule if it kicks in.
                setMapScale(Math.min(scaleW, scaleH));
            }
        };
        // Initial Calc + Delay to allow DOM paint
        const timer = setTimeout(calcScale, 100);
        window.addEventListener('resize', calcScale);

        return () => {
            window.removeEventListener('resize', calcScale);
            clearTimeout(timer);
        };
    }, [isMapLayout]);

    const [sectionName] = useState<string>(() => {
        const storedName = localStorage.getItem('activeCourseName');
        return storedName ? storedName : `Section ${sectionId}`;
    });

    const sortedDevices = [...devices].sort((a, b) => a.id - b.id);

    const activeFirstDevices = [...devices].sort((a, b) => {
        if (a.is_online !== b.is_online) {
            return a.is_online ? -1 : 1;
        }
        return a.id - b.id;
    });

    const getDevicesForRange = (start: number, end: number) => {
        return sortedDevices.filter(d => d.id >= start && d.id <= end);
    };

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
        <div className="content-card">
            <div className="lab-header-row">
                <div style={{ display: 'flex', alignItems: 'center', gap: '1rem' }}>
                    <h1>{sectionName}</h1>
                    <button className="btn-small" onClick={() => setShowLayoutEditor(true)}>
                        ⚙ Config
                    </button>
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
                    {/* View 1: Simplified Priority Grid */}
                    {!isMapLayout && (
                        <div className="student-grid">
                            {activeFirstDevices.map((device) => (
                                <StudentCard key={device.id} device={device} isOnline={device.is_online} />
                            ))}
                        </div>
                    )}

                    {/* View 2: Sleek Physical Map */}
                    {/* View 2: Sleek Physical Map */}
                    {isMapLayout && (
                        <div className="room-floor map-canvas" ref={mapContainerRef}>
                            {/* [FIX] Scale Wrapper: Shrinks the DOM footprint to match Visual Scale */}
                            <div
                                className="map-scaler-wrapper"
                                style={{
                                    width: `${1400 * mapScale}px`,
                                    height: `${900 * mapScale}px`,
                                    position: 'relative' // Needed for the child absolute positioning to anchor here if needed, or just flow.
                                }}
                            >
                                <div className="map-physical-world" style={{
                                    width: '1400px',
                                    height: '900px',
                                    transform: `scale(${mapScale})`,
                                    transformOrigin: 'top left', // Anchors map to 0,0 of wrapper
                                    position: 'absolute',
                                    top: 0,
                                    left: 0
                                }}>
                                    {roomLayout.map((table) => {
                                        const tableDevices = getDevicesForRange(table.start, table.end);
                                        const k = table.id ? table.id : `tmp-${table.ui_x}-${table.ui_y}`;

                                        return (
                                            <div
                                                key={k}
                                                className="map-table-container"
                                                style={{
                                                    left: `${table.ui_x}px`,
                                                    top: `${table.ui_y}px`,
                                                    width: `${table.width}px`,
                                                    height: `${table.height}px`,
                                                    transform: `rotate(${table.rotation}deg)`,
                                                }}
                                            >
                                                <div className="map-table-label">
                                                    {table.label}
                                                </div>

                                                <div
                                                    className="map-table-grid"
                                                    style={{
                                                        gridTemplateColumns: `repeat(${table.grid_cols || 5}, 1fr)`,
                                                        gridTemplateRows: `repeat(${table.grid_rows || 2}, 1fr)`,
                                                    }}
                                                >
                                                    {tableDevices.map(d => (
                                                        <div
                                                            key={d.id}
                                                            className={`map-tile-device ${d.is_online ? 'online' : 'offline'}`}
                                                            title={d.is_online ? `Student: ${d.first_name} ${d.last_name}\nEmail: ${d.student_email}` : `ID: ${d.id}\nStatus: Available`}
                                                            onClick={() => handleDeviceClick(d)}
                                                        >
                                                            <span className="tile-text">
                                                                {d.is_online ? (d.first_name || d.id) : d.id}
                                                            </span>
                                                        </div>
                                                    ))}
                                                </div>
                                            </div>
                                        );
                                    })}
                                </div>
                            </div>
                        </div> /* [Fix] Properly close 'room-floor' div */
                    )}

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
    );
};
