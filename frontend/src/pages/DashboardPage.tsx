import React, { useEffect, useState } from 'react';
import { Link } from 'react-router-dom';
import {
  Activity,
  AlertCircle,
  AlertTriangle,
  ArrowUpRight,
  BarChart3,
  Bot,
  FileWarning,
  Image as ImageIcon,
  Link2,
  QrCode,
  RefreshCw,
  ScanSearch,
  ShieldCheck,
} from 'lucide-react';
import {
  Area,
  AreaChart,
  CartesianGrid,
  Cell,
  Pie,
  PieChart,
  ResponsiveContainer,
  Tooltip,
  XAxis,
  YAxis,
} from 'recharts';
import { dashboardApi, getApiErrorMessage } from '../services/api';
import { RiskMeter } from '../components/RiskMeter';
import { Alert } from '../types';

export const DashboardPage: React.FC = () => {
  const [data, setData] = useState<any>(null);
  const [alerts, setAlerts] = useState<Alert[]>([]);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState('');

  const load = async () => {
    setLoading(true);
    setError('');
    try {
      const [dash, alertRows] = await Promise.all([
        dashboardApi.getSummary(),
        dashboardApi.getAlerts(),
      ]);
      if (!dash || typeof dash !== 'object' || !('protected_transactions' in dash)) {
        throw new Error('Unexpected response format from dashboard API.');
      }
      setData(dash);
      setAlerts(Array.isArray(alertRows) ? alertRows : []);
    } catch (err) {
      setError(getApiErrorMessage(err));
    } finally {
      setLoading(false);
    }
  };

  useEffect(() => {
    load();
  }, []);

  if (loading) {
    return (
      <div className="space-y-6 animate-pulse">
        <div className="h-36 rounded-2xl bg-[#0D1B34]/70 border border-[#1B3158]" />
        <div className="grid grid-cols-2 lg:grid-cols-4 gap-4">
          {[1, 2, 3, 4].map((k) => (
            <div key={k} className="h-28 rounded-2xl bg-[#0D1B34]/70 border border-[#1B3158]" />
          ))}
        </div>
        <div className="h-72 rounded-2xl bg-[#0D1B34]/70 border border-[#1B3158]" />
      </div>
    );
  }

  if (error) {
    return (
      <div className="cyber-card p-8 text-center space-y-4 border-red-500/30">
        <AlertCircle className="w-10 h-10 text-red-400 mx-auto" />
        <h2 className="text-lg font-bold text-white">Unable to Load Overview Telemetry</h2>
        <p className="text-xs text-red-200 max-w-md mx-auto">{error}</p>
        <button type="button" onClick={load} className="cyber-button-primary mx-auto">
          <RefreshCw className="w-4 h-4" />
          <span>Retry</span>
        </button>
      </div>
    );
  }

  const quickActions = [
    { to: '/scanner', label: 'AI Fraud Scanner', icon: ScanSearch, desc: 'Message, Txn & UPI' },
    { to: '/scan-qr', label: 'QR Code Scanner', icon: QrCode, desc: 'Upload or Paste URI' },
    { to: '/check-url', label: 'URL Checker', icon: Link2, desc: 'SSRF-Safe Heuristics' },
    { to: '/screenshot-analyzer', label: 'Screenshot OCR', icon: ImageIcon, desc: 'SMS & Receipts' },
    { to: '/assistant', label: 'AI Assistant', icon: Bot, desc: 'EN • HI • KN' },
    { to: '/report-fraud', label: 'Report Fraud', icon: FileWarning, desc: '1930 Brief', danger: true },
  ];

  return (
    <div className="space-y-6 animate-fade-in">
      {/* Header Banner */}
      <div className="cyber-card-glow p-6 flex flex-col md:flex-row items-start md:items-center justify-between gap-6">
        <div className="space-y-2">
          <div className="flex flex-wrap items-center gap-2">
            <span className="inline-flex items-center gap-1.5 text-[11px] font-mono px-2.5 py-0.5 rounded-full bg-emerald-500/15 text-emerald-300 border border-emerald-500/30">
              <ShieldCheck className="w-3.5 h-3.5" />
              Database Connected
            </span>
            <span className="text-[11px] font-mono px-2 py-0.5 rounded-full bg-blue-600/15 text-sky-300 border border-sky-400/25">
              {data?.demo_transactions > 0 ? 'Includes Seeded Demo Data' : 'Live Records Only'}
            </span>
          </div>
          <h1 className="text-2xl sm:text-3xl font-extrabold text-white tracking-tight">
            Security Overview
          </h1>
          <p className="text-xs sm:text-sm text-slate-300 max-w-2xl">
            Real-time metrics aggregated directly from stored database records. Illustrative thresholds: 0–29 Low, 30–69 Suspicious, 70–100 High.
          </p>
        </div>

        <div className="flex items-center gap-4 bg-[#091326]/90 p-4 rounded-2xl border border-[#1B3158] shrink-0">
          <RiskMeter score={data?.system_risk_score ?? 0} category={data?.risk_level} size="sm" showLabel={false} />
          <div>
            <span className="text-[10px] font-mono uppercase text-slate-400">Avg Stored Txn Risk</span>
            <div className="text-lg font-extrabold text-white">{data?.risk_level || 'LOW'}</div>
            <span className="text-[11px] text-slate-400">{data?.system_risk_score ?? 0} / 100</span>
          </div>
        </div>
      </div>

      {/* Quick Actions */}
      <div className="grid grid-cols-2 sm:grid-cols-3 lg:grid-cols-6 gap-3">
        {quickActions.map((a) => {
          const Icon = a.icon;
          return (
            <Link
              key={a.to}
              to={a.to}
              className={`cyber-card p-4 hover:border-sky-400/40 transition-all space-y-2 ${
                a.danger ? 'border-red-500/30 bg-red-950/15 hover:border-red-400/60' : ''
              }`}
            >
              <div className={`w-9 h-9 rounded-xl flex items-center justify-center ${
                a.danger ? 'bg-red-500/15 text-red-400' : 'bg-blue-600/15 text-sky-400'
              }`}>
                <Icon className="w-4 h-4" />
              </div>
              <div>
                <div className={`text-xs font-bold ${a.danger ? 'text-red-300' : 'text-white'}`}>{a.label}</div>
                <div className="text-[10px] text-slate-400">{a.desc}</div>
              </div>
            </Link>
          );
        })}
      </div>

      {/* KPI Row */}
      <div className="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-4 gap-4">
        <div className="cyber-card p-5 space-y-1">
          <span className="text-xs text-slate-400">Stored Transactions</span>
          <div className="text-2xl font-extrabold font-mono text-white">
            {(data?.protected_transactions ?? 0).toLocaleString('en-IN')}
          </div>
          <span className="text-[11px] text-sky-400 font-mono">
            Demo: {(data?.demo_transactions ?? 0).toLocaleString('en-IN')}
          </span>
        </div>

        <div className="cyber-card p-5 space-y-1">
          <span className="text-xs text-slate-400">Total Scans Performed</span>
          <div className="text-2xl font-extrabold font-mono text-sky-300">
            {(data?.scans_performed ?? 0).toLocaleString('en-IN')}
          </div>
          <span className="text-[11px] text-slate-400 font-mono">
            Live user scans: {data?.live_scans ?? 0}
          </span>
        </div>

        <div className="cyber-card p-5 space-y-1">
          <span className="text-xs text-slate-400">Flagged / Blocked Txns</span>
          <div className="text-2xl font-extrabold font-mono text-amber-300">
            {(data?.blocked_suspicious ?? 0).toLocaleString('en-IN')}
          </div>
          <span className="text-[11px] text-slate-400">Pre-payment alerts & flags</span>
        </div>

        <div className="cyber-card p-5 space-y-1">
          <span className="text-xs text-slate-400">Submitted Fraud Reports</span>
          <div className="text-2xl font-extrabold font-mono text-red-300">
            {(data?.threats_detected ?? 0).toLocaleString('en-IN')}
          </div>
          <span className="text-[11px] text-slate-400">Pending or reviewed</span>
        </div>
      </div>

      {/* Charts */}
      <div className="grid grid-cols-1 lg:grid-cols-3 gap-6">
        <div className="cyber-card p-6 lg:col-span-2 space-y-4">
          <div className="flex items-center justify-between">
            <div>
              <h2 className="font-bold text-white text-sm">7-Day Scan & Flag Activity</h2>
              <p className="text-xs text-slate-400">Combined stored RiskAssessments & Transactions</p>
            </div>
            <Link to="/analytics" className="text-xs text-sky-400 hover:underline inline-flex items-center gap-1">
              <BarChart3 className="w-3.5 h-3.5" />
              <span>Full Analytics</span>
            </Link>
          </div>
          <div className="h-64 w-full">
            <ResponsiveContainer width="100%" height="100%">
              <AreaChart data={data?.charts?.fraud_over_time || []}>
                <defs>
                  <linearGradient id="scansBlue" x1="0" y1="0" x2="0" y2="1">
                    <stop offset="5%" stopColor="#38BDF8" stopOpacity={0.35} />
                    <stop offset="95%" stopColor="#38BDF8" stopOpacity={0} />
                  </linearGradient>
                  <linearGradient id="threatsRed" x1="0" y1="0" x2="0" y2="1">
                    <stop offset="5%" stopColor="#EF4444" stopOpacity={0.35} />
                    <stop offset="95%" stopColor="#EF4444" stopOpacity={0} />
                  </linearGradient>
                </defs>
                <CartesianGrid strokeDasharray="3 3" stroke="#1B3158" />
                <XAxis dataKey="date" stroke="#64748B" fontSize={11} />
                <YAxis stroke="#64748B" fontSize={11} />
                <Tooltip contentStyle={{ backgroundColor: '#091326', borderColor: '#1B3158', borderRadius: '0.75rem', fontSize: 12 }} />
                <Area type="monotone" dataKey="scans" stroke="#38BDF8" fill="url(#scansBlue)" name="Total Activity" />
                <Area type="monotone" dataKey="threats" stroke="#EF4444" fill="url(#threatsRed)" name="High Risk / Flagged" />
              </AreaChart>
            </ResponsiveContainer>
          </div>
        </div>

        <div className="cyber-card p-6 space-y-4">
          <div>
            <h2 className="font-bold text-white text-sm">Risk Tier Distribution</h2>
            <p className="text-xs text-slate-400">Stored records by illustrative score band</p>
          </div>
          <div className="h-52 w-full">
            <ResponsiveContainer width="100%" height="100%">
              <PieChart>
                <Pie
                  data={data?.charts?.risk_distribution || []}
                  cx="50%"
                  cy="50%"
                  innerRadius={46}
                  outerRadius={76}
                  paddingAngle={3}
                  dataKey="count"
                  nameKey="level"
                >
                  {(data?.charts?.risk_distribution || []).map((entry: any, i: number) => (
                    <Cell key={i} fill={entry.color} />
                  ))}
                </Pie>
                <Tooltip contentStyle={{ backgroundColor: '#091326', borderColor: '#1B3158', borderRadius: '0.75rem', fontSize: 12 }} />
              </PieChart>
            </ResponsiveContainer>
          </div>
          <div className="space-y-1.5 text-xs">
            {(data?.charts?.risk_distribution || []).map((item: any) => (
              <div key={item.level} className="flex items-center justify-between text-slate-300">
                <span className="flex items-center gap-2">
                  <span className="w-2.5 h-2.5 rounded-full" style={{ backgroundColor: item.color }} />
                  {item.level}
                </span>
                <span className="font-mono font-semibold text-white">{item.count.toLocaleString('en-IN')}</span>
              </div>
            ))}
          </div>
        </div>
      </div>

      {/* Alerts & Recent Transactions */}
      <div className="grid grid-cols-1 lg:grid-cols-2 gap-6">
        <div className="cyber-card p-6 space-y-4">
          <div className="flex items-center justify-between border-b border-[#1B3158] pb-3">
            <h2 className="font-bold text-white text-sm flex items-center gap-2">
              <AlertTriangle className="w-4 h-4 text-amber-400" />
              Recent Threat Alerts
            </h2>
            <span className="text-[11px] font-mono text-slate-400">From DB</span>
          </div>
          {alerts.length === 0 ? (
            <p className="text-xs text-slate-400 py-8 text-center">No alerts recorded yet.</p>
          ) : (
            <div className="space-y-2.5">
              {alerts.slice(0, 5).map((alert) => {
                const isHigh = alert.severity === 'HIGH' || alert.severity === 'CRITICAL';
                return (
                  <div
                    key={alert.id}
                    className={`p-3.5 rounded-xl border text-xs space-y-1 ${
                      isHigh
                        ? 'bg-red-950/20 border-red-500/30 text-red-100'
                        : alert.severity === 'MEDIUM'
                        ? 'bg-amber-950/15 border-amber-500/25 text-amber-100'
                        : 'bg-[#091326] border-[#1B3158] text-slate-200'
                    }`}
                  >
                    <div className="flex items-center justify-between gap-2">
                      <span className="font-semibold">{alert.title}</span>
                      <span className="text-[10px] font-mono px-2 py-0.5 rounded bg-black/30">{alert.severity}</span>
                    </div>
                    <p className="text-[11px] opacity-85 leading-relaxed">{alert.description}</p>
                  </div>
                );
              })}
            </div>
          )}
        </div>

        <div className="cyber-card p-6 space-y-4">
          <div className="flex items-center justify-between border-b border-[#1B3158] pb-3">
            <h2 className="font-bold text-white text-sm flex items-center gap-2">
              <Activity className="w-4 h-4 text-sky-400" />
              Recent Stored Transactions
            </h2>
            <Link to="/history" className="text-xs text-sky-400 hover:underline inline-flex items-center gap-1">
              <span>History</span>
              <ArrowUpRight className="w-3.5 h-3.5" />
            </Link>
          </div>
          {(data?.recent_transactions || []).length === 0 ? (
            <p className="text-xs text-slate-400 py-8 text-center">No transactions stored.</p>
          ) : (
            <div className="space-y-2">
              {data.recent_transactions.map((t: any, i: number) => (
                <div
                  key={i}
                  className="bg-[#091326] p-3 rounded-xl border border-[#1B3158] flex items-center justify-between text-xs gap-2"
                >
                  <div className="min-w-0">
                    <div className="font-mono font-medium text-slate-200 flex items-center gap-1.5 truncate">
                      <span className="truncate">{t.recipient}</span>
                      {t.is_demo && (
                        <span className="text-[9px] px-1.5 py-0.5 rounded bg-blue-600/20 text-sky-300 border border-sky-400/25 shrink-0">
                          DEMO
                        </span>
                      )}
                    </div>
                    <div className="text-[11px] text-slate-500 mt-0.5">{t.time} • {t.ref}</div>
                  </div>
                  <div className="text-right shrink-0">
                    <div className="font-mono font-bold text-white">₹{Number(t.amount).toLocaleString('en-IN')}</div>
                    <div className={`text-[10px] font-mono font-semibold ${t.status === 'FLAGGED' || t.status === 'BLOCKED' ? 'text-red-400' : 'text-emerald-400'}`}>
                      {t.status} • {t.risk_score}
                    </div>
                  </div>
                </div>
              ))}
            </div>
          )}
        </div>
      </div>
    </div>
  );
};
