import os
from datetime import datetime
from typing import Any, Dict, List

import joblib
import numpy as np

from app.core.security import classify_risk_score
from app.ml.train_models import ARTIFACTS_DIR, MODEL_VERSION_ANOMALY
from app.services.message_analyzer import INDICATORS_DEF

# Synthetic baseline behavioral profile (for demonstration; real deployments compute per-user baselines)
BASELINE_PROFILE = {
    "avg_amount": 450.0,
    "active_start_hour": 8,
    "active_end_hour": 22,
    "home_location": "Bengaluru, IN",
    "trusted_devices": {"Pixel_Device_Default", "Demo_Device_1", "Primary_Device", "Pixel_7_Pro_Trusted"},
}


class TransactionAnomalyService:
    """
    Deterministic transaction risk analyzer fusing:
    - Trained Isolation Forest anomaly model (when artifact exists)
    - Transparent contextual heuristics (amount, hour, recipient novelty, location, device, velocity, type, memo)
    Zero random numbers are used during inference.
    """

    def __init__(self):
        self.model = None
        self.model_version = MODEL_VERSION_ANOMALY
        self._load_model()

    def _load_model(self):
        model_path = os.path.join(ARTIFACTS_DIR, "anomaly_detector.joblib")
        if os.path.exists(model_path):
            try:
                self.model = joblib.load(model_path)
                self.model_version = MODEL_VERSION_ANOMALY
                return
            except Exception as exc:
                print(f"[AnomalyService] Model load failed ({type(exc).__name__}); using rule fallback.")
        self.model = None
        self.model_version = "anomaly-rules-fallback-v2.0"

    def reload_model(self):
        self._load_model()

    def analyze(
        self,
        amount: float,
        hour: int = 14,
        is_new_recipient: bool = False,
        location: str = "Bengaluru, IN",
        device_id: str = "Primary_Device",
        device_changed: bool = False,
        frequency_today: int = 2,
        transaction_type: str = "P2P",
        payment_description: str = "",
        recipient_upi: str = "",
    ) -> Dict[str, Any]:
        indicators: List[str] = []
        feature_contributions: Dict[str, float] = {}

        # 1. Amount deviation (deterministic)
        if amount <= BASELINE_PROFILE["avg_amount"] * 3:
            amount_anomaly_pct = round(min((amount / 1350.0) * 18.0, 18.0), 1)
        elif amount <= 10000:
            amount_anomaly_pct = round(35.0 + (amount - 1350.0) / (10000.0 - 1350.0) * 35.0, 1)
        else:
            amount_anomaly_pct = round(min(72.0 + (amount / 50000.0) * 24.0, 98.0), 1)

        if amount_anomaly_pct >= 60:
            indicators.append(
                f"Large amount deviation (₹{amount:,.2f} vs illustrative baseline ₹{BASELINE_PROFILE['avg_amount']:,.0f})"
            )
            feature_contributions["Amount Deviation"] = round(amount_anomaly_pct * 0.30, 1)
        elif amount in (1.0, 2.0, 5.0, 10.0) and transaction_type in ("COLLECT", "QR"):
            indicators.append(f"Small token probe (₹{amount:g}) on {transaction_type} request")
            feature_contributions["Token Probe"] = 14.0

        # 2. Time-of-day anomaly (deterministic — no np.random!)
        safe_hour = max(0, min(23, int(hour)))
        if BASELINE_PROFILE["active_start_hour"] <= safe_hour <= BASELINE_PROFILE["active_end_hour"]:
            time_anomaly_pct = 8.0
        elif safe_hour in (23, 0, 6, 7):
            time_anomaly_pct = 45.0
            indicators.append(f"Off-peak transaction window ({safe_hour:02d}:00)")
            feature_contributions["Off-Peak Hour"] = 12.0
        else:
            time_anomaly_pct = 84.0
            indicators.append(f"Nocturnal high-risk activity window ({safe_hour:02d}:00)")
            feature_contributions["Nocturnal Transfer Window"] = 18.0

        # 3. Recipient novelty
        if is_new_recipient:
            recipient_novelty_pct = 88.0
            indicators.append("First-time unverified beneficiary")
            feature_contributions["New Recipient"] = 16.0
        else:
            recipient_novelty_pct = 8.0

        # 4. Location shift
        is_unusual_location = location.strip().lower() != BASELINE_PROFILE["home_location"].lower()
        if is_unusual_location:
            location_anomaly_pct = 74.0
            indicators.append(f"Unusual geo-location ({location} vs baseline {BASELINE_PROFILE['home_location']})")
            feature_contributions["Geographic Shift"] = 14.0
        else:
            location_anomaly_pct = 8.0

        # 5. Device anomaly
        if device_changed or device_id not in BASELINE_PROFILE["trusted_devices"]:
            device_anomaly_pct = 82.0
            indicators.append(f"Unrecognized or changed device ({device_id})")
            feature_contributions["Device Change"] = 14.0
        else:
            device_anomaly_pct = 6.0

        # 6. Velocity & transaction type bonus
        velocity_boost = 0.0
        if frequency_today >= 6:
            velocity_boost = min((frequency_today - 5) * 3.0, 14.0)
            indicators.append(f"Elevated daily transfer velocity ({frequency_today} txns today)")
            feature_contributions["High Velocity"] = round(velocity_boost, 1)

        type_boost = 0.0
        if transaction_type == "COLLECT":
            type_boost = 10.0
            indicators.append("Incoming COLLECT request (approving with PIN debits your account)")
            feature_contributions["Collect Request Type"] = 10.0

        # 7. Payment memo / description keyword check
        memo_boost = 0.0
        if payment_description and len(payment_description.strip()) >= 3:
            memo_lower = payment_description.lower()
            for name, patterns, _ in INDICATORS_DEF:
                if any(re_match for p in patterns for re_match in [__import__("re").search(p, memo_lower, __import__("re").IGNORECASE)] if re_match):
                    memo_boost += 8.0
                    indicators.append(f"Payment description matches '{name}'")
                    break
            memo_boost = min(memo_boost, 18.0)
            if memo_boost > 0:
                feature_contributions["Suspicious Payment Note"] = memo_boost

        # 8. Isolation Forest inference (ACTUALLY fused into final score!)
        features = np.array([[
            float(amount),
            float(safe_hour),
            1.0 if is_new_recipient else 0.0,
            1.0 if is_unusual_location else 0.0,
            1.0 if (device_changed or device_anomaly_pct > 50) else 0.0,
            float(frequency_today),
        ]])

        analysis_mode = "RULE_BASED_FALLBACK"
        model_version = "anomaly-rules-fallback-v2.0"
        if self.model is not None:
            try:
                decision = float(self.model.decision_function(features)[0])
                iso_score = round(float(1.0 / (1.0 + np.exp(decision * 5.0))), 3)
                analysis_mode = "HYBRID_ML"
                model_version = self.model_version
                feature_contributions["Isolation Forest Signal"] = round(iso_score * 30.0, 1)
            except Exception as exc:
                print(f"[AnomalyService] Inference error ({type(exc).__name__}); using rule fallback.")
                iso_score = round(min((amount_anomaly_pct + time_anomaly_pct + recipient_novelty_pct) / 300.0, 0.99), 3)
        else:
            iso_score = round(min((amount_anomaly_pct + time_anomaly_pct + recipient_novelty_pct) / 300.0, 0.99), 3)

        contextual_score = (
            (amount_anomaly_pct * 0.30)
            + (time_anomaly_pct * 0.18)
            + (recipient_novelty_pct * 0.22)
            + (location_anomaly_pct * 0.15)
            + (device_anomaly_pct * 0.15)
        )

        if analysis_mode == "HYBRID_ML":
            fused_score = (contextual_score * 0.70) + (iso_score * 100.0 * 0.30) + velocity_boost + type_boost + memo_boost
        else:
            fused_score = contextual_score + velocity_boost + type_boost + memo_boost

        # Severe combined anomaly boost
        if amount >= 20000 and is_new_recipient and time_anomaly_pct >= 80:
            fused_score = max(fused_score, 85.0)

        risk_score = round(min(max(fused_score, 3.0), 99.0), 1)
        category = classify_risk_score(risk_score)

        if category == "HIGH":
            recommendation = (
                "High-risk transaction anomaly detected. Pause before entering your UPI PIN and independently verify the beneficiary."
            )
            safe = False
        elif category == "SUSPICIOUS":
            recommendation = (
                "Moderate deviation from baseline patterns. Confirm payee identity, amount, and payment purpose before proceeding."
            )
            safe = False
        else:
            recommendation = "Transaction parameters align closely with the illustrative baseline profile."
            safe = True

        explanation = (
            f"Scored {risk_score}/100 ({category}) via "
            f"{'Isolation Forest ML + contextual rules' if analysis_mode == 'HYBRID_ML' else 'rule-based fallback (ML artifact unavailable)'}. "
            f"Isolation Forest anomaly probability: {round(iso_score * 100, 1)}%."
        )

        return {
            "risk_score": risk_score,
            "category": category,
            "confidence": round(0.55 + 0.35 * abs(iso_score - 0.5) * 2, 2) if analysis_mode == "HYBRID_ML" else 0.65,
            "amount_anomaly_pct": amount_anomaly_pct,
            "time_anomaly_pct": time_anomaly_pct,
            "recipient_novelty_pct": recipient_novelty_pct,
            "location_anomaly_pct": location_anomaly_pct,
            "device_anomaly_pct": device_anomaly_pct,
            "isolation_forest_score": iso_score,
            "indicators": indicators if indicators else ["Consistent with baseline amount, time, location, and device."],
            "feature_contributions": feature_contributions if feature_contributions else {"Baseline Behavior": 3.0},
            "explanation": explanation,
            "recommendation": recommendation,
            "safe_to_proceed": safe,
            "model_version": model_version,
            "analysis_mode": analysis_mode,
            "analyzed_at": datetime.utcnow().isoformat() + "Z",
        }


transaction_anomaly_service = TransactionAnomalyService()
