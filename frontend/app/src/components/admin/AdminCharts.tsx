import React from 'react';
import { PieChart, Pie, Cell, Tooltip, Legend, ResponsiveContainer, BarChart, Bar, XAxis, YAxis, CartesianGrid } from 'recharts';
import { SystemHealthStats } from '../../types';

interface AdminChartsProps {
    stats: SystemHealthStats | null;
}

export const AdminCharts: React.FC<AdminChartsProps> = ({ stats }) => {
    if (!stats) return null;

    // Prepare Data for User Roles Pie Chart
    const roleData = [
        { name: 'Students', value: stats.count_students },
        { name: 'Instructors', value: stats.count_instructors },
        { name: 'TAs', value: stats.count_tas },
        { name: 'Admins', value: stats.count_admins },
    ];

    const COLORS = ['#0088FE', '#00C49F', '#FFBB28', '#FF8042'];

    // Prepare Data for Activity Bar Chart
    const activityData = [
        { name: 'Total Users', count: stats.count_students + stats.count_instructors + stats.count_tas + stats.count_admins },
        { name: 'Active Sessions', count: stats.online_sessions },
        { name: 'Active Classes', count: stats.active_sections },
    ];

    return (
        <div style={{ display: 'grid', gridTemplateColumns: '1fr 1fr', gap: '20px', marginBottom: '20px' }}>

            {/* Chart 1: User Demographics */}
            <div className="stat-card" style={{ height: '300px', display: 'flex', flexDirection: 'column' }}>
                <h3 style={{ textAlign: 'center', margin: '0 0 10px 0', fontSize: '1.1rem', color: '#555' }}>User Distribution</h3>
                <ResponsiveContainer width="100%" height="100%">
                    <PieChart>
                        <Pie
                            data={roleData}
                            cx="50%"
                            cy="50%"
                            innerRadius={60}
                            outerRadius={80}
                            fill="#8884d8"
                            paddingAngle={5}
                            dataKey="value"
                        >
                            {roleData.map((entry, index) => (
                                <Cell key={`cell-${index}`} fill={COLORS[index % COLORS.length]} />
                            ))}
                        </Pie>
                        <Tooltip />
                        <Legend verticalAlign="bottom" height={36} />
                    </PieChart>
                </ResponsiveContainer>
            </div>

            {/* Chart 2: System Load */}
            <div className="stat-card" style={{ height: '300px', display: 'flex', flexDirection: 'column' }}>
                <h3 style={{ textAlign: 'center', margin: '0 0 10px 0', fontSize: '1.1rem', color: '#555' }}>System Load</h3>
                <ResponsiveContainer width="100%" height="100%">
                    <BarChart data={activityData}>
                        <CartesianGrid strokeDasharray="3 3" vertical={false} />
                        <XAxis dataKey="name" tick={{ fontSize: 12 }} />
                        <YAxis allowDecimals={false} />
                        <Tooltip cursor={{ fill: 'transparent' }} />
                        <Bar dataKey="count" fill="#8884d8" radius={[4, 4, 0, 0]} barSize={50}>
                            {
                                activityData.map((entry, index) => (
                                    <Cell key={`cell-${index}`} fill={index === 1 ? '#4caf50' : '#8884d8'} />
                                ))
                            }
                        </Bar>
                    </BarChart>
                </ResponsiveContainer>
            </div>
        </div>
    );
};