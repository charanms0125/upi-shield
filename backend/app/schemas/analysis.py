from datetime import datetime
from typing import Any, Dict, List, Optional

from pydantic import BaseModel, ConfigDict, Field


class MessageAnalysisRequest(BaseModel):
    message: str = Field(..., min_length=3, max_length=5000, description="UPI/Bank SMS or chat text to analyze")
    language_hint: Optional[str] = Field(None, pattern="^(en|hi|kn|te|ta|mr)$")


class MessageAnalysisResponse(BaseModel):
    risk_score: float = Field(..., ge=0, le=100)
    category: str  # LOW, SUSPICIOUS, HIGH
    confidence: float
    scam_type: str
    detected_language: str
    language_display: str
    indicators: List[str]
    feature_contributions: Dict[str, float]
    explanation: str
    recommendation: str
    safe_to_proceed: bool
    model_version: str
    analysis_mode: str  # HYBRID_ML, ML_MODEL, RULE_BASED_FALLBACK
    analyzed_at: str
    credential_warning: Optional[str] = None
    assessment_id: Optional[int] = None


class URLAnalysisRequest(BaseModel):
    url: str = Field(..., min_length=3, max_length=2048, description="URL or link to check for phishing")


class URLAnalysisResponse(BaseModel):
    url: str
    domain: str
    is_https: bool
    is_shortener: bool = False
    is_lookalike: bool = False
    risk_score: float
    category: str
    confidence: float
    warnings: List[str]
    brand_impersonation: Optional[str] = None
    domain_reputation: str = "LOCAL_STATIC_ANALYSIS"
    feature_contributions: Dict[str, float]
    explanation: str
    recommendation: str
    model_version: str
    analysis_mode: str
    analyzed_at: str
    assessment_id: Optional[int] = None


class UPIAnalysisRequest(BaseModel):
    upi_id: str = Field(..., min_length=3, max_length=255, description="VPA / UPI ID to check")


class UPIAnalysisResponse(BaseModel):
    upi_id: str
    handle: str
    display_name: Optional[str] = None
    risk_score: float
    category: str
    status: str  # LOW_RISK, SUSPICIOUS, HIGH_RISK
    report_count: int
    connected_entities_count: int
    is_verified_merchant: bool
    suspicious_patterns: List[str]
    feature_contributions: Dict[str, float]
    explanation: str
    recommendation: str
    model_version: str
    analysis_mode: str
    analyzed_at: str
    assessment_id: Optional[int] = None


class QRAnalysisRequest(BaseModel):
    qr_data: Optional[str] = Field(None, max_length=4096)
    image_base64: Optional[str] = Field(None, max_length=8_000_000)


class QRAnalysisResponse(BaseModel):
    raw_payload: str
    is_valid_upi_qr: bool
    payee_upi: Optional[str] = None
    payee_name: Optional[str] = None
    amount: Optional[float] = None
    currency: str = "INR"
    transaction_ref: Optional[str] = None
    decoded_params: Dict[str, str] = {}
    risk_score: float
    category: str
    reasons: List[str]
    feature_contributions: Dict[str, float]
    explanation: str
    recommendation: str
    safe_to_proceed: bool
    model_version: str
    analysis_mode: str
    analyzed_at: str
    safety_notice: str = "A valid UPI URI is NOT automatically trustworthy. Never enter your UPI PIN to receive money."
    assessment_id: Optional[int] = None


class TransactionAnalysisRequest(BaseModel):
    amount: float = Field(..., gt=0, le=10_000_000)
    upi_id: Optional[str] = Field(None, max_length=255)
    recipient_upi: str = Field(..., min_length=3, max_length=255)
    recipient_name: Optional[str] = Field("Unknown Payee", max_length=120)
    transaction_type: str = Field("P2P", pattern="^(P2P|P2M|COLLECT|QR)$")
    payment_description: Optional[str] = Field("", max_length=1000)
    time_str: Optional[str] = Field("14:30", max_length=10)
    hour: Optional[int] = Field(None, ge=0, le=23)
    location: str = Field("Bengaluru, IN", max_length=120)
    is_new_recipient: bool = False
    device_id: str = Field("Primary_Device", max_length=120)
    device_changed: bool = False
    transaction_frequency_today: int = Field(2, ge=0, le=500)


class TransactionAnalysisResponse(BaseModel):
    risk_score: float
    category: str
    confidence: float
    amount_anomaly_pct: float
    time_anomaly_pct: float
    recipient_novelty_pct: float
    location_anomaly_pct: float
    device_anomaly_pct: float
    isolation_forest_score: float
    indicators: List[str]
    feature_contributions: Dict[str, float]
    explanation: str
    recommendation: str
    safe_to_proceed: bool
    model_version: str
    analysis_mode: str
    analyzed_at: str
    assessment_id: Optional[int] = None


class ScreenshotTextRequest(BaseModel):
    extracted_text: str = Field(..., min_length=3, max_length=10000)
    source_type: str = Field("SMS_SCREENSHOT", max_length=60)
    ocr_engine: str = Field("CLIENT_TESSERACT_JS", max_length=60)
    filename: Optional[str] = Field(None, max_length=255)


class ScreenshotAnalysisResponse(BaseModel):
    extracted_text: str
    source_type: str
    ocr_engine: str
    ocr_status: str
    risk_score: float
    category: str
    confidence: float
    scam_type: str
    detected_language: str
    language_display: str
    indicators: List[str]
    matched_keywords: List[str]
    impersonation_signals: List[str]
    feature_contributions: Dict[str, float]
    explanation: str
    recommendation: str
    safe_to_proceed: bool
    model_version: str
    analysis_mode: str
    analyzed_at: str
    verification_disclaimer: str = (
        "IMPORTANT: A screenshot is NEVER verified proof of a completed bank or UPI transaction. "
        "Always verify credits directly inside your official bank statement or UPI app."
    )
    credential_warning: Optional[str] = None
    assessment_id: Optional[int] = None


class UnifiedRiskRequest(BaseModel):
    message: Optional[str] = Field(None, max_length=5000)
    url: Optional[str] = Field(None, max_length=2048)
    upi_id: Optional[str] = Field(None, max_length=255)
    qr_data: Optional[str] = Field(None, max_length=4096)
    amount: Optional[float] = Field(None, gt=0, le=10_000_000)
    transaction_data: Optional[Dict[str, Any]] = None


class UnifiedRiskResponse(BaseModel):
    overall_risk_score: float
    category: str
    confidence: float
    scam_type: str
    component_scores: Dict[str, float]
    feature_contributions: Dict[str, float]
    all_indicators: List[str]
    explanation: str
    recommended_action: str
    safe_to_proceed: bool
    model_version: str
    analysis_mode: str
    analyzed_at: str
    assessment_id: Optional[int] = None


class AssistantMessage(BaseModel):
    role: str = Field(..., pattern="^(user|assistant)$")
    content: str = Field(..., min_length=1, max_length=2000)


class AssistantRequest(BaseModel):
    message: str = Field(..., min_length=1, max_length=2000)
    language: str = Field("en", pattern="^(en|hi|kn)$")
    scan_context: Optional[Dict[str, Any]] = None
    history: Optional[List[AssistantMessage]] = None


class AssistantResponse(BaseModel):
    reply: str
    language: str
    mode: str  # LLM_GEMINI, LLM_OPENAI, KNOWLEDGE_BASE_FALLBACK, SAFETY_GUARDRAIL
    provider_label: str
    safety_notice: str
    timestamp: str
