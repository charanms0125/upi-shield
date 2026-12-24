# UPI SHIELD — Security Policy & Architecture Controls

## 1. Vulnerabilities Fixed During v2.0 Upgrade

| Severity | Previous Issue | Remediation |
|---|---|---|
| **CRITICAL** | Email substring admin escalation (`"admin" in email`) | Public registration always forces `role="user"`. Profile `PATCH` allow-lists safe fields only. |
| **CRITICAL** | Unauthenticated `/api/admin/*` endpoints | Every `/api/admin/*` endpoint enforces `Depends(require_admin)` returning `401`/`403`. |
| **CRITICAL** | Frontend silent fake login fallback granting admin token on `401` | Removed all fake auth/API fallbacks in `api.ts`; errors surface honestly. |
| **HIGH** | Static-salt PBKDF2 + unsalted SHA-256 fallback | Migrated to **`bcrypt`** (`rounds=12`, random salt per password); upgraded existing local DB hashes. |
| **HIGH** | Hardcoded JWT `SECRET_KEY` defaults | Removed from `config.py` and `docker-compose.yml`; production requires env var (≥32 chars) or refuses to boot. |
| **HIGH** | `CORS_ORIGINS = ["*"]` with `allow_credentials=True` | Explicit origin list parsed from env; wildcard entries automatically rejected. |
| **HIGH** | Unvalidated file evidence & public report listing | Added extension, MIME, magic-byte, non-empty, and 5 MB validation + UUID filenames outside web root; `GET /api/reports` enforces ownership. |
| **MEDIUM** | Missing logout revocation & password reset | Added `token_version` JWT claim revocation on logout, password change, reset, and admin disable; hashed single-use reset tokens. |
| **MEDIUM** | Unmasked DB URL & raw exception responses | Added `mask_connection_url()`, `mask_sensitive_text()`, and global exception handler hiding tracebacks. |
| **MEDIUM** | No rate limiting or security headers | Added thread-safe sliding-window rate limiter (`429 Retry-After`) and `nosniff`, `DENY`, `Referrer-Policy`, `Permissions-Policy`, and prod HSTS headers. |

## 2. Data Privacy & Non-Storage Guarantee

- **Never stored:** UPI PINs, OTPs, MPINs, CVVs, plaintext passwords, netbanking credentials, or raw reset tokens.
- **Masking:** Scan previews and audit logs automatically pass through `mask_sensitive_text()` (redacting literal `OTP`, `PIN`, `CVV`, `password`, 13–19 digit card numbers, and 12-digit ID numbers).
- **CSV Formula Safety:** Exported CSV cells beginning with `=`, `+`, `-`, or `@` are prefixed with `'` to mitigate spreadsheet formula injection.
- **AI Assistant Guardrail:** Messages matching sensitive credential patterns are blocked locally before reaching any external LLM API.

## 3. SSRF & Safe Link Handling

`URLAnalyzerService` never makes outbound HTTP requests, DNS lookups, or redirect follows for user-submitted URLs. Dangerous non-HTTP schemes (`javascript:`, `data:`, `vbscript:`, `file:`) are immediately flagged without evaluation.

## 4. Safe File Uploads

- Allowed formats: `.png`, `.jpg`, `.jpeg`, `.webp`
- Verified via extension allow-list, MIME header, AND binary magic bytes (`PNG`, `JPEG`, `RIFF/WEBP`).
- Enforced size limits: `> 0 bytes` and `<= 5 MB` (returns `400` / `413`).
- Stored under random `uuid4().hex` names inside `backend/uploads/` with `realpath` directory-containment check (not served statically).

## 5. Regulatory & Scope Disclaimer

UPI SHIELD does **not** hold regulatory certification and does **not** integrate with NPCI, RBI, banks, or law enforcement APIs. For real financial cyber fraud in India, contact your bank and call **1930** (`https://cybercrime.gov.in`).

## 6. Reporting a Vulnerability

If deploying or extending this project publicly, rotate `SECRET_KEY`, enable `APP_ENV=production` and `COOKIE_SECURE=true`, use PostgreSQL over TLS, restrict `CORS_ORIGINS` strictly to your production frontend origin, and place Redis behind the rate limiter.
