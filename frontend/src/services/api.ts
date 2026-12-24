import axios from 'axios';
import {
  AdminStats,
  AdminUserItem,
  Alert,
  AssistantResponse,
  AuditLogItem,
  AuthResponse,
  FraudIncidentSummary,
  FraudNetworkData,
  FraudReportRecord,
  MessageAnalysisResponse,
  ModelPerformance,
  NotificationItem,
  QRAnalysisResponse,
  ScreenshotAnalysisResponse,
  SuspiciousEntityItem,
  TransactionAnalysisResponse,
  UnifiedRiskResponse,
  UPIAnalysisResponse,
  URLAnalysisResponse,
  User,
} from '../types';

export const API_BASE: string = (import.meta as any).env?.VITE_API_URL || '/api';

const api = axios.create({
  baseURL: API_BASE,
  timeout: 15000,
  withCredentials: true,
  headers: {
    'Content-Type': 'application/json',
  },
});

api.interceptors.request.use((config) => {
  const token = localStorage.getItem('upishield_token');
  if (token) {
    config.headers.Authorization = `Bearer ${token}`;
  }
  return config;
});

api.interceptors.response.use(
  (response) => {
    const contentType = String(response.headers?.['content-type'] || '').toLowerCase();
    const isBlob = response.config?.responseType === 'blob';
    const looksLikeHtml =
      contentType.includes('text/html') ||
      (typeof response.data === 'string' && /^\s*<!doctype html/i.test(response.data));

    if (!isBlob && looksLikeHtml) {
      const err: any = new Error(
        'Backend API is not connected on this deployment (received HTML instead of JSON from /api). Deploy the FastAPI backend and set VITE_API_URL on Vercel.'
      );
      err.isApiMisconfigured = true;
      return Promise.reject(err);
    }
    return response;
  },
  (error) => {
    const status = error?.response?.status;
    const reqUrl = String(error?.config?.url || '');
    const isAuthAttempt = reqUrl.includes('/auth/login') || reqUrl.includes('/auth/register') || reqUrl.includes('/auth/change-password');
    if (status === 401 && !isAuthAttempt && localStorage.getItem('upishield_token')) {
      window.dispatchEvent(new CustomEvent('upishield:unauthorized'));
    }
    return Promise.reject(error);
  }
);

/** Extract a safe, human-readable error message from Axios/FastAPI errors. */
export function getApiErrorMessage(err: any, fallback = 'Request failed. Please check that the backend server is running.'): string {
  if (!err) return fallback;
  if (err?.isApiMisconfigured && typeof err?.message === 'string') return err.message;
  const detail = err?.response?.data?.detail;
  if (typeof detail === 'string' && detail.trim()) return detail;
  if (Array.isArray(detail) && detail.length > 0) {
    return detail.map((d: any) => d?.msg || String(d)).join(' ');
  }
  if (err?.response?.status === 404 && String(err?.config?.url || '').startsWith('/')) {
    return 'Backend API endpoint returned 404. Confirm your FastAPI backend is deployed and VITE_API_URL points to it.';
  }
  if (err?.code === 'ECONNABORTED') return 'Request timed out. The server took too long to respond.';
  if (err?.message === 'Network Error') return 'Unable to reach the backend API. Confirm the server is running and VITE_API_URL is configured.';
  return fallback;
}

export const authApi = {
  login: async (formData: FormData): Promise<AuthResponse> => {
    const res = await api.post('/auth/login', formData, {
      headers: { 'Content-Type': 'application/x-www-form-urlencoded' },
    });
    return res.data;
  },

  loginJson: async (email: string, password: string): Promise<AuthResponse> => {
    const res = await api.post('/auth/login/json', { email, password });
    return res.data;
  },

  register: async (userData: {
    email: string;
    password: string;
    full_name?: string;
    phone_number?: string;
  }): Promise<AuthResponse> => {
    const res = await api.post('/auth/register', userData);
    return res.data;
  },

  logout: async (): Promise<void> => {
    await api.post('/auth/logout');
  },

  forgotPassword: async (email: string): Promise<{ status: string; message: string; dev_reset_token?: string; dev_note?: string }> => {
    const res = await api.post('/auth/forgot-password', { email });
    return res.data;
  },

  resetPassword: async (token: string, new_password: string): Promise<{ status: string; message: string }> => {
    const res = await api.post('/auth/reset-password', { token, new_password });
    return res.data;
  },

  getMe: async (): Promise<User> => {
    const res = await api.get('/auth/me');
    return res.data;
  },

  updateProfile: async (payload: {
    full_name?: string;
    phone_number?: string;
    preferred_language?: 'en' | 'hi' | 'kn';
    notify_high_risk?: boolean;
    notify_report_updates?: boolean;
  }): Promise<User> => {
    const res = await api.patch('/auth/me', payload);
    return res.data;
  },

  changePassword: async (current_password: string, new_password: string): Promise<AuthResponse> => {
    const res = await api.post('/auth/change-password', { current_password, new_password });
    return res.data;
  },
};

export const notificationsApi = {
  list: async (unreadOnly = false): Promise<NotificationItem[]> => {
    const res = await api.get('/notifications', { params: { unread_only: unreadOnly } });
    return res.data;
  },
  markRead: async (id: number): Promise<NotificationItem> => {
    const res = await api.patch(`/notifications/${id}/read`);
    return res.data;
  },
  markAllRead: async (): Promise<void> => {
    await api.post('/notifications/read-all');
  },
};

export const analysisApi = {
  analyzeMessage: async (message: string, language_hint?: string): Promise<MessageAnalysisResponse> => {
    const res = await api.post('/analyze/message', { message, language_hint });
    return res.data;
  },

  analyzeURL: async (url: string): Promise<URLAnalysisResponse> => {
    const res = await api.post('/analyze/url', { url });
    return res.data;
  },

  analyzeUPI: async (upi_id: string): Promise<UPIAnalysisResponse> => {
    const res = await api.post('/analyze/upi', { upi_id });
    return res.data;
  },

  analyzeQR: async (qr_data: string): Promise<QRAnalysisResponse> => {
    const res = await api.post('/analyze/qr', { qr_data });
    return res.data;
  },

  analyzeTransaction: async (data: {
    amount: number;
    time_str?: string;
    hour?: number;
    location?: string;
    recipient_upi: string;
    recipient_name?: string;
    transaction_type?: 'P2P' | 'P2M' | 'COLLECT' | 'QR';
    payment_description?: string;
    is_new_recipient?: boolean;
    device_id?: string;
    device_changed?: boolean;
    transaction_frequency_today?: number;
  }): Promise<TransactionAnalysisResponse> => {
    const res = await api.post('/analyze/transaction', data);
    return res.data;
  },

  extractScreenshotServerOCR: async (file: File): Promise<{
    ocr_available: boolean;
    ocr_engine: string;
    extracted_text: string;
    message?: string;
  }> => {
    const formData = new FormData();
    formData.append('file', file);
    const res = await api.post('/analyze/screenshot/ocr', formData, {
      headers: { 'Content-Type': 'multipart/form-data' },
    });
    return res.data;
  },

  analyzeScreenshotText: async (payload: {
    extracted_text: string;
    source_type: string;
    ocr_engine: string;
    filename?: string;
  }): Promise<ScreenshotAnalysisResponse> => {
    const res = await api.post('/analyze/screenshot', payload);
    return res.data;
  },

  analyzeUnified: async (data: Record<string, any>): Promise<UnifiedRiskResponse> => {
    const res = await api.post('/analyze/unified', data);
    return res.data;
  },
};

export const assistantApi = {
  getStatus: async (): Promise<{ llm_configured: boolean; provider: string; supported_languages: string[]; note: string }> => {
    const res = await api.get('/assistant/status');
    return res.data;
  },
  chat: async (payload: {
    message: string;
    language: 'en' | 'hi' | 'kn';
    scan_context?: Record<string, any>;
    history?: Array<{ role: 'user' | 'assistant'; content: string }>;
  }): Promise<AssistantResponse> => {
    const res = await api.post('/assistant/chat', payload);
    return res.data;
  },
};

export const dashboardApi = {
  getSummary: async (): Promise<any> => {
    const res = await api.get('/dashboard');
    return res.data;
  },
  getAlerts: async (): Promise<Alert[]> => {
    const res = await api.get('/alerts');
    return res.data;
  },
  getScams: async (): Promise<any[]> => {
    const res = await api.get('/scams');
    return res.data;
  },
};

export const historyApi = {
  getScans: async (params: {
    scan_type?: string;
    risk_category?: string;
    search?: string;
    limit?: number;
    offset?: number;
  }): Promise<{ total: number; items: any[] }> => {
    const res = await api.get('/history/scans', { params });
    return res.data;
  },
  deleteScan: async (id: number): Promise<void> => {
    await api.delete(`/history/scans/${id}`);
  },
  getTransactions: async (params: {
    status?: string;
    risk_category?: string;
    search?: string;
    limit?: number;
    offset?: number;
  }): Promise<{ total: number; items: any[] }> => {
    const res = await api.get('/history/transactions', { params });
    return res.data;
  },
  downloadScansCsv: async (): Promise<Blob> => {
    const res = await api.get('/history/scans/export/csv', { responseType: 'blob' });
    return res.data;
  },
};

