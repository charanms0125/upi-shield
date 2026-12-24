import csv
import io
from datetime import datetime, timedelta
from typing import Dict, List, Optional

from fastapi import APIRouter, Depends, Query, Response
from sqlalchemy import func
from sqlalchemy.orm import Session

from app.api.auth import get_optional_user
from app.core.pdf_export import build_analytics_pdf
from app.database.models import FraudReport, RiskAssessment, Transaction, User
from app.database.session import get_db

router = APIRouter(prefix="/analytics", tags=["Fraud Analytics"])


def _safe_csv_cell(val: object) -> str:
    s = str(val if val is not None else "")
    if s[:1] in ("=", "+", "-", "@"):
        return "'" + s
    return s


def _compute_analytics(
    db: Session,
    period: str,
    scope: str,
    scan_type: Optional[str],
    risk_category: Optional[str],
    current_user: Optional[User],
) -> Dict:
    days_map = {"daily": 7, "weekly": 28, "monthly": 90}
    days = days_map.get(period, 7)
    now = datetime.utcnow()
    since = now - timedelta(days=days)

    scan_q = db.query(RiskAssessment).filter(RiskAssessment.created_at >= since)
    report_q = db.query(FraudReport).filter(FraudReport.created_at >= since)

    if scope == "live":
        scan_q = scan_q.filter(RiskAssessment.is_demo.is_(False))
        report_q = report_q.filter(FraudReport.is_demo.is_(False))
    elif scope == "demo":
        scan_q = scan_q.filter(RiskAssessment.is_demo.is_(True))
        report_q = report_q.filter(FraudReport.is_demo.is_(True))
    elif scope == "mine" and current_user:
        scan_q = scan_q.filter(RiskAssessment.user_id == current_user.id)
        report_q = report_q.filter(FraudReport.user_id == current_user.id)

    if scan_type and scan_type.upper() != "ALL":
        scan_q = scan_q.filter(RiskAssessment.scan_type == scan_type.upper())
    if risk_category and risk_category.upper() != "ALL":
        scan_q = scan_q.filter(RiskAssessment.risk_category == risk_category.upper())

    scans = scan_q.all()
    reports = report_q.all()

    total_scans = len(scans)
    low_scans = sum(1 for s in scans if s.risk_score < 30)
    susp_scans = sum(1 for s in scans if 30 <= s.risk_score < 70)
    high_scans = sum(1 for s in scans if s.risk_score >= 70)
    live_scan_count = sum(1 for s in scans if not s.is_demo)
    demo_scan_count = total_scans - live_scan_count

    # Also summarize Transaction table for clear demo vs live separation
    txn_q = db.query(Transaction).filter(Transaction.timestamp >= since)
    if scope == "live":
        txn_q = txn_q.filter(Transaction.is_demo.is_(False))
    elif scope == "demo":
        txn_q = txn_q.filter(Transaction.is_demo.is_(True))
    elif scope == "mine" and current_user:
        txn_q = txn_q.filter(Transaction.user_id == current_user.id)
    total_txns = txn_q.count()
    flagged_txns = txn_q.filter(Transaction.is_flagged.is_(True)).count()

    # Build time buckets
    bucket_step = 1 if period == "daily" else (7 if period == "weekly" else 15)
    buckets: List[Dict] = []
    cursor = since.date()
    end_date = now.date()
    while cursor <= end_date:
        b_end = min(cursor + timedelta(days=bucket_step - 1), end_date)
        b_scans = [s for s in scans if cursor <= s.created_at.date() <= b_end]
        b_reports = [r for r in reports if cursor <= r.created_at.date() <= b_end]
        label = cursor.strftime("%d %b") if bucket_step == 1 else f"{cursor.strftime('%d %b')}"
        buckets.append(
            {
                "label": label,
                "total": len(b_scans),
                "low": sum(1 for s in b_scans if s.risk_score < 30),
                "suspicious": sum(1 for s in b_scans if 30 <= s.risk_score < 70),
                "high": sum(1 for s in b_scans if s.risk_score >= 70),
                "reports": len(b_reports),
            }
        )
        cursor = b_end + timedelta(days=1)

    # Category counts (from real scans + reports)
    cat_map: Dict[str, int] = {}
    for s in scans:
        key = s.scan_type or "OTHER"
        cat_map[key] = cat_map.get(key, 0) + 1
    scam_type_map: Dict[str, int] = {}
    for r in reports:
        key = r.scam_type or "Other"
        scam_type_map[key] = scam_type_map.get(key, 0) + 1
    if not scam_type_map:
        for s in scans:
            if s.risk_score >= 30 and s.scam_type:
                scam_type_map[s.scam_type] = scam_type_map.get(s.scam_type, 0) + 1

    return {
        "period": period,
        "scope": scope,
        "days": days,
        "generated_at": now.isoformat() + "Z",
        "metrics": {
            "total_scans": total_scans,
            "live_scans": live_scan_count,
            "demo_scans": demo_scan_count,
            "low_risk_scans": low_scans,
            "suspicious_scans": susp_scans,
            "high_risk_scans": high_scans,
            "fraud_reports": len(reports),
            "demo_transactions_in_window": total_txns if scope != "live" else 0,
            "live_transactions_in_window": total_txns if scope == "live" else 0,
            "flagged_transactions": flagged_txns,
        },
        "trends": buckets,
        "risk_distribution": [
            {"name": "Low (0-29)", "count": low_scans, "color": "#10B981"},
            {"name": "Suspicious (30-69)", "count": susp_scans, "color": "#F59E0B"},
            {"name": "High (70-100)", "count": high_scans, "color": "#EF4444"},
        ],
        "scan_type_breakdown": [
            {"name": k, "count": v} for k, v in sorted(cat_map.items(), key=lambda x: -x[1])
        ],
        "fraud_categories": [
            {"name": k, "count": v} for k, v in sorted(scam_type_map.items(), key=lambda x: -x[1])[:8]
        ],
        "recent_scans": [
            {
                "id": s.id,
                "scan_type": s.scan_type,
                "input_preview": s.input_preview,
                "risk_score": s.risk_score,
                "risk_category": s.risk_category,
                "scam_type": s.scam_type,
                "analysis_mode": s.analysis_mode,
                "is_demo": s.is_demo,
                "created_at": s.created_at.isoformat() + "Z",
            }
            for s in sorted(scans, key=lambda x: x.created_at, reverse=True)[:15]
        ],
        "data_source_note": (
            "All metrics are computed directly from stored database records. "
            "Synthetic seeded transactions are flagged is_demo=True and kept distinct from live user scans."
        ),
    }


