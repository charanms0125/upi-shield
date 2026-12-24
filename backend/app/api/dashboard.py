from datetime import datetime, timedelta
from typing import List, Optional

from fastapi import APIRouter, Depends
from sqlalchemy import func
from sqlalchemy.orm import Session

from app.api.auth import get_optional_user
from app.database.models import Alert, FraudReport, RiskAssessment, Transaction, User
from app.database.session import get_db
from app.schemas.fraud import AlertOut

router = APIRouter(tags=["Dashboard & Alerts"])


@router.get("/dashboard")
def get_dashboard_summary(
    db: Session = Depends(get_db),
    current_user: Optional[User] = Depends(get_optional_user),
):
    """Real database-aggregated dashboard summary with explicit demo vs live distinction."""
    total_txns = db.query(func.count(Transaction.id)).scalar() or 0
    demo_txns = db.query(func.count(Transaction.id)).filter(Transaction.is_demo.is_(True)).scalar() or 0
    blocked_count = (
        db.query(func.count(Transaction.id))
        .filter(Transaction.status.in_(["BLOCKED", "FLAGGED"]))
        .scalar()
        or 0
    )
    threats_detected = db.query(func.count(FraudReport.id)).scalar() or 0

    scan_q = db.query(RiskAssessment)
    if current_user and current_user.role != "admin":
        my_scans = scan_q.filter(RiskAssessment.user_id == current_user.id).count()
    else:
        my_scans = scan_q.count()
    scans_performed = scan_q.count()
    live_scans = scan_q.filter(RiskAssessment.is_demo.is_(False)).count()
    protected_volume = float(db.query(func.coalesce(func.sum(Transaction.amount), 0.0)).scalar() or 0.0)

    # Real 7-day trend from RiskAssessment + Transaction
    today = datetime.utcnow().date()
    fraud_over_time = []
    for offset in range(6, -1, -1):
        day = today - timedelta(days=offset)
        start = datetime(day.year, day.month, day.day)
        end = start + timedelta(days=1)
        s_cnt = (
            db.query(func.count(RiskAssessment.id))
            .filter(RiskAssessment.created_at >= start, RiskAssessment.created_at < end)
            .scalar()
            or 0
        )
        t_cnt = (
            db.query(func.count(Transaction.id))
            .filter(Transaction.timestamp >= start, Transaction.timestamp < end)
            .scalar()
            or 0
        )
        threat_cnt = (
            db.query(func.count(RiskAssessment.id))
            .filter(
                RiskAssessment.created_at >= start,
                RiskAssessment.created_at < end,
                RiskAssessment.risk_score >= 70,
            )
            .scalar()
            or 0
        ) + (
            db.query(func.count(Transaction.id))
            .filter(
                Transaction.timestamp >= start,
                Transaction.timestamp < end,
                Transaction.is_flagged.is_(True),
            )
            .scalar()
            or 0
        )
        blocked_day = (
            db.query(func.count(Transaction.id))
            .filter(Transaction.timestamp >= start, Transaction.timestamp < end, Transaction.status == "BLOCKED")
            .scalar()
            or 0
        )
        fraud_over_time.append(
            {"date": day.strftime("%d %b"), "scans": int(s_cnt + t_cnt), "threats": int(threat_cnt), "blocked": int(blocked_day)}
        )

    # Real scam categories
    palette = ["#38BDF8", "#F97316", "#F59E0B", "#EF4444", "#818CF8", "#10B981"]
    raw_cats = (
        db.query(FraudReport.scam_type, func.count(FraudReport.id))
        .group_by(FraudReport.scam_type)
        .order_by(func.count(FraudReport.id).desc())
        .limit(5)
        .all()
    )
    if not raw_cats:
        raw_cats = (
            db.query(RiskAssessment.scan_type, func.count(RiskAssessment.id))
            .group_by(RiskAssessment.scan_type)
            .order_by(func.count(RiskAssessment.id).desc())
            .limit(5)
            .all()
        )
    cat_total = sum(int(c) for _, c in raw_cats) or 1
    scam_categories = [
        {"name": name or "Other", "value": round((int(cnt) / cat_total) * 100, 1), "count": int(cnt), "color": palette[idx % len(palette)]}
        for idx, (name, cnt) in enumerate(raw_cats)
    ]

    # Real risk distribution (0-29 Low, 30-69 Suspicious, 70-100 High)
    if scans_performed > 0:
        low_cnt = db.query(func.count(RiskAssessment.id)).filter(RiskAssessment.risk_score < 30).scalar() or 0
        susp_cnt = db.query(func.count(RiskAssessment.id)).filter(RiskAssessment.risk_score >= 30, RiskAssessment.risk_score < 70).scalar() or 0
        high_cnt = db.query(func.count(RiskAssessment.id)).filter(RiskAssessment.risk_score >= 70).scalar() or 0
    else:
        low_cnt = db.query(func.count(Transaction.id)).filter(Transaction.risk_score < 30).scalar() or 0
        susp_cnt = db.query(func.count(Transaction.id)).filter(Transaction.risk_score >= 30, Transaction.risk_score < 70).scalar() or 0
        high_cnt = db.query(func.count(Transaction.id)).filter(Transaction.risk_score >= 70).scalar() or 0

    risk_distribution = [
        {"level": "Low (0-29)", "count": int(low_cnt), "color": "#10B981"},
        {"level": "Suspicious (30-69)", "count": int(susp_cnt), "color": "#F59E0B"},
        {"level": "High (70-100)", "count": int(high_cnt), "color": "#EF4444"},
    ]

    # Real recent transactions
    recent_rows = db.query(Transaction).order_by(Transaction.timestamp.desc()).limit(6).all()
    recent_transactions = [
        {
            "ref": t.transaction_ref,
            "recipient": t.recipient_upi,
            "amount": t.amount,
            "time": t.timestamp.strftime("%d %b, %I:%M %p"),
            "status": t.status,
            "risk_score": round(float(t.risk_score), 1),
            "category": t.risk_category,
            "is_demo": bool(t.is_demo),
        }
        for t in recent_rows
    ]

    avg_risk = float(db.query(func.avg(Transaction.risk_score)).scalar() or 12.0)
    risk_level = "HIGH" if avg_risk >= 70 else ("SUSPICIOUS" if avg_risk >= 30 else "LOW")

    return {
        "status": "SECURED",
        "risk_level": risk_level,
        "system_risk_score": round(avg_risk, 1),
        "protected_transactions": int(total_txns),
        "demo_transactions": int(demo_txns),
        "threats_detected": int(threats_detected),
        "blocked_suspicious": int(blocked_count),
        "scans_performed": int(scans_performed),
        "live_scans": int(live_scans),
        "my_scans": int(my_scans),
        "protected_volume_inr": round(protected_volume, 2),
        "charts": {
            "fraud_over_time": fraud_over_time,
            "scam_categories": scam_categories,
            "risk_distribution": risk_distribution,
        },
        "recent_transactions": recent_transactions,
        "data_notice": "Database-backed metrics. Seeded sample transactions are labeled DEMO.",
    }


