import json
import os
import shutil
from datetime import datetime, timedelta
from typing import List, Optional

from fastapi import APIRouter, Depends, HTTPException, Query, Request, status
from sqlalchemy import func, or_, text
from sqlalchemy.orm import Session

from app.api.auth import require_admin
from app.core.audit import create_notification, log_audit_event
from app.core.config import settings
from app.core.masking import mask_connection_url
from app.core.rate_limiter import get_client_ip
from app.database.models import (
    AuditLog,
    FraudReport,
    ModelVersion,
    RiskAssessment,
    SuspiciousEntity,
    Transaction,
    UPIIdentifier,
    User,
)
from app.database.mongodb import mongo_manager
from app.database.session import get_db
from app.ml.train_models import ARTIFACTS_DIR, train_all
from app.schemas.admin import (
    AdminReportReviewRequest,
    AdminStatisticsOut,
    AdminUserOut,
    AdminUserStatusUpdate,
    AuditLogOut,
    ModelPerformanceOut,
    ModelVersionOut,
    SuspiciousEntityIn,
    SuspiciousEntityOut,
)
from app.schemas.fraud import FraudReportOut

router = APIRouter(prefix="/admin", tags=["Admin & SOC Intelligence"])


@router.get("/statistics", response_model=AdminStatisticsOut)
def get_admin_statistics(
    admin_user: User = Depends(require_admin),
    db: Session = Depends(get_db),
):
    total_users = db.query(func.count(User.id)).scalar() or 0
    total_txns = db.query(func.count(Transaction.id)).scalar() or 0
    demo_txns = db.query(func.count(Transaction.id)).filter(Transaction.is_demo.is_(True)).scalar() or 0
    live_txns = max(total_txns - demo_txns, 0)

    total_scans = db.query(func.count(RiskAssessment.id)).scalar() or 0
    demo_scans = db.query(func.count(RiskAssessment.id)).filter(RiskAssessment.is_demo.is_(True)).scalar() or 0
    live_scans = max(total_scans - demo_scans, 0)

    blocked_count = (
        db.query(func.count(Transaction.id))
        .filter(Transaction.status.in_(["BLOCKED", "FLAGGED"]))
        .scalar()
        or 0
    )
    threats_count = db.query(func.count(FraudReport.id)).scalar() or 0
    pending_reports = (
        db.query(func.count(FraudReport.id))
        .filter(FraudReport.status.in_(["UNVERIFIED", "UNDER_REVIEW", "REPORTED"]))
        .scalar()
        or 0
    )
    protected_volume = float(db.query(func.coalesce(func.sum(Transaction.amount), 0.0)).scalar() or 0.0)

    # Real risk distribution across RiskAssessments (or Transactions if no scans yet)
    low_scans = db.query(func.count(RiskAssessment.id)).filter(RiskAssessment.risk_score < 30).scalar() or 0
    susp_scans = (
        db.query(func.count(RiskAssessment.id))
        .filter(RiskAssessment.risk_score >= 30, RiskAssessment.risk_score < 70)
        .scalar()
        or 0
    )
    high_scans = db.query(func.count(RiskAssessment.id)).filter(RiskAssessment.risk_score >= 70).scalar() or 0

    if total_scans == 0:
        low_scans = db.query(func.count(Transaction.id)).filter(Transaction.risk_score < 30).scalar() or 0
        susp_scans = (
            db.query(func.count(Transaction.id))
            .filter(Transaction.risk_score >= 30, Transaction.risk_score < 70)
            .scalar()
            or 0
        )
        high_scans = db.query(func.count(Transaction.id)).filter(Transaction.risk_score >= 70).scalar() or 0

    # Real scam category counts from FraudReport + RiskAssessment
    cat_counts = {}
    for scam_type, cnt in (
        db.query(FraudReport.scam_type, func.count(FraudReport.id))
        .group_by(FraudReport.scam_type)
        .order_by(func.count(FraudReport.id).desc())
        .limit(8)
        .all()
    ):
        cat_counts[scam_type or "Uncategorized"] = int(cnt)
    if not cat_counts:
        for scan_type, cnt in (
            db.query(RiskAssessment.scan_type, func.count(RiskAssessment.id))
            .group_by(RiskAssessment.scan_type)
            .all()
        ):
            cat_counts[scan_type] = int(cnt)

    # Real 7-day trends from Transaction + RiskAssessment
    today = datetime.utcnow().date()
    daily_trends = []
    for offset in range(6, -1, -1):
        day = today - timedelta(days=offset)
        day_start = datetime(day.year, day.month, day.day)
        day_end = day_start + timedelta(days=1)
        scans_day = (
            db.query(func.count(RiskAssessment.id))
            .filter(RiskAssessment.created_at >= day_start, RiskAssessment.created_at < day_end)
            .scalar()
            or 0
        )
        txns_day = (
            db.query(func.count(Transaction.id))
            .filter(Transaction.timestamp >= day_start, Transaction.timestamp < day_end)
            .scalar()
            or 0
        )
        threats_day = (
            db.query(func.count(Transaction.id))
            .filter(
                Transaction.timestamp >= day_start,
                Transaction.timestamp < day_end,
                Transaction.is_flagged.is_(True),
            )
            .scalar()
            or 0
        )
        blocked_day = (
            db.query(func.count(Transaction.id))
            .filter(
                Transaction.timestamp >= day_start,
                Transaction.timestamp < day_end,
                Transaction.status == "BLOCKED",
            )
            .scalar()
            or 0
        )
        daily_trends.append(
            {
                "date": day.strftime("%d %b"),
                "total_scans": int(scans_day + txns_day),
                "threats_detected": int(threats_day),
                "blocked_count": int(blocked_day),
            }
        )

    # Real top suspicious UPIs from DB
    top_rows = (
        db.query(UPIIdentifier)
        .filter(UPIIdentifier.risk_score >= 60.0)
        .order_by(UPIIdentifier.report_count.desc(), UPIIdentifier.risk_score.desc())
        .limit(10)
        .all()
    )
    top_upis = [
        {
            "upi_id": row.upi_id,
            "risk_score": round(float(row.risk_score), 1),
            "report_count": int(row.report_count or 0),
            "connected_entities": int(row.connected_entities_count or 0),
            "status": row.risk_status,
        }
        for row in top_rows
    ]

    # Real location distribution from Transactions
    geo_rows = (
        db.query(Transaction.location, func.count(Transaction.id))
        .filter(Transaction.is_flagged.is_(True))
        .group_by(Transaction.location)
        .order_by(func.count(Transaction.id).desc())
        .limit(6)
        .all()
    )
    flagged_total = sum(int(c) for _, c in geo_rows) or 1
    geo_distribution = [
        {"region": loc or "Unknown", "incidents": int(c), "pct": round((int(c) / flagged_total) * 100, 1)}
        for loc, c in geo_rows
    ]

    active_level = "ELEVATED" if pending_reports >= 5 else ("MONITORED" if blocked_count > 0 else "NORMAL")

    return {
        "total_users": int(total_users),
        "total_transactions_protected": int(total_txns),
        "live_transactions": int(live_txns),
        "demo_transactions": int(demo_txns),
        "scans_performed": int(total_scans),
        "live_scans": int(live_scans),
        "demo_scans": int(demo_scans),
        "threats_detected": int(threats_count),
        "pending_reports": int(pending_reports),
        "blocked_suspicious_count": int(blocked_count),
        "protected_volume_inr": round(protected_volume, 2),
        "active_risk_level": active_level,
        "scam_category_distribution": cat_counts,
        "risk_score_distribution": {
            "Low (0-29)": int(low_scans),
            "Suspicious (30-69)": int(susp_scans),
            "High (70-100)": int(high_scans),
        },
        "daily_trends": daily_trends,
        "top_suspicious_upis": top_upis,
        "geo_distribution": geo_distribution,
    }


