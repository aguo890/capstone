// frontend/src/components/LabOverview.tsx
import React, { useState, useEffect } from 'react';
import { useParams } from 'react-router-dom';
import { StudentCard, Device } from './StudentCard';
import './LabOverview.css';

interface ApiResponse {
    devices: Device[];
}

export const LabOverview = () => {
    const { sectionId } = useParams<{ sectionId: string }>();

    const [devices, setDevices] = useState<Device[]>([]);
    const [loading, setLoading] = useState<boolean>(true);
    const [error, setError] = useState<string | null>(null);

    // Toggle: False = Simplified Grid, True = Room Map
    const [isMapLayout, setIsMapLayout] = useState<boolean>(false);

    const [sectionName] = useState<string>(() => {
        const storedName = localStorage.getItem('activeCourseName');
        return storedName ? storedName : `Section ${sectionId}`;
    });

    // 1. Data Sorting strategies

    // A. STRICT NUMERICAL SORT (For the Room Map - Physical Location)
    const sortedDevices = [...devices].sort((a, b) => a.id - b.id);

    // B. PRIORITY SORT (For Simplified Grid - Online First, then ID)
    const activeFirstDevices = [...devices].sort((a, b) => {
        // If statuses are different, prioritize Online (true) over Offline (false)
        if (a.is_online !== b.is_online) {
            return a.is_online ? -1 : 1;
        }
        // If statuses are the same, sort numerically by ID
        return a.id - b.id;
    });

    // Split 40 -> 20 Left, 20 Right
    const midPoint = Math.ceil(sortedDevices.length / 2);
    const leftSide = sortedDevices.slice(0, midPoint);
    const rightSide = sortedDevices.slice(midPoint);

    // Split Banks into Tables (Top 10 vs Bottom 10)
    const leftTopTable = leftSide.slice(0, 10);
    const leftBottomTable = leftSide.slice(10);
    const rightTopTable = rightSide.slice(0, 10);
    const rightBottomTable = rightSide.slice(10);

    // 2. Fetch Loop
    useEffect(() => {
        if (!sectionId) return;
        const fetchDevices = async () => {
            try {
                const response = await fetch(`http://127.0.0.1:8000/get_devices?section_id=${sectionId}`);
                if (!response.ok) throw new Error(`HTTP Error: ${response.status}`);
                const data: ApiResponse = await response.json();
                setDevices(data.devices);
                setError(null);
            } catch (err: any) {
                console.error("Background fetch failed:", err);
            } finally {
                setLoading(false);
            }
        };

        fetchDevices();
        const intervalId = setInterval(fetchDevices, 2000);
        return () => clearInterval(intervalId);
    }, [sectionId]);

    const totalCapacity = devices.length;
    const onlineCount = devices.filter(d => d.is_online).length;
    const progress = totalCapacity > 0 ? (onlineCount / totalCapacity) * 100 : 0;

    return (
        <div className="content-card">
            {/* Header Row */}
            <div className="lab-header-row">
                <h1>{sectionName}</h1>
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

            {/* Summary Bar */}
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
                    {isMapLayout && (
                        <div className="lab-room-container">

                            <div className="instructor-zone">
                                <div className="instructor-desk">
                                    FRONT
                                </div>
                            </div>

                            <div className="room-floor">
                                {/* LEFT BANK (2 Tables) */}
                                <div className="bank-column">
                                    <div className="computer-table-cluster">
                                        <div className="table-label">Table 1</div>
                                        {leftTopTable.map(d => (
                                            <StudentCard key={d.id} device={d} isOnline={d.is_online} />
                                        ))}
                                    </div>
                                    {leftBottomTable.length > 0 && (
                                        <div className="computer-table-cluster">
                                            <div className="table-label">Table 2</div>
                                            {leftBottomTable.map(d => (
                                                <StudentCard key={d.id} device={d} isOnline={d.is_online} />
                                            ))}
                                        </div>
                                    )}
                                </div>

                                {/* CENTRAL AISLE
                                <div className="aisle-marker">
                                    <div className="floor-arrow">AISLE &uarr;</div>
                                </div> */}

                                {/* RIGHT BANK (2 Tables) */}
                                <div className="bank-column">
                                    <div className="computer-table-cluster">
                                        <div className="table-label">Table 3</div>
                                        {rightTopTable.map(d => (
                                            <StudentCard key={d.id} device={d} isOnline={d.is_online} />
                                        ))}
                                    </div>
                                    {rightBottomTable.length > 0 && (
                                        <div className="computer-table-cluster">
                                            <div className="table-label">Table 4</div>
                                            {rightBottomTable.map(d => (
                                                <StudentCard key={d.id} device={d} isOnline={d.is_online} />
                                            ))}
                                        </div>
                                    )}
                                </div>
                            </div>
                        </div>
                    )}
                </>
            )}
        </div>
    );
};