# UPI SHIELD — Database Schema

ORM: **SQLAlchemy 2.0** (`backend/app/database/models.py`)  
Local default: **SQLite** (`backend/upi_shield.db`)  
Production target: **PostgreSQL** via `DATABASE_URL`  
Optional mirror: **MongoDB** (`MONGODB_ENABLED=true`)

---

## 1. Entity-Relationship Overview

```mermaid
erDiagram
    users ||--o{ risk_assessments : performs
    users ||--o{ transactions : owns
    users ||--o{ fraud_reports : submits
    users ||--o{ notifications : receives
    users ||--o{ password_reset_tokens : requests
    users ||--o| device_profiles : has
    users ||--o{ audit_logs : triggers
    fraud_reports ||--o| fraud_reports : duplicate_of
```

---

## 2. Tables & Key Columns

### `users`
- `id` (PK), `email` (UNIQUE, indexed), `full_name`, `phone_number`
- `hashed_password` (`bcrypt` `$2b$12$` unique per-password salt)
- `role` (`"user"` | `"admin"`, indexed), `is_active` (bool)
- `token_version` (int — bumped on logout / reset / password change / disable to invalidate JWTs)
- `preferred_language` (`en` | `hi` | `kn`), `notify_high_risk`, `notify_report_updates`
- `last_login_at`, `is_demo` (bool), `created_at`, `updated_at`

### `password_reset_tokens`
- `id` (PK), `user_id` (FK → `users.id` ON DELETE CASCADE, indexed)
- `token_hash` (SHA-256 of raw token, UNIQUE, indexed — raw token never stored)
- `expires_at`, `used_at` (nullable — single-use enforcement), `created_at`

### `risk_assessments` (Scan Records)
- `id` (PK), `user_id` (FK → `users.id`, nullable for anonymous scans, indexed)
- `scan_type` (`MESSAGE` | `URL` | `UPI` | `QR` | `TRANSACTION` | `SCREENSHOT` | `UNIFIED`, indexed)
- `input_preview` (credential-masked text snippet, max 240 chars)
- `risk_score` (float 0–100), `risk_category` (`LOW` | `SUSPICIOUS` | `HIGH`, indexed), `confidence`
- `scam_type`, `indicators` (JSON), `feature_contributions` (JSON), `explanation`, `recommended_action`
- `model_version`, `analysis_mode` (`HYBRID_ML` | `RULE_BASED_FALLBACK` | `STATIC_HEURISTICS` | etc.)
- `is_demo` (bool, indexed), `created_at` (indexed)

### `transactions`
- `id` (PK), `transaction_ref` (UNIQUE, indexed), `user_id` (FK → `users.id`, indexed)
- `sender_upi`, `recipient_upi` (indexed), `recipient_name`, `amount`, `currency`
- `transaction_type` (`P2P` | `P2M` | `COLLECT` | `QR`), `payment_description`
- `timestamp` (indexed), `location`, `device_id`, `ip_address`
- `is_flagged` (indexed), `risk_score`, `risk_category` (indexed), `anomaly_indicators` (JSON)
- `status` (`COMPLETED` | `BLOCKED` | `FLAGGED` | `SIMULATED`, indexed), `is_demo` (indexed), `created_at`

### `fraud_reports`
- `id` (PK), `incident_id` (UNIQUE, indexed — e.g. `UPI-2026-A3F9C1`)
- `user_id` (FK → `users.id`, nullable, indexed)
- `reported_upi` (indexed), `reported_url`, `reported_phone`, `scam_message`, `transaction_ref`
- `amount_lost`, `scam_type` (indexed), `description` (masked)
- `evidence_filename` (display name), `evidence_stored_name` (UUID filename on disk), `evidence_content_type`, `evidence_size`
- `fingerprint` (SHA-256 duplicate key, indexed), `duplicate_of_id` (self-FK)
- `status` (`UNVERIFIED` | `UNDER_REVIEW` | `VERIFIED_PATTERN` | `DISMISSED`, indexed)
- `verification_status` (`UNVERIFIED` | `CORROBORATED` | `REJECTED`)
- `admin_notes`, `reviewed_by` (FK → `users.id`), `reviewed_at`
- `is_demo` (indexed), `created_at` (indexed), `updated_at`

### `suspicious_entities`
- `id` (PK), `entity_type` (`UPI` | `URL` | `DOMAIN` | `PHONE`), `entity_value` (UNIQUE composite index with `entity_type`)
- `risk_score`, `verification_status` (`UNVERIFIED` | `UNDER_REVIEW` | `FLAGGED_PATTERN` | `BENIGN`)
- `report_count`, `source` (`SYNTHETIC_DEMO` | `USER_REPORT` | `ADMIN_ADDED` | `ADMIN_REVIEW`), `notes`, `is_demo`

### `notifications`
- `id` (PK), `user_id` (FK → `users.id` ON DELETE CASCADE, indexed)
- `title`, `message`, `severity` (`INFO` | `WARNING` | `HIGH`), `related_type`, `related_id`, `is_read` (indexed), `created_at` (indexed)

### `audit_logs`
- `id` (PK), `actor_user_id` (FK → `users.id`, nullable), `actor_email`, `actor_role`
- `action` (indexed), `target_type`, `target_id`, `details` (JSON — sanitized, secrets redacted), `ip_address`, `created_at` (indexed)

### `model_versions`
- `id` (PK), `model_name`, `version` (UNIQUE), `algorithm`, `metrics` (JSON), `calibration_notes`, `dataset_summary`, `training_sample_count`, `is_active` (indexed), `trained_at`

### Preserved Supporting Tables
- `upi_identifiers`, `scam_messages`, `alerts`, `device_profiles`, `fraud_relationships`

---

## 3. Idempotent Schema Migration

`backend/app/database/migrations.py` runs on application startup and safely adds new columns to pre-existing SQLite or PostgreSQL databases via SQLAlchemy `inspect()` + `ALTER TABLE`, tagging historical `UPI-SIM-%` / `*.demo` rows with `is_demo = true` so live user metrics stay isolated from seeded demonstration data.
