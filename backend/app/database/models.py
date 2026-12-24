from datetime import datetime

from sqlalchemy import (
    Boolean,
    Column,
    DateTime,
    Float,
    ForeignKey,
    Index,
    Integer,
    JSON,
    String,
    Text,
)
from sqlalchemy.orm import relationship

from app.database.session import Base


class User(Base):
    __tablename__ = "users"

    id = Column(Integer, primary_key=True, index=True)
    email = Column(String(255), unique=True, index=True, nullable=False)
    full_name = Column(String(255), nullable=True)
    phone_number = Column(String(50), nullable=True)
    hashed_password = Column(String(255), nullable=False)
    role = Column(String(50), default="user", index=True, nullable=False)  # "user" or "admin"
    is_active = Column(Boolean, default=True, nullable=False)
    token_version = Column(Integer, default=0, nullable=False)
    notify_high_risk = Column(Boolean, default=True, nullable=False)
    notify_report_updates = Column(Boolean, default=True, nullable=False)
    preferred_language = Column(String(10), default="en", nullable=False)  # en, hi, kn
    last_login_at = Column(DateTime, nullable=True)
    is_demo = Column(Boolean, default=False, nullable=False)
    created_at = Column(DateTime, default=datetime.utcnow)
    updated_at = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)

    transactions = relationship("Transaction", back_populates="user")
    reports = relationship("FraudReport", back_populates="user", foreign_keys="FraudReport.user_id")
    device_profile = relationship("DeviceProfile", back_populates="user", uselist=False)
    assessments = relationship("RiskAssessment", back_populates="user")
    notifications = relationship("Notification", back_populates="user")


class PasswordResetToken(Base):
    __tablename__ = "password_reset_tokens"

    id = Column(Integer, primary_key=True, index=True)
    user_id = Column(Integer, ForeignKey("users.id", ondelete="CASCADE"), nullable=False, index=True)
    token_hash = Column(String(128), unique=True, nullable=False, index=True)
    expires_at = Column(DateTime, nullable=False)
    used_at = Column(DateTime, nullable=True)
    created_at = Column(DateTime, default=datetime.utcnow)


class Transaction(Base):
    __tablename__ = "transactions"

    id = Column(Integer, primary_key=True, index=True)
    transaction_ref = Column(String(100), unique=True, index=True, nullable=False)
    user_id = Column(Integer, ForeignKey("users.id"), nullable=True, index=True)
    sender_upi = Column(String(255), nullable=False)
    recipient_upi = Column(String(255), nullable=False, index=True)
    recipient_name = Column(String(255), nullable=True)
    amount = Column(Float, nullable=False)
    currency = Column(String(10), default="INR")
    transaction_type = Column(String(50), default="P2P", nullable=True)  # P2P, P2M, COLLECT, QR
    payment_description = Column(String(500), nullable=True)
    timestamp = Column(DateTime, default=datetime.utcnow, index=True)
    location = Column(String(255), default="Bengaluru, IN")
    device_id = Column(String(255), default="Android_Device_A1")
    ip_address = Column(String(50), default="0.0.0.0")
    is_flagged = Column(Boolean, default=False, index=True)
    risk_score = Column(Float, default=0.0)
    risk_category = Column(String(50), default="LOW", index=True)  # LOW, SUSPICIOUS, HIGH
    anomaly_indicators = Column(JSON, default=list)
    status = Column(String(50), default="COMPLETED", index=True)  # COMPLETED, BLOCKED, FLAGGED, SIMULATED
    is_demo = Column(Boolean, default=False, nullable=False, index=True)
    created_at = Column(DateTime, default=datetime.utcnow)

    user = relationship("User", back_populates="transactions")


class UPIIdentifier(Base):
    __tablename__ = "upi_identifiers"

    id = Column(Integer, primary_key=True, index=True)
    upi_id = Column(String(255), unique=True, index=True, nullable=False)
    display_name = Column(String(255), nullable=True)
    handle = Column(String(50), nullable=True)
    risk_score = Column(Float, default=15.0)
    risk_status = Column(String(50), default="SAFE")  # SAFE, SUSPICIOUS, HIGH_RISK
    report_count = Column(Integer, default=0)
    connected_entities_count = Column(Integer, default=0)
    verified_merchant = Column(Boolean, default=False)
    notes = Column(Text, nullable=True)
    is_demo = Column(Boolean, default=False, nullable=False)
    created_at = Column(DateTime, default=datetime.utcnow)
    updated_at = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)


