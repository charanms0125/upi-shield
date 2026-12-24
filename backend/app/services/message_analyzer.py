import os
import re
from datetime import datetime
from typing import Any, Dict, List, Optional, Tuple

import joblib

from app.core.masking import contains_sensitive_credentials
from app.core.security import classify_risk_score
from app.ml.train_models import ARTIFACTS_DIR, MODEL_VERSION_NLP

LANGUAGE_MAP = {
    "en": "English",
    "hi": "Hindi (हिंदी)",
    "kn": "Kannada (ಕನ್ನಡ)",
    "te": "Telugu (తెలుగు)",
    "ta": "Tamil (தமிழ்)",
    "mr": "Marathi (मराठी)",
}

INDICATORS_DEF = [
    (
        "Urgency language",
        [
            r"\burgently?\b", r"\bimmediately\b", r"\btoday\b", r"within\s+\d+\s*(hours?|hrs?|minutes?|mins?)",
            r"24\s*hours?", r"blocked\s+today", r"\bexpire[ds]?\b", r"\bdeactivate[ds]?\b", r"midnight",
            r"तुरंत", r"तत्काल", r"आज\s*ही", r"तातडीने", r"ತಕ್ಷಣ", r"ಕೂಡಲೇ", r"ಇಂದೇ",
            r"వెంటనే", r"ఈరోజే", r"உடனடியாக", r"இன்றே", r"jaldi",
        ],
        20.0,
    ),
    (
        "Threat / fear coercion",
        [
            r"\bblocked\b", r"\bsuspended\b", r"\bterminated\b", r"\barrest\b", r"\bpolice\b", r"\bwarrant\b",
            r"power\s+cut", r"disconnected", r"black\s*out", r"de-activated", r"money\s+laundering",
            r"बंद\s*कर", r"सस्पेंड", r"गिरफ्तारी", r"कारवाई", r"ಸ್ಥಗಿತ", r"ರದ್ದು", r"ಕಡಿತ",
            r"నిలిపివే", r"అరెస్ట్", r"முடக்கப்படும்", r"கைது", r"band\s+ho\s+jayega",
        ],
        22.0,
    ),
    (
        "Payment / advance fee request",
        [
            r"\bpay\b", r"send\s+(rs\.?|inr|₹)", r"\btransfer\b", r"\bdeposit\b", r"\bre\.?\s*1\b",
            r"verification\s+fee", r"gst\s+fee", r"clear\s+balance", r"bail\s+bond", r"refundable\s+deposit",
            r"शुल्क", r"पैसे\s*भेजें", r"भुगतान", r"ಪಾವತಿಸಿ", r"ಹಣ\s*ಕಳುಹಿಸಿ",
            r"చెల్లించండి", r"డబ్బు\s*పంపండి", r"செலுத்தவும்", r"பணம்\s*அனுப்பவும்", r"पाठवून",
        ],
        24.0,
    ),
    (
        "Credential / PIN / OTP solicitation",
        [
            r"upi\s*pin", r"enter\s*(your\s*)?(?:\d[- ]?digit\s*)?pin", r"share\s+(the\s+)?(?:6[- ]digit\s+)?otp",
            r"\botp\b.*(share|send|tell|enter|batao)", r"enter\s+pin\s+to\s+(receive|credit|claim)",
            r"\bcvv\b", r"पिन\s*दर्ज", r"ओटीपी\s*बताएं", r"ಪಾಸ್‌ವರ್ಡ್", r"ಪಿನ್\s*ನಮೂದಿಸಿ",
            r"పిన్\s*ఎంటర్", r"ரகசிய\s*எண்",
        ],
        28.0,
    ),
    (
        "Organization impersonation",
        [
            r"\bsbi\b", r"\byono\b", r"\bhdfc\b", r"\bicici\b", r"axis\s*bank", r"\bpaytm\b", r"\bphonepe\b",
            r"google\s*pay", r"\bgpay\b", r"\bbhim\b", r"\bbescom\b", r"\bmsedcl\b", r"\bcbi\b",
            r"cyber\s*crime\s*police", r"delhi\s*police", r"\bnpci\b", r"\brbi\b", r"\bkbc\b",
        ],
        14.0,
    ),
    (
        "Suspicious link / portal",
        [
            r"https?://[^\s]+", r"bit\.ly", r"tinyurl", r"\.xyz\b", r"\.top\b", r"\.click\b",
            r"\.online\b", r"\.cc\b", r"\.site\b", r"\b\d{1,3}(?:\.\d{1,3}){3}\b",
        ],
        18.0,
    ),
    (
        "KYC / verification hook",
        [
            r"\bkyc\b", r"aadhaar", r"pan\s*card", r"verify\s+your\s+account", r"re-?validation",
            r"update\s+kyc", r"केवायसी", r"आधार", r"ಪರಿಶೀಲನೆ", r"ధృవీకరణ", r"சரிபார்ப்பு",
        ],
        18.0,
    ),
    (
        "Refund / cashback / lottery lure",
        [
            r"\brefund\b", r"\bcashback\b", r"\blottery\b", r"\bwon\b", r"lucky\s*draw", r"\bwinner\b",
            r"claim\s*prize", r"earn\s+₹?\d+", r"work\s+from\s+home", r"guaranteed\s+profit", r"collect\s+request",
            r"रिफंड", r"इनाम", r"ಲಾಟರಿ", r"ಬಹುಮಾನ", r"రీఫండ్", r"பரிசு", r"परतावा",
        ],
        19.0,
    ),
    (
        "Remote access tool solicitation",
        [
            r"anydesk", r"teamviewer", r"quicksupport", r"rustdesk", r"screen\s*share",
        ],
        32.0,
    ),
]


