# PoshanSetu

**A privacy-by-design maternal, newborn, and child nutrition governance & clinical decision-support platform designed for ICDS / Poshan Tracker / RCH-UWIN interoperability.**

PoshanSetu bridges frontline Anganwadi/ASHA workflows with sector supervision, PHC Medical Officer triage, CDPO block administration, and district oversight—without compromising citizen privacy under the Digital Personal Data Protection (DPDP) framework.

---

## Why PoshanSetu?

| Real-World Bottleneck | How PoshanSetu Solves It |
| --- | --- |
| **Dirty anthropometry & scale drift corrupt child risk classification** | Validates every reading through a hard Quality Guardian gate (`FLAGGED_BIV`, `< 6m` MUAC ban, unit typo rejection, copy-paste/shrinkage detection, nightly digit-heaping & scale-drift scoring) before clinical routing. |
| **Delayed SAM/NRC intervention & manual paper triage** | Runs a deterministic 2023 MWCD–MoHFW clinical rule engine with an Express Lane (2h PHC MO SLA), weight-tiered 75% RUTF Appetite Test, and automated SLA escalation (`ASHA -> Supervisor -> CDPO`). |
| **Missed early warning & post-discharge relapse** | Surfaces pre-SAM growth faltering (`EW-1/2/3`), Day-1 newborn LBW/VLBW watchlists, High-Risk ANC gates, and locked 60-day post-NRC follow-up schedules (Days 15, 30, 45, 60). |
| **Unclear worker prioritization in large AWC queues** | Combines clinical priority with CPU-only LightGBM + SHAP dropout/priority explanations inside a unified **"Do Now — Action Checklist"**. |
| **Ghost ration distribution & unverified consents** | Enforces anti-ghost handovers (sequential phone/presence gates, child/batch QR signatures, in-app Beneficiary OTP, ASHA co-sign) and immutable audit trails. |
| **PII leakage across analytical & district views** | Splits identity and clinical storage across dual PostgreSQL schemas (`pii_vault` and `clinical_core`), enforced by `FORCE ROW LEVEL SECURITY`, non-superuser DB runtime roles, and `< 5` small-cell aggregate suppression for DPOs. |

---

## Core Engineering Invariants (5 Golden Rules)

All backend modules are statically audited in [`backend/tests/dev_b/test_dev_b_spec_audit.py`](backend/tests/dev_b/test_dev_b_spec_audit.py) against five non-negotiable invariants:

1. **Zero `pii_vault` Access in Clinical/Quality Modules:** Clinical triage, growth math, ML ranking, and analytics never import or query encrypted PII vault models (`pii_vault.*`).
2. **Pure Math First, Database Second:** WHO 2006 LMS Z-score calculations, quality validation, and clinical triage execute as pure deterministic functions with `±0.01 SD` LMS parity before any database persistence.
3. **Centralized Deterministic Clock:** Every timestamp, expiry, age calculation, and SLA deadline uses `app.shared.clock.get_now()` (never raw `datetime.now()` or `date.today()`), enabling reproducible Time-Warp testing.
4. **Never Silently Auto-Correct Dirty Data:** Implausible measurements (`ERR_UNIT_GRAMS`, BIV outliers, extreme weights) are explicitly flagged (`FLAGGED_BIV`) or rejected (`HTTP 422`)—never silently clamped or coerced into normal records.
5. **CPU-Only & Deterministic Execution:** Tier 2 ML training and SHAP explanation run strictly on CPU (`LightGBM` + `SHAP` + fixed seeds) with zero GPU dependencies.

---

## System Architecture & Data Flow

