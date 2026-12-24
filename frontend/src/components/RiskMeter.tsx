import React from 'react';
import { RiskCategory } from '../types';

interface RiskMeterProps {
  score: number;
  category?: RiskCategory;
  confidence?: number;
  size?: 'sm' | 'md' | 'lg';
  showLabel?: boolean;
}

export const RiskMeter: React.FC<RiskMeterProps> = ({
  score,
  category,
  confidence,
  size = 'md',
  showLabel = true,
}) => {
  // Application-defined illustrative thresholds: 0-29 LOW, 30-69 SUSPICIOUS, 70-100 HIGH
  let cat: 'LOW' | 'SUSPICIOUS' | 'HIGH' = 'LOW';
  if (category === 'HIGH' || category === 'CRITICAL') cat = 'HIGH';
  else if (category === 'SUSPICIOUS') cat = 'SUSPICIOUS';
  else if (!category) {
    if (score >= 70) cat = 'HIGH';
    else if (score >= 30) cat = 'SUSPICIOUS';
    else cat = 'LOW';
  }

  const config = {
    LOW: {
      color: '#10B981',
      bgGlow: 'rgba(16, 185, 129, 0.16)',
      badgeBg: 'bg-emerald-500/10 text-emerald-300 border-emerald-500/30',
      label: 'LOW RISK (0–29)',
    },
    SUSPICIOUS: {
      color: '#F59E0B',
      bgGlow: 'rgba(245, 158, 11, 0.18)',
      badgeBg: 'bg-amber-500/10 text-amber-300 border-amber-500/30',
      label: 'SUSPICIOUS (30–69)',
    },
    HIGH: {
      color: '#EF4444',
      bgGlow: 'rgba(239, 68, 68, 0.22)',
      badgeBg: 'bg-red-500/15 text-red-300 border-red-500/35',
      label: 'HIGH RISK (70–100)',
    },
  }[cat];

  const dimensions = {
    sm: { radius: 34, stroke: 6, sizePx: 84, text: 'text-xl', badge: 'text-[11px]' },
    md: { radius: 60, stroke: 9, sizePx: 148, text: 'text-3xl', badge: 'text-xs' },
    lg: { radius: 80, stroke: 11, sizePx: 196, text: 'text-4xl', badge: 'text-xs' },
  }[size];

  const circumference = 2 * Math.PI * dimensions.radius;
  const normalizedScore = Math.min(Math.max(score, 0), 100);
  const strokeDashoffset = circumference - (normalizedScore / 100) * circumference;

  return (
    <div className="flex flex-col items-center justify-center relative" aria-label={`Risk score ${Math.round(normalizedScore)} out of 100, ${cat}`}>
      <div
        className="relative flex items-center justify-center rounded-full"
        style={{
          width: dimensions.sizePx,
          height: dimensions.sizePx,
          boxShadow: `0 0 32px ${config.bgGlow}`,
        }}
      >
        <svg className="-rotate-90 w-full h-full" viewBox={`0 0 ${dimensions.sizePx} ${dimensions.sizePx}`}>
          <circle
            cx={dimensions.sizePx / 2}
            cy={dimensions.sizePx / 2}
            r={dimensions.radius}
            stroke="#132544"
            strokeWidth={dimensions.stroke}
            fill="transparent"
          />
          <circle
            cx={dimensions.sizePx / 2}
            cy={dimensions.sizePx / 2}
            r={dimensions.radius}
            stroke={config.color}
            strokeWidth={dimensions.stroke}
            strokeDasharray={circumference}
            strokeDashoffset={strokeDashoffset}
            strokeLinecap="round"
            fill="transparent"
            className="transition-all duration-700 ease-out"
          />
        </svg>

        <div className="absolute inset-0 flex flex-col items-center justify-center text-center">
          <div className={`font-mono font-bold tracking-tight text-white ${dimensions.text}`}>
            {Math.round(normalizedScore)}
          </div>
          <span className="text-[10px] uppercase tracking-wider text-slate-400 font-medium">/ 100</span>
        </div>
      </div>

      {showLabel && (
        <div className="mt-3 flex flex-col items-center gap-1">
          <span className={`inline-flex items-center px-3 py-1 rounded-full border font-semibold ${config.badgeBg} ${dimensions.badge}`}>
            {config.label}
          </span>
          {confidence !== undefined && (
            <span className="text-[11px] text-slate-400 font-mono">
              Confidence: {Math.round(confidence * 100)}%
            </span>
          )}
        </div>
      )}
    </div>
  );
};
