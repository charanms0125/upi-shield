# UPI SHIELD — System Architecture

## 1. Overview

UPI SHIELD v2.0 uses a decoupled **React/Vite SPA** frontend (deployed on **Vercel**) communicating over REST/JSON with a **FastAPI** backend backed by **SQLAlchemy** (`SQLite` local default / `PostgreSQL` production) and an optional **MongoDB** mirror.

## 2. High-Level Diagram

```mermaid
flowchart TB
    subgraph Client["Frontend (Vercel SPA - React 18 + TS + Tailwind)"]
        UI["Sidebar AppShell (10 Modules + Admin Console)"]
        QR["jsQR Client-Side Image Decoder"]
        OCR["tesseract.js Client-Side OCR (eng/hin/kan)"]
        API_CLIENT["Axios Client (Bearer JWT + HttpOnly Cookie)"]
    end

    subgraph Backend["Backend API (FastAPI + Uvicorn)"]
        MW["Security Headers + CORS + Exception Masking"]
        RL["Sliding-Window Rate Limiter"]
        AUTH["Auth & RBAC (bcrypt + JWT token_version)"]
        ROUTERS["Modular Routers: auth, analyze, assistant, history, analytics, reports, notifications, dashboard, network, admin"]
    end

    subgraph Engines["Detection & Intelligence Services"]
        MSG["MessageAnalyzerService (Word+Char TF-IDF + LR + Rules)"]
        URL["URLAnalyzerService (SSRF-Safe Static Heuristics)"]
        UPI["UPIAnalyzerService (VPA Syntax + DB Intelligence)"]
        QR_SVC["QRAnalyzerService (URI Parser + Param Checks)"]
        TXN["TransactionAnomalyService (Deterministic IF + Context)"]
        SS["ScreenshotAnalyzerService (OCR Noise Clean + Pattern Match)"]
        ASST["AssistantService (Gemini/OpenAI Proxy or KB Fallback)"]
        GRAPH["FraudGraphService (NetworkX DiGraph)"]
    end

    subgraph Data["Persistence Layer"]
        SQL["SQLite / PostgreSQL (14 ORM Models)"]
        ML_ART["joblib Artifacts + metrics.json"]
        FS["uploads/evidence (UUID Filenames, Outside Web Root)"]
        MONGO["Optional MongoDB Mirror"]
    end

    UI --> QR --> API_CLIENT
    UI --> OCR --> API_CLIENT
    API_CLIENT --> MW --> RL --> AUTH --> ROUTERS
    ROUTERS --> Engines
    Engines --> ML_ART
    Engines --> SQL
    ROUTERS --> SQL
    ROUTERS --> FS
    ROUTERS -.-> MONGO
```

## 3. Core Architectural Decisions

1. **Preserve Existing Stack:** Kept FastAPI + React/Vite/Tailwind + Vercel deployment rather than introducing unnecessary framework churn.
2. **Honest API Semantics:** Eliminated silent mock fallbacks in the frontend API layer (`frontend/src/services/api.ts`). When an API fails or the backend is offline, users see real error states instead of fabricated login success or fake report confirmations.
3. **Transparent ML Fallback:** If trained `.joblib` artifacts are unavailable on disk, backend services run deterministic rule-based scoring and explicitly tag responses with `analysis_mode: "RULE_BASED_FALLBACK"`.
4. **Client-Side Decoding for Vercel Compatibility:** QR image decoding (`jsQR`) and image OCR (`tesseract.js`) execute directly in the browser without requiring native C binaries (`libzbar`, `tesseract`) on serverless hosts, while server-side validation and optional `pytesseract` remain supported.
5. **Consistent Illustrative Risk Tiers:** All analyzers map numeric risk scores (`0–100`) through `classify_risk_score()`:
   - `0–29`: `LOW`
   - `30–69`: `SUSPICIOUS`
   - `70–100`: `HIGH`
6. **Zero Outbound Fetching on Suspect URLs:** `URLAnalyzerService` performs pure lexical, entropy, homograph, shortener, Levenshtein typosquatting, query-param, and local DB watchlist inspection — completely preventing SSRF and malicious redirects.
7. **Bundle Code Splitting:** All page routes in `App.tsx` load lazily via `React.lazy` + `Suspense`, reducing initial JS bundle size from `827 kB` to `278 kB` (`90.9 kB` gzipped).

## 4. Request Lifecycle (Authenticated Analysis Scan)

1. Browser submits request with `Authorization: Bearer <jwt>` (and `HttpOnly` cookie if same-origin).
2. Security middleware injects `X-Content-Type-Options`, `X-Frame-Options`, `Referrer-Policy`, `Permissions-Policy`.
3. Rate limiter checks per-IP sliding window (`429` if exceeded).
4. Optional/required auth dependency verifies JWT signature, expiry, `is_active`, and `token_version`.
5. Pydantic v2 schema validates bounds, lengths, patterns, and allowed enums.
6. Domain analyzer computes score, category, explanation, indicators, contributions, `model_version`, `analysis_mode`, and `analyzed_at`.
7. `mask_sensitive_text()` masks OTP/PIN/CVV/card patterns before persisting `RiskAssessment` scoped to `user_id`.
8. High-risk scans for signed-in users with `notify_high_risk=true` generate an in-app `Notification`.