@router.get("/users", response_model=List[AdminUserOut])
def list_users(
    search: Optional[str] = Query(None, max_length=120),
    role: Optional[str] = Query(None, pattern="^(user|admin)$"),
    include_demo: bool = True,
    limit: int = Query(50, ge=1, le=200),
    offset: int = Query(0, ge=0),
    admin_user: User = Depends(require_admin),
    db: Session = Depends(get_db),
):
    query = db.query(User)
    if not include_demo:
        query = query.filter(User.is_demo.is_(False))
    if role:
        query = query.filter(User.role == role)
    if search:
        like = f"%{search.strip()}%"
        query = query.filter(or_(User.email.ilike(like), User.full_name.ilike(like)))

    users = query.order_by(User.created_at.desc()).offset(offset).limit(limit).all()
    if not users:
        return []
    user_ids = [u.id for u in users]
    scan_counts = dict(
        db.query(RiskAssessment.user_id, func.count(RiskAssessment.id))
        .filter(RiskAssessment.user_id.in_(user_ids))
        .group_by(RiskAssessment.user_id)
        .all()
    )
    report_counts = dict(
        db.query(FraudReport.user_id, func.count(FraudReport.id))
        .filter(FraudReport.user_id.in_(user_ids))
        .group_by(FraudReport.user_id)
        .all()
    )
    result = []
    for u in users:
        item = AdminUserOut.model_validate(u)
        item.scan_count = int(scan_counts.get(u.id, 0))
        item.report_count = int(report_counts.get(u.id, 0))
        result.append(item)
    return result


