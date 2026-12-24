import React, { useState } from 'react';
import { useNavigate } from 'react-router-dom';
import { AlertCircle, ArrowRight, CheckCircle2, Lock, ShieldAlert, ShieldCheck, X } from 'lucide-react';
import confetti from 'canvas-confetti';
import { analysisApi, getApiErrorMessage } from '../services/api';
import { TransactionAnalysisResponse } from '../types';

interface SimulatedPaymentModalProps {
  isOpen: boolean;
  onClose: () => void;
  defaultRecipient?: string;
  defaultUpiId?: string;
  defaultAmount?: number;
}

export const SimulatedPaymentModal: React.FC<SimulatedPaymentModalProps> = ({
  isOpen,
  onClose,
  defaultRecipient = 'Rajesh Kumar',
  defaultUpiId = 'rajesh123@upi',
  defaultAmount = 25000,
}) => {
  const navigate = useNavigate();
  const [recipient, setRecipient] = useState(defaultRecipient);
  const [upiId, setUpiId] = useState(defaultUpiId);
  const [amount, setAmount] = useState(defaultAmount);
  const [step, setStep] = useState<'INPUT' | 'CHECKING' | 'WARNING' | 'SUCCESS' | 'CANCELLED' | 'ERROR'>('INPUT');
  const [analysis, setAnalysis] = useState<TransactionAnalysisResponse | null>(null);
  const [errorMsg, setErrorMsg] = useState('');

  if (!isOpen) return null;

  const resetAndClose = () => {
    setStep('INPUT');
    setErrorMsg('');
    onClose();
  };

  const handleInitiatePayment = async () => {
    setStep('CHECKING');
    setErrorMsg('');
    try {
      const res = await analysisApi.analyzeTransaction({
        amount: Number(amount),
        time_str: '03:15',
        hour: 3,
        recipient_upi: upiId,
        recipient_name: recipient,
        is_new_recipient: true,
        location: 'Kolkata, IN',
        device_id: 'Unknown_Device_X9',
        device_changed: true,
        transaction_frequency_today: 6,
        transaction_type: 'P2P',
      });
      setAnalysis(res);
      if (res.risk_score >= 30) {
        setStep('WARNING');
      } else {
        setStep('SUCCESS');
        confetti({ particleCount: 70, spread: 55, origin: { y: 0.6 } });
      }
    } catch (err) {
      setErrorMsg(getApiErrorMessage(err, 'Unable to run pre-payment risk check.'));
      setStep('ERROR');
    }
  };

  return (
    <div className="fixed inset-0 z-50 flex items-center justify-center p-4 bg-black/80 backdrop-blur-sm animate-fade-in">
      <div className="bg-[#0D1B34] border border-[#1B3158] rounded-2xl w-full max-w-md overflow-hidden shadow-2xl">
        <div className="bg-[#091326] border-b border-[#1B3158] p-4 flex items-center justify-between">
          <div className="flex items-center gap-2">
            <div className="w-7 h-7 rounded-lg bg-blue-600/20 flex items-center justify-center text-sky-400">
              <Lock className="w-3.5 h-3.5" />
            </div>
            <span className="font-semibold text-white text-sm">Pre-Payment Safety Interceptor</span>
          </div>
          <button type="button" onClick={resetAndClose} className="text-slate-400 hover:text-white p-1 rounded-lg" aria-label="Close modal">
            <X className="w-4 h-4" />
          </button>
        </div>

        <div className="bg-blue-950/60 border-b border-sky-500/20 px-4 py-1.5 text-[11px] text-sky-200 text-center">
          SIMULATED SANDBOX — No real payment or bank account is connected
        </div>

        <div className="p-6">
          {step === 'INPUT' && (
            <div className="space-y-4">
              <div>
                <label htmlFor="sim-recipient" className="fintech-label">Recipient Name</label>
                <input
                  id="sim-recipient"
                  type="text"
                  value={recipient}
                  onChange={(e) => setRecipient(e.target.value)}
                  className="fintech-input"
                />
              </div>
              <div>
                <label htmlFor="sim-upi" className="fintech-label">Recipient UPI ID</label>
                <input
                  id="sim-upi"
                  type="text"
                  value={upiId}
                  onChange={(e) => setUpiId(e.target.value)}
                  className="fintech-input font-mono"
                />
              </div>
              <div>
                <label htmlFor="sim-amt" className="fintech-label">Amount (INR)</label>
                <input
                  id="sim-amt"
                  type="number"
                  min={1}
                  value={amount}
                  onChange={(e) => setAmount(Number(e.target.value))}
                  className="fintech-input font-mono text-lg font-bold"
                />
              </div>
              <button type="button" onClick={handleInitiatePayment} className="w-full cyber-button-primary py-3">
                <span>Run Safety Check</span>
                <ArrowRight className="w-4 h-4" />
              </button>
            </div>
          )}

          {step === 'CHECKING' && (
            <div className="py-10 flex flex-col items-center gap-3 text-center">
              <div className="w-10 h-10 border-4 border-sky-500/20 border-t-sky-400 rounded-full animate-spin" />
              <p className="text-sm font-semibold text-white">Analyzing Transaction Risk...</p>
              <p className="text-xs text-slate-400">Running Isolation Forest & contextual rules on backend API.</p>
            </div>
          )}

          {step === 'ERROR' && (
            <div className="space-y-4 text-center py-4">
              <AlertCircle className="w-10 h-10 text-red-400 mx-auto" />
              <h4 className="font-bold text-white">Safety Check Unavailable</h4>
              <p className="text-xs text-red-200">{errorMsg}</p>
              <button type="button" onClick={() => setStep('INPUT')} className="cyber-button-secondary mx-auto">
                Try Again
              </button>
            </div>
          )}

          {step === 'WARNING' && analysis && (
            <div className="space-y-4 animate-fade-in">
              <div className="p-4 rounded-xl bg-red-950/35 border border-red-500/35 text-center space-y-1.5">
                <ShieldAlert className="w-8 h-8 text-red-400 mx-auto" />
                <h4 className="font-bold text-red-300 text-base">Payment Intercepted ({analysis.category})</h4>
                <p className="text-xs font-mono text-red-200">Risk Score: {analysis.risk_score} / 100</p>
              </div>
              <ul className="space-y-1.5 text-xs text-slate-200 bg-[#091326] p-3.5 rounded-xl border border-[#1B3158]">
                {analysis.indicators.slice(0, 4).map((ind, i) => (
                  <li key={i} className="flex items-start gap-2">
                    <span className="w-1.5 h-1.5 rounded-full bg-amber-400 mt-1.5 shrink-0" />
                    <span>{ind}</span>
                  </li>
                ))}
              </ul>
              <div className="space-y-2">
                <button type="button" onClick={() => setStep('CANCELLED')} className="w-full cyber-button-danger py-2.5">
                  Cancel Simulated Payment (Recommended)
                </button>
                <div className="grid grid-cols-2 gap-2">
                  <button
                    type="button"
                    onClick={() => {
                      resetAndClose();
                      navigate('/scanner');
                    }}
                    className="cyber-button-secondary py-2"
                  >
                    Open Full Scanner
                  </button>
                  <button type="button" onClick={() => setStep('SUCCESS')} className="cyber-button-secondary py-2 text-slate-300">
                    Continue Demo
                  </button>
                </div>
              </div>
            </div>
          )}

          {step === 'SUCCESS' && (
            <div className="py-6 text-center space-y-3">
              <CheckCircle2 className="w-12 h-12 text-emerald-400 mx-auto" />
              <h4 className="font-bold text-white text-base">Simulation Completed</h4>
              <p className="text-xs text-slate-400">
                Demo simulation for ₹{Number(amount).toLocaleString('en-IN')} to {recipient} (no real transfer occurred).
              </p>
              <button type="button" onClick={resetAndClose} className="cyber-button-primary px-6 mx-auto">
                Done
              </button>
            </div>
          )}

          {step === 'CANCELLED' && (
            <div className="py-6 text-center space-y-3">
              <ShieldCheck className="w-12 h-12 text-emerald-400 mx-auto" />
              <h4 className="font-bold text-emerald-300 text-base">Simulated Payment Cancelled</h4>
              <p className="text-xs text-slate-300">
                Good call — you stopped a simulated transfer showing elevated fraud risk.
              </p>
              <button type="button" onClick={resetAndClose} className="cyber-button-primary px-6 mx-auto">
                Close
              </button>
            </div>
          )}
        </div>
      </div>
    </div>
  );
};
