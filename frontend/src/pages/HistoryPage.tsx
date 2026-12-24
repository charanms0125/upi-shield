import React, { useEffect, useState } from 'react';
import { AlertCircle, Download, History, RefreshCw, Search, Trash2 } from 'lucide-react';
import { getApiErrorMessage, historyApi, triggerBlobDownload } from '../services/api';
import { useToast } from '../context/ToastContext';
import { ScanHistoryItem } from '../types';

export const HistoryPage: React.FC = () => {
  const { showToast } = useToast();
  const [tab, setTab] = useState<'scans' | 'transactions'>('scans');
  const [items, setItems] = useState<any[]>([]);
  const [total, setTotal] = useState(0);
  const [search, setSearch] = useState('');
  const [category, setCategory] = useState('');
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState('');

  const load = async () => {
    setLoading(true);
    setError('');
    try {
      if (tab === 'scans') {
        const res = await historyApi.getScans({
          search: search.trim() || undefined,
          risk_category: category || undefined,
          limit: 50,
        });
        setItems(res.items);
        setTotal(res.total);
      } else {
        const res = await historyApi.getTransactions({
          search: search.trim() || undefined,
          risk_category: category || undefined,
          limit: 50,
        });
        setItems(res.items);
        setTotal(res.total);
      }
    } catch (err) {
      setError(getApiErrorMessage(err));
    } finally {
      setLoading(false);
    }
  };

  useEffect(() => {
    load();
  }, [tab, category]);

  const handleDeleteScan = async (id: number) => {
    try {
      await historyApi.deleteScan(id);
      setItems((prev) => prev.filter((item) => item.id !== id));
      setTotal((t) => Math.max(0, t - 1));
      showToast('Scan record deleted.', 'success');
    } catch (err) {
      showToast(getApiErrorMessage(err), 'error');
    }
  };

  const handleExport = async () => {
    try {
      const blob = await historyApi.downloadScansCsv();
      triggerBlobDownload(blob, 'upi-shield-my-scans.csv');
      showToast('CSV export downloaded.', 'success');
    } catch (err) {
      showToast(getApiErrorMessage(err), 'error');
    }
  };

  const badgeClass = (cat: string) =>
    cat === 'HIGH' || cat === 'CRITICAL'
      ? 'bg-red-500/15 text-red-300 border-red-500/30'
      : cat === 'SUSPICIOUS'
      ? 'bg-amber-500/15 text-amber-300 border-amber-500/30'
      : 'bg-emerald-500/15 text-emerald-300 border-emerald-500/30';

  return (
    <div className="space-y-6 animate-fade-in">
      <div className="flex flex-col sm:flex-row sm:items-end justify-between gap-4">
        <div className="space-y-1.5">
          <div className="inline-flex items-center gap-1.5 text-xs font-mono uppercase text-sky-400 tracking-wider">
            <History className="w-3.5 h-3.5" />
            <span>Transaction & Scan History</span>
          </div>
          <h1 className="text-2xl sm:text-3xl font-extrabold text-white tracking-tight">My Security History</h1>
          <p className="text-xs sm:text-sm text-slate-400">
            Strictly scoped to your authenticated account. Sensitive credentials inside scan previews are masked.
          </p>
        </div>

        <button type="button" onClick={handleExport} className="cyber-button-secondary shrink-0">
          <Download className="w-4 h-4 text-sky-400" />
          <span>Export Scans CSV</span>
        </button>
      </div>

      {/* Controls */}
      <div className="cyber-card p-4 flex flex-col md:flex-row items-stretch md:items-center justify-between gap-3">
        <div className="flex items-center gap-1 p-1 rounded-xl bg-[#091326] border border-[#1B3158] shrink-0">
          <button
            type="button"
            onClick={() => setTab('scans')}
            className={`px-3.5 py-1.5 rounded-lg text-xs font-semibold ${tab === 'scans' ? 'bg-blue-600 text-white' : 'text-slate-400 hover:text-white'}`}
          >
            Saved Scans
          </button>
          <button
            type="button"
            onClick={() => setTab('transactions')}
            className={`px-3.5 py-1.5 rounded-lg text-xs font-semibold ${tab === 'transactions' ? 'bg-blue-600 text-white' : 'text-slate-400 hover:text-white'}`}
          >
            Transactions
          </button>
        </div>

        <form
          onSubmit={(e) => {
            e.preventDefault();
            load();
          }}
          className="flex flex-wrap items-center gap-2 flex-1 md:justify-end"
        >
          <div className="relative flex-1 min-w-[180px] max-w-xs">
            <Search className="w-3.5 h-3.5 absolute left-3 top-1/2 -translate-y-1/2 text-slate-500" />
            <input
              type="text"
              value={search}
              onChange={(e) => setSearch(e.target.value)}
              placeholder="Search preview, UPI, ref..."
              className="fintech-input pl-9 py-2 text-xs"
            />
          </div>
          <select value={category} onChange={(e) => setCategory(e.target.value)} className="fintech-input py-2 w-auto text-xs">
            <option value="">All Risk Tiers</option>
            <option value="LOW">Low (0–29)</option>
            <option value="SUSPICIOUS">Suspicious (30–69)</option>
            <option value="HIGH">High (70–100)</option>
          </select>
          <button type="submit" className="cyber-button-secondary py-2 px-3 text-xs">
            <RefreshCw className="w-3.5 h-3.5" />
            <span>Filter</span>
          </button>
        </form>
      </div>

      {error && (
        <div className="p-3.5 rounded-xl bg-red-950/35 border border-red-500/35 text-red-200 text-xs flex items-center gap-2">
          <AlertCircle className="w-4 h-4 text-red-400 shrink-0" />
          <span>{error}</span>
        </div>
      )}

      <div className="cyber-card overflow-hidden">
        <div className="px-5 py-3 border-b border-[#1B3158] flex items-center justify-between text-xs text-slate-400">
          <span>Showing {items.length} of {total} record(s)</span>
          {tab === 'transactions' && <span className="font-mono text-[11px] text-sky-400">Demo rows labeled DEMO</span>}
        </div>

        {loading ? (
          <div className="p-10 text-center text-xs text-slate-400 font-mono">Loading history...</div>
        ) : items.length === 0 ? (
          <div className="p-12 text-center space-y-2">
            <History className="w-9 h-9 text-slate-600 mx-auto" />
            <p className="text-sm font-semibold text-slate-300">No records found</p>
            <p className="text-xs text-slate-500">
              {tab === 'scans' ? 'Run any scanner while signed in to save results to your history.' : 'No transaction records match the selected filters.'}
            </p>
          </div>
        ) : tab === 'scans' ? (
          <div className="overflow-x-auto">
            <table className="w-full text-left text-xs">
              <thead className="bg-[#091326] text-slate-400 uppercase font-mono text-[10px]">
                <tr>
                  <th className="px-4 py-3">Type</th>
                  <th className="px-4 py-3">Preview (Masked)</th>
                  <th className="px-4 py-3">Score</th>
                  <th className="px-4 py-3">Category</th>
                  <th className="px-4 py-3">Engine</th>
                  <th className="px-4 py-3">Date</th>
                  <th className="px-4 py-3 text-right">Action</th>
                </tr>
              </thead>
              <tbody className="divide-y divide-[#1B3158]/60">
                {(items as ScanHistoryItem[]).map((s) => (
                  <tr key={s.id} className="hover:bg-[#112344]/40">
                    <td className="px-4 py-3 font-mono font-semibold text-sky-300">{s.scan_type}</td>
                    <td className="px-4 py-3 max-w-xs truncate text-slate-200">{s.input_preview || '—'}</td>
                    <td className="px-4 py-3 font-mono font-bold text-white">{s.risk_score}</td>
                    <td className="px-4 py-3">
                      <span className={`px-2 py-0.5 rounded-full text-[10px] font-mono border ${badgeClass(s.risk_category)}`}>
                        {s.risk_category}
                      </span>
                    </td>
                    <td className="px-4 py-3 font-mono text-[10px] text-slate-400">{s.model_version || s.analysis_mode}</td>
                    <td className="px-4 py-3 text-slate-400 whitespace-nowrap">{new Date(s.created_at).toLocaleString()}</td>
                    <td className="px-4 py-3 text-right">
                      <button
                        type="button"
                        onClick={() => handleDeleteScan(s.id)}
                        className="p-1.5 rounded-lg text-slate-400 hover:text-red-300 hover:bg-red-500/10"
                        title="Delete scan"
                        aria-label={`Delete scan ${s.id}`}
                      >
                        <Trash2 className="w-3.5 h-3.5" />
                      </button>
                    </td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        ) : (
          <div className="overflow-x-auto">
            <table className="w-full text-left text-xs">
              <thead className="bg-[#091326] text-slate-400 uppercase font-mono text-[10px]">
                <tr>
                  <th className="px-4 py-3">Ref</th>
                  <th className="px-4 py-3">Recipient</th>
                  <th className="px-4 py-3">Amount</th>
                  <th className="px-4 py-3">Type</th>
                  <th className="px-4 py-3">Risk</th>
                  <th className="px-4 py-3">Status</th>
                  <th className="px-4 py-3">Date</th>
                </tr>
              </thead>
              <tbody className="divide-y divide-[#1B3158]/60">
                {items.map((t) => (
                  <tr key={t.id} className="hover:bg-[#112344]/40">
                    <td className="px-4 py-3 font-mono text-slate-300 whitespace-nowrap">
                      {t.transaction_ref}{' '}
                      {t.is_demo && <span className="ml-1 text-[9px] px-1.5 py-0.5 rounded bg-blue-600/20 text-sky-300">DEMO</span>}
                    </td>
                    <td className="px-4 py-3 font-mono text-sky-300">{t.recipient_upi}</td>
                    <td className="px-4 py-3 font-mono font-bold text-white">₹{Number(t.amount).toLocaleString('en-IN')}</td>
                    <td className="px-4 py-3 font-mono text-slate-400">{t.transaction_type}</td>
                    <td className="px-4 py-3">
                      <span className={`px-2 py-0.5 rounded-full text-[10px] font-mono border ${badgeClass(t.risk_category)}`}>
                        {t.risk_score} • {t.risk_category}
                      </span>
                    </td>
                    <td className="px-4 py-3 font-mono text-slate-200">{t.status}</td>
                    <td className="px-4 py-3 text-slate-400 whitespace-nowrap">{new Date(t.timestamp).toLocaleString()}</td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        )}
      </div>
    </div>
  );
};
