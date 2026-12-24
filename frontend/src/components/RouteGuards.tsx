import React from 'react';
import { Link, Navigate, useLocation } from 'react-router-dom';
import { Lock, ShieldAlert } from 'lucide-react';
import { useAuth } from '../context/AuthContext';

export const ProtectedRoute: React.FC<{ children: React.ReactElement }> = ({ children }) => {
  const { isAuthenticated, loading } = useAuth();
  const location = useLocation();

  if (loading) {
    return (
      <div className="py-24 flex flex-col items-center justify-center gap-3 text-slate-400">
        <div className="w-9 h-9 border-2 border-sky-500/20 border-t-sky-400 rounded-full animate-spin" />
        <p className="text-xs font-mono">Verifying session...</p>
      </div>
    );
  }

  if (!isAuthenticated) {
    return <Navigate to="/login" state={{ from: location.pathname }} replace />;
  }
  return children;
};

export const AdminRoute: React.FC<{ children: React.ReactElement }> = ({ children }) => {
  const { isAuthenticated, isAdmin, loading } = useAuth();
  const location = useLocation();

  if (loading) {
    return (
      <div className="py-24 flex flex-col items-center justify-center gap-3 text-slate-400">
        <div className="w-9 h-9 border-2 border-sky-500/20 border-t-sky-400 rounded-full animate-spin" />
        <p className="text-xs font-mono">Checking administrator permissions...</p>
      </div>
    );
  }

  if (!isAuthenticated) {
    return <Navigate to="/login" state={{ from: location.pathname }} replace />;
  }

  if (!isAdmin) {
    return (
      <div className="max-w-lg mx-auto my-16 cyber-card p-8 text-center space-y-4">
        <div className="w-14 h-14 mx-auto rounded-2xl bg-red-500/15 border border-red-500/30 flex items-center justify-center text-red-400">
          <ShieldAlert className="w-7 h-7" />
        </div>
        <h2 className="text-xl font-bold text-white">Administrator Access Required</h2>
        <p className="text-xs text-slate-400 leading-relaxed">
          Your current account does not have administrator privileges to view the Security Operations Console.
        </p>
        <div className="flex justify-center gap-3 pt-2">
          <Link to="/overview" className="cyber-button-secondary">Back to Overview</Link>
          <Link to="/login" className="cyber-button-primary">
            <Lock className="w-3.5 h-3.5" />
            <span>Switch Account</span>
          </Link>
        </div>
      </div>
    );
  }

  return children;
};
