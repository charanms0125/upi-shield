from typing import Optional

from fastapi import APIRouter, Depends, File, Form, HTTPException, UploadFile
from sqlalchemy.orm import Session

from app.api.auth import get_optional_user
from app.core.audit import create_notification
from app.core.masking import mask_sensitive_text
from app.core.rate_limiter import rate_limit
from app.core.uploads import validate_image_upload
from app.database.models import RiskAssessment, User
from app.database.mongodb import mongo_manager
from app.database.session import get_db
from app.schemas.analysis import (
    MessageAnalysisRequest,
    MessageAnalysisResponse,
    QRAnalysisRequest,
    QRAnalysisResponse,
    ScreenshotAnalysisResponse,
    ScreenshotTextRequest,
    TransactionAnalysisRequest,
    TransactionAnalysisResponse,
    UnifiedRiskRequest,
    UnifiedRiskResponse,
    UPIAnalysisRequest,
    UPIAnalysisResponse,
    URLAnalysisRequest,
    URLAnalysisResponse,
)
from app.services.anomaly_detector import transaction_anomaly_service
from app.services.message_analyzer import message_analyzer
from app.services.qr_analyzer import qr_analyzer
from app.services.risk_engine import fraud_risk_engine
from app.services.screenshot_analyzer import is_server_ocr_available, screenshot_analyzer
from app.services.upi_analyzer import upi_analyzer
from app.services.url_analyzer import url_analyzer

router = APIRouter(
    prefix="/analyze",
    tags=["Risk Analysis Engine"],
    dependencies=[Depends(rate_limit("analyze", max_requests=60, window_seconds=60))],
)


def _persist_assessment(
    db: Session,
    scan_type: str,
    input_preview: str,
    risk_score: float,
    risk_category: str,
    confidence: float,
    scam_type: str,
    indicators: list,
    feature_contributions: dict,
    explanation: str,
    recommended_action: str,
    model_version: str,
    analysis_mode: str,
    user: Optional[User] = None,
) -> Optional[int]:
    safe_preview = mask_sensitive_text(input_preview, max_len=240)
    assessment_id = None
    try:
        assessment = RiskAssessment(
            scan_type=scan_type,
            input_preview=safe_preview,
            risk_score=risk_score,
            risk_category=risk_category,
            confidence=confidence,
            scam_type=scam_type,
            indicators=indicators,
            feature_contributions=feature_contributions,
            explanation=explanation,
            recommended_action=recommended_action,
            model_version=model_version,
            analysis_mode=analysis_mode,
            user_id=user.id if user else None,
            is_demo=False,
        )
        db.add(assessment)
        db.commit()
        db.refresh(assessment)
        assessment_id = assessment.id

        if user and user.notify_high_risk and risk_category == "HIGH":
            create_notification(
                db,
                user_id=user.id,
                title=f"High-Risk {scan_type} Scan Alert ({risk_score}/100)",
                message=f"Flagged as {scam_type}. Review recommendations before authorizing any action.",
                severity="HIGH",
                related_type="SCAN",
                related_id=str(assessment_id),
            )
    except Exception as exc:
        db.rollback()
        print(f"[SQLAlchemy] Assessment save error: {type(exc).__name__}")

    mongo_manager.record_risk_assessment(
        {
            "scan_type": scan_type,
            "input_preview": safe_preview,
            "risk_score": risk_score,
            "risk_category": risk_category,
            "confidence": confidence,
            "scam_type": scam_type,
            "indicators": indicators,
            "model_version": model_version,
            "analysis_mode": analysis_mode,
            "user_id": user.id if user else None,
            "is_demo": False,
        }
    )
    return assessment_id


@router.post("/message", response_model=MessageAnalysisResponse)
def analyze_message(
    payload: MessageAnalysisRequest,
    db: Session = Depends(get_db),
    current_user: Optional[User] = Depends(get_optional_user),
):
    try:
        res = message_analyzer.analyze(payload.message, payload.language_hint)
        aid = _persist_assessment(
            db=db,
            scan_type="MESSAGE",
            input_preview=payload.message,
            risk_score=res["risk_score"],
            risk_category=res["category"],
            confidence=res["confidence"],
            scam_type=res["scam_type"],
            indicators=res["indicators"],
            feature_contributions=res["feature_contributions"],
            explanation=res["explanation"],
            recommended_action=res["recommendation"],
            model_version=res["model_version"],
            analysis_mode=res["analysis_mode"],
            user=current_user,
        )
        res["assessment_id"] = aid
        return res
    except Exception as exc:
        print(f"[AnalyzeMessage Error] {type(exc).__name__}")
        raise HTTPException(status_code=500, detail="Unable to analyze this message. Please try again.")


