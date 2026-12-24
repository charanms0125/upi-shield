import React, { useState } from 'react';
import { Link } from 'react-router-dom';
import { AlertCircle, CheckCircle2, Mail, Shield } from 'lucide-react';
import { authApi, getApiErrorMessage } from '../services/api';

export const ForgotPasswordPage: React.FC = () => {
  const [email, setEmail] = useState('');
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState('');
  const [result, setResult] = useState<{ message: string; dev_reset_token?: string; dev_note?: string } | null>(null);

  const handleSubmit = async (e: React.FormEvent) => {
    e.preventDefault();
    setError('');
    setResult(null);
    setLoading(true);
    try {
      const res = await authApi.forgotPassword(email.trim().toLowerCase());
      setResult(res);
    } catch (err) {
      setError(getApiErrorMessage(err));
    } finally {
      setLoading(false);
    }
  };

  return (
    <div className="min-h-screen bg-[#050B18] flex items-center justify-center px-4 py-12">
      <div className="cyber-card-glow max-w-md w-full p-8 space-y-6">
        <div className="text-center space-y-2">
          <div className="inline-flex w-12 h-12 rounded-2xl bg-gradient-to-tr from-blue-600 to-sky-400 items-center justify-center mx-auto">
            <Shield className="w-6 h-6 text-white" />
          </div>
          <h1 className="text-2xl font-extrabold text-white">Forgot Password</h1>
          <p className="text-xs text-slate-400">
            Request a one-time password reset token for your account.
          </p>
        </div>

        {error && (
          <div className="p-3 rounded-xl bg-red-950/35 border border-red-500/35 text-red-200 text-xs flex items-start gap-2">
            <AlertCircle className="w-4 h-4 shrink-0 mt-0.5 text-red-400" />
            <span>{error}</span>
          </div>
        )}

        {result ? (
          <div className="space-y-4">
            <div className="p-4 rounded-xl bg-emerald-950/30 border border-emerald-500/30 text-emerald-100 text-xs flex items-start gap-2.5">
              <CheckCircle2 className="w-4 h-4 text-emerald-400 shrink-0 mt-0.5" />
              <span>{result.message}</span>
            </div>
            {result.dev_reset_token && (
              <div className="p-3.5 rounded-xl bg-amber-950/25 border border-amber-500/35 text-xs space-y-2">
                <p className="font-semibold text-amber-300">Development Mode Token</p>
                <p className="text-[11px] text-amber-100/80">{result.dev_note}</p>
                <code className="block p-2 rounded bg-[#050B18] border border-[#1B3158] font-mono text-[11px] break-all text-sky-300">
                  {result.dev_reset_token}
                </code>
                <Link
                  to={`/reset-password?token=${encodeURIComponent(result.dev_reset_token)}`}
                  className="cyber-button-primary w-full py-2"
                >
                  Continue to Reset Password
                </Link>
              </div>
            )}
            <Link to="/reset-password" className="cyber-button-secondary w-full py-2.5">
              Enter Reset Token Manually
            </Link>
          </div>
        ) : (
          <form onSubmit={handleSubmit} className="space-y-4">
            <div>
              <label htmlFor="fp-email" className="fintech-label">Email Address</label>
              <div className="relative">
                <Mail className="w-4 h-4 absolute left-3.5 top-1/2 -translate-y-1/2 text-slate-500" />
                <input id="fp-email" type="email" value={email} onChange={(e) => setEmail(e.target.value)} required className="fintech-input pl-10" placeholder="you@example.com" />
              </div>
            </div>
            <button type="submit" disabled={loading} className="w-full cyber-button-primary py-3">
              {loading ? 'Generating Request...' : 'Request Reset Link'}
            </button>
          </form>
        )}

        <p className="text-center text-xs text-slate-400">
          <Link to="/login" className="text-sky-400 hover:underline">← Back to Sign In</Link>
        </p>
      </div>
    </div>
  );
};
