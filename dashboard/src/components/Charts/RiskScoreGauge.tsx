import React from 'react';
import { PieChart, Pie, Cell, ResponsiveContainer } from 'recharts';

interface RiskScoreGaugeProps {
  score: number;
}

export const RiskScoreGauge: React.FC<RiskScoreGaugeProps> = ({ score }) => {
  const percentage = Math.round(score * 100);

  const getGaugeColor = (val: number) => {
    if (val >= 0.85) return '#A855F7';
    if (val >= 0.65) return '#EF4444';
    if (val >= 0.4) return '#F59E0B';
    return '#10B981';
  };

  const color = getGaugeColor(score);

  const data = [
    { name: 'Score', value: percentage },
    { name: 'Remaining', value: 100 - percentage },
  ];

  return (
    <div style={{ position: 'relative', width: '100%', height: '180px' }}>
      <ResponsiveContainer width="100%" height="100%">
        <PieChart>
          <Pie
            data={data}
            cx="50%"
            cy="75%"
            startAngle={180}
            endAngle={0}
            innerRadius={60}
            outerRadius={85}
            paddingAngle={0}
            dataKey="value"
          >
            <Cell key="score" fill={color} />
            <Cell key="remaining" fill="rgba(255, 255, 255, 0.08)" />
          </Pie>
        </PieChart>
      </ResponsiveContainer>

      <div
        style={{
          position: 'absolute',
          top: '55%',
          left: '50%',
          transform: 'translate(-50%, -50%)',
          textAlign: 'center',
        }}
      >
        <p style={{ fontSize: '2.2rem', fontWeight: 900, color: color, lineHeight: 1 }}>
          {score.toFixed(2)}
        </p>
        <p style={{ fontSize: '0.75rem', color: 'var(--text-muted)', fontWeight: 600, marginTop: '4px' }}>
          RISK INDEX
        </p>
      </div>
    </div>
  );
};
