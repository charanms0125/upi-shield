import React from 'react';
import { Activity, AlertCircle, CheckCircle2, Clock, Cpu, ShieldAlert } from 'lucide-react';
import { RiskCategory } from '../types';

interface ExplainabilityCardProps {
  indicators: string[];
  featureContributions: Record<string, number>;
  recommendation: string;
  category: RiskCategory;
  scamType?: string;
  explanation?: string;
  modelVersion?: string;
  analysisMode?: string;
  analyzedAt?: string;
}

export const ExplainabilityCard: React.FC<ExplainabilityCardProps> = ({
  indicators,
  featureContributions,
  recommendation,
  category,
  scamType,
  explanation,
  modelVersion,
  analysisMode,
  analyzedAt,
}) => {
  const isHigh = category === 'HIGH' || category === 'CRITICAL';
  const isSuspicious = category === 'SUSPICIOUS';

  return (
    <div className="cyber-card p-5 sm:p-6 space-y-5">
      <div className="flex flex-wrap items-center justify-between gap-2 border-b border-[#1B3158] pb-3.5">
        <div className="flex items-center gap-2">
          <Activity className="w-4 h-4 text-sky-400" />
          <h3 className="font-semibold text-white text-sm tracking-wide">
            Explainable Risk Breakdown
          </h3>
        </div>
        <div className="flex flex-wrap items-center gap-1.5">
          {scamType && (
            <span className="text-[11px] font-mono font-medium px-2.5 py-0.5 rounded-lg bg-[#112344] text-sky-300 border border-[#274375]">
              {scamType}
            </span>
          )}
          {analysisMode && (
            <span
              className={`text-[10px] font-mono px-2 py-0.5 rounded-lg border ${
                analysisMode === 'RULE_BASED_FALLBACK'
                  ? 'bg-amber-500/10 text-amber-300 border-amber-500/30'
                  : 'bg-blue-500/10 text-sky-300 border-sky-500/25'
              }`}
            >
              {analysisMode}
            </span>
          )}
        </div>
      </div>

      {explanation && (
        <p className="text-xs text-slate-300 leading-relaxed bg-[#091326] border border-[#1B3158] rounded-xl p-3.5">
          {explanation}
        </p>
      )}

      <div>
        <h4 className="text-[11px] font-semibold text-slate-400 uppercase tracking-wider mb-2.5">
          Detected Indicators
        </h4>
        <div className="grid grid-cols-1 sm:grid-cols-2 gap-2">
          {indicators.map((indicator, idx) => (
            <div
              key={idx}
              className={`flex items-start gap-2 p-3 rounded-xl text-xs leading-relaxed border ${
                isHigh
                  ? 'bg-red-950/25 border-red-500/30 text-red-200'
                  : isSuspicious
                  ? 'bg-amber-950/20 border-amber-500/25 text-amber-200'
                  : 'bg-[#091326] border-[#1B3158] text-slate-300'
              }`}
            >
              {isHigh || isSuspicious ? (
                <AlertCircle className={`w-4 h-4 shrink-0 mt-0.5 ${isHigh ? 'text-red-400' : 'text-amber-400'}`} />
              ) : (
                <CheckCircle2 className="w-4 h-4 text-emerald-400 shrink-0 mt-0.5" />
              )}
              <span>{indicator}</span>
            </div>
          ))}
        </div>
      </div>

      {Object.keys(featureContributions).length > 0 && (
        <div className="space-y-2.5">
          <h4 className="text-[11px] font-semibold text-slate-400 uppercase tracking-wider flex justify-between">
            <span>Signal Contribution Weights</span>
            <span className="font-mono text-slate-500">Illustrative Impact</span>
          </h4>
          <div className="space-y-2">
            {Object.entries(featureContributions).map(([feature, weight], idx) => {
              const absVal = Math.abs(weight);
              const barPct = Math.min(Math.round((absVal / 40) * 100), 100);
              const isPositive = weight > 0;
              return (
                <div key={idx} className="bg-[#091326] px-3 py-2 rounded-xl border border-[#1B3158]">
                  <div className="flex justify-between items-center text-xs mb-1.5">
                    <span className="text-slate-300">{feature}</span>
                    <span className={`font-mono font-semibold ${isPositive ? 'text-red-300' : 'text-emerald-300'}`}>
                      {isPositive ? `+${weight.toFixed(1)}` : weight.toFixed(1)}
                    </span>
                  </div>
                  <div className="w-full h-1.5 bg-[#112344] rounded-full overflow-hidden">
                    <div
                      className={`h-full rounded-full transition-all duration-500 ${
                        isPositive ? 'bg-gradient-to-r from-amber-500 to-red-500' : 'bg-emerald-500'
                      }`}
                      style={{ width: `${barPct}%` }}
                    />
                  </div>
                </div>
              );
            })}
          </div>
        </div>
      )}

      <div
        className={`p-4 rounded-xl border flex items-start gap-3 ${
          isHigh
            ? 'bg-red-500/10 border-red-500/30 text-red-100'
            : isSuspicious
            ? 'bg-amber-500/10 border-amber-500/30 text-amber-100'
            : 'bg-emerald-500/10 border-emerald-500/30 text-emerald-100'
        }`}
      >
        <ShieldAlert
          className={`w-5 h-5 shrink-0 mt-0.5 ${
            isHigh ? 'text-red-400' : isSuspicious ? 'text-amber-400' : 'text-emerald-400'
          }`}
        />
        <div className="space-y-1">
          <div className="text-xs font-bold uppercase tracking-wider">Recommended Action</div>
          <p className="text-xs leading-relaxed opacity-95">{recommendation}</p>
        </div>
      </div>

      {(modelVersion || analyzedAt) && (
        <div className="flex flex-wrap items-center justify-between gap-2 pt-2 border-t border-[#1B3158]/70 text-[11px] text-slate-400 font-mono">
          {modelVersion && (
            <span className="inline-flex items-center gap-1.5">
              <Cpu className="w-3.5 h-3.5 text-sky-400" />
              Model: {modelVersion}
            </span>
          )}
          {analyzedAt && (
            <span className="inline-flex items-center gap-1.5">
              <Clock className="w-3.5 h-3.5 text-slate-500" />
              {new Date(analyzedAt).toLocaleString()}
            </span>
          )}
        </div>
      )}
    </div>
  );
};
