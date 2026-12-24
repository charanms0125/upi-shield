import React, { useEffect, useState } from 'react';
import { Link, useLocation, useNavigate } from 'react-router-dom';
import {
  AlertOctagon,
  BarChart3,
  Bell,
  Bot,
  CreditCard,
  FileWarning,
  History,
  Image as ImageIcon,
  LayoutDashboard,
  Link2,
  LogIn,
  LogOut,
  Menu,
  Network,
  QrCode,
  ScanSearch,
  Settings,
  Shield,
  ShieldCheck,
  Sparkles,
  User as UserIcon,
  X,
} from 'lucide-react';
import { useAuth } from '../context/AuthContext';
import { DEMO_SCENARIOS, useDemo } from '../context/DemoContext';
import { notificationsApi } from '../services/api';
import { NotificationItem } from '../types';
import { SimulatedPaymentModal } from './SimulatedPaymentModal';
import { Footer } from './Footer';

const PRIMARY_NAV = [
  { to: '/overview', aliases: ['/dashboard'], label: 'Overview', icon: LayoutDashboard },
  { to: '/scanner', aliases: ['/analyze-message', '/check-upi', '/transaction-analysis'], label: 'AI Fraud Scanner', icon: ScanSearch },
  { to: '/scan-qr', label: 'QR Code Scanner', icon: QrCode },
  { to: '/check-url', label: 'URL Security Checker', icon: Link2 },
  { to: '/screenshot-analyzer', label: 'Screenshot Analyzer', icon: ImageIcon },
  { to: '/history', label: 'Transaction History', icon: History },
  { to: '/analytics', label: 'Fraud Analytics', icon: BarChart3 },
  { to: '/assistant', label: 'AI Security Assistant', icon: Bot },
  { to: '/report-fraud', label: 'Report Fraud', icon: FileWarning },
  { to: '/settings', label: 'Settings', icon: Settings },
];

const LAB_NAV = [
  { to: '/fraud-network', label: 'Fraud Network Graph', icon: Network },
  { to: '/simulator', label: 'Scam Simulator', icon: AlertOctagon },
];