@router.patch("/users/{user_id}/status", response_model=AdminUserOut)
def update_user_status(
    user_id: int,
    payload: AdminUserStatusUpdate,
    request: Request,
    admin_user: User = Depends(require_admin),
    db: Session = Depends(get_db),
):
    if user_id == admin_user.id and not payload.is_active:
        raise HTTPException(status_code=400, detail="Administrators cannot deactivate their own account.")
    user = db.query(User).filter(User.id == user_id).first()
    if not user:
        raise HTTPException(status_code=404, detail="User not found.")

    user.is_active = payload.is_active
    if not payload.is_active:
        user.token_version = int(user.token_version or 0) + 1
    db.commit()
    db.refresh(user)

    log_audit_event(
        db,
        action="ADMIN_USER_STATUS_UPDATED",
        actor=admin_user,
        target_type="USER",
        target_id=user.id,
        details={"is_active": payload.is_active, "target_email": user.email},
        ip_address=get_client_ip(request),
    )
    return AdminUserOut.model_validate(user)


@router.get("/reports", response_model=List[FraudReportOut])
def list_all_reports(
    status_filter: Optional[str] = Query(None, alias="status"),
    search: Optional[str] = Query(None, max_length=120),
    limit: int = Query(50, ge=1, le=200),
    offset: int = Query(0, ge=0),
    admin_user: User = Depends(require_admin),
    db: Session = Depends(get_db),
):
    query = db.query(FraudReport)
    if status_filter:
        query = query.filter(FraudReport.status == status_filter)
    if search:
        like = f"%{search.strip()}%"
        query = query.filter(
            or_(
                FraudReport.incident_id.ilike(like),
                FraudReport.reported_upi.ilike(like),
                FraudReport.reported_url.ilike(like),
                FraudReport.scam_type.ilike(like),
            )
        )
    return query.order_by(FraudReport.created_at.desc()).offset(offset).limit(limit).all()


