// frontend/app/src/components/LabLayoutViewer.tsx
import React from 'react'; import { Device } from '../pages/StudentCard'; // Assumes Device type is exportable from StudentCard
import './LabLayoutEditor.css'; // Reuses styles for tables
import '../pages/LabOverview.css'; // Reuses styles for map-specific elements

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

// frontend/app/src/components/LabLayoutViewer.tsx

interface Props {
    layout: LayoutTable[];
    devices: Device[];
    onDeviceClick: (device: Device) => void;
    scale: number;
    canonicalWidth: number;
    canonicalHeight: number;
}
export const LabLayoutViewer: React.FC<Props> = ({ layout, devices, onDeviceClick, scale, canonicalWidth, canonicalHeight }) => {

    // --- Viewer-specific helper logic remains the same ---
    const sortedDevices = [...devices].sort((a, b) => a.id - b.id);
    const getDevicesForRange = (start: number, end: number) => {
        return sortedDevices.filter(d => d.id >= start && d.id <= end);
    };

    // frontend/app/src/components/LabLayoutViewer.tsx

    return (
        // The outer div is now just a flexible container.
        <div className="room-floor map-canvas">
            <div
                className="map-physical-world"
                style={{
                    width: `${canonicalWidth}px`,
                    height: `${canonicalHeight}px`,
                    transform: `translate(-50%, -50%) scale(${scale})`,
                    /* transformOrigin defaults to 'center', which is now correct */
                }}
            >
                {/* The original rendering logic is now placed inside the new engine's skeleton */}
                {layout.map((table) => {
                    const tableDevices = getDevicesForRange(table.start, table.end);
                    return (
                        <div
                            key={table.id || `tmp-${table.ui_x}-${table.ui_y}`}
                            className="map-table-container"
                            style={{
                                left: `${table.ui_x}px`, top: `${table.ui_y}px`,
                                width: `${table.width}px`, height: `${table.height}px`,
                                transform: `rotate(${table.rotation}deg)`,
                            }}
                        >
                            <div className="map-table-label">{table.label}</div>
                            <div className="map-table-grid" style={{
                                gridTemplateColumns: `repeat(${table.grid_cols || 5}, 1fr)`,
                                gridTemplateRows: `repeat(${table.grid_rows || 2}, 1fr)`,
                            }}>
                                {tableDevices.map(d => (
                                    <div
                                        key={d.id}
                                        className={`map-tile-device ${d.is_online ? 'online' : 'offline'}`}
                                        title={d.is_online ? `Student: ${d.first_name} ${d.last_name}` : `ID: ${d.id}`}
                                        onClick={() => onDeviceClick(d)}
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
    );
};