class SuspiciousEntity(Base):
    __tablename__ = "suspicious_entities"

    id = Column(Integer, primary_key=True, index=True)
    entity_type = Column(String(40), nullable=False, index=True)  # UPI, URL, DOMAIN, PHONE
    entity_value = Column(String(500), nullable=False, index=True)
    risk_score = Column(Float, default=50.0, nullable=False)
    verification_status = Column(String(40), default="UNVERIFIED", nullable=False)  # UNVERIFIED, UNDER_REVIEW, FLAGGED_PATTERN, BENIGN
    report_count = Column(Integer, default=1, nullable=False)
    source = Column(String(60), default="USER_REPORT", nullable=False)  # SYNTHETIC_DEMO, USER_REPORT, ADMIN_ADDED
    notes = Column(Text, nullable=True)
    is_demo = Column(Boolean, default=False, nullable=False)
    created_at = Column(DateTime, default=datetime.utcnow)
    updated_at = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)

    __table_args__ = (
        Index("ix_suspicious_entity_type_value", "entity_type", "entity_value", unique=True),
    )


class FraudReport(Base):
    __tablename__ = "fraud_reports"

    id = Column(Integer, primary_key=True, index=True)
    incident_id = Column(String(100), unique=True, index=True, nullable=False)
    user_id = Column(Integer, ForeignKey("users.id"), nullable=True, index=True)
    reported_upi = Column(String(255), nullable=True, index=True)
    reported_url = Column(String(1000), nullable=True)
    reported_phone = Column(String(50), nullable=True)
    scam_message = Column(Text, nullable=True)
    transaction_ref = Column(String(100), nullable=True)
    amount_lost = Column(Float, default=0.0)
    scam_type = Column(String(100), nullable=False, index=True)
    description = Column(Text, nullable=True)
    evidence_filename = Column(String(255), nullable=True)
    evidence_stored_name = Column(String(255), nullable=True)
    evidence_content_type = Column(String(100), nullable=True)
    evidence_size = Column(Integer, nullable=True)
    duplicate_of_id = Column(Integer, ForeignKey("fraud_reports.id"), nullable=True)
    fingerprint = Column(String(64), nullable=True, index=True)
    status = Column(String(50), default="UNVERIFIED", index=True)  # UNVERIFIED, UNDER_REVIEW, VERIFIED_PATTERN, DISMISSED
    verification_status = Column(String(50), default="UNVERIFIED")  # UNVERIFIED, CORROBORATED, REJECTED
    admin_notes = Column(Text, nullable=True)
    reviewed_by = Column(Integer, ForeignKey("users.id"), nullable=True)
    reviewed_at = Column(DateTime, nullable=True)
    cybercrime_portal_advised = Column(Boolean, default=True)
    helpline_1930_advised = Column(Boolean, default=True)
    is_demo = Column(Boolean, default=False, nullable=False, index=True)
    created_at = Column(DateTime, default=datetime.utcnow, index=True)
    updated_at = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)

    user = relationship("User", back_populates="reports", foreign_keys=[user_id])


class ScamMessage(Base):
    __tablename__ = "scam_messages"

    id = Column(Integer, primary_key=True, index=True)
    message_text = Column(Text, nullable=False)
    language = Column(String(50), default="en")
    scam_type = Column(String(100), nullable=False)
    is_scam = Column(Boolean, default=True)
    confidence = Column(Float, default=0.95)
    indicators = Column(JSON, default=list)
    created_at = Column(DateTime, default=datetime.utcnow)


class RiskAssessment(Base):
    __tablename__ = "risk_assessments"

    id = Column(Integer, primary_key=True, index=True)
    scan_type = Column(String(50), nullable=False, index=True)  # MESSAGE, URL, UPI, QR, TRANSACTION, SCREENSHOT, UNIFIED
    input_preview = Column(Text, nullable=True)
    risk_score = Column(Float, nullable=False)
    risk_category = Column(String(50), nullable=False, index=True)  # LOW, SUSPICIOUS, HIGH
    confidence = Column(Float, default=0.80)
    scam_type = Column(String(100), nullable=True, index=True)
    indicators = Column(JSON, default=list)
    feature_contributions = Column(JSON, default=dict)
    explanation = Column(Text, nullable=True)
    recommended_action = Column(Text, nullable=True)
    model_version = Column(String(60), default="rule-v2.0")
    analysis_mode = Column(String(40), default="HYBRID_ML")  # HYBRID_ML, ML_MODEL, RULE_BASED_FALLBACK
    user_id = Column(Integer, ForeignKey("users.id"), nullable=True, index=True)
    is_demo = Column(Boolean, default=False, nullable=False, index=True)
    created_at = Column(DateTime, default=datetime.utcnow, index=True)

    user = relationship("User", back_populates="assessments")