@router.patch("/reports/{report_id}", response_model=FraudReportOut)
def review_report(
    report_id: int,
    payload: AdminReportReviewRequest,
    request: Request,
    admin_user: User = Depends(require_admin),
    db: Session = Depends(get_db),
):
    report = db.query(FraudReport).filter(FraudReport.id == report_id).first()
    if not report:
        raise HTTPException(status_code=404, detail="Fraud report not found.")

    report.status = payload.status
    report.verification_status = payload.verification_status
    report.admin_notes = payload.admin_notes
    report.reviewed_by = admin_user.id
    report.reviewed_at = datetime.utcnow()

    # If corroborated by admin, reflect in SuspiciousEntity as FLAGGED_PATTERN
    if payload.verification_status == "CORROBORATED":
        targets = []
        if report.reported_upi:
            targets.append(("UPI", report.reported_upi.strip().lower()))
        if report.reported_url:
            targets.append(("URL", report.reported_url.strip().lower()[:500]))
        for etype, eval_str in targets:
            entity = (
                db.query(SuspiciousEntity)
                .filter(SuspiciousEntity.entity_type == etype, SuspiciousEntity.entity_value == eval_str)
                .first()
            )
            if entity:
                entity.verification_status = "FLAGGED_PATTERN"
                entity.risk_score = max(entity.risk_score, 75.0)
                entity.report_count = int(entity.report_count or 0) + 1
            else:
                db.add(
                    SuspiciousEntity(
                        entity_type=etype,
                        entity_value=eval_str,
                        risk_score=75.0,
                        verification_status="FLAGGED_PATTERN",
                        report_count=1,
                        source="ADMIN_REVIEW",
                        notes=f"Corroborated from report {report.incident_id}.",
                        is_demo=False,
                    )
                )

    db.commit()
    db.refresh(report)

    if report.user_id:
        create_notification(
            db,
            user_id=report.user_id,
            title=f"Report {report.incident_id} Updated",
            message=f"Status changed to {report.status} ({report.verification_status}).",
            severity="INFO" if report.status != "VERIFIED_PATTERN" else "WARNING",
            related_type="REPORT",
            related_id=report.incident_id,
        )

    log_audit_event(
        db,
        action="ADMIN_REPORT_REVIEWED",
        actor=admin_user,
        target_type="FRAUD_REPORT",
        target_id=report.incident_id,
        details={"status": report.status, "verification_status": report.verification_status},
        ip_address=get_client_ip(request),
    )
    return report


@router.get("/entities", response_model=List[SuspiciousEntityOut])
def list_entities(
    entity_type: Optional[str] = Query(None, pattern="^(UPI|URL|DOMAIN|PHONE)$"),
    search: Optional[str] = Query(None, max_length=120),
    limit: int = Query(100, ge=1, le=250),
    admin_user: User = Depends(require_admin),
    db: Session = Depends(get_db),
):
    query = db.query(SuspiciousEntity)
    if entity_type:
        query = query.filter(SuspiciousEntity.entity_type == entity_type)
    if search:
        query = query.filter(SuspiciousEntity.entity_value.ilike(f"%{search.strip()}%"))
    return query.order_by(SuspiciousEntity.risk_score.desc(), SuspiciousEntity.updated_at.desc()).limit(limit).all()


@router.post("/entities", response_model=SuspiciousEntityOut, status_code=status.HTTP_201_CREATED)
def create_entity(
    payload: SuspiciousEntityIn,
    request: Request,
    admin_user: User = Depends(require_admin),
    db: Session = Depends(get_db),
):
    val = payload.entity_value.strip().lower()
    existing = (
        db.query(SuspiciousEntity)
        .filter(SuspiciousEntity.entity_type == payload.entity_type, SuspiciousEntity.entity_value == val)
        .first()
    )
    if existing:
        raise HTTPException(status_code=409, detail="Entity already exists in watchlist.")
    entity = SuspiciousEntity(
        entity_type=payload.entity_type,
        entity_value=val,
        risk_score=payload.risk_score,
        verification_status=payload.verification_status,
        report_count=1,
        source="ADMIN_ADDED",
        notes=payload.notes,
        is_demo=False,
    )
    db.add(entity)
    db.commit()
    db.refresh(entity)
    log_audit_event(
        db,
        action="ADMIN_ENTITY_ADDED",
        actor=admin_user,
        target_type="SUSPICIOUS_ENTITY",
        target_id=entity.id,
        details={"type": entity.entity_type, "value": entity.entity_value, "score": entity.risk_score},
        ip_address=get_client_ip(request),
    )
    return entity


