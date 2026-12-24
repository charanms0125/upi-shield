import React, { useEffect, useState } from 'react';
import {
  AlertCircle,
  AlertTriangle,
  Check,
  Copy,
  ExternalLink,
  FileWarning,
  PhoneCall,
  Printer,
  Search,
  Upload,
} from 'lucide-react';
import { getApiErrorMessage, reportsApi } from '../services/api';
import { useAuth } from '../context/AuthContext';
import { useToast } from '../context/ToastContext';
import { FraudIncidentSummary, FraudReportRecord } from '../types';

export const ReportFraudPage: React.FC = () => {
  const { isAuthenticated } = useAuth();
  const { showToast } = useToast();

  const [reportedUpi, setReportedUpi] = useState('');
  const [reportedUrl, setReportedUrl] = useState('');
  const [reportedPhone, setReportedPhone] = useState('');
  const [scamMessage, setScamMessage] = useState('');
  const [transactionRef, setTransactionRef] = useState('');
  const [amountLost, setAmountLost] = useState(0);
  const [scamType, setScamType] = useState('KYC Phishing');
  const [description, setDescription] = useState('');
  const [evidenceFile, setEvidenceFile] = useState<File | null>(null);

  const [submitting, setSubmitting] = useState(false);
  const [error, setError] = useState('');
  const [summary, setSummary] = useState<FraudIncidentSummary | null>(null);
  const [copied, setCopied] = useState(false);

  const [trackId, setTrackId] = useState('');
  const [trackResult, setTrackResult] = useState<any>(null);
  const [trackError, setTrackError] = useState('');
  const [myReports, setMyReports] = useState<FraudReportRecord[]>([]);

  const loadMyReports = () => {
    if (!isAuthenticated) return;
    reportsApi.getMine().then(setMyReports).catch(() => setMyReports([]));
  };

  useEffect(() => {
    loadMyReports();
  }, [isAuthenticated]);

  const handleSubmit = async (e: React.FormEvent) => {
    e.preventDefault();
    setError('');
    setSubmitting(true);
    try {
      let res: FraudIncidentSummary;
      if (evidenceFile) {
        const fd = new FormData();
        fd.append('scam_type', scamType);
        if (reportedUpi.trim()) fd.append('reported_upi', reportedUpi.trim());
        if (reportedUrl.trim()) fd.append('reported_url', reportedUrl.trim());
        if (reportedPhone.trim()) fd.append('reported_phone', reportedPhone.trim());
        if (scamMessage.trim()) fd.append('scam_message', scamMessage.trim());
        if (transactionRef.trim()) fd.append('transaction_ref', transactionRef.trim());
        fd.append('amount_lost', String(amountLost || 0));
        if (description.trim()) fd.append('description', description.trim());
        fd.append('evidence', evidenceFile);
        res = await reportsApi.submitWithEvidence(fd);
      } else {
        res = await reportsApi.submitReport({
          reported_upi: reportedUpi.trim() || undefined,
          reported_url: reportedUrl.trim() || undefined,
          reported_phone: reportedPhone.trim() || undefined,
          scam_message: scamMessage.trim() || undefined,
          transaction_ref: transactionRef.trim() || undefined,
          amount_lost: Number(amountLost || 0),
          scam_type: scamType,
          description: description.trim() || undefined,
        });
      }
      setSummary(res);
      showToast(`Report ${res.incident_id} submitted as UNVERIFIED.`, 'success');
      loadMyReports();
    } catch (err) {
      setError(getApiErrorMessage(err));
    } finally {
      setSubmitting(false);
    }
  };

  const handleTrack = async (e: React.FormEvent) => {
    e.preventDefault();
    setTrackError('');
    setTrackResult(null);
    if (!trackId.trim()) return;
    try {
      const res = await reportsApi.track(trackId.trim());
      setTrackResult(res);
    } catch (err) {
      setTrackError(getApiErrorMessage(err));
    }
  };

  const handleCopy = () => {
    if (!summary) return;
    const text = `UPI SHIELD INCIDENT BRIEF\nID: ${summary.incident_id}\nStatus: ${summary.status} (${summary.verification_status})\nScam Type: ${summary.scam_type}\nUPI: ${summary.reported_upi || 'N/A'}\nURL: ${summary.reported_url || 'N/A'}\nAmount Lost: INR ${summary.amount_lost}\nHelpline: Call 1930 | https://cybercrime.gov.in`;
    navigator.clipboard.writeText(text);
    setCopied(true);
    setTimeout(() => setCopied(false), 2000);
  };

  return (
    <div className="space-y-6 animate-fade-in max-w-6xl mx-auto">
      <div className="space-y-1.5">
        <div className="inline-flex items-center gap-1.5 text-xs font-mono uppercase text-red-400 tracking-wider">
          <FileWarning className="w-3.5 h-3.5" />
          <span>Fraud Reporting & 1930 Workflow</span>
        </div>
        <h1 className="text-2xl sm:text-3xl font-extrabold text-white tracking-tight">
          Report Suspicious Activity
        </h1>
        <p className="text-xs sm:text-sm text-slate-400 max-w-3xl">
          Submit suspicious UPI IDs, phishing URLs, scam messages, and validated screenshot evidence.
          Reports are logged as <strong className="text-amber-300">UNVERIFIED</strong> until reviewed by an administrator — never automatically labeled confirmed fraud.
        </p>
      </div>

      {/* Emergency 1930 Banner */}
      <div className="p-4 rounded-2xl bg-red-950/30 border border-red-500/35 flex flex-col sm:flex-row items-start sm:items-center justify-between gap-3 text-xs">
        <div className="flex items-start gap-3">
          <PhoneCall className="w-5 h-5 text-red-400 shrink-0 mt-0.5" />
          <div>
            <p className="font-bold text-red-200 text-sm">Lost money? Call 1930 immediately</p>
            <p className="text-red-200/80 text-[11px] mt-0.5">
              UPI SHIELD does not auto-submit complaints to government agencies. Use this summary when filing at cybercrime.gov.in.
            </p>
          </div>
        </div>
        <a href="tel:1930" className="cyber-button-danger shrink-0">Dial 1930</a>
      </div>

      <div className="grid grid-cols-1 lg:grid-cols-12 gap-6">
        <div className="lg:col-span-8 space-y-6">
          {!summary ? (
            <form onSubmit={handleSubmit} className="cyber-card p-6 space-y-4">
              <h2 className="font-bold text-white text-base border-b border-[#1B3158] pb-3">Submit Fraud Report</h2>

              {error && (
                <div className="p-3 rounded-xl bg-red-950/35 border border-red-500/35 text-red-200 text-xs flex items-start gap-2" role="alert">
                  <AlertCircle className="w-4 h-4 text-red-400 shrink-0 mt-0.5" />
                  <span>{error}</span>
                </div>
              )}

              <div className="grid grid-cols-1 sm:grid-cols-2 gap-4">
                <div>
                  <label htmlFor="rf-type" className="fintech-label">Scam Category *</label>
                  <select id="rf-type" value={scamType} onChange={(e) => setScamType(e.target.value)} className="fintech-input">
                    <option value="KYC Phishing">KYC Phishing</option>
                    <option value="Electricity Bill Scam">Electricity Bill Threat</option>
                    <option value="Fake Refund / Cashback">Fake Refund / Cashback</option>
                    <option value="Phishing URL">Phishing Payment Link</option>
                    <option value="Remote Access Scam">AnyDesk / Customer Care Scam</option>
                    <option value="Job / Task Scam">Work From Home / Task Scam</option>
                    <option value="Police / Digital Arrest">Police / Legal Impersonation</option>
                    <option value="Malicious QR Code">Deceptive QR Code</option>
                  </select>
                </div>
                <div>
                  <label htmlFor="rf-upi" className="fintech-label">Suspicious UPI ID</label>
                  <input id="rf-upi" type="text" value={reportedUpi} onChange={(e) => setReportedUpi(e.target.value)} className="fintech-input font-mono text-xs" placeholder="example@ybl" />
                </div>
                <div>
                  <label htmlFor="rf-url" className="fintech-label">Fraudulent Payment Link / URL</label>
                  <input id="rf-url" type="text" value={reportedUrl} onChange={(e) => setReportedUrl(e.target.value)} className="fintech-input font-mono text-xs" placeholder="http://suspicious-site.top/..." />
                </div>
                <div>
                  <label htmlFor="rf-phone" className="fintech-label">Suspicious Phone Number</label>
                  <input id="rf-phone" type="text" value={reportedPhone} onChange={(e) => setReportedPhone(e.target.value)} className="fintech-input font-mono text-xs" placeholder="+91 98XXXXXXXX" />
                </div>
                <div>
                  <label htmlFor="rf-amt" className="fintech-label">Amount Lost (INR, 0 if avoided)</label>
                  <input id="rf-amt" type="number" min={0} value={amountLost} onChange={(e) => setAmountLost(Number(e.target.value))} className="fintech-input font-mono" />
                </div>
                <div>
                  <label htmlFor="rf-ref" className="fintech-label">UTR / Transaction Reference</label>
                  <input id="rf-ref" type="text" value={transactionRef} onChange={(e) => setTransactionRef(e.target.value)} className="fintech-input font-mono text-xs" placeholder="Optional" />
                </div>
              </div>

              <div>
                <label htmlFor="rf-msg" className="fintech-label">Scam Message Content (do NOT include OTP/PIN)</label>
                <textarea id="rf-msg" rows={2} value={scamMessage} onChange={(e) => setScamMessage(e.target.value)} className="fintech-input text-xs" placeholder="Paste the SMS / WhatsApp text received..." />
              </div>

              <div>
                <label htmlFor="rf-desc" className="fintech-label">Incident Description</label>
                <textarea id="rf-desc" rows={3} value={description} onChange={(e) => setDescription(e.target.value)} className="fintech-input text-xs" placeholder="Describe what happened..." />
              </div>

              <div>
                <label htmlFor="rf-file" className="flex items-center justify-center gap-2 p-3.5 rounded-xl border border-dashed border-[#274375] hover:border-sky-400/60 bg-[#091326] text-xs text-slate-300 cursor-pointer">
                  <Upload className="w-4 h-4 text-sky-400" />
                  <span>
                    {evidenceFile ? `Evidence: ${evidenceFile.name} (${(evidenceFile.size / 1024).toFixed(1)} KB)` : 'Attach Screenshot Evidence (optional • PNG/JPEG/WebP, max 5 MB)'}
                  </span>
                  <input
                    id="rf-file"
                    type="file"
                    accept="image/png,image/jpeg,image/webp"
                    onChange={(e) => setEvidenceFile(e.target.files?.[0] || null)}
                    className="sr-only"
                  />
                </label>
              </div>

              <button type="submit" disabled={submitting} className="w-full cyber-button-danger py-3">
                {submitting ? 'Submitting Report...' : 'Submit Report & Generate 1930 Brief'}
              </button>
            </form>
          ) : (
            <div className="cyber-card p-6 space-y-5 border-amber-500/35">
              <div className="flex flex-wrap items-start justify-between gap-3 border-b border-[#1B3158] pb-4">
                <div>
                  <span className="text-[11px] font-mono px-2 py-0.5 rounded bg-amber-500/15 text-amber-300 border border-amber-500/30">
                    {summary.status} • {summary.verification_status}
                  </span>
                  <h2 className="text-xl font-extrabold text-white mt-2 font-mono">{summary.incident_id}</h2>
                  <p className="text-xs text-slate-400">{summary.created_at}</p>
                </div>
                <div className="flex gap-2 no-print">
                  <button type="button" onClick={handleCopy} className="cyber-button-secondary py-2 px-3 text-xs">
                    {copied ? <Check className="w-3.5 h-3.5 text-emerald-400" /> : <Copy className="w-3.5 h-3.5" />}
                    <span>{copied ? 'Copied' : 'Copy'}</span>
                  </button>
                  <button type="button" onClick={() => window.print()} className="cyber-button-secondary py-2 px-3 text-xs">
                    <Printer className="w-3.5 h-3.5" />
                    <span>Print</span>
                  </button>
                </div>
              </div>

              {summary.is_duplicate && (
                <div className="p-3 rounded-xl bg-amber-950/30 border border-amber-500/35 text-xs text-amber-200 flex items-start gap-2">
                  <AlertTriangle className="w-4 h-4 text-amber-400 shrink-0 mt-0.5" />
                  <span>
                    Possible duplicate detected: matches an earlier report ({summary.duplicate_of_incident_id}). Both are linked for admin review.
                  </span>
                </div>
              )}

              <div className="grid grid-cols-2 sm:grid-cols-4 gap-3 text-xs">
                <div className="p-3 rounded-xl bg-[#091326] border border-[#1B3158]">
                  <span className="text-[10px] text-slate-400 uppercase">Amount</span>
                  <div className="font-mono font-bold text-white">₹{summary.amount_lost.toLocaleString('en-IN')}</div>
                </div>
                <div className="p-3 rounded-xl bg-[#091326] border border-[#1B3158]">
                  <span className="text-[10px] text-slate-400 uppercase">UPI ID</span>
                  <div className="font-mono text-sky-300 truncate">{summary.reported_upi || '—'}</div>
                </div>
                <div className="p-3 rounded-xl bg-[#091326] border border-[#1B3158]">
                  <span className="text-[10px] text-slate-400 uppercase">Category</span>
                  <div className="text-white truncate">{summary.scam_type}</div>
                </div>
                <div className="p-3 rounded-xl bg-[#091326] border border-[#1B3158]">
                  <span className="text-[10px] text-slate-400 uppercase">Risk Tier</span>
                  <div className="font-mono font-bold text-amber-300">{summary.risk_category}</div>
                </div>
              </div>

              <div className="space-y-2 text-xs">
                {summary.recommended_immediate_steps.map((s, i) => (
                  <div key={i} className="p-2.5 rounded-xl bg-[#091326] border border-[#1B3158] text-slate-200">{s}</div>
                ))}
              </div>

              <p className="text-[11px] text-slate-400">{summary.disclaimer}</p>

              <div className="flex flex-wrap gap-2.5 no-print">
                <a href="https://cybercrime.gov.in" target="_blank" rel="noopener noreferrer" className="cyber-button-primary">
                  <span>Open cybercrime.gov.in</span>
                  <ExternalLink className="w-3.5 h-3.5" />
                </a>
                <button type="button" onClick={() => setSummary(null)} className="cyber-button-secondary">
                  Submit Another Report
                </button>
              </div>
            </div>
          )}
        </div>

        {/* Right Sidebar: Track Status + My Reports */}
        <div className="lg:col-span-4 space-y-5">
          <form onSubmit={handleTrack} className="cyber-card p-5 space-y-3">
            <h3 className="font-bold text-white text-sm flex items-center gap-2">
              <Search className="w-4 h-4 text-sky-400" />
              Track Report Status
            </h3>
            <div className="flex gap-2">
              <label htmlFor="track-id" className="sr-only">Incident ID</label>
              <input id="track-id" type="text" value={trackId} onChange={(e) => setTrackId(e.target.value)} placeholder="UPI-2026-XXXXXX" className="fintech-input font-mono text-xs flex-1" />
              <button type="submit" className="cyber-button-secondary px-3 py-2 text-xs">Track</button>
            </div>
            {trackError && <p className="text-xs text-red-300">{trackError}</p>}
            {trackResult && (
              <div className="p-3 rounded-xl bg-[#091326] border border-[#1B3158] text-xs space-y-1">
                <div className="font-mono font-bold text-sky-300">{trackResult.incident_id}</div>
                <div>Status: <span className="font-semibold text-white">{trackResult.status}</span></div>
                <div>Verification: <span className="font-semibold text-amber-300">{trackResult.verification_status}</span></div>
                {trackResult.admin_notes && <div className="text-slate-300 pt-1">Note: {trackResult.admin_notes}</div>}
              </div>
            )}
          </form>

          <div className="cyber-card p-5 space-y-3">
            <h3 className="font-bold text-white text-sm">My Submitted Reports</h3>
            {!isAuthenticated ? (
              <p className="text-xs text-slate-400">Sign in to view and track your personal submitted reports.</p>
            ) : myReports.length === 0 ? (
              <p className="text-xs text-slate-500">You have not submitted any reports yet.</p>
            ) : (
              <div className="space-y-2 max-h-80 overflow-y-auto">
                {myReports.map((r) => (
                  <div key={r.id} className="p-3 rounded-xl bg-[#091326] border border-[#1B3158] text-xs space-y-1">
                    <div className="flex justify-between font-mono">
                      <span className="text-sky-300 font-semibold">{r.incident_id}</span>
                      <span className="text-[10px] px-1.5 py-0.5 rounded bg-amber-500/15 text-amber-300">{r.status}</span>
                    </div>
                    <div className="text-slate-300 truncate">{r.reported_upi || r.reported_url || r.scam_type}</div>
                  </div>
                ))}
              </div>
            )}
          </div>
        </div>
      </div>
    </div>
  );
};
