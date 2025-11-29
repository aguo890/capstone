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

interface SavedTemplate {
    name: string;
    layout: TableDraft[];
}

// Internal Interface for Smart Guides
interface GuideLine {
    type: 'vertical' | 'horizontal';
    position: number;
    variant: 'center' | 'edge' | 'symmetry' | 'gap';
    start?: number; // For gap lines (start coordinate)
    end?: number;   // For gap lines (end coordinate)
}

interface Props {
    currentLayout: any[];
    onSave: () => void;
    onCancel: () => void;
}

const SNAP_THRESHOLD = 10;
const LAB_CANONICAL_WIDTH = 2200;
const LAB_CANONICAL_HEIGHT = 1104;

const DEFAULT_TEMPLATES: SavedTemplate[] = [
    {
        name: "Example Template (Tompkins 405)",
        layout: [
            { id: 1, label: "Left", start: 1, end: 20, ui_x: 294, ui_y: 52, width: 554, height: 1000, rotation: 0, grid_rows: 10, grid_cols: 2 },
            { id: 2, label: "Right", start: 21, end: 40, ui_x: 1352, ui_y: 52, width: 554, height: 1000, rotation: 0, grid_rows: 10, grid_cols: 2 }
        ]
    }
];

export const LabLayoutEditor: React.FC<Props> = ({ currentLayout, onSave, onCancel }) => {
    const initialTables: TableDraft[] = Array.isArray(currentLayout)
        ? JSON.parse(JSON.stringify(currentLayout))
        : [];

    // REMOVED: roomDimensions state. We now use the constants directly.
    const [tables, setTables] = useState<TableDraft[]>(initialTables);
    const [selectedIdx, setSelectedIdx] = useState<number | null>(null);
    const [clipboard, setClipboard] = useState<TableDraft | null>(null); // New Clipboard State

    const [savedTemplates, setSavedTemplates] = useState<SavedTemplate[]>([]);
    const [templateName, setTemplateName] = useState("");
    const [showTemplateMenu, setShowTemplateMenu] = useState(false); // Custom Dropdown State

    useEffect(() => {
        const stored = localStorage.getItem('je_layout_templates');
        let localTemplates: SavedTemplate[] = [];

        if (stored) {
            try { localTemplates = JSON.parse(stored); } catch (e) { console.error(e); }
        }

        // Filter out any local templates that clash with default names to avoid duplicates in the UI
        const filteredLocal = localTemplates.filter(l => !DEFAULT_TEMPLATES.some(d => d.name === l.name));

        // Defaults always appear first
        setSavedTemplates([...DEFAULT_TEMPLATES, ...filteredLocal]);
    }, []);

    const saveTemplate = () => {
        if (!templateName.trim()) return;
        const newTemp: SavedTemplate = { name: templateName, layout: tables };
        // Upsert based on name
        const updated = [...savedTemplates.filter(t => t.name !== templateName), newTemp];
        setSavedTemplates(updated);
        localStorage.setItem('je_layout_templates', JSON.stringify(updated));
        setTemplateName(""); // Reset
        // Close menu to reset view
        setShowTemplateMenu(false);
    };

    const applyTemplateLayout = (target: SavedTemplate) => {
        if (window.confirm(`Overwrite current layout with "${target.name}"? Unsaved changes will be lost.`)) {
            const cleanLayout = target.layout.map(t => ({ ...t, id: undefined }));
            setTables(cleanLayout);
            setSelectedIdx(null);
            setShowTemplateMenu(false);
        }
    };
    // Close dropdown if clicking outside (optional basic handler)
    useEffect(() => {
        const clickCheck = (e: MouseEvent) => {
            if (showTemplateMenu) setShowTemplateMenu(false);
        };
        // Delay bind to avoid immediate close on open
        if (showTemplateMenu) window.addEventListener('click', clickCheck);
        return () => window.removeEventListener('click', clickCheck);
    }, [showTemplateMenu]);

    const loadTemplate = (e: React.ChangeEvent<HTMLSelectElement>) => {
        const targetName = e.target.value;
        if (!targetName) return;
        const target = savedTemplates.find(t => t.name === targetName);
        if (target) applyTemplateLayout(target);
    };

    const deleteTemplate = (name: string, e: React.MouseEvent) => {
        e.stopPropagation();
        if (window.confirm(`Permanently delete template "${name}"?`)) {
            const updated = savedTemplates.filter(t => t.name !== name);
            setSavedTemplates(updated);
            localStorage.setItem('je_layout_templates', JSON.stringify(updated));
        }
    };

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

        const observer = new ResizeObserver(entries => {
            for (let entry of entries) {
                const { width: parentW, height: parentH } = entry.contentRect;

                // STRATEGY: "Contain" the 2200x1104 map within the available space
                const widthScale = parentW / LAB_CANONICAL_WIDTH;
                const heightScale = parentH / LAB_CANONICAL_HEIGHT;

                // Use the smaller scale to ensure entire map is visible
                // (Matches LabOverview behavior exactly)
                const newScale = Math.min(widthScale, heightScale);

                setScale(newScale);
            }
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

            // ESCAPE: Deselect
            if (e.key === 'Escape') {
                setSelectedIdx(null);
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
                    if (!t) return prev;
                    const copy = [...prev];
                    const nudge = e.shiftKey ? 20 : 1;

                    let newX = t.ui_x;
                    let newY = t.ui_y;

                    if (e.key === "ArrowRight") newX = t.ui_x + nudge;
                    if (e.key === "ArrowLeft") newX = t.ui_x - nudge;
                    if (e.key === "ArrowDown") newY = t.ui_y + nudge;
                    if (e.key === "ArrowUp") newY = t.ui_y - nudge;

                    // Apply boundary constraints
                    newX = Math.max(0, Math.min(newX, LAB_CANONICAL_WIDTH - t.width));
                    newY = Math.max(0, Math.min(newY, LAB_CANONICAL_HEIGHT - t.height));

                    copy[selectedIdx] = { ...t, ui_x: newX, ui_y: newY };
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
        let bestSnap = currentPos;
        let guide: GuideLine | null = null;
        let minDiff = SNAP_THRESHOLD;

        // This array allows us to return multiple guides (axis + wings) for symmetry
        let symmetryGuides: GuideLine[] = [];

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
                if (cEdge.label === 'center') bestSnap = roomCenter - currentSize / 2;
                else if (cEdge.label === 'end') bestSnap = roomCenter - currentSize;
                else bestSnap = roomCenter;

                guide = {
                    type: axis === 'x' ? 'vertical' : 'horizontal',
                    position: roomCenter,
                    variant: 'edge'
                };
            }
        });

        // 2. Check Table Neighbors
        otherTables.forEach(other => {
            const otherPos = axis === 'x' ? other.ui_x : other.ui_y;
            const otherSize = axis === 'x' ? other.width : other.height;
            const otherEdges = [
                { val: otherPos, label: 'start' },
                { val: otherPos + otherSize / 2, label: 'center' },
                { val: otherPos + otherSize, label: 'end' }
            ];

            currentEdges.forEach(cEdge => {
                otherEdges.forEach(oEdge => {
                    const diff = Math.abs(cEdge.val - oEdge.val);
                    if (diff < minDiff) {
                        minDiff = diff;
                        if (cEdge.label === 'center') bestSnap = oEdge.val - currentSize / 2;
                        else if (cEdge.label === 'end') bestSnap = oEdge.val - currentSize;
                        else bestSnap = oEdge.val;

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

        // 3. Symmetry Check (Blue "Wings")
        // Checks if we are creating a balanced aisle relative to another table
        otherTables.forEach(other => {
            const otherPos = axis === 'x' ? other.ui_x : other.ui_y;
            const otherSize = axis === 'x' ? other.width : other.height;
            const otherCenter = otherPos + otherSize / 2;

            // Determine where the "Mirror" of the other table is
            const distFromCenter = otherCenter - roomCenter;
            const mirrorCenter = roomCenter - distFromCenter;

            // Target Position for CURRENT table to match symmetry
            const snapTarget = mirrorCenter - (currentSize / 2);

            const diff = Math.abs(currentPos - snapTarget);

            if (diff < minDiff) {
                minDiff = diff;
                bestSnap = snapTarget;

                // If symmetry snaps, it overrides single red guides
                guide = null;
                symmetryGuides = []; // Reset local

                // Guide A: The Blue Dashed Room Axis
                symmetryGuides.push({
                    type: axis === 'x' ? 'vertical' : 'horizontal',
                    position: roomCenter,
                    variant: 'symmetry',
                });

                // Guide B: Left Wing (Table -> Center)
                const startA = Math.min(otherCenter, roomCenter);
                const endA = Math.max(otherCenter, roomCenter);
                symmetryGuides.push({
                    type: axis === 'x' ? 'horizontal' : 'vertical', // Connectors are perpendicular
                    position: otherPos + otherSize / 2,
                    variant: 'gap',
                    start: startA,
                    end: endA
                });

                // Guide C: Right Wing (Current -> Center)
                const currentCenterCalculated = snapTarget + currentSize / 2;
                const startB = Math.min(currentCenterCalculated, roomCenter);
                const endB = Math.max(currentCenterCalculated, roomCenter);
                symmetryGuides.push({
                    type: axis === 'x' ? 'horizontal' : 'vertical',
                    position: (axis === 'x' ? dragStart?.elemY || 0 : dragStart?.elemX || 0) + (currentSize / 2),
                    variant: 'gap',
                    start: startB,
                    end: endB
                });
            }
        });

        // Return a list of guides (either the single red one, or the blue cluster)
        const finalGuides = guide ? [guide] : symmetryGuides;
        return { snappedVal: bestSnap, guides: finalGuides };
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
        // Tables stopPropagation, so if we get here, it's the background.
        // We strictly only Deselect. No Panning/Moving logic.
        setSelectedIdx(null);
    };
    const handleMouseMove = (e: React.MouseEvent) => {

        if (isPanning) {
            const dx = e.clientX - panStartRef.current.x;
            const dy = e.clientY - panStartRef.current.y;
            setPanOffset(prev => ({ x: prev.x + dx, y: prev.y + dy }));
            panStartRef.current = { x: e.clientX, y: e.clientY };
            return;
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
                const rawW = dragStart.elemW + dx;
                const rawH = dragStart.elemH + dy;
                let finalW = Math.max(40, rawW);
                let finalH = Math.max(40, rawH);

                others.forEach(o => {
                    if (Math.abs(o.width - finalW) < SNAP_THRESHOLD) finalW = o.width;
                    if (Math.abs(o.height - finalH) < SNAP_THRESHOLD) finalH = o.height;
                });

                // BOUNDARY CONSTRAINT: Prevent table from extending beyond room bounds
                const maxAllowedWidth = LAB_CANONICAL_WIDTH - t.ui_x;
                const maxAllowedHeight = LAB_CANONICAL_HEIGHT - t.ui_y;

                finalW = Math.min(finalW, maxAllowedWidth);
                finalH = Math.min(finalH, maxAllowedHeight);

                copy[selectedIdx] = { ...t, width: finalW, height: finalH };

            } else {
                // MOVE Logic
                const rawX = dragStart.elemX + dx;
                const rawY = dragStart.elemY + dy;

                const snapX = getSnappedPosition(rawX, t.width, others, 'x', LAB_CANONICAL_WIDTH);
                const snapY = getSnappedPosition(rawY, t.height, others, 'y', LAB_CANONICAL_HEIGHT);

                const container = canvasRef.current;
                if (!container) return copy;

                const minX = -panOffset.x / scale;
                const minY = -panOffset.y / scale;
                const maxX = ((container.clientWidth - panOffset.x) / scale) - t.width;
                const maxY = ((container.clientHeight - panOffset.y) / scale) - t.height;

                const safeX = Math.max(minX, Math.min(snapX.snappedVal, maxX));
                const safeY = Math.max(minY, Math.min(snapY.snappedVal, maxY));

                copy[selectedIdx] = { ...t, ui_x: safeX, ui_y: safeY };

                // FIX: Push spread arrays (supporting symmetry wings)
                newGuides.push(...snapX.guides);
                newGuides.push(...snapY.guides);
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
                {/* the reason why when i minize the display it doesnt change is because the height is already set at 85% for the layout editor container */}
                {/* at the same time, the properties panel doesnt adjust to match the map-fixed-layout, it will adjust to the layout-editor container */}
                <div className="editor-header">
                    <h3>Room Planner (Experimental)</h3>
                    <div style={{ display: 'flex', alignItems: 'center', gap: '10px' }}>

                        {/* CUSTOM RICH DROPDOWN */}
                        <div className="custom-dropdown-wrapper" onClick={(e) => e.stopPropagation()}>
                            <button
                                className={`template-select-trigger ${showTemplateMenu ? 'active' : ''}`}
                                onClick={() => setShowTemplateMenu(!showTemplateMenu)}
                            >
                                <span>{savedTemplates.length > 0 ? 'Load Template...' : 'No Templates Saved'}</span>
                                <span style={{ fontSize: '0.8rem' }}>▼</span>
                            </button>

                            {showTemplateMenu && (
                                <div className="custom-dropdown-menu">
                                    {savedTemplates.length === 0 ? (
                                        <div className="empty-msg">No templates saved yet.</div>
                                    ) : (
                                        savedTemplates.map((t, i) => (
                                            <div key={i} className="menu-item" onClick={() => applyTemplateLayout(t)}>
                                                <span className="label">{t.name}</span>
                                                <div
                                                    className="delete-icon"
                                                    onClick={(e) => deleteTemplate(t.name, e)}
                                                    title="Delete"
                                                >
                                                    &times;
                                                </div>
                                            </div>
                                        ))
                                    )}
                                </div>
                            )}
                        </div>

                        <div className="v-divider"></div>
                        <button className="btn-secondary" onClick={addTable}>+ Add Table</button>
                        <button className="btn-primary" onClick={handleSave}>Save</button>
                        <button className="btn-cancel" onClick={onCancel}>Close</button>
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
                            width: LAB_CANONICAL_WIDTH,
                            height: LAB_CANONICAL_HEIGHT,
                            transform: `translate(${panOffset.x}px, ${panOffset.y}px) scale(${scale})`, // <-- Combined transform
                            transformOrigin: 'top left',
                            boxShadow: '0 5px 25px rgba(0, 0, 0, 0.2)', // <-- Shadow moved here
                            backgroundColor: 'white', // <-- Background moved here
                            borderRadius: '8px' // <-- ADDED: Solves corner rendering artifact
                        }}>

                            {/* 1. RENDER GUIDES */}
                            {activeGuides.map((g, i) => {
                                const style: React.CSSProperties = {};

                                if (g.type === 'vertical') {
                                    style.left = g.position;
                                    style.width = '1px';
                                    if (g.start !== undefined && g.end !== undefined) {
                                        // Finite line (Blue Gap)
                                        style.top = g.start;
                                        style.height = g.end - g.start;
                                    } else {
                                        // Infinite line (Room Axis)
                                        style.top = 0;
                                        style.height = '100%';
                                    }
                                } else {
                                    style.top = g.position;
                                    style.height = '1px';
                                    if (g.start !== undefined && g.end !== undefined) {
                                        // Finite line
                                        style.left = g.start;
                                        style.width = g.end - g.start;
                                    } else {
                                        // Infinite line
                                        style.left = 0;
                                        style.width = '100%';
                                    }
                                }

                                return (
                                    <div
                                        key={i}
                                        className={`smart-guide ${g.type} guide-${g.variant}`}
                                        style={style}
                                    />
                                );
                            })}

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
                        ) : (
                            <div className="global-properties">
                                <h4>Template Manager</h4>

                                {/* SAVED TEMPLATES LIST */}
                                <div className="template-list-container">
                                    {/* <label>Your Templates</label> */}
                                    {/* {savedTemplates.length === 0 ? (
                                        <div className="empty-template-state">No saved templates</div>
                                    ) : (
                                        <div className="saved-template-list">
                                            {savedTemplates.map((t, i) => (
                                                <div key={i} className="saved-template-item" onClick={() => applyTemplateLayout(t)}>
                                                    <span className="template-name">{t.name}</span>
                                                    <button
                                                        className="btn-delete-template"
                                                        onClick={(e) => deleteTemplate(t.name, e)}
                                                        title="Delete Template"
                                                    >
                                                        &times;
                                                    </button>
                                                </div>
                                            ))}
                                        </div>
                                    )} */}
                                </div>

                                {/* <div className="divider-line"></div> */}

                                <label>Save New Template</label>
                                <div className="row">
                                    <input
                                        placeholder="e.g. Exam Mode"
                                        value={templateName}
                                        onChange={(e) => setTemplateName(e.target.value)}
                                        onKeyDown={(e) => e.key === 'Enter' && saveTemplate()}
                                    />
                                </div>
                                <button className="btn-secondary" style={{ marginTop: '10px', width: '100%' }} onClick={saveTemplate}>
                                    Save Layout
                                </button>

                                <div style={{ marginTop: 'auto', paddingTop: '20px' }}>
                                    <p className="hint-text">
                                        Select a table to edit its grid.<br />
                                        Use <b>Ctrl+C / V</b> to Copy/Paste.<br />
                                        Use <b>Arrow Keys</b> to nudge.<br />
                                        <br />
                                        Guides will appear automatically.
                                    </p>
                                </div>
                            </div>
                        )}
                    </div> {/* End properties-panel */}

                </div> {/* End editor-workspace */}
            </div> {/* End layout-editor-container */}
        </div > /* End modal-overlay */
    );
};