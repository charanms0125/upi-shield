import io
import uuid

from fastapi.testclient import TestClient

from app.core.rate_limiter import rate_limiter
from app.main import app

client = TestClient(app)

VALID_PNG = (
    b"\x89PNG\r\n\x1a\n"
    b"\x00\x00\x00\rIHDR\x00\x00\x00\x01\x00\x00\x00\x01\x08\x02\x00\x00\x00\x90wS\xde"
    b"\x00\x00\x00\x0cIDATx\x9cc\xf8\xcf\xc0\x00\x00\x03\x01\x01\x00\x18\xdd\x8d\xb0"
    b"\x00\x00\x00\x00IEND\xaeB`\x82"
)


def setup_function():
    rate_limiter.reset()


def _register_random(prefix="user"):
    email = f"{prefix}_{uuid.uuid4().hex[:8]}@test.example"
    res = client.post(
        "/api/auth/register",
        json={"email": email, "password": "StrongPassword1!", "full_name": "Test User"},
    )
    assert res.status_code == 201, res.text
    return email, res.json()["access_token"], res.json()["user"]


def test_privilege_escalation_blocked_on_register_and_profile():
    email, token, user = _register_random(prefix="superadmin_attempt")
    assert user["role"] == "user"
    headers = {"Authorization": f"Bearer {token}"}

    # Attempting to inject role via PATCH /api/auth/me must not escalate
    patch = client.patch("/api/auth/me", json={"full_name": "Updated Name", "role": "admin"}, headers=headers)
    assert patch.status_code == 200
    assert patch.json()["role"] == "user"
    assert patch.json()["full_name"] == "Updated Name"

    # Still forbidden from admin endpoints
    assert client.get("/api/admin/users", headers=headers).status_code == 403
    assert client.get("/api/admin/audit-logs", headers=headers).status_code == 403
    assert client.post("/api/admin/retrain", headers=headers).status_code == 403


def test_weak_password_and_bad_login():
    res = client.post(
        "/api/auth/register",
        json={"email": f"weak_{uuid.uuid4().hex[:6]}@test.example", "password": "weak"},
    )
    assert res.status_code == 422

    bad_login = client.post("/api/auth/login/json", json={"email": "user@upishield.demo", "password": "WrongPassword1!"})
    assert bad_login.status_code == 401


def test_logout_revokes_token_and_password_reset_flow():
    email, token, _ = _register_random(prefix="reset")
    headers = {"Authorization": f"Bearer {token}"}

    # Active token works
    assert client.get("/api/auth/me", headers=headers).status_code == 200

    # Logout bumps token_version -> old JWT immediately invalidated
    assert client.post("/api/auth/logout", headers=headers).status_code == 200
    assert client.get("/api/auth/me", headers=headers).status_code == 401

    # Forgot password (non-existent email still returns generic 200)
    non_exist = client.post("/api/auth/forgot-password", json={"email": "nobody@missing.example"})
    assert non_exist.status_code == 200
    assert "dev_reset_token" not in non_exist.json()

    fp = client.post("/api/auth/forgot-password", json={"email": email})
    assert fp.status_code == 200
    raw_token = fp.json().get("dev_reset_token")
    assert raw_token

    # Reset succeeds once
    rp = client.post("/api/auth/reset-password", json={"token": raw_token, "new_password": "NewStrongPassword2!"})
    assert rp.status_code == 200

    # Reuse fails
    rp_again = client.post("/api/auth/reset-password", json={"token": raw_token, "new_password": "AnotherPassword3!"})
    assert rp_again.status_code == 400

    # New password works
    new_login = client.post("/api/auth/login/json", json={"email": email, "password": "NewStrongPassword2!"})
    assert new_login.status_code == 200