@router.get("")
def get_analytics(
    period: str = Query("daily", pattern="^(daily|weekly|monthly)$"),
    scope: str = Query("all", pattern="^(all|live|demo|mine)$"),
    scan_type: Optional[str] = Query(None, max_length=40),
    risk_category: Optional[str] = Query(None, max_length=40),
    db: Session = Depends(get_db),
    current_user: Optional[User] = Depends(get_optional_user),
):
    return _compute_analytics(db, period, scope, scan_type, risk_category, current_user)


@router.get("/export/csv")
def export_analytics_csv(
    period: str = Query("monthly", pattern="^(daily|weekly|monthly)$"),
    scope: str = Query("all", pattern="^(all|live|demo|mine)$"),
    scan_type: Optional[str] = Query(None, max_length=40),
    risk_category: Optional[str] = Query(None, max_length=40),
    db: Session = Depends(get_db),
    current_user: Optional[User] = Depends(get_optional_user),
):
    data = _compute_analytics(db, period, scope, scan_type, risk_category, current_user)
    buf = io.StringIO()
    writer = csv.writer(buf)
    writer.writerow(["UPI SHIELD Analytics Export", f"Period={period}", f"Scope={scope}", data["generated_at"]])
    writer.writerow([])
    writer.writerow(["Metric", "Value"])
    for k, v in data["metrics"].items():
        writer.writerow([k, v])
    writer.writerow([])
    writer.writerow(["Bucket", "Total Scans", "Low", "Suspicious", "High", "Reports"])
    for row in data["trends"]:
        writer.writerow([row["label"], row["total"], row["low"], row["suspicious"], row["high"], row["reports"]])
    writer.writerow([])
    writer.writerow(["Scan ID", "Type", "Risk Score", "Category", "Scam Type", "Is Demo", "Timestamp", "Preview"])
    for s in data["recent_scans"]:
        writer.writerow([
            s["id"],
            s["scan_type"],
            s["risk_score"],
            s["risk_category"],
            _safe_csv_cell(s["scam_type"]),
            s["is_demo"],
            s["created_at"],
            _safe_csv_cell(s["input_preview"]),
        ])
    return Response(
        content=buf.getvalue(),
        media_type="text/csv; charset=utf-8",
        headers={"Content-Disposition": f'attachment; filename="upi-shield-analytics-{period}.csv"'},
    )


@router.get("/export/pdf")
def export_analytics_pdf(
    period: str = Query("monthly", pattern="^(daily|weekly|monthly)$"),
    scope: str = Query("all", pattern="^(all|live|demo|mine)$"),
    scan_type: Optional[str] = Query(None, max_length=40),
    risk_category: Optional[str] = Query(None, max_length=40),
    db: Session = Depends(get_db),
    current_user: Optional[User] = Depends(get_optional_user),
):
    data = _compute_analytics(db, period, scope, scan_type, risk_category, current_user)
    m = data["metrics"]
    lines = [
        "## Summary Metrics (Database Records)",
        f"Total Scans: {m['total_scans']} (Live: {m['live_scans']}, Demo: {m['demo_scans']})",
        f"Low Risk (0-29): {m['low_risk_scans']}",
        f"Suspicious (30-69): {m['suspicious_scans']}",
        f"High Risk (70-100): {m['high_risk_scans']}",
        f"Fraud Reports Recorded: {m['fraud_reports']}",
        "",
        "## Trend Breakdown",
    ]
    for row in data["trends"]:
        lines.append(
            f"{row['label']}: total={row['total']}, low={row['low']}, susp={row['suspicious']}, high={row['high']}, reports={row['reports']}"
        )
    lines.append("")
    lines.append("## Fraud / Scan Categories")
    for c in data["fraud_categories"] or [{"name": "No records in selected range", "count": 0}]:
        lines.append(f"- {c['name']}: {c['count']}")
    lines.append("")
    lines.append("## Disclaimer")
    lines.append("Synthetic demo records are separated via is_demo flags.")
    lines.append("Risk scores are illustrative indicators, not legal verdicts or bank/NPCI certifications.")

    pdf_bytes = build_analytics_pdf(
        title="UPI SHIELD - Fraud Analytics Report",
        subtitle=f"Period: {period.upper()} | Scope: {scope.upper()} | Generated: {data['generated_at']}",
        lines=lines,
    )
    return Response(
        content=pdf_bytes,
        media_type="application/pdf",
        headers={"Content-Disposition": f'attachment; filename="upi-shield-analytics-{period}.pdf"'},
    )
