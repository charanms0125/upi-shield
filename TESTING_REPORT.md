# UPI SHIELD — Testing & Verification Report

**Date:** 2026-12-24  
**Environment:** Windows PowerShell • Python 3.10.10 (`backend/venv`) • Node v24.15.0 / Vite 5.4.21

---

## 1. Automated Backend Tests (`pytest -v`)

**Result:** **22 / 22 PASSED** (22.25s; only 2 upstream Starlette `TestClient` deprecation notices, zero application/Pydantic warnings).

| Test | Area Verified | Status |
|---|---|---|
| `test_health_check` | `/api/health` active modules & safe output | PASSED |
| `test_analyze_message_scam` | Hindi KYC phishing detection, `HIGH` tier, metadata (`model_version`, `analysis_mode`, `analyzed_at`) | PASSED |
| `test_analyze_message_legitimate` | Legitimate bank credit + OTP advisory scores `LOW` | PASSED |
| `test_analyze_url_phishing` | Brand impersonation (`SBI`) + suspicious TLD `.top` | PASSED |
| `test_analyze_upi_id` | Known risky VPA detection & `HIGH_RISK` status | PASSED |
| `test_analyze_qr` | UPI URI decoding (`decoded_params`), token amount probe (`₹10`) | PASSED |
| `test_transaction_anomaly_detection_is_deterministic` | Identical repeated inputs return identical scores (zero randomness) | PASSED |
| `test_fraud_report_creation_unverified` | Report defaults to `UNVERIFIED` (never confirmed fraud) + 1930 advisory | PASSED |
| `test_fraud_network_graph` | NetworkX graph nodes, edges & clusters | PASSED |
| `test_alerts_endpoint_serialization` | Fixed `created_at` → `timestamp` serialization on DB alerts | PASSED |
| `test_admin_statistics_requires_admin_auth` | `401` unauth, `403` normal user, `200` admin | PASSED |
| `test_privilege_escalation_blocked_on_register_and_profile` | Email containing `admin` stays `role="user"`; `PATCH /auth/me` ignores `role="admin"` | PASSED |
| `test_weak_password_and_bad_login` | Weak password `422`; wrong credentials `401` | PASSED |
| `test_logout_revokes_token_and_password_reset_flow` | Logout bumps `token_version` (`401` reuse), non-enumerating forgot-password, single-use reset token | PASSED |
| `test_user_ownership_isolation_on_scans_and_reports` | User B cannot read/delete User A's scans (`404`) | PASSED |
| `test_url_checker_ssrf_and_patterns` | Shortener, `@` userinfo deception (`HIGH`), `javascript:` scheme, lookalike typosquat, query lures, safe official domain | PASSED |
| `test_qr_edge_cases` | Empty (`400`), malformed URI, negative amount, web URL encoded in QR | PASSED |
| `test_screenshot_upload_validation_and_analysis` | Empty (`400`), wrong extension (`400`), spoofed magic bytes (`400`), >5 MB (`413`), valid PNG (`200`), OCR text analysis + credential masking + disclaimer | PASSED |
| `test_assistant_languages_and_credential_guardrail` | `en`/`hi`/`kn` replies + `SAFETY_GUARDRAIL` intercept on PIN input | PASSED |
| `test_report_validation_duplicate_evidence_and_admin_review` | Empty report (`422`), multipart evidence upload, SHA-256 duplicate flag, admin corroboration & owner notification | PASSED |
| `test_analytics_exports_and_csv_pdf_integrity` | Analytics JSON, CSV (`text/csv`), valid `%PDF-1.4` binary export | PASSED |
| `test_rate_limiting_enforced` | Sliding-window rate limiter enforces `429 Too Many Requests` | PASSED |

---

## 2. Frontend Production Build (`tsc && vite build`)

**Result:** **PASSED** (exit code `0`, built in `18.11s`, **0 TypeScript errors**, **0 chunk-size warnings**).

- Initial entry chunk: `278.76 kB` (`90.91 kB` gzipped) — down from `827.39 kB` (`234.43 kB` gzipped) via `React.lazy` code splitting.
- Route chunks generated cleanly for all 10 sidebar modules, Auth/Reset pages, Lab pages, and Admin Console.
- Obsolete unsafe legacy files removed: `Navbar.tsx`, `DemoModeBar.tsx`, `clientAI.ts`, `clientData.ts`.

---

## 3. ML Pipeline Evaluation (Leakage-Free Synthetic Split)

Executed `python -m app.ml.train_models`:

- **Message Classifier (`nlp-v2.0`):** `GroupShuffleSplit` + 5-fold `StratifiedGroupKFold` grouped on `template_id`
  - Accuracy: `0.889` | Precision: `0.729` | Recall: `1.000` | F1: `0.843` | ROC-AUC: `0.992` | 5-Fold CV F1: `0.838 ± 0.053`
- **Transaction Anomaly Detector (`iso-v2.0`):** Holdout split on overlapping synthetic data
  - Accuracy: `0.959` | Precision: `0.803` | Recall: `0.784` | F1: `0.794` | ROC-AUC: `0.987`

*Disclaimer: Evaluation uses synthetic data generated in-repo and does not represent production fraud-detection accuracy.*

---

## 4. Database Migration & Hash Upgrade Verification

- Idempotent `run_schema_upgrades()` successfully added 26 new columns to existing `backend/upi_shield.db` with zero data loss.
- Upgraded all **1,002** pre-existing legacy unsalted SHA-256 user rows to `$2b$12$` **bcrypt** hashes.

---

## 5. Known Test Gaps & Recommended Next Steps

- No automated React Testing Library / Playwright E2E browser suite yet (recommended follow-up).
- Dependency vulnerability audit (`npm audit` / `pip-audit`) requires outbound internet access and should be run in CI/CD before production release.
- Rate limiter is single-process in-memory; validate distributed limits under Redis when scaling horizontally.
