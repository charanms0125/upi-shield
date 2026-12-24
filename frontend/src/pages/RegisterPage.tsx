import React, { useState } from 'react';
import { Link, useNavigate } from 'react-router-dom';
import { AlertCircle, Lock, Mail, Phone, Shield, User } from 'lucide-react';
import { useAuth } from '../context/AuthContext';
import { useToast } from '../context/ToastContext';
import { getApiErrorMessage } from '../services/api';

export const RegisterPage: React.FC = () => {
  const navigate = useNavigate();
  const { register } = useAuth();
  const { showToast } = useToast();
  const [fullName, setFullName] = useState('');
  const [email, setEmail] = useState('');
  const [phoneNumber, setPhoneNumber] = useState('');
  const [password, setPassword] = useState('');
  const [error, setError] = useState('');
  const [loading, setLoading] = useState(false);

  const handleSubmit = async (e: React.FormEvent) => {
    e.preventDefault();
    setError('');
    setLoading(true);
    try {
      await register({
        email: email.trim().toLowerCase(),
        password,
        full_name: fullName.trim(),
        phone_number: phoneNumber.trim() || undefined,
      });
      showToast('Account created successfully!', 'success');
      navigate('/overview');
    } catch (err) {
      setError(getApiErrorMessage(err, 'Unable to create account.'));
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
          <h1 className="text-2xl font-extrabold text-white tracking-tight">Create Account</h1>
          <p className="text-xs text-slate-400">
            Save your scan history, track submitted reports, and receive risk alerts.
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
            <label htmlFor="reg-name" className="fintech-label">Full Name</label>
            <div className="relative">
              <User className="w-4 h-4 absolute left-3.5 top-1/2 -translate-y-1/2 text-slate-500" />
              <input id="reg-name" type="text" value={fullName} onChange={(e) => setFullName(e.target.value)} required className="fintech-input pl-10" placeholder="Your name" />
            </div>
          </div>

          <div>
            <label htmlFor="reg-email" className="fintech-label">Email Address</label>
            <div className="relative">
              <Mail className="w-4 h-4 absolute left-3.5 top-1/2 -translate-y-1/2 text-slate-500" />
              <input id="reg-email" type="email" value={email} onChange={(e) => setEmail(e.target.value)} required autoComplete="email" className="fintech-input pl-10" placeholder="you@example.com" />
            </div>
          </div>

          <div>
            <label htmlFor="reg-phone" className="fintech-label">Phone Number (optional)</label>
            <div className="relative">
              <Phone className="w-4 h-4 absolute left-3.5 top-1/2 -translate-y-1/2 text-slate-500" />
              <input id="reg-phone" type="tel" value={phoneNumber} onChange={(e) => setPhoneNumber(e.target.value)} className="fintech-input pl-10" placeholder="+91 98765 43210" />
            </div>
          </div>

          <div>
            <label htmlFor="reg-password" className="fintech-label">Password</label>
            <div className="relative">
              <Lock className="w-4 h-4 absolute left-3.5 top-1/2 -translate-y-1/2 text-slate-500" />
              <input id="reg-password" type="password" value={password} onChange={(e) => setPassword(e.target.value)} required minLength={8} maxLength={72} autoComplete="new-password" className="fintech-input pl-10" placeholder="Min 8 chars, upper, lower & number" />
            </div>
            <p className="text-[11px] text-slate-500 mt-1">
              Hashed securely with bcrypt. All public sign-ups receive standard user role.
            </p>
          </div>

          <button type="submit" disabled={loading} className="w-full cyber-button-primary py-3">
            {loading ? 'Creating Account...' : 'Create Account'}
          </button>
        </form>

        <p className="text-center text-xs text-slate-400">
          Already have an account?{' '}
          <Link to="/login" className="text-sky-400 hover:underline font-semibold">Sign In</Link>
        </p>
      </div>
    </div>
  );
};
