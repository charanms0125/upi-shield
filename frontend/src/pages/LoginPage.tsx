import React, { useState } from 'react';
import { Link, useNavigate } from 'react-router-dom';
import { AlertCircle, Lock, Mail, Shield } from 'lucide-react';
import { useAuth } from '../context/AuthContext';
import { useToast } from '../context/ToastContext';
import { getApiErrorMessage } from '../services/api';

export const LoginPage: React.FC = () => {
  const navigate = useNavigate();
  const { login } = useAuth();
  const { showToast } = useToast();
  const [email, setEmail] = useState('');
  const [password, setPassword] = useState('');
  const [error, setError] = useState('');
  const [loading, setLoading] = useState(false);

  const handleSubmit = async (e: React.FormEvent) => {
    e.preventDefault();
    setError('');
    setLoading(true);
    try {
      const user = await login(email, password);
      showToast(`Welcome back, ${user.full_name || user.email}`, 'success');
      navigate(user.role === 'admin' ? '/admin' : '/overview');
    } catch (err) {
      setError(getApiErrorMessage(err, 'Invalid email or password.'));
    } finally {
      setLoading(false);
    }
  };

  return (
    <div className="min-h-screen bg-[#050B18] flex items-center justify-center px-4 py-12">
      <div className="cyber-card-glow max-w-md w-full p-8 space-y-6">
        <div className="text-center space-y-2">
          <Link to="/" className="inline-flex w-12 h-12 rounded-2xl bg-gradient-to-tr from-blue-600 to-sky-400 items-center justify-center shadow-lg shadow-blue-600/30 mx-auto">
            <Shield className="w-6 h-6 text-white" />
          </Link>
          <h1 className="text-2xl font-extrabold text-white tracking-tight">Sign In to UPI SHIELD</h1>
          <p className="text-xs text-slate-400">
            Access your saved scan history, reports, notifications, and analytics.
          </p>
        </div>

        {error && (
          <div className="p-3 rounded-xl bg-red-950/35 border border-red-500/35 text-red-200 text-xs flex items-start gap-2" role="alert">
            <AlertCircle className="w-4 h-4 text-red-400 shrink-0 mt-0.5" />
            <span>{error}</span>
          </div>
        )}

        <form onSubmit={handleSubmit} className="space-y-4">
          <div>
            <label htmlFor="login-email" className="fintech-label">Email Address</label>
            <div className="relative">
              <Mail className="w-4 h-4 absolute left-3.5 top-1/2 -translate-y-1/2 text-slate-500" />
              <input
                id="login-email"
                type="email"
                value={email}
                onChange={(e) => setEmail(e.target.value)}
                placeholder="you@example.com"
                required
                autoComplete="email"
                className="fintech-input pl-10"
              />
            </div>
          </div>

          <div>
            <div className="flex items-center justify-between mb-1.5">
              <label htmlFor="login-password" className="text-xs font-medium text-slate-300">Password</label>
              <Link to="/forgot-password" className="text-[11px] text-sky-400 hover:underline">
                Forgot password?
              </Link>
            </div>
            <div className="relative">
              <Lock className="w-4 h-4 absolute left-3.5 top-1/2 -translate-y-1/2 text-slate-500" />
              <input
                id="login-password"
                type="password"
                value={password}
                onChange={(e) => setPassword(e.target.value)}
                placeholder="Enter your password"
                required
                autoComplete="current-password"
                className="fintech-input pl-10"
              />
            </div>
          </div>

          <button type="submit" disabled={loading} className="w-full cyber-button-primary py-3">
            {loading ? 'Authenticating...' : 'Sign In'}
          </button>
        </form>

        <div className="p-3.5 rounded-xl bg-[#091326] border border-[#1B3158] text-[11px] text-slate-400 space-y-1">
          <p className="font-semibold text-sky-300">Local Portfolio Accounts (Seeded DB)</p>
          <p className="font-mono">User: user@upishield.demo</p>
          <p className="font-mono">Admin: admin@upishield.demo</p>
          <p className="text-slate-500">Credentials are documented in README.md and verified securely by bcrypt on the server.</p>
        </div>

        <div className="text-center text-xs text-slate-400 space-y-2">
          <p>
            New to UPI SHIELD?{' '}
            <Link to="/register" className="text-sky-400 hover:underline font-semibold">
              Create an account
            </Link>
          </p>
          <p>
            <Link to="/overview" className="text-slate-500 hover:text-slate-300">
              Continue browsing public scanners →
            </Link>
          </p>
        </div>
      </div>
    </div>
  );
};