export const AppShell: React.FC<{ children: React.ReactNode }> = ({ children }) => {
  const location = useLocation();
  const navigate = useNavigate();
  const { user, isAuthenticated, isAdmin, logout } = useAuth();
  const { activateScenario } = useDemo();
  const [sidebarOpen, setSidebarOpen] = useState(false);
  const [paymentModalOpen, setPaymentModalOpen] = useState(false);
  const [demoMenuOpen, setDemoMenuOpen] = useState(false);
  const [notifOpen, setNotifOpen] = useState(false);
  const [notifications, setNotifications] = useState<NotificationItem[]>([]);

  useEffect(() => {
    setSidebarOpen(false);
  }, [location.pathname]);

  useEffect(() => {
    if (!isAuthenticated) {
      setNotifications([]);
      return;
    }
    notificationsApi
      .list()
      .then(setNotifications)
      .catch(() => setNotifications([]));
  }, [isAuthenticated, location.pathname]);

  const unreadCount = notifications.filter((n) => !n.is_read).length;

  const isActivePath = (to: string, aliases?: string[]) => {
    if (location.pathname === to) return true;
    return aliases ? aliases.includes(location.pathname) : false;
  };

  const handleMarkAllRead = async () => {
    try {
      await notificationsApi.markAllRead();
      setNotifications((prev) => prev.map((n) => ({ ...n, is_read: true })));
    } catch {
      // ignore quietly
    }
  };

  const handleLogout = async () => {
    await logout();
    navigate('/login');
  };

  const SidebarContent = (
    <div className="flex flex-col h-full bg-[#091326] border-r border-[#1B3158]/70">
      {/* Brand */}
      <div className="h-16 px-5 flex items-center justify-between border-b border-[#1B3158]/60 shrink-0">
        <Link to="/" className="flex items-center gap-2.5 group">
          <div className="w-9 h-9 rounded-xl bg-gradient-to-tr from-blue-600 to-sky-400 flex items-center justify-center shadow-lg shadow-blue-600/30 group-hover:scale-105 transition-transform">
            <Shield className="w-5 h-5 text-white" />
          </div>
          <div>
            <div className="flex items-center gap-1.5 font-extrabold text-white text-sm tracking-tight">
              <span>UPI SHIELD</span>
              <span className="text-[9px] font-mono px-1.5 py-0.5 rounded bg-sky-500/20 text-sky-300 border border-sky-400/30">
                v2.0
              </span>
            </div>
            <p className="text-[10px] text-slate-400">Payment Cybersecurity</p>
          </div>
        </Link>
        <button
          type="button"
          onClick={() => setSidebarOpen(false)}
          className="lg:hidden p-1.5 rounded-lg text-slate-400 hover:text-white hover:bg-[#112344]"
          aria-label="Close navigation menu"
        >
          <X className="w-5 h-5" />
        </button>
      </div>

      {/* Navigation Links */}
      <nav aria-label="Primary navigation" className="flex-1 overflow-y-auto px-3 py-4 space-y-6">
        <div>
          <p className="px-3 mb-2 text-[10px] font-semibold uppercase tracking-wider text-slate-500">
            Security Platform
          </p>
          <div className="space-y-0.5">
            {PRIMARY_NAV.map((item) => {
              const Icon = item.icon;
              const active = isActivePath(item.to, item.aliases);
              return (
                <Link
                  key={item.to}
                  to={item.to}
                  className={`flex items-center gap-3 px-3 py-2.5 rounded-xl text-xs font-medium transition-all ${
                    active
                      ? 'bg-gradient-to-r from-blue-600/25 to-sky-500/10 text-sky-300 border border-sky-400/30 shadow-sm'
                      : 'text-slate-300 hover:text-white hover:bg-[#112344]/70 border border-transparent'
                  }`}
                >
                  <Icon className={`w-4 h-4 shrink-0 ${active ? 'text-sky-400' : 'text-slate-400'}`} />
                  <span className="truncate">{item.label}</span>
                </Link>
              );
            })}
          </div>
        </div>

        <div>
          <p className="px-3 mb-2 text-[10px] font-semibold uppercase tracking-wider text-slate-500">
            Interactive Lab
          </p>
          <div className="space-y-0.5">
            {LAB_NAV.map((item) => {
              const Icon = item.icon;
              const active = location.pathname === item.to;
              return (
                <Link
                  key={item.to}
                  to={item.to}
                  className={`flex items-center gap-3 px-3 py-2 rounded-xl text-xs font-medium transition-all ${
                    active
                      ? 'bg-blue-600/20 text-sky-300 border border-sky-400/30'
                      : 'text-slate-400 hover:text-white hover:bg-[#112344]/70 border border-transparent'
                  }`}
                >
                  <Icon className="w-4 h-4 shrink-0" />
                  <span className="truncate">{item.label}</span>
                </Link>
              );
            })}
          </div>
        </div>

        {/* Protected Admin Navigation — visible strictly to authorized admins */}
        {isAdmin && (
          <div className="pt-2 border-t border-[#1B3158]/60">
            <p className="px-3 mb-2 text-[10px] font-semibold uppercase tracking-wider text-sky-400 flex items-center gap-1.5">
              <ShieldCheck className="w-3 h-3" />
              <span>Administrator</span>
            </p>
            <Link
              to="/admin"
              className={`flex items-center gap-3 px-3 py-2.5 rounded-xl text-xs font-semibold transition-all ${
                location.pathname.startsWith('/admin')
                  ? 'bg-sky-500/20 text-sky-200 border border-sky-400/40'
                  : 'text-sky-300/90 hover:text-white hover:bg-sky-500/10 border border-sky-500/20'
              }`}
            >
              <ShieldCheck className="w-4 h-4 shrink-0 text-sky-400" />
              <span>Admin Console</span>
            </Link>
          </div>
        )}
      </nav>

      {/* Bottom User Card */}
      <div className="p-3 border-t border-[#1B3158]/60 shrink-0">
        {isAuthenticated && user ? (
          <div className="p-2.5 rounded-xl bg-[#0D1B34] border border-[#1B3158] flex items-center justify-between gap-2">
            <div className="flex items-center gap-2.5 min-w-0">
              <div className="w-8 h-8 rounded-lg bg-blue-600/25 border border-sky-400/30 flex items-center justify-center text-sky-300 shrink-0">
                <UserIcon className="w-4 h-4" />
              </div>
              <div className="min-w-0">
                <p className="text-xs font-semibold text-white truncate">{user.full_name || user.email}</p>
                <p className="text-[10px] font-mono uppercase text-sky-400">{user.role}</p>
              </div>
            </div>
            <button
              type="button"
              onClick={handleLogout}
              className="p-1.5 rounded-lg text-slate-400 hover:text-red-300 hover:bg-red-500/10"
              title="Sign Out"
              aria-label="Sign out"
            >
              <LogOut className="w-4 h-4" />
            </button>
          </div>
        ) : (
          <Link
            to="/login"
            className="w-full cyber-button-primary py-2.5 text-xs"
          >
            <LogIn className="w-4 h-4" />
            <span>Sign In / Register</span>
          </Link>
        )}
      </div>
    </div>
  );

  return (
    <div className="min-h-screen flex bg-[#050B18] text-slate-100">
      {/* Desktop Sidebar */}
      <aside className="hidden lg:block w-64 shrink-0 sticky top-0 h-screen z-30">
        {SidebarContent}
      </aside>

      {/* Mobile Drawer */}
      {sidebarOpen && (
        <div className="fixed inset-0 z-50 lg:hidden flex">
          <div
            className="fixed inset-0 bg-black/70 backdrop-blur-sm"
            onClick={() => setSidebarOpen(false)}
          />
          <aside className="relative w-72 max-w-[85vw] h-full z-10 shadow-2xl">
            {SidebarContent}
          </aside>
        </div>
      )}

      {/* Main Content Area */}
      <div className="flex-1 flex flex-col min-w-0">
        {/* Top Utility Header */}
        <header className="sticky top-0 z-20 h-16 bg-[#071022]/85 backdrop-blur-md border-b border-[#1B3158]/70 px-4 sm:px-6 flex items-center justify-between gap-3">
          <div className="flex items-center gap-3 min-w-0">
            <button
              type="button"
              onClick={() => setSidebarOpen(true)}
              className="lg:hidden p-2 rounded-xl bg-[#0D1B34] border border-[#1B3158] text-slate-300 hover:text-white"
              aria-label="Open navigation menu"
            >
              <Menu className="w-5 h-5" />
            </button>
            <Link to="/" className="lg:hidden font-extrabold text-sm text-white flex items-center gap-1.5">
              <Shield className="w-4 h-4 text-sky-400" />
              <span>UPI SHIELD</span>
            </Link>
            <span className="hidden sm:inline-flex items-center gap-1.5 px-2.5 py-1 rounded-full bg-emerald-500/10 border border-emerald-500/25 text-emerald-300 text-[11px] font-medium">
              <span className="w-1.5 h-1.5 rounded-full bg-emerald-400 animate-pulse" />
              Portfolio Environment • No Real Money
            </span>
          </div>

          <div className="flex items-center gap-2">
            {/* Demo Quick-Run Scenarios Popover */}
            <div className="relative">
              <button
                type="button"
                onClick={() => {
                  setDemoMenuOpen((v) => !v);
                  setNotifOpen(false);
                }}
                className="cyber-button-secondary px-3 py-1.5 text-xs"
              >
                <Sparkles className="w-3.5 h-3.5 text-sky-400" />
                <span className="hidden sm:inline">Demo Scenarios</span>
              </button>
              {demoMenuOpen && (
                <div className="absolute right-0 mt-2 w-72 cyber-card p-2 z-50 space-y-1 animate-fade-in">
                  <p className="px-2.5 py-1 text-[10px] font-mono uppercase text-sky-400">
                    Quick-Test Scenarios
                  </p>
                  {DEMO_SCENARIOS.map((sc) => (
                    <button
                      key={sc.id}
                      type="button"
                      onClick={() => {
                        setDemoMenuOpen(false);
                        activateScenario(sc.id);
                      }}
                      className="w-full text-left px-2.5 py-2 rounded-lg hover:bg-[#112344] transition-colors"
                    >
                      <div className="text-xs font-semibold text-white">{sc.badge}</div>
                      <div className="text-[11px] text-slate-400 line-clamp-1">{sc.description}</div>
                    </button>
                  ))}
                </div>
              )}
            </div>

            <button
              type="button"
              onClick={() => setPaymentModalOpen(true)}
              className="cyber-button-secondary px-3 py-1.5 text-xs"
              title="Open Pre-Payment Safety Simulator"
            >
              <CreditCard className="w-3.5 h-3.5 text-sky-400" />
              <span className="hidden md:inline">Simulate Payment</span>
            </button>

            {/* Notifications Bell */}
            {isAuthenticated && (
              <div className="relative">
                <button
                  type="button"
                  onClick={() => {
                    setNotifOpen((v) => !v);
                    setDemoMenuOpen(false);
                  }}
                  className="relative p-2 rounded-xl bg-[#112344] border border-[#274375] text-slate-200 hover:text-white"
                  aria-label="Notifications"
                >
                  <Bell className="w-4 h-4" />
                  {unreadCount > 0 && (
                    <span className="absolute -top-1 -right-1 min-w-[16px] h-4 px-1 rounded-full bg-red-500 text-[10px] font-bold text-white flex items-center justify-center">
                      {unreadCount}
                    </span>
                  )}
                </button>
                {notifOpen && (
                  <div className="absolute right-0 mt-2 w-80 max-w-[90vw] cyber-card p-3 z-50 space-y-2 animate-fade-in">
                    <div className="flex items-center justify-between border-b border-[#1B3158] pb-2">
                      <span className="text-xs font-semibold text-white">Notifications</span>
                      {unreadCount > 0 && (
                        <button
                          type="button"
                          onClick={handleMarkAllRead}
                          className="text-[11px] text-sky-400 hover:underline"
                        >
                          Mark all read
                        </button>
                      )}
                    </div>
                    <div className="max-h-64 overflow-y-auto space-y-1.5">
                      {notifications.length === 0 ? (
                        <p className="text-xs text-slate-400 py-4 text-center">No notifications yet.</p>
                      ) : (
                        notifications.slice(0, 8).map((n) => (
                          <div
                            key={n.id}
                            className={`p-2.5 rounded-lg border text-xs ${
                              n.is_read
                                ? 'bg-[#091326]/60 border-[#1B3158]/50 text-slate-400'
                                : 'bg-blue-950/40 border-sky-500/30 text-slate-200'
                            }`}
                          >
                            <div className="font-semibold text-white">{n.title}</div>
                            <p className="text-[11px] mt-0.5 leading-relaxed">{n.message}</p>
                          </div>
                        ))
                      )}
                    </div>
                  </div>
                )}
              </div>
            )}

            <Link
              to="/report-fraud"
              className="cyber-button-danger px-3 py-1.5 text-xs font-bold shrink-0"
            >
              <span>1930 Help</span>
            </Link>
          </div>
        </header>

        {/* Page Body */}
        <main className="flex-1 w-full max-w-[1400px] mx-auto px-4 sm:px-6 lg:px-8 py-6">
          {children}
        </main>

        <Footer />
      </div>

      <SimulatedPaymentModal
        isOpen={paymentModalOpen}
        onClose={() => setPaymentModalOpen(false)}
      />
    </div>
  );
};
