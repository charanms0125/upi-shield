import React, { Suspense, lazy } from 'react';
import { BrowserRouter, Navigate, Route, Routes } from 'react-router-dom';
import { AuthProvider } from './context/AuthContext';
import { DemoProvider } from './context/DemoContext';
import { ToastProvider } from './context/ToastContext';
import { AppShell } from './components/AppShell';
import { ErrorBoundary } from './components/ErrorBoundary';
import { AdminRoute, ProtectedRoute } from './components/RouteGuards';

// Code-split routes to optimize bundle size on Vercel
const LandingPage = lazy(() => import('./pages/LandingPage').then((m) => ({ default: m.LandingPage })));
const DashboardPage = lazy(() => import('./pages/DashboardPage').then((m) => ({ default: m.DashboardPage })));
const ScannerPage = lazy(() => import('./pages/ScannerPage').then((m) => ({ default: m.ScannerPage })));
const AnalyzeMessagePage = lazy(() => import('./pages/AnalyzeMessagePage').then((m) => ({ default: m.AnalyzeMessagePage })));
const ScanQrPage = lazy(() => import('./pages/ScanQrPage').then((m) => ({ default: m.ScanQrPage })));
const CheckUpiPage = lazy(() => import('./pages/CheckUpiPage').then((m) => ({ default: m.CheckUpiPage })));
const CheckUrlPage = lazy(() => import('./pages/CheckUrlPage').then((m) => ({ default: m.CheckUrlPage })));
const TransactionAnalysisPage = lazy(() => import('./pages/TransactionAnalysisPage').then((m) => ({ default: m.TransactionAnalysisPage })));
const ScreenshotAnalyzerPage = lazy(() => import('./pages/ScreenshotAnalyzerPage').then((m) => ({ default: m.ScreenshotAnalyzerPage })));
const HistoryPage = lazy(() => import('./pages/HistoryPage').then((m) => ({ default: m.HistoryPage })));
const AnalyticsPage = lazy(() => import('./pages/AnalyticsPage').then((m) => ({ default: m.AnalyticsPage })));
const AssistantPage = lazy(() => import('./pages/AssistantPage').then((m) => ({ default: m.AssistantPage })));
const FraudNetworkPage = lazy(() => import('./pages/FraudNetworkPage').then((m) => ({ default: m.FraudNetworkPage })));
const ScamSimulatorPage = lazy(() => import('./pages/ScamSimulatorPage').then((m) => ({ default: m.ScamSimulatorPage })));
const ReportFraudPage = lazy(() => import('./pages/ReportFraudPage').then((m) => ({ default: m.ReportFraudPage })));
const SettingsPage = lazy(() => import('./pages/SettingsPage').then((m) => ({ default: m.SettingsPage })));
const AdminPage = lazy(() => import('./pages/AdminPage').then((m) => ({ default: m.AdminPage })));
const LoginPage = lazy(() => import('./pages/LoginPage').then((m) => ({ default: m.LoginPage })));
const RegisterPage = lazy(() => import('./pages/RegisterPage').then((m) => ({ default: m.RegisterPage })));
const ForgotPasswordPage = lazy(() => import('./pages/ForgotPasswordPage').then((m) => ({ default: m.ForgotPasswordPage })));
const ResetPasswordPage = lazy(() => import('./pages/ResetPasswordPage').then((m) => ({ default: m.ResetPasswordPage })));

const PageLoader = () => (
  <div className="min-h-[60vh] flex flex-col items-center justify-center gap-3 text-slate-400">
    <div className="w-10 h-10 border-4 border-sky-500/20 border-t-sky-400 rounded-full animate-spin" />
    <span className="text-xs font-mono">Loading module...</span>
  </div>
);

export const App: React.FC = () => {
  return (
    <ErrorBoundary>
      <BrowserRouter>
      <ToastProvider>
        <AuthProvider>
          <DemoProvider>
            <Suspense fallback={<PageLoader />}>
              <Routes>
                {/* Public Standalone Pages */}
                <Route path="/" element={<LandingPage />} />
                <Route path="/login" element={<LoginPage />} />
                <Route path="/register" element={<RegisterPage />} />
                <Route path="/forgot-password" element={<ForgotPasswordPage />} />
                <Route path="/reset-password" element={<ResetPasswordPage />} />

                {/* Sidebar Application Shell */}
                <Route path="/overview" element={<AppShell><DashboardPage /></AppShell>} />
                <Route path="/dashboard" element={<AppShell><DashboardPage /></AppShell>} />
                <Route path="/scanner" element={<AppShell><ScannerPage /></AppShell>} />
                <Route path="/analyze-message" element={<AppShell><AnalyzeMessagePage /></AppShell>} />
                <Route path="/scan-qr" element={<AppShell><ScanQrPage /></AppShell>} />
                <Route path="/check-upi" element={<AppShell><CheckUpiPage /></AppShell>} />
                <Route path="/check-url" element={<AppShell><CheckUrlPage /></AppShell>} />
                <Route path="/transaction-analysis" element={<AppShell><TransactionAnalysisPage /></AppShell>} />
                <Route path="/screenshot-analyzer" element={<AppShell><ScreenshotAnalyzerPage /></AppShell>} />
                <Route path="/analytics" element={<AppShell><AnalyticsPage /></AppShell>} />
                <Route path="/assistant" element={<AppShell><AssistantPage /></AppShell>} />
                <Route path="/fraud-network" element={<AppShell><FraudNetworkPage /></AppShell>} />
                <Route path="/simulator" element={<AppShell><ScamSimulatorPage /></AppShell>} />
                <Route path="/report-fraud" element={<AppShell><ReportFraudPage /></AppShell>} />

                {/* Authenticated User Routes */}
                <Route
                  path="/history"
                  element={
                    <ProtectedRoute>
                      <AppShell><HistoryPage /></AppShell>
                    </ProtectedRoute>
                  }
                />
                <Route
                  path="/settings"
                  element={
                    <ProtectedRoute>
                      <AppShell><SettingsPage /></AppShell>
                    </ProtectedRoute>
                  }
                />

                {/* Protected Administrator Route */}
                <Route
                  path="/admin"
                  element={
                    <AdminRoute>
                      <AppShell><AdminPage /></AppShell>
                    </AdminRoute>
                  }
                />

                <Route path="*" element={<Navigate to="/" replace />} />
              </Routes>
            </Suspense>
          </DemoProvider>
        </AuthProvider>
      </ToastProvider>
    </BrowserRouter>
    </ErrorBoundary>
  );
};

export default App;
