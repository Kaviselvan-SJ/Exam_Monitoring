import React from 'react';
import {
  AreaChart,
  Area,
  XAxis,
  YAxis,
  CartesianGrid,
  Tooltip,
  ResponsiveContainer,
} from 'recharts';

export const TimelineChart: React.FC = () => {
  const data = [
    { minute: '09:00', ide: 12, browser: 0, clipboard: 0, file: 3 },
    { minute: '09:10', ide: 15, browser: 2, clipboard: 1, file: 5 },
    { minute: '09:20', ide: 8, browser: 12, clipboard: 4, file: 2 },
    { minute: '09:30', ide: 5, browser: 18, clipboard: 6, file: 1 },
    { minute: '09:40', ide: 10, browser: 14, clipboard: 5, file: 4 },
    { minute: '09:50', ide: 18, browser: 3, clipboard: 1, file: 8 },
    { minute: '10:00', ide: 22, browser: 0, clipboard: 0, file: 12 },
  ];

  return (
    <div style={{ width: '100%', height: '260px' }}>
      <ResponsiveContainer width="100%" height="100%">
        <AreaChart data={data} margin={{ top: 10, right: 30, left: 0, bottom: 0 }}>
          <defs>
            <linearGradient id="colorIde" x1="0" y1="0" x2="0" y2="1">
              <stop offset="5%" stopColor="#10B981" stopOpacity={0.8} />
              <stop offset="95%" stopColor="#10B981" stopOpacity={0} />
            </linearGradient>
            <linearGradient id="colorBrowser" x1="0" y1="0" x2="0" y2="1">
              <stop offset="5%" stopColor="#3B82F6" stopOpacity={0.8} />
              <stop offset="95%" stopColor="#3B82F6" stopOpacity={0} />
            </linearGradient>
            <linearGradient id="colorClipboard" x1="0" y1="0" x2="0" y2="1">
              <stop offset="5%" stopColor="#EF4444" stopOpacity={0.8} />
              <stop offset="95%" stopColor="#EF4444" stopOpacity={0} />
            </linearGradient>
          </defs>
          <XAxis dataKey="minute" stroke="var(--text-muted)" />
          <YAxis stroke="var(--text-muted)" />
          <CartesianGrid strokeDasharray="3 3" stroke="rgba(255,255,255,0.05)" />
          <Tooltip
            contentStyle={{
              background: 'rgba(17, 24, 39, 0.95)',
              border: '1px solid rgba(255,255,255,0.1)',
              borderRadius: '8px',
              color: '#FFF',
            }}
          />
          <Area type="monotone" dataKey="ide" stackId="1" stroke="#10B981" fillOpacity={1} fill="url(#colorIde)" name="IDE Activity" />
          <Area type="monotone" dataKey="browser" stackId="1" stroke="#3B82F6" fillOpacity={1} fill="url(#colorBrowser)" name="Browser Searches" />
          <Area type="monotone" dataKey="clipboard" stackId="1" stroke="#EF4444" fillOpacity={1} fill="url(#colorClipboard)" name="Clipboard Events" />
        </AreaChart>
      </ResponsiveContainer>
    </div>
  );
};
