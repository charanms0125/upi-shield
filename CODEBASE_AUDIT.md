# UPI SHIELD — Codebase Audit Report

**Audit Date:** 2026-12-24  
**Repository:** `d:\My projects\upi-shield`  
**Git Branch / HEAD:** `main` (`cbce2f8 fix(frontend): add hybrid client AI fallback and Vercel routing configuration`)  
**Working Tree:** Clean (no uncommitted changes prior to audit)

---

## 1. Current Folder Structure & Architecture

```text
upi-shield/
├── .env.example                 # Example environment config (contains hardcoded demo SECRET_KEY placeholder)
├── .gitignore                   # Ignores venv, node_modules, dist, *.db, .env
├── docker-compose.yml           # Backend (8000) + Frontend Nginx (80) services
├── vercel.json                  # Root Vercel build: cd frontend && npm install && npm run build -> frontend/dist
├── README.md                    # Hackathon documentation
├── docker/
│   ├── Dockerfile.backend       # Python 3.10-slim + Uvicorn
│   ├── Dockerfile.frontend      # Node 20 Alpine build -> Nginx Alpine
│   └── nginx.conf               # SPA fallback + /api proxy to backend:8000
├── docs/
│   ├── architecture.md          # Existing hackathon architecture notes
│   ├── api.md                   # Existing REST API notes
│   └── ml.md                    # Existing ML notes (reports outdated 96.7% metrics vs metrics.json 1.0)
├── backend/
│   ├── requirements.txt         # FastAPI, SQLAlchemy, scikit-learn, networkx, python-jose, bcrypt, pymongo, pytest
│   ├── upi_shield.db            # Local seeded SQLite DB (~2.27 MB, gitignored)
│   ├── scripts/seed_database.py # Seeds 2 demo accounts, 1,000 synthetic users, 200+ VPAs, 550 msgs, 5,000 txns, 100+ edges, 4 alerts
│   ├── tests/test_api.py        # 10 pytest tests
│   └── app/
│       ├── main.py              # FastAPI app, lifespan DB create/ML train/seed/Mongo sync, CORS, /api/health
│       ├── core/
│       │   ├── config.py        # Pydantic Settings (SQLite/PostgreSQL, MongoDB, CORS, weights)
│       │   └── security.py      # PBKDF2 hashing (static salt!) + SHA-256 fallback + HS256 JWT
│       ├── database/
│       │   ├── session.py       # SQLAlchemy engine & SessionLocal
│       │   ├── models.py        # 9 ORM tables: User, Transaction, UPIIdentifier, FraudReport, ScamMessage, RiskAssessment, Alert, DeviceProfile, FraudRelationship
│       │   └── mongodb.py       # Optional PyMongo sync manager (fail-open to SQLite)
│       ├── ml/
│       │   ├── synthetic_data.py # Multilingual scam templates (en/hi/kn/te/ta/mr), txn generator, graph generator
│       │   ├── train_models.py  # TF-IDF + LogisticRegression & IsolationForest training script
│       │   └── artifacts/       # Saved .joblib models + metrics.json
│       ├── schemas/             # Pydantic v2 schemas: auth, analysis, fraud, admin
│       ├── services/            # message_analyzer, url_analyzer, upi_analyzer, qr_analyzer, anomaly_detector, graph_service, risk_engine
│       └── api/                 # auth, analyze, dashboard, network, reports, admin
└── frontend/
    ├── package.json             # React 18.2, TS 5.2, Vite 5.1, Tailwind 3.4, Axios, Recharts, Lucide, React Router v6, canvas-confetti
    ├── vercel.json              # SPA rewrite rule for Vercel deployment
    ├── vite.config.ts           # Dev server port 5173, /api proxy to http://localhost:8000
    ├── tailwind.config.js       # Dark theme palette (cyber.*)
    ├── tsconfig.json            # strict: false
    └── src/
        ├── App.tsx              # 13 routes with top DemoModeBar + horizontal Navbar + Footer
        ├── index.css            # Dark glassmorphism styles
        ├── types/index.ts       # Shared TS interfaces
        ├── context/             # AuthContext, DemoContext
        ├── services/            # api.ts (Axios + unsafe silent fallbacks), clientAI.ts, clientData.ts
        ├── components/          # Navbar, Footer, DemoModeBar, RiskMeter, ExplainabilityCard, SimulatedPaymentModal
        └── pages/               # Landing, Dashboard, AnalyzeMessage, ScanQr, CheckUpi, CheckUrl, TransactionAnalysis, FraudNetwork, ScamSimulator, ReportFraud, Admin, Login, Register
```

