import React, { useEffect, useState } from 'react';
import axios from 'axios';

interface AuditLog {
    id: number;
    actor_gwid: string;
    target_gwid: string | null;
    action_type: string;
    details: string | null;
    created_at: string;
}

interface AuditLogsResponse {
    success: boolean;
    data: AuditLog[];
    total: number;
    skip: number;
    limit: number;
}

// In your AuditLogViewer.tsx, update the getAuthToken function:
const getAuthToken = (): string | null => {
    const possibleKeys = [
        'token',
        'access_token',
        'jwt_token',
        'jwt',
        'auth_token'
    ];

    for (const key of possibleKeys) {
        const token = localStorage.getItem(key);
        if (token) {
            console.log(`Found token in key: ${key}`);
            return token;
        }
    }

    // Check sessionStorage too
    for (const key of possibleKeys) {
        const token = sessionStorage.getItem(key);
        if (token) {
            console.log(`Found token in sessionStorage key: ${key}`);
            return token;
        }
    }

    console.log('No token found in storage');
    return null;
};

export const AuditLogViewer: React.FC = () => {
    const [logs, setLogs] = useState<AuditLog[]>([]);
    const [loading, setLoading] = useState(true);
    const [error, setError] = useState<string | null>(null);
    const [totalCount, setTotalCount] = useState(0);
    const [currentPage, setCurrentPage] = useState(0);
    const [limit] = useState(100);

    const fetchLogs = async (skip: number = 0) => {
        try {
            setLoading(true);
            setError(null);

            const token = getAuthToken();
            console.log('Token for request:', token ? 'Present' : 'Missing');

            if (!token) {
                setError('Authentication required. Please log in.');
                setLoading(false);
                return;
            }

            console.log('Making request to audit logs endpoint...');

            // Use axios directly with full URL and proper headers
            const response = await axios.get<AuditLogsResponse>(
                'http://localhost:8000/api/admin/audit-logs',
                {
                    params: {
                        skip,
                        limit,
                        sort_by: 'created_at',
                        sort_dir: 'desc'
                    },
                    headers: {
                        'accept': 'application/json',
                        'Authorization': `Bearer ${token}`,
                        'Content-Type': 'application/json'
                    }
                }
            );

            console.log('Response received:', response.data);

            if (response.data.success) {
                setLogs(response.data.data);
                setTotalCount(response.data.total);
                setCurrentPage(Math.floor(skip / limit));
            } else {
                setError('Failed to fetch audit logs');
            }

        } catch (err: any) {
            console.error("Full error details:", err);
            console.error("Error response:", err.response?.data);
            console.error("Error status:", err.response?.status);

            if (err.response) {
                switch (err.response.status) {
                    case 401:
                        setError('Unauthorized: Please log in again.');
                        break;
                    case 403:
                        setError('Forbidden: You do not have admin privileges.');
                        break;
                    case 422:
                        setError(`Validation Error: ${JSON.stringify(err.response.data.detail || err.response.data)}`);
                        break;
                    case 404:
                        // Try fallback to generic endpoint
                        await tryFallbackEndpoint();
                        break;
                    default:
                        setError(`Error ${err.response.status}: ${err.response.data?.detail || 'Unknown error'}`);
                }
            } else if (err.request) {
                console.error("No response received:", err.request);
                setError('Network error: Could not connect to server. Check if backend is running.');
            } else {
                setError(`Request error: ${err.message}`);
            }
        } finally {
            setLoading(false);
        }
    };

    const tryFallbackEndpoint = async () => {
        try {
            const token = getAuthToken();
            console.log('Trying fallback endpoint...');

            const response = await axios.get(
                'http://localhost:8000/api/admin/data/audit_logs',
                {
                    headers: {
                        'accept': 'application/json',
                        'Authorization': `Bearer ${token}`,
                        'Content-Type': 'application/json'
                    }
                }
            );

            console.log('Fallback response received');
            const sorted = response.data.sort((a: AuditLog, b: AuditLog) => b.id - a.id);
            setLogs(sorted);
            setTotalCount(sorted.length);
            setError(null); // Clear error if fallback succeeds
        } catch (fallbackErr: any) {
            console.error("Fallback also failed", fallbackErr);
            setError(`Both endpoints failed: ${fallbackErr.message}`);
        }
    };

    useEffect(() => {
        fetchLogs(0);
    }, []);

    const getActionColor = (type: string) => {
        const upperType = type.toUpperCase();
        if (upperType.includes('DELETE')) return '#e74c3c';
        if (upperType.includes('PROMOTE')) return '#f39c12';
        if (upperType.includes('PURGE')) return '#c0392b';
        if (upperType.includes('IMPORT')) return '#27ae60';
        if (upperType.includes('LOGIN')) return '#3498db';
        if (upperType.includes('SYSTEM')) return '#9b59b6';
        if (upperType.includes('CREATE')) return '#2ecc71';
        if (upperType.includes('UPDATE')) return '#f1c40f';
        return '#95a5a6';
    };

    const handlePageChange = (newPage: number) => {
        const skip = newPage * limit;
        fetchLogs(skip);
    };

    const totalPages = Math.ceil(totalCount / limit);

    // Check if user is logged in
    const isLoggedIn = !!getAuthToken();

    if (!isLoggedIn) {
        return (
            <div style={{ padding: '2rem', textAlign: 'center' }}>
                <h3>Authentication Required</h3>
                <p>Please log in to view audit logs.</p>
                <button
                    onClick={() => window.location.href = '/login'}
                    style={{ padding: '10px 20px', background: '#3498db', color: 'white', border: 'none', borderRadius: '4px', cursor: 'pointer' }}
                >
                    Go to Login
                </button>
            </div>
        );
    }

    if (loading) {
        return (
            <div style={{ padding: '2rem', textAlign: 'center' }}>
                <div style={{ display: 'inline-block', padding: '20px' }}>
                    Loading Audit Trail...
                </div>
            </div>
        );
    }

    if (error) {
        return (
            <div style={{ padding: '2rem' }}>
                <div style={{ background: '#f8d7da', color: '#721c24', padding: '1rem', borderRadius: '4px', marginBottom: '1rem' }}>
                    <strong>Error:</strong> {error}
                </div>
                <button
                    onClick={() => fetchLogs(currentPage * limit)}
                    style={{ padding: '8px 16px', background: '#3498db', color: 'white', border: 'none', borderRadius: '4px', cursor: 'pointer' }}
                >
                    Retry Main Endpoint
                </button>
                <button
                    onClick={() => tryFallbackEndpoint()}
                    style={{ padding: '8px 16px', background: '#6c757d', color: 'white', border: 'none', borderRadius: '4px', cursor: 'pointer', marginLeft: '10px' }}
                >
                    Try Fallback Endpoint
                </button>
                <div style={{ marginTop: '1rem', fontSize: '0.9rem', color: '#666' }}>
                    <p>Debug info:</p>
                    <p>Token: {getAuthToken() ? 'Present ✓' : 'Missing ✗'}</p>
                    <p>Backend URL: http://localhost:8000</p>
                </div>
            </div>
        );
    }

    return (
        <div className="audit-log-container" style={{ padding: '1rem', background: 'white', borderRadius: '8px', boxShadow: '0 2px 5px rgba(0,0,0,0.1)' }}>
            <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center', marginBottom: '20px' }}>
                <h2 className="admin-section-title" style={{ borderBottom: '2px solid #eee', paddingBottom: '10px', margin: 0 }}>
                    System Audit Log
                </h2>
                <div style={{ display: 'flex', alignItems: 'center', gap: '10px' }}>
                    <span style={{ fontSize: '0.9rem', color: '#666' }}>
                        Total: {totalCount} logs
                    </span>
                    <button
                        onClick={() => fetchLogs(currentPage * limit)}
                        style={{ padding: '5px 10px', background: '#f8f9fa', border: '1px solid #ddd', borderRadius: '4px', cursor: 'pointer' }}
                    >
                        Refresh
                    </button>
                </div>
            </div>

            <div className="table-wrapper" style={{ overflowX: 'auto' }}>
                <table className="data-table" style={{ width: '100%', borderCollapse: 'collapse' }}>
                    <thead>
                        <tr style={{ background: '#f8f9fa', textAlign: 'left' }}>
                            <th style={{ padding: '12px' }}>ID</th>
                            <th style={{ padding: '12px' }}>Time</th>
                            <th style={{ padding: '12px' }}>Action</th>
                            <th style={{ padding: '12px' }}>Actor</th>
                            <th style={{ padding: '12px' }}>Target</th>
                            <th style={{ padding: '12px' }}>Details</th>
                        </tr>
                    </thead>
                    <tbody>
                        {logs.map(log => (
                            <tr key={log.id} style={{ borderBottom: '1px solid #eee', fontSize: '0.9rem' }}>
                                <td style={{ padding: '12px', color: '#999', fontFamily: 'monospace' }}>
                                    #{log.id}
                                </td>
                                <td style={{ padding: '12px', whiteSpace: 'nowrap', color: '#666' }}>
                                    {new Date(log.created_at).toLocaleString()}
                                </td>
                                <td style={{ padding: '12px' }}>
                                    <span style={{
                                        background: getActionColor(log.action_type),
                                        color: 'white',
                                        padding: '4px 8px',
                                        borderRadius: '4px',
                                        fontSize: '0.8rem',
                                        fontWeight: 'bold',
                                        display: 'inline-block'
                                    }}>
                                        {log.action_type}
                                    </span>
                                </td>
                                <td style={{ padding: '12px', fontWeight: '500', fontFamily: 'monospace' }}>
                                    {log.actor_gwid}
                                </td>
                                <td style={{ padding: '12px', color: '#555', fontFamily: 'monospace' }}>
                                    {log.target_gwid || '-'}
                                </td>
                                <td style={{ padding: '12px', color: '#444' }}>
                                    <div style={{ maxWidth: '300px', wordBreak: 'break-word', whiteSpace: 'normal' }}>
                                        {log.details || '-'}
                                    </div>
                                </td>
                            </tr>
                        ))}
                        {logs.length === 0 && (
                            <tr>
                                <td colSpan={6} style={{ padding: '40px', textAlign: 'center', color: '#999' }}>
                                    No audit logs recorded yet.
                                </td>
                            </tr>
                        )}
                    </tbody>
                </table>
            </div>

            {/* Pagination Controls */}
            {totalPages > 1 && (
                <div style={{ display: 'flex', justifyContent: 'center', alignItems: 'center', gap: '10px', marginTop: '20px', paddingTop: '20px', borderTop: '1px solid #eee' }}>
                    <button
                        onClick={() => handlePageChange(currentPage - 1)}
                        disabled={currentPage === 0}
                        style={{
                            padding: '8px 16px',
                            background: currentPage === 0 ? '#f5f5f5' : '#3498db',
                            color: currentPage === 0 ? '#999' : 'white',
                            border: 'none',
                            borderRadius: '4px',
                            cursor: currentPage === 0 ? 'not-allowed' : 'pointer'
                        }}
                    >
                        Previous
                    </button>

                    <span style={{ fontSize: '0.9rem', color: '#666' }}>
                        Page {currentPage + 1} of {totalPages}
                    </span>

                    <button
                        onClick={() => handlePageChange(currentPage + 1)}
                        disabled={currentPage >= totalPages - 1}
                        style={{
                            padding: '8px 16px',
                            background: currentPage >= totalPages - 1 ? '#f5f5f5' : '#3498db',
                            color: currentPage >= totalPages - 1 ? '#999' : 'white',
                            border: 'none',
                            borderRadius: '4px',
                            cursor: currentPage >= totalPages - 1 ? 'not-allowed' : 'pointer'
                        }}
                    >
                        Next
                    </button>
                </div>
            )}
        </div>
    );
};