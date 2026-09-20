import React from 'react';
import { BarChart, Bar, XAxis, YAxis, Tooltip, ResponsiveContainer, Cell } from 'recharts';

interface AppUsageChartProps {
  appCounts: Record<string, number>;
}

export const AppUsageChart: React.FC<AppUsageChartProps> = ({ appCounts }) => {
  const data = Object.entries(appCounts).map(([name, count]) => ({
    name,
    count,
  }));

  const COLORS = ['#6366F1', '#3B82F6', '#8B5CF6', '#EC4899', '#10B981'];

  return (
    <div style={{ width: '100%', height: '220px' }}>
      <ResponsiveContainer width="100%" height="100%">
        <BarChart data={data} layout="vertical" margin={{ top: 10, right: 20, left: 40, bottom: 5 }}>
          <XAxis type="number" stroke="var(--text-muted)" fontSize={12} />
          <YAxis dataKey="name" type="category" stroke="var(--text-secondary)" fontSize={12} width={100} />
          <Tooltip
            contentStyle={{
              background: 'rgba(17, 24, 39, 0.95)',
              border: '1px solid rgba(255,255,255,0.1)',
              borderRadius: '8px',
              color: '#FFF',
            }}
          />
          <Bar dataKey="count" radius={[0, 6, 6, 0]}>
            {data.map((_, index) => (
              <Cell key={`cell-${index}`} fill={COLORS[index % COLORS.length]} />
            ))}
          </Bar>
        </BarChart>
      </ResponsiveContainer>
    </div>
  );
};
