import React, { useEffect, useState } from 'react';
import { useLocation } from 'react-router-dom';
import { AlertCircle, AlertTriangle, Globe, MessageSquareWarning, RefreshCw, Sparkles } from 'lucide-react';
import { analysisApi, getApiErrorMessage } from '../services/api';
import { MessageAnalysisResponse } from '../types';
import { RiskMeter } from '../components/RiskMeter';
import { ExplainabilityCard } from '../components/ExplainabilityCard';

const PRESETS = [
  { lang: 'English', code: 'en', title: 'SBI KYC Phishing', text: 'Dear customer, your SBI account will be blocked today due to pending KYC. Update immediately at http://sbi-kyc-verification.top/update or pay Re.1 verification fee.' },
  { lang: 'Hindi', code: 'hi', title: 'SBI खाता ब्लॉक (हिंदी)', text: 'प्रिय ग्राहक, आपका SBI Yono खाता आज बंद कर दिया जाएगा क्योंकि आपकी KYC अधूरी है। तुरंत http://sbi-kyc-verification.top/update पर जाएं या sbi.helpline.nodal@ybl पर ₹10 भेजें।' },
  { lang: 'Kannada', code: 'kn', title: 'ವಿದ್ಯುತ್ ಬಿಲ್ ಎಚ್ಚರಿಕೆ (ಕನ್ನಡ)', text: 'ಆತ್ಮೀಯ ಗ್ರಾಹಕರೇ, ನಿಮ್ಮ ವಿದ್ಯುತ್ ಬಿಲ್ ಪಾವತಿಯಾಗದ ಕಾರಣ ಇಂದು ರಾತ್ರಿ 9:30 ಕ್ಕೆ ವಿದ್ಯುತ್ ಕಡಿತಗೊಳಿಸಲಾಗುತ್ತದೆ. ತಕ್ಷಣ electricity.bill.desk99@paytm ಗೆ ₹10 ಪಾವತಿಸಿ.' },
  { lang: 'Legitimate', code: 'en', title: 'Normal Credit Alert', text: 'Your SBI A/C ending 4821 is credited by INR 1,500.00 on 03-Sep-26 by UPI/P2A/Ref 6245108492. Never share OTP or UPI PIN.' },
];