```text
+--------------------------------------------------------------------------------------+
|                              INGESTION & FRONTLINE LAYER                             |
|  Poshan Tracker CSV/JSON  |  RCH-UWIN FHIR R4  |  Register Bulk  |  Offline PWA Sync |
+------------------------------------------+-------------------------------------------+
                                           |
                                           v  SHA-256 Event Idempotency + Sync-Skew Norm
+--------------------------------------------------------------------------------------+
|                          QUALITY GUARDIAN (HARD CLINICAL GATE)                       |
|  WHO 2006 LMS Tail Guards  |  BIV Flags 4/5/6  |  <6m MUAC Ban  |  Digit Heaping     |
|  Copy-Paste & Shrinkage    |  Nightly Scale-Drift Detector (0-100 AWC Score)         |
+------------------------------------------+-------------------------------------------+
                                           | (Only VALID rows enter Tier 1)
                                           v
+--------------------------------------------------------------------------------------+
|                         TIER 1 DETERMINISTIC CLINICAL ENGINE                         |
|  2023 MWCD-MoHFW Rules (SAM/MAM/SUW/Stunting)  |  EW-1/2/3 Early Warning             |
|  High-Risk ANC Physiological & FRU Gates       |  Day-1 Newborn & LBW Watchlists     |
+------------------------------------------+-------------------------------------------+
                                           |
                                           v
+--------------------------------------------------------------------------------------+
|                         CASE FSM, CARE ROUTING & VERIFICATION                        |
|  Express Lane (2h MO SLA)  |  NRC Admission & 60d Post-Discharge  |  CMAM Follow-up  |
|  Splink Duplicate Triage   |  Anti-Ghost Ration & DPDP Consent    |  SLA Watchdog    |
+------------------------------------------+-------------------------------------------+
                                           |
                                           v
+--------------------------------------------------------------------------------------+
|                     TIER 2 EXPLAINABLE RANKER & GOVERNANCE APIS                      |
|  LightGBM + SHAP Priority/Dropout Risk  |  Unified "Do Now" Checklist                |
|  Dual-Schema PostgreSQL (pii_vault + clinical_core) with FORCE ROW LEVEL SECURITY    |
+--------------------------------------------------------------------------------------+
```

### Dual-Schema PostgreSQL Isolation & Runtime Security

- **Schema Split:** `pii_vault` stores encrypted caregiver/child identifiers (`Fernet` / AES + salted HMAC lookup keys), nominee records, and consent grants; `clinical_core` stores measurements, evaluations, cases, handovers, stock, and quality analytics keyed strictly by opaque `pseudonym_id` (`PS-...`).
- **Row-Level Security (`FORCE ROW LEVEL SECURITY`):** Tenant geography (`awc_id`, `village_lgd_code`, `sector_id`, `phc_id`, `block_id`, `district_id`, `beneficiary_id`) is enforced both in Python query filters and PostgreSQL session RLS policies.
- **Least-Privilege Runtime Role:** In Docker, migrations and idempotent seeding run using admin credentials (`DATABASE_URL`), after which `backend/start.sh` provisions a restricted `poshansetu_app` PostgreSQL role (`NOSUPERUSER NOBYPASSRLS`) and launches `uvicorn` under `APP_DATABASE_URL` so RLS cannot be bypassed at runtime.

### Tech Stack

| Layer | Technology |
| --- | --- |
| **Frontend PWA** | React 18 (`^18.3.1`), TypeScript (`^5.6.3`), Vite (`^6.0.3`), Tailwind CSS (`^3.4.17`), `react-router-dom`, `i18next`, `vite-plugin-pwa`, `localforage` (IndexedDB offline outbox), `html5-qrcode`, `jspdf` |
| **Reverse Proxy** | Nginx (`1.27-alpine`) serving the SPA and proxying `/api/` and `/health` to FastAPI |
| **Backend API** | Python 3.13, FastAPI (`0.165.0`), Pydantic v2, Uvicorn |
| **ORM & Migrations** | SQLAlchemy Async (`2.1.9`, `asyncpg`), Alembic (`1.20.1`, `psycopg`) |
| **Database & Queue** | PostgreSQL 16 (dual-schema + `FORCE ROW LEVEL SECURITY`), Redis 7, Celery (`5.7.0`) |
| **Analytics & ML** | LightGBM (`4.7.0`), SHAP (`0.54.1`), Splink (`5.0.0`) + DuckDB (`2.0.1`), Polars, Pandas, SciPy, `fhir.resources` (`8.3.0`) |
| **Voice & Localization** | Bhashini ASR proxy (`mr` / `hi` / `gon` / `en`) + Trilingual UI (`EN`, `हिं`, `मर`) |