def test_user_ownership_isolation_on_scans_and_reports():
    _, tok_a, _ = _register_random(prefix="alice")
    _, tok_b, _ = _register_random(prefix="bob")
    h_a = {"Authorization": f"Bearer {tok_a}"}
    h_b = {"Authorization": f"Bearer {tok_b}"}

    scan_a = client.post("/api/analyze/upi", json={"upi_id": "alice-check@okaxis"}, headers=h_a)
    assert scan_a.status_code == 200
    scan_id = scan_a.json()["assessment_id"]
    assert scan_id is not None

    # Bob cannot see or delete Alice's scan
    bob_scans = client.get("/api/history/scans", headers=h_b).json()["items"]
    assert all(s["id"] != scan_id for s in bob_scans)
    assert client.delete(f"/api/history/scans/{scan_id}", headers=h_b).status_code == 404

    # Alice can see & delete her own scan
    alice_scans = client.get("/api/history/scans", headers=h_a).json()["items"]
    assert any(s["id"] == scan_id for s in alice_scans)
    assert client.delete(f"/api/history/scans/{scan_id}", headers=h_a).status_code == 200


def test_url_checker_ssrf_and_patterns():
    shortener = client.post("/api/analyze/url", json={"url": "https://bit.ly/free-reward"}).json()
    assert shortener["is_shortener"] is True
    assert shortener["risk_score"] >= 30

    userinfo = client.post("/api/analyze/url", json={"url": "https://onlinesbi.sbi@evil.top/login"}).json()
    assert userinfo["category"] == "HIGH"
    assert any("userinfo" in w.lower() or "@" in w for w in userinfo["warnings"])

    js_scheme = client.post("/api/analyze/url", json={"url": "javascript:alert(1)"}).json()
    assert js_scheme["category"] == "HIGH"

    lookalike = client.post("/api/analyze/url", json={"url": "https://hdfcbanck.com/login"}).json()
    assert lookalike["is_lookalike"] is True

    query_lure = client.post("/api/analyze/url", json={"url": "https://example.org/pay?redirect=evil&otp=123"}).json()
    assert any("query" in w.lower() for w in query_lure["warnings"])

    safe = client.post("/api/analyze/url", json={"url": "https://onlinesbi.sbi"}).json()
    assert safe["category"] == "LOW"


def test_qr_edge_cases():
    # Empty payload
    assert client.post("/api/analyze/qr", json={"qr_data": ""}).status_code == 400
    # Invalid URI
    inv = client.post("/api/analyze/qr", json={"qr_data": "not-a-qr-uri"}).json()
    assert inv["is_valid_upi_qr"] is False
    assert inv["safe_to_proceed"] is False
    # Negative amount
    neg = client.post("/api/analyze/qr", json={"qr_data": "upi://pay?pa=merchant@okaxis&pn=Test&am=-50"}).json()
    assert neg["is_valid_upi_qr"] is True
    assert any("invalid" in r.lower() for r in neg["reasons"])
    # Web URL encoded in QR
    web_qr = client.post("/api/analyze/qr", json={"qr_data": "http://sbi-kyc-update.top/pay"}).json()
    assert web_qr["is_valid_upi_qr"] is False
    assert web_qr["risk_score"] >= 70


def test_screenshot_upload_validation_and_analysis():
    # Empty file rejected
    r_empty = client.post(
        "/api/analyze/screenshot/ocr",
        files={"file": ("empty.png", io.BytesIO(b""), "image/png")},
    )
    assert r_empty.status_code == 400

    # Wrong extension rejected
    r_ext = client.post(
        "/api/analyze/screenshot/ocr",
        files={"file": ("malware.exe", io.BytesIO(b"MZ1234567890"), "application/octet-stream")},
    )
    assert r_ext.status_code == 400

    # Spoofed magic bytes rejected
    r_spoof = client.post(
        "/api/analyze/screenshot/ocr",
        files={"file": ("fake.png", io.BytesIO(b"not actually a png image!!"), "image/png")},
    )
    assert r_spoof.status_code == 400

    # Oversized >5MB file rejected
    big_bytes = VALID_PNG + b"\x00" * (5 * 1024 * 1024 + 10)
    r_big = client.post(
        "/api/analyze/screenshot/ocr",
        files={"file": ("huge.png", io.BytesIO(big_bytes), "image/png")},
    )
    assert r_big.status_code == 413

    # Valid PNG accepted cleanly
    r_ok = client.post(
        "/api/analyze/screenshot/ocr",
        files={"file": ("shot.png", io.BytesIO(VALID_PNG), "image/png")},
    )
    assert r_ok.status_code == 200
    assert r_ok.json()["content_type"] == "image/png"

    # Text analysis + receipt disclaimer
    r_text = client.post(
        "/api/analyze/screenshot",
        json={
            "extracted_text": "Payment Successful Rs 5000 paid to SBI Verification Officer. Enter OTP: 482910",
            "source_type": "PAYMENT_SCREENSHOT",
            "ocr_engine": "CLIENT_TESSERACT_JS",
        },
    )
    assert r_text.status_code == 200
    data = r_text.json()
    assert "NEVER verified proof" in data["verification_disclaimer"]
    assert data["credential_warning"] is not None
    assert data["safe_to_proceed"] is False


