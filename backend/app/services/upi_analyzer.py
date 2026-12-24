import re
from datetime import datetime
from typing import Any, Dict, List, Optional

from sqlalchemy.orm import Session

from app.core.security import classify_risk_score
from app.database.models import FraudReport, SuspiciousEntity, UPIIdentifier

VALID_HANDLES = {
    "okaxis", "oksbi", "okhdfcbank", "okicici", "ybl", "ibl", "axl",
    "paytm", "apl", "barodampay", "federal", "indus", "kotak", "upi",
    "icici", "hdfcbank", "axis", "sbi", "ptyes", "ptaxis", "pthdfc", "ptsbi",
}

SUSPICIOUS_UPI_KEYWORDS = [
    "support", "helpdesk", "helpline", "nodal", "refund", "kyc", "officer",
    "verification", "customercare", "reward", "prize", "cbi", "police",
    "claim", "bill", "urgent", "headquarters", "dept", "executive", "admin",
    "agent", "tollfree", "settlement", "lottery", "winner",
]

VPA_PATTERN = re.compile(r"^[a-zA-Z0-9._-]{2,64}@[a-zA-Z0-9.-]{2,32}$")


class UPIAnalyzerService:
    def analyze(self, upi_id: str, db: Optional[Session] = None) -> Dict[str, Any]:
        normalized = (upi_id or "").strip().lower()
        patterns: List[str] = []
        feature_contributions: Dict[str, float] = {}
        risk_score = 5.0

        if not VPA_PATTERN.match(normalized):
            return {
                "upi_id": upi_id,
                "handle": "invalid",
                "display_name": None,
                "risk_score": 82.0,
                "category": "HIGH",
                "status": "HIGH_RISK",
                "report_count": 0,
                "connected_entities_count": 0,
                "is_verified_merchant": False,
                "suspicious_patterns": ["Malformed UPI ID format (expected handle@psp)."],
                "feature_contributions": {"Invalid VPA Syntax": 77.0},
                "explanation": "Scored 82.0/100 (HIGH) because the identifier does not follow valid UPI VPA syntax.",
                "recommendation": "Do NOT send money to a malformed UPI ID.",
                "model_version": "upi-rules-v2.0",
                "analysis_mode": "RULE_AND_DB_INTELLIGENCE",
                "analyzed_at": datetime.utcnow().isoformat() + "Z",
            }

        username, handle = normalized.split("@", 1)

        # 1. PSP handle check
        if handle not in VALID_HANDLES:
            patterns.append(f"Uncommon or unlisted PSP handle '@{handle}'")
            feature_contributions["Uncommon PSP Handle"] = 14.0
            risk_score += 14.0

        # 2. Deceptive social-engineering keywords in username
        matched_keywords = [kw for kw in SUSPICIOUS_UPI_KEYWORDS if kw in username]
        if matched_keywords:
            patterns.append(f"Deceptive impersonation/lure keyword(s): {', '.join(matched_keywords[:5])}")
            weight = min(len(matched_keywords) * 18.0, 46.0)
            feature_contributions["Deceptive Keywords"] = weight
            risk_score += weight

        # 3. Excessive numeric digits
        digits_count = sum(ch.isdigit() for ch in username)
        if digits_count >= 5:
            patterns.append("High digit count suggesting a disposable or auto-generated VPA")
            feature_contributions["Disposable VPA Pattern"] = 14.0
            risk_score += 14.0

        # 4. Real database lookups (UPIIdentifier + SuspiciousEntity + FraudReport)
        report_count = 0
        connected_entities = 0
        is_verified = False

        if db is not None:
            try:
                record = db.query(UPIIdentifier).filter(UPIIdentifier.upi_id == normalized).first()
                if record:
                    report_count = max(report_count, int(record.report_count or 0))
                    connected_entities = int(record.connected_entities_count or 0)
                    is_verified = bool(record.verified_merchant)
                    if not is_verified and record.risk_score > risk_score:
                        risk_score = max(risk_score, float(record.risk_score))

                entity = (
                    db.query(SuspiciousEntity)
                    .filter(SuspiciousEntity.entity_type == "UPI", SuspiciousEntity.entity_value == normalized)
                    .first()
                )
                if entity and entity.verification_status != "BENIGN":
                    report_count = max(report_count, int(entity.report_count or 0))
                    patterns.append(
                        f"Listed in watchlist as {entity.verification_status} (source: {entity.source})"
                    )
                    feature_contributions["Watchlist Match"] = 28.0
                    risk_score = max(risk_score, float(entity.risk_score))

                live_reports = (
                    db.query(FraudReport)
                    .filter(FraudReport.reported_upi == normalized)
                    .count()
                )
                if live_reports > 0:
                    report_count = max(report_count, live_reports)
                    patterns.append(
                        f"{live_reports} user-submitted report(s) recorded (unverified reports do not confirm fraud)"
                    )
                    feature_contributions["User Reports"] = min(live_reports * 10.0, 28.0)
                    risk_score += min(live_reports * 8.0, 20.0)
            except Exception as exc:
                print(f"[UPIAnalyzer] DB lookup error: {type(exc).__name__}")

        if report_count > 0 and not any("report" in p.lower() for p in patterns):
            patterns.append(f"Referenced in {report_count} synthetic/community intelligence report(s)")
            feature_contributions["Intelligence Reports"] = min(report_count * 3.0, 30.0)
            risk_score += min(report_count * 3.0, 28.0)

        if connected_entities >= 3:
            patterns.append(f"Linked to {connected_entities} entity nodes in synthetic graph")
            feature_contributions["Graph Links"] = min(connected_entities * 2.5, 18.0)
            risk_score += min(connected_entities * 2.5, 18.0)

        if is_verified and report_count == 0:
            risk_score = 4.0
            patterns = ["Marked as sample verified merchant in synthetic demo directory (verify independently in your UPI app)."]
            feature_contributions = {"Sample Merchant Allowlist": -30.0}

        risk_score = round(min(max(risk_score, 2.0), 99.0), 1)
        category = classify_risk_score(risk_score)
        status = "HIGH_RISK" if category == "HIGH" else ("SUSPICIOUS" if category == "SUSPICIOUS" else "LOW_RISK")

        if category == "HIGH":
            recommendation = (
                "High risk indicators present. Do NOT transfer money until recipient identity is verified independently."
            )
        elif category == "SUSPICIOUS":
            recommendation = (
                "Suspicious signals found. Confirm the payee's real name and purpose directly with a trusted source."
            )
        else:
            recommendation = (
                "No strong risk indicators found in local records. Always confirm the displayed bank payee name before entering your UPI PIN."
            )

        explanation = (
            f"Scored {risk_score}/100 ({category}) using VPA syntax rules and local database records "
            f"(reports={report_count}, graph_links={connected_entities})."
        )

        return {
            "upi_id": normalized,
            "handle": handle,
            "display_name": username.replace(".", " ").replace("_", " ").title(),
            "risk_score": risk_score,
            "category": category,
            "status": status,
            "report_count": report_count,
            "connected_entities_count": connected_entities,
            "is_verified_merchant": is_verified,
            "suspicious_patterns": patterns if patterns else ["Standard VPA syntax; no adverse local records found."],
            "feature_contributions": feature_contributions if feature_contributions else {"Normal Format Baseline": 5.0},
            "explanation": explanation,
            "recommendation": recommendation,
            "model_version": "upi-rules-v2.0",
            "analysis_mode": "RULE_AND_DB_INTELLIGENCE",
            "analyzed_at": datetime.utcnow().isoformat() + "Z",
        }


upi_analyzer = UPIAnalyzerService()
