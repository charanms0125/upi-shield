# UPI SHIELD — API Documentation

**Base URL:** `/api`  
**Interactive OpenAPI (dev only):** `http://localhost:8000/docs` (disabled in `APP_ENV=production`)

All errors return standard FastAPI JSON envelopes: `{"detail": "..."}`.

---

## 1. Authentication (`/api/auth`)

| Method | Path | Auth | Rate Limit | Description |
|---|---|---|---|---|
| `POST` | `/auth/register` | Public | 10/min | Register new account (`role` always forced to `"user"`). Returns `201` + JWT + HttpOnly cookie. |
| `POST` | `/auth/login` | Public | 15/min | OAuth2 form login (`username`, `password`). Auto-rehashes legacy PBKDF2 to bcrypt. |
| `POST` | `/auth/login/json` | Public | 15/min | JSON login (`{email, password}`). |
| `POST` | `/auth/logout` | Optional | — | Increments `token_version` (revokes all active JWTs) and clears cookie. |
| `POST` | `/auth/forgot-password` | Public | 6/5min | Generic non-enumerating response; generates SHA-256 hashed 30-min reset token. Returns `dev_reset_token` **only** when `APP_ENV=development` and `EXPOSE_DEV_RESET_TOKEN=true`. |
| `POST` | `/auth/reset-password` | Public | 10/5min | Consumes one-time reset token, enforces password strength, bumps `token_version`. |
| `GET` | `/auth/me` | User | — | Returns current authenticated user profile. |
| `PATCH` | `/auth/me` | User | — | Updates allow-listed fields only (`full_name`, `phone_number`, `preferred_language`, `notify_high_risk`, `notify_report_updates`). Cannot alter `role`/`is_active`. |
| `POST` | `/auth/change-password` | User | 8/5min | Verifies current password, updates bcrypt hash, revokes prior JWTs, returns fresh token. |

---

## 2. AI Fraud Analysis (`/api/analyze`, 60 req/min/IP)

Every analysis response includes: `risk_score`, `category` (`LOW` | `SUSPICIOUS` | `HIGH`), `explanation`, `recommendation`, `model_version`, `analysis_mode`, `analyzed_at`, and `assessment_id`.

| Method | Path | Payload | Notes |
|---|---|---|---|
| `POST` | `/analyze/message` | `{ message, language_hint? }` | Supports `en`, `hi`, `kn`, `te`, `ta`, `mr`. Masks sensitive creds & sets `credential_warning`. |
| `POST` | `/analyze/url` | `{ url }` | SSRF-safe static check (never fetches URL). Checks shorteners, lookalikes, `@` userinfo, punycode, HTTPS, query params, watchlist. |
| `POST` | `/analyze/upi` | `{ upi_id }` | VPA regex validation, PSP handle check, keyword spoofs, DB watchlist & live report counts. |
| `POST` | `/analyze/qr` | `{ qr_data }` | Decodes `upi://pay` params (`decoded_params`), validates amount & suspicious notes, queries DB. Rejects empty payload (`400`). |
| `POST` | `/analyze/transaction` | `{ amount, recipient_upi, transaction_type, payment_description?, time_str?, hour?, location, is_new_recipient, device_id, device_changed, transaction_frequency_today }` | Deterministic Isolation Forest + contextual rules. |
| `POST` | `/analyze/screenshot/ocr` | `multipart/form-data` (`file`) | Strict PNG/JPEG/WebP magic-byte & 5 MB cap check. Runs server Tesseract if installed. |
| `POST` | `/analyze/screenshot` | `{ extracted_text, source_type, ocr_engine, filename? }` | Preprocesses OCR text, detects scam patterns & org references, attaches non-verification disclaimer. |
| `POST` | `/analyze/unified` | `{ message?, url?, upi_id?, qr_data?, amount?, transaction_data? }` | Multi-signal weighted fusion across all analyzers + graph centrality. |

---

## 3. AI Security Assistant (`/api/assistant`)

| Method | Path | Auth | Description |
|---|---|---|---|
| `GET` | `/assistant/status` | Public | Reports `llm_configured`, `provider`, and supported languages (`en`, `hi`, `kn`). Never reveals API keys. |
| `POST` | `/assistant/chat` | Public (25/min) | `{ message, language, scan_context?, history? }`. Runs credential-protection guardrail before forwarding to Gemini/OpenAI or `KNOWLEDGE_BASE_FALLBACK`. |