def test_assistant_languages_and_credential_guardrail():
    for lang in ("en", "hi", "kn"):
        res = client.post("/api/assistant/chat", json={"message": "How do QR scams work?", "language": lang})
        assert res.status_code == 200
        assert res.json()["language"] == lang
        assert res.json()["reply"]

    guard = client.post("/api/assistant/chat", json={"message": "My UPI PIN is 123456 please check", "language": "en"})
    assert guard.status_code == 200
    assert guard.json()["mode"] == "SAFETY_GUARDRAIL"


def test_report_validation_duplicate_evidence_and_admin_review():
    # Empty report rejected
    assert client.post("/api/reports", json={"scam_type": "KYC Phishing", "amount_lost": 0}).status_code == 422

    _, user_tok, _ = _register_random(prefix="reporter")
    h_user = {"Authorization": f"Bearer {user_tok}"}
    unique_upi = f"dupcheck.{uuid.uuid4().hex[:6]}@ybl"

    r1 = client.post(
        "/api/reports/with-evidence",
        data={"scam_type": "KYC Phishing", "reported_upi": unique_upi, "amount_lost": "1200"},
        files={"evidence": ("proof.png", io.BytesIO(VALID_PNG), "image/png")},
        headers=h_user,
    )
    assert r1.status_code == 200
    id1 = r1.json()["incident_id"]
    assert r1.json()["is_duplicate"] is False

    r2 = client.post(
        "/api/reports",
        json={"scam_type": "KYC Phishing", "reported_upi": unique_upi, "amount_lost": 1200},
        headers=h_user,
    )
    assert r2.status_code == 200
    assert r2.json()["is_duplicate"] is True
    assert r2.json()["duplicate_of_incident_id"] == id1

    # Admin reviews report -> notifies owner
    admin_tok = client.post("/api/auth/login/json", json={"email": "admin@upishield.demo", "password": "Admin@123"}).json()["access_token"]
    h_admin = {"Authorization": f"Bearer {admin_tok}"}
    all_reports = client.get("/api/admin/reports", params={"search": id1}, headers=h_admin).json()
    assert len(all_reports) == 1
    rep_db_id = all_reports[0]["id"]

    rev = client.patch(
        f"/api/admin/reports/{rep_db_id}",
        json={"status": "VERIFIED_PATTERN", "verification_status": "CORROBORATED", "admin_notes": "Matches known phishing pattern."},
        headers=h_admin,
    )
    assert rev.status_code == 200
    assert rev.json()["status"] == "VERIFIED_PATTERN"

    notifs = client.get("/api/notifications", headers=h_user).json()
    assert any(id1 in n["title"] for n in notifs)


def test_analytics_exports_and_csv_pdf_integrity():
    a = client.get("/api/analytics", params={"period": "weekly", "scope": "all"})
    assert a.status_code == 200
    assert "metrics" in a.json()
    assert "trends" in a.json()

    csv_resp = client.get("/api/analytics/export/csv", params={"period": "weekly", "scope": "all"})
    assert csv_resp.status_code == 200
    assert "text/csv" in csv_resp.headers["content-type"]

    pdf_resp = client.get("/api/analytics/export/pdf", params={"period": "monthly", "scope": "all"})
    assert pdf_resp.status_code == 200
    assert pdf_resp.content.startswith(b"%PDF-1.4")


def test_rate_limiting_enforced():
    for _ in range(15):
        client.post("/api/auth/login/json", json={"email": "nobody@test.example", "password": "WrongPassword1!"})
    blocked = client.post("/api/auth/login/json", json={"email": "nobody@test.example", "password": "WrongPassword1!"})
    assert blocked.status_code == 429
