import React, { useState, useRef, useEffect } from 'react';
import './LabLayoutEditor.css'; // Moved specific styles here

// --- Types ---
interface TableDraft {
    id?: number;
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

// Internal Interface for the Red Lines
interface GuideLine {
    type: 'vertical' | 'horizontal';
    position: number;   // The X or Y coordinate
    variant: 'center' | 'edge';
}

interface Props {
    currentLayout: any[];
    onSave: () => void;
    onCancel: () => void;
}

const SNAP_THRESHOLD = 10; // How close pixels need to be to trigger the red line
const RESOLUTION_MULTIPLIER = 2; // Create a higher-res coordinate system

export const LabLayoutEditor: React.FC<Props> = ({ currentLayout, onSave, onCancel }) => {
    const initialTables: TableDraft[] = Array.isArray(currentLayout)
        ? JSON.parse(JSON.stringify(currentLayout))
        : [];

    const [roomDimensions, setRoomDimensions] = useState({ width: 1, height: 1 }); // DYNAMIC state
    const [tables, setTables] = useState<TableDraft[]>(initialTables);
    const [selectedIdx, setSelectedIdx] = useState<number | null>(null);
    const [clipboard, setClipboard] = useState<TableDraft | null>(null); // New Clipboard State

    // --- SMART GUIDES STATE ---
    const [activeGuides, setActiveGuides] = useState<GuideLine[]>([]);

    // Auto-Scale Logic
    // Auto-Scale Logic
    const [scale, setScale] = useState(1);
    const [isPanning, setIsPanning] = useState(false);
    const [panOffset, setPanOffset] = useState({ x: 0, y: 0 });
    const panStartRef = useRef({ x: 0, y: 0 }); // Use ref to avoid re-renders on move
    // FIX: Use ResizeObserver to auto-fill container bounds accurately
    useEffect(() => {
        const element = canvasRef.current;
        if (!element) return;

        const observer = new ResizeObserver(() => {
            const parentW = element.clientWidth;
            const parentH = element.clientHeight;

            // GOAL: Set the virtual room dimensions to be a high-res version
            // of the container's exact aspect ratio.
            setRoomDimensions({
                width: parentW * RESOLUTION_MULTIPLIER,
                height: parentH * RESOLUTION_MULTIPLIER
            });

            // The scale is now a constant inverse of the multiplier.
            setScale(1 / RESOLUTION_MULTIPLIER);

            // With a perfectly fitting canvas, we no longer need letterbox
            // offsets. Panning can start from the center.
            setPanOffset({ x: 0, y: 0 });
        });

        observer.observe(element);
        return () => observer.disconnect();
    }, []);

    const [dragStart, setDragStart] = useState<{
        mouseX: number, mouseY: number,
        elemX: number, elemY: number,
        elemW: number, elemH: number
    } | null>(null);
    const [resizeMode, setResizeMode] = useState<boolean>(false);

    const canvasRef = useRef<HTMLDivElement>(null);

    // --- KEYBOARD HANDLING (NUDGE & COPY/PASTE) ---
    useEffect(() => {
        const handleKeyDown = (e: KeyboardEvent) => {
            const target = e.target as HTMLElement;
            if (target.tagName === 'INPUT' || target.tagName === 'TEXTAREA') return;

            // COPY: Ctrl+C
            if ((e.ctrlKey || e.metaKey) && e.key.toLowerCase() === 'c') {
                if (selectedIdx !== null) {
                    e.preventDefault();
                    setClipboard(tables[selectedIdx]);
                }
                return;
            }

            // PASTE: Ctrl+V
            if ((e.ctrlKey || e.metaKey) && e.key.toLowerCase() === 'v') {
                if (clipboard) {
                    e.preventDefault();
                    const newTable = JSON.parse(JSON.stringify(clipboard)); // Deep copy
                    newTable.id = undefined; // Remove DB ID to force new entry
                    newTable.ui_x += 20; // Visual Offset
                    newTable.ui_y += 20;
                    setTables(prev => [...prev, newTable]);
                    // Select the new table
                    setTimeout(() => setSelectedIdx(tables.length), 0);
                }
                return;
            }

            if (selectedIdx === null) return;

            // DELETE: Backspace or Delete
            if (e.key === 'Delete' || e.key === 'Backspace') {
                e.preventDefault();
                setTables(prev => prev.filter((_, i) => i !== selectedIdx));
                setSelectedIdx(null);
                return;
            }

            // ROTATE: 'R' Key
            if (e.key.toLowerCase() === 'r') {
                setTables(prev => {
                    const copy = [...prev];
                    const t = copy[selectedIdx];
                    copy[selectedIdx] = { ...t, rotation: (t.rotation + 90) % 360 };
                    return copy;
                });
                return;
            }

            if (["ArrowUp", "ArrowDown", "ArrowLeft", "ArrowRight"].includes(e.key)) {
                e.preventDefault();
                setTables(prev => {
                    const t = prev[selectedIdx];
                    if (!t) return prev; // Safety check
                    const copy = [...prev];
                    const nudge = e.shiftKey ? 20 : 1;
                    if (e.key === "ArrowRight") copy[selectedIdx] = { ...t, ui_x: t.ui_x + nudge };
                    if (e.key === "ArrowLeft") copy[selectedIdx] = { ...t, ui_x: t.ui_x - nudge };
                    if (e.key === "ArrowDown") copy[selectedIdx] = { ...t, ui_y: t.ui_y + nudge };
                    if (e.key === "ArrowUp") copy[selectedIdx] = { ...t, ui_y: t.ui_y - nudge };
                    return copy;
                });
            }
        };
        window.addEventListener('keydown', handleKeyDown);
        return () => window.removeEventListener('keydown', handleKeyDown);
    }, [selectedIdx, clipboard, tables]);


    // --- SMART ALIGNMENT LOGIC ---
    const getSnappedPosition = (
        currentPos: number,
        currentSize: number,
        otherTables: TableDraft[],
        axis: 'x' | 'y',
        roomSize: number
    ) => {
        let bestSnap = currentPos; // Default: no snap
        let guide: GuideLine | null = null;
        let minDiff = SNAP_THRESHOLD;

        // Current Edges: [Start, Center, End]
        const currentEdges = [
            { val: currentPos, label: 'start' },
            { val: currentPos + currentSize / 2, label: 'center' },
            { val: currentPos + currentSize, label: 'end' }
        ];

        // 1. Check Room Center (Priority Base)
        const roomCenter = roomSize / 2;
        currentEdges.forEach(cEdge => {
            const diff = Math.abs(cEdge.val - roomCenter);
            if (diff < minDiff) {
                minDiff = diff;

                // Calculate offset to center the table on the room axis
                if (cEdge.label === 'center') bestSnap = roomCenter - currentSize / 2;
                else if (cEdge.label === 'end') bestSnap = roomCenter - currentSize;
                else bestSnap = roomCenter;

                guide = {
                    type: axis === 'x' ? 'vertical' : 'horizontal',
                    position: roomCenter,
                    variant: 'edge' // Use 'edge' style for a solid red room axis line
                };
            }
        });

        // 2. Check Table Neighbors
        otherTables.forEach(other => {
            const otherPos = axis === 'x' ? other.ui_x : other.ui_y;
            const otherSize = axis === 'x' ? other.width : other.height;

            // Target Edges with Labels to detect Center alignment
            const otherEdges = [
                { val: otherPos, label: 'start' },
                { val: otherPos + otherSize / 2, label: 'center' },
                { val: otherPos + otherSize, label: 'end' }
            ];

            // Compare every edge of Current vs every edge of Others
            currentEdges.forEach(cEdge => {
                otherEdges.forEach(oEdge => {
                    const diff = Math.abs(cEdge.val - oEdge.val);

                    if (diff < minDiff) {
                        minDiff = diff;

                        // Calculate offset needed to snap
                        if (cEdge.label === 'center') bestSnap = oEdge.val - currentSize / 2;
                        else if (cEdge.label === 'end') bestSnap = oEdge.val - currentSize;
                        else bestSnap = oEdge.val;

                        // Detect alignment type for visual styling (Solid for Edges, Dashed for Center)
                        const isCenterVariant = cEdge.label === 'center' || oEdge.label === 'center';

                        guide = {
                            type: axis === 'x' ? 'vertical' : 'horizontal',
                            position: oEdge.val,
                            variant: isCenterVariant ? 'center' : 'edge'
                        };
                    }
                });
            });
        });

        return { snappedVal: bestSnap, guide };
    };


    // --- MOUSE HANDLERS ---

    const handleMouseDown = (e: React.MouseEvent, idx: number, mode: 'move' | 'resize' = 'move') => {
        e.stopPropagation();
        setSelectedIdx(idx);
        const t = tables[idx];
        setDragStart({
            mouseX: e.clientX, mouseY: e.clientY,
            elemX: t.ui_x, elemY: t.ui_y,
            elemW: t.width, elemH: t.height
        });
        if (mode === 'resize') setResizeMode(true);
        setActiveGuides([]);
    };

    const handlePanMouseDown = (e: React.MouseEvent<HTMLDivElement>) => {
        // Only pan if the direct background is clicked, not a table.
        if (e.target === e.currentTarget) {
            setSelectedIdx(null); // Deselect any table
            panStartRef.current = { x: e.clientX, y: e.clientY };
            setIsPanning(true);
        }
    };

    const handleMouseMove = (e: React.MouseEvent) => {

        if (isPanning) {
            const dx = e.clientX - panStartRef.current.x;
            const dy = e.clientY - panStartRef.current.y;
            setPanOffset(prev => ({ x: prev.x + dx, y: prev.y + dy }));
            panStartRef.current = { x: e.clientX, y: e.clientY };
            return; // Don't allow table drag simultaneously
        }


        if (selectedIdx === null || dragStart === null) return;

        // Apply scale inversion so mouse follows object 1:1 visually
        const dx = (e.clientX - dragStart.mouseX) / scale;
        const dy = (e.clientY - dragStart.mouseY) / scale;

        setTables(prev => {
            const copy = [...prev];
            const t = copy[selectedIdx];
            const others = copy.filter((_, i) => i !== selectedIdx);

            const newGuides: GuideLine[] = [];

            if (resizeMode) {
                // RESIZE with simple snapping + Dimension Matching (Requested)
                const rawW = dragStart.elemW + dx;
                const rawH = dragStart.elemH + dy;

                let finalW = Math.max(40, rawW);
                let finalH = Math.max(40, rawH);

                // --- Dimension Snapping (Make sizes equal) ---
                others.forEach(o => {
                    // Check Width Match
                    if (Math.abs(o.width - finalW) < SNAP_THRESHOLD) {
                        finalW = o.width;
                    }
                    // Check Height Match
                    if (Math.abs(o.height - finalH) < SNAP_THRESHOLD) {
                        finalH = o.height;
                    }
                });

                copy[selectedIdx] = { ...t, width: finalW, height: finalH };
                // (Optional: Draw guide logic for sizing could go here, omitting for simplicity/cleanliness)

            } else {
                // MOVE with Smart Alignment
                const rawX = dragStart.elemX + dx;
                const rawY = dragStart.elemY + dy;

                const snapX = getSnappedPosition(rawX, t.width, others, 'x', roomDimensions.width);
                const snapY = getSnappedPosition(rawY, t.height, others, 'y', roomDimensions.height);



                // --- Boundary Check ---
                const container = canvasRef.current;
                if (!container) return copy; // Safety guard

                // Calculate the visible boundaries in map-coordinates.
                // This accounts for how the oversized map is panned/scaled within its container.
                const minX = -panOffset.x / scale;
                const minY = -panOffset.y / scale;

                // Find the max visible map coordinate and subtract the table's dimension to get the max allowed 'left'/'top' position.
                const maxX = ((container.clientWidth - panOffset.x) / scale) - t.width;
                const maxY = ((container.clientHeight - panOffset.y) / scale) - t.height;

                // Clamp the snapped position within these dynamic, viewport-aware boundaries.
                const safeX = Math.max(minX, Math.min(snapX.snappedVal, maxX));
                const safeY = Math.max(minY, Math.min(snapY.snappedVal, maxY));

                copy[selectedIdx] = { ...t, ui_x: safeX, ui_y: safeY };

                if (snapX.guide) newGuides.push(snapX.guide);
                if (snapY.guide) newGuides.push(snapY.guide);
            }

            setActiveGuides(newGuides);
            return copy;
        });
    };

    const handleMouseUp = () => {
        setDragStart(null);
        setResizeMode(false);
        setActiveGuides([]); // Clear red lines
        setIsPanning(false); // <-- End panning state
    };

    // --- Action Wrappers ---
    const updateSelected = (field: keyof TableDraft, value: any) => {
        if (selectedIdx === null) return;
        setTables(prev => { const n = [...prev]; n[selectedIdx] = { ...n[selectedIdx], [field]: value }; return n; });
    };
    const addTable = () => {
        setTables([...tables, { label: "New Table", start: 0, end: 0, ui_x: 50, ui_y: 50, width: 200, height: 120, rotation: 0, grid_rows: 0, grid_cols: 0 }]);
        setSelectedIdx(tables.length);
    };
    const deleteSelected = () => {
        if (selectedIdx !== null) { setTables(tables.filter((_, i) => i !== selectedIdx)); setSelectedIdx(null); }
    };
    const duplicateSelected = () => {
        if (selectedIdx !== null) {
            const newTable = JSON.parse(JSON.stringify(tables[selectedIdx]));
            newTable.id = undefined;
            newTable.ui_x += 20;
            newTable.ui_y += 20;
            setTables([...tables, newTable]);
            setSelectedIdx(tables.length); // Select the copy immediately
        }
    };
    const handleSave = async () => {
        try {
            // [Fix] Sanitize Payload: Ensure ID exists and coords are Ints
            const payload = tables.map(t => ({
                ...t,
                id: t.id ?? 0, // Default to 0 so Pydantic sees an Integer, not undefined
                ui_x: Math.round(t.ui_x),
                ui_y: Math.round(t.ui_y),
                width: Math.round(t.width),
                height: Math.round(t.height),
            }));

            const res = await fetch('http://127.0.0.1:8000/api/layout/update', {
                method: 'POST',
                headers: { 'Content-Type': 'application/json' },
                body: JSON.stringify(payload)
            });

            if (res.ok) {
                onSave();
            } else {
                console.error("Save failed with status:", res.status);
            }
        } catch (e) { console.error(e); }
    };

    return (
        <div className="modal-overlay" onMouseMove={handleMouseMove} onMouseUp={handleMouseUp}>
            <div className="layout-editor-container">
                <div className="editor-header">
                    <h3>Room Planner (Expiremental)</h3>
                    <div>
                        <button className="btn-secondary" onClick={addTable}>+ Add Table</button>
                        <button className="btn-primary" style={{ marginLeft: '10px' }} onClick={handleSave}>Save</button>
                        <button className="btn-cancel" style={{ marginLeft: '10px' }} onClick={onCancel}>Close</button>
                    </div>
                </div>

                {/* ... */}
                <div className="editor-workspace">
                    {/* Ref goes on the Workspace (Available Space) container */}
                    <div className="room-canvas" ref={canvasRef} onMouseDown={handlePanMouseDown}>

                        {/* 
                            NO WRAPPER.
                            The fixed layer is now the single source of truth for scale and pan.
                            This eliminates the nested-scaling bug.
                        */}
                        <div className="room-fixed-layer" style={{
                            width: roomDimensions.width,
                            height: roomDimensions.height,
                            transform: `translate(${panOffset.x}px, ${panOffset.y}px) scale(${scale})`, // <-- Combined transform
                            transformOrigin: 'top left',
                            boxShadow: '0 5px 25px rgba(0, 0, 0, 0.2)', // <-- Shadow moved here
                            backgroundColor: 'white', // <-- Background moved here
                            borderRadius: '8px' // <-- ADDED: Solves corner rendering artifact
                        }}>


                            {/* 1. RENDER GUIDES */}
                            {activeGuides.map((g, i) => (
                                <div
                                    key={i}
                                    className={`smart-guide ${g.type} guide-${g.variant}`}
                                    style={{
                                        // Full room span logic
                                        left: g.type === 'vertical' ? g.position : 0,
                                        top: g.type === 'horizontal' ? g.position : 0,
                                        width: g.type === 'vertical' ? '1px' : '100%',
                                        height: g.type === 'horizontal' ? '1px' : '100%',
                                    }}
                                />
                            ))}

                            {/* 2. RENDER TABLES */}
                            {tables.map((table, idx) => (
                                <div
                                    key={idx}
                                    className={`draggable-table ${selectedIdx === idx ? 'selected' : ''}`}
                                    style={{
                                        left: table.ui_x,
                                        top: table.ui_y,
                                        width: table.width,
                                        height: table.height,
                                        transform: `rotate(${table.rotation}deg)`,
                                        transition: dragStart ? 'none' : 'left 0.1s, top 0.1s'
                                    }}
                                    onMouseDown={(e) => handleMouseDown(e, idx, 'move')}
                                    onClick={(e) => e.stopPropagation()}
                                >
                                    {/* LIVE TOOLTIP: Place at the top level of the table wrapper */}
                                    {selectedIdx === idx && dragStart && (
                                        <div className="live-tooltip">
                                            {resizeMode
                                                ? `W: ${Math.round(table.width)} H: ${Math.round(table.height)}`
                                                : `X: ${Math.round(table.ui_x)} Y: ${Math.round(table.ui_y)}`}
                                        </div>
                                    )}

                                    <div className="drag-handle">{table.label}</div>
                                    <div className="table-content-preview"
                                        style={{
                                            display: 'grid',
                                            gridTemplateRows: `repeat(${table.grid_rows}, 1fr)`,
                                            gridTemplateColumns: `repeat(${table.grid_cols}, 1fr)`,
                                            backgroundColor: '#cbd5e0',
                                            gap: '1px',
                                            padding: '1px',
                                            border: '1px solid #cbd5e0'
                                        }}>
                                        {Array.from({ length: (table.grid_rows) * (table.grid_cols) }).map((_, i) => (
                                            <div key={i} style={{ backgroundColor: '#ffffff' }} />
                                        ))}
                                    </div>
                                    <div className="resize-handle"
                                        style={{
                                            position: 'absolute', bottom: 0, right: 0, width: '15px', height: '15px',
                                            cursor: 'nwse-resize', background: '#a0aec0', clipPath: 'polygon(100% 0, 0 100%, 100% 100%)'
                                        }}
                                        onMouseDown={(e) => handleMouseDown(e, idx, 'resize')}
                                    />
                                </div>
                            ))}
                        </div> {/* End room-fixed-layer */}

                    </div> {/* End room-canvas (Canvas must close BEFORE Panel) */}

                    <div className="properties-panel">
                        {selectedIdx !== null ? (
                            <>
                                <h4>Properties</h4>
                                <label>Label</label>
                                <input value={tables[selectedIdx].label} onChange={(e) => updateSelected('label', e.target.value)} />
                                <div className="row">
                                    <label>Grid</label>
                                    <input type="number" style={{ width: 50 }} value={tables[selectedIdx].grid_rows || 0} onChange={(e) => updateSelected('grid_rows', parseInt(e.target.value) || 0)} />
                                    x
                                    <input type="number" style={{ width: 50 }} value={tables[selectedIdx].grid_cols || 0} onChange={(e) => updateSelected('grid_cols', parseInt(e.target.value) || 0)} />
                                </div>
                                <div className="row">
                                    <label>IDs</label>
                                    <input type="number" style={{ width: 60 }} value={tables[selectedIdx].start} onChange={(e) => updateSelected('start', parseInt(e.target.value) || 0)} />
                                    -
                                    <input type="number" style={{ width: 60 }} value={tables[selectedIdx].end} onChange={(e) => updateSelected('end', parseInt(e.target.value) || 0)} />
                                </div>
                                <div style={{ marginTop: '20px', borderTop: '1px solid #cbd5e0', paddingTop: '10px', display: 'flex', justifyContent: 'space-between' }}>
                                    <button
                                        className="btn-secondary"
                                        onClick={duplicateSelected}
                                        style={{ width: 'auto', padding: '6px 12px', fontSize: '12px' }}
                                    >
                                        Duplicate
                                    </button>
                                    <button
                                        className="btn-danger"
                                        onClick={deleteSelected}
                                        style={{ width: 'auto', padding: '6px 12px', fontSize: '12px' }}
                                    >
                                        Delete
                                    </button>
                                </div>
                            </>
                        ) : <p className="hint-text">Select or add a table.<br />You will be able to choose the grid size and the range at which devices are placed.<br />Guides will appear when aligned.<br />Ctrl + C will duplicate a table.<br />Use arrow keys to nudge a table.</p>}
                    </div> {/* End properties-panel */}

                </div> {/* End editor-workspace */}
            </div> {/* End layout-editor-container */}
        </div > /* End modal-overlay */
    );
};