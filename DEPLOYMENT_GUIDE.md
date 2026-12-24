# UPI SHIELD — Deployment Guide

UPI SHIELD preserves its existing **Vercel SPA deployment** for the frontend (`vercel.json` and `frontend/vercel.json`) while deploying the Python **FastAPI backend** separately (Render, Railway, Fly.io, Cloud Run, or Docker).

---

## 1. Deploy the Backend (FastAPI + PostgreSQL)

### Option A: Docker Compose (Self-Hosted / VPS)
1. Copy `.env.example` to `.env` and populate:
   - `APP_ENV=production`
   - `SECRET_KEY` (generate via `python -c "import secrets; print(secrets.token_urlsafe(48))"`)
   - `DATABASE_URL` (PostgreSQL recommended)
   - `CORS_ORIGINS=https://your-vercel-app.vercel.app`
   - `COOKIE_SECURE=true`
   - Optional: `GEMINI_API_KEY` or `OPENAI_API_KEY`
2. Build & start:
   ```bash
   docker-compose up --build -d
   ```
3. Verify health:
   ```bash
   curl https://your-backend-host/api/health
   ```

### Option B: Render / Railway / Fly.io
- **Build Command:** `pip install -r backend/requirements.txt && python -m app.ml.train_models` (run inside `backend/` root)
- **Start Command:** `uvicorn app.main:app --host 0.0.0.0 --port $PORT`
- **Root Directory:** `backend`
- **Required Env Vars:**
  - `APP_ENV=production`
  - `SECRET_KEY=<>=32 random chars>`
  - `DATABASE_URL=<postgres connection string>`
  - `CORS_ORIGINS=https://<your-vercel-domain>.vercel.app`
  - `COOKIE_SECURE=true`
  - `EXPOSE_DEV_RESET_TOKEN=false`
  - `RATE_LIMIT_ENABLED=true`
- **Optional Env Vars:**
  - `GEMINI_API_KEY` + `GEMINI_MODEL=gemini-2.5-flash` (or `OPENAI_API_KEY` + `OPENAI_MODEL=gpt-4o-mini`)
  - `MONGODB_ENABLED=true` + `MONGODB_URL=<atlas uri>`

> **Note:** Never commit `.env` files, API keys, or SQLite DB files to git. Both are excluded via `.gitignore`.

---

## 2. Maintain & Deploy Frontend on Vercel

Existing Vercel config (`vercel.json`) builds `frontend/` into `frontend/dist` with SPA rewrites:
```json
{
  "buildCommand": "cd frontend && npm install && npm run build",
  "outputDirectory": "frontend/dist",
  "framework": "vite",
  "rewrites": [{ "source": "/(.*)", "destination": "/index.html" }]
}
```

### Vercel Environment Variable
In **Vercel Project Settings → Environment Variables**, configure:
- `VITE_API_URL` = `https://<your-backend-host>/api`

*(Never add `GEMINI_API_KEY`, `OPENAI_API_KEY`, `SECRET_KEY`, or `DATABASE_URL` to Vercel frontend env vars!)*

---

## 3. Post-Deployment Verification Checklist

1. `GET /api/health` returns `{"status": "healthy", ...}` without leaking DB credentials.
2. Open Vercel URL → Overview loads real database counts (zero browser console CORS errors).
3. Register a new account → verify role is `user` and cannot open `/admin`.
4. Sign in as admin → verify `/api/admin/health` reports DB connected, ML artifacts ready, and expected LLM/fallback status.
5. Submit a test scan in Message, URL, QR, and Screenshot analyzers.
6. Confirm Analytics CSV and PDF downloads work.
