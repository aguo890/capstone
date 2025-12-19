import React, { useState, useEffect, useMemo } from 'react';
import { ColumnDef } from '@tanstack/react-table';
import { DataTable } from '../common/DataTable'; // Our reusable component
import api from '../../api/axiosConfig';
import './DataExplorer.css'; // For styling

// Define the list of tables available in the explorer.
// This MUST match the ALLOWED_TABLES list in the backend `admin.py` router.
const AVAILABLE_TABLES = [
    "users",
    "sections",
    "enrollments",
    "audit_logs",
    "active_connections",
    "devices",
    "layout_tables",
    "shared_files",
];

// Helper function to format raw column names into human-readable headers.
const formatHeader = (key: string): string => {
    return key
        .replace(/_/g, ' ') // Replace underscores with spaces
        .replace(/([a-z])([A-Z])/g, '$1 $2') // Add space before capital letters
        .split(' ')
        .map(word => word.charAt(0).toUpperCase() + word.slice(1))
        .join(' ');
};

const DataExplorer: React.FC = () => {
    const [selectedTable, setSelectedTable] = useState<string>('');
    const [data, setData] = useState<any[]>([]);
    const [isLoading, setIsLoading] = useState<boolean>(false);
    const [error, setError] = useState<string | null>(null);
    const [globalFilter, setGlobalFilter] = useState(''); // State for the global search filter

    // Effect to fetch data when the selected table changes.
    useEffect(() => {
        if (!selectedTable) {
            setData([]); // Clear data if no table is selected
            return;
        }

        const fetchData = async () => {
            setIsLoading(true);
            setError(null);
            try {
                const response = await api.get(`/api/admin/data/${selectedTable}`);
                setData(response.data);
            } catch (err) {
                console.error(`Failed to fetch data for table: ${selectedTable}`, err);
                setError('Failed to load data. Please check the console for details.');
                setData([]); // Clear data on error
            } finally {
                setIsLoading(false);
            }
        };

        fetchData();
    }, [selectedTable]);

    // Dynamically generate columns based on the keys of the first data object.
    const columns = useMemo<ColumnDef<any>[]>(() => {
        if (data.length === 0) {
            return [];
        }

        const keys = Object.keys(data[0]);
        return keys.map(key => ({
            accessorKey: key,
            header: formatHeader(key),
            cell: info => {
                const value = info.getValue();
                if (value === null || typeof value === 'undefined') return 'N/A';
                if (typeof value === 'object') return JSON.stringify(value);
                return String(value);
            },
        }));
    }, [data]);

    return (
        <div className="data-explorer-container">
            {/* The new integrated header, matching the UserManagement style */}
            <div className="explorer-header">
                <div className="header-text">
                    <h1>Data Explorer</h1>
                    <p>Select a table to inspect its raw data (read-only).</p>
                </div>
                <div className="explorer-controls">
                    <select
                        id="table-select"
                        value={selectedTable}
                        onChange={(e) => setSelectedTable(e.target.value)}
                        aria-label="Select a table to view"
                    >
                        <option value="">-- Select Table --</option>
                        {AVAILABLE_TABLES.map(tableName => (
                            <option key={tableName} value={tableName}>
                                {formatHeader(tableName)}
                            </option>
                        ))}
                    </select>
                    {/* The search input is now integrated into the header */}
                    {data.length > 0 && (
                        <input
                            type="text"
                            value={globalFilter}
                            onChange={(e) => setGlobalFilter(e.target.value)}
                            placeholder="Search table..."
                            className="global-search-input"
                            aria-label="Search selected table"
                        />
                    )}
                </div>
            </div>

            {/* The content area for displaying data, loading, or error states */}
            <div className="explorer-content">
                {isLoading && (
                    <div className="feedback-message">Loading data...</div>
                )}
                {error && (
                    <div className="error-box">{error}</div>
                )}
                {!isLoading && !error && selectedTable && data.length > 0 && (
                    <DataTable columns={columns} data={data} globalFilter={globalFilter} />
                )}
                {!isLoading && !error && selectedTable && data.length === 0 && (
                    <div className="feedback-message">No records found in this table.</div>
                )}
                {!isLoading && !error && !selectedTable && (
                    <div className="feedback-message">Please select a table to begin.</div>
                )}
            </div>
        </div>
    );
};

export default DataExplorer;