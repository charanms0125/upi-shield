import io
import re
import shutil
from datetime import datetime
from typing import Any, Dict, List, Optional

from app.core.security import classify_risk_score
from app.services.message_analyzer import message_analyzer

SCAM_KEYWORDS = [
    "kyc", "blocked", "suspended", "urgent", "immediately", "verify", "otp",
    "upi pin", "pin", "cashback", "refund", "lottery", "winner", "prize",
    "power cut", "electricity", "disconnected", "anydesk", "teamviewer",
    "arrest", "police", "cbi", "parcel", "money laundering", "telegram",
    "work from home", "pay rs", "send ₹", "verification fee", "bonus", "reward",
]

IMPERSONATED_ORGS = [
    "SBI", "YONO", "HDFC", "ICICI", "Axis Bank", "Kotak", "Paytm", "PhonePe",
    "Google Pay", "GPay", "BHIM", "NPCI", "RBI", "BESCOM", "MSEDCL", "CBI",
    "Cyber Crime", "Delhi Police", "Amazon", "Flipkart", "KBC",
]


def is_server_ocr_available() -> bool:
    if shutil.which("tesseract") is None:
        return False
    try:
        import pytesseract  # noqa: F401
        from PIL import Image  # noqa: F401
        return True
    except ImportError:
        return False


class ScreenshotAnalyzerService:
    """
    Preprocesses OCR text extracted from payment / SMS / WhatsApp / cashback screenshots,
    runs scam pattern + keyword + impersonation analysis, and ALWAYS warns that screenshots
    are never verified proof of a completed transaction.
    """

    def extract_text_server_side(self, image_bytes: bytes) -> Optional[str]:
        if not is_server_ocr_available():
            return None
        try:
            import pytesseract
            from PIL import Image

            img = Image.open(io.BytesIO(image_bytes)).convert("L")
            text = pytesseract.image_to_string(img, lang="eng+hin+kan")
            return text.strip() or None
        except Exception as exc:
            print(f"[ScreenshotAnalyzer] Server OCR failed ({type(exc).__name__}).")
            return None

    def preprocess_ocr_text(self, raw_text: str) -> str:
        # Collapse excessive whitespace and normalize common OCR artifacts
        cleaned = re.sub(r"[ \t]+", " ", raw_text or "")
        cleaned = re.sub(r"\n{3,}", "\n\n", cleaned)
        return cleaned.strip()

    def analyze_text(
        self,
        extracted_text: str,
        source_type: str = "SMS_SCREENSHOT",
        ocr_engine: str = "CLIENT_TESSERACT_JS",
        ocr_status: str = "TEXT_CONFIRMED",
    ) -> Dict[str, Any]:
        cleaned = self.preprocess_ocr_text(extracted_text)
        msg_res = message_analyzer.analyze(cleaned)
        lower_text = cleaned.lower()

        matched_keywords = [kw for kw in SCAM_KEYWORDS if kw in lower_text]
        impersonation_signals = [org for org in IMPERSONATED_ORGS if org.lower() in lower_text]

        indicators = list(msg_res["indicators"])
        contributions = dict(msg_res["feature_contributions"])
        risk_score = float(msg_res["risk_score"])

        # Payment screenshot tamper / fake credit cue check
        if source_type == "PAYMENT_SCREENSHOT":
            if any(k in lower_text for k in ("successful", "paid", "completed", "credited", "debited")):
                indicators.append("Payment receipt text detected — verify directly in your official bank/UPI history (screenshots can be forged).")
                if risk_score < 35:
                    risk_score = max(risk_score, 32.0)
                    contributions["Unverified Payment Screenshot"] = 20.0

        risk_score = round(min(max(risk_score, 2.0), 99.0), 1)
        category = classify_risk_score(risk_score)

        explanation = (
            f"Analyzed {len(cleaned)} characters of extracted screenshot text ({source_type}) using {msg_res['analysis_mode']}. "
            f"Found {len(matched_keywords)} suspicious keyword(s) and {len(impersonation_signals)} organization reference(s)."
        )

        return {
            "extracted_text": cleaned,
            "source_type": source_type,
            "ocr_engine": ocr_engine,
            "ocr_status": ocr_status,
            "risk_score": risk_score,
            "category": category,
            "confidence": msg_res["confidence"],
            "scam_type": msg_res["scam_type"],
            "detected_language": msg_res["detected_language"],
            "language_display": msg_res["language_display"],
            "indicators": indicators,
            "matched_keywords": matched_keywords[:15],
            "impersonation_signals": impersonation_signals[:10],
            "feature_contributions": contributions,
            "explanation": explanation,
            "recommendation": msg_res["recommendation"],
            "safe_to_proceed": category == "LOW" and source_type != "PAYMENT_SCREENSHOT",
            "model_version": msg_res["model_version"],
            "analysis_mode": msg_res["analysis_mode"],
            "analyzed_at": datetime.utcnow().isoformat() + "Z",
            "credential_warning": msg_res.get("credential_warning"),
        }


screenshot_analyzer = ScreenshotAnalyzerService()