---

## 7 Operational Roles & Multi-Tenant Geographic Scope

| Role | Code | Assigned Scope | Primary Portal Workflows | Privacy / Governance Boundary |
| --- | --- | --- | --- | --- |
| **Anganwadi Worker** | `AWW` | Single `awc_id` | Registration requests, Daily Track (attendance/meals with read-only `Yes` lock), Growth measurement, Home visits, Do Now checklist, Ration handover, Consent | Sees assigned AWC beneficiaries only (`WHERE awc_id = principal.awc_id`). |
| **ASHA Worker** | `ASHA` | `village_lgd_code` / `awc_id` | Home visits, QR scan + manual pseudonym lookup, VHSND mobilization tracking, Referral escort & RCH-UWIN silent drop-offs, Ration ASHA co-sign | Sees assigned village/AWC records only; critical FRU alerts dispatch zero-PII `PS-...` alerts. |
| **Supervisor** | `SUPERVISOR` | `sector_id` | Same-day verification queue (`4–12h`), Centre quality & scale-drift inspections, Citizen grievances, Anti-collusion discrepancy checks, Splink duplicate resolution | Sees sector AWCs with names permitted for verification & duplicate merging. |
| **PHC Medical Officer** | `PHC_MO` | `phc_id` | Express Lane triage (`2h` SLA), 75% weight-tiered RUTF Appetite Test, NRC inpatient & CMAM care, Implausible-guarded NRC discharge, High-Risk ANC stabilization/FRU gate | Subject to **DPDP Consent Masking**: unconsented patients render as `REDACTED` (`pseudonym_id` + `DPDP Restricted`). |
| **CDPO** | `CDPO` | `block_id` | Accountability KPIs, Block Governance overview (cases, fraud alerts, grievances, AWCs, staff, PLI incentives, watch actions), Watch list, Per-AWC & Block stock, Splink review, Quiet/Group Mode governance | Pseudonymised zero-PII Splink & oversight views; prohibited from hijacking PHC clinical `acknowledged_at` SLA clocks (`HTTP 403`). |
| **District Programme Officer** | `DPO` | `district_id` | District wasting KPIs vs. NFHS-5 Gadchiroli/Maharashtra/India baselines, Centre quality & scale-drift alerts, Supply forecasts, Random quality audits | Strictly aggregate zero-PII access; small cell counts `< 5` are masked (`<5`) with complementary secondary suppression. |
| **Beneficiary / Family** | `BENEFICIARY` | Linked `household_members` & `account_id` | Household child/mother growth cards, Tiered birth-weight bands, UIP Immunization schedule, My Consents & withdrawal, Grievances, In-App Active OTPs | Strictly scoped to authenticated family's linked `pseudonym_id`s and exact registered phone (`HTTP 403` for other roles on `/beneficiary/active-otp`). |

---

## Key Features & Clinical / Governance Safeguards

- **Data Ingestion & Quality Guardian:**
  - Three-timestamp sync-skew normalization (`measurement_date`, offline capture timestamp, server `ingested_at`).
  - WHO 2006 LMS tail restriction and BIV diagnostic root-cause classification (`SUSPECT_HEIGHT`, `SUSPECT_WEIGHT`, `SUSPECT_DOB_AGE`, `SUSPECT_MULTIPLE` — Flags 4/5/6).
  - Hard `< 6 months` MUAC measurement ban (`MUAC` rejected when age `< 6m`), unit-scale detection (`ERR_UNIT_GRAMS`), and copy-paste / height-shrinkage longitudinal checks.
  - Nightly & live AWC Quality Scores (`0–100`) combining valid rate, `.0`/`.5` terminal digit heaping alerts (`> 40%` on `>= 10` rows), copy-paste rate, and 30d vs. baseline `WHZ` scale-drift detection.

