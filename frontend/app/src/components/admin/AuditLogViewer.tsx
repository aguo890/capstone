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

export const AuditLogViewer: React.FC = () => {
    const [logs, setLogs] = useState<AuditLog[]>([]);
    const [loading, setLoading] = useState(true);

    useEffect(() => {
        const fetchLogs = async () => {
            try {
                // We use the generic data endpoint since we whitelisted 'audit_logs'
                const res = await axios.get('http://localhost:8000/api/admin/data/audit_logs');
                // Sort by ID descending (Newest Actions First)
                const sorted = res.data.sort((a: AuditLog, b: AuditLog) => b.id - a.id);
                setLogs(sorted);
            } catch (err) {
                console.error("Audit fetch error", err);
            } finally {
                setLoading(false);
            }
        };
        fetchLogs();
    }, []);

    const getActionColor = (type: string) => {
        if (type.includes('DELETE')) return '#e74c3c'; // Red
        if (type.includes('PROMOTE')) return '#f39c12'; // Orange
        if (type.includes('PURGE')) return '#c0392b'; // Dark Red
        if (type.includes('IMPORT')) return '#27ae60'; // Green
        return '#3498db'; // Blue default
    };

    if (loading) return <div style={{ padding: '2rem' }}>Loading Audit Trail...</div>;

    return (
        <div className="audit-log-container" style={{ padding: '1rem', background: 'white', borderRadius: '8px', boxShadow: '0 2px 5px rgba(0,0,0,0.1)' }}>
            <h2 className="admin-section-title" style={{ borderBottom: '2px solid #eee', paddingBottom: '10px', marginBottom: '20px' }}>
                System Audit Log
            </h2>
            <div className="table-wrapper">
                <table className="data-table" style={{ width: '100%', borderCollapse: 'collapse' }}>
                    <thead>
                        <tr style={{ background: '#f8f9fa', textAlign: 'left' }}>
                            <th style={{ padding: '12px' }}>Time</th>
                            <th style={{ padding: '12px' }}>Action</th>
                            <th style={{ padding: '12px' }}>Actor</th>
                            <th style={{ padding: '12px' }}>Target</th>
                            <th style={{ padding: '12px' }}>Details</th>
                        </tr>
                    </thead>
                    <tbody>
                        {logs.map(log => (
                            <tr key={log.id} style={{ borderBottom: '1px solid #eee' }}>
                                <td style={{ padding: '12px', whiteSpace: 'nowrap', color: '#666', fontSize: '0.9rem' }}>
                                    {new Date(log.created_at).toLocaleString()}
                                </td>
                                <td style={{ padding: '12px' }}>
                                    <span style={{
                                        background: getActionColor(log.action_type),
                                        color: 'white',
                                        padding: '4px 8px',
                                        borderRadius: '4px',
                                        fontSize: '0.8rem',
                                        fontWeight: 'bold'
                                    }}>
                                        {log.action_type}
                                    </span>
                                </td>
                                <td style={{ padding: '12px', fontWeight: '500' }}>{log.actor_gwid}</td>
                                <td style={{ padding: '12px', color: '#555' }}>{log.target_gwid || '-'}</td>
                                <td style={{ padding: '12px', color: '#444' }}>{log.details}</td>
                            </tr>
                        ))}
                        {logs.length === 0 && (
                            <tr><td colSpan={5} style={{ padding: '20px', textAlign: 'center', color: '#999' }}>No audit logs recorded yet.</td></tr>
                        )}
                    </tbody>
                </table>
            </div>
        </div>
    );
};