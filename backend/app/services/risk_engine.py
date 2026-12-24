from datetime import datetime
from typing import Any, Dict, List, Optional

from sqlalchemy.orm import Session

from app.core.config import settings
from app.core.security import classify_risk_score
from app.services.anomaly_detector import transaction_anomaly_service
from app.services.graph_service import fraud_graph_service
from app.services.message_analyzer import message_analyzer
from app.services.qr_analyzer import qr_analyzer
from app.services.upi_analyzer import upi_analyzer
from app.services.url_analyzer import url_analyzer


class FraudRiskEngine:
    """Central multi-signal fusion risk engine for UPI SHIELD."""

    def evaluate_unified(
        self,
        message: Optional[str] = None,
        url: Optional[str] = None,
        upi_id: Optional[str] = None,
        qr_data: Optional[str] = None,
        amount: Optional[float] = None,
        transaction_data: Optional[Dict[str, Any]] = None,
        db: Optional[Session] = None,
    ) -> Dict[str, Any]:
        signals_present = []
        component_scores: Dict[str, float] = {}
        all_indicators: List[str] = []
        all_contributions: Dict[str, float] = {}
        scam_types_found: List[str] = []
        modes_used = set()

        if message and len(message.strip()) > 3:
            msg_res = message_analyzer.analyze(message)
            component_scores["Message NLP"] = msg_res["risk_score"]
            all_indicators.extend(msg_res["indicators"])
            modes_used.add(msg_res["analysis_mode"])
            if msg_res["scam_type"] != "LOW-RISK MESSAGE":
                scam_types_found.append(msg_res["scam_type"])
            for k, v in msg_res["feature_contributions"].items():
                all_contributions[f"Message: {k}"] = v
            signals_present.append(("Message", msg_res["risk_score"], settings.WEIGHT_MESSAGE))

        if url and len(url.strip()) > 3:
            url_res = url_analyzer.analyze(url, db=db)
            component_scores["URL Phishing"] = url_res["risk_score"]
            all_indicators.extend(url_res["warnings"])
            for k, v in url_res["feature_contributions"].items():
                all_contributions[f"URL: {k}"] = v
            signals_present.append(("URL", url_res["risk_score"], settings.WEIGHT_URL))

        extracted_upi_from_qr = None
        if qr_data and len(qr_data.strip()) > 3:
            qr_res = qr_analyzer.analyze(qr_data, db=db)
            component_scores["QR Signal"] = qr_res["risk_score"]
            all_indicators.extend(qr_res["reasons"])
            for k, v in qr_res["feature_contributions"].items():
                all_contributions[f"QR: {k}"] = v
            signals_present.append(("QR Code", qr_res["risk_score"], 0.20))
            if qr_res.get("payee_upi"):
                extracted_upi_from_qr = qr_res["payee_upi"]

        target_upi = upi_id or extracted_upi_from_qr
        if target_upi and len(target_upi.strip()) > 3:
            upi_res = upi_analyzer.analyze(target_upi, db=db)
            component_scores["UPI Risk Profile"] = upi_res["risk_score"]
            all_indicators.extend(upi_res["suspicious_patterns"])
            for k, v in upi_res["feature_contributions"].items():
                all_contributions[f"UPI: {k}"] = v
            signals_present.append(("UPI ID", upi_res["risk_score"], settings.WEIGHT_UPI))

        txn_amount = amount or (transaction_data.get("amount") if transaction_data else None)
        if txn_amount is not None:
            t_data = transaction_data or {}
            anomaly_res = transaction_anomaly_service.analyze(
                amount=float(txn_amount),
                hour=int(t_data.get("hour", 14)),
                is_new_recipient=bool(t_data.get("is_new_recipient", False)),
                location=str(t_data.get("location", "Bengaluru, IN")),
                device_id=str(t_data.get("device_id", "Primary_Device")),
                device_changed=bool(t_data.get("device_changed", False)),
                frequency_today=int(t_data.get("frequency_today", 2)),
                transaction_type=str(t_data.get("transaction_type", "P2P")),
                payment_description=str(t_data.get("payment_description", "")),
                recipient_upi=str(target_upi or ""),
            )
            modes_used.add(anomaly_res["analysis_mode"])
            component_scores["Transaction Anomaly"] = anomaly_res["risk_score"]
            component_scores["Behaviour Deviation"] = anomaly_res["amount_anomaly_pct"]
            all_indicators.extend(anomaly_res["indicators"])
            for k, v in anomaly_res["feature_contributions"].items():
                all_contributions[f"Txn: {k}"] = v
            signals_present.append(("Transaction", anomaly_res["risk_score"], settings.WEIGHT_TRANSACTION_ANOMALY))
            signals_present.append(("Behaviour", anomaly_res["amount_anomaly_pct"], settings.WEIGHT_BEHAVIOUR))

        if target_upi:
            graph_data = fraud_graph_service.get_node_details(target_upi)
            if graph_data:
                graph_risk = float(graph_data["risk_score"])
                component_scores["Graph Centrality"] = graph_risk
                signals_present.append(("Graph", graph_risk, settings.WEIGHT_GRAPH))
                if graph_data["is_hub"]:
                    all_indicators.append(
                        f"Entity is a high-degree hub in synthetic fraud graph ({graph_data['connected_count']} links)"
                    )
                    all_contributions["Graph: Ring Hub"] = 25.0

        now_iso = datetime.utcnow().isoformat() + "Z"
        if not signals_present:
            return {
                "overall_risk_score": 5.0,
                "category": "LOW",
                "confidence": 0.5,
                "scam_type": "NO_SIGNALS_PROVIDED",
                "component_scores": {"Baseline": 5.0},
                "feature_contributions": {"Normal Baseline": 5.0},
                "all_indicators": ["No input signals provided for scanning."],
                "explanation": "Provide a message, URL, QR payload, UPI ID, or transaction amount to evaluate risk.",
                "recommended_action": "Enter at least one signal to run multi-signal analysis.",
                "safe_to_proceed": True,
                "model_version": "fusion-v2.0",
                "analysis_mode": "NO_INPUT",
                "analyzed_at": now_iso,
            }

        total_weight = sum(w for _, _, w in signals_present)
        weighted_score = sum(score * w for _, score, w in signals_present) / total_weight
        max_subscore = max(score for _, score, _ in signals_present)
        if max_subscore >= 85.0:
            weighted_score = max(weighted_score, max_subscore * 0.90)

        final_score = round(min(max(weighted_score, 3.0), 99.0), 1)
        category = classify_risk_score(final_score)

        if category == "HIGH":
            recommended_action = (
                "HIGH RISK: Do NOT proceed with payment or share credentials. Verify independently and report suspicious attempts."
            )
            safe = False
        elif category == "SUSPICIOUS":
            recommended_action = (
                "SUSPICIOUS: Pause and verify the recipient, URL, and purpose through official channels before proceeding."
            )
            safe = False
        else:
            recommended_action = "LOW RISK: No prominent threat signals detected. Continue standard payment hygiene."
            safe = True

        detected_scam = (
            scam_types_found[0]
            if scam_types_found
            else ("SUSPICIOUS INTERACTION" if final_score >= 30 else "LOW-RISK INTERACTION")
        )
        analysis_mode = "HYBRID_ML" if "HYBRID_ML" in modes_used else "RULE_BASED_FALLBACK"

        return {
            "overall_risk_score": final_score,
            "category": category,
            "confidence": 0.86 if len(signals_present) >= 2 else 0.78,
            "scam_type": detected_scam,
            "component_scores": component_scores,
            "feature_contributions": all_contributions if all_contributions else {"Standard Activity": 3.0},
            "all_indicators": list(dict.fromkeys(all_indicators)) if all_indicators else ["Standard baseline"],
            "explanation": (
                f"Fused {len(signals_present)} signal(s) ({', '.join(component_scores.keys())}) "
                f"into an overall score of {final_score}/100 ({category})."
            ),
            "recommended_action": recommended_action,
            "safe_to_proceed": safe,
            "model_version": "fusion-v2.0",
            "analysis_mode": analysis_mode,
            "analyzed_at": now_iso,
        }


fraud_risk_engine = FraudRiskEngine()
