import hashlib
import secrets
from datetime import datetime
from typing import List, Optional

from fastapi import APIRouter, Depends, File, Form, HTTPException, Request, UploadFile, status
from sqlalchemy.orm import Session

from app.api.auth import get_current_user, get_optional_user
from app.core.audit import create_notification, log_audit_event
from app.core.masking import mask_sensitive_text
from app.core.rate_limiter import get_client_ip, rate_limit
from app.core.uploads import save_validated_upload, validate_image_upload
from app.database.models import Alert, FraudReport, SuspiciousEntity, User
from app.database.mongodb import mongo_manager
from app.database.session import get_db
from app.schemas.fraud import FraudIncidentSummary, FraudReportCreate, FraudReportOut
from app.services.upi_analyzer import upi_analyzer

router = APIRouter(prefix="/reports", tags=["Fraud Incident Response"])


def _compute_fingerprint(upi: Optional[str], url: Optional[str], phone: Optional[str], scam_type: str, amount: float) -> str:
    raw = "|".join([
        (upi or "").strip().lower(),
        (url or "").strip().lower(),
        (phone or "").strip(),
        scam_type.strip().lower(),
        f"{amount:.2f}",
    ])
    return hashlib.sha256(raw.encode("utf-8")).hexdigest()


def _create_report_record(
    db: Session,
    request: Request,
    payload: FraudReportCreate,
    current_user: Optional[User],
    evidence_original_name: Optional[str] = None,
    evidence_stored_name: Optional[str] = None,
    evidence_content_type: Optional[str] = None,
    evidence_size: Optional[int] = None,
) -> FraudIncidentSummary:
    # Collision-resistant incident ID: UPI-2026-XXXXXXXX
    incident_id = f"UPI-{datetime.utcnow().year}-{secrets.token_hex(3).upper()}"
    while db.query(FraudReport).filter(FraudReport.incident_id == incident_id).first():
        incident_id = f"UPI-{datetime.utcnow().year}-{secrets.token_hex(4).upper()}"

    clean_upi = payload.reported_upi.strip().lower() if payload.reported_upi else None
    clean_url = payload.reported_url.strip()[:1000] if payload.reported_url else None
    clean_msg = mask_sensitive_text(payload.scam_message, max_len=2000) if payload.scam_message else None
    clean_desc = mask_sensitive_text(payload.description, max_len=2000) if payload.description else None

    fingerprint = _compute_fingerprint(clean_upi, clean_url, payload.reported_phone, payload.scam_type, payload.amount_lost)
    duplicate = db.query(FraudReport).filter(FraudReport.fingerprint == fingerprint).first()

    risk_cat = "HIGH" if payload.amount_lost >= 5000 else "SUSPICIOUS"
    if clean_upi:
        analysis = upi_analyzer.analyze(clean_upi, db=db)
        if analysis["risk_score"] >= 70:
            risk_cat = "HIGH"

    report = FraudReport(
        incident_id=incident_id,
        user_id=current_user.id if current_user else None,
        reported_upi=clean_upi,
        reported_url=clean_url,
        reported_phone=payload.reported_phone.strip()[:40] if payload.reported_phone else None,
        scam_message=clean_msg,
        transaction_ref=payload.transaction_ref.strip()[:100] if payload.transaction_ref else None,
        amount_lost=payload.amount_lost,
        scam_type=payload.scam_type.strip()[:100],
        description=clean_desc,
        evidence_filename=evidence_original_name or (payload.screenshot_name[:255] if payload.screenshot_name else None),
        evidence_stored_name=evidence_stored_name,
        evidence_content_type=evidence_content_type,
        evidence_size=evidence_size,
        duplicate_of_id=duplicate.id if duplicate else None,
        fingerprint=fingerprint,
        status="UNVERIFIED",
        verification_status="UNVERIFIED",
        cybercrime_portal_advised=True,
        helpline_1930_advised=True,
        is_demo=False,
    )
    db.add(report)

    # Track entity as UNVERIFIED (never label unverified report as confirmed fraud!)
    if clean_upi:
        ent = (
            db.query(SuspiciousEntity)
            .filter(SuspiciousEntity.entity_type == "UPI", SuspiciousEntity.entity_value == clean_upi)
            .first()
        )
        if ent:
            ent.report_count = int(ent.report_count or 0) + 1
        else:
            db.add(
                SuspiciousEntity(
                    entity_type="UPI",
                    entity_value=clean_upi,
                    risk_score=45.0,
                    verification_status="UNVERIFIED",
                    report_count=1,
                    source="USER_REPORT",
                    notes=f"Added from unverified user report {incident_id}.",
                    is_demo=False,
                )
            )

    if payload.amount_lost >= 5000:
        alert = Alert(
            severity="HIGH",
            title=f"Unverified Fraud Report Logged ({incident_id})",
            description=f"Reported INR {payload.amount_lost:,.2f} loss ({payload.scam_type}). Pending review.",
            related_entity=clean_upi or clean_url or "Report",
        )
        db.add(alert)

    db.commit()
    db.refresh(report)

    if current_user:
        create_notification(
            db,
            user_id=current_user.id,
            title=f"Report {incident_id} Received",
            message="Logged as UNVERIFIED pending review. Call 1930 if money was debited.",
            severity="INFO",
            related_type="REPORT",
            related_id=incident_id,
        )

    log_audit_event(
        db,
        action="FRAUD_REPORT_SUBMITTED",
        actor=current_user,
        target_type="FRAUD_REPORT",
        target_id=incident_id,
        details={"scam_type": report.scam_type, "is_duplicate": bool(duplicate)},
        ip_address=get_client_ip(request),
    )

    mongo_manager.record_fraud_report(
        {
            "incident_id": incident_id,
            "reported_upi": clean_upi,
            "reported_url": clean_url,
            "amount_lost": payload.amount_lost,
            "scam_type": report.scam_type,
            "status": "UNVERIFIED",
            "verification_status": "UNVERIFIED",
            "created_at": report.created_at,
        }
    )

    return FraudIncidentSummary(
        incident_id=incident_id,
        status="UNVERIFIED",
        verification_status="UNVERIFIED",
        is_duplicate=bool(duplicate),
        duplicate_of_incident_id=duplicate.incident_id if duplicate else None,
        amount_lost=payload.amount_lost,
        reported_upi=clean_upi,
        reported_url=clean_url,
        reported_phone=report.reported_phone,
        transaction_ref=report.transaction_ref,
        scam_type=report.scam_type,
        risk_category=risk_cat,
        description=clean_desc,
        evidence_filename=report.evidence_filename,
        created_at=report.created_at.strftime("%Y-%m-%d %H:%M:%S UTC"),
        official_1930_advisory=(
            "Dial 1930 immediately (National Cyber Crime Reporting Helpline, I4C / MHA). "
            "Reporting within the golden hour (first 2-3 hours) improves chances of freezing funds."
        ),
        cybercrime_portal_link="https://cybercrime.gov.in",
        recommended_immediate_steps=[
            "1. Call 1930 National Cyber Crime Reporting Helpline immediately if money was debited.",
            "2. Contact your bank's official 24x7 fraud desk to freeze UPI/outgoing transfers.",
            "3. Submit a formal complaint on https://cybercrime.gov.in with your UTR and this reference summary.",
            "4. Preserve SMS, chat logs, call logs, and screenshots without editing or deleting them.",
            "5. Rotate your UPI PIN and banking passwords and uninstall unfamiliar remote-access apps.",
        ],
    )


