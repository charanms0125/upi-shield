import React, { useState } from 'react';
import { Activity, MessageSquareWarning, Search, Sparkles } from 'lucide-react';
import { AnalyzeMessagePage } from './AnalyzeMessagePage';
import { CheckUpiPage } from './CheckUpiPage';
import { TransactionAnalysisPage } from './TransactionAnalysisPage';

export const ScannerPage: React.FC = () => {
  const [tab, setTab] = useState<'transaction' | 'message' | 'upi'>('transaction');

  return (
    <div className="space-y-6 animate-fade-in">
      <div className="flex flex-col sm:flex-row sm:items-center justify-between gap-4">
        <div className="space-y-1">
          <div className="inline-flex items-center gap-1.5 text-xs font-mono text-sky-400 uppercase tracking-wider">
            <Sparkles className="w-3.5 h-3.5" />
            <span>Multi-Signal AI Fraud Scanner</span>
          </div>
          <h1 className="text-2xl sm:text-3xl font-extrabold text-white tracking-tight">
            AI Fraud Detection Workbench
          </h1>
          <p className="text-xs sm:text-sm text-slate-400">
            Analyze outgoing transactions, multilingual SMS/WhatsApp messages, or UPI IDs with explainable scoring.
          </p>
        </div>

        <div className="flex items-center gap-1 p-1 rounded-xl bg-[#091326] border border-[#1B3158] shrink-0" role="tablist" aria-label="Scanner mode">
          <button
            role="tab"
            aria-selected={tab === 'transaction'}
            type="button"
            onClick={() => setTab('transaction')}
            className={`px-3.5 py-2 rounded-lg text-xs font-semibold flex items-center gap-1.5 transition-all ${
              tab === 'transaction' ? 'bg-blue-600 text-white shadow' : 'text-slate-400 hover:text-white'
            }`}
          >
            <Activity className="w-3.5 h-3.5" />
            <span>Transaction</span>
          </button>
          <button
            role="tab"
            aria-selected={tab === 'message'}
            type="button"
            onClick={() => setTab('message')}
            className={`px-3.5 py-2 rounded-lg text-xs font-semibold flex items-center gap-1.5 transition-all ${
              tab === 'message' ? 'bg-blue-600 text-white shadow' : 'text-slate-400 hover:text-white'
            }`}
          >
            <MessageSquareWarning className="w-3.5 h-3.5" />
            <span>Message NLP</span>
          </button>
          <button
            role="tab"
            aria-selected={tab === 'upi'}
            type="button"
            onClick={() => setTab('upi')}
            className={`px-3.5 py-2 rounded-lg text-xs font-semibold flex items-center gap-1.5 transition-all ${
              tab === 'upi' ? 'bg-blue-600 text-white shadow' : 'text-slate-400 hover:text-white'
            }`}
          >
            <Search className="w-3.5 h-3.5" />
            <span>UPI ID</span>
          </button>
        </div>
      </div>

      <div>
        {tab === 'transaction' && <TransactionAnalysisPage embedded />}
        {tab === 'message' && <AnalyzeMessagePage embedded />}
        {tab === 'upi' && <CheckUpiPage embedded />}
      </div>
    </div>
  );
};