### Technology Stack Identified
- **Frontend:** React 18.2, TypeScript 5.2, Vite 5.4, Tailwind CSS 3.4, Recharts 2.12, Lucide React, React Router DOM v6, Axios. Deployed on **Vercel** (`frontend/dist` SPA).
- **Backend:** Python 3.10.10, FastAPI 0.141.1, Uvicorn, Pydantic v2 (`2.13.5`), SQLAlchemy 2.0.52.
- **Database:** SQLite (`upi_shield.db`) locally, PostgreSQL-compatible via `DATABASE_URL`, plus optional MongoDB mirror (`pymongo 4.18.2`).
- **ML / Analytics:** scikit-learn 1.7.2 (TF-IDF + LogisticRegression, IsolationForest), NetworkX 3.4.2, joblib, numpy, pandas.
- **Auth:** python-jose HS256 JWT + custom PBKDF2/SHA-256 helper (`bcrypt 5.0` and `passlib 1.7.4` installed).

### Local Environment Check
- **Python venv:** `backend/venv` exists with all `requirements.txt` packages installed.
- **Frontend deps:** `frontend/node_modules` exists (`npm.cmd` required due to Windows PowerShell script policy).
- **External tools:** No `tesseract` binary installed locally; no `.env` file present; no `GEMINI_API_KEY` or `OPENAI_API_KEY` configured in current environment.

### Baseline Verification Results
- **Backend Tests (`pytest tests/test_api.py -v`):** **10/10 passed** (35.58s), with **6 deprecation warnings** (Pydantic v2 class-based `Config`, Starlette `TestClient`/AnyIO warnings).
- **Frontend Build (`tsc && vite build`):** **Succeeded** (26.50s), bundle warning (`dist/assets/index-*.js` ~827 kB gzipped 234 kB — no code splitting).

---

## 2. Existing Working Features (To Preserve)

1. **Multilingual SMS/Message Scam Detection** (`POST /api/analyze/message`) covering English, Hindi, Kannada, Telugu, Tamil, and Marathi with Unicode script detection, regex indicators, TF-IDF + Logistic Regression classification, and feature contributions.
2. **URL Phishing Heuristic Analysis** (`POST /api/analyze/url`) checking IP hosts, HTTPS, suspicious TLDs, known brand impersonation, lure keywords, Shannon entropy, and URL length without making outbound network requests.
3. **UPI ID (VPA) Risk Analyzer** (`POST /api/analyze/upi`) validating format, PSP handles, deceptive keywords, excessive digits, synthetic DB reports, and graph links.
4. **UPI URI Payload Parser** (`POST /api/analyze/qr`) decoding `upi://pay?pa=...&pn=...&am=...&cu=...&tn=...` and assessing destination risk.
5. **Transaction Anomaly Detector** (`POST /api/analyze/transaction`) combining dimensional anomaly metrics and an Isolation Forest model.
6. **Unified Multi-Signal Risk Engine** (`POST /api/analyze/unified`) fusing message, URL, QR, UPI, transaction, behavior, and graph signals.
7. **NetworkX Fraud Ring Graph** (`GET /api/fraud-network`, `GET /api/fraud-network/node/{id}`) visualizing synthetic mule clusters with search/filter/zoom and node inspector.
8. **Interactive Scam Simulator** (8 Indian UPI scam archetypes) & **Pre-Payment Safety Interceptor** (`SimulatedPaymentModal`).
9. **Fraud Incident Reporting** (`POST /api/reports`, `GET /api/reports`) generating `UPI-2026-XXXXXX` briefs with 1930 helpline / `cybercrime.gov.in` advisory and print/copy actions.
10. **Judge Demo Mode Bar** quick-jumping to 5 demonstration scenarios.
11. **Vercel SPA Deployment Config** (`vercel.json` + `frontend/vercel.json`) and **Docker Compose** setup.

---

## 3. Existing Incomplete Features & Bugs

| Area | Issue | Impact |
|---|---|---|
| **Alert API Bug** | `schemas/fraud.py` `AlertOut` expects `timestamp`, while `models.Alert` defines `created_at` (no alias/mapping). | `GET /api/alerts` fails with Pydantic validation error whenever DB alert rows exist (seeded DB has 4 alerts!). |
| **Hardcoded Dashboard & Admin Telemetry** | `api/dashboard.py` and `api/admin.py` return hardcoded arrays for `fraud_over_time`, `scam_categories`, `risk_distribution`, `recent_transactions`, `top_suspicious_upis`, `daily_trends`, `geo_distribution`, and `scans_performed`. | Analytics do not reflect real stored database records. |
| **QR Image Upload Not Implemented** | `ScanQrPage.tsx` states *"Camera scan & upload simulated in demo mode"*; `qr_analyzer.py` ignores `image_base64` completely and omits `db` session when calling `upi_analyzer.analyze()`. | Cannot upload/decode real QR images or use live DB report counts during QR checks. |
| **Missing Required Modules** | No **Screenshot & Message OCR Analyzer**, no **AI Security Assistant** (English/Kannada/Hindi), no **Transaction / Scan History** page, no **Settings / Profile** page, no **Forgot Password / Password Reset** flow, no **CSV/PDF Analytics Export**, no **Report Status Tracking / Admin Review / Duplicate Detection / File Upload**, no **Notifications** system, no **Audit Logs**, no **Model Versions** table. | Major portfolio requirements missing. |
| **ML Pipeline Quality & Leakage** | `synthetic_data.py` templates are small and trivially separable — `metrics.json` reports **1.0 / 1.0 / 1.0 / 1.0** (contradicting `docs/ml.md` which claims 96.7%!). `anomaly_detector.py` uses `np.random.uniform(5.0, 15.0)` during inference and **never incorporates `iso_score` into the final `risk_score`**. | Unreliable, non-deterministic scoring and overstated ML evaluation metrics. |
| **Risk Threshold Mismatch** | Existing code maps 30–59 = SUSPICIOUS, 60–79 = HIGH, 80–100 = CRITICAL. Prompt specifies illustrative tiers: **0–29 Low Risk, 30–69 Suspicious, 70–100 High Risk** (calibrated against evaluation data). | Inconsistent risk categorization across backend/frontend. |
| **Missing Metadata on Scan Results** | Analysis responses omit `model_version`, `analysis_mode` (`ML_MODEL` vs `RULE_BASED_FALLBACK`), `explanation`, and `analyzed_at` timestamp, and `analyze.py` does not persist `user_id` or allow per-user history queries. | Incomplete auditability & explainability. |
| **Silent Fake Fallbacks in Frontend** | `frontend/src/services/api.ts` swallows API errors and returns fake login success (`demo-jwt-token-upishield-2026`), fake register success, fake retrain `'SUCCESS'`, fake report submission, and fake dashboard stats. | Violates real-functionality standards and hides real failures/401s. |
| **UI / Navigation & Layout** | Horizontal top navbar crowds 8 links + 4 buttons (collapses below `xl`), lacks modern fintech sidebar layout, lacks dedicated Overview/History/Analytics/Screenshot/Assistant/Settings/Admin sub-nav, no toast notifications, no explicit loading/empty/error states across all pages, `tsconfig.json` has `strict: false`. | Dated hackathon layout rather than portfolio-grade fintech UI. |
| **Incomplete URL Checker** | `url_analyzer.py` misses URL shortener detection, lookalike/typosquatting Levenshtein checks, punycode/IDN homographs, `@` userinfo tricks, excessive subdomains, and suspicious query params (e.g., `redirect=`, `token=`, `upi=`). | Misses common phishing URL patterns. |

---

## 4. Security Vulnerabilities Found (CRITICAL → LOW)

| Severity | Location | Vulnerability |
|---|---|---|
| **CRITICAL** | `backend/app/api/auth.py:59` | **Privilege Escalation:** `role="admin" if "admin" in user_in.email.lower() else "user"`. Any attacker registering `admin123@gmail.com` gains full admin privileges. |
| **CRITICAL** | `backend/app/api/admin.py` | **Missing Authorization (Broken Access Control):** `/api/admin/statistics`, `/api/admin/models`, `/api/admin/retrain`, and `/api/admin/mongodb` have **no authentication or admin role check** at all. |
| **CRITICAL** | `frontend/src/services/api.ts:38-77` | **Auth Bypass / Fake Token:** Failed logins (including wrong password `401`) silently log the user in with a hardcoded token and assign `role: 'admin'` if email contains `'admin'`. |
| **HIGH** | `backend/app/core/security.py:10,19` | **Weak Password Hashing:** Uses a **hardcoded static salt** (`"upishield_static_salt_2026"`) for PBKDF2 and retains an **unsalted SHA-256** verification fallback. |
| **HIGH** | `backend/app/core/config.py:11` & `docker-compose.yml:12` | **Hardcoded JWT Secret Fallback:** Static `SECRET_KEY` defaults committed in repo; allows forging JWTs if env var is unset in production. |
| **HIGH** | `backend/app/core/config.py:32` & `main.py:58-64` | **Insecure CORS Configuration:** `CORS_ORIGINS` contains `"*"` together with `allow_credentials=True`. |
| **HIGH** | `backend/app/api/reports.py` | **Missing Upload Security & Auth/Ownership:** Accepts arbitrary `screenshot_name` with no file upload validation; `GET /api/reports` exposes all fraud reports publicly without ownership filtering or sensitive-data masking; random 6-digit incident ID risks collision. |
| **HIGH** | Backend-wide | **No Rate Limiting / Security Headers / Global Exception Masking:** No rate limits on login, register, password reset, scan, assistant, or report endpoints; no `X-Content-Type-Options`, `X-Frame-Options`, `Referrer-Policy`, or `Content-Security-Policy` headers. |
| **MEDIUM** | `backend/app/api/analyze.py:157` | **Data Leakage & Ownership Gap:** `RiskAssessment` rows never store `user_id`; no scan history ownership enforcement; `GET /api/fraud-network/node/{id}` and `/api/analyze/qr` lack input sanitization/length caps. |
| **MEDIUM** | `backend/app/api/auth.py` | **Missing Password Policy, Account Status Check on Login, Logout / Token Revocation, Password Reset:** No minimum password strength check, login doesn't reject `is_active=False`, no `jti`/token version invalidation on logout or password change. |
| **MEDIUM** | `backend/app/services/qr_analyzer.py:34` | **Uncaught Invalid Amount / Missing `am` Validation:** Negative/NaN/Inf amounts or malformed `pa` VPAs inside UPI URIs are not validated cleanly. |
| **MEDIUM** | `backend/app/api/analyze.py:39` | **Sensitive Data Logging / Storage:** Stores raw message preview without masking potential OTP/PIN/card/phone patterns; no safe-handling warning when user pastes OTP/PIN. |
| **LOW** | `backend/app/api/admin.py:113` | Returns raw exception string `str(e)` to client on retrain error. |
| **LOW** | `frontend/src/components/SimulatedPaymentModal.tsx:206` | Uses `window.location.href = '/transaction-analysis'` causing full page reload instead of SPA navigation. |
| **LOW** | `backend/app/database/mongodb.py:71` | `get_stats()` exposes raw `MONGODB_URL` (could contain credentials in Atlas URIs) on unauthenticated `/api/health` and `/api/admin/mongodb`! |

---

## 5. Proposed Target Architecture

We will **upgrade the existing codebase in place** with **zero unnecessary framework migrations**, preserving full compatibility with **Vercel (`frontend/`)** and **Docker / FastAPI (`backend/`)**.

### Backend Upgrades (FastAPI + SQLAlchemy + Scikit-Learn + NetworkX)
- **Security Core (`app/core/`):**
  - Per-password salted **bcrypt** hashing via `bcrypt` library directly (removing static salt & unsalted SHA-256 fallback; supporting seamless re-verification for seeded accounts).
  - Strong env-driven `SECRET_KEY` (with cryptographically random ephemeral dev secret & production startup warning/failure guard if missing).
  - JWT access tokens with `sub`, `uid`, `role`, `jti`, `tv` (token version for real logout/reset invalidation), `iat`, `exp`.
  - Optional HTTP-only `SameSite=Lax` cookie + Bearer header support (seamless for both same-origin proxy and cross-origin Vercel→API).
  - Sliding-window **in-memory rate limiter** dependency (configurable, per-IP + route group).
  - Security headers middleware, strict explicit CORS origins (env-configurable `CORS_ORIGINS`, no wildcard with credentials), request size guard, and structured error envelopes.
  - Sensitive data masking helper (masks phone numbers, OTPs, PINs, card numbers, MongoDB URI credentials).
