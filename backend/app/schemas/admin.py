from datetime import datetime
from typing import Any, Dict, List, Optional

from pydantic import BaseModel, ConfigDict, Field


class SuspiciousUPIItem(BaseModel):
    upi_id: str
    risk_score: float
    report_count: int
    connected_entities: int
    status: str


class DailyFraudTrend(BaseModel):
    date: str
    total_scans: int
    threats_detected: int
    blocked_count: int


class AdminStatisticsOut(BaseModel):
    total_users: int
    total_transactions_protected: int
    live_transactions: int
    demo_transactions: int
    scans_performed: int
    live_scans: int
    demo_scans: int
    threats_detected: int
    pending_reports: int
    blocked_suspicious_count: int
    protected_volume_inr: float
    active_risk_level: str
    scam_category_distribution: Dict[str, int]
    risk_score_distribution: Dict[str, int]
    daily_trends: List[DailyFraudTrend]
    top_suspicious_upis: List[SuspiciousUPIItem]
    geo_distribution: List[Dict[str, Any]]
    data_notice: str = "Metrics are aggregated from real database records; synthetic seed data is explicitly separated."


class ModelPerformanceOut(BaseModel):
    version: str = "nlp-v2.0"
    model_name: str
    model_type: str
    accuracy: float
    precision: float
    recall: float
    f1_score: float
    cv_f1_mean: Optional[float] = None
    cv_f1_std: Optional[float] = None
    roc_auc: Optional[float] = None
    confusion_matrix: Dict[str, Any]
    training_sample_count: int
    anomaly_model: Optional[Dict[str, Any]] = None
    calibration_notes: Optional[str] = None
    synthetic_disclaimer: str


class ModelVersionOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    model_name: str
    version: str
    algorithm: str
    metrics: Dict[str, Any]
    calibration_notes: Optional[str] = None
    dataset_summary: Optional[str] = None
    training_sample_count: int
    is_active: bool
    trained_at: datetime


class AdminUserOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    email: str
    full_name: Optional[str] = None
    phone_number: Optional[str] = None
    role: str
    is_active: bool
    is_demo: bool
    last_login_at: Optional[datetime] = None
    created_at: datetime
    scan_count: int = 0
    report_count: int = 0


class AdminUserStatusUpdate(BaseModel):
    is_active: bool


class AdminReportReviewRequest(BaseModel):
    status: str = Field(..., pattern="^(UNVERIFIED|UNDER_REVIEW|VERIFIED_PATTERN|DISMISSED)$")
    verification_status: str = Field(..., pattern="^(UNVERIFIED|CORROBORATED|REJECTED)$")
    admin_notes: Optional[str] = Field(None, max_length=2000)


class SuspiciousEntityIn(BaseModel):
    entity_type: str = Field(..., pattern="^(UPI|URL|DOMAIN|PHONE)$")
    entity_value: str = Field(..., min_length=3, max_length=500)
    risk_score: float = Field(70.0, ge=0, le=100)
    verification_status: str = Field("UNVERIFIED", pattern="^(UNVERIFIED|UNDER_REVIEW|FLAGGED_PATTERN|BENIGN)$")
    notes: Optional[str] = Field(None, max_length=1000)


class SuspiciousEntityOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    entity_type: str
    entity_value: str
    risk_score: float
    verification_status: str
    report_count: int
    source: str
    notes: Optional[str] = None
    is_demo: bool
    created_at: datetime
    updated_at: Optional[datetime] = None


class AuditLogOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    actor_user_id: Optional[int] = None
    actor_email: Optional[str] = None
    actor_role: str
    action: str
    target_type: Optional[str] = None
    target_id: Optional[str] = None
    details: Dict[str, Any] = {}
    ip_address: Optional[str] = None
    created_at: datetime
