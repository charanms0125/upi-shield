import React, { useState } from 'react';
import { AlertCircle, Network, RefreshCw, Search, Users } from 'lucide-react';
import { analysisApi, getApiErrorMessage } from '../services/api';
import { UPIAnalysisResponse } from '../types';
import { RiskMeter } from '../components/RiskMeter';
import { ExplainabilityCard } from '../components/ExplainabilityCard';

const SAMPLE_UPIS = [
  { upi: 'sbi.helpline.nodal@ybl', label: 'Fake Nodal Desk', badge: 'HIGH' },
  { upi: 'refund.desk.officer@okaxis', label: 'Refund Impersonator', badge: 'HIGH' },
  { upi: 'electricity.bill.desk99@paytm', label: 'Utility Threat', badge: 'HIGH' },
  { upi: 'swiggy@icici', label: 'Sample Merchant', badge: 'LOW' },
];

export const CheckUpiPage: React.FC<{ embedded?: boolean }> = ({ embedded }) => {
  const [upiInput, setUpiInput] = useState('');
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState('');
  const [result, setResult] = useState<UPIAnalysisResponse | null>(null);

  const runCheck = async (val: string) => {
    if (!val.trim()) return;
    setLoading(true);
    setError('');
    try {
      const res = await analysisApi.analyzeUPI(val.trim());
      setResult(res);
    } catch (err) {
      setError(getApiErrorMessage(err));
    } finally {
      setLoading(false);
    }
  };

  return (
    <div className="space-y-6 animate-fade-in">
      {!embedded && (
        <div className="space-y-1.5">
          <div className="inline-flex items-center gap-1.5 text-xs font-mono uppercase text-sky-400 tracking-wider">
            <Search className="w-3.5 h-3.5" />
            <span>UPI ID Risk Analyzer</span>
          </div>
          <h1 className="text-2xl sm:text-3xl font-extrabold text-white tracking-tight">
            Virtual Payment Address (VPA) Check
          </h1>
          <p className="text-xs sm:text-sm text-slate-400">
            Validates VPA format, checks PSP handles, detects impersonation keywords, and queries local watchlist and user report records.
          </p>
        </div>
      )}

      <div className="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-4 gap-2.5">
        {SAMPLE_UPIS.map((s) => (
          <button
            key={s.upi}
            type="button"
            onClick={() => {
              setUpiInput(s.upi);
              runCheck(s.upi);
            }}
            className="text-left p-3 rounded-xl bg-[#0D1B34] hover:bg-[#112344] border border-[#1B3158] hover:border-sky-400/40 text-xs flex items-center justify-between gap-2"
          >
            <div className="min-w-0">
              <div className="font-mono font-semibold text-white truncate">{s.upi}</div>
              <div className="text-[11px] text-slate-400">{s.label}</div>
            </div>
            <span className={`text-[10px] font-mono px-2 py-0.5 rounded shrink-0 ${s.badge === 'HIGH' ? 'bg-red-500/20 text-red-300' : 'bg-emerald-500/20 text-emerald-300'}`}>
              {s.badge}
            </span>
          </button>
        ))}
      </div>

      {error && (
        <div className="p-3.5 rounded-xl bg-red-950/35 border border-red-500/35 text-red-200 text-xs flex items-start gap-2" role="alert">
          <AlertCircle className="w-4 h-4 text-red-400 shrink-0 mt-0.5" />
          <span>{error}</span>
        </div>
      )}

      <div className="grid grid-cols-1 lg:grid-cols-12 gap-6">
        <div className="lg:col-span-7 space-y-5">
          <div className="cyber-card p-5 sm:p-6 space-y-4">
            <label htmlFor="upi-input" className="fintech-label">UPI ID (VPA)</label>
            <div className="flex flex-col sm:flex-row gap-2.5">
              <input
                id="upi-input"
                type="text"
                value={upiInput}
                onChange={(e) => setUpiInput(e.target.value)}
                placeholder="e.g. merchant@okhdfcbank"
                className="fintech-input flex-1 font-mono"
              />
              <button type="button" onClick={() => runCheck(upiInput)} disabled={loading || !upiInput.trim()} className="cyber-button-primary px-6 shrink-0">
                {loading && <RefreshCw className="w-4 h-4 animate-spin" />}
                <span>Check VPA</span>
              </button>
            </div>
          </div>

          {result && (
            <ExplainabilityCard
              indicators={result.suspicious_patterns}
              featureContributions={result.feature_contributions}
              recommendation={result.recommendation}
              category={result.category}
              scamType={result.status}
              explanation={result.explanation}
              modelVersion={result.model_version}
              analysisMode={result.analysis_mode}
              analyzedAt={result.analyzed_at}
            />
          )}
        </div>

        <div className="lg:col-span-5">
          {result ? (
            <div className="cyber-card p-6 space-y-5 sticky top-24">
              <h2 className="text-xs font-bold uppercase tracking-wider text-slate-400 text-center">VPA Risk Profile</h2>
              <RiskMeter score={result.risk_score} category={result.category} size="lg" />
              <div className="grid grid-cols-2 gap-3 text-xs">
                <div className="bg-[#091326] p-3.5 rounded-xl border border-[#1B3158]">
                  <span className="text-slate-400 flex items-center gap-1.5"><Users className="w-3.5 h-3.5" /> Reports</span>
                  <div className="text-xl font-mono font-bold text-white mt-1">{result.report_count}</div>
                </div>
                <div className="bg-[#091326] p-3.5 rounded-xl border border-[#1B3158]">
                  <span className="text-slate-400 flex items-center gap-1.5"><Network className="w-3.5 h-3.5" /> Graph Links</span>
                  <div className="text-xl font-mono font-bold text-white mt-1">{result.connected_entities_count}</div>
                </div>
              </div>
            </div>
          ) : (
            <div className="cyber-card p-10 text-center space-y-3 min-h-[280px] flex flex-col items-center justify-center">
              <Search className="w-10 h-10 text-slate-600" />
              <h3 className="text-sm font-semibold text-slate-300">Ready to Check UPI ID</h3>
              <p className="text-xs text-slate-500 max-w-xs">Enter a VPA to evaluate format, keywords, and local intelligence records.</p>
            </div>
          )}
        </div>
      </div>
    </div>
  );
};