def detect_language(text: str) -> Tuple[str, str]:
    """Detect Indian script or English using Unicode character ranges."""
    for char in text:
        code = ord(char)
        if 0x0C80 <= code <= 0x0CFF:
            return "kn", LANGUAGE_MAP["kn"]
        if 0x0C00 <= code <= 0x0C7F:
            return "te", LANGUAGE_MAP["te"]
        if 0x0B80 <= code <= 0x0BFF:
            return "ta", LANGUAGE_MAP["ta"]
        if 0x0900 <= code <= 0x097F:
            if any(tok in text for tok in ("आहे", "करा", "झाले", "तुमचे", "तात्काळ", "पाठवा")):
                return "mr", LANGUAGE_MAP["mr"]
            return "hi", LANGUAGE_MAP["hi"]
    return "en", LANGUAGE_MAP["en"]


class MessageAnalyzerService:
    def __init__(self):
        self.vectorizer = None
        self.model = None
        self.model_version = MODEL_VERSION_NLP
        self._load_models()

    def _load_models(self):
        vec_path = os.path.join(ARTIFACTS_DIR, "tfidf_vectorizer.joblib")
        model_path = os.path.join(ARTIFACTS_DIR, "message_classifier.joblib")
        if os.path.exists(vec_path) and os.path.exists(model_path):
            try:
                self.vectorizer = joblib.load(vec_path)
                self.model = joblib.load(model_path)
                self.model_version = MODEL_VERSION_NLP
                return
            except Exception as exc:
                print(f"[MessageAnalyzer] Could not load ML artifacts ({type(exc).__name__}); using rule-based fallback.")
        self.vectorizer = None
        self.model = None
        self.model_version = "rule-fallback-v2.0"

    def reload_models(self):
        self._load_models()

    def analyze(self, message: str, language_hint: Optional[str] = None) -> Dict[str, Any]:
        lang_code, lang_display = detect_language(message)
        if language_hint and language_hint in LANGUAGE_MAP:
            lang_code = language_hint
            lang_display = LANGUAGE_MAP[language_hint]

        msg_lower = message.lower()
        matched_indicators: List[str] = []
        feature_contributions: Dict[str, float] = {}
        heuristic_score = 0.0

        for name, patterns, weight in INDICATORS_DEF:
            for pattern in patterns:
                if re.search(pattern, message if lang_code != "en" else msg_lower, re.IGNORECASE):
                    matched_indicators.append(name)
                    feature_contributions[name] = round(weight, 1)
                    heuristic_score += weight
                    break

        # Legitimate safety-advisory / bank credit damping (avoids false positives on "never share OTP")
        is_safety_reminder = bool(re.search(r"(never|do not|don't)\s+share\s+(your\s+)?(otp|pin|password)", msg_lower))
        is_credit_alert = bool(re.search(r"(is|has\s+been)\s+credited\s+(by|with|to)", msg_lower)) and "enter pin" not in msg_lower
        if is_safety_reminder and "Payment / advance fee request" not in matched_indicators and "Remote access tool solicitation" not in matched_indicators:
            heuristic_score = max(0.0, heuristic_score - 22.0)
            feature_contributions["Safety Advisory Context"] = -18.0
        if is_credit_alert and "Urgency language" not in matched_indicators and "Suspicious link / portal" not in matched_indicators:
            heuristic_score = max(0.0, heuristic_score - 20.0)

        # ML model inference or explicit rule-based fallback
        ml_prob: Optional[float] = None
        analysis_mode = "RULE_BASED_FALLBACK"
        model_version = "rule-fallback-v2.0"

        if self.model is not None and self.vectorizer is not None:
            try:
                vec = self.vectorizer.transform([message])
                probs = self.model.predict_proba(vec)[0]
                ml_prob = float(probs[1]) if len(probs) > 1 else 0.5
                analysis_mode = "HYBRID_ML"
                model_version = self.model_version
            except Exception as exc:
                print(f"[MessageAnalyzer] Inference error ({type(exc).__name__}); falling back to rules.")

        heuristic_norm = min(heuristic_score / 95.0, 1.0)
        if ml_prob is not None:
            combined_prob = (ml_prob * 0.55) + (heuristic_norm * 0.45)
            confidence = round(max(ml_prob, 1.0 - ml_prob), 3)
            feature_contributions["ML Classifier Signal"] = round((ml_prob - 0.5) * 40.0, 1)
        else:
            combined_prob = heuristic_norm
            confidence = round(min(0.45 + 0.08 * len(matched_indicators), 0.85), 3)

        risk_score = round(min(max(combined_prob * 100.0, 2.0), 99.0), 1)

        # Escalation for severe known social-engineering combinations
        if "Remote access tool solicitation" in matched_indicators:
            risk_score = max(risk_score, 90.0)
        elif "Credential / PIN / OTP solicitation" in matched_indicators and (
            "Payment / advance fee request" in matched_indicators or "Refund / cashback / lottery lure" in matched_indicators
        ):
            risk_score = max(risk_score, 88.0)
        elif "KYC / verification hook" in matched_indicators and "Urgency language" in matched_indicators and "Suspicious link / portal" in matched_indicators:
            risk_score = max(risk_score, 84.0)

        # Scam type classification
        if "Remote access tool solicitation" in matched_indicators:
            scam_type = "TECH SUPPORT / REMOTE ACCESS SCAM"
        elif "KYC / verification hook" in matched_indicators and risk_score >= 30:
            scam_type = "KYC PHISHING"
        elif "Refund / cashback / lottery lure" in matched_indicators and risk_score >= 30:
            scam_type = "FAKE REFUND / LOTTERY LURE"
        elif "Threat / fear coercion" in matched_indicators and any(k in msg_lower for k in ("arrest", "police", "cbi", "parcel", "laundering")):
            scam_type = "POLICE / LEGAL IMPERSONATION"
        elif any(k in message for k in ("power cut", "electricity", "ವಿದ್ಯುತ್", "बिजली", "மின்சாரம்", "విద్యుత్", "वीज")) and risk_score >= 30:
            scam_type = "ELECTRICITY BILL THREAT"
        elif risk_score >= 70:
            scam_type = "HIGH-RISK SOCIAL ENGINEERING"
        elif risk_score >= 30:
            scam_type = "SUSPICIOUS COMMUNICATION"
        else:
            scam_type = "LOW-RISK MESSAGE"

        category = classify_risk_score(risk_score)
        if category == "HIGH":
            recommendation = (
                "Do NOT click any links, install remote-access apps, share OTP/PIN, or send money. "
                "Verify directly through your official bank app or the number on the back of your debit card."
            )
            safe_to_proceed = False
        elif category == "SUSPICIOUS":
            recommendation = (
                "Treat this message cautiously. Confirm the sender independently using official channels "
                "before clicking links or authorizing any payment."
            )
            safe_to_proceed = False
        else:
            recommendation = (
                "No strong scam indicators were detected. Standard payment vigilance still applies — never share your UPI PIN or OTP."
            )
            safe_to_proceed = True

        mode_label = "hybrid ML + rule analysis" if analysis_mode == "HYBRID_ML" else "transparent rule-based fallback (trained model unavailable)"
        if matched_indicators:
            explanation = (
                f"Scored {risk_score}/100 ({category}) using {mode_label}. "
                f"Detected {len(matched_indicators)} risk indicator(s): {', '.join(matched_indicators[:4])}."
            )
        else:
            explanation = (
                f"Scored {risk_score}/100 ({category}) using {mode_label}. "
                "No classic urgency, threat, credential-harvesting, or impersonation patterns matched."
            )

        credential_warning = None
        if contains_sensitive_credentials(message):
            credential_warning = (
                "Security notice: The text you entered appears to contain a sensitive credential pattern (OTP/PIN/CVV/card number). "
                "It has been masked before storage. Never share real credentials with anyone."
            )

        return {
            "risk_score": risk_score,
            "category": category,
            "confidence": confidence,
            "scam_type": scam_type,
            "detected_language": lang_code,
            "language_display": lang_display,
            "indicators": matched_indicators if matched_indicators else ["No prominent scam indicators identified"],
            "feature_contributions": feature_contributions if feature_contributions else {"Normal Baseline": 2.0},
            "explanation": explanation,
            "recommendation": recommendation,
            "safe_to_proceed": safe_to_proceed,
            "model_version": model_version,
            "analysis_mode": analysis_mode,
            "analyzed_at": datetime.utcnow().isoformat() + "Z",
            "credential_warning": credential_warning,
        }


message_analyzer = MessageAnalyzerService()