- **Database Models (`app/database/models.py`):**
  - Existing models upgraded with proper indexes, `user_id` ownership FKs, `is_demo` flags, and migration-safe startup column checks (so existing `upi_shield.db` upgrades cleanly or recreates if needed without crashing):
    - `User` (+ `token_version`, `last_login_at`)
    - `PasswordResetToken` (hashed one-time reset token + expiry + `used_at`)
    - `Transaction` (existing + `is_demo`, `payment_description`, `transaction_type`)
    - `UPIIdentifier` (existing + renamed semantics: `suspicious_entities` unified view + `entity_type`, `verification_status`, `source`)
    - `SuspiciousEntity` (new normalized table for UPI IDs, URLs, domains, phone numbers)
    - `FraudReport` (+ `user_id`, `reported_url`, `scam_message`, `evidence_filename`, `evidence_content_type`, `evidence_size`, `duplicate_of_id`, `verification_status`, `admin_notes`, `reviewed_by`, `reviewed_at`, `is_demo`)
    - `RiskAssessment` (+ `user_id`, `model_version`, `analysis_mode`, `explanation`, `is_demo`)
    - `ScamMessage`, `Alert`, `DeviceProfile`, `FraudRelationship` (preserved)
    - `Notification` (per-user alerts & report review updates)
    - `AuditLog` (actor, action, target_type, target_id, metadata JSON, IP, created_at)
    - `ModelVersion` (model_name, version, algorithm, metrics JSON, calibration notes, dataset_info, is_active, trained_at)
- **ML & Detection Engines (`app/ml/` & `app/services/`):**
  - Enhanced synthetic dataset with realistic **hard negatives**, ambiguous messages, code-mixed Hinglish/Kanglish, and overlapping legitimate/suspicious bank/merchant texts — **preventing trivial 1.000 accuracy leakage** and reporting honest stratified k-fold + holdout metrics + threshold calibration!
  - Consistent illustrative risk thresholds: **0–29 Low Risk**, **30–69 Suspicious**, **70–100 High Risk** (clearly documented as application-defined thresholds calibrated against evaluation data).
  - Deterministic `TransactionAnomalyService` (zero `np.random` calls!) fusing calibrated **IsolationForest** anomaly score + statistical features + transparent `RULE_BASED_FALLBACK` label when model artifact missing.
  - Upgraded `QRAnalyzerService`: strict UPI URI parsing, query param checks (`pa`, `pn`, `am`, `cu`, `tn`, `tr`, `mode`, `orgid`, `sign`, `mc`), negative/zero/token amount detection, URL-in-note detection, `db` lookup for reported VPAs & `SuspiciousEntity`, and safe no-auto-payment disclaimer.
  - Upgraded `URLAnalyzerService`: pure static analysis (ZERO outbound requests — immune to SSRF/redirects!), URL shortener detection, IDN/punycode detection, Levenshtein typosquatting/lookalike detection, `@` userinfo deception, excessive subdomains, suspicious path & query params, HTTPS check, DB `SuspiciousEntity` threat lookup, optional Google Safe Browsing / VirusTotal stub only if API key configured (still safe static-first).
  - New `ScreenshotAnalyzerService`: safe file validation (MIME + extension + magic bytes + max 5 MB), optional server-side Tesseract OCR check, client-side extracted text acceptance & review flow, preprocessing, scam pattern + impersonation + credential-lure detection, explicit disclaimer (*"Screenshot is never verified proof of a completed transaction"*).
  - New `AssistantService`: backend-only LLM integration (`GEMINI_API_KEY` or `OPENAI_API_KEY` via `httpx`, never exposed to frontend!), strict system prompt forbidding PIN/OTP/password requests, supporting **English, Kannada (`kn`), and Hindi (`hi`)**, plus transparent structured knowledge-base fallback clearly labeled `"mode": "KNOWLEDGE_BASE_FALLBACK"` when no LLM API key is configured.
