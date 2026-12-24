export type RiskCategory = 'LOW' | 'SUSPICIOUS' | 'HIGH' | 'CRITICAL';

export interface User {
  id: number;
  email: string;
  full_name?: string;
  phone_number?: string;
  role: 'user' | 'admin';
  is_active: boolean;
  preferred_language?: 'en' | 'hi' | 'kn';
  notify_high_risk?: boolean;
  notify_report_updates?: boolean;
  is_demo?: boolean;
  last_login_at?: string;
  created_at: string;
}

export interface AuthResponse {
  access_token: string;
  token_type: string;
  user: User;
}

export interface NotificationItem {
  id: number;
  title: string;
  message: string;
  severity: string;
  related_type?: string;
  related_id?: string;
  is_read: boolean;
  created_at: string;
}

export interface MessageAnalysisResponse {
  risk_score: number;
  category: RiskCategory;
  confidence: number;
  scam_type: string;
  detected_language: string;
  language_display: string;
  indicators: string[];
  feature_contributions: Record<string, number>;
  explanation?: string;
  recommendation: string;
  safe_to_proceed: boolean;
  model_version?: string;
  analysis_mode?: string;
  analyzed_at?: string;
  credential_warning?: string;
  assessment_id?: number;
}

export interface URLAnalysisResponse {
  url: string;
  domain: string;
  is_https: boolean;
  is_shortener?: boolean;
  is_lookalike?: boolean;
  risk_score: number;
  category: RiskCategory;
  confidence: number;
  warnings: string[];
  brand_impersonation?: string;
  domain_reputation?: string;
  feature_contributions: Record<string, number>;
  explanation?: string;
  recommendation: string;
  model_version?: string;
  analysis_mode?: string;
  analyzed_at?: string;
  assessment_id?: number;
}

export interface UPIAnalysisResponse {
  upi_id: string;
  handle: string;
  display_name?: string;
  risk_score: number;
  category: RiskCategory;
  status: 'LOW_RISK' | 'SAFE' | 'SUSPICIOUS' | 'HIGH_RISK';
  report_count: number;
  connected_entities_count: number;
  is_verified_merchant: boolean;
  suspicious_patterns: string[];
  feature_contributions: Record<string, number>;
  explanation?: string;
  recommendation: string;
  model_version?: string;
  analysis_mode?: string;
  analyzed_at?: string;
  assessment_id?: number;
}

export interface QRAnalysisResponse {
  raw_payload: string;
  is_valid_upi_qr: boolean;
  payee_upi?: string;
  payee_name?: string;
  amount?: number;
  currency: string;
  transaction_ref?: string;
  decoded_params?: Record<string, string>;
  risk_score: number;
  category: RiskCategory;
  reasons: string[];
  feature_contributions: Record<string, number>;
  explanation?: string;
  recommendation: string;
  safe_to_proceed: boolean;
  model_version?: string;
  analysis_mode?: string;
  analyzed_at?: string;
  safety_notice?: string;
  assessment_id?: number;
}

export interface TransactionAnalysisResponse {
  risk_score: number;
  category: RiskCategory;
  confidence: number;
  amount_anomaly_pct: number;
  time_anomaly_pct: number;
  recipient_novelty_pct: number;
  location_anomaly_pct: number;
  device_anomaly_pct: number;
  isolation_forest_score: number;
  indicators: string[];
  feature_contributions: Record<string, number>;
  explanation?: string;
  recommendation: string;
  safe_to_proceed: boolean;
  model_version?: string;
  analysis_mode?: string;
  analyzed_at?: string;
  assessment_id?: number;
}

export interface ScreenshotAnalysisResponse {
  extracted_text: string;
  source_type: string;
  ocr_engine: string;
  ocr_status: string;
  risk_score: number;
  category: RiskCategory;
  confidence: number;
  scam_type: string;
  detected_language: string;
  language_display: string;
  indicators: string[];
  matched_keywords: string[];
  impersonation_signals: string[];
  feature_contributions: Record<string, number>;
  explanation: string;
  recommendation: string;
  safe_to_proceed: boolean;
  model_version: string;
  analysis_mode: string;
  analyzed_at: string;
  verification_disclaimer: string;
  credential_warning?: string;
  assessment_id?: number;
}

export interface UnifiedRiskResponse {
  overall_risk_score: number;
  category: RiskCategory;
  confidence: number;
  scam_type: string;
  component_scores: Record<string, number>;
  feature_contributions: Record<string, number>;
  all_indicators: string[];
  explanation?: string;
  recommended_action: string;
  safe_to_proceed: boolean;
  model_version?: string;
  analysis_mode?: string;
  analyzed_at?: string;
}

export interface AssistantResponse {
  reply: string;
  language: string;
  mode: string;
  provider_label: string;
  safety_notice: string;
  timestamp: string;
}