export const analyticsApi = {
  get: async (params: {
    period: 'daily' | 'weekly' | 'monthly';
    scope: 'all' | 'live' | 'demo' | 'mine';
    scan_type?: string;
    risk_category?: string;
  }): Promise<any> => {
    const res = await api.get('/analytics', { params });
    return res.data;
  },
  exportCsv: async (params: { period: string; scope: string; scan_type?: string; risk_category?: string }): Promise<Blob> => {
    const res = await api.get('/analytics/export/csv', { params, responseType: 'blob' });
    return res.data;
  },
  exportPdf: async (params: { period: string; scope: string; scan_type?: string; risk_category?: string }): Promise<Blob> => {
    const res = await api.get('/analytics/export/pdf', { params, responseType: 'blob' });
    return res.data;
  },
};

export const networkApi = {
  getNetwork: async (): Promise<FraudNetworkData> => {
    const res = await api.get('/fraud-network');
    return res.data;
  },
  getNodeDetails: async (nodeId: string): Promise<any> => {
    const res = await api.get(`/fraud-network/node/${encodeURIComponent(nodeId)}`);
    return res.data;
  },
};

export const reportsApi = {
  submitReport: async (reportData: {
    reported_upi?: string;
    reported_url?: string;
    reported_phone?: string;
    scam_message?: string;
    transaction_ref?: string;
    amount_lost: number;
    scam_type: string;
    description?: string;
    screenshot_name?: string;
  }): Promise<FraudIncidentSummary> => {
    const res = await api.post('/reports', reportData);
    return res.data;
  },
  submitWithEvidence: async (formData: FormData): Promise<FraudIncidentSummary> => {
    const res = await api.post('/reports/with-evidence', formData, {
      headers: { 'Content-Type': 'multipart/form-data' },
    });
    return res.data;
  },
  getMine: async (): Promise<FraudReportRecord[]> => {
    const res = await api.get('/reports/mine');
    return res.data;
  },
  track: async (incidentId: string): Promise<any> => {
    const res = await api.get(`/reports/track/${encodeURIComponent(incidentId)}`);
    return res.data;
  },
  getReports: async (): Promise<FraudReportRecord[]> => {
    const res = await api.get('/reports');
    return res.data;
  },
};

export const adminApi = {
  getStatistics: async (): Promise<AdminStats> => {
    const res = await api.get('/admin/statistics');
    return res.data;
  },
  getUsers: async (params?: { search?: string; role?: string; include_demo?: boolean }): Promise<AdminUserItem[]> => {
    const res = await api.get('/admin/users', { params });
    return res.data;
  },
  updateUserStatus: async (userId: number, is_active: boolean): Promise<AdminUserItem> => {
    const res = await api.patch(`/admin/users/${userId}/status`, { is_active });
    return res.data;
  },
  getReports: async (params?: { status?: string; search?: string }): Promise<FraudReportRecord[]> => {
    const res = await api.get('/admin/reports', { params });
    return res.data;
  },
  reviewReport: async (reportId: number, payload: { status: string; verification_status: string; admin_notes?: string }): Promise<FraudReportRecord> => {
    const res = await api.patch(`/admin/reports/${reportId}`, payload);
    return res.data;
  },
  getEntities: async (params?: { entity_type?: string; search?: string }): Promise<SuspiciousEntityItem[]> => {
    const res = await api.get('/admin/entities', { params });
    return res.data;
  },
  addEntity: async (payload: { entity_type: string; entity_value: string; risk_score: number; verification_status: string; notes?: string }): Promise<SuspiciousEntityItem> => {
    const res = await api.post('/admin/entities', payload);
    return res.data;
  },
  updateEntity: async (id: number, payload: { entity_type: string; entity_value: string; risk_score: number; verification_status: string; notes?: string }): Promise<SuspiciousEntityItem> => {
    const res = await api.patch(`/admin/entities/${id}`, payload);
    return res.data;
  },
  deleteEntity: async (id: number): Promise<void> => {
    await api.delete(`/admin/entities/${id}`);
  },
  getModelMetrics: async (): Promise<ModelPerformance> => {
    const res = await api.get('/admin/models');
    return res.data;
  },
  getModelVersions: async (): Promise<any[]> => {
    const res = await api.get('/admin/model-versions');
    return res.data;
  },
  retrainModels: async (): Promise<any> => {
    const res = await api.post('/admin/retrain');
    return res.data;
  },
  getAuditLogs: async (action?: string): Promise<AuditLogItem[]> => {
    const res = await api.get('/admin/audit-logs', { params: action ? { action } : undefined });
    return res.data;
  },
  getSystemHealth: async (): Promise<any> => {
    const res = await api.get('/admin/health');
    return res.data;
  },
};

export function triggerBlobDownload(blob: Blob, filename: string) {
  const url = URL.createObjectURL(blob);
  const a = document.createElement('a');
  a.href = url;
  a.download = filename;
  document.body.appendChild(a);
  a.click();
  a.remove();
  setTimeout(() => URL.revokeObjectURL(url), 1000);
}

export default api;
