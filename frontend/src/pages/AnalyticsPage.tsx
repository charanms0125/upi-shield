import React, { useEffect, useState } from 'react';
import { AlertCircle, BarChart3, Download, FileText, RefreshCw } from 'lucide-react';
import {
  Bar,
  BarChart,
  CartesianGrid,
  Cell,
  Legend,
  Pie,
  PieChart,
  ResponsiveContainer,
  Tooltip,
  XAxis,
  YAxis,
} from 'recharts';
import { analyticsApi, getApiErrorMessage, triggerBlobDownload } from '../services/api';
import { useAuth } from '../context/AuthContext';
import { useToast } from '../context/ToastContext';

export const AnalyticsPage: React.FC = () => {
  const { isAuthenticated } = useAuth();
  const { showToast } = useToast();
  const [period, setPeriod] = useState<'daily' | 'weekly' | 'monthly'>('weekly');
  const [scope, setScope] = useState<'all' | 'live' | 'demo' | 'mine'>('all');
  const [scanType, setScanType] = useState('ALL');
  const [riskCategory, setRiskCategory] = useState('ALL');
  const [data, setData] = useState<any>(null);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState('');

  const load = async () => {
    setLoading(true);
    setError('');
    try {
      const res = await analyticsApi.get({ period, scope, scan_type: scanType, risk_category: riskCategory });
      setData(res);
    } catch (err) {
      setError(getApiErrorMessage(err));
    } finally {
      setLoading(false);
    }
  };

  useEffect(() => {
    load();
  }, [period, scope, scanType, riskCategory]);

  const handleExport = async (kind: 'csv' | 'pdf') => {
    try {
      const params = { period, scope, scan_type: scanType, risk_category: riskCategory };
      const blob = kind === 'csv' ? await analyticsApi.exportCsv(params) : await analyticsApi.exportPdf(params);
      triggerBlobDownload(blob, `upi-shield-analytics-${period}.${kind}`);
      showToast(`${kind.toUpperCase()} analytics report downloaded.`, 'success');
    } catch (err) {
      showToast(getApiErrorMessage(err), 'error');
    }
  };

  const m = data?.metrics;

  return (
    <div className="space-y-6 animate-fade-in">
      <div className="flex flex-col lg:flex-row lg:items-end justify-between gap-4">
        <div className="space-y-1.5">
          <div className="inline-flex items-center gap-1.5 text-xs font-mono uppercase text-sky-400 tracking-wider">
            <BarChart3 className="w-3.5 h-3.5" />
            <span>Fraud Analytics Dashboard</span>
          </div>
          <h1 className="text-2xl sm:text-3xl font-extrabold text-white tracking-tight">
            Database-Backed Fraud Analytics
          </h1>
          <p className="text-xs sm:text-sm text-slate-400">
            All metrics are aggregated live from stored database rows, clearly separating real user records from synthetic demo data.
          </p>
        </div>

        <div className="flex flex-wrap items-center gap-2 shrink-0">
          <button type="button" onClick={() => handleExport('csv')} className="cyber-button-secondary text-xs">
            <Download className="w-3.5 h-3.5 text-sky-400" />
            <span>Export CSV</span>
          </button>
          <button type="button" onClick={() => handleExport('pdf')} className="cyber-button-primary text-xs">
            <FileText className="w-3.5 h-3.5" />
            <span>Export PDF</span>
          </button>
        </div>
      </div>

      {/* Filters */}
      <div className="cyber-card p-4 flex flex-wrap items-center gap-3">
        <div className="flex items-center gap-1 p-1 rounded-xl bg-[#091326] border border-[#1B3158]">
          {(['daily', 'weekly', 'monthly'] as const).map((p) => (
            <button
              key={p}
              type="button"
              onClick={() => setPeriod(p)}
              className={`px-3 py-1.5 rounded-lg text-xs font-semibold capitalize ${
                period === p ? 'bg-blue-600 text-white' : 'text-slate-400 hover:text-white'
              }`}
            >
              {p}
            </button>
          ))}
        </div>

        <select value={scope} onChange={(e) => setScope(e.target.value as any)} className="fintech-input py-2 w-auto text-xs" aria-label="Data scope">
          <option value="all">All Stored Records</option>
          <option value="live">Live User Scans Only</option>
          <option value="demo">Synthetic Demo Only</option>
          {isAuthenticated && <option value="mine">My Scans Only</option>}
        </select>

        <select value={scanType} onChange={(e) => setScanType(e.target.value)} className="fintech-input py-2 w-auto text-xs" aria-label="Scan type filter">
          <option value="ALL">All Scan Types</option>
          <option value="MESSAGE">Message</option>
          <option value="URL">URL</option>
          <option value="UPI">UPI ID</option>
          <option value="QR">QR Code</option>
          <option value="TRANSACTION">Transaction</option>
          <option value="SCREENSHOT">Screenshot</option>
        </select>

        <select value={riskCategory} onChange={(e) => setRiskCategory(e.target.value)} className="fintech-input py-2 w-auto text-xs" aria-label="Risk tier filter">
          <option value="ALL">All Risk Tiers</option>
          <option value="LOW">Low (0–29)</option>
          <option value="SUSPICIOUS">Suspicious (30–69)</option>
          <option value="HIGH">High (70–100)</option>
        </select>

        <button type="button" onClick={load} className="cyber-button-secondary py-2 px-3 ml-auto text-xs">
          <RefreshCw className="w-3.5 h-3.5" />
          <span>Refresh</span>
        </button>
      </div>

      {error && (
        <div className="p-3.5 rounded-xl bg-red-950/35 border border-red-500/35 text-red-200 text-xs flex items-center gap-2">
          <AlertCircle className="w-4 h-4 text-red-400 shrink-0" />
          <span>{error}</span>
        </div>
      )}

      {loading ? (
        <div className="p-12 text-center text-xs text-slate-400 font-mono cyber-card">Computing live analytics...</div>
      ) : m ? (
        <>
          <div className="grid grid-cols-2 lg:grid-cols-5 gap-4">
            <div className="cyber-card p-4 space-y-1">
              <span className="text-[11px] text-slate-400">Total Scans</span>
              <div className="text-2xl font-mono font-extrabold text-white">{m.total_scans}</div>
              <span className="text-[10px] font-mono text-sky-400">Live: {m.live_scans} | Demo: {m.demo_scans}</span>
            </div>
            <div className="cyber-card p-4 space-y-1">
              <span className="text-[11px] text-slate-400">Low Risk (0–29)</span>
              <div className="text-2xl font-mono font-extrabold text-emerald-400">{m.low_risk_scans}</div>
            </div>
            <div className="cyber-card p-4 space-y-1">
              <span className="text-[11px] text-slate-400">Suspicious (30–69)</span>
              <div className="text-2xl font-mono font-extrabold text-amber-400">{m.suspicious_scans}</div>
            </div>
            <div className="cyber-card p-4 space-y-1">
              <span className="text-[11px] text-slate-400">High Risk (70–100)</span>
              <div className="text-2xl font-mono font-extrabold text-red-400">{m.high_risk_scans}</div>
            </div>
            <div className="cyber-card p-4 space-y-1">
              <span className="text-[11px] text-slate-400">Fraud Reports</span>
              <div className="text-2xl font-mono font-extrabold text-sky-300">{m.fraud_reports}</div>
            </div>
          </div>

          <div className="grid grid-cols-1 lg:grid-cols-3 gap-6">
            <div className="cyber-card p-6 lg:col-span-2 space-y-4">
              <h2 className="font-bold text-white text-sm">Detection Trends ({period})</h2>
              <div className="h-64">
                <ResponsiveContainer width="100%" height="100%">
                  <BarChart data={data.trends || []}>
                    <CartesianGrid strokeDasharray="3 3" stroke="#1B3158" />
                    <XAxis dataKey="label" stroke="#64748B" fontSize={11} />
                    <YAxis stroke="#64748B" fontSize={11} allowDecimals={false} />
                    <Tooltip contentStyle={{ backgroundColor: '#091326', borderColor: '#1B3158', borderRadius: '0.75rem', fontSize: 12 }} />
                    <Legend wrapperStyle={{ fontSize: 11 }} />
                    <Bar dataKey="low" stackId="a" fill="#10B981" name="Low" />
                    <Bar dataKey="suspicious" stackId="a" fill="#F59E0B" name="Suspicious" />
                    <Bar dataKey="high" stackId="a" fill="#EF4444" name="High" radius={[4, 4, 0, 0]} />
                  </BarChart>
                </ResponsiveContainer>
              </div>
            </div>

            <div className="cyber-card p-6 space-y-4">
              <h2 className="font-bold text-white text-sm">Risk Distribution</h2>
              <div className="h-52">
                <ResponsiveContainer width="100%" height="100%">
                  <PieChart>
                    <Pie data={data.risk_distribution || []} cx="50%" cy="50%" innerRadius={44} outerRadius={74} dataKey="count" nameKey="name">
                      {(data.risk_distribution || []).map((entry: any, i: number) => (
                        <Cell key={i} fill={entry.color} />
                      ))}
                    </Pie>
                    <Tooltip contentStyle={{ backgroundColor: '#091326', borderColor: '#1B3158', borderRadius: '0.75rem', fontSize: 12 }} />
                  </PieChart>
                </ResponsiveContainer>
              </div>
              <div className="space-y-1 text-xs">
                {(data.risk_distribution || []).map((r: any) => (
                  <div key={r.name} className="flex justify-between text-slate-300">
                    <span className="flex items-center gap-2"><span className="w-2.5 h-2.5 rounded-full" style={{ backgroundColor: r.color }} />{r.name}</span>
                    <span className="font-mono font-bold text-white">{r.count}</span>
                  </div>
                ))}
              </div>
            </div>
          </div>

          <div className="grid grid-cols-1 lg:grid-cols-2 gap-6">
            <div className="cyber-card p-6 space-y-3">
              <h2 className="font-bold text-white text-sm">Fraud & Flagged Categories</h2>
              {(data.fraud_categories || []).length === 0 ? (
                <p className="text-xs text-slate-500 py-8 text-center">No flagged category records in this time window.</p>
              ) : (
                <div className="h-56">
                  <ResponsiveContainer width="100%" height="100%">
                    <BarChart data={data.fraud_categories} layout="vertical">
                      <CartesianGrid strokeDasharray="3 3" stroke="#1B3158" />
                      <XAxis type="number" stroke="#64748B" fontSize={11} allowDecimals={false} />
                      <YAxis type="category" dataKey="name" stroke="#94A3B8" fontSize={10} width={120} />
                      <Tooltip contentStyle={{ backgroundColor: '#091326', borderColor: '#1B3158', borderRadius: '0.75rem', fontSize: 12 }} />
                      <Bar dataKey="count" fill="#38BDF8" radius={[0, 4, 4, 0]} />
                    </BarChart>
                  </ResponsiveContainer>
                </div>
              )}
            </div>

            <div className="cyber-card p-6 space-y-3">
              <h2 className="font-bold text-white text-sm">Scan Modules Breakdown</h2>
              {(data.scan_type_breakdown || []).length === 0 ? (
                <p className="text-xs text-slate-500 py-8 text-center">No scans recorded for the selected filters yet.</p>
              ) : (
                <div className="space-y-2.5">
                  {data.scan_type_breakdown.map((item: any) => (
                    <div key={item.name} className="bg-[#091326] p-3 rounded-xl border border-[#1B3158] flex items-center justify-between text-xs">
                      <span className="font-mono font-semibold text-sky-300">{item.name}</span>
                      <span className="font-mono font-bold text-white">{item.count} scans</span>
                    </div>
                  ))}
                </div>
              )}
            </div>
          </div>

          <p className="text-[11px] text-slate-500 font-mono">{data.data_source_note}</p>
        </>
      ) : null}
    </div>
  );
};