- **Modular APIs (`app/api/`):**
  - `/api/auth/*`: register (forced `role="user"`), login (JSON + OAuth2 form), logout (bumps `token_version`), forgot-password, reset-password, me (GET/PATCH profile), change-password.
  - `/api/analyze/*`: message, url, upi, qr (JSON + multipart image check), transaction, screenshot (multipart upload + text analysis), unified — all attaching optional `user_id`, persisting `RiskAssessment`, masking sensitive text, returning `model_version`, `analysis_mode`, `explanation`, `analyzed_at`.
  - `/api/history/*`: authenticated user's own scan history & transaction history with search, filter, pagination, delete (owner only), plus CSV export.
  - `/api/analytics/*`: real DB-aggregated daily/weekly/monthly trends, risk distribution, fraud categories, demo vs live data split toggle, CSV export, and real downloadable PDF summary report (`GET /api/analytics/export/pdf`).
  - `/api/reports/*`: authenticated (or optional guest submit with owner tracking on login) report submission with multipart evidence upload (validated, UUID stored filename outside web root), SHA/entity **duplicate detection**, status tracking (`UNVERIFIED` / `UNDER_REVIEW` / `VERIFIED_PATTERN` / `DISMISSED` — never calling unverified reports "confirmed fraud"), user notifications on status changes.
  - `/api/notifications/*`: user notification feed & mark-read.
  - `/api/assistant/*`: `POST /api/assistant/chat` (en/hi/kn, scanner-result context support, PIN/OTP refusal safeguard) and `GET /api/assistant/status`.
  - `/api/admin/*` (**STRICT `require_admin` RBAC on every endpoint**): statistics, users (list, toggle active, view activity), reports (list, review/update status + notes + notify user), entities (CRUD suspicious entities), model versions & metrics, retrain, audit logs, system health (masked URLs, no secrets).
  - `/api/dashboard`, `/api/alerts` (fixed `created_at` → `timestamp`), `/api/scams`, `/api/fraud-network` (preserved & powered by real DB + NetworkX).

### Frontend Redesign (React 18 + TypeScript + Vite + Tailwind CSS)
- **Design System:** Premium navy blue (`#060D1F`, `#0B152B`, `#101E3A`) & electric blue (`#2563EB`, `#38BDF8`, `#0EA5E9`) fintech cybersecurity aesthetic, `Inter` + `JetBrains Mono` typography, subtle motion transitions, crisp borders, responsive cards, Recharts data visualizations.
- **Navigation Shell:** Persistent collapsible **sidebar navigation** (desktop) + responsive mobile drawer with all 10 required sections:
  1. Overview (`/overview` & `/dashboard`)
  2. AI Fraud Scanner (`/scanner` — unified Message + Transaction + UPI tabs, preserving `/analyze-message`, `/check-upi`, `/transaction-analysis`)
  3. QR Code Scanner (`/scan-qr` — real image upload via `jsqr` + camera/URI paste + decoded-before-verdict flow)
  4. URL Security Checker (`/check-url`)
  5. Screenshot Analyzer (`/screenshot-analyzer` — real image upload + `tesseract.js` OCR preview/edit before analysis)
  6. Transaction History (`/history` — scan & transaction records, search, filters, pagination)
  7. Fraud Analytics (`/analytics` — real DB metrics, Daily/Weekly/Monthly switcher, risk & category charts, demo vs live badge, CSV & PDF export)
  8. AI Security Assistant (`/assistant` — English, Kannada, Hindi selector, safety-first guidance, live LLM or labeled KB fallback)
  9. Report Fraud (`/report-fraud` — submit UPI/URL/message/incident/screenshot, duplicate notice, status tracking, 1930 emergency dossier)
  10. Settings (`/settings` — profile edit, password change, notification prefs, privacy controls)
- **Separate Protected Admin Navigation** (visible & accessible only when `user?.role === 'admin'` via `ProtectedRoute`):
  - Admin Console (`/admin`): Overview & System Health, Users & Activity, Fraud Reports Queue, Suspicious Entities, Model Evaluation & Retrain, Audit Logs.
- **Additional Preserved Routes:** Landing Page (`/`), Fraud Network Graph (`/fraud-network`), Scam Simulator (`/simulator`), Login (`/login`), Register (`/register`), Forgot Password (`/forgot-password`), Reset Password (`/reset-password`).
- **UX Infrastructure:** Global `ToastProvider` notifications, `ProtectedRoute` & `AdminRoute` guards, skeleton loading states, empty states, honest error states, accessible form labels (`htmlFor`, `aria-*`), zero fake auth/API fallbacks.

