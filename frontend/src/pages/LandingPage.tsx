import React, { useState } from 'react';
import { Link } from 'react-router-dom';
import {
  AlertCircle,
  ArrowRight,
  Bot,
  Eye,
  Image as ImageIcon,
  Lock,
  Network,
  PhoneCall,
  QrCode,
  Shield,
  ShieldCheck,
  Sparkles,
  Zap,
} from 'lucide-react';
import { analysisApi, getApiErrorMessage } from '../services/api';
import { RiskMeter } from '../components/RiskMeter';

export const LandingPage: React.FC = () => {
  const [quickInput, setQuickInput] = useState('');
  const [quickLoading, setQuickLoading] = useState(false);
  const [quickResult, setQuickResult] = useState<any>(null);
  const [quickError, setQuickError] = useState('');

  const handleQuickScan = async (e: React.FormEvent) => {
    e.preventDefault();
    const val = quickInput.trim();
    if (!val) return;
    setQuickLoading(true);
    setQuickError('');
    setQuickResult(null);
    try {
      if (val.toLowerCase().startsWith('upi://pay')) {
        const res = await analysisApi.analyzeQR(val);
        setQuickResult({ type: 'QR', ...res });
      } else if (val.includes('@') && !val.includes('http') && !val.includes(' ')) {
        const res = await analysisApi.analyzeUPI(val);
        setQuickResult({ type: 'UPI', ...res });
      } else if (/^(https?:\/\/)?[a-z0-9-]+\.[a-z]{2,}(\/|\?|$)/i.test(val) && !val.includes(' ')) {
        const res = await analysisApi.analyzeURL(val);
        setQuickResult({ type: 'URL', ...res });
      } else {
        const res = await analysisApi.analyzeMessage(val);
        setQuickResult({ type: 'MESSAGE', ...res });
      }
    } catch (err) {
      setQuickError(getApiErrorMessage(err));
    } finally {
      setQuickLoading(false);
    }
  };

  const features = [
    {
      icon: Sparkles,
      title: 'Hybrid ML Fraud Engine',
      desc: 'Word + char TF-IDF Logistic Regression (6 languages) & Isolation Forest anomaly model with leakage-free evaluation metrics.',
      to: '/scanner',
    },
    {
      icon: QrCode,
      title: 'UPI QR Image Decoder',
      desc: 'Upload real QR images or paste URIs to inspect pa, pn, am, and tn parameters before deciding whether to pay.',
      to: '/scan-qr',
    },
    {
      icon: Eye,
      title: 'SSRF-Safe URL Checker',
      desc: 'Static analysis for lookalike domains, shorteners, punycode, suspicious TLDs, and query lures without visiting the link.',
      to: '/check-url',
    },
    {
      icon: ImageIcon,
      title: 'Screenshot OCR Analyzer',
      desc: 'Extract text from payment, SMS, or WhatsApp screenshots, review/edit the OCR output, and flag scam patterns.',
      to: '/screenshot-analyzer',
    },
    {
      icon: Bot,
      title: 'Multilingual AI Assistant',
      desc: 'Backend-secured assistant in English, Kannada, and Hindi with strict PIN/OTP safety guardrails.',
      to: '/assistant',
    },
    {
      icon: Network,
      title: 'Fraud Graph & 1930 Flow',
      desc: 'Explore synthetic money-mule clusters via NetworkX and generate structured 1930 incident briefs with duplicate detection.',
      to: '/fraud-network',
    },
  ];

  return (
    <div className="min-h-screen bg-[#050B18] text-slate-100">
      {/* Compact Public Topbar */}
      <header className="sticky top-0 z-30 h-16 bg-[#050B18]/85 backdrop-blur-md border-b border-[#1B3158]/60">
        <div className="max-w-7xl mx-auto h-full px-4 sm:px-6 lg:px-8 flex items-center justify-between">
          <Link to="/" className="flex items-center gap-2.5">
            <div className="w-9 h-9 rounded-xl bg-gradient-to-tr from-blue-600 to-sky-400 flex items-center justify-center shadow-lg shadow-blue-600/30">
              <Shield className="w-5 h-5 text-white" />
            </div>
            <span className="font-extrabold text-white tracking-tight">UPI SHIELD</span>
          </Link>
          <div className="flex items-center gap-2.5">
            <Link to="/overview" className="cyber-button-secondary px-3.5 py-2 text-xs">
              Launch Console
            </Link>
            <Link to="/login" className="cyber-button-primary px-4 py-2 text-xs">
              Sign In
            </Link>
          </div>
        </div>
      </header>

      {/* Hero */}
      <section className="max-w-7xl mx-auto px-4 sm:px-6 lg:px-8 pt-14 pb-12 text-center space-y-8 relative">
        <div className="inline-flex items-center gap-2 px-4 py-1.5 rounded-full bg-blue-600/15 border border-sky-400/30 text-sky-300 text-xs font-medium">
          <ShieldCheck className="w-3.5 h-3.5" />
          <span>AI-Powered UPI Fraud Detection & Financial Cybersecurity Platform</span>
        </div>

        <div className="max-w-4xl mx-auto space-y-4">
          <h1 className="text-4xl sm:text-6xl font-extrabold tracking-tight leading-tight text-white">
            Verify Before You Pay.{' '}
            <span className="bg-gradient-to-r from-blue-400 via-sky-300 to-cyan-300 bg-clip-text text-transparent">
              Stop UPI Scams Early.
            </span>
          </h1>
          <p className="text-sm sm:text-lg text-slate-300 max-w-2xl mx-auto leading-relaxed">
            Full-stack cybersecurity platform combining explainable machine learning, QR inspection, static phishing detection,
            screenshot OCR analysis, real-time analytics, and a multilingual security assistant.
          </p>
        </div>

        <div className="flex flex-col sm:flex-row items-center justify-center gap-3">
          <Link to="/overview" className="cyber-button-primary px-7 py-3.5 text-sm w-full sm:w-auto">
            <span>Open Security Overview</span>
            <ArrowRight className="w-4 h-4" />
          </Link>
          <Link to="/register" className="cyber-button-secondary px-7 py-3.5 text-sm w-full sm:w-auto">
            <Lock className="w-4 h-4 text-sky-400" />
            <span>Create Free Account</span>
          </Link>
        </div>

        {/* Live Quick Scanner */}
        <div className="max-w-2xl mx-auto pt-4">
          <div className="cyber-card-glow p-5 sm:p-6 text-left space-y-4">
            <div className="flex items-center justify-between text-xs">
              <span className="font-semibold text-white flex items-center gap-1.5">
                <Zap className="w-4 h-4 text-sky-400" />
                Live Quick Threat Scanner
              </span>
              <span className="text-slate-400 font-mono text-[11px]">SMS • URL • UPI • QR URI</span>
            </div>

            <form onSubmit={handleQuickScan} className="flex flex-col sm:flex-row gap-2.5">
              <label htmlFor="quick-scan-input" className="sr-only">Paste SMS, URL, UPI ID, or QR URI</label>
              <input
                id="quick-scan-input"
                type="text"
                value={quickInput}
                onChange={(e) => setQuickInput(e.target.value)}
                placeholder="Paste suspicious SMS, phishing URL, UPI ID, or upi://pay?..."
                className="fintech-input flex-1 font-mono text-xs"
              />
              <button type="submit" disabled={quickLoading || !quickInput.trim()} className="cyber-button-primary px-6 shrink-0">
                {quickLoading ? 'Scanning...' : 'Scan Now'}
              </button>
            </form>

            <div className="flex flex-wrap items-center gap-x-3 gap-y-1 text-[11px] text-slate-400">
              <span>Samples:</span>
              <button
                type="button"
                onClick={() => setQuickInput('Urgent: Your SBI KYC is expired! Pay Rs.10 to sbi.helpline.nodal@ybl or visit http://sbi-kyc-verification.top/update')}
                className="text-sky-400 hover:underline"
              >
                KYC Scam SMS
              </button>
              <button
                type="button"
                onClick={() => setQuickInput('http://bit.ly/free-cashback-kyc')}
                className="text-sky-400 hover:underline font-mono"
              >
                Shortened Link
              </button>
              <button
                type="button"
                onClick={() => setQuickInput('refund.desk.officer@okaxis')}
                className="text-sky-400 hover:underline font-mono"
              >
                Suspicious VPA
              </button>
            </div>

            {quickError && (
              <div className="p-3 rounded-xl bg-red-950/35 border border-red-500/35 text-xs text-red-200 flex items-start gap-2">
                <AlertCircle className="w-4 h-4 text-red-400 shrink-0 mt-0.5" />
                <span>{quickError}</span>
              </div>
            )}

            {quickResult && (
              <div className="p-4 rounded-xl bg-[#091326] border border-[#1B3158] flex flex-col sm:flex-row items-center justify-between gap-4 animate-fade-in">
                <div className="flex items-center gap-4">
                  <RiskMeter score={quickResult.risk_score} category={quickResult.category} size="sm" showLabel={false} />
                  <div>
                    <div className="text-sm font-bold text-white">
                      {quickResult.type} • {quickResult.category} RISK ({quickResult.risk_score}/100)
                    </div>
                    <p className="text-xs text-slate-300 mt-0.5 line-clamp-2">{quickResult.recommendation}</p>
                    <p className="text-[10px] font-mono text-slate-500 mt-1">
                      Mode: {quickResult.analysis_mode} • Model: {quickResult.model_version}
                    </p>
                  </div>
                </div>
                <Link
                  to={
                    quickResult.type === 'URL'
                      ? '/check-url'
                      : quickResult.type === 'QR'
                      ? '/scan-qr'
                      : '/scanner'
                  }
                  className="cyber-button-secondary shrink-0 w-full sm:w-auto"
                >
                  <span>Deep Inspect</span>
                  <ArrowRight className="w-3.5 h-3.5" />
                </Link>
              </div>
            )}
          </div>
        </div>
      </section>

      {/* Capabilities Grid */}
      <section className="max-w-7xl mx-auto px-4 sm:px-6 lg:px-8 py-14 space-y-8">
        <div className="text-center space-y-2">
          <p className="text-xs font-mono uppercase tracking-widest text-sky-400">Platform Capabilities</p>
          <h2 className="text-2xl sm:text-3xl font-extrabold text-white">
            End-to-End Payment Fraud Defense
          </h2>
        </div>

        <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-3 gap-5">
          {features.map((f) => {
            const Icon = f.icon;
            return (
              <Link
                key={f.title}
                to={f.to}
                className="cyber-card p-6 space-y-3 hover:border-sky-400/40 transition-all group"
              >
                <div className="w-11 h-11 rounded-xl bg-blue-600/15 border border-sky-400/25 text-sky-400 flex items-center justify-center group-hover:scale-105 transition-transform">
                  <Icon className="w-5 h-5" />
                </div>
                <h3 className="font-bold text-white text-base">{f.title}</h3>
                <p className="text-xs text-slate-400 leading-relaxed">{f.desc}</p>
              </Link>
            );
          })}
        </div>
      </section>

      {/* Emergency Banner */}
      <section className="max-w-5xl mx-auto px-4 sm:px-6 lg:px-8 pb-16">
        <div className="cyber-card p-6 flex flex-col sm:flex-row items-center justify-between gap-4 border-red-500/25">
          <div className="flex items-center gap-3">
            <PhoneCall className="w-6 h-6 text-red-400 shrink-0" />
            <div>
              <h3 className="font-bold text-white text-sm">Emergency Cyber Fraud Response</h3>
              <p className="text-xs text-slate-400">
                Educational prototype — never connected to live bank rails. For real monetary loss in India, dial 1930 or visit cybercrime.gov.in.
              </p>
            </div>
          </div>
          <Link to="/report-fraud" className="cyber-button-danger shrink-0">
            Open Report Tool
          </Link>
        </div>
      </section>
    </div>
  );
};
