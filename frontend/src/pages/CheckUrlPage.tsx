import React, { useState } from 'react';
import { AlertCircle, Link2, Lock, RefreshCw, ShieldCheck, Unlock } from 'lucide-react';
import { analysisApi, getApiErrorMessage } from '../services/api';
import { URLAnalysisResponse } from '../types';
import { RiskMeter } from '../components/RiskMeter';
import { ExplainabilityCard } from '../components/ExplainabilityCard';

const SAMPLE_URLS = [
  { url: 'http://sbi-kyc-verification.top/update', label: 'Brand Spoof (.top TLD)', badge: 'HIGH' },
  { url: 'https://bit.ly/free-cashback-kyc', label: 'Shortened URL', badge: 'SUSPICIOUS' },
  { url: 'https://onlinesbi.sbi@evil-login.xyz/verify', label: 'Userinfo @ Deception', badge: 'HIGH' },
  { url: 'http://192.168.1.105:8080/bank-help', label: 'IP-Literal Portal', badge: 'HIGH' },
  { url: 'https://onlinesbi.sbi', label: 'Official SBI Domain', badge: 'LOW' },
  { url: 'https://paytm.com', label: 'Official Paytm Domain', badge: 'LOW' },
];

export const CheckUrlPage: React.FC = () => {
  const [urlInput, setUrlInput] = useState('');
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState('');
  const [result, setResult] = useState<URLAnalysisResponse | null>(null);

  const runCheck = async (target: string) => {
    const clean = target.trim();
    if (!clean) return;
    setLoading(true);
    setError('');
    try {
      const res = await analysisApi.analyzeURL(clean);
      setResult(res);
    } catch (err) {
      setError(getApiErrorMessage(err));
    } finally {
      setLoading(false);
    }
  };

  return (
    <div className="space-y-6 animate-fade-in">
      <div className="space-y-1.5">
        <div className="inline-flex items-center gap-1.5 text-xs font-mono uppercase text-sky-400 tracking-wider">
          <Link2 className="w-3.5 h-3.5" />
          <span>URL Security Checker</span>
        </div>
        <h1 className="text-2xl sm:text-3xl font-extrabold text-white tracking-tight">
          Phishing & Lookalike URL Analyzer
        </h1>
        <p className="text-xs sm:text-sm text-slate-400 max-w-3xl">
          Inspects suspicious domains, typosquatting lookalikes, URL shorteners, punycode, HTTPS status, query parameters, and local threat watchlists.
        </p>
      </div>

      <div className="p-3 rounded-xl bg-blue-950/35 border border-sky-500/25 text-xs text-sky-200 flex items-center gap-2">
        <ShieldCheck className="w-4 h-4 text-sky-400 shrink-0" />
        <span>SSRF-Safe Static Inspection: Submitted URLs are never visited, fetched, or redirected by the server.</span>
      </div>

      <div className="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-3 gap-2.5">
        {SAMPLE_URLS.map((s) => (
          <button
            key={s.url}
            type="button"
            onClick={() => {
              setUrlInput(s.url);
              runCheck(s.url);
            }}
            className="text-left p-3 rounded-xl bg-[#0D1B34] hover:bg-[#112344] border border-[#1B3158] hover:border-sky-400/40 transition-all text-xs flex items-center justify-between gap-2"
          >
            <div className="min-w-0">
              <div className="font-mono font-semibold text-white truncate">{s.url}</div>
              <div className="text-[11px] text-slate-400">{s.label}</div>
            </div>
            <span className={`text-[10px] font-mono px-2 py-0.5 rounded shrink-0 ${
              s.badge === 'HIGH' ? 'bg-red-500/20 text-red-300' : s.badge === 'SUSPICIOUS' ? 'bg-amber-500/20 text-amber-300' : 'bg-emerald-500/20 text-emerald-300'
            }`}>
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
            <label htmlFor="url-input" className="fintech-label">URL or Domain to Analyze</label>
            <div className="flex flex-col sm:flex-row gap-2.5">
              <input
                id="url-input"
                type="text"
                value={urlInput}
                onChange={(e) => setUrlInput(e.target.value)}
                placeholder="e.g. http://sbi-kyc-update.top/verify"
                className="fintech-input flex-1 font-mono text-xs"
              />
              <button
                type="button"
                onClick={() => runCheck(urlInput)}
                disabled={loading || !urlInput.trim()}
                className="cyber-button-primary px-6 shrink-0"
              >
                {loading && <RefreshCw className="w-4 h-4 animate-spin" />}
                <span>Analyze URL</span>
              </button>
            </div>
          </div>

          {result && (
            <ExplainabilityCard
              indicators={result.warnings}
              featureContributions={result.feature_contributions}
              recommendation={result.recommendation}
              category={result.category}
              scamType={result.brand_impersonation ? `${result.brand_impersonation} IMPERSONATION` : undefined}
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
              <h2 className="text-xs font-bold uppercase tracking-wider text-slate-400 text-center">URL Threat Assessment</h2>
              <RiskMeter score={result.risk_score} category={result.category} confidence={result.confidence} size="lg" />
              <div className="bg-[#091326] p-4 rounded-xl border border-[#1B3158] space-y-2.5 text-xs">
                <div className="flex justify-between gap-2 pb-2 border-b border-[#1B3158]">
                  <span className="text-slate-400">Host</span>
                  <span className="font-mono text-white font-semibold truncate">{result.domain}</span>
                </div>
                <div className="flex justify-between pb-2 border-b border-[#1B3158]">
                  <span className="text-slate-400">Transport</span>
                  <span className={`inline-flex items-center gap-1 font-mono font-semibold ${result.is_https ? 'text-emerald-300' : 'text-red-300'}`}>
                    {result.is_https ? <Lock className="w-3.5 h-3.5" /> : <Unlock className="w-3.5 h-3.5" />}
                    {result.is_https ? 'HTTPS' : 'HTTP (Insecure)'}
                  </span>
                </div>
                <div className="flex justify-between pb-2 border-b border-[#1B3158]">
                  <span className="text-slate-400">URL Shortener</span>
                  <span className="font-mono text-white">{result.is_shortener ? 'YES' : 'NO'}</span>
                </div>
                <div className="flex justify-between pb-2 border-b border-[#1B3158]">
                  <span className="text-slate-400">Lookalike Signal</span>
                  <span className="font-mono text-white">{result.is_lookalike ? 'YES' : 'NO'}</span>
                </div>
                <div className="flex justify-between">
                  <span className="text-slate-400">Reputation Source</span>
                  <span className="font-mono text-sky-300 text-[11px]">{result.domain_reputation}</span>
                </div>
              </div>
            </div>
          ) : (
            <div className="cyber-card p-10 text-center space-y-3 min-h-[300px] flex flex-col items-center justify-center">
              <Link2 className="w-10 h-10 text-slate-600" />
              <h3 className="text-sm font-semibold text-slate-300">Ready to Inspect Link</h3>
              <p className="text-xs text-slate-500 max-w-xs">
                Paste a suspicious link to evaluate static phishing indicators safely.
              </p>
            </div>
          )}
        </div>
      </div>
    </div>
  );
};
