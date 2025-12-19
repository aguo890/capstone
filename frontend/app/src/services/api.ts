import axios from 'axios';

const API_BASE_URL = 'http://localhost:8000/api';

export interface AuditLogParams {
    skip?: number;
    limit?: number;
    sort_by?: string;
    sort_dir?: 'asc' | 'desc';
    filter_by?: string;
    filter_query?: string;
    actor_gwid?: string;
    action_type?: string;
    start_date?: string;
    end_date?: string;
}

export interface AuditLogsResponse {
    success: boolean;
    data: AuditLog[];
    total: number;
    skip: number;
    limit: number;
}

export interface AuditLog {
    id: number;
    actor_gwid: string;
    target_gwid: string | null;
    action_type: string;
    details: string | null;
    created_at: string;
}

export const auditLogsService = {
    // Get audit logs with pagination and filtering
    getAuditLogs: async (params: AuditLogParams = {}): Promise<AuditLogsResponse> => {
        const response = await axios.get<AuditLogsResponse>(`${API_BASE_URL}/admin/audit-logs`, {
            params,
            headers: {
                'Authorization': `Bearer ${localStorage.getItem('token')}`,
                'Content-Type': 'application/json'
            }
        });
        return response.data;
    },

    // Get recent audit logs for dashboard
    getRecentAuditLogs: async (limit: number = 10): Promise<AuditLog[]> => {
        const response = await axios.get<AuditLogsResponse>(`${API_BASE_URL}/admin/audit-logs`, {
            params: { limit, sort_by: 'created_at', sort_dir: 'desc' },
            headers: {
                'Authorization': `Bearer ${localStorage.getItem('token')}`,
                'Content-Type': 'application/json'
            }
        });
        return response.data.data;
    }
};