import React from 'react';
import { PieChart, Pie, Cell, Tooltip, ResponsiveContainer, Legend } from 'recharts';

interface EventDistributionChartProps {
  clipboardCounts: { copy: number; paste: number; rapid: number };
  fileActivityCount: number;
  searchCount: number;
}

export const EventDistributionChart: React.FC<EventDistributionChartProps> = ({
  clipboardCounts,
  fileActivityCount,
  searchCount,
}) => {
  const data = [
    { name: 'Clipboard Copies', value: clipboardCounts.copy },
    { name: 'Clipboard Pastes', value: clipboardCounts.paste },
    { name: 'Rapid Copy-Pastes', value: clipboardCounts.rapid },
    { name: 'File Modifications', value: fileActivityCount },
    { name: 'Web Searches', value: searchCount },
  ].filter((d) => d.value > 0);

  const COLORS = ['#3B82F6', '#6366F1', '#EF4444', '#10B981', '#F59E0B'];

  return (
    <div style={{ width: '100%', height: '220px' }}>
      <ResponsiveContainer width="100%" height="100%">
        <PieChart>
          <Pie
            data={data}
            cx="50%"
            cy="50%"
            outerRadius={70}
            dataKey="value"
            label={({ name, percent }) => `${name} (${(percent * 100).toFixed(0)}%)`}
            labelLine={false}
          >
            {data.map((_, index) => (
              <Cell key={`cell-${index}`} fill={COLORS[index % COLORS.length]} />
            ))}
          </Pie>
          <Tooltip
            contentStyle={{
              background: 'rgba(17, 24, 39, 0.95)',
              border: '1px solid rgba(255,255,255,0.1)',
              borderRadius: '8px',
              color: '#FFF',
            }}
          />
        </PieChart>
      </ResponsiveContainer>
    </div>
  );
};
