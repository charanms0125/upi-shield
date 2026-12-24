from datetime import datetime
from typing import Any, Dict, List, Optional

from pydantic import BaseModel, ConfigDict, Field, model_validator


class FraudReportCreate(BaseModel):
    reported_upi: Optional[str] = Field(None, max_length=255)
    reported_url: Optional[str] = Field(None, max_length=1000)
    reported_phone: Optional[str] = Field(None, max_length=40)
    scam_message: Optional[str] = Field(None, max_length=4000)
    transaction_ref: Optional[str] = Field(None, max_length=100)
    amount_lost: float = Field(0.0, ge=0, le=50_000_000)
    scam_type: str = Field(..., min_length=2, max_length=100)
    description: Optional[str] = Field(None, max_length=4000)
    screenshot_name: Optional[str] = Field(None, max_length=255)

    @model_validator(mode="after")
    def require_at_least_one_indicator(self):
        if not (
            (self.reported_upi and self.reported_upi.strip())
            or (self.reported_url and self.reported_url.strip())
            or (self.scam_message and self.scam_message.strip())
            or (self.description and len(self.description.strip()) >= 10)
        ):
            raise ValueError(
                "Please provide at least one of: suspicious UPI ID, fraudulent URL, scam message, or incident description."
            )
        return self


class FraudIncidentSummary(BaseModel):
    incident_id: str
    status: str
    verification_status: str
    is_duplicate: bool = False
    duplicate_of_incident_id: Optional[str] = None
    amount_lost: float
    reported_upi: Optional[str] = None
    reported_url: Optional[str] = None
    reported_phone: Optional[str] = None
    transaction_ref: Optional[str] = None
    scam_type: str
    risk_category: str
    description: Optional[str] = None
    evidence_filename: Optional[str] = None
    created_at: str
    official_1930_advisory: str
    cybercrime_portal_link: str
    recommended_immediate_steps: List[str]
    disclaimer: str = (
        "This report is recorded as UNVERIFIED until reviewed. It does NOT confirm fraud or submit automatically to government systems."
    )


class FraudReportOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    incident_id: str
    reported_upi: Optional[str] = None
    reported_url: Optional[str] = None
    reported_phone: Optional[str] = None
    scam_message: Optional[str] = None
    transaction_ref: Optional[str] = None
    amount_lost: float
    scam_type: str
    description: Optional[str] = None
    evidence_filename: Optional[str] = None
    duplicate_of_id: Optional[int] = None
    status: str
    verification_status: str = "UNVERIFIED"
    admin_notes: Optional[str] = None
    is_demo: bool = False
    created_at: datetime


class AlertOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    severity: str
    title: str
    description: str
    related_entity: Optional[str] = None
    timestamp: datetime

    @model_validator(mode="before")
    @classmethod
    def map_created_at(cls, data: Any):
        if hasattr(data, "created_at") and not hasattr(data, "timestamp"):
            return {
                "id": data.id,
                "severity": data.severity,
                "title": data.title,
                "description": data.description,
                "related_entity": data.related_entity,
                "timestamp": data.created_at,
            }
        if isinstance(data, dict) and "timestamp" not in data and "created_at" in data:
            return {**data, "timestamp": data["created_at"]}
        return data


class FraudNetworkNode(BaseModel):
    id: str
    label: str
    type: str
    risk_score: float
    risk_category: str
    report_count: int
    details: Dict[str, Any] = {}


class FraudNetworkEdge(BaseModel):
    source: str
    target: str
    relation: str
    risk_weight: float


class FraudNetworkGraphResponse(BaseModel):
    nodes: List[FraudNetworkNode]
    edges: List[FraudNetworkEdge]
    total_nodes: int
    total_edges: int
    suspicious_clusters_count: int
    data_source: str = "SYNTHETIC_DEMO_GRAPH"