@router.get("/alerts", response_model=List[AlertOut])
def get_recent_alerts(db: Session = Depends(get_db)):
    alerts = db.query(Alert).order_by(Alert.created_at.desc()).limit(10).all()
    return [AlertOut.model_validate(a) for a in alerts]


@router.get("/scams")
def get_scam_categories():
    return [
        {"id": "kyc", "title": "KYC Phishing", "severity": "HIGH", "description": "Messages claiming bank account closure unless KYC is completed with an immediate token payment."},
        {"id": "refund", "title": "Fake Refund / Cashback", "severity": "HIGH", "description": "Lures user with reward/cashback link prompting to enter UPI PIN to receive money."},
        {"id": "electricity", "title": "Electricity Bill Threat", "severity": "HIGH", "description": "Threatens immediate power disconnect at 9:30 PM unless a contact person is paid via UPI."},
        {"id": "support", "title": "Fake Customer Care / Remote Access", "severity": "HIGH", "description": "Fraudsters impersonating bank/GPay support asking to install remote control apps."},
        {"id": "investment", "title": "Telegram / Part-Time Job", "severity": "SUSPICIOUS", "description": "Promises high daily earnings for rating videos or tasks after paying an initial deposit."},
        {"id": "police", "title": "Police / Legal Impersonation", "severity": "HIGH", "description": "Fake arrest warrants or illegal parcel claims demanding transfer to avoid detention."},
        {"id": "qr", "title": "Malicious QR Code", "severity": "HIGH", "description": "Deceptive QR codes programmed to initiate debit transfers instead of receiving money."},
    ]
