import csv
import io
from typing import Optional

from fastapi import APIRouter, Depends, HTTPException, Query, Response
from sqlalchemy import or_
from sqlalchemy.orm import Session

from app.api.auth import get_current_user
from app.database.models import RiskAssessment, Transaction, User
from app.database.session import get_db

router = APIRouter(prefix="/history", tags=["User History"])


@router.get("/scans")
def list_user_scans(
    scan_type: Optional[str] = Query(None, max_length=40),
    risk_category: Optional[str] = Query(None, pattern="^(LOW|SUSPICIOUS|HIGH)$"),
    search: Optional[str] = Query(None, max_length=120),
    limit: int = Query(50, ge=1, le=200),
    offset: int = Query(0, ge=0),
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    """Return ONLY the authenticated user's own scan history."""
    query = db.query(RiskAssessment).filter(RiskAssessment.user_id == current_user.id)
    if scan_type:
        query = query.filter(RiskAssessment.scan_type == scan_type.upper())
    if risk_category:
        query = query.filter(RiskAssessment.risk_category == risk_category)
    if search:
        like = f"%{search.strip()}%"
        query = query.filter(
            or_(RiskAssessment.input_preview.ilike(like), RiskAssessment.scam_type.ilike(like))
        )

    total = query.count()
    items = query.order_by(RiskAssessment.created_at.desc()).offset(offset).limit(limit).all()
    return {
        "total": total,
        "items": [
            {
                "id": a.id,
                "scan_type": a.scan_type,
                "input_preview": a.input_preview,
                "risk_score": a.risk_score,
                "risk_category": a.risk_category,
                "confidence": a.confidence,
                "scam_type": a.scam_type,
                "indicators": a.indicators or [],
                "explanation": a.explanation,
                "recommended_action": a.recommended_action,
                "model_version": a.model_version,
                "analysis_mode": a.analysis_mode,
                "is_demo": a.is_demo,
                "created_at": a.created_at.isoformat() + "Z",
            }
            for a in items
        ],
    }


@router.delete("/scans/{assessment_id}")
def delete_user_scan(
    assessment_id: int,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    item = (
        db.query(RiskAssessment)
        .filter(RiskAssessment.id == assessment_id, RiskAssessment.user_id == current_user.id)
        .first()
    )
    if not item:
        raise HTTPException(status_code=404, detail="Scan record not found.")
    db.delete(item)
    db.commit()
    return {"status": "ok", "deleted_id": assessment_id}


@router.get("/transactions")
def list_user_transactions(
    status_filter: Optional[str] = Query(None, alias="status", max_length=40),
    risk_category: Optional[str] = Query(None, pattern="^(LOW|SUSPICIOUS|HIGH)$"),
    search: Optional[str] = Query(None, max_length=120),
    limit: int = Query(50, ge=1, le=200),
    offset: int = Query(0, ge=0),
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    """Return ONLY the authenticated user's own transaction records (admins can view all via /admin)."""
    query = db.query(Transaction).filter(Transaction.user_id == current_user.id)
    if status_filter:
        query = query.filter(Transaction.status == status_filter.upper())
    if risk_category:
        query = query.filter(Transaction.risk_category == risk_category)
    if search:
        like = f"%{search.strip()}%"
        query = query.filter(
            or_(Transaction.recipient_upi.ilike(like), Transaction.transaction_ref.ilike(like))
        )

    total = query.count()
    rows = query.order_by(Transaction.timestamp.desc()).offset(offset).limit(limit).all()
    return {
        "total": total,
        "items": [
            {
                "id": t.id,
                "transaction_ref": t.transaction_ref,
                "recipient_upi": t.recipient_upi,
                "recipient_name": t.recipient_name,
                "amount": t.amount,
                "currency": t.currency,
                "transaction_type": t.transaction_type or "P2P",
                "location": t.location,
                "status": t.status,
                "risk_score": t.risk_score,
                "risk_category": t.risk_category,
                "is_flagged": t.is_flagged,
                "is_demo": t.is_demo,
                "timestamp": t.timestamp.isoformat() + "Z",
            }
            for t in rows
        ],
    }


@router.get("/scans/export/csv")
def export_user_scans_csv(
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    items = (
        db.query(RiskAssessment)
        .filter(RiskAssessment.user_id == current_user.id)
        .order_by(RiskAssessment.created_at.desc())
        .limit(1000)
        .all()
    )
    buf = io.StringIO()
    writer = csv.writer(buf)
    writer.writerow(["ID", "Timestamp", "Scan Type", "Risk Score", "Category", "Scam Type", "Mode", "Model Version", "Preview"])
    for a in items:
        # Prefix formula-like values to guard against CSV formula injection
        preview = a.input_preview or ""
        if preview[:1] in ("=", "+", "-", "@"):
            preview = "'" + preview
        writer.writerow([
            a.id,
            a.created_at.isoformat(),
            a.scan_type,
            a.risk_score,
            a.risk_category,
            a.scam_type or "",
            a.analysis_mode or "",
            a.model_version or "",
            preview,
        ])
    return Response(
        content=buf.getvalue(),
        media_type="text/csv; charset=utf-8",
        headers={"Content-Disposition": 'attachment; filename="upi-shield-my-scans.csv"'},
    )
