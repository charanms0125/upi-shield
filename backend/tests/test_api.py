from fastapi.testclient import TestClient

from app.core.rate_limiter import rate_limiter
from app.main import app

client = TestClient(app)


def setup_function():
    rate_limiter.reset()


def _login(email: str, password: str) -> str:
    res = client.post("/api/auth/login/json", json={"email": email, "password": password})
    assert res.status_code == 200, res.text
    return res.json()["access_token"]


def test_health_check():
    response = client.get("/api/health")
    assert response.status_code == 200
    data = response.json()
    assert data["status"] == "healthy"
    assert "NLP Multilingual Scam Detector" in data["active_modules"]
    assert "Screenshot OCR Text Analyzer" in data["active_modules"]
    assert "AI Security Assistant (en/hi/kn)" in data["active_modules"]


def test_analyze_message_scam():
    payload = {
        "message": (
            "प्रिय ग्राहक, आपका SBI खाता आज बंद कर दिया जाएगा। तुरंत "
            "http://sbi-kyc-verification.top/update पर जाएं या खाता चालू रखने के लिए "
            "sbi.helpline.nodal@ybl पर ₹10 सत्यापन शुल्क भेजें।"
        )
    }
    response = client.post("/api/analyze/message", json=payload)
    assert response.status_code == 200
    data = response.json()
    assert data["risk_score"] >= 70.0
    assert data["category"] == "HIGH"
    assert data["detected_language"] == "hi"
    assert data["safe_to_proceed"] is False
    assert data["model_version"]
    assert data["analysis_mode"] in ("HYBRID_ML", "RULE_BASED_FALLBACK")
    assert data["analyzed_at"]
    assert len(data["indicators"]) > 0


def test_analyze_message_legitimate():
    payload = {
        "message": (
            "Your SBI A/C ending 4821 is credited by INR 1,500.00 on 03-Sep-26 "
            "by UPI/P2A/Ref 6245108492. Never share OTP or UPI PIN."
        )
    }
    response = client.post("/api/analyze/message", json=payload)
    assert response.status_code == 200
    data = response.json()
    assert data["risk_score"] < 30.0
    assert data["category"] == "LOW"
    assert data["safe_to_proceed"] is True


def test_analyze_url_phishing():
    payload = {"url": "http://sbi-yono-kyc-verification.top/update-pan"}
    response = client.post("/api/analyze/url", json=payload)
    assert response.status_code == 200
    data = response.json()
    assert data["risk_score"] >= 70.0
    assert data["category"] == "HIGH"
    assert data["brand_impersonation"] == "SBI"
    assert len(data["warnings"]) > 0


def test_analyze_upi_id():
    payload = {"upi_id": "sbi.helpline.nodal@ybl"}
    response = client.post("/api/analyze/upi", json=payload)
    assert response.status_code == 200
    data = response.json()
    assert data["risk_score"] >= 70.0
    assert data["category"] == "HIGH"
    assert data["status"] == "HIGH_RISK"


def test_analyze_qr():
    payload = {
        "qr_data": "upi://pay?pa=refund.desk.officer@okaxis&pn=Refund+Desk&am=10.00&cu=INR&tn=Verification+Token"
    }
    response = client.post("/api/analyze/qr", json=payload)
    assert response.status_code == 200
    data = response.json()
    assert data["is_valid_upi_qr"] is True
    assert data["payee_upi"] == "refund.desk.officer@okaxis"
    assert data["amount"] == 10.0
    assert data["risk_score"] >= 70.0
    assert data["decoded_params"]["pa"] == "refund.desk.officer@okaxis"


def test_transaction_anomaly_detection_is_deterministic():
    payload = {
        "amount": 45000.0,
        "time_str": "03:15",
        "hour": 3,
        "location": "Kolkata, IN",
        "recipient_upi": "rajesh123@upi",
        "is_new_recipient": True,
        "device_id": "Unknown_Device_X9",
        "device_changed": True,
        "transaction_frequency_today": 8,
    }
    r1 = client.post("/api/analyze/transaction", json=payload)
    r2 = client.post("/api/analyze/transaction", json=payload)
    assert r1.status_code == 200 and r2.status_code == 200
    d1, d2 = r1.json(), r2.json()
    assert d1["risk_score"] == d2["risk_score"]
    assert d1["risk_score"] >= 70.0
    assert d1["category"] == "HIGH"
    assert d1["safe_to_proceed"] is False


def test_fraud_report_creation_unverified():
    payload = {
        "reported_upi": "electricity.bill.desk99@paytm",
        "reported_phone": "+91 9876543210",
        "amount_lost": 25000.0,
        "scam_type": "Electricity Bill Scam",
        "description": "Scammer threatened immediate disconnection unless Rs 25,000 was transferred.",
    }
    response = client.post("/api/reports", json=payload)
    assert response.status_code == 200
    data = response.json()
    assert data["incident_id"].startswith("UPI-")
    assert data["status"] == "UNVERIFIED"
    assert data["verification_status"] == "UNVERIFIED"
    assert "1930" in data["official_1930_advisory"]


def test_fraud_network_graph():
    response = client.get("/api/fraud-network")
    assert response.status_code == 200
    data = response.json()
    assert len(data["nodes"]) > 0
    assert len(data["edges"]) > 0
    assert data["suspicious_clusters_count"] >= 1


def test_alerts_endpoint_serialization():
    response = client.get("/api/alerts")
    assert response.status_code == 200
    data = response.json()
    assert isinstance(data, list)
    if data:
        assert "timestamp" in data[0]


def test_admin_statistics_requires_admin_auth():
    # Unauthenticated must be rejected
    assert client.get("/api/admin/statistics").status_code == 401
    # Standard user must be rejected
    user_token = _login("user@upishield.demo", "User@123")
    assert client.get("/api/admin/statistics", headers={"Authorization": f"Bearer {user_token}"}).status_code == 403
    # Admin succeeds
    admin_token = _login("admin@upishield.demo", "Admin@123")
    res = client.get("/api/admin/statistics", headers={"Authorization": f"Bearer {admin_token}"})
    assert res.status_code == 200
    data = res.json()
    assert data["total_transactions_protected"] >= 0
    assert "demo_transactions" in data
