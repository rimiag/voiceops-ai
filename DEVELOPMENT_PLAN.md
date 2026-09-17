# VoiceOps AI — Complete Development Plan

> Goal: turn the current scaffold into a working, deployable AI voice receptionist SaaS.
> Phases are ordered by dependency — complete each phase's "Exit criteria" before moving on.
> Estimates assume one developer. Update checkboxes as you go.

## Current State (Summary)

| Area | State |
|---|---|
| Backend (FastAPI) | ~80% written, **cannot start** (6 blockers) |
| Database layer | Models OK; no migrations; enum handling broken throughout |
| Frontend | **0%** — only 4 config files, no app code |
| Tests | None |
| CI/CD | Written but every job fails as-is |
| Docker | Backend image broken; frontend image unbuilt; compose references missing files |
| Terraform | VPC/RDS/Redis/ALB/S3 defined; **no compute** (no ECS tasks/services) |
| AI voice pipeline | **Not implemented** — current flow is a DTMF IVR, not AI |
| Notifications / Calendar sync | Service classes exist, never wired up |

---

## Phase 0 — Environment Setup (half day)

- [ ] Install/verify prerequisites: Docker Desktop, Python 3.11, Node 18+, Git
- [ ] Create Python venv: `python -m venv venv && venv\Scripts\activate` (Windows)
- [ ] `cp .env.example .env` — fill in `SECRET_KEY` (32+ random chars) for local dev
- [ ] Start only infrastructure for now (backend doesn't boot yet):
      `docker compose -f infra/docker/docker-compose.yml up -d postgres redis`

**Exit criteria:** `docker ps` shows healthy postgres + redis.

---

## Phase 1 — Make the Backend Boot (1 day) 🔴 CRITICAL

These 6 bugs prevent startup. Fix in order:

- [ ] **1.1 Wrong import** — `backend/app/core/security.py:11`
      `HTTPAuthCredentials` → `HTTPAuthorizationCredentials` (correct FastAPI class name)
- [ ] **1.2 Engine crash in dev** — `backend/app/core/database.py:16-30`
      `NullPool` doesn't accept `pool_size`/`max_overflow`. Either:
      - always use `QueuePool`, or
      - conditionally drop pool args when `poolclass=NullPool`
- [ ] **1.3 SQLAlchemy 2.0 raw SQL** — `backend/app/main.py:141`
      `db.execute("SELECT 1")` → `db.execute(text("SELECT 1"))` (import `text` from sqlalchemy)
- [ ] **1.4 Double API prefix** — all routes currently mount at `/api/v1/api/v1/...`
      Remove `prefix="/api/v1"` from `APIRouter()` in `backend/app/api/v1/router.py:20`
      (keep `prefix=settings.API_V1_STR` in `main.py:173`)
- [ ] **1.5 OpenAI SDK version mismatch** — `backend/app/services/ai/agent.py` uses the removed 0.x API
      Rewrite for openai 1.x:
      ```python
      from openai import OpenAI
      client = OpenAI(api_key=settings.OPENAI_API_KEY)  # in __init__, not global
      resp = client.chat.completions.create(model=..., messages=[...], ...)
      resp.choices[0].message.content
      ```
      Apply to all 4 call sites in agent.py (`process_user_input`, `detect_intent`,
      `extract_appointment_info`, `get_conversation_summary`)
- [ ] **1.6 Missing email-validator** — `backend/requirements.txt:77`
      Remove `pydantic-email-validator` (wrong package), add `email-validator==2.1.0`
      (`EmailStr` in schemas fails at import without it)

While in requirements.txt, also clean up:
- [ ] Remove duplicate `httpx==0.25.1` (lines 25 and 67)
- [ ] Replace `celery-beat==2.5.0` with `celery[beat]==5.3.4` (celery-beat is not the right package)
- [ ] Replace `dateutils==0.6.12` with `python-dateutil==2.8.2`
- [ ] Pin `bcrypt<4.1` (passlib 1.7.4 breaks with bcrypt ≥ 4.1)

- [ ] **1.7 Verify boot:** `uvicorn app.main:app --reload --port 8000` from `backend/`
      → http://localhost:8000/docs loads, `/health` returns 200

**Exit criteria:** App boots, `/docs` renders, `/health` and `/health/db` return 200,
`POST /api/v1/auth/register` + `/login` work end-to-end via Swagger.

---

## Phase 2 — Fix Enum Handling + Data Layer (1–2 days) 🔴 CRITICAL

### 2.1 SQLAlchemy Enum name-vs-value mismatch (pervasive)

Models store enum **names** (`"STAFF"`, `"CONFIRMED"`, `"ACTIVE"`) but code compares/persists
**values** (`"staff"`, `"confirmed"`, `"active"`). Consequences: user creation crashes with
`LookupError`, tenant checks 404 for everyone, status filters return empty, dashboard counts = 0.

- [ ] In `backend/app/models/__init__.py`, make every `SQLEnum(...)` store values:
      ```python
      def enum_values(enum_cls):
          return [member.value for member in enum_cls]

      status = Column(SQLEnum(TenantStatus, values_callable=enum_values), ...)
      ```
      Apply to: Tenant.status, User.role, Appointment.status, Appointment.confirmation_channel,
      Call.status, CalendarIntegration.provider, NotificationLog.channel
- [ ] Update all string comparisons to use enum members (safer than relying on values):
  - [ ] `security.py:182` — `Tenant.status == "active"` → `TenantStatus.ACTIVE`
  - [ ] `appointments.py:37`, `calls.py:31` — status filters (parse string → enum member)
  - [ ] `analytics.py:147-148` — dashboard `"confirmed"`/`"pending"` comparisons
  - [ ] `calendar.py:44,56` — provider lookups/inserts → `CalendarProvider(integration_data.provider)`
  - [ ] `QUICKSTART.md` seed script — `status='active'` → `TenantStatus.TRIAL`, `role='tenant_admin'` → `UserRole.TENANT_ADMIN`
- [ ] Add schema-level validation so bad values are rejected at the API edge:
      `role: Literal["staff", "tenant_admin", "super_admin", "agent"]` etc. in `schemas/__init__.py`

### 2.2 Migrations (decide the strategy)

Currently `init_db()` uses `create_all`, but README/QUICKSTART/CI all call Alembic commands that
don't exist (no `alembic.ini`, no `env.py`, no `migrations/`).

- [ ] `cd backend && alembic init migrations`
- [ ] Wire `migrations/env.py` to `app.models.Base.metadata` and `app.core.config.settings.DATABASE_URL`
- [ ] Generate initial migration: `alembic revision --autogenerate -m "initial schema"`
- [ ] Change `main.py` lifespan: run `alembic upgrade head` (or keep `create_all` for dev only,
      never both in prod). Recommend: `create_all` only when `ENVIRONMENT=development`
- [ ] Add `alembic.ini` path note to README

### 2.3 Package hygiene

- [ ] Add missing `__init__.py` files: `app/`, `app/core/`, `app/api/`, `app/api/v1/`,
      `app/api/v1/endpoints/`, `app/services/`, `app/services/telephony/`, `app/services/ai/`
- [ ] Remove dead code: `appointments.py:68-70` (end_time computed twice)
- [ ] Count check: manifest says 11 models; there are 10. Add what's missing later (Phase 7) or fix the doc

**Exit criteria:** Register → login → create user (as admin) → create/list appointments →
business hours CRUD all work via Swagger with correct enum behavior. `alembic upgrade head`
recreates schema from scratch on a fresh database.

---

## Phase 3 — Security Fixes (1 day) 🔴 CRITICAL

- [ ] **3.1 Unauthenticated outbound calls (toll-fraud risk)** — `telephony.py:252` `/make-call`
      has no auth. Add `current_user: User = Depends(require_role(UserRole.TENANT_ADMIN, UserRole.SUPER_ADMIN))`
      and validate `tenant_id` matches the caller's tenant
- [ ] **3.2 Twilio signature bypass** — `telephony.py:111` broad `except Exception` swallows the
      403 from line 53 and returns 200 TwiML. Re-raise `HTTPException` before the catch:
      `except HTTPException: raise` (and/or validate signature *before* the try block)
- [ ] **3.3 Refresh-token accepted as access token** — `get_current_user` (security.py:107)
      ignores `payload["type"]`. Reject `type == "refresh"` for API access
- [ ] **3.4 No default-secret guard** — refuse to start in production with default
      `SECRET_KEY`/`DEBUG=true` (raise in `get_settings()` when `ENVIRONMENT=production`)
- [ ] **3.5 TrustedHostMiddleware breaks API subdomain** — `main.py:75` hardcodes
      `voiceops.com`. Make allowed hosts a config setting (`ALLOWED_HOSTS` env var)
- [ ] **3.6 Per-request DB write** — `security.py:158` commits `last_activity_at` on *every*
      authenticated request. Throttle: only update if > 5 min since last value
- [ ] **3.7 Logout is a no-op** — either implement a Redis token denylist (jti claim +
      middleware check) or document clearly that JWTs are valid until expiry
- [ ] **3.8 Rate limiting** — add `slowapi` (or nginx-level) 100 req/min per IP to auth
      endpoints; README currently claims this exists
- [ ] **3.9 OAuth tokens stored plaintext** — `CalendarIntegration.access_token/refresh_token`.
      Encrypt with `cryptography.fernet` using a key from settings (at minimum, mark as TODO-visible)
- [ ] **3.10 User enumeration** — register/login return distinct "email already registered" /
      "invalid credentials" messages; acceptable for MVP, note for later

**Exit criteria:** `/make-call` returns 401 without a token; forged Twilio webhook → 403;
refresh token can't be used as an access token; app refuses to boot in prod with defaults.

---

## Phase 4 — Tests + Green CI (2–3 days)

### 4.1 Backend test suite (missing entirely — CI runs `pytest tests/`)

- [ ] `backend/tests/conftest.py`: test DB (SQLite in-memory or the CI Postgres),
      `TestClient` fixture, auth-header fixture, tenant/user factories
- [ ] Priority tests (highest value first):
  - [ ] `test_auth.py` — register, login, refresh, /me, wrong password, inactive user
  - [ ] `test_appointments.py` — CRUD, double-booking → 409, cancel/reschedule rules
  - [ ] `test_enum_handling.py` — proves Phase 2 (create user with each role, filter by status)
  - [ ] `test_telephony.py` — webhook with valid/invalid signature, status callback updates call
  - [ ] `test_users.py` — role-gated access (staff can't list users, admin can)
- [ ] Add `pytest.ini`/`pyproject.toml` config; target ≥60% coverage on `app/api` + `app/core`

### 4.2 Frontend placeholder (CI jobs need *something*)

Decision point: real frontend lands in Phase 6. For now, either
- [ ] **Option A (recommended):** create minimal `frontend/` skeleton — `pages/index.tsx`,
      `tsconfig.json`, `.eslintrc.json`, `jest.config.js`, one smoke test, `styles/globals.css`
      → lint/test/build jobs go green, real UI comes later
- [ ] **Option B:** comment out `lint-frontend`/`test-frontend`/`build-frontend` jobs until Phase 6

- [ ] Generate lockfile: `cd frontend && npm install` (commits `package-lock.json`, required by `npm ci`)

### 4.3 CI fixes — `.github/workflows/ci-cd.yml`

- [ ] `test-backend`: replace `alembic upgrade head` with working migration path (after 2.2)
      or drop it (tests create schema via fixtures)
- [ ] `build-frontend` job: `context: ./frontend` with no Dockerfile there → either move
      Dockerfile to `frontend/Dockerfile` or set `file: ./infra/docker/Dockerfile.frontend`
      with `context: .` (matches compose)
- [ ] Replace deprecated `actions/create-release@v1` with `softprops/action-gh-release` or `gh` CLI
- [ ] Delete or `continue-on-error` the `deploy-*` echo stubs and `notify` job (no SLACK_WEBHOOK secret yet)
- [ ] Bump action versions: `checkout@v4`, `setup-python@v5`, `setup-node@v4`, `build-push-action@v6`
- [ ] pip-audit will flag old pins (aiohttp 3.9.1, cryptography 41.0.7…) — bump or `--ignore-vuln` with tickets
- [ ] Add a real lint config so `black --check`/`flake8`/`isort`/`mypy` pass (or fix code to pass)
- [ ] Optional: pre-commit hooks locally (`pre-commit` with black/isort/flake8)

**Exit criteria:** Push to a branch → all remaining CI jobs green.

---

## Phase 5 — Docker / Local Infra Repair (1 day)

- [ ] **5.1 Dockerfile.backend** (two bugs):
  - CMD `main:app` → `app.main:app` (code is at `/app/app/main.py`)
  - `pip install --user` → `/root/.local`, but container switches to user `voiceops` who
    can't read `/root`. Fix: install without `--user` in builder, copy `site-packages` into
    `/usr/local` in runtime (standard multi-stage pattern)
- [ ] **5.2 Dockerfile.frontend**:
  - `npm ci` requires `package-lock.json` (from 4.2)
  - `COPY --from=builder /app/public ./public` fails — no `public/` dir; create one or guard
  - Decide canonical location/context; make CI and compose agree
- [ ] **5.3 docker-compose.yml**:
  - `celery_worker`/`celery_beat` run `app.tasks.celery_app` which doesn't exist →
    create `backend/app/tasks/__init__.py` + `celery_app.py` (Phase 7.5) or comment out services
  - `prometheus.yml` referenced but missing → add minimal scrape config or remove service
  - Remove `version: '3.9'` key (obsolete warning)
  - Frontend service: comment out until Phase 6 (it fails to build today)
- [ ] **5.4 Add** `infra/docker/.dockerignore` (claimed in manifest, never created)
- [ ] **5.5 Root `.gitignore`**: `lib/` rule (line 15) will ignore `frontend/lib/` — scope it or remove
- [ ] **5.6 Verify:** fresh clone → `docker compose -f infra/docker/docker-compose.yml up -d --build`
      → backend healthy, `/health/db` 200, celery worker starts (if kept)

**Exit criteria:** One-command local bring-up from a clean checkout.

---

## Phase 6 — Frontend MVP (5–8 days)

Everything below is missing. Stack is already decided: Next.js 14 (pages router), TS, Tailwind,
Zustand, React Hook Form, Recharts, Axios.

- [ ] **6.1 Scaffold**: `pages/_app.tsx`, `_document.tsx`, `pages/index.tsx` (redirect to /login
      or /dashboard), `styles/globals.css`, `next-env.d.ts`, `tsconfig.json`, `.eslintrc.json`,
      `jest.config.js` + setup, `public/` (favicon/logo)
- [ ] **6.2 Core lib**: `lib/api.ts` (Axios instance, base URL from `NEXT_PUBLIC_API_URL`,
      Bearer interceptor, 401 → refresh-token flow → redirect to login), `lib/auth.ts`
- [ ] **6.3 State**: Zustand `store/authStore.ts` (user, tokens, login/logout actions,
      persist access token in memory + refresh in httpOnly cookie or localStorage — pick one, document it)
- [ ] **6.4 Shared components**: `components/layout/DashboardLayout.tsx` (sidebar + topbar),
      `components/ui/` (Button, Card, Table, Modal, Input, Badge, Spinner), error/empty states
- [ ] **6.5 Pages** (match backend routes):
  - [ ] `/login` — React Hook Form + auth store
  - [ ] `/register` — creates tenant + admin user
  - [ ] `/dashboard` — stat tiles (calls today, appointments, booking rate) via `GET /analytics/dashboard`
  - [ ] `/dashboard/appointments` — table + filters + create/reschedule/cancel modals
  - [ ] `/dashboard/calls` — list + detail drawer (transcript, recording link, sentiment)
  - [ ] `/dashboard/analytics` — Recharts: call volume, booking rate, peak hours (`/analytics/calls`, `/analytics/appointments`)
  - [ ] `/dashboard/settings/business-hours` — 7-day editor
  - [ ] `/dashboard/settings/team` — user list + invite (admin only)
  - [ ] `/dashboard/settings/tenant` — name, timezone, AI prompt, feature flags
  - [ ] `/dashboard/settings/calendar` — integration list (sync/availability are stubs until Phase 7)
- [ ] **6.6 Auth guard**: `hooks/useAuth.ts` — redirect to /login when unauthenticated; role-based nav
- [ ] **6.7 Polish**: dark mode (next-themes is already a dependency), loading skeletons,
      responsive layout
- [ ] **6.8 Update `tailwind.config.js` content globs if you use `hooks/`/`lib/` dirs with components**

**Exit criteria:** Register → login → see real data from local backend in every dashboard page.

---

## Phase 7 — Core Product: Real AI Voice + Automations (2–3 weeks) 🔴 THE ACTUAL PRODUCT

The config keys for Deepgram/ElevenLabs exist but nothing uses them. Today's "AI receptionist"
is a press-1/press-2 IVR, and `AIAgent` is instantiated but never invoked.

### 7.1 Voice pipeline (pick one)
- [ ] **Option A — OpenAI Realtime API** (recommended, simplest): Twilio `<Connect><Stream>` →
      your WebSocket bridge → OpenAI Realtime (speech in/speech out, function calling for booking).
      One integration instead of three.
- [ ] **Option B — Classic stack**: Twilio Media Streams → Deepgram STT (key exists in config) →
      `AIAgent.process_user_input` → ElevenLabs TTS → stream audio back to Twilio.
- [ ] Either way: keep `AIAgent` as the brain; add function/tool interface:
      `check_availability(date_range)`, `book_appointment(info)`, `escalate(reason)`
- [ ] Replace DTMF gather flow in `telephony.py` with the stream flow (keep `/voice` as entry)
- [ ] Config: `TWILIO_VOICE_URL` must be absolute in webhooks — validate at startup

### 7.2 Availability engine (nothing checks real availability today)
- [ ] `services/scheduling.py`: business hours (per-tenant, day-of-week, breaks) + timezone +
      existing appointments (both directions of overlap — current check in appointments.py
      only detects one) → free slots generator
- [ ] Use it from: appointments create endpoint, AI agent booking tool, calendar availability
      endpoint (currently returns hardcoded fake slots — `calendar.py:158-165`)

### 7.3 Notifications (service exists, never called)
- [ ] Call `NotificationService.send_appointment_confirmation` after appointment create
      (channel prefs per tenant; use `NotificationLog` model to record attempts)
- [ ] Celery beat task: send reminders N hours before (`send_appointment_reminder` exists)
- [ ] Instantiation: build a factory in `services/notifications` reading from settings
      (note: it defines its own `NotificationChannel` enum — unify with `models` one)

### 7.4 Calendar integrations (endpoints are TODO stubs)
- [ ] Google OAuth 2.0 flow (`/calendar/integrations/google/authorize` + callback), token storage (encrypted per 3.9), refresh handling
- [ ] Implement `sync_calendar` (pull events → block time) and availability check
      (Google Calendar API client deps are already in requirements.txt)
- [ ] Outlook: defer or drop (config flags exist; mark disabled by default)

### 7.5 Celery (referenced by compose, never created)
- [ ] `backend/app/tasks/celery_app.py` (broker from `CELERY_BROKER_URL`)
- [ ] Tasks: `send_reminders`, `process_recording` (upload to S3 + transcribe),
      `summarize_call` (AIAgent.get_conversation_summary → CallTranscript.ai_summary),
      `sync_calendars` (periodic)
- [ ] Beat schedule config; re-enable compose services from 5.3

### 7.6 Call recording + transcripts
- [ ] Recording URL → S3 upload task (bucket exists in Terraform; boto3 already a dep)
- [ ] Wire `/telephony/transcription` callback properly; store `CallTranscript`
- [ ] Sentiment: basic OpenAI-based scoring task → `Call.sentiment_score/label`

### 7.7 Live agent takeover
- [ ] Twilio `<Dial>` to a real agent number per tenant (current code dials the tenant's own
      Twilio number — [telephony.py:156](infra/..) is a loop); add per-tenant `escalation_phone_number` column

**Exit criteria:** A real phone call to the Twilio number → natural conversation → appointment
booked with a real free slot → confirmation email/SMS received → call appears in dashboard with
transcript and summary.

---

## Phase 8 — Production Infrastructure (3–5 days)

Terraform creates VPC/RDS/Redis/ALB/S3 but **no compute** — containers can't run anywhere.

- [ ] **8.1 ECR repositories** (backend, frontend)
- [ ] **8.2 ECS Fargate**: task definitions (backend, frontend, celery-worker, celery-beat),
      execution + task IAM roles (S3 access for recordings, Secrets Manager read), services
      with ALB target groups (backend :8000 `/health`; frontend :3000), security groups
- [ ] **8.3 ALB HTTPS**: ACM cert, 443 listener + HTTP→HTTPS redirect (SG already opens 443;
      only an :80 listener exists today)
- [ ] **8.4 Secrets**: AWS Secrets Manager for DB password + all API keys; ECS task reads at
      launch. Never put secrets in task definitions
- [ ] **8.5 Redis**: add AUTH token / in-transit TLS to the app's REDIS_URL (transit encryption
      is enabled in Terraform — app URL must use `rediss://`)
- [ ] **8.6 Files claimed but missing**: `terraform.tfvars` (template, no secrets),
      `infra/terraform/.gitignore`, `infra/k8s/` manifests (or delete k8s from README/manifest
      if you're ECS-only — pick one story)
- [ ] **8.7 Observability**:
  - Sentry init in `main.py` (`SENTRY_DSN` — dep exists, never imported)
  - `/metrics` endpoint via `prometheus-client` (dep exists, never used); scrape config for Prometheus
  - CloudWatch alarms: 5xx rate, ALB latency, RDS CPU/conns, ECS task count
- [ ] **8.8 Autoscaling**: ECS service scaling on CPU + ALB request count
- [ ] **8.9 Deploy pipeline**: replace `echo` stubs in ci-cd.yml with real ECS deploy
      (`aws ecs update-service` or `aws-actions/amazon-ecs-render-task-definition` + `deploy-action`)
- [ ] **8.10 DB**: snapshots retention check, restore drill documented, `max_connections=1000`
      in the parameter group is likely too high for db.t3.medium — size it to instance class

**Exit criteria:** Push to main → images built → ECS services updated → https://domain/health 200.

---

## Phase 9 — Documentation Truth Pass + Launch Prep (1–2 days)

- [ ] Rewrite `FILE_MANIFEST.md` and `PROJECT_SUMMARY.md` to match reality (they currently mark
      missing files as ✅ complete — e.g., k8s manifests, tests, frontend components, lockfile)
- [ ] README fixes: routes (post-1.4), remove claims not yet true (rate limiting, CSRF, GDPR/HIPAA),
      remove k8s section if ECS-only, fix `npm ci` prerequisites
- [ ] QUICKSTART: fix seed script (enum members), remove alembic steps until 2.2 done, verify every command
- [ ] `docs/API_REFERENCE.md`: regenerate from OpenAPI (`/openapi.json`) so it matches reality
- [ ] Add: LICENSE file (README says "Proprietary" but no license exists), CHANGELOG.md,
      CONTRIBUTING.md (or delete the Contributing section)
- [ ] Security pass before launch: dependency audit clean, pen-test the auth + webhook surface,
      verify no PII in logs (agent.py logs user messages at INFO — review)
- [ ] Load test booking flow (the availability check is a table scan — add index-aware query, verify under load)

---

## Dependency Order & Suggested Timeline

```
Phase 0 ─► Phase 1 ─► Phase 2 ─► Phase 3 ─► Phase 4 ─► Phase 5 ─► Phase 6 ─► Phase 7 ─► Phase 8 ─► Phase 9
 env      boot       data       security    tests/CI    docker      frontend    product     infra      docs
 0.5d     1d         1-2d       1d          2-3d        1d          5-8d        2-3w        3-5d       1-2d
```

- Phases 1–3 are strictly sequential (each builds on the last).
- Phase 6 (frontend) can run in parallel with Phase 7 (voice backend) if two people are available.
- Total: **~6–8 weeks** solo, **~4–5 weeks** with two devs.

## Quick Reference — Known Bugs (fix location index)

| # | Bug | Location |
|---|---|---|
| 1 | `HTTPAuthCredentials` wrong import | `backend/app/core/security.py:11` |
| 2 | NullPool + pool_size TypeError | `backend/app/core/database.py:16-30` |
| 3 | Raw string SQL (SA 2.0) | `backend/app/main.py:141` |
| 4 | Double `/api/v1` prefix | `backend/app/api/v1/router.py:20` + `main.py:173` |
| 5 | OpenAI 0.x API vs 1.x pin | `backend/app/services/ai/agent.py` |
| 6 | `pydantic-email-validator` wrong pkg | `backend/requirements.txt:77` |
| 7 | Enum name/value mismatch (systemic) | models + security + endpoints (Phase 2 list) |
| 8 | Unauthenticated `/make-call` | `backend/app/api/v1/endpoints/telephony.py:252` |
| 9 | Twilio 403 swallowed → 200 | `backend/app/api/v1/endpoints/telephony.py:111` |
| 10 | Docker CMD `main:app` + /root perms | `infra/docker/Dockerfile.backend:35-52` |
| 11 | Celery task module missing | compose refs `app.tasks.celery_app` |
| 12 | Frontend image has no Dockerfile at CI/compose path | `ci-cd.yml` build-frontend, compose `frontend` |
| 13 | `prometheus.yml` missing | `infra/docker/docker-compose.yml:122` |
| 14 | `.gitignore lib/` eats `frontend/lib/` | `.gitignore:15` |
