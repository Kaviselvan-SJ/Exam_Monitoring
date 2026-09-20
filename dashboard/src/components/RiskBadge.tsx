import React from 'react';
import { RiskLevel } from '../types';

interface RiskBadgeProps {
  level: RiskLevel;
}

export const RiskBadge: React.FC<RiskBadgeProps> = ({ level }) => {
  const getBadgeClass = (l: RiskLevel) => {
    switch (l) {
      case 'LOW':
        return 'badge-low';
      case 'MEDIUM':
        return 'badge-medium';
      case 'HIGH':
        return 'badge-high';
      case 'REVIEW':
        return 'badge-review';
      default:
        return 'badge-low';
    }
  };

  const getLabel = (l: RiskLevel) => {
    switch (l) {
      case 'REVIEW':
        return 'Requires Review';
      case 'HIGH':
        return 'High Risk';
      case 'MEDIUM':
        return 'Moderate Risk';
      case 'LOW':
        return 'Normal';
      default:
        return l;
    }
  };

  return <span className={`badge ${getBadgeClass(level)}`}>{getLabel(level)}</span>;
};