@router.post("/url", response_model=URLAnalysisResponse)
def analyze_url(
    payload: URLAnalysisRequest,
    db: Session = Depends(get_db),
    current_user: Optional[User] = Depends(get_optional_user),
):
    try:
        res = url_analyzer.analyze(payload.url, db=db)
        aid = _persist_assessment(
            db=db,
            scan_type="URL",
            input_preview=payload.url,
            risk_score=res["risk_score"],
            risk_category=res["category"],
            confidence=res["confidence"],
            scam_type="PHISHING_URL" if res["risk_score"] >= 70 else ("SUSPICIOUS_URL" if res["risk_score"] >= 30 else "LOW_RISK_URL"),
            indicators=res["warnings"],
            feature_contributions=res["feature_contributions"],
            explanation=res["explanation"],
            recommended_action=res["recommendation"],
            model_version=res["model_version"],
            analysis_mode=res["analysis_mode"],
            user=current_user,
        )
        res["assessment_id"] = aid
        return res
    except Exception as exc:
        print(f"[AnalyzeURL Error] {type(exc).__name__}")
        raise HTTPException(status_code=500, detail="Unable to analyze this URL. Please try again.")


@router.post("/upi", response_model=UPIAnalysisResponse)
def analyze_upi(
    payload: UPIAnalysisRequest,
    db: Session = Depends(get_db),
    current_user: Optional[User] = Depends(get_optional_user),
):
    try:
        res = upi_analyzer.analyze(payload.upi_id, db=db)
        aid = _persist_assessment(
            db=db,
            scan_type="UPI",
            input_preview=payload.upi_id,
            risk_score=res["risk_score"],
            risk_category=res["category"],
            confidence=0.84,
            scam_type=res["status"],
            indicators=res["suspicious_patterns"],
            feature_contributions=res["feature_contributions"],
            explanation=res["explanation"],
            recommended_action=res["recommendation"],
            model_version=res["model_version"],
            analysis_mode=res["analysis_mode"],
            user=current_user,
        )
        res["assessment_id"] = aid
        return res
    except Exception as exc:
        print(f"[AnalyzeUPI Error] {type(exc).__name__}")
        raise HTTPException(status_code=500, detail="Unable to analyze this UPI ID. Please try again.")


@router.post("/qr", response_model=QRAnalysisResponse)
def analyze_qr(
    payload: QRAnalysisRequest,
    db: Session = Depends(get_db),
    current_user: Optional[User] = Depends(get_optional_user),
):
    target_payload = (payload.qr_data or "").strip()
    if not target_payload:
        raise HTTPException(
            status_code=400,
            detail="Please provide decoded QR text or a UPI URI string. Uploaded QR images are decoded in-browser before analysis.",
        )
    try:
        res = qr_analyzer.analyze(target_payload, db=db)
        aid = _persist_assessment(
            db=db,
            scan_type="QR",
            input_preview=target_payload,
            risk_score=res["risk_score"],
            risk_category=res["category"],
            confidence=0.86,
            scam_type="RISKY_QR" if res["risk_score"] >= 70 else ("SUSPICIOUS_QR" if res["risk_score"] >= 30 else "LOW_RISK_QR"),
            indicators=res["reasons"],
            feature_contributions=res["feature_contributions"],
            explanation=res["explanation"],
            recommended_action=res["recommendation"],
            model_version=res["model_version"],
            analysis_mode=res["analysis_mode"],
            user=current_user,
        )
        res["assessment_id"] = aid
        return res
    except Exception as exc:
        print(f"[AnalyzeQR Error] {type(exc).__name__}")
        raise HTTPException(status_code=500, detail="Unable to analyze this QR payload. Please try again.")


