import math
import re
from datetime import datetime
from typing import Any, Dict, List, Optional
from urllib.parse import parse_qs, urlparse

from sqlalchemy.orm import Session

from app.core.security import classify_risk_score
from app.services.upi_analyzer import upi_analyzer
from app.services.url_analyzer import url_analyzer

SUSPICIOUS_NOTE_KEYWORDS = (
    "kyc", "verify", "verification", "refund", "cashback", "prize", "lottery",
    "pin", "otp", "urgent", "blocked", "disconnect", "power cut", "bail", "arrest", "fine",
)


class QRAnalyzerService:
    """
    Parses standard UPI payment URIs (upi://pay?pa=...&pn=...&am=...&cu=...&tn=...)
    and evaluates destination risk WITHOUT ever initiating a payment.
    """

    def parse_upi_uri(self, payload: str) -> Dict[str, Any]:
        clean_str = (payload or "").strip()
        if not clean_str:
            return {"is_valid": False, "error": "Empty QR payload."}

        if not clean_str.lower().startswith("upi://pay"):
            if "@" in clean_str and " " not in clean_str and "://" not in clean_str:
                return {
                    "is_valid": True,
                    "is_raw_vpa": True,
                    "pa": clean_str,
                    "pn": None,
                    "am": None,
                    "am_raw": None,
                    "amount_error": None,
                    "cu": "INR",
                    "tn": None,
                    "decoded_params": {"pa": clean_str, "note": "Direct VPA string (not full upi://pay URI)"},
                }
            return {"is_valid": False, "error": "Payload is not a valid UPI payment URI (expected upi://pay?...)."}

        try:
            parsed = urlparse(clean_str)
            qs = parse_qs(parsed.query, keep_blank_values=False)

            pa = qs.get("pa", [None])[0]
            pn = qs.get("pn", [None])[0]
            am_raw = qs.get("am", [None])[0]
            cu = (qs.get("cu", ["INR"])[0] or "INR").upper()
            tn = qs.get("tn", [None])[0] or qs.get("tr", [None])[0]

            amount: Optional[float] = None
            amount_error: Optional[str] = None
            if am_raw is not None:
                try:
                    val = float(am_raw)
                    if not math.isfinite(val) or val <= 0:
                        amount_error = f"Invalid pre-set amount '{am_raw}' (must be a positive finite number)."
                    else:
                        amount = round(val, 2)
                except ValueError:
                    amount_error = f"Malformed non-numeric amount parameter '{am_raw}'."

            decoded_params = {k: v[0] for k, v in qs.items() if v}
            return {
                "is_valid": bool(pa and pa.strip()),
                "is_raw_vpa": False,
                "pa": pa.strip() if pa else None,
                "pn": pn.strip() if pn else None,
                "am": amount,
                "am_raw": am_raw,
                "amount_error": amount_error,
                "cu": cu,
                "tn": tn.strip() if tn else None,
                "url_param": qs.get("url", [None])[0],
                "mode": qs.get("mode", [None])[0],
                "decoded_params": decoded_params,
                "error": None if pa else "Missing required payee address parameter ('pa').",
            }
        except Exception:
            return {"is_valid": False, "error": "Unable to parse UPI URI query parameters."}

    def analyze(self, qr_payload: str, db: Optional[Session] = None) -> Dict[str, Any]:
        parsed = self.parse_upi_uri(qr_payload)
        now_iso = datetime.utcnow().isoformat() + "Z"

        if not parsed.get("is_valid"):
            # If QR contains a web URL instead of UPI URI, still inspect URL statically!
            extra_reasons = [parsed.get("error") or "Invalid or non-compliant UPI QR payload structure."]
            risk_score = 72.0
            contributions: Dict[str, float] = {"Invalid UPI QR Payload": 67.0}
            if qr_payload.strip().lower().startswith(("http://", "https://")):
                url_res = url_analyzer.analyze(qr_payload.strip(), db=db)
                extra_reasons.append(f"QR encodes a web URL ({url_res['domain']}), not a UPI payment URI.")
                extra_reasons.extend(url_res["warnings"])
                risk_score = max(url_res["risk_score"], 45.0)
                contributions = {f"URL: {k}": v for k, v in url_res["feature_contributions"].items()}

            return {
                "raw_payload": qr_payload,
                "is_valid_upi_qr": False,
                "payee_upi": None,
                "payee_name": None,
                "amount": None,
                "currency": "INR",
                "transaction_ref": None,
                "decoded_params": {},
                "risk_score": round(risk_score, 1),
                "category": classify_risk_score(risk_score),
                "reasons": extra_reasons,
                "feature_contributions": contributions,
                "explanation": f"Payload is not a valid UPI QR ({parsed.get('error') or 'unrecognized format'}).",
                "recommendation": "Do NOT authorize payments or open embedded links from unrecognized QR codes.",
                "safe_to_proceed": False,
                "model_version": "qr-parser-v2.0",
                "analysis_mode": "UPI_URI_PARSER_AND_RULES",
                "analyzed_at": now_iso,
            }

        payee_upi = parsed["pa"]
        payee_name = parsed.get("pn")
        amount = parsed.get("am")
        currency = parsed.get("cu", "INR")
        note = parsed.get("tn")
        decoded_params = parsed.get("decoded_params", {})

        upi_res = upi_analyzer.analyze(payee_upi, db=db)
        risk_score = float(upi_res["risk_score"])
        reasons: List[str] = list(upi_res["suspicious_patterns"])
        contributions: Dict[str, float] = dict(upi_res["feature_contributions"])

        # Parameter integrity & scam checks
        if parsed.get("amount_error"):
            reasons.append(parsed["amount_error"])
            contributions["Malformed Amount Param"] = 25.0
            risk_score += 25.0

        if amount is not None:
            if amount > 10000:
                reasons.append(f"High pre-set QR amount (₹{amount:,.2f}) is unusual for standard merchant static QRs.")
                contributions["High Pre-set Amount"] = 18.0
                risk_score += 18.0
            elif amount in (1.0, 2.0, 5.0, 10.0):
                reasons.append(f"Small token amount (₹{amount:g}) commonly used in 'Pay ₹1/₹10 to verify or receive refund' traps.")
                contributions["Token Verification Amount"] = 16.0
                risk_score += 16.0

        if currency != "INR":
            reasons.append(f"Unexpected currency code '{currency}' (standard Indian UPI uses INR).")
            contributions["Unusual Currency"] = 15.0
            risk_score += 15.0

        if not payee_name:
            reasons.append("Payee display name ('pn') is missing from the QR payload — verify identity carefully.")
            contributions["Missing Payee Name"] = 8.0
            risk_score += 8.0

        if note:
            note_lower = note.lower()
            note_hits = [kw for kw in SUSPICIOUS_NOTE_KEYWORDS if kw in note_lower]
            if note_hits:
                reasons.append(f"Suspicious wording in QR note ('tn'/'tr'): {', '.join(note_hits[:5])}.")
                contributions["Suspicious QR Note"] = min(len(note_hits) * 10.0, 24.0)
                risk_score += min(len(note_hits) * 10.0, 24.0)
            if re.search(r"https?://", note_lower):
                reasons.append("QR transaction note contains an embedded URL.")
                contributions["Embedded URL in Note"] = 18.0
                risk_score += 18.0

        if parsed.get("url_param"):
            embedded = url_analyzer.analyze(parsed["url_param"], db=db)
            if embedded["risk_score"] >= 30:
                reasons.append(f"Embedded QR 'url' parameter looks risky ({embedded['domain']}: {embedded['risk_score']}/100).")
                contributions["Embedded QR URL"] = 16.0
                risk_score += 16.0

        # A valid UPI URI is never blindly zero-risk
        risk_score = round(min(max(risk_score, 5.0), 99.0), 1)
        category = classify_risk_score(risk_score)

        if category == "HIGH":
            recommendation = (
                "Do NOT scan-to-pay this QR code. Remember: scanning a QR code and entering your UPI PIN ALWAYS sends money — it never receives money."
            )
            safe = False
        elif category == "SUSPICIOUS":
            recommendation = (
                "Review the payee UPI ID, name, and pre-set amount carefully before considering any payment. Never enter your UPI PIN to claim refunds."
            )
            safe = False
        else:
            recommendation = (
                "No high-risk signals detected, though a valid UPI URI does not guarantee trustworthiness. Always verify the bank payee name inside your UPI app."
            )
            safe = True

        explanation = (
            f"Decoded UPI QR pointing to '{payee_upi}' (amount: "
            f"{f'₹{amount:,.2f}' if amount is not None else 'open'}). "
            f"Risk score: {risk_score}/100 ({category}). No payment has been initiated."
        )

        return {
            "raw_payload": qr_payload,
            "is_valid_upi_qr": True,
            "payee_upi": payee_upi,
            "payee_name": payee_name or "Not Provided",
            "amount": amount,
            "currency": currency,
            "transaction_ref": note,
            "decoded_params": decoded_params,
            "risk_score": risk_score,
            "category": category,
            "reasons": reasons if reasons else ["Valid UPI URI format with no adverse local indicators."],
            "feature_contributions": contributions if contributions else {"Baseline QR Check": 5.0},
            "explanation": explanation,
            "recommendation": recommendation,
            "safe_to_proceed": safe,
            "model_version": "qr-parser-v2.0",
            "analysis_mode": "UPI_URI_PARSER_AND_RULES",
            "analyzed_at": now_iso,
        }


qr_analyzer = QRAnalyzerService()