export interface Alert {
  id: number;
  severity: 'CRITICAL' | 'HIGH' | 'MEDIUM' | 'LOW';
  title: string;
  description: string;
  related_entity?: string;
  timestamp: string;
}

export interface FraudNetworkNode {
  id: string;
  label: string;
  type: 'USER' | 'UPI' | 'ACCOUNT' | 'PHONE';
  risk_score: number;
  risk_category: RiskCategory;
  report_count: number;
  details?: {
    total_connections: number;
    connected_nodes: string[];
    in_degree: number;
    out_degree: number;
  };
}

export interface FraudNetworkEdge {
  source: string;
  target: string;
  relation: string;
  risk_weight: number;
}

export interface FraudNetworkData {
  nodes: FraudNetworkNode[];
  edges: FraudNetworkEdge[];
  total_nodes: number;
  total_edges: number;
  suspicious_clusters_count: number;
  data_source?: string;
}

export interface FraudIncidentSummary {
  incident_id: string;
  status: string;
  verification_status: string;
  is_duplicate: boolean;
  duplicate_of_incident_id?: string;
  amount_lost: number;
  reported_upi?: string;
  reported_url?: string;
  reported_phone?: string;
  transaction_ref?: string;
  scam_type: string;
  risk_category: string;
  description?: string;
  evidence_filename?: string;
  created_at: string;
  official_1930_advisory: string;
  cybercrime_portal_link: string;
  recommended_immediate_steps: string[];
  disclaimer?: string;
}

export interface FraudReportRecord {
  id: number;
  incident_id: string;
  reported_upi?: string;
  reported_url?: string;
  reported_phone?: string;
  scam_message?: string;
  transaction_ref?: string;
  amount_lost: number;
  scam_type: string;
  description?: string;
  evidence_filename?: string;
  duplicate_of_id?: number;
  status: string;
  verification_status: string;
  admin_notes?: string;
  is_demo: boolean;
  created_at: string;
}

export interface AdminStats {
  total_users: number;
  total_transactions_protected: number;
  live_transactions: number;
  demo_transactions: number;
  scans_performed: number;
  live_scans: number;
  demo_scans: number;
  threats_detected: number;
  pending_reports: number;
  blocked_suspicious_count: number;
  protected_volume_inr: number;
  active_risk_level: string;
  scam_category_distribution: Record<string, number>;
  risk_score_distribution: Record<string, number>;
  daily_trends: Array<{
    date: string;
    total_scans: number;
    threats_detected: number;
    blocked_count: number;
  }>;
  top_suspicious_upis: Array<{
    upi_id: string;
    risk_score: number;
    report_count: number;
    connected_entities: number;
    status: string;
  }>;
  geo_distribution: Array<{
    region: string;
    incidents: number;
    pct: number;
  }>;
  data_notice?: string;
}

export interface ModelPerformance {
  version?: string;
  model_name: string;
  model_type: string;
  accuracy: number;
  precision: number;
  recall: number;
  f1_score: number;
  cv_f1_mean?: number;
  cv_f1_std?: number;
  roc_auc?: number;
  confusion_matrix: {
    tn: number;
    fp: number;
    fn: number;
    tp: number;
  };
  training_sample_count: number;
  anomaly_model?: {
    version: string;
    algorithm: string;
    accuracy: number;
    precision: number;
    recall: number;
    f1_score: number;
    roc_auc: number;
    training_sample_count: number;
    test_sample_count: number;
  };
  calibration_notes?: string;
  synthetic_disclaimer: string;
}

export interface AdminUserItem {
  id: number;
  email: string;
  full_name?: string;
  phone_number?: string;
  role: 'user' | 'admin';
  is_active: boolean;
  is_demo: boolean;
  last_login_at?: string;
  created_at: string;
  scan_count: number;
  report_count: number;
}

export interface SuspiciousEntityItem {
  id: number;
  entity_type: 'UPI' | 'URL' | 'DOMAIN' | 'PHONE';
  entity_value: string;
  risk_score: number;
  verification_status: 'UNVERIFIED' | 'UNDER_REVIEW' | 'FLAGGED_PATTERN' | 'BENIGN';
  report_count: number;
  source: string;
  notes?: string;
  is_demo: boolean;
  created_at: string;
  updated_at?: string;
}

export interface AuditLogItem {
  id: number;
  actor_user_id?: number;
  actor_email?: string;
  actor_role: string;
  action: string;
  target_type?: string;
  target_id?: string;
  details: Record<string, any>;
  ip_address?: string;
  created_at: string;
}

export interface ScanHistoryItem {
  id: number;
  scan_type: string;
  input_preview?: string;
  risk_score: number;
  risk_category: RiskCategory;
  confidence?: number;
  scam_type?: string;
  indicators: string[];
  explanation?: string;
  recommended_action?: string;
  model_version?: string;
  analysis_mode?: string;
  is_demo: boolean;
  created_at: string;
}
