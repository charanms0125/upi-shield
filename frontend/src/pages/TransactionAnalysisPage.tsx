import React, { useEffect, useState } from 'react';
import { useLocation } from 'react-router-dom';
import { Activity, AlertCircle, Cpu, RefreshCw, Sliders } from 'lucide-react';
import { analysisApi, getApiErrorMessage } from '../services/api';
import { TransactionAnalysisResponse } from '../types';
import { RiskMeter } from '../components/RiskMeter';
import { ExplainabilityCard } from '../components/ExplainabilityCard';

export const TransactionAnalysisPage: React.FC<{ embedded?: boolean }> = ({ embedded }) => {
  const location = useLocation();
  const [amount, setAmount] = useState(45000);
  const [timeStr, setTimeStr] = useState('03:15');
  const [recipientUpi, setRecipientUpi] = useState('rajesh123@upi');
  const [transactionType, setTransactionType] = useState<'P2P' | 'P2M' | 'COLLECT' | 'QR'>('P2P');
  const [paymentDescription, setPaymentDescription] = useState('');
  const [isNewRecipient, setIsNewRecipient] = useState(true);
  const [locationStr, setLocationStr] = useState('Kolkata, IN');
  const [deviceChanged, setDeviceChanged] = useState(true);
  const [frequencyToday, setFrequencyToday] = useState(8);
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState('');
  const [result, setResult] = useState<TransactionAnalysisResponse | null>(null);

  const runAnalysis = async (params: any) => {
    setLoading(true);
    setError('');
    try {
      const res = await analysisApi.analyzeTransaction(params);
      setResult(res);
    } catch (err) {
      setError(getApiErrorMessage(err));
    } finally {
      setLoading(false);
    }
  };

  useEffect(() => {
    const p = (location.state as any)?.demoPayload;
    if (p?.amount) {
      setAmount(p.amount);
      setTimeStr(p.time_str || '03:15');
      setRecipientUpi(p.recipient_upi || 'rajesh123@upi');
      setIsNewRecipient(p.is_new_recipient ?? true);
      setLocationStr(p.location || 'Kolkata, IN');
      setDeviceChanged(p.device_changed ?? true);
      setFrequencyToday(p.transaction_frequency_today || 8);
      runAnalysis({
        amount: p.amount,
        time_str: p.time_str || '03:15',
        recipient_upi: p.recipient_upi || 'rajesh123@upi',
        transaction_type: 'P2P',
        is_new_recipient: p.is_new_recipient ?? true,
        location: p.location || 'Kolkata, IN',
        device_changed: p.device_changed ?? true,
        transaction_frequency_today: p.transaction_frequency_today || 8,
      });
    }
  }, [location.state]);

  const handleSubmit = (e: React.FormEvent) => {
    e.preventDefault();
    runAnalysis({
      amount: Number(amount),
      time_str: timeStr,
      recipient_upi: recipientUpi.trim(),
      transaction_type: transactionType,
      payment_description: paymentDescription.trim(),
      is_new_recipient: isNewRecipient,
      location: locationStr.trim() || 'Bengaluru, IN',
      device_changed: deviceChanged,
      transaction_frequency_today: Number(frequencyToday),
    });
  };

  return (
    <div className="space-y-6 animate-fade-in">
      {!embedded && (
        <div className="space-y-1.5">
          <div className="inline-flex items-center gap-1.5 text-xs font-mono uppercase text-sky-400 tracking-wider">
            <Activity className="w-3.5 h-3.5" />
            <span>Transaction Anomaly Engine</span>
          </div>
          <h1 className="text-2xl sm:text-3xl font-extrabold text-white tracking-tight">
            AI Transaction Risk Scoring
          </h1>
          <p className="text-xs sm:text-sm text-slate-400">
            Deterministically fuses a trained Isolation Forest model with behavioral & contextual rules. Zero random noise in inference.
          </p>
        </div>
      )}

      <div className="flex flex-wrap gap-2">
        <button
          type="button"
          onClick={() => {
            setAmount(45000);
            setTimeStr('03:15');
            setRecipientUpi('rajesh123@upi');
            setTransactionType('COLLECT');
            setPaymentDescription('Urgent KYC verification fee');
            setIsNewRecipient(true);
            setLocationStr('Kolkata, IN');
            setDeviceChanged(true);
            setFrequencyToday(8);
          }}
          className="cyber-button-danger py-2 px-3.5 text-xs"
        >
          Load High-Risk Preset
        </button>
        <button
          type="button"
          onClick={() => {
            setAmount(450);
            setTimeStr('14:30');
            setRecipientUpi('swiggy@icici');
            setTransactionType('P2M');
            setPaymentDescription('Lunch order');
            setIsNewRecipient(false);
            setLocationStr('Bengaluru, IN');
            setDeviceChanged(false);
            setFrequencyToday(2);
          }}
          className="cyber-button-secondary py-2 px-3.5 text-xs"
        >
          Load Normal Baseline Preset
        </button>
      </div>

      {error && (
        <div className="p-3.5 rounded-xl bg-red-950/35 border border-red-500/35 text-red-200 text-xs flex items-start gap-2" role="alert">
          <AlertCircle className="w-4 h-4 text-red-400 shrink-0 mt-0.5" />
          <span>{error}</span>
        </div>
      )}

      <div className="grid grid-cols-1 lg:grid-cols-12 gap-6">
        <div className="lg:col-span-7 space-y-5">
          <form onSubmit={handleSubmit} className="cyber-card p-5 sm:p-6 space-y-4">
            <div className="flex items-center gap-2 border-b border-[#1B3158] pb-3">
              <Sliders className="w-4 h-4 text-sky-400" />
              <h2 className="font-bold text-white text-sm">Transaction Parameters</h2>
            </div>

            <div>
              <div className="flex justify-between text-xs mb-1.5">
                <label htmlFor="txn-amount" className="text-slate-300 font-medium">Transaction Amount (INR)</label>
                <span className="font-mono font-bold text-sky-300">₹{Number(amount).toLocaleString('en-IN')}</span>
              </div>
              <input
                id="txn-amount"
                type="number"
                min={1}
                max={10000000}
                value={amount}
                onChange={(e) => setAmount(Number(e.target.value))}
                className="fintech-input font-mono"
              />
            </div>

            <div className="grid grid-cols-1 sm:grid-cols-2 gap-4">
              <div>
                <label htmlFor="txn-upi" className="fintech-label">Recipient UPI ID</label>
                <input id="txn-upi" type="text" required value={recipientUpi} onChange={(e) => setRecipientUpi(e.target.value)} className="fintech-input font-mono text-xs" />
              </div>
              <div>
                <label htmlFor="txn-type" className="fintech-label">Transaction Type</label>
                <select id="txn-type" value={transactionType} onChange={(e) => setTransactionType(e.target.value as any)} className="fintech-input">
                  <option value="P2P">P2P (Person to Person)</option>
                  <option value="P2M">P2M (Merchant)</option>
                  <option value="QR">QR Code Payment</option>
                  <option value="COLLECT">COLLECT Request</option>
                </select>
              </div>
              <div>
                <label htmlFor="txn-time" className="fintech-label">Time of Day</label>
                <input id="txn-time" type="time" value={timeStr} onChange={(e) => setTimeStr(e.target.value)} className="fintech-input font-mono" />
              </div>
              <div>
                <label htmlFor="txn-loc" className="fintech-label">Location (Optional Context)</label>
                <input id="txn-loc" type="text" value={locationStr} onChange={(e) => setLocationStr(e.target.value)} className="fintech-input" />
              </div>
            </div>

            <div className="grid grid-cols-1 sm:grid-cols-2 gap-4">
              <div>
                <label htmlFor="txn-freq" className="fintech-label">Transactions Today</label>
                <input id="txn-freq" type="number" min={0} max={500} value={frequencyToday} onChange={(e) => setFrequencyToday(Number(e.target.value))} className="fintech-input font-mono" />
              </div>
              <div>
                <label htmlFor="txn-desc" className="fintech-label">Payment Description (Optional)</label>
                <input id="txn-desc" type="text" value={paymentDescription} onChange={(e) => setPaymentDescription(e.target.value)} placeholder="e.g. Grocery, rent, refund..." className="fintech-input" />
              </div>
            </div>

            <div className="grid grid-cols-1 sm:grid-cols-2 gap-3">
              <label className="flex items-center gap-2.5 p-3 rounded-xl bg-[#091326] border border-[#1B3158] cursor-pointer text-xs">
                <input type="checkbox" checked={isNewRecipient} onChange={(e) => setIsNewRecipient(e.target.checked)} className="accent-sky-500" />
                <span>First-time beneficiary</span>
              </label>
              <label className="flex items-center gap-2.5 p-3 rounded-xl bg-[#091326] border border-[#1B3158] cursor-pointer text-xs">
                <input type="checkbox" checked={deviceChanged} onChange={(e) => setDeviceChanged(e.target.checked)} className="accent-sky-500" />
                <span>New / unfamiliar device</span>
              </label>
            </div>

            <button type="submit" disabled={loading} className="w-full cyber-button-primary py-3">
              {loading && <RefreshCw className="w-4 h-4 animate-spin" />}
              <span>{loading ? 'Scoring Transaction...' : 'Evaluate Fraud Risk'}</span>
            </button>
          </form>

          {result && (
            <ExplainabilityCard
              indicators={result.indicators}
              featureContributions={result.feature_contributions}
              recommendation={result.recommendation}
              category={result.category}
              scamType={transactionType}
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
              <h2 className="text-xs font-bold uppercase tracking-wider text-slate-400 text-center">Transaction Risk Verdict</h2>
              <RiskMeter score={result.risk_score} category={result.category} confidence={result.confidence} size="lg" />
              <div className="space-y-2.5 text-xs">
                <div className="flex items-center justify-between text-slate-400 font-semibold">
                  <span>Dimensional Deviation</span>
                  <span className="font-mono text-sky-400 inline-flex items-center gap-1">
                    <Cpu className="w-3.5 h-3.5" />
                    IF: {Math.round(result.isolation_forest_score * 100)}%
                  </span>
                </div>
                {[
                  ['Amount Deviation', result.amount_anomaly_pct, 'bg-sky-500'],
                  ['Time Anomaly', result.time_anomaly_pct, 'bg-amber-500'],
                  ['Recipient Novelty', result.recipient_novelty_pct, 'bg-orange-500'],
                  ['Location Shift', result.location_anomaly_pct, 'bg-blue-500'],
                  ['Device Change', result.device_anomaly_pct, 'bg-red-500'],
                ].map(([label, pct, color]) => (
                  <div key={String(label)} className="bg-[#091326] p-2.5 rounded-xl border border-[#1B3158]">
                    <div className="flex justify-between mb-1">
                      <span className="text-slate-300">{label}</span>
                      <span className="font-mono font-bold text-white">{pct}%</span>
                    </div>
                    <div className="w-full h-1.5 bg-[#112344] rounded-full overflow-hidden">
                      <div className={`h-full rounded-full ${color}`} style={{ width: `${pct}%` }} />
                    </div>
                  </div>
                ))}
              </div>
            </div>
          ) : (
            <div className="cyber-card p-10 text-center space-y-3 min-h-[300px] flex flex-col items-center justify-center">
              <Activity className="w-10 h-10 text-slate-600" />
              <h3 className="text-sm font-semibold text-slate-300">Ready to Evaluate</h3>
              <p className="text-xs text-slate-500 max-w-xs">
                Adjust parameters and click Evaluate Fraud Risk to run Isolation Forest scoring.
              </p>
            </div>
          )}
        </div>
      </div>
    </div>
  );
};