---

## 4. History & Analytics (`/api/history`, `/api/analytics`)

| Method | Path | Auth | Description |
|---|---|---|---|
| `GET` | `/history/scans` | User | Owner-scoped scan history (`scan_type`, `risk_category`, `search`, `limit`, `offset`). |
| `DELETE` | `/history/scans/{id}` | User (Owner) | Deletes only the user's own scan record (`404` otherwise). |
| `GET` | `/history/scans/export/csv` | User | Downloads user's scans CSV (CSV formula-injection safe). |
| `GET` | `/history/transactions` | User | Owner-scoped transaction records. |
| `GET` | `/analytics` | Optional User | Live DB aggregates (`period=daily|weekly|monthly`, `scope=all|live|demo|mine`, filters). |
| `GET` | `/analytics/export/csv` | Optional User | Downloads real analytics CSV. |
| `GET` | `/analytics/export/pdf` | Optional User | Downloads valid `%PDF-1.4` binary analytics report. |

---

## 5. Fraud Reports & Notifications (`/api/reports`, `/api/notifications`)

| Method | Path | Auth | Description |
|---|---|---|---|
| `POST` | `/reports` | Optional User (15/5min) | Submits report (at least one indicator required). Always starts `UNVERIFIED`. Performs SHA-256 fingerprint duplicate detection. |
| `POST` | `/reports/with-evidence` | Optional User (10/5min) | Multipart report + validated screenshot upload stored under UUID filename. |
| `GET` | `/reports/mine` | User | Current user's submitted reports. |
| `GET` | `/reports/track/{incident_id}` | Optional User | Tracks incident status (`admin_notes` visible only to owner/admin). |
| `GET` | `/reports` | User/Admin | Returns all reports for admin, own reports only for user. |
| `GET` | `/notifications` | User | Returns current user's notifications. |
| `PATCH` | `/notifications/{id}/read` | User (Owner) | Marks notification as read. |
| `POST` | `/notifications/read-all` | User | Marks all notifications as read. |

---

## 6. Dashboard, Network & Health

| Method | Path | Auth | Description |
|---|---|---|---|
| `GET` | `/api/dashboard` | Optional User | Real DB summary, 7-day trend, risk distribution, alerts, recent transactions. |
| `GET` | `/api/alerts` | Public | Latest DB alerts (`timestamp` mapped from `created_at`). |
| `GET` | `/api/scams` | Public | Scam category reference descriptions. |
| `GET` | `/api/fraud-network` | Public | Synthetic NetworkX fraud graph nodes & edges. |
| `GET` | `/api/fraud-network/node/{id}` | Public | Node degree & neighbor details. |
| `GET` | `/api/health` | Public | Service health & active modules (zero credentials exposed). |

---

## 7. Admin Console (`/api/admin` — STRICT `require_admin` RBAC)

All endpoints return `401` if unauthenticated and `403` for non-admin users.

| Method | Path | Description |
|---|---|---|
| `GET` | `/admin/statistics` | Macro DB counts (`live` vs `demo`), trends, top risky UPIs, geo distribution. |
| `GET` | `/admin/users` | Paginated user listing (excludes `hashed_password`) with scan/report counts. |
| `PATCH` | `/admin/users/{id}/status` | Enable/disable user account (self-disable blocked; disabling revokes JWTs). |
| `GET` | `/admin/reports` | All submitted reports with status/search filters. |
| `PATCH` | `/admin/reports/{id}` | Update report status/verification, add `admin_notes`, corroborate into watchlist, notify owner, audit log. |
| `GET/POST` | `/admin/entities` | List or add suspicious entities (`UPI`, `URL`, `DOMAIN`, `PHONE`). |
| `PATCH/DELETE` | `/admin/entities/{id}` | Update or remove watchlist entities. |
| `GET` | `/admin/models` | Active model evaluation metrics & synthetic disclaimer. |
| `GET` | `/admin/model-versions` | Historical `ModelVersion` records. |
| `POST` | `/admin/retrain` | Retrains NLP + Isolation Forest models, reloads live services, logs new `ModelVersion` & audit entry. |
| `GET` | `/admin/audit-logs` | Immutable action audit log (no secrets/passwords stored). |
| `GET` | `/admin/health` | DB status (masked URI), artifact availability, LLM/OCR flags, security flags. |