@router.post(
    "",
    response_model=FraudIncidentSummary,
    dependencies=[Depends(rate_limit("reports_submit", max_requests=15, window_seconds=300))],
)
def submit_fraud_report(
    payload: FraudReportCreate,
    request: Request,
    db: Session = Depends(get_db),
    current_user: Optional[User] = Depends(get_optional_user),
):
    return _create_report_record(db, request, payload, current_user)


@router.post(
    "/with-evidence",
    response_model=FraudIncidentSummary,
    dependencies=[Depends(rate_limit("reports_submit", max_requests=10, window_seconds=300))],
)
async def submit_fraud_report_with_evidence(
    request: Request,
    scam_type: str = Form(...),
    reported_upi: Optional[str] = Form(None),
    reported_url: Optional[str] = Form(None),
    reported_phone: Optional[str] = Form(None),
    scam_message: Optional[str] = Form(None),
    transaction_ref: Optional[str] = Form(None),
    amount_lost: float = Form(0.0),
    description: Optional[str] = Form(None),
    evidence: Optional[UploadFile] = File(None),
    db: Session = Depends(get_db),
    current_user: Optional[User] = Depends(get_optional_user),
):
    payload = FraudReportCreate(
        reported_upi=reported_upi,
        reported_url=reported_url,
        reported_phone=reported_phone,
        scam_message=scam_message,
        transaction_ref=transaction_ref,
        amount_lost=amount_lost,
        scam_type=scam_type,
        description=description,
    )
    orig_name = stored_name = mime = None
    size = None
    if evidence is not None and evidence.filename:
        data, ext, mime = await validate_image_upload(evidence)
        stored_name = save_validated_upload(data, ext, subdir="evidence")
        orig_name = evidence.filename[:180]
        size = len(data)
    return _create_report_record(db, request, payload, current_user, orig_name, stored_name, mime, size)


@router.get("/mine", response_model=List[FraudReportOut])
def get_my_reports(
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    return (
        db.query(FraudReport)
        .filter(FraudReport.user_id == current_user.id)
        .order_by(FraudReport.created_at.desc())
        .limit(100)
        .all()
    )


@router.get("/track/{incident_id}")
def track_report_status(
    incident_id: str,
    db: Session = Depends(get_db),
    current_user: Optional[User] = Depends(get_optional_user),
):
    """Allow tracking status of an incident ID without exposing sensitive personal fields."""
    report = db.query(FraudReport).filter(FraudReport.incident_id == incident_id.strip().upper()).first()
    if not report:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Incident ID not found.")
    is_owner_or_admin = bool(current_user and (current_user.role == "admin" or report.user_id == current_user.id))
    return {
        "incident_id": report.incident_id,
        "scam_type": report.scam_type,
        "status": report.status,
        "verification_status": report.verification_status,
        "is_duplicate": report.duplicate_of_id is not None,
        "created_at": report.created_at.isoformat() + "Z",
        "reviewed_at": report.reviewed_at.isoformat() + "Z" if report.reviewed_at else None,
        "admin_notes": report.admin_notes if is_owner_or_admin else None,
        "note": "Unverified reports are NOT confirmed fraud incidents until reviewed.",
    }


@router.get("", response_model=List[FraudReportOut])
def get_fraud_reports(
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    """Return all reports for admins, or ONLY own reports for standard users (owner-restricted)."""
    query = db.query(FraudReport)
    if current_user.role != "admin":
        query = query.filter(FraudReport.user_id == current_user.id)
    return query.order_by(FraudReport.created_at.desc()).limit(50).all()