@router.post("/transaction", response_model=TransactionAnalysisResponse)
def analyze_transaction(
    payload: TransactionAnalysisRequest,
    db: Session = Depends(get_db),
    current_user: Optional[User] = Depends(get_optional_user),
):
    try:
        hour = payload.hour if payload.hour is not None else 14
        if payload.hour is None and payload.time_str and ":" in payload.time_str:
            try:
                hour = int(payload.time_str.split(":", 1)[0])
            except ValueError:
                hour = 14

        res = transaction_anomaly_service.analyze(
            amount=payload.amount,
            hour=hour,
            is_new_recipient=payload.is_new_recipient,
            location=payload.location,
            device_id=payload.device_id,
            device_changed=payload.device_changed,
            frequency_today=payload.transaction_frequency_today,
            transaction_type=payload.transaction_type,
            payment_description=payload.payment_description or "",
            recipient_upi=payload.recipient_upi,
        )

        aid = _persist_assessment(
            db=db,
            scan_type="TRANSACTION",
            input_preview=f"INR {payload.amount:,.2f} ({payload.transaction_type}) to {payload.recipient_upi} at {hour:02d}:00",
            risk_score=res["risk_score"],
            risk_category=res["category"],
            confidence=res["confidence"],
            scam_type="TRANSACTION_ANOMALY" if res["risk_score"] >= 70 else ("SUSPICIOUS_TXN" if res["risk_score"] >= 30 else "NORMAL_TRANSACTION"),
            indicators=res["indicators"],
            feature_contributions=res["feature_contributions"],
            explanation=res["explanation"],
            recommended_action=res["recommendation"],
            model_version=res["model_version"],
            analysis_mode=res["analysis_mode"],
            user=current_user,
        )
        res["assessment_id"] = aid
        return res
    except Exception as exc:
        print(f"[AnalyzeTransaction Error] {type(exc).__name__}")
        raise HTTPException(status_code=500, detail="Unable to analyze this transaction. Please try again.")


@router.post("/screenshot/ocr")
async def extract_screenshot_ocr(
    file: UploadFile = File(...),
):
    """Validate uploaded screenshot image and run server-side Tesseract OCR when available."""
    data, ext, mime = await validate_image_upload(file)
    if is_server_ocr_available():
        text = screenshot_analyzer.extract_text_server_side(data)
        if text:
            return {
                "ocr_available": True,
                "ocr_engine": "SERVER_TESSERACT",
                "extracted_text": text,
                "content_type": mime,
                "size_bytes": len(data),
            }
    return {
        "ocr_available": False,
        "ocr_engine": "NONE_ON_SERVER",
        "extracted_text": "",
        "content_type": mime,
        "size_bytes": len(data),
        "message": "Server Tesseract binary is unavailable; client-side OCR (tesseract.js) or manual text entry should be used.",
    }


@router.post("/screenshot", response_model=ScreenshotAnalysisResponse)
def analyze_screenshot_text(
    payload: ScreenshotTextRequest,
    db: Session = Depends(get_db),
    current_user: Optional[User] = Depends(get_optional_user),
):
    try:
        res = screenshot_analyzer.analyze_text(
            extracted_text=payload.extracted_text,
            source_type=payload.source_type,
            ocr_engine=payload.ocr_engine,
            ocr_status="TEXT_CONFIRMED",
        )
        aid = _persist_assessment(
            db=db,
            scan_type="SCREENSHOT",
            input_preview=payload.extracted_text,
            risk_score=res["risk_score"],
            risk_category=res["category"],
            confidence=res["confidence"],
            scam_type=res["scam_type"],
            indicators=res["indicators"],
            feature_contributions=res["feature_contributions"],
            explanation=res["explanation"],
            recommended_action=res["recommendation"],
            model_version=res["model_version"],
            analysis_mode=res["analysis_mode"],
            user=current_user,
        )
        res["assessment_id"] = aid
        return res
    except Exception as exc:
        print(f"[AnalyzeScreenshot Error] {type(exc).__name__}")
        raise HTTPException(status_code=500, detail="Unable to analyze screenshot text. Please try again.")


@router.post("/unified", response_model=UnifiedRiskResponse)
def analyze_unified(
    payload: UnifiedRiskRequest,
    db: Session = Depends(get_db),
    current_user: Optional[User] = Depends(get_optional_user),
):
    try:
        res = fraud_risk_engine.evaluate_unified(
            message=payload.message,
            url=payload.url,
            upi_id=payload.upi_id,
            qr_data=payload.qr_data,
            amount=payload.amount,
            transaction_data=payload.transaction_data,
            db=db,
        )
        preview = payload.message or payload.upi_id or payload.url or payload.qr_data or "Unified scan"
        aid = _persist_assessment(
            db=db,
            scan_type="UNIFIED",
            input_preview=preview,
            risk_score=res["overall_risk_score"],
            risk_category=res["category"],
            confidence=res["confidence"],
            scam_type=res["scam_type"],
            indicators=res["all_indicators"],
            feature_contributions=res["feature_contributions"],
            explanation=res["explanation"],
            recommended_action=res["recommended_action"],
            model_version=res["model_version"],
            analysis_mode=res["analysis_mode"],
            user=current_user,
        )
        res["assessment_id"] = aid
        return res
    except Exception as exc:
        print(f"[AnalyzeUnified Error] {type(exc).__name__}")
        raise HTTPException(status_code=500, detail="Unable to complete unified analysis. Please try again.")