- **Clinical Engine & Continuity:**
  - Deterministic 2023 MWCD–MoHFW classification (`SAM_COMPLICATED`, `SAM_UNCOMPLICATED`, `MAM`, `SUW`, `MUW`, `STUNTED`), weight-tiered 75% RUTF Appetite Test (`15g / 30g / 45g` offered -> `>= 11.25g / 22.5g / 33.75g` pass threshold; hard `0–92g` sachet cap), and 4-level bilateral pedal oedema (`NONE`, `SLIGHT`, `MODERATE`, `SEVERE`).
  - Early-warning `EW-1 / EW-2 / EW-3` (`FALTERING_WEIGHT_2M`, `ACUTE_WHZ_DROP`, `STAGNANT_MAM`) and newborn Day-1 birth-weight risk bands (`< 1.5 kg` VLBW, `< 1.8 kg` SNCU/facility care, `< 2.5 kg` LBW watchlist).
  - High-Risk ANC physiological bounds (`2.0 <= Hb <= 25.0`, valid `systolic/diastolic` BP) and strict clinical transition gates (`UNDER_STABILISATION -> STABILIZED -> CLEARED / FRU_REFERRAL`, blocking `STABILIZED` and `CLEARED` on critical vitals `Hb < 7.0` or `BP >= 160/110`).
  - Implausible NRC discharge weight guard (`ERR_IMPLAUSIBLE_WEIGHT_FOR_AGE`), sequentially tracked 60-day post-discharge follow-ups (Days `15`, `30`, `45`, `60`), interactive WHO Growth Trajectory SVG (visit dots colored by WHZ status + `-2 SD` / `-3 SD` Z-score sparkline), and a dedicated UIP Immunization Schedule page with due dates.
  - Maternal guardrails: pregnant weight bounds (`30.0–150.0 kg`), LMP vs. gestational week consistency (`±1 week` over `4–43 weeks`), and 6-month delivery date window on `PREGNANT -> LACTATING` transition.

- **Explainable ML & Field Guidance:**
  - Non-suppressing Tier 2 LightGBM + SHAP dropout and priority ranker (`backend/app/ml_ranker/`) providing human-readable barrier factors.
  - Unified **"Do Now — Action Checklist"** (`<= 3 Govt Protocol` + `<= 2 AI Priority Tip` items) embedded in AWW Work Queue and ASHA Home Visits.

- **Anti-Ghost Verification & Accessibility:**
  - Sequential delivery/consent gates (`"Does the mother/guardian have a phone?"` for Ration; `"Is the mother or guardian physically present?"` for Consent) with ICDS ration eligibility rules (`< 6m` exclusive breastfeeding and healthy `3–6y` preschool exclusions).
  - PostgreSQL-backed In-App Beneficiary OTP (`GET /api/v1/beneficiary/active-otp`) scoped strictly to linked household members and registered phone, plus offline signature canvas (with child & batch QR anti-ghost proof) and ASHA QR co-sign.
  - Bhashini ASR voice-to-structured clinical triage proxy (`mr`, `hi`, `gon`, `en`) and full-app trilingual UI toggle (`EN <-> हिं <-> मर`).

---

## Quick Start (Docker Compose — Recommended)