@router.patch("/entities/{entity_id}", response_model=SuspiciousEntityOut)
def update_entity(
    entity_id: int,
    payload: SuspiciousEntityIn,
    request: Request,
    admin_user: User = Depends(require_admin),
    db: Session = Depends(get_db),
):
    entity = db.query(SuspiciousEntity).filter(SuspiciousEntity.id == entity_id).first()
    if not entity:
        raise HTTPException(status_code=404, detail="Entity not found.")
    entity.risk_score = payload.risk_score
    entity.verification_status = payload.verification_status
    entity.notes = payload.notes
    db.commit()
    db.refresh(entity)
    log_audit_event(
        db,
        action="ADMIN_ENTITY_UPDATED",
        actor=admin_user,
        target_type="SUSPICIOUS_ENTITY",
        target_id=entity.id,
        details={"status": entity.verification_status, "score": entity.risk_score},
        ip_address=get_client_ip(request),
    )
    return entity


@router.delete("/entities/{entity_id}")
def delete_entity(
    entity_id: int,
    request: Request,
    admin_user: User = Depends(require_admin),
    db: Session = Depends(get_db),
):
    entity = db.query(SuspiciousEntity).filter(SuspiciousEntity.id == entity_id).first()
    if not entity:
        raise HTTPException(status_code=404, detail="Entity not found.")
    db.delete(entity)
    db.commit()
    log_audit_event(
        db,
        action="ADMIN_ENTITY_DELETED",
        actor=admin_user,
        target_type="SUSPICIOUS_ENTITY",
        target_id=entity_id,
        ip_address=get_client_ip(request),
    )
    return {"status": "ok", "deleted_id": entity_id}


@router.get("/models", response_model=ModelPerformanceOut)
def get_model_metrics(
    admin_user: User = Depends(require_admin),
    db: Session = Depends(get_db),
):
    metrics_path = os.path.join(ARTIFACTS_DIR, "metrics.json")
    if os.path.exists(metrics_path):
        try:
            with open(metrics_path, "r", encoding="utf-8") as f:
                data = json.load(f)
                return data
        except Exception:
            pass

    active = db.query(ModelVersion).filter(ModelVersion.is_active.is_(True)).order_by(ModelVersion.trained_at.desc()).first()
    if active and active.metrics:
        return active.metrics

    raise HTTPException(
        status_code=status.HTTP_404_NOT_FOUND,
        detail="No trained model evaluation metrics found. Run retraining to generate artifacts.",
    )


@router.get("/model-versions", response_model=List[ModelVersionOut])
def list_model_versions(
    admin_user: User = Depends(require_admin),
    db: Session = Depends(get_db),
):
    return db.query(ModelVersion).order_by(ModelVersion.trained_at.desc()).limit(20).all()