export const AnalyzeMessagePage: React.FC<{ embedded?: boolean }> = ({ embedded }) => {
  const location = useLocation();
  const [message, setMessage] = useState('');
  const [languageHint, setLanguageHint] = useState<string | undefined>();
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState('');
  const [result, setResult] = useState<MessageAnalysisResponse | null>(null);

  const runAnalysis = async (text: string, hint?: string) => {
    if (!text.trim()) return;
    setLoading(true);
    setError('');
    try {
      const res = await analysisApi.analyzeMessage(text, hint);
      setResult(res);
    } catch (err) {
      setError(getApiErrorMessage(err));
    } finally {
      setLoading(false);
    }
  };

  useEffect(() => {
    const dp = (location.state as any)?.demoPayload;
    if (dp?.message) {
      setMessage(dp.message);
      setLanguageHint(dp.language_hint);
      runAnalysis(dp.message, dp.language_hint);
    }
  }, [location.state]);

  return (
    <div className="space-y-6 animate-fade-in">
      {!embedded && (
        <div className="space-y-1.5">
          <div className="inline-flex items-center gap-1.5 text-xs font-mono uppercase text-sky-400 tracking-wider">
            <MessageSquareWarning className="w-3.5 h-3.5" />
            <span>Multilingual NLP Scam Analyzer</span>
          </div>
          <h1 className="text-2xl sm:text-3xl font-extrabold text-white tracking-tight">
            SMS & Chat Social-Engineering Detector
          </h1>
          <p className="text-xs sm:text-sm text-slate-400">
            Detects scam patterns across English, Hindi, Kannada, Telugu, Tamil, and Marathi using TF-IDF + Logistic Regression fused with rule signals.
          </p>
        </div>
      )}

      <div className="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-4 gap-2.5">
        {PRESETS.map((p) => (
          <button
            key={p.title}
            type="button"
            onClick={() => {
              setMessage(p.text);
              setLanguageHint(p.code);
              runAnalysis(p.text, p.code);
            }}
            className="text-left p-3 rounded-xl bg-[#0D1B34] hover:bg-[#112344] border border-[#1B3158] hover:border-sky-400/40 text-xs transition-all"
          >
            <div className="flex items-center justify-between gap-2">
              <span className="font-semibold text-white truncate">{p.title}</span>
              <Globe className="w-3.5 h-3.5 text-sky-400 shrink-0" />
            </div>
            <div className="text-[11px] text-slate-400 mt-0.5">{p.lang}</div>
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
            <div className="flex items-center justify-between">
              <label htmlFor="msg-textarea" className="text-xs font-medium text-slate-300">Message to Analyze</label>
              {result && (
                <span className="text-[11px] font-mono text-sky-300 bg-[#112344] px-2.5 py-0.5 rounded-full border border-[#274375]">
                  {result.language_display}
                </span>
              )}
            </div>
            <textarea
              id="msg-textarea"
              rows={5}
              value={message}
              onChange={(e) => {
                setMessage(e.target.value);
                setLanguageHint(undefined);
              }}
              placeholder="Paste suspicious SMS, WhatsApp, or Telegram message..."
              className="fintech-input text-sm leading-relaxed"
            />
            <div className="flex items-center justify-between">
              <span className="text-[11px] font-mono text-slate-500">{message.length} chars</span>
              <button
                type="button"
                onClick={() => runAnalysis(message, languageHint)}
                disabled={loading || message.trim().length < 3}
                className="cyber-button-primary px-6"
              >
                {loading ? <RefreshCw className="w-4 h-4 animate-spin" /> : <Sparkles className="w-4 h-4" />}
                <span>{loading ? 'Analyzing...' : 'Analyze Message'}</span>
              </button>
            </div>
          </div>

          {result?.credential_warning && (
            <div className="p-3.5 rounded-xl bg-red-950/30 border border-red-500/35 text-xs text-red-200 flex items-start gap-2">
              <AlertTriangle className="w-4 h-4 text-red-400 shrink-0 mt-0.5" />
              <span>{result.credential_warning}</span>
            </div>
          )}

          {result && (
            <ExplainabilityCard
              indicators={result.indicators}
              featureContributions={result.feature_contributions}
              recommendation={result.recommendation}
              category={result.category}
              scamType={result.scam_type}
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
              <h2 className="text-xs font-bold uppercase tracking-wider text-slate-400 text-center">Message Risk Assessment</h2>
              <RiskMeter score={result.risk_score} category={result.category} confidence={result.confidence} size="lg" />
              <div className="bg-[#091326] p-4 rounded-xl border border-[#1B3158] space-y-2.5 text-xs">
                <div className="flex justify-between pb-2 border-b border-[#1B3158]">
                  <span className="text-slate-400">Classification</span>
                  <span className="font-mono font-bold text-white">{result.scam_type}</span>
                </div>
                <div className="flex justify-between pb-2 border-b border-[#1B3158]">
                  <span className="text-slate-400">Language</span>
                  <span className="text-sky-300 font-semibold">{result.language_display}</span>
                </div>
                <div className="flex justify-between">
                  <span className="text-slate-400">Safe to Proceed</span>
                  <span className={`font-mono font-bold ${result.safe_to_proceed ? 'text-emerald-300' : 'text-red-300'}`}>
                    {result.safe_to_proceed ? 'YES' : 'NO'}
                  </span>
                </div>
              </div>
            </div>
          ) : (
            <div className="cyber-card p-10 text-center space-y-3 min-h-[280px] flex flex-col items-center justify-center">
              <MessageSquareWarning className="w-10 h-10 text-slate-600" />
              <h3 className="text-sm font-semibold text-slate-300">Ready to Scan Message</h3>
              <p className="text-xs text-slate-500 max-w-xs">Select a multilingual sample or paste any suspicious message.</p>
            </div>
          )}
        </div>
      </div>
    </div>
  );
};