### Prerequisites
- [Docker Desktop](https://www.docker.com/products/docker-desktop/) (with Docker Compose v2)
- [Git](https://git-scm.com/)

### 1. Start the Full Stack in One Command

From the repository root:

```bash
docker compose up -d --build
```

Docker automatically starts `postgres:16-alpine`, `redis:7-alpine`, the `backend` FastAPI container (running `alembic upgrade head`, idempotent sandbox seeding, and `poshansetu_app` RLS role setup), and the `frontend` Nginx container (`VITE_USE_MOCKS=false`).

- **Frontend PWA:** http://localhost:3000
- **Backend OpenAPI Docs:** http://localhost:8000/docs
- **Health Check:** http://localhost:8000/health (also proxied at http://localhost:3000/health)

### 2. Common Docker Lifecycle Commands

- **Reset sandbox data fast (keeps database & schema, wipes/re-seeds `SB1`–`SB4`):**
  ```bash
  docker compose exec backend python -m scripts.seed_sandboxes --reset
  ```
- **Pause stack without losing data:**
  ```bash
  docker compose stop
  ```
- **Full clean wipe (removes Postgres volume and rebuilds):**
  ```bash
  docker compose down -v && docker compose up -d --build
  ```

### 3. Local Sandbox Testing Credentials (`SB1`–`SB4`)

`backend/scripts/seed_sandboxes.py` seeds **4 completely isolated tenant sandboxes (`SB1`–`SB4`)**, each with its own District (`DIST-SB{i}`), Block (`BLK-SB{i}`), PHC (`PHC-SB{i}`), Sector (`SEC-SB{i}`), 3 AWCs (`AWC-SB{i}-001`..`003`), stock balances, quality metrics, Doctor queues, and **7 role logins** (`28` primary accounts + per-child household guardian accounts):

| Sandbox | Staff Usernames (`AWW`, `ASHA`, `SUPERVISOR`, `PHC_MO`, `CDPO`, `DPO`) | Primary Family Login | Local Dev MPIN |
| --- | --- | --- | --- |
| **SB1** | `aww1`, `asha1`, `sup1`, `doc1`, `cdpo1`, `dpo1` | `fam1` (`9100001007`) | `1111` |
| **SB2** | `aww2`, `asha2`, `sup2`, `doc2`, `cdpo2`, `dpo2` | `fam2` (`9100002007`) | `2222` |
| **SB3** | `aww3`, `asha3`, `sup3`, `doc3`, `cdpo3`, `dpo3` | `fam3` (`9100003007`) | `3333` |
| **SB4** | `aww4`, `asha4`, `sup4`, `doc4`, `cdpo4`, `dpo4` | `fam4` (`9100004007`) | `4444` |

> **Per-Child Household OTP Tip:** In addition to `fam{i}` (`910000{i}007`, linked to `Aarav`, `Ishaan`, and `Savita`), every other seeded child and mother has a dedicated `BeneficiaryAuthAccount` using their seeded 10-digit guardian phone (for example `9100001102`–`9100001117` in `SB1`, same sandbox MPIN `1111`–`4444`). When testing DPDP Consent or Ration Handover OTP in the Citizen Portal, log in with that specific child's guardian phone and view the live code via **Active OTPs** (`GET /api/v1/beneficiary/active-otp`). Look at Docker Compose stdout from `seed_sandboxes.py` for the full printed credentials table.

*(Local Docker Compose also sets `STAGING_MASTER_OTP=123456` exclusively for local Forgot MPIN verification testing.)*

---

## Local Development & Frontend Mock Mode

### Backend (Python `.venv`)

Ensure PostgreSQL 16 and Redis 7 are running locally (matching `.env` / `.env.example`):

```bash
cd backend
python -m venv .venv
# Linux / macOS: source .venv/bin/activate
# Windows PowerShell: .\.venv\Scripts\Activate.ps1
pip install -r requirements.txt

alembic upgrade head

# Seed the baseline Gadchiroli research cohort OR the 4x7 sandbox tenants
python -m scripts.seed_gadchiroli
# Optional: python -m scripts.seed_sandboxes

uvicorn app.main:app --reload --host 0.0.0.0 --port 8000
```

### Frontend (Live vs. Standalone Mock Mode)

```bash
cd frontend
npm install

# Run against live FastAPI backend (http://localhost:8000):
npm run dev

# OR run standalone frontend Mock Mode without Docker/PostgreSQL:
# Windows PowerShell:
$env:VITE_USE_MOCKS="true"; $env:VITE_API_MODE="mock"; npm run dev
# Linux / macOS:
VITE_USE_MOCKS=true VITE_API_MODE=mock npm run dev
```

---

## Repository Structure

```text
PoshanSetu/
├── backend/
│   ├── alembic/versions/        # Schema migrations 0001_initial_schema -> 0009_otp_challenges
│   ├── app/
│   │   ├── analytics/           # District KPIs, NFHS-5 benchmarks, supply forecast, accountability KPIs
│   │   ├── asha/                # ASHA home visits, referrals, VHSND mobilization, ration co-sign
│   │   ├── auth/                # Staff MPIN auth, DB/Redis OTP store, Forgot MPIN reset
│   │   ├── aww/                 # AWW Daily Track, maternal/adolescent/newborn tracking & validations
│   │   ├── beneficiary/         # Citizen auth, household links, KYC/FRS, grievances, active OTPs
│   │   ├── cases/               # Case FSM, Express Lane inbox, NRC discharge, 60-day post-discharge
│   │   ├── cdpo/                # Block governance summary, watch actions, PLI incentives, AWC/staff admin
│   │   ├── clinical/            # Tier 1 engine, RUTF Appetite Test, High-Risk ANC gates, Do Now checklist
│   │   ├── consent/             # DPDP consent grants, withdrawal & erasure endpoints
│   │   ├── core/                # Config/URL SSL normalization, Celery app, Redis client
│   │   ├── demo/                # Demo Time-Warp & sandbox utilities
│   │   ├── fhir/                # FHIR R4 bundle ingestion/interoperability
│   │   ├── governance/          # Small-cell <5 suppression & SHA-256 audit verification
│   │   ├── handovers/           # Anti-ghost ration handovers, stock deduction & QR verification
│   │   ├── identity/            # Dual-schema PII vault, Splink deduplication & match reasons
│   │   ├── immunizations/       # UIP immunization schedules & due-date tracking
│   │   ├── ingestion/           # Poshan Tracker / register bulk ingestion & 3-timestamp normalization
│   │   ├── media/               # Offline/multipart proof photo storage
│   │   ├── ml_ranker/           # CPU LightGBM + SHAP risk trainer & inference router
│   │   ├── notifications/       # Multi-channel notification dispatch & SLA escalation hooks
│   │   ├── oversight/           # Supervisor/CDPO centre visits, fraud alerts, grievances, tasks
│   │   ├── quality/             # WHO 2006 LMS, BIV flags, Quality Guardian, digit-heaping & scale drift
│   │   ├── shared/              # Clock abstraction, RLS helpers, DB engine, enums, audit stub
│   │   ├── stock/               # Single-source AWC & Block stock ledger & replenishment orders
│   │   └── voice/               # Bhashini multilingual ASR clinical triage proxy
│   ├── scripts/
│   │   ├── seed_gadchiroli.py   # Synthetic Gadchiroli district cohort seeder
│   │   └── seed_sandboxes.py    # Idempotent 4x7 isolated testing sandboxes (SB1..SB4)
│   ├── tests/
│   │   ├── dev_a/               # RBAC, audit chain, FSM, handovers, Splink, suppression, consent suites
│   │   ├── dev_b/               # Golden rules audit, clinical engine, WHO LMS, ML ranker, Batch 2 suites
│   │   └── test_*.py            # Role security matrix, sandbox isolation, live bugfix & E2E suites
│   ├── Dockerfile
│   ├── requirements.txt
│   └── start.sh                 # Alembic upgrade + optional sandbox seed + poshansetu_app RLS role setup
├── frontend/
│   ├── src/
│   │   ├── api/                 # Typed API clients & stateful mocks (src/api/mocks/)
│   │   ├── components/          # GrowthTrajectoryCard SVG, DoNowChecklistCard, shared UI
│   │   ├── core/                # AuthContext, IndexedDB offline outbox, i18n setup
│   │   ├── locales/             # EN / HI / MR translation parity bundles
│   │   └── portals/             # citizen/, frontline/ (AWW, ASHA, shared), oversight/ (Sup, MO, CDPO, DPO)
│   ├── Dockerfile               # Node 22 build -> Nginx 1.27 Alpine
│   ├── nginx.conf               # SPA fallback + /api/ reverse proxy
│   ├── package.json
│   └── vercel.json              # Vercel SPA rewrite rules
├── docker-compose.yml           # One-command Postgres 16 + Redis 7 + FastAPI + Nginx stack
└── render.yaml                  # Render backend Blueprint
```

---

## Testing & Verification

### Backend (`pytest`)

Run from `backend/` using the configured virtual environment (`.\.venv\Scripts\python.exe` on Windows or `.venv/bin/python` on Linux/macOS):

```bash
cd backend

# Core security, isolation, audit invariants & clinical safety gates
python -m pytest tests/test_sandbox_isolation.py tests/test_security_role_matrix.py tests/test_live_bugfixes_9.py tests/dev_b/test_dev_b_spec_audit.py -v

# Clinical, maternal/AWW & Batch 1/2 domain suites
python -m pytest tests/dev_b/test_batch2_doctor_fixes.py tests/dev_b/test_aww_validations.py tests/dev_b/test_clinical_engine.py tests/dev_b/test_who_lms.py tests/dev_b/test_do_now_checklist.py -v

# Governance, RBAC, handovers, Splink & suppression suites
python -m pytest tests/dev_a/test_batch1_oversight_fixes.py tests/dev_a/test_rbac.py tests/dev_a/test_handovers.py tests/dev_a/test_splink.py tests/dev_a/test_suppression.py -v
```

### Frontend (`typecheck`, `vitest`, `build`)

Run from `frontend/`:

```bash
cd frontend
npm run typecheck
npm test
npm run build
```

Verified frontend test suites cover `src/portals.test.ts`, `src/autoTranslate.test.ts`, `src/iteration1.test.ts`, and `src/iteration2.test.ts` (`4` test files, `47` tests).

---

## Cloud Deployment Overview

PoshanSetu supports a zero-cost/low-cost decoupled cloud topology:

- **Database:** [Neon](https://neon.tech/) managed PostgreSQL (`backend/app/core/config.py` normalizes `?sslmode=require&channel_binding=require` for `asyncpg` SSL while keeping Alembic `psycopg` sync migrations intact).
- **Backend Web Service:** [Render](https://render.com/) Python runtime configured via [`render.yaml`](render.yaml) (`rootDir: backend`, `buildCommand: pip install -r requirements.txt`, `startCommand: bash start.sh`, `healthCheckPath: /health`).
- **Frontend PWA:** [Vercel](https://vercel.com/) static build from `frontend/` with SPA history rewrites in [`frontend/vercel.json`](frontend/vercel.json).

### Required Production Environment Variables

Never commit real secrets to source control. Configure these in your cloud provider dashboard:

- **Backend (Render):** `ENV=production`, `DATABASE_URL`, `REDIS_URL`, `JWT_SECRET_KEY`, `PII_ENCRYPTION_KEY`, `QR_HMAC_SECRET`, `ABHA_HMAC_SALT`, `OTP_HMAC_SECRET`, `PSEUDONYM_HMAC_SECRET`, `CORS_ORIGINS`, `AUTH_STUB_MODE=false`, `DEMO_TIME_WARP=false`, `MOCK_SMS=false`, `AUTO_SEED_SANDBOXES=false` *(optional SMS gateway: `TWILIO_ACCOUNT_SID`, `TWILIO_AUTH_TOKEN`, `TWILIO_FROM_NUMBER`)*.
- **Frontend (Vercel):** `VITE_USE_MOCKS=false`, `VITE_API_MODE=live`, `VITE_API_BASE_URL=<your-render-api-url>`, `VITE_ENV=production`.



<div align="center">

# Made With ♥️ By Team Marshmallow {Pooja,Thanusree,Vyom and Prakhar}

</div>

