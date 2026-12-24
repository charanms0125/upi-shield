import React, { useEffect, useState } from 'react';
import {
  Activity,
  AlertCircle,
  Cpu,
  Database,
  FileWarning,
  Plus,
  RefreshCw,
  ScrollText,
  ShieldCheck,
  Trash2,
  Users,
} from 'lucide-react';
import { Bar, BarChart, CartesianGrid, ResponsiveContainer, Tooltip, XAxis, YAxis } from 'recharts';
import { adminApi, getApiErrorMessage } from '../services/api';
import { useToast } from '../context/ToastContext';
import {
  AdminStats,
  AdminUserItem,
  AuditLogItem,
  FraudReportRecord,
  ModelPerformance,
  SuspiciousEntityItem,
} from '../types';

type AdminTab = 'overview' | 'users' | 'reports' | 'entities' | 'models' | 'audit';

export const AdminPage: React.FC = () => {
  const { showToast } = useToast();
  const [tab, setTab] = useState<AdminTab>('overview');
  const [stats, setStats] = useState<AdminStats | null>(null);
  const [health, setHealth] = useState<any>(null);
  const [models, setModels] = useState<ModelPerformance | null>(null);
  const [users, setUsers] = useState<AdminUserItem[]>([]);
  const [reports, setReports] = useState<FraudReportRecord[]>([]);
  const [entities, setEntities] = useState<SuspiciousEntityItem[]>([]);
  const [auditLogs, setAuditLogs] = useState<AuditLogItem[]>([]);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState('');
  const [retraining, setRetraining] = useState(false);

  // Add entity form
  const [newEntityType, setNewEntityType] = useState<'UPI' | 'URL' | 'DOMAIN' | 'PHONE'>('UPI');
  const [newEntityVal, setNewEntityVal] = useState('');
  const [newEntityScore, setNewEntityScore] = useState(75);
  const [newEntityNotes, setNewEntityNotes] = useState('');

  const loadTabData = async (activeTab: AdminTab) => {
    setLoading(true);
    setError('');
    try {
      if (activeTab === 'overview') {
        const [s, h] = await Promise.all([adminApi.getStatistics(), adminApi.getSystemHealth()]);
        setStats(s);
        setHealth(h);
      } else if (activeTab === 'users') {
        setUsers(await adminApi.getUsers({ include_demo: false }));
      } else if (activeTab === 'reports') {
        setReports(await adminApi.getReports());
      } else if (activeTab === 'entities') {
        setEntities(await adminApi.getEntities());
      } else if (activeTab === 'models') {
        setModels(await adminApi.getModelMetrics());
      } else if (activeTab === 'audit') {
        setAuditLogs(await adminApi.getAuditLogs());
      }
    } catch (err) {
      setError(getApiErrorMessage(err));
    } finally {
      setLoading(false);
    }
  };

  useEffect(() => {
    loadTabData(tab);
  }, [tab]);

  const handleRetrain = async () => {
    setRetraining(true);
    try {
      const res = await adminApi.retrainModels();
      setModels(res.metrics);
      showToast(`Models retrained (${res.version}).`, 'success');
    } catch (err) {
      showToast(getApiErrorMessage(err), 'error');
    } finally {
      setRetraining(false);
    }
  };

  const handleToggleUser = async (u: AdminUserItem) => {
    try {
      const updated = await adminApi.updateUserStatus(u.id, !u.is_active);
      setUsers((prev) => prev.map((row) => (row.id === u.id ? { ...row, is_active: updated.is_active } : row)));
      showToast(`User ${updated.email} ${updated.is_active ? 'activated' : 'deactivated'}.`, 'success');
    } catch (err) {
      showToast(getApiErrorMessage(err), 'error');
    }
  };

  const handleReviewReport = async (r: FraudReportRecord, status: string, verification_status: string) => {
    try {
      const updated = await adminApi.reviewReport(r.id, {
        status,
        verification_status,
        admin_notes: `Reviewed via Admin Console (${status}).`,
      });
      setReports((prev) => prev.map((row) => (row.id === r.id ? updated : row)));
      showToast(`Report ${r.incident_id} updated to ${status}.`, 'success');
    } catch (err) {
      showToast(getApiErrorMessage(err), 'error');
    }
  };

  const handleAddEntity = async (e: React.FormEvent) => {
    e.preventDefault();
    if (!newEntityVal.trim()) return;
    try {
      const created = await adminApi.addEntity({
        entity_type: newEntityType,
        entity_value: newEntityVal.trim(),
        risk_score: newEntityScore,
        verification_status: 'FLAGGED_PATTERN',
        notes: newEntityNotes.trim() || undefined,
      });
      setEntities((prev) => [created, ...prev]);
      setNewEntityVal('');
      setNewEntityNotes('');
      showToast('Entity added to watchlist.', 'success');
    } catch (err) {
      showToast(getApiErrorMessage(err), 'error');
    }
  };

  const handleDeleteEntity = async (id: number) => {
    try {
      await adminApi.deleteEntity(id);
      setEntities((prev) => prev.filter((e) => e.id !== id));
      showToast('Entity removed.', 'success');
    } catch (err) {
      showToast(getApiErrorMessage(err), 'error');
    }
  };

  const tabs: Array<{ id: AdminTab; label: string; icon: any }> = [
    { id: 'overview', label: 'Overview & Health', icon: Activity },
    { id: 'users', label: 'Users', icon: Users },
    { id: 'reports', label: 'Fraud Reports', icon: FileWarning },
    { id: 'entities', label: 'Watchlist Entities', icon: Database },
    { id: 'models', label: 'ML Evaluation', icon: Cpu },
    { id: 'audit', label: 'Audit Logs', icon: ScrollText },
  ];

  return (
    <div className="space-y-6 animate-fade-in">
      <div className="flex flex-col sm:flex-row sm:items-end justify-between gap-4">
        <div className="space-y-1.5">
          <div className="inline-flex items-center gap-1.5 text-xs font-mono uppercase text-sky-400 tracking-wider">
            <ShieldCheck className="w-3.5 h-3.5" />
            <span>Protected Admin Console</span>
          </div>
          <h1 className="text-2xl sm:text-3xl font-extrabold text-white tracking-tight">
            Administration & SOC Intelligence
          </h1>
          <p className="text-xs sm:text-sm text-slate-400">
            Strictly RBAC-protected endpoints. Every administrative mutation is written to Audit Logs.
          </p>
        </div>
        <button type="button" onClick={() => loadTabData(tab)} className="cyber-button-secondary text-xs shrink-0">
          <RefreshCw className="w-3.5 h-3.5" />
          <span>Refresh</span>
        </button>
      </div>

      {/* Tabs */}
      <div className="flex items-center gap-1.5 overflow-x-auto pb-1">
        {tabs.map((t) => {
          const Icon = t.icon;
          return (
            <button
              key={t.id}
              type="button"
              onClick={() => setTab(t.id)}
              className={`px-3.5 py-2 rounded-xl text-xs font-semibold whitespace-nowrap flex items-center gap-1.5 border transition-colors ${
                tab === t.id
                  ? 'bg-blue-600 text-white border-sky-400/50'
                  : 'bg-[#0D1B34] text-slate-300 border-[#1B3158] hover:border-sky-400/30'
              }`}
            >
              <Icon className="w-3.5 h-3.5" />
              <span>{t.label}</span>
            </button>
          );
        })}
      </div>

      {error && (
        <div className="p-3.5 rounded-xl bg-red-950/35 border border-red-500/35 text-red-200 text-xs flex items-center gap-2">
          <AlertCircle className="w-4 h-4 text-red-400 shrink-0" />
          <span>{error}</span>
        </div>
      )}

      {loading ? (
        <div className="cyber-card p-12 text-center text-xs font-mono text-slate-400">Loading admin data...</div>
      ) : tab === 'overview' && stats ? (
        <div className="space-y-6">
          <div className="grid grid-cols-2 lg:grid-cols-4 gap-4">
            <div className="cyber-card p-5 space-y-1">
              <span className="text-xs text-slate-400">Total Users</span>
              <div className="text-2xl font-mono font-extrabold text-white">{stats.total_users}</div>
            </div>
            <div className="cyber-card p-5 space-y-1">
              <span className="text-xs text-slate-400">Total Scans</span>
              <div className="text-2xl font-mono font-extrabold text-sky-300">{stats.scans_performed}</div>
              <span className="text-[11px] font-mono text-slate-400">Live: {stats.live_scans}</span>
            </div>
            <div className="cyber-card p-5 space-y-1">
              <span className="text-xs text-slate-400">Pending Reports</span>
              <div className="text-2xl font-mono font-extrabold text-amber-300">{stats.pending_reports}</div>
            </div>
            <div className="cyber-card p-5 space-y-1">
              <span className="text-xs text-slate-400">Risk Posture</span>
              <div className="text-xl font-mono font-extrabold text-emerald-300">{stats.active_risk_level}</div>
            </div>
          </div>

          <div className="grid grid-cols-1 lg:grid-cols-2 gap-6">
            <div className="cyber-card p-6 space-y-3">
              <h2 className="font-bold text-white text-sm">7-Day Activity</h2>
              <div className="h-56">
                <ResponsiveContainer width="100%" height="100%">
                  <BarChart data={stats.daily_trends}>
                    <CartesianGrid strokeDasharray="3 3" stroke="#1B3158" />
                    <XAxis dataKey="date" stroke="#64748B" fontSize={11} />
                    <YAxis stroke="#64748B" fontSize={11} />
                    <Tooltip contentStyle={{ backgroundColor: '#091326', borderColor: '#1B3158', borderRadius: '0.75rem', fontSize: 12 }} />
                    <Bar dataKey="total_scans" fill="#38BDF8" name="Total Activity" />
                    <Bar dataKey="threats_detected" fill="#EF4444" name="Flagged" />
                  </BarChart>
                </ResponsiveContainer>
              </div>
            </div>

            {health && (
              <div className="cyber-card p-6 space-y-3 text-xs">
                <h2 className="font-bold text-white text-sm">System Health</h2>
                <div className="grid grid-cols-2 gap-2.5">
                  <div className="p-3 rounded-xl bg-[#091326] border border-[#1B3158]">
                    <span className="text-slate-400">Primary DB</span>
                    <div className={`font-mono font-bold mt-0.5 ${health.database?.primary_connected ? 'text-emerald-300' : 'text-red-300'}`}>
                      {health.database?.primary_connected ? 'CONNECTED' : 'ERROR'}
                    </div>
                  </div>
                  <div className="p-3 rounded-xl bg-[#091326] border border-[#1B3158]">
                    <span className="text-slate-400">LLM Assistant</span>
                    <div className="font-mono font-bold text-sky-300 mt-0.5">{health.integrations?.llm_provider}</div>
                  </div>
                  <div className="p-3 rounded-xl bg-[#091326] border border-[#1B3158]">
                    <span className="text-slate-400">NLP Artifact</span>
                    <div className={`font-mono font-bold mt-0.5 ${health.ml_artifacts?.message_classifier ? 'text-emerald-300' : 'text-amber-300'}`}>
                      {health.ml_artifacts?.message_classifier ? 'READY' : 'FALLBACK'}
                    </div>
                  </div>
                  <div className="p-3 rounded-xl bg-[#091326] border border-[#1B3158]">
                    <span className="text-slate-400">Anomaly Artifact</span>
                    <div className={`font-mono font-bold mt-0.5 ${health.ml_artifacts?.anomaly_detector ? 'text-emerald-300' : 'text-amber-300'}`}>
                      {health.ml_artifacts?.anomaly_detector ? 'READY' : 'FALLBACK'}
                    </div>
                  </div>
                </div>
                <p className="text-[11px] font-mono text-slate-400">
                  DB URL (masked): {health.database?.primary_url} • Rate Limiting: {String(health.security?.rate_limiting_enabled)}
                </p>
              </div>
            )}
          </div>
        </div>
      ) : tab === 'users' ? (
        <div className="cyber-card overflow-x-auto">
          <div className="p-4 border-b border-[#1B3158] text-xs text-slate-400">
            Showing live registered accounts (synthetic demo filler hidden by default).
          </div>
          {users.length === 0 ? (
            <div className="p-10 text-center text-xs text-slate-500">No non-demo user accounts registered yet.</div>
          ) : (
            <table className="w-full text-left text-xs">
              <thead className="bg-[#091326] text-slate-400 font-mono text-[10px] uppercase">
                <tr>
                  <th className="px-4 py-3">Email</th>
                  <th className="px-4 py-3">Name</th>
                  <th className="px-4 py-3">Role</th>
                  <th className="px-4 py-3">Scans / Reports</th>
                  <th className="px-4 py-3">Status</th>
                  <th className="px-4 py-3 text-right">Action</th>
                </tr>
              </thead>
              <tbody className="divide-y divide-[#1B3158]/60">
                {users.map((u) => (
                  <tr key={u.id}>
                    <td className="px-4 py-3 font-mono text-white">{u.email}</td>
                    <td className="px-4 py-3 text-slate-300">{u.full_name || '—'}</td>
                    <td className="px-4 py-3 font-mono text-sky-300 uppercase">{u.role}</td>
                    <td className="px-4 py-3 font-mono text-slate-300">{u.scan_count} / {u.report_count}</td>
                    <td className="px-4 py-3">
                      <span className={`px-2 py-0.5 rounded-full text-[10px] font-mono ${u.is_active ? 'bg-emerald-500/15 text-emerald-300' : 'bg-red-500/15 text-red-300'}`}>
                        {u.is_active ? 'ACTIVE' : 'DISABLED'}
                      </span>
                    </td>
                    <td className="px-4 py-3 text-right">
                      <button type="button" onClick={() => handleToggleUser(u)} className="cyber-button-secondary py-1 px-2.5 text-[11px]">
                        {u.is_active ? 'Disable' : 'Enable'}
                      </button>
                    </td>
                  </tr>
                ))}
              </tbody>
            </table>
          )}
        </div>
      ) : tab === 'reports' ? (
        <div className="cyber-card overflow-x-auto">
          {reports.length === 0 ? (
            <div className="p-10 text-center text-xs text-slate-500">No fraud reports submitted yet.</div>
          ) : (
            <table className="w-full text-left text-xs">
              <thead className="bg-[#091326] text-slate-400 font-mono text-[10px] uppercase">
                <tr>
                  <th className="px-4 py-3">Incident</th>
                  <th className="px-4 py-3">Entity</th>
                  <th className="px-4 py-3">Type</th>
                  <th className="px-4 py-3">Status</th>
                  <th className="px-4 py-3 text-right">Review Actions</th>
                </tr>
              </thead>
              <tbody className="divide-y divide-[#1B3158]/60">
                {reports.map((r) => (
                  <tr key={r.id}>
                    <td className="px-4 py-3 font-mono text-sky-300">
                      {r.incident_id}
                      {r.duplicate_of_id && <span className="ml-1 text-[9px] px-1 rounded bg-amber-500/20 text-amber-300">DUP</span>}
                    </td>
                    <td className="px-4 py-3 font-mono text-slate-200 max-w-xs truncate">{r.reported_upi || r.reported_url || '—'}</td>
                    <td className="px-4 py-3 text-slate-300">{r.scam_type}</td>
                    <td className="px-4 py-3 font-mono text-[11px] text-amber-300">{r.status}</td>
                    <td className="px-4 py-3 text-right space-x-1.5 whitespace-nowrap">
                      <button type="button" onClick={() => handleReviewReport(r, 'UNDER_REVIEW', 'UNVERIFIED')} className="cyber-button-secondary py-1 px-2 text-[10px]">Review</button>
                      <button type="button" onClick={() => handleReviewReport(r, 'VERIFIED_PATTERN', 'CORROBORATED')} className="cyber-button-primary py-1 px-2 text-[10px]">Corroborate</button>
                      <button type="button" onClick={() => handleReviewReport(r, 'DISMISSED', 'REJECTED')} className="cyber-button-danger py-1 px-2 text-[10px]">Dismiss</button>
                    </td>
                  </tr>
                ))}
              </tbody>
            </table>
          )}
        </div>
      ) : tab === 'entities' ? (
        <div className="space-y-4">
          <form onSubmit={handleAddEntity} className="cyber-card p-4 grid grid-cols-1 md:grid-cols-12 gap-3 items-end">
            <div className="md:col-span-2">
              <label htmlFor="ent-type" className="fintech-label">Type</label>
              <select id="ent-type" value={newEntityType} onChange={(e) => setNewEntityType(e.target.value as any)} className="fintech-input text-xs">
                <option value="UPI">UPI</option>
                <option value="DOMAIN">DOMAIN</option>
                <option value="URL">URL</option>
                <option value="PHONE">PHONE</option>
              </select>
            </div>
            <div className="md:col-span-4">
              <label htmlFor="ent-val" className="fintech-label">Entity Value</label>
              <input id="ent-val" type="text" value={newEntityVal} onChange={(e) => setNewEntityVal(e.target.value)} required className="fintech-input font-mono text-xs" placeholder="suspect@upi or bad-domain.top" />
            </div>
            <div className="md:col-span-1">
              <label htmlFor="ent-score" className="fintech-label">Risk</label>
              <input id="ent-score" type="number" min={0} max={100} value={newEntityScore} onChange={(e) => setNewEntityScore(Number(e.target.value))} className="fintech-input font-mono text-xs" />
            </div>
            <div className="md:col-span-3">
              <label htmlFor="ent-notes" className="fintech-label">Notes</label>
              <input id="ent-notes" type="text" value={newEntityNotes} onChange={(e) => setNewEntityNotes(e.target.value)} className="fintech-input text-xs" placeholder="Reason..." />
            </div>
            <button type="submit" className="md:col-span-2 cyber-button-primary py-2.5">
              <Plus className="w-4 h-4" />
              <span>Add</span>
            </button>
          </form>

          <div className="cyber-card overflow-x-auto">
            <table className="w-full text-left text-xs">
              <thead className="bg-[#091326] text-slate-400 font-mono text-[10px] uppercase">
                <tr>
                  <th className="px-4 py-3">Type</th>
                  <th className="px-4 py-3">Value</th>
                  <th className="px-4 py-3">Risk</th>
                  <th className="px-4 py-3">Status</th>
                  <th className="px-4 py-3">Source</th>
                  <th className="px-4 py-3 text-right">Delete</th>
                </tr>
              </thead>
              <tbody className="divide-y divide-[#1B3158]/60">
                {entities.map((e) => (
                  <tr key={e.id}>
                    <td className="px-4 py-3 font-mono text-sky-300">{e.entity_type}</td>
                    <td className="px-4 py-3 font-mono text-white">{e.entity_value}</td>
                    <td className="px-4 py-3 font-mono text-red-300 font-bold">{e.risk_score}</td>
                    <td className="px-4 py-3 font-mono text-[10px] text-amber-300">{e.verification_status}</td>
                    <td className="px-4 py-3 font-mono text-[10px] text-slate-400">{e.source}</td>
                    <td className="px-4 py-3 text-right">
                      <button type="button" onClick={() => handleDeleteEntity(e.id)} className="p-1.5 rounded-lg text-slate-400 hover:text-red-300 hover:bg-red-500/10" aria-label={`Delete ${e.entity_value}`}>
                        <Trash2 className="w-3.5 h-3.5" />
                      </button>
                    </td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        </div>
      ) : tab === 'models' && models ? (
        <div className="space-y-6">
          <div className="cyber-card-glow p-6 space-y-5">
            <div className="flex flex-wrap items-center justify-between gap-3 border-b border-[#1B3158] pb-4">
              <div>
                <h2 className="text-lg font-bold text-white">{models.model_name} ({models.version})</h2>
                <p className="text-xs font-mono text-sky-300">{models.model_type}</p>
              </div>
              <button type="button" onClick={handleRetrain} disabled={retraining} className="cyber-button-primary">
                <RefreshCw className={`w-4 h-4 ${retraining ? 'animate-spin' : ''}`} />
                <span>{retraining ? 'Retraining...' : 'Retrain Models'}</span>
              </button>
            </div>

            <div className="grid grid-cols-2 sm:grid-cols-5 gap-3">
              {[
                ['Accuracy', `${(models.accuracy * 100).toFixed(1)}%`],
                ['Precision', `${(models.precision * 100).toFixed(1)}%`],
                ['Recall', `${(models.recall * 100).toFixed(1)}%`],
                ['F1 Score', `${(models.f1_score * 100).toFixed(1)}%`],
                ['ROC-AUC', models.roc_auc !== undefined ? models.roc_auc.toFixed(3) : '—'],
              ].map(([k, v]) => (
                <div key={k} className="p-3.5 rounded-xl bg-[#091326] border border-[#1B3158]">
                  <span className="text-[11px] text-slate-400">{k}</span>
                  <div className="text-xl font-mono font-extrabold text-sky-300 mt-1">{v}</div>
                </div>
              ))}
            </div>

            {models.cv_f1_mean !== undefined && (
              <p className="text-xs font-mono text-slate-300">
                5-Fold StratifiedGroupKFold F1: {(models.cv_f1_mean * 100).toFixed(1)}% ± {((models.cv_f1_std || 0) * 100).toFixed(1)}%
              </p>
            )}

            {models.anomaly_model && (
              <div className="p-4 rounded-xl bg-[#091326] border border-[#1B3158] space-y-1 text-xs">
                <p className="font-bold text-white">Isolation Forest Anomaly Model ({models.anomaly_model.version})</p>
                <p className="font-mono text-slate-300">
                  Acc={(models.anomaly_model.accuracy * 100).toFixed(1)}% • Prec={(models.anomaly_model.precision * 100).toFixed(1)}% • Rec={(models.anomaly_model.recall * 100).toFixed(1)}% • F1={(models.anomaly_model.f1_score * 100).toFixed(1)}% • AUC={models.anomaly_model.roc_auc.toFixed(3)}
                </p>
              </div>
            )}

            <p className="text-[11px] text-amber-200 bg-amber-950/20 border border-amber-500/25 rounded-xl p-3">
              {models.synthetic_disclaimer}
            </p>
          </div>
        </div>
      ) : tab === 'audit' ? (
        <div className="cyber-card overflow-x-auto">
          <table className="w-full text-left text-xs">
            <thead className="bg-[#091326] text-slate-400 font-mono text-[10px] uppercase">
              <tr>
                <th className="px-4 py-3">Time</th>
                <th className="px-4 py-3">Action</th>
                <th className="px-4 py-3">Actor</th>
                <th className="px-4 py-3">Target</th>
                <th className="px-4 py-3">IP</th>
              </tr>
            </thead>
            <tbody className="divide-y divide-[#1B3158]/60 font-mono">
              {auditLogs.map((log) => (
                <tr key={log.id}>
                  <td className="px-4 py-2.5 text-slate-400 whitespace-nowrap">{new Date(log.created_at).toLocaleString()}</td>
                  <td className="px-4 py-2.5 text-sky-300 font-semibold">{log.action}</td>
                  <td className="px-4 py-2.5 text-slate-200">{log.actor_email || 'anonymous'} ({log.actor_role})</td>
                  <td className="px-4 py-2.5 text-slate-400">{log.target_type}:{log.target_id}</td>
                  <td className="px-4 py-2.5 text-slate-500">{log.ip_address || '—'}</td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      ) : null}
    </div>
  );
};