class Alert(Base):
    __tablename__ = "alerts"

    id = Column(Integer, primary_key=True, index=True)
    severity = Column(String(50), default="MEDIUM", index=True)  # HIGH, MEDIUM, LOW (legacy CRITICAL supported)
    title = Column(String(255), nullable=False)
    description = Column(Text, nullable=False)
    related_entity = Column(String(255), nullable=True)
    is_read = Column(Boolean, default=False)
    created_at = Column(DateTime, default=datetime.utcnow, index=True)


class Notification(Base):
    __tablename__ = "notifications"

    id = Column(Integer, primary_key=True, index=True)
    user_id = Column(Integer, ForeignKey("users.id", ondelete="CASCADE"), nullable=False, index=True)
    title = Column(String(255), nullable=False)
    message = Column(Text, nullable=False)
    severity = Column(String(30), default="INFO", nullable=False)  # INFO, WARNING, SUCCESS, HIGH
    related_type = Column(String(50), nullable=True)
    related_id = Column(String(100), nullable=True)
    is_read = Column(Boolean, default=False, nullable=False, index=True)
    created_at = Column(DateTime, default=datetime.utcnow, index=True)

    user = relationship("User", back_populates="notifications")


class AuditLog(Base):
    __tablename__ = "audit_logs"

    id = Column(Integer, primary_key=True, index=True)
    actor_user_id = Column(Integer, ForeignKey("users.id"), nullable=True, index=True)
    actor_email = Column(String(255), nullable=True)
    actor_role = Column(String(50), default="anonymous")
    action = Column(String(100), nullable=False, index=True)
    target_type = Column(String(80), nullable=True)
    target_id = Column(String(120), nullable=True)
    details = Column(JSON, default=dict)
    ip_address = Column(String(64), nullable=True)
    created_at = Column(DateTime, default=datetime.utcnow, index=True)


class ModelVersion(Base):
    __tablename__ = "model_versions"

    id = Column(Integer, primary_key=True, index=True)
    model_name = Column(String(150), nullable=False, index=True)
    version = Column(String(60), unique=True, nullable=False, index=True)
    algorithm = Column(String(200), nullable=False)
    metrics = Column(JSON, default=dict)
    calibration_notes = Column(Text, nullable=True)
    dataset_summary = Column(Text, nullable=True)
    training_sample_count = Column(Integer, default=0)
    is_active = Column(Boolean, default=True, nullable=False, index=True)
    trained_at = Column(DateTime, default=datetime.utcnow, index=True)


class DeviceProfile(Base):
    __tablename__ = "device_profiles"

    id = Column(Integer, primary_key=True, index=True)
    user_id = Column(Integer, ForeignKey("users.id"), unique=True, nullable=False)
    device_fingerprint = Column(String(255), default="Pixel_Device_Default")
    avg_transaction_amount = Column(Float, default=450.0)
    typical_start_hour = Column(Integer, default=8)
    typical_end_hour = Column(Integer, default=22)
    typical_recipients = Column(JSON, default=list)
    typical_locations = Column(JSON, default=list)
    created_at = Column(DateTime, default=datetime.utcnow)
    updated_at = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)

    user = relationship("User", back_populates="device_profile")


class FraudRelationship(Base):
    __tablename__ = "fraud_relationships"

    id = Column(Integer, primary_key=True, index=True)
    source_type = Column(String(50), nullable=False)
    source_id = Column(String(255), nullable=False, index=True)
    target_type = Column(String(50), nullable=False)
    target_id = Column(String(255), nullable=False, index=True)
    relationship_type = Column(String(100), default="TRANSFERS_TO")
    risk_weight = Column(Float, default=0.5)
    created_at = Column(DateTime, default=datetime.utcnow)