@router.post("/retrain")
def retrain_models(
    request: Request,
    admin_user: User = Depends(require_admin),
    db: Session = Depends(get_db),
):
    if settings.is_vercel:
        raise HTTPException(
            status_code=status.HTTP_501_NOT_IMPLEMENTED,
            detail=(
                "Live model retraining writes artifacts to disk and is disabled on read-only serverless deployments. "
                "Retrain models locally or in CI and redeploy the updated artifacts."
            ),
        )
    try:
        metrics = train_all()
        # Reload live services so new model takes effect immediately
        from app.services.anomaly_detector import transaction_anomaly_service
        from app.services.message_analyzer import message_analyzer

        message_analyzer.reload_models()
        transaction_anomaly_service.reload_model()

        # Archive old active flags & record new version
        db.query(ModelVersion).update({"is_active": False})
        ver_str = f"{metrics.get('version', 'nlp-v2.0')}-{datetime.utcnow().strftime('%Y%m%d%H%M%S')}"
        mv = ModelVersion(
            model_name=metrics.get("model_name", "Multilingual NLP Scam Classifier"),
            version=ver_str,
            algorithm=metrics.get("model_type", "TF-IDF + Calibrated Logistic Regression"),
            metrics=metrics,
            calibration_notes=metrics.get("calibration_notes"),
            dataset_summary=metrics.get("dataset_summary"),
            training_sample_count=int(metrics.get("training_sample_count", 0)),
            is_active=True,
        )
        db.add(mv)
        db.commit()

        log_audit_event(
            db,
            action="ADMIN_MODEL_RETRAINED",
            actor=admin_user,
            target_type="MODEL_VERSION",
            target_id=ver_str,
            details={"f1_score": metrics.get("f1_score"), "samples": metrics.get("training_sample_count")},
            ip_address=get_client_ip(request),
        )
        return {
            "status": "SUCCESS",
            "version": ver_str,
            "message": "Models successfully retrained and reloaded from synthetic evaluation dataset.",
            "metrics": metrics,
        }
    except Exception as exc:
        print(f"[Admin Retrain Error] {type(exc).__name__}: {exc}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Model retraining failed on the server. Check server logs for details.",
        )


@router.get("/audit-logs", response_model=List[AuditLogOut])
def list_audit_logs(
    action: Optional[str] = Query(None, max_length=100),
    limit: int = Query(100, ge=1, le=250),
    admin_user: User = Depends(require_admin),
    db: Session = Depends(get_db),
):
    query = db.query(AuditLog)
    if action:
        query = query.filter(AuditLog.action.ilike(f"%{action.strip()}%"))
    return query.order_by(AuditLog.created_at.desc()).limit(limit).all()


@router.get("/health")
def get_system_health(
    admin_user: User = Depends(require_admin),
    db: Session = Depends(get_db),
):
    db_ok = True
    try:
        db.execute(text("SELECT 1"))
    except Exception:
        db_ok = False

    msg_model_exists = os.path.exists(os.path.join(ARTIFACTS_DIR, "message_classifier.joblib"))
    anom_model_exists = os.path.exists(os.path.join(ARTIFACTS_DIR, "anomaly_detector.joblib"))
    metrics_exists = os.path.exists(os.path.join(ARTIFACTS_DIR, "metrics.json"))
    llm_configured = bool(settings.GEMINI_API_KEY or settings.OPENAI_API_KEY)
    tesseract_available = shutil.which("tesseract") is not None

    return {
        "status": "healthy" if db_ok else "degraded",
        "environment": settings.APP_ENV,
        "deployment_runtime": "vercel-serverless" if settings.is_vercel else "standard",
        "ephemeral_storage_warning": bool(
            settings.is_vercel and settings.DATABASE_URL.startswith("sqlite:////tmp")
        ),
        "version": settings.PROJECT_VERSION,
        "database": {
            "primary_connected": db_ok,
            "primary_url": mask_connection_url(settings.DATABASE_URL),
            "mongodb": mongo_manager.get_stats(),
        },
        "ml_artifacts": {
            "message_classifier": msg_model_exists,
            "anomaly_detector": anom_model_exists,
            "metrics_json": metrics_exists,
        },
        "integrations": {
            "llm_assistant_configured": llm_configured,
            "llm_provider": (
                "gemini" if settings.GEMINI_API_KEY else ("openai" if settings.OPENAI_API_KEY else "knowledge_base_fallback")
            ),
            "server_ocr_tesseract": tesseract_available,
            "threat_intel_api_configured": bool(settings.GOOGLE_SAFE_BROWSING_API_KEY),
        },
        "security": {
            "rate_limiting_enabled": settings.RATE_LIMIT_ENABLED,
            "cookie_secure_flag": settings.COOKIE_SECURE,
            "cors_origins_count": len(settings.CORS_ORIGINS),
        },
        "timestamp": datetime.utcnow().isoformat() + "Z",
    }


@router.get("/mongodb")
def get_mongodb_status(admin_user: User = Depends(require_admin)):
    return mongo_manager.get_stats()
