# UPI SHIELD — Portfolio Edition v2.0

**AI-Powered UPI Fraud Detection, Phishing Analysis & Financial Cybersecurity Platform**

[![Python](https://img.shields.io/badge/Python-3.10+-2563EB.svg)](https://www.python.org/)
[![FastAPI](https://img.shields.io/badge/FastAPI-0.141-0EA5E9.svg)](https://fastapi.tiangolo.com/)
[![React](https://img.shields.io/badge/React-18.2-38BDF8.svg)](https://react.dev/)
[![TypeScript](https://img.shields.io/badge/TypeScript-5.2-3178C6.svg)](https://www.typescriptlang.org/)
[![Tailwind CSS](https://img.shields.io/badge/TailwindCSS-3.4-06B6D4.svg)](https://tailwindcss.com/)
[![Scikit-Learn](https://img.shields.io/badge/Scikit--Learn-1.7-F97316.svg)](https://scikit-learn.org/)

> **Important Disclaimer:** UPI SHIELD is an educational and software engineering portfolio project. It is **not** affiliated with, certified by, or connected to NPCI, RBI, any bank, or government agency, and it never processes real UPI payments. All risk thresholds (`0–29` Low, `30–69` Suspicious, `70–100` High) are application-defined illustrative indicators evaluated on synthetic data.

---

## 1. Project Overview & Problem Statement

Digital payment fraud targeting Unified Payments Interface (UPI) users commonly relies on social engineering rather than breaking payment cryptography:
- **Fake KYC & Utility Disconnection Threats:** Urgent SMS/WhatsApp notices demanding ₹1/₹10 "verification fees" or linking to lookalike domains.
- **Deceptive Debit QR Codes & Fake Refunds:** Tricking users into scanning a QR code and entering their UPI PIN under the false claim of *receiving* a refund or cashback.
- **Forged Payment Screenshots:** Claiming a payment succeeded using altered receipt images without an actual bank credit.
- **Account Takeover & Nocturnal Anomalies:** Sudden high-value transfers at odd hours from new devices to unfamiliar recipients.

**UPI SHIELD v2.0** upgrades the original hackathon prototype into a secure, modular, full-stack portfolio platform that evaluates messages, URLs, UPI IDs, QR codes, screenshots, and transaction metadata with **explainable risk scoring**, **real database-backed analytics**, **strict RBAC authentication**, and a **multilingual AI security assistant**.

---

## 2. Key Features

| Module | Capabilities |
|---|---|
| **Overview** | Live DB-backed metrics, 7-day trend chart, risk tier donut chart, recent alerts, and transactions clearly tagged `DEMO` vs live. |
| **AI Fraud Scanner** | Unified workbench combining **Transaction Anomaly Detection** (deterministic Isolation Forest + contextual rules), **Multilingual Message NLP** (en/hi/kn/te/ta/mr), and **UPI VPA Check**. |
| **QR Code Scanner** | Real QR image upload decoded client-side via `jsQR`, URI parameter preview **before** assessment, malformed/token-amount checks, DB watchlist lookup, no auto-payment. |
| **URL Security Checker** | Pure static, **SSRF-safe** inspection for lookalike/typosquatting domains, URL shorteners, `@` userinfo deception, punycode, HTTPS status, suspicious query params, and local watchlist matches. |
| **Screenshot Analyzer** | Validated image upload + real OCR via `tesseract.js` (`eng`/`hin`/`kan`) or optional server `pytesseract`. Shows editable extracted text before analysis and warns that screenshots are never proof of payment. |
| **Transaction History** | Authenticated user's own scan & transaction history with search, risk-tier filter, delete own scan, and formula-safe CSV export. |
| **Fraud Analytics** | Real DB aggregates across Daily/Weekly/Monthly windows, live vs demo vs personal scope filters, charts, downloadable **CSV** and genuine **`%PDF-1.4`** reports. |
| **AI Security Assistant** | Backend-only LLM proxy (Gemini or OpenAI) in **English, Kannada, and Hindi** with strict PIN/OTP safety guardrails and a clearly labeled `KNOWLEDGE_BASE_FALLBACK` mode when no LLM key is set. |
| **Report Fraud (1930 Flow)** | Submit UPI ID, URL, phone, scam message, description, and validated evidence image. Performs duplicate detection, keeps reports `UNVERIFIED` until reviewed, supports incident ID status tracking, and prints a 1930 brief. |
| **Settings** | Profile updates, language preference, notification toggles, and password change (revoking prior JWT sessions via `token_version`). |
| **Protected Admin Console** | Strictly RBAC-protected tabs: Overview & System Health, User Management, Fraud Reports Review Queue, Suspicious Entities CRUD, ML Evaluation & Retrain, and Audit Logs. |
| **Interactive Lab** | Preserved **NetworkX Fraud Ring Graph** and **8-Archetype Scam Simulator** + **Pre-Payment Safety Interceptor** modal. |

---

## 3. System Architecture

```mermaid
flowchart LR
    User["Web Browser (React 18 + TS + Vite)"] -->|HTTPS + Bearer JWT / HttpOnly Cookie| API["FastAPI Backend (/api)"]
    User -->|Client-side jsQR & tesseract.js| Local["Local QR Decode & OCR"]
    API --> Sec["Security Layer: Bcrypt, JWT + token_version, Rate Limiter, Masking, Upload Validator"]
    Sec --> Services["Detection Services"]
    Services --> ML["Scikit-Learn Artifacts (Word+Char TF-IDF LR + Isolation Forest)"]
    Services --> Static["SSRF-Safe URL / UPI / QR / Screenshot Analyzers"]
    Services --> Graph["NetworkX Fraud Graph"]
    API --> Assist["Backend AI Assistant (Gemini / OpenAI or KB Fallback)"]
    API --> DB["SQLAlchemy ORM (SQLite local / PostgreSQL prod)"]
    API -.->|Optional Mirror| Mongo["MongoDB"]
    API --> Uploads["Validated Uploads Dir (outside web root)"]
```

See [SYSTEM_ARCHITECTURE.md](file:///d:/My%20projects/upi-shield/SYSTEM_ARCHITECTURE.md) for full details.

---

## 4. Technology Stack

- **Frontend:** React 18, TypeScript 5.2, Vite 5.4, Tailwind CSS 3.4, Recharts 2.12, Lucide React, React Router v6, Axios, `jsQR`, `tesseract.js`. Deployed on **Vercel**.
- **Backend:** Python 3.10+, FastAPI 0.141, Pydantic v2, SQLAlchemy 2.0, Uvicorn, `httpx`, `bcrypt`, `python-jose`.
- **ML & Graph:** `scikit-learn` (Word+Char `FeatureUnion` TF-IDF + Logistic Regression, `IsolationForest`), `NetworkX`, `pandas`, `numpy`, `joblib`.
- **Database:** SQLite (local default), PostgreSQL (production recommended), optional MongoDB mirror (`pymongo`).

---

## 5. Screenshots

> Run the app locally (see Section 6) to capture portfolio screenshots into `docs/screenshots/` for your GitHub showcase:
> - `overview.png` — Navy & electric-blue Overview dashboard with live DB charts
> - `scanner.png` — AI Fraud Scanner with explainable risk breakdown
> - `qr-scanner.png` — QR Code Scanner showing pre-assessment decoded parameters
> - `analytics.png` — Fraud Analytics with CSV / PDF exports
> - `admin.png` — Protected Admin Console & Leakage-Free ML Evaluation tab

---

## 6. Local Installation & Setup

### Prerequisites
- Python 3.10+
- Node.js 18+ and npm (`npm.cmd` on Windows PowerShell if script execution policy blocks `npm.ps1`)

### Backend Setup
```bash
cd backend
python -m venv venv

# Windows PowerShell:
.\venv\Scripts\Activate.ps1
# Linux / macOS:
# source venv/bin/activate

pip install -r requirements.txt

# Copy env template and set SECRET_KEY (see .env.example)
# cp ../.env.example .env

# Train leakage-free ML artifacts & run idempotent DB seed/migrations
python -m app.ml.train_models
python -m scripts.seed_database

# Start FastAPI server
uvicorn app.main:app --reload --port 8000
```
API docs (development mode): `http://localhost:8000/docs`

### Frontend Setup
```bash
cd frontend
npm install   # or npm.cmd install on Windows PowerShell
npm run dev   # or npm.cmd run dev
```
Open `http://localhost:5173`. Vite proxies `/api` requests to `http://localhost:8000`.

### Seeded Local Demo Accounts
| Role | Email | Password |
|---|---|---|
| Standard User | `user@upishield.demo` | `User@123` |
| Administrator | `admin@upishield.demo` | `Admin@123` |

---

## 7. Environment Variables

See [.env.example](file:///d:/My%20projects/upi-shield/.env.example). Never commit `.env` files or secrets.

| Variable | Description | Default |
|---|---|---|
| `APP_ENV` | `development` or `production` | `development` |
| `SECRET_KEY` | JWT signing key (min 32 chars; mandatory in production) | Ephemeral dev key |
| `DATABASE_URL` | SQLAlchemy DB URI (`sqlite:///...` or `postgresql://...`) | `sqlite:///./upi_shield.db` |
| `CORS_ORIGINS` | Comma-separated allowed origins (no `*`) | `localhost:5173,3000` |
| `COOKIE_SECURE` | Set `true` behind HTTPS in production | `false` |
| `EXPOSE_DEV_RESET_TOKEN` | Returns one-time reset token only in dev (forced `false` in prod) | `true` (dev) |
| `RATE_LIMIT_ENABLED` | Enable per-IP sliding-window rate limiter | `true` |
| `GEMINI_API_KEY` / `OPENAI_API_KEY` | Optional backend-only LLM keys for AI Assistant | Unset (KB fallback) |
| `MONGODB_ENABLED` / `MONGODB_URL` | Optional MongoDB mirror | `false` |
| `VITE_API_URL` | Frontend API base URL (set on Vercel for deployed backend) | `/api` |

---

## 8. Machine Learning Evaluation (Synthetic Data)

Models are evaluated strictly without template leakage using **`GroupShuffleSplit`** + **5-fold `StratifiedGroupKFold`** on `template_id` (see `backend/app/ml/train_models.py`):

| Model | Version | Accuracy | Precision | Recall | F1 | ROC-AUC |
|---|---|---|---|---|---|---|
| Multilingual NLP Classifier | `nlp-v2.0` | `88.9%` | `72.9%` | `100.0%` | `84.3%` | `0.992` |
| Transaction Anomaly Detector (IF) | `iso-v2.0` | `95.9%` | `80.3%` | `78.4%` | `79.4%` | `0.987` |

*5-fold StratifiedGroupKFold F1 for `nlp-v2.0`: `0.838 ± 0.053`.*  
**Disclaimer:** Metrics reflect **synthetic datasets generated inside this repository** and do not represent production fraud-detection accuracy.

---

## 9. Testing

```bash
cd backend
python -m pytest -v
```

```bash
cd frontend
npm run build   # runs tsc type-check + Vite production bundle
```

Full results are documented in [TESTING_REPORT.md](file:///d:/My%20projects/upi-shield/TESTING_REPORT.md).

---

## 10. Documentation Index

- [CODEBASE_AUDIT.md](file:///d:/My%20projects/upi-shield/CODEBASE_AUDIT.md) — Pre-upgrade audit & security findings
- [SYSTEM_ARCHITECTURE.md](file:///d:/My%20projects/upi-shield/SYSTEM_ARCHITECTURE.md) — Component & data flow architecture
- [API_DOCUMENTATION.md](file:///d:/My%20projects/upi-shield/API_DOCUMENTATION.md) — REST endpoints & auth rules
- [DATABASE_SCHEMA.md](file:///d:/My%20projects/upi-shield/DATABASE_SCHEMA.md) — Relational schema, indexes & migrations
- [SECURITY.md](file:///d:/My%20projects/upi-shield/SECURITY.md) — Threat model, controls & vulnerability fixes
- [TESTING_REPORT.md](file:///d:/My%20projects/upi-shield/TESTING_REPORT.md) — Automated tests & build verification
- [DEPLOYMENT_GUIDE.md](file:///d:/My%20projects/upi-shield/DEPLOYMENT_GUIDE.md) — Vercel + FastAPI backend deployment

---

## 11. Known Limitations & Future Improvements

- **Synthetic Training Data:** Real-world deployment requires labeled, privacy-scrubbed financial fraud datasets, ongoing drift monitoring, and threshold re-calibration.
- **In-Memory Rate Limiter:** For multi-worker horizontal scaling, migrate `SlidingWindowRateLimiter` to Redis.
- **No Live SMTP Provider:** Password reset returns a one-time token only in `development` mode; production requires SMTP/SendGrid/SES integration.
- **No Live Bank/NPCI Connection:** All UPI checks and SafePay simulations operate on local data only.
- **Optional External Threat Intel:** URL reputation currently relies on static lexical/lookalike rules plus local DB watchlist unless `GOOGLE_SAFE_BROWSING_API_KEY` integration calls are enabled.
- **Future Work:** Redis-backed rate limiting & token blocklist, PostgreSQL + Alembic migrations, live Safe Browsing API lookup, Playwright E2E tests, and per-user behavioral baseline learning.