---

## 6. Migration Risks & Mitigations

| Risk | Mitigation |
|---|---|
| Existing `upi_shield.db` lacks newly added columns/tables | Implement safe idempotent schema upgrade routine (`ALTER TABLE ... ADD COLUMN` checks + `Base.metadata.create_all`) on startup so both existing and fresh DBs work cleanly. |
| Existing seeded passwords used static-salt PBKDF2 | `verify_password()` accepts legacy `pbkdf2_sha256$<hex>` **only** for smooth migration of pre-existing seeded DB rows and immediately **re-hashes to bcrypt on login**; new accounts always use bcrypt. |
| Existing tests in `tests/test_api.py` call `/api/admin/statistics` without auth and expect old `CRITICAL` category strings | Update tests to authenticate as admin for `/api/admin/*`, add unauthorized `401/403` tests, and align risk tier assertions with documented thresholds (`0–29 LOW`, `30–69 SUSPICIOUS`, `70–100 HIGH`). |
| Vercel deployment serves static SPA without Python backend | Maintain `vercel.json` / `frontend/vercel.json`, support `VITE_API_URL` pointing to deployed FastAPI backend (Render/Railway/Fly.io/Docker), add `DEPLOYMENT_GUIDE.md` covering both Vercel frontend and separate FastAPI backend + CORS. |
| No Tesseract binary or LLM API key in local env | Use client-side `tesseract.js` OCR (plus optional server-side `pytesseract` when installed) and backend `AssistantService` with env-configured Gemini/OpenAI API + clearly labeled `KNOWLEDGE_BASE_FALLBACK`. |
| `npm install` on Windows PowerShell blocked by script policy | Always invoke `npm.cmd` / `npx.cmd`. |
| Large frontend bundle (>500 kB) | Add route-level `React.lazy` + `Suspense` code splitting in `App.tsx`. |

---

## 7. Phased Implementation Plan

1. **Phase 1 — Security Core & Database Layer:** Upgrade `config.py`, `security.py`, `rate_limiter.py`, `masking.py`, `models.py`, `migrations.py`, `mongodb.py`, `seed_database.py`.
2. **Phase 2 — Auth, RBAC & Admin APIs:** Upgrade `api/auth.py` (forgot/reset/logout/profile/change-password, strict RBAC), `api/admin.py` (all admin features protected by `require_admin`), `api/notifications.py`.
3. **Phase 3 — ML Pipeline & Detection Services:** Upgrade `synthetic_data.py` & `train_models.py` (realistic evaluation, calibration, `ModelVersion` tracking), `message_analyzer.py`, `url_analyzer.py`, `upi_analyzer.py`, `qr_analyzer.py`, `anomaly_detector.py`, `screenshot_analyzer.py`, `assistant_service.py`, `risk_engine.py`, `graph_service.py`.
4. **Phase 4 — Feature APIs (Analyze, History, Analytics, Reports, Dashboard):** Upgrade `api/analyze.py`, `api/history.py`, `api/analytics.py` (CSV + PDF export), `api/reports.py` (file upload validation, duplicate check, status workflow), `api/dashboard.py`, `api/alerts` bugfix, `main.py` middleware.
5. **Phase 5 — Frontend Redesign & All Modules:** Navy/electric-blue design system, `SidebarLayout`, `ToastContext`, honest `api.ts`, route guards, lazy loading, all 10 user pages + Admin portal + Auth/Reset pages + preserved Fraud Network & Scam Simulator.
6. **Phase 6 — Automated Testing & Verification:** Expand pytest suite (auth, RBAC, privilege escalation, fraud ML, QR, URL, OCR, DB, reports, duplicate detection, invalid/malformed/large files, error handling, analytics export), run full backend tests + frontend `tsc && vite build`, fix every failure, check dependency vulnerabilities.
7. **Phase 7 — Portfolio Documentation:** Create/update `README.md`, `SYSTEM_ARCHITECTURE.md`, `API_DOCUMENTATION.md`, `DATABASE_SCHEMA.md`, `SECURITY.md`, `TESTING_REPORT.md`, `DEPLOYMENT_GUIDE.md` (with zero fabricated claims or secrets).
