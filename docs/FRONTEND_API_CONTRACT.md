# PoshanSetu — Complete Frontend API Contract & Integration Audit

> **Generated from Live FastAPI OpenAPI Schema** (`create_app().openapi()` with `ENV=demo`)  
> **Machine-Readable Spec:** `docs/openapi.json` (`102` paths / `103` operations)  
> **Backend Base Version:** `0.1.0` (`PoshanSetu API`)  
> **Last Synced:** Single Child Unique QR Scan + Yes/No Fallback (`child_qr_present`, `no_qr_reason`, `qr_reissue_recommended`, `allowed_verification_paths`, `409` solo-offline guard, `no_qr_rate_pct` / `no_qr_anomaly_alert`, zero packet QR at handover)

---

## 1. Quickstart, Base URL & Authentication Rules

### 1.1 Local Development Server
Run the FastAPI server from `backend/` using its virtual environment:

```powershell
Set-Location backend
.\.venv\Scripts\uvicorn.exe app.main:app --host 0.0.0.0 --port 8000 --reload
```

- **Local Base URL:** `http://localhost:8000`
- **Interactive Swagger UI:** `http://localhost:8000/docs` *(disabled -> `404` when `ENV=production`)*
- **ReDoc:** `http://localhost:8000/redoc` *(disabled -> `404` when `ENV=production`)*
- **OpenAPI JSON:** `http://localhost:8000/openapi.json` *(disabled -> `404` when `ENV=production`; exported snapshot in `docs/openapi.json`)*
- **CORS:** Explicit allowlist driven by `CORS_ORIGINS` (defaults to `["http://localhost:5173", "http://127.0.0.1:5173"]`, `allow_credentials=true`; wildcards `*` are refused at startup in `staging`/`production`). `X-Dev-Role` and `X-Dev-Scope-Id` are only allowed in CORS headers when `ENV` is `development`/`demo` and `AUTH_STUB_MODE=true`.

---

### 1.2 Authentication Modes

1. **Production / Live JWT (`Authorization: Bearer <access_token>`):**
   - Authenticate via `POST /api/v1/auth/login` using `phone_or_login` + 4-digit `mpin`.
   - Returns `access_token` (`HS256`, `expires_in: 900` seconds = 15 minutes), `refresh_token` (`7` days TTL), `principal`, and `offline_verifier` (`PBKDF2-HMAC-SHA256`, `100000` iterations) for PWA offline PIN unlock.
   - `POST /api/v1/auth/login` and `POST /api/v1/auth/refresh` also set an `HttpOnly; SameSite=Lax` cookie named **`poshan_refresh_token`** scoped to `path="/api/v1/auth"`.
   - **Frontend Requirement:** Always pass **`credentials: "include"`** on `/api/v1/auth/login`, `/api/v1/auth/refresh`, and `/api/v1/auth/logout` (and optionally also pass `{"refresh_token": "..."}` in JSON body if running without same-origin cookies).
   - Refresh tokens are single-use **rotating tokens**. Reusing a previously rotated/revoked refresh token triggers automatic revocation of the entire `token_family_id`, logs `AUTH_REFRESH_REUSE_DETECTED`, and returns `401` (frontend must clear local session and redirect to login).

2. **Demo Instant Role Switch (`ENV=demo` only):**
   - Call `POST /api/v1/demo/switch-role` with `{"role": "<Role>", "scope_id": "<optional>"}`.
   - Returns a live signed JWT (`access_token`) + `principal` immediately (zero MPIN required). Note that **`/api/v1/demo/*` is unmounted (`404`) when `ENV=production`**.
   - **6 Seeded Role Personas & Default Scopes (`_DEMO_PERSONAS`):**

| Role | Seeded Demo `user_id` | Scope Field | Default `scope_id` | Gadchiroli Seeded Alignment (`gadchiroli_lgd_hierarchy.csv`) |
| :--- | :--- | :--- | :--- | :--- |
| `AWW` | `demo-aww-01` | `awc_id` | `AWC-GDC-001` | Matches seeded Porla AWC `AWC-GDC-001` |
| `ASHA` | `demo-asha-01` | `village_lgd_code` | `538401` | Matches seeded Porla village `538401` |
| `SUPERVISOR` | `demo-sup-01` | `sector_id` | `GDC-SEC-01` | Matches seeded Gadchiroli Rural sector `GDC-SEC-01` |
| `CDPO` | `demo-cdpo-01` | `block_id` | `GDC-BLK-01` | Matches seeded Gadchiroli block `GDC-BLK-01` |
| `PHC_MO` | `demo-phc-01` | `phc_id` | `PHC-GDC-01` | Matches seeded Porla PHC `PHC-GDC-01` |
| `DPO` | `demo-dpo-01` | `district_id` | `GDC` | Matches seeded Gadchiroli district `GDC` |

3. **Dev Stub Header Fallback (`AUTH_STUB_MODE=true`, Non-Prod Only):**
   - **Precedence Rule:** Whenever `Authorization: Bearer <access_token>` is present, JWT validation ALWAYS takes precedence over any `X-Dev-*` headers.
   - **Secure Defaults:** `AUTH_STUB_MODE` defaults to **`false`** in backend config, and `ENV=staging` / `ENV=production` **refuse startup** (`RuntimeError`) if `AUTH_STUB_MODE=true`.
   - **Frontend Gate:** [`frontend/src/api/client.ts`](../frontend/src/api/client.ts) strictly gates sending `X-Dev-Role` and `X-Dev-Scope-Id` in `live` mode to `import.meta.env.VITE_ENV === "demo"` when no Bearer JWT is set.
   - When active on the backend (`ENV in {"development", "demo"}` and `AUTH_STUB_MODE=true`), `require_role(...)` accepts:
     - `X-Dev-Role`: `"AWW" | "ASHA" | "SUPERVISOR" | "CDPO" | "PHC_MO" | "DPO"` (defaults to `"AWW"`)
     - `X-Dev-Scope-Id`: scope identifier string (when omitted, defaults per role to row 0 of `gadchiroli_lgd_hierarchy.csv`: `AWC-GDC-001` / `538401` / `GDC-SEC-01` / `GDC-BLK-01` / `PHC-GDC-01` / `GDC`)
     - Synthesizes a principal with `user_id: "stub-<role_lower>-01"`.

4. **Public Routes, Authenticated Status Probes & Role-Protected Dev B Routes:**
   - **Health (Public):** `GET /health`
   - **Auth Token Exchange (Public):** `POST /api/v1/auth/login`, `POST /api/v1/auth/refresh`
   - **Zero-PII 1-Tap Caregiver Handover Acknowledgment (Public):** `GET /api/v1/ack/{token}`, `POST /api/v1/ack/{token}` (IP rate-limited)
   - **Module Status Probes (22 endpoints):** See **Section 3.24 (`Module Readiness Probes`)** for the complete table (`21` any-authenticated probes + `1` demo-only `/api/v1/demo/status` returning `{"status": "ok", "module": "<name>"}`).
   - **Role-Protected Dev B Endpoints (enforced via central `ROUTE_ROLE_POLICY`):**
     - `POST /api/v1/ingest/poshan-csv`, `POST /api/v1/ingest/register-bulk`: `AWW`, `SUPERVISOR`, `CDPO`
     - `POST /api/v1/ingest/rch-uwin`, `POST /api/v1/quality/evaluate`, `POST /api/v1/clinical/*`, `POST /api/v1/webhooks/dispatch-safe`, `POST /api/v1/webhooks/notifications`: `AWW`, `ASHA`, `SUPERVISOR`, `CDPO`, `PHC_MO`
     - `GET /api/v1/ingest/batches/{batch_id}/receipt`: `SUPERVISOR`, `CDPO`
     - `GET /api/v1/ingest/batches`, `GET /api/v1/quality/awc-scores`: `AWW`, `SUPERVISOR`, `CDPO`, `DPO`
     - `GET /api/v1/quality/who-lms-bundle`: All 6 roles (`AWW`, `ASHA`, `SUPERVISOR`, `CDPO`, `PHC_MO`, `DPO`)
     - `GET /api/v1/quality/scale-drift-alerts`, `GET /api/v1/analytics/supply-forecast`, `GET /api/v1/analytics/random-audit-sample`: `SUPERVISOR`, `CDPO`, `DPO`
     - `POST /api/v1/ml/score`, `POST /api/v1/ml/batch-score`: `AWW`, `SUPERVISOR`, `PHC_MO`, `CDPO`
     - `GET /api/v1/ml/evaluation-metrics`: `SUPERVISOR`, `CDPO`, `DPO`
     - `POST /api/v1/ml/toggle-mode`: `CDPO`, `DPO` (audited)
     - `GET /api/v1/ml/model-info`: `SUPERVISOR`, `PHC_MO`, `CDPO`, `DPO` (never returns `artifact_path`)
     - `GET /api/v1/voice/supported-languages`, `GET /api/v1/webhooks/templates`: Any authenticated role; `POST /api/v1/voice/triage`: `AWW`, `ASHA`, `SUPERVISOR`, `PHC_MO`
     - `POST /api/v1/notifications/flush-digest`: All 6 roles (`AWW`, `ASHA`, `PHC_MO` scoped strictly to own `recipient_user_id`; `SUPERVISOR`, `CDPO`, `DPO` may flush all or filter by `recipient_user_id`)
     - `GET /api/v1/analytics/district-summary`, `GET /api/v1/analytics/supply-forecast/suppressed`, `GET /api/v1/analytics/nfhs-benchmarks`: `CDPO`, `DPO`
   - **Demo Harness (mounted ONLY when `ENV=demo`; `404` otherwise):**
     - `GET /api/v1/demo/status`, `POST /api/v1/demo/switch-role`, `POST /api/v1/demo/time-warp`, `POST /api/v1/demo/reset`, `GET /api/v1/demo/mock-sms-outbox`

---

### 1.3 Role-Based Payload Differences & HTTP Error Cheat Sheet

#### Role-Based Data Shaping Rules (`view` Discriminator Unions)
- **`AWW` / `ASHA` / `SUPERVISOR`:** Receive named PII (`view: "named"`, `child_name`, `mother_name`, `guardian_phone`, exact `dob`) within their RLS scope (`awc_id`, `village_lgd_code`, `sector_id`) via `BeneficiaryDetailNamedResponse`, `CaseNamedResponse`/`CaseNamedListItem`, and `SplinkQueueSupervisorItem` (`view: "supervisor"`, `SUPERVISOR` only for Splink).
- **`CDPO` (Block Oversight — Strictly Pseudonymised):** Backend strips all PII fields on individual lookups (`view: "pseudonymised"`).
  - `GET /api/v1/identity/beneficiaries/{pseudonym_id}` -> `BeneficiaryDetailPseudonymisedResponse` (`dob_year` instead of `dob`; zero names/phone).
  - `GET /api/v1/cases`, `/api/v1/cases/{case_id}` & mutations -> `CasePseudonymisedListItem` / `CasePseudonymisedResponse` (zero names, zero weights, no QR/proof).
  - `GET /api/v1/splink/queue` -> `SplinkQueuePseudonymisedItem` (no `left_*/right_*` PII names or DOBs).
  - `GET /api/v1/phc/inbox` -> `child_name: null`, `mother_name: null`, `consent_active: null`.
- **`PHC_MO` (Live Consent-Gated PII & Clinical Masking):**
  - Requires active DPDP `ConsentGrant` (`status="ACTIVE"` and `phc_referral_sharing=true`; returns `view: "phc_consented"`).
  - **When consent is missing or revoked (`consent_active: false`):**
    - `GET /api/v1/identity/beneficiaries/{pseudonym_id}` -> returns `BeneficiaryPhcConsentedResponse` with `consent_active: false`, `child_name: null`, `mother_name: null`, `guardian_phone: null`, `dob: null`, `clinical_summary: "REDACTED"`.
    - `GET /api/v1/cases`, `GET /api/v1/cases/{case_id}` & `GET /api/v1/phc/inbox` items -> return `consent_active: false`, `status: "REDACTED"`, `tier1_primary_flag: "REDACTED"`, `care_level: "REDACTED"`, `child_name: null`, `mother_name: null`, weights `null`.
    - `GET /api/v1/measurements` -> returns `consent_active: false` and masks `weight_kg`, `height_cm`, `posture`, `muac_cm`, `oedema_grade`, `whz`, `waz`, `haz`, `baz` to `null`.
    - `GET /api/v1/fhir/cases/{case_id}/referral-bundle` & `discharge-bundle` -> return **`403 Forbidden`** (`"Active phc_referral_sharing consent required for FHIR export"`).
- **`DPO` (District Governance Only — Zero Individual PII):**
  - Blocked (`403 Forbidden`) on all individual beneficiary, case (`GET /api/v1/cases*`), measurement (`GET /api/v1/measurements`), consent, handover (`GET /api/v1/handovers*`), Splink, QR, clinical/ML scoring, voice triage, and FHIR endpoints.
  - Permitted on: `GET /api/v1/audit/verify`, `GET /api/v1/governance/ndgfp-export`, `/api/v1/analytics/{district-summary,supply-forecast,supply-forecast/suppressed,nfhs-benchmarks,random-audit-sample}`, `/api/v1/quality/{who-lms-bundle,awc-scores,scale-drift-alerts}`, `GET /api/v1/ingest/batches`, `/api/v1/ml/{model-info,evaluation-metrics,toggle-mode}`, `GET /api/v1/voice/supported-languages`, `GET /api/v1/webhooks/templates`, `GET /api/v1/*/status`, and `/api/v1/auth/*`.

#### Structured Error Format & HTTP Error Codes Cheat Sheet

Every non-2xx error response carries the **`X-Request-ID`** header and structured JSON body:
```json
{
  "code": "VALIDATION_ERROR",
  "detail": "...",
  "request_id": "a1b2c3d4e5f6..."
}
```

| Status | Machine `code` | Meaning in PoshanSetu | Expected Frontend Behavior |
| :--- | :--- | :--- | :--- |
| **`400`** | `BAD_REQUEST` | Invalid QR HMAC / expired `exp_yymm`, invalid consent/handover OTP, empty/binary/non-UTF-8/corrupt-ZIP CSV/XLSX upload, `> 5000` rows in file upload, or malformed/non-Bundle RCH FHIR JSON. | Show validation toast; highlight malformed QR/OTP or uploaded file. |
| **`401`** | `UNAUTHORIZED` | Missing/malformed Bearer JWT, expired access token (`15m`), invalid MPIN, or **refresh token reuse detected** (`AUTH_REFRESH_REUSE_DETECTED`). | `apiClient` executes single-flight `POST /api/v1/auth/refresh`; if refresh returns `401`, wipe session and force re-login. |
| **`403`** | `FORBIDDEN` | Role not permitted (`ROUTE_ROLE_POLICY`), out-of-scope batch signing/toggling (`CDPO`/`AWW` scope mismatch), `DPO` calling individual routes, or **revoked/missing DPDP consent** on FHIR bundle export. | Show role/consent-blocked UI banner with option to capture consent (`/consent/*`). |
| **`404`** | `NOT_FOUND` | Resource ID not found **OR** blocked by PostgreSQL `FORCE ROW LEVEL SECURITY` (out-of-scope AWC/village/sector/block/PHC), or `/api/v1/demo/*` called when `ENV=production`. | Treat as unavailable in current scope; hide demo controls if `/demo/status` returns `404`. |
| **`409`** | `CONFLICT` | Illegal Case FSM transition (e.g., mutating a `CLOSED_*` terminal case or skipping `IN_NRC_CARE -> CLOSED_*`), re-signing an existing THR batch ID (`C5`), non-`PENDING` Handover OTP/1-tap ACK/offline/cosign/72h-expired window, or already-resolved Splink review. | Refresh entity state from server and show conflict explanation. |
| **`413`** | `PAYLOAD_TOO_LARGE` | File upload on `POST /api/v1/ingest/poshan-csv` exceeds `10 MB` (`MAX_UPLOAD_BYTES`). | Reject oversized file on client and ask user to split batch (< 10 MB / <= 5000 rows). |
| **`422`** | `VALIDATION_ERROR` | Pydantic validation failure (`IdentityMintRequest` bad phone/ABHA/future DOB/child `> 72m`, `RegisterBulkRequest` missing/empty/`> 5000` rows or invalid UUID `client_event_id`, `muac_cm` on infant `< 6m`, malformed `prior_valid_measurements`, invalid clinical/maternal/birth/ML/voice bounds, empty `closure_proof`, or weight progression error). | Render field-level form validation errors (inspect `detail` array or string). |
| **`429`** | `RATE_LIMITED` | **Rate limit / lockout** on `POST /auth/login` (5 failed MPIN attempts/IP+user), consent/handover OTP verification attempts, or `GET/POST /api/v1/ack/{token}` (> 20 req/15m IP). Includes `Retry-After` header (seconds). | Disable submit button and show countdown using `ApiError.retryAfterSeconds`. |
| **`503`** | `SERVICE_UNAVAILABLE` | Production fail-closed guard when Redis is unreachable for OTP/rate-limit/triage controls (or DB probe unavailable). | Display transient infrastructure error with `ApiError.request_id` for support. |

---

## 2. Portal-to-Endpoint Quick Index

| Frontend Area | Component / Workflow | Endpoints Called |
| :--- | :--- | :--- |
| **Core / Auth / Outbox** (`src/core/`) | Login, refresh cookie, profile, health, PWA offline outbox flush | `GET /health`, `POST /api/v1/auth/login`, `POST /api/v1/auth/refresh`, `POST /api/v1/auth/logout`, `GET /api/v1/auth/me`, `POST /api/v1/sync/outbox` |
| **Shared Kit — QR & Beneficiaries** | `QrScanner`, `BeneficiaryConfirm`, QR card/batch issuance | `POST /api/v1/qr/verify`, `POST /api/v1/qr/sign-child-card`, `POST /api/v1/qr/sign-batch`, `GET /api/v1/identity/beneficiaries/{pseudonym_id}` |
| **Shared Kit — Bhashini Voice** | Voice anthropometry capture & local audio/TTS fallback | `GET /api/v1/voice/supported-languages`, `POST /api/v1/voice/triage` |
| **Shared Kit — DPDP Consent** | Caregiver OTP notice/grant, offline witnessed grant, revocation, history | `POST /api/v1/consent/initiate-otp`, `POST /api/v1/consent/verify`, `POST /api/v1/consent/offline-witness`, `POST /api/v1/consent/{consent_id}/revoke`, `GET /api/v1/consent/{pseudonym_id}` |
| **Shared Kit — FHIR / DemoBar** | Clinical bundle modal, role switch, time-warp, demo reset, mock SMS viewer | `GET /api/v1/fhir/cases/{case_id}/referral-bundle`, `GET /api/v1/fhir/cases/{case_id}/discharge-bundle`, `POST /api/v1/demo/switch-role`, `POST /api/v1/demo/time-warp`, `POST /api/v1/demo/reset`, `GET /api/v1/demo/mock-sms-outbox` |
| **Shared Caregiver Public Webview** | 1-tap zero-PII SMS acknowledgment landing page | `GET /api/v1/ack/{token}`, `POST /api/v1/ack/{token}` |
| **AWW Portal** (`portals/frontline/aww/`) | Daily prioritized worklist, child mint, growth history, Quality + Clinical eval, voice capture, THR handover list/initiation & offline confirm, post-discharge follow-up & closure | `GET /api/v1/cases`, `GET /api/v1/measurements`, `POST /api/v1/identity/mint`, `GET /api/v1/quality/who-lms-bundle`, `POST /api/v1/quality/evaluate`, `POST /api/v1/clinical/evaluate`, `POST /api/v1/clinical/appetite-test`, `POST /api/v1/voice/triage`, `GET /api/v1/handovers`, `POST /api/v1/handovers/initiate`, `POST /api/v1/handovers/{handover_id}/confirm-otp`, `POST /api/v1/handovers/offline-confirm`, `GET /api/v1/handovers/kpi`, `GET /api/v1/cases/{case_id}`, `GET /api/v1/cases/{case_id}/referral-qr`, `GET /api/v1/cases/{case_id}/post-discharge-timeline`, `POST /api/v1/cases/{case_id}/post-discharge-followup`, `POST /api/v1/cases/{case_id}/close`, `POST /api/v1/sync/outbox` |
| **ASHA Portal** (`portals/frontline/asha/`) | HBNC / newborn birth + maternal eval, worklist & growth history, ASHA THR handover co-sign, post-discharge visits | `GET /api/v1/cases`, `GET /api/v1/measurements`, `POST /api/v1/identity/mint`, `POST /api/v1/clinical/evaluate-birth`, `POST /api/v1/clinical/evaluate-maternal`, `GET /api/v1/handovers`, `POST /api/v1/handovers/asha-cosign`, `POST /api/v1/handovers/{handover_id}/confirm-otp`, `GET /api/v1/handovers/kpi`, `GET /api/v1/cases/{case_id}/post-discharge-timeline`, `POST /api/v1/cases/{case_id}/post-discharge-followup`, `POST /api/v1/cases/{case_id}/close`, `POST /api/v1/consent/*` |
| **Supervisor Console** (`portals/oversight/supervisor/`) | Bulk Poshan CSV/XLSX/RCH upload, AWC quality & drift alerts, Splink duplicate resolution, sector worklist/handovers/measurements, batch triage toggle, audit check | `POST /api/v1/ingest/poshan-csv`, `POST /api/v1/ingest/rch-uwin`, `POST /api/v1/ingest/register-bulk`, `GET /api/v1/ingest/batches`, `GET /api/v1/quality/awc-scores`, `GET /api/v1/quality/scale-drift-alerts`, `POST /api/v1/splink/run`, `GET /api/v1/splink/queue`, `POST /api/v1/splink/{review_id}/resolve`, `GET /api/v1/cases`, `GET /api/v1/handovers`, `GET /api/v1/measurements`, `GET /api/v1/phc/inbox`, `POST /api/v1/cdpo/batch-triage`, `POST /api/v1/cases/{case_id}/transition`, `POST /api/v1/cases/{case_id}/acknowledge`, `POST /api/v1/cases/{case_id}/discharge`, `POST /api/v1/cases/{case_id}/verify-arrival`, `GET /api/v1/audit/verify` |
| **PHC MO Portal** (`portals/oversight/phc/`) | Express Lane inbox & daily cap monitor, consent-gated cases/measurements, QR arrival verification, case acknowledge & NRC discharge, FHIR bundle inspect | `GET /api/v1/phc/inbox`, `GET /api/v1/cases`, `GET /api/v1/measurements`, `GET /api/v1/cases/{case_id}`, `POST /api/v1/cases/{case_id}/acknowledge`, `POST /api/v1/cases/{case_id}/verify-arrival`, `POST /api/v1/cases/{case_id}/discharge`, `POST /api/v1/cases/{case_id}/transition`, `POST /api/v1/cases/{case_id}/post-discharge-followup`, `POST /api/v1/cases/{case_id}/close`, `GET /api/v1/fhir/cases/{case_id}/referral-bundle`, `GET /api/v1/fhir/cases/{case_id}/discharge-bundle`, `POST /api/v1/fhir/parse-rch-bundle` |
| **CDPO Block Console** (`portals/oversight/cdpo/`) | Pseudonymised block cases/measurements/handovers ledger, Shadow Mode & Batch Triage controls, block supply forecasts, Splink oversight, block NDGFP export & audit | `GET /api/v1/cases`, `GET /api/v1/handovers`, `GET /api/v1/measurements`, `GET /api/v1/phc/inbox`, `POST /api/v1/cdpo/shadow-mode`, `POST /api/v1/cdpo/batch-triage`, `GET /api/v1/cases/{case_id}`, `POST /api/v1/cases/{case_id}/discharge`, `POST /api/v1/splink/run`, `GET /api/v1/splink/queue`, `POST /api/v1/splink/{review_id}/resolve`, `GET /api/v1/handovers/kpi`, `GET /api/v1/analytics/supply-forecast/suppressed`, `GET /api/v1/governance/ndgfp-export`, `GET /api/v1/audit/verify` |
| **DPO District Console** (`portals/oversight/dpo/`) | District KPIs, suppressed supply forecasts, small-cell NDGFP JSON/CSV export, hash-chain tamper audit verifier, ML & quality governance | `GET /api/v1/analytics/district-summary`, `GET /api/v1/analytics/supply-forecast`, `GET /api/v1/analytics/supply-forecast/suppressed`, `GET /api/v1/governance/ndgfp-export`, `GET /api/v1/audit/verify`, `GET /api/v1/quality/awc-scores`, `GET /api/v1/quality/scale-drift-alerts`, `GET /api/v1/ml/model-info`, `GET /api/v1/webhooks/templates` |

---

## 3. Complete Endpoint Reference (All 102 Paths / 103 Operations)

> Unless noted otherwise, `Content-Type` for JSON endpoints is `application/json`. Nullable fields may be omitted when `null` or returned explicitly as `null`.

### 3.1 System Health (`/health`)

#### `GET /health`
- **Allowed Roles:** Public
- **Content-Type:** `application/json` (no request body)
- **Parameters:** None
- **Response (`200`):**
```json
{
  "status": "ok",
  "now_utc": "2026-11-28T10:46:19+00:00",
  "env": "demo",
  "db": "ok",
  "redis": "ok"
}
```
- **Notes:** Returns virtual `get_now()` timestamp when `DEMO_TIME_WARP=true`, probes PostgreSQL (`SELECT 1`), and probes async Redis (`ok`, `degraded` in non-prod fallback, or `error` in `production`).

---

### 3.2 Authentication (`/api/v1/auth`)

#### `POST /api/v1/auth/login`
- **Allowed Roles:** Public
- **Content-Type:** `application/json`
- **Parameters:** None
- **Request Body (`LoginRequest`):**
```json
{
  "phone_or_login": "aww-gdc-001",
  "mpin": "1234"
}
```
  *(Validation: `mpin` must match `^\d{4}$`)*
- **Response (`200` `TokenResponse`):**
```json
{
  "access_token": "eyJhbGciOiJIUzI1NiIs...",
  "token_type": "bearer",
  "expires_in": 900,
  "refresh_token": "raw_urlsafe_refresh_token",
  "principal": {
    "user_id": "aww-gdc-001",
    "role": "AWW",
    "awc_id": "AWC-GDC-001",
    "village_lgd_code": "538401",
    "sector_id": "GDC-SEC-01",
    "block_id": "GDC-BLK-01",
    "phc_id": null,
    "district_id": "GDC",
    "preferred_locale": "mr"
  },
  "offline_verifier": {
    "mpin_salt": "a1b2c3d4...",
    "verifier_hash": "9f8e7d6c...",
    "algorithm": "PBKDF2-HMAC-SHA256",
    "iterations": 100000
  }
}
```
- **Notes:** Sets `HttpOnly; SameSite=Lax` cookie `poshan_refresh_token` (`max_age=604800`, `path="/api/v1/auth"`). Store `offline_verifier` in IndexedDB for PWA offline lock-screen verification.

#### `POST /api/v1/auth/refresh`
- **Allowed Roles:** Public (requires valid refresh token in `poshan_refresh_token` cookie OR JSON body)
- **Content-Type:** `application/json`
- **Request Body (`RefreshRequest`, optional):**
```json
{
  "refresh_token": "raw_urlsafe_refresh_token"
}
```
- **Response (`200` `TokenResponse`):** Same shape as `/login`, with **`"offline_verifier": null`** and a newly rotated `refresh_token`.
- **Notes:** Send `credentials: "include"`. Reusing an already-rotated token revokes the entire `token_family_id` and returns `401`.

#### `POST /api/v1/auth/logout`
- **Allowed Roles:** Authenticated (all 6 roles)
- **Content-Type:** `application/json`
- **Request Body (`LogoutRequest`, optional):** `{"refresh_token": "optional_if_cookie_absent"}`
- **Response (`200`):** `{"status": "logged_out"}`
- **Notes:** Revokes entire token family in DB, deletes `poshan_refresh_token` cookie, writes `AUTH_LOGOUT` audit entry.

#### `GET /api/v1/auth/me`
- **Allowed Roles:** Authenticated (all 6 roles)
- **Parameters:** None
- **Response (`200` `PrincipalWithPrefs`):**
```json
{
  "user_id": "demo-aww-01",
  "role": "AWW",
  "awc_id": "AWC-GDC-001",
  "village_lgd_code": null,
  "sector_id": null,
  "block_id": null,
  "phc_id": null,
  "district_id": null,
  "preferred_locale": "mr"
}
```

---

### 3.3 Offline Sync Outbox (`/api/v1/sync`)

#### `POST /api/v1/sync/outbox`
- **Allowed Roles:** `AWW`, `ASHA`, `SUPERVISOR`, `CDPO`, `PHC_MO`
- **Content-Type:** `application/json`
- **Request Body (`OutboxBatchRequest`):**
```json
{
  "events": [
    {
      "client_event_id": "01936a1f-4c2d-7a80-b123-9f01e2d3c4b5",
      "event_type": "CONSENT_OFFLINE_WITNESS",
      "captured_at_device_utc": "2026-11-28T07:10:00Z",
      "payload": {
        "pseudonym_id": "PS-GDC-104A2B",
        "phc_referral_sharing": true,
        "abdm_record_sync": false,
        "sms_notifications": true,
        "verbal_affirmation": true,
        "signature_hash": "8f3c9d104b7e2a66"
      }
    }
  ]
}
```
  - Valid `event_type` values: `"CONSENT_OFFLINE_WITNESS"`, `"HANDOVER_OFFLINE_CONFIRM"`, `"MEASUREMENT_REMEASURE"`, `"CASE_CLOSURE_PROOF"`.
  - Required per-`event_type` payload keys:
    - `CONSENT_OFFLINE_WITNESS`: matches `OfflineWitnessConsentRequest` (`captured_at_device_utc` auto-filled from event).
    - `HANDOVER_OFFLINE_CONFIRM`: matches `HandoverOfflineConfirmRequest` (`handover_id` or `child_qr_payload`, `child_qr_present: true`, `signature_hash`/`signature_payload_b64`, `audio_played_flag: true`). Returns `status: "CONFLICT"` if `child_qr_present: false` or the handover was initiated without scanning the child's unique QR card.
    - `MEASUREMENT_REMEASURE`: `{ "pseudonym_id": "...", "weight_kg": 7.4, "height_cm": 77.0, "posture": "RECUMBENT", "muac_cm": 11.8, "oedema_grade": "NONE", "measurement_date": "2026-11-28", "danger_signs": [], "appetite_test_passed": true }` — runs WHO Quality Guardian + Clinical Engine and creates/updates cases!
    - `CASE_CLOSURE_PROOF`: `{ "case_id": "CASE-...", "closure_outcome": "RECOVERED_AT_AWC", "closure_proof": { "measurement_id": "MEAS-..." } }`.
- **Response (`200` `OutboxBatchResponse`):**
```json
{
  "results": [
    {
      "client_event_id": "01936a1f-4c2d-7a80-b123-9f01e2d3c4b5",
      "status": "APPLIED",
      "detail": "Consent cns-... recorded"
    }
  ]
}
```
- **Notes:** Replaying an already-processed UUID returns `"status": "DUPLICATE_SKIPPED"`; invalid payloads or illegal FSM transitions return `"status": "CONFLICT"` per event without failing healthy sibling events in the batch.

---

### 3.4 Identity Vault & Beneficiary Lookup (`/api/v1/identity`)

#### `POST /api/v1/identity/mint`
- **Allowed Roles:** `AWW`, `ASHA`, `SUPERVISOR`, `CDPO`
- **Request Body (`IdentityMintRequest`):**
```json
{
  "source_child_ref": "PT-AWC001-0042",
  "awc_id": "AWC-GDC-001",
  "village_lgd_code": "538401",
  "sector_id": "GDC-SEC-01",
  "block_id": "GDC-BLK-01",
  "district_id": "GDC",
  "sex": "F",
  "dob": "2025-04-12",
  "child_name": "Ananya Madavi",
  "mother_name": "Kavita Madavi",
  "guardian_phone": "+919876543210",
  "abha_raw": null,
  "migration_status": "RESIDENT",
  "school_going_flag": false
}
```
- **Response (`200` `MintedBeneficiaryResult`):**
```json
{
  "pseudonym_id": "PS-GDC-A1B2C3D4E5F6",
  "created_new": true
}
```
- **Notes:** Validates strict API bounds (`sex` in `{"M", "F"}`, valid 14-digit ABHA, E.164/Indian mobile phone, child `dob` within `0..72` months) and verifies canonical Gadchiroli `awc_id` -> `village/sector/block/district` LGD hierarchy server-side. Encrypts PII in `pii_vault.beneficiary_pii` with Fernet, stores keyed HMAC-SHA256 ABHA hash if supplied, derives a 12-hex-char keyed pseudonym (`{PSEUDONYM_PREFIX}<12-HEX>`), and deduplicates by `source_child_ref` + `awc_id` (and active ABHA token).

#### `GET /api/v1/identity/beneficiaries/{pseudonym_id}`
- **Allowed Roles:** `AWW`, `ASHA`, `SUPERVISOR`, `CDPO`, `PHC_MO`
- **Parameters:** `pseudonym_id` (`path`, `string`, required)
- **Response (`200`, Required `view`-Discriminated Union):**
  - **`AWW` / `ASHA` / `SUPERVISOR` (`BeneficiaryDetailNamedResponse`):**
```json
{
  "view": "named",
  "pseudonym_id": "PS-GDC-A1B2C3",
  "source_child_ref": "PT-AWC001-0042",
  "awc_id": "AWC-GDC-001",
  "village_lgd_code": "538401",
  "sector_id": "GDC-SEC-01",
  "block_id": "GDC-BLK-01",
  "district_id": "GDC",
  "sex": "F",
  "dob": "2025-04-12",
  "migration_status": "RESIDENT",
  "school_going_flag": false,
  "child_name": "Ananya Madavi",
  "mother_name": "Kavita Madavi",
  "guardian_phone": "+919876543210"
}
```
  - **`CDPO` (`BeneficiaryDetailPseudonymisedResponse`):**
```json
{
  "view": "pseudonymised",
  "pseudonym_id": "PS-GDC-A1B2C3",
  "awc_id": "AWC-GDC-001",
  "village_lgd_code": "538401",
  "sector_id": "GDC-SEC-01",
  "block_id": "GDC-BLK-01",
  "district_id": "GDC",
  "sex": "F",
  "dob_year": 2025,
  "migration_status": "RESIDENT",
  "school_going_flag": false
}
```
  - **`PHC_MO` (`BeneficiaryPhcConsentedResponse` — shown with consent revoked):**
```json
{
  "view": "phc_consented",
  "pseudonym_id": "PS-GDC-A1B2C3",
  "awc_id": "AWC-GDC-001",
  "village_lgd_code": "538401",
  "sector_id": "GDC-SEC-01",
  "block_id": "GDC-BLK-01",
  "sex": "F",
  "consent_active": false,
  "child_name": null,
  "mother_name": null,
  "guardian_phone": null,
  "dob": null,
  "clinical_summary": "REDACTED"
}
```
- **Notes:** `view` is a required discriminator always emitted on every response so TypeScript `BeneficiaryDetailResponse` narrows cleanly via `if (res.view === "named")`.

---

### 3.5 Splink Record Linkage & Deduplication (`/api/v1/splink`)

#### `POST /api/v1/splink/run`
- **Allowed Roles:** `SUPERVISOR`, `CDPO`
- **Request Body (`SplinkRunRequest`):**
```json
{
  "block_id": null,
  "include_mother_child": true
}
```
- **Response (`200` `SplinkRunResponse`):**
```json
{
  "records_evaluated": 180,
  "auto_merged_count": 2,
  "queued_for_review_count": 4,
  "mother_child_links_created": 12,
  "auto_merged": [
    {
      "canonical_pseudonym_id": "PS-GDC-111AAA",
      "merged_pseudonym_id": "PS-GDC-222BBB",
      "match_probability": 0.97
    }
  ],
  "queued_reviews": [
    {
      "review_id": "SPL-89102A",
      "left_pseudonym_id": "PS-GDC-333CCC",
      "right_pseudonym_id": "PS-GDC-444DDD",
      "match_probability": 0.87,
      "status": "PENDING"
    }
  ],
  "mother_child_links": [
    {
      "link_id": "MCL-123ABC",
      "mother_pseudonym_id": "PS-GDC-900MMM",
      "child_pseudonym_id": "PS-GDC-111AAA",
      "link_method": "SPLINK_MOTHER_PII",
      "match_probability": 0.94
    }
  ]
}
```
- **Notes:** Threshold tiers: `p >= 0.95` auto-merges; `0.75 <= p < 0.95` queues into `splink_review_queue`; `< 0.75` keeps separate.

#### `GET /api/v1/splink/queue`
- **Allowed Roles:** `SUPERVISOR`, `CDPO`
- **Parameters:** `status` (`query`, `string | null`, optional, default `null`, e.g. `"PENDING"`)
- **Response (`200` `SplinkQueueResponse` — `view` always required):**
  - `SUPERVISOR` items (`view: "supervisor"`, `SplinkQueueSupervisorItem`) include `left_child_name`, `left_mother_name`, `left_dob`, `right_child_name`, `right_mother_name`, `right_dob`.
  - `CDPO` items (`view: "pseudonymised"`, `SplinkQueuePseudonymisedItem`) strip all 6 name/DOB fields.
```json
{
  "items": [
    {
      "view": "supervisor",
      "review_id": "SPL-89102A",
      "left_pseudonym_id": "PS-GDC-333CCC",
      "right_pseudonym_id": "PS-GDC-444DDD",
      "match_probability": 0.87,
      "comparison_scores": {
        "phonetic_surname": 1.0,
        "dob_year": 1.0,
        "phone_last4": 1.0
      },
      "status": "PENDING",
      "resolved_by": null,
      "resolved_at": null,
      "left_child_name": "Riya Kumoti",
      "left_mother_name": "Meena Kumoti",
      "left_dob": "2025-06-10",
      "right_child_name": "Riya Kumoti",
      "right_mother_name": "Meena Kumoti",
      "right_dob": "2025-06-12"
    }
  ],
  "total": 1
}
```

#### `POST /api/v1/splink/{review_id}/resolve`
- **Allowed Roles:** `SUPERVISOR`, `CDPO`
- **Parameters:** `review_id` (`path`, `string`, required)
- **Request Body (`SplinkResolveRequest`):**
```json
{
  "decision": "CONFIRMED_MERGE",
  "canonical_pseudonym_id": "PS-GDC-333CCC",
  "notes": "Confirmed seasonal brick-kiln migrant pair"
}
```
  - Valid `decision`: `"CONFIRMED_MERGE"` (or `"CONFIRM_MERGE"`), `"KEPT_SEPARATE"` (or `"KEEP_SEPARATE"`).
- **Response (`200` `SplinkResolveResponse`):**
```json
{
  "review_id": "SPL-89102A",
  "left_pseudonym_id": "PS-GDC-333CCC",
  "right_pseudonym_id": "PS-GDC-444DDD",
  "status": "CONFIRMED_MERGE",
  "canonical_pseudonym_id": "PS-GDC-333CCC",
  "merged_duplicate_pseudonym_id": "PS-GDC-444DDD",
  "resolved_by": "demo-sup-01",
  "resolved_at": "2026-11-28T10:50:00Z"
}
```
- **Notes:** Returns `409` if review is not `PENDING`. `canonical_pseudonym_id` is the **surviving** beneficiary record retained after merge, whereas `merged_duplicate_pseudonym_id` identifies the **retired duplicate** beneficiary record merged away (both are `null` when `KEPT_SEPARATE`).

---

### 3.6 DPDP Act 2023 Granular Consent (`/api/v1/consent`)

#### `POST /api/v1/consent/initiate-otp`
- **Allowed Roles:** `AWW`, `ASHA`, `SUPERVISOR`, `CDPO`, `PHC_MO`
- **Request Body (`InitiateOtpRequest`):**
```json
{
  "pseudonym_id": "PS-GDC-104A2B",
  "phc_referral_sharing": true,
  "abdm_record_sync": false,
  "sms_notifications": true,
  "locale": "mr",
  "notice_version": "DPDP-2025-v1",
  "guardian_phone": null
}
```
- **Response (`200` `InitiateOtpResponse`):**
```json
{
  "pseudonym_id": "PS-GDC-104A2B",
  "expires_in_seconds": 900,
  "notif_id": "notif-8a7c11223344",
  "debug_otp": "482910"
}
```
- **Notes:** `debug_otp` is populated ONLY when `ENV=demo` and `MOCK_SMS=true` (`null` in production). Core nutrition follow-up is **never** blocked by these optional toggles.

#### `POST /api/v1/consent/verify`
- **Allowed Roles:** `AWW`, `ASHA`, `SUPERVISOR`, `CDPO`, `PHC_MO`
- **Request Body (`VerifyOtpRequest`):**
```json
{
  "pseudonym_id": "PS-GDC-104A2B",
  "otp": "482910"
}
```
  *(Validation: 6-digit string `^\d{6}$`)*
- **Response (`200` `ConsentGrantResponse`):**
```json
{
  "consent_id": "cns-7c9d1122aabb",
  "pseudonym_id": "PS-GDC-104A2B",
  "phc_referral_sharing": true,
  "abdm_record_sync": false,
  "sms_notifications": true,
  "channel": "OTP_LINK",
  "notice_version": "DPDP-2025-v1",
  "locale": "mr",
  "status": "ACTIVE",
  "granted_at": "2026-11-28T10:55:00Z",
  "retention_expires_at": "2029-11-27T10:55:00Z",
  "revoked_at": null,
  "witness_name": null,
  "aww_user_id": null
}
```

#### `POST /api/v1/consent/offline-witness`
- **Allowed Roles:** `AWW`, `ASHA`, `SUPERVISOR`, `CDPO`
- **Request Body (`OfflineWitnessConsentRequest`):**
```json
{
  "pseudonym_id": "PS-GDC-104A2B",
  "phc_referral_sharing": true,
  "abdm_record_sync": false,
  "sms_notifications": true,
  "locale": "mr",
  "notice_version": "DPDP-2025-v1",
  "verbal_affirmation": true,
  "signature_payload_b64": "data:image/png;base64,iVBOR...",
  "signature_hash": null,
  "witness_name": "Sunita AWW",
  "captured_at_device_utc": "2026-11-28T10:30:00Z"
}
```
- **Response (`200` `ConsentGrantResponse`):** Same `ConsentGrantResponse` with `channel: "OFFLINE_WITNESS"` and `aww_user_id` populated.
- **Notes:** Fails with `422` if `verbal_affirmation` is false or both `signature_payload_b64` and `signature_hash` are empty.

#### `POST /api/v1/consent/{consent_id}/revoke`
- **Allowed Roles:** `AWW`, `ASHA`, `SUPERVISOR`, `CDPO`, `PHC_MO`
- **Parameters:** `consent_id` (`path`, `string`, required)
- **Request Body:** None
- **Response (`200` `ConsentGrantResponse`):** Updated `ConsentGrantResponse` with `status: "REVOKED"` and `revoked_at` set.
- **Notes:** Immediately masks PII/clinical access for `PHC_MO` and blocks `/api/v1/fhir/cases/{case_id}/*-bundle` (`403`).

#### `GET /api/v1/consent/{pseudonym_id}`
- **Allowed Roles:** `AWW`, `ASHA`, `SUPERVISOR`, `CDPO`, `PHC_MO`
- **Parameters:** `pseudonym_id` (`path`, `string`, required)
- **Response (`200` `ConsentHistoryResponse`):**
```json
{
  "pseudonym_id": "PS-GDC-104A2B",
  "active_consent": {
    "consent_id": "cns-7c9d1122aabb",
    "pseudonym_id": "PS-GDC-104A2B",
    "phc_referral_sharing": true,
    "abdm_record_sync": false,
    "sms_notifications": true,
    "channel": "OTP_LINK",
    "notice_version": "DPDP-2025-v1",
    "locale": "mr",
    "status": "ACTIVE",
    "granted_at": "2026-11-28T10:55:00Z",
    "retention_expires_at": "2029-11-27T10:55:00Z",
    "revoked_at": null,
    "witness_name": null,
    "aww_user_id": null
  },
  "history": []
}
```

---

### 3.7 FHIR R4/R4B Clinical Interoperability (`/api/v1/fhir`)

#### `GET /api/v1/fhir/cases/{case_id}/referral-bundle`
- **Allowed Roles:** `AWW`, `ASHA`, `SUPERVISOR`, `PHC_MO`, `CDPO` (`DPO` receives `403`)
- **Parameters:** `case_id` (`path`, `string`, required)
- **Response (`200`):** Validated HL7 FHIR R4B `Bundle` JSON (`resourceType: "Bundle"`, `type: "document"`, NRCES `DocumentBundle` profile) containing `Composition`, pseudonymised `Patient` (plus masked ABHA identifier only if `abdm_record_sync=true`), anthropometric `Observation`s, and `Condition`.
- **Notes:** Strictly gated by active `phc_referral_sharing` consent — returns **`403`** if missing or revoked.

#### `GET /api/v1/fhir/cases/{case_id}/discharge-bundle`
- **Allowed Roles:** `AWW`, `ASHA`, `SUPERVISOR`, `PHC_MO`, `CDPO` (`DPO` receives `403`)
- **Parameters:** `case_id` (`path`, `string`, required)
- **Response (`200`):** HL7 FHIR R4B `Bundle` JSON including `CarePlan` activities mapped from `post_discharge_tasks` (Day 15/30/45/60). Returns **`403`** if `phc_referral_sharing` consent is missing/revoked.

#### `POST /api/v1/fhir/parse-rch-bundle`
- **Allowed Roles:** `AWW`, `ASHA`, `SUPERVISOR`, `PHC_MO`, `CDPO`
- **Request Body:** Raw HL7 FHIR R4/R4B `Bundle` JSON (`{"resourceType": "Bundle", "type": "collection", "entry": [...]}`) with LOINC `718-7` (Hb), `11884-4` (gestation week), `8339-4` (birth weight), `76516-4` (birth GA), `8665-2` (LMP), `11778-8` (EDD).
- **Response (`200` `list[MaternalBirthRecordDTO]`):**
```json
[
  {
    "source_ref": "RCH-M-001",
    "record_type": "MATERNAL",
    "awc_id": "AWC-GDC-001",
    "mother_name": "Savita Gedam",
    "lmp_date": null,
    "edd_date": null,
    "gestational_week": 34,
    "hb_g_dl": 6.8,
    "anc_weight_kg": null,
    "ifa_compliant": null,
    "delivery_date": null,
    "birth_weight_kg": null,
    "gestational_age_weeks": null,
    "facility_id": null
  }
]
```
- **Notes:** Stateless parse-and-validate only (does not persist to DB; use `POST /api/v1/ingest/rch-uwin` for persistent ingestion). Invalid FHIR returns `400`.

---

### 3.8 Case Management & Strict FSM (`/api/v1/cases`)

#### `GET /api/v1/cases`
- **Allowed Roles:** `AWW`, `ASHA`, `SUPERVISOR`, `CDPO`, `PHC_MO` (**`DPO` strictly rejected with `HTTP 403`**)
- **Parameters:**
  - `status` (`query`, `CaseStatus | null`, optional)
  - `is_express_lane` (`query`, `boolean | null`, optional)
  - `awc_id` (`query`, `string | null`, optional)
  - `pseudonym_id` (`query`, `string | null`, optional)
  - `limit` (`query`, `integer`, optional, default `50`, range `1..200`)
  - `offset` (`query`, `integer | null`, optional, mutually exclusive with `cursor`, `>= 0`)
  - `cursor` (`query`, `string | null`, optional opaque keyset cursor returned as `next_cursor`, mutually exclusive with `offset`)
- **Response (`200` `CaseListResponse`):**
```json
{
  "items": [
    {
      "view": "named",
      "case_id": "CASE-8812AB34",
      "pseudonym_id": "PS-GDC-104A2B",
      "awc_id": "AWC-GDC-001",
      "village_lgd_code": "538401",
      "sector_id": "GDC-SEC-01",
      "block_id": "GDC-BLK-01",
      "phc_id": "PHC-GDC-01",
      "status": "REFERRED",
      "tier1_primary_flag": "SAM_COMPLICATED",
      "care_level": "EXPRESS_LANE_NRC",
      "is_express_lane": true,
      "is_overflow_queue": false,
      "owner_user_id": "demo-phc-01",
      "owner_role": "PHC_MO",
      "sla_due_at": "2026-11-28T12:45:00Z",
      "escalation_level": 0,
      "acknowledged_at": null,
      "created_at": "2026-11-28T09:45:00Z",
      "child_name": "Aarav Madavi",
      "mother_name": "Sunita Madavi"
    }
  ],
  "total": 1,
  "limit": 50,
  "offset": 0,
  "next_cursor": null
}
```
- **Notes:** Enforces PostgreSQL RLS (`apply_rls_context`) and orders strictly by `is_express_lane DESC, sla_due_at ASC NULLS LAST, created_at DESC, case_id DESC`. Supports either `offset` OR keyset `cursor`/`next_cursor` pagination — sending **both** `cursor` and `offset` simultaneously is rejected with **`HTTP 422`**. `view` is always required: `AWW`/`ASHA`/`SUPERVISOR` see `view: "named"`, `CDPO` sees `view: "pseudonymised"` (zero name/phone fields), and `PHC_MO` sees `view: "phc_consented"` (`consent_active: false` and `"REDACTED"` strings when active `phc_referral_sharing` consent is absent).

#### `GET /api/v1/cases/{case_id}`
- **Allowed Roles:** `AWW`, `ASHA`, `SUPERVISOR`, `CDPO`, `PHC_MO` (`DPO` receives `403`; out-of-scope returns `404`)
- **Parameters:** `case_id` (`path`, `string`, required)
- **Response (`200` Required `view`-Discriminated Union):**
  - `AWW` / `ASHA` / `SUPERVISOR` -> `CaseNamedResponse` (`"view": "named"`)
  - `CDPO` -> `CasePseudonymisedResponse` (`"view": "pseudonymised"`, zero `child_name`/`mother_name`/weights)
  - `PHC_MO` -> `CasePhcConsentedResponse` (`"view": "phc_consented"`, with `consent_active: true/false`; `"REDACTED"` strings if `consent_active: false`)
```json
{
  "view": "named",
  "case_id": "CASE-8812AB34",
  "pseudonym_id": "PS-GDC-104A2B",
  "awc_id": "AWC-GDC-001",
  "village_lgd_code": "538401",
  "sector_id": "GDC-SEC-01",
  "block_id": "GDC-BLK-01",
  "phc_id": "PHC-GDC-01",
  "status": "REFERRED",
  "tier1_primary_flag": "SAM_COMPLICATED",
  "care_level": "EXPRESS_LANE_NRC",
  "is_express_lane": true,
  "is_overflow_queue": false,
  "owner_user_id": "demo-phc-01",
  "owner_role": "PHC_MO",
  "sla_due_at": "2026-11-28T12:45:00Z",
  "escalation_level": 0,
  "acknowledged_at": null,
  "child_name": "Aarav Madavi",
  "mother_name": "Sunita Madavi",
  "admission_weight_kg": null,
  "discharge_weight_kg": null,
  "target_weight_kg": null,
  "closure_outcome": null,
  "closed_at": null,
  "idempotent_replay": false
}
```

#### `POST /api/v1/cases/{case_id}/transition`
- **Allowed Roles:** `AWW`, `ASHA`, `SUPERVISOR`, `CDPO`, `PHC_MO`
- **Parameters:** `case_id` (`path`, `string`, required)
- **Request Body (`CaseTransitionRequest`):**
```json
{
  "to_status": "IN_NRC_CARE",
  "owner_user_id": "demo-phc-01",
  "owner_role": "PHC_MO",
  "sla_due_at": null,
  "admission_weight_kg": 6.8,
  "notes": "Admitted to Gadchiroli District NRC",
  "transition_key": "trn-nrc-admit-001"
}
```
- **Response (`200`):** `CaseNamedResponse | CasePseudonymisedResponse | CasePhcConsentedResponse`.
- **Notes:** Enforces strict `ALLOWED_TRANSITIONS` (`409` on illegal jump, e.g. `REFERRED -> CLOSED_RECOVERED` or mutating terminal `CLOSED_*`). Supplying a repeated `transition_key` replays safely with `idempotent_replay: true`. Moving to `IN_NRC_CARE` is **non-terminal** (use `/discharge` next).

#### `POST /api/v1/cases/{case_id}/acknowledge`
- **Allowed Roles:** `AWW`, `ASHA`, `SUPERVISOR`, `CDPO`, `PHC_MO`
- **Parameters:** `case_id` (`path`, `string`, required)
- **Request Body (`CaseAcknowledgeRequest`, optional):** `{"notes": "MO reviewed urgent slip", "transition_key": "ack-001"}`
- **Response (`200`):** `CaseNamedResponse | CasePseudonymisedResponse | CasePhcConsentedResponse` with `acknowledged_at` populated.
- **Notes:** Halts the 2-hour L2 CDPO SLA escalation watchdog for Express Lane alerts.

#### `POST /api/v1/cases/{case_id}/discharge`
- **Allowed Roles:** `PHC_MO`, `SUPERVISOR`, `CDPO`
- **Parameters:** `case_id` (`path`, `string`, required)
- **Request Body (`CaseDischargeRequest`):**
```json
{
  "admission_weight_kg": 6.8,
  "discharge_weight_kg": 7.9,
  "target_weight_kg": 8.0,
  "notes": "Discharged from NRC with +16.2% weight gain",
  "transition_key": "disc-001"
}
```
- **Response (`200`):** `CaseNamedResponse | CasePseudonymisedResponse | CasePhcConsentedResponse` with `status: "POST_DISCHARGE_FOLLOWUP"`.
- **Notes:** Automatically spawns 4 `post_discharge_tasks` scheduled for **Day 15, Day 30, Day 45, and Day 60** after discharge timestamp (`POST_DISCHARGE_VISIT_DAYS`). Case remains active (non-terminal).

#### `GET /api/v1/cases/{case_id}/post-discharge-timeline`
- **Allowed Roles:** `AWW`, `ASHA`, `SUPERVISOR`, `CDPO`, `PHC_MO`
- **Parameters:** `case_id` (`path`, `string`, required)
- **Response (`200` `PostDischargeTimelineResponse`):**
```json
{
  "case_id": "CASE-8812AB34",
  "pseudonym_id": "PS-GDC-104A2B",
  "status": "POST_DISCHARGE_FOLLOWUP",
  "admission_weight_kg": 6.8,
  "discharge_weight_kg": 7.9,
  "target_weight_kg": 8.0,
  "tasks": [
    {
      "task_id": "pdt-1a2b3c4d5e6f",
      "case_id": "CASE-8812AB34",
      "pseudonym_id": "PS-GDC-104A2B",
      "awc_id": "AWC-GDC-001",
      "day_offset": 15,
      "due_at": "2026-12-13T10:00:00Z",
      "status": "SCHEDULED",
      "completed_measurement_id": null,
      "escalated_at": null
    }
  ],
  "measurements": []
}
```

#### `POST /api/v1/cases/{case_id}/post-discharge-followup`
- **Allowed Roles:** `AWW`, `ASHA`, `SUPERVISOR`, `PHC_MO`
- **Parameters:** `case_id` (`path`, `string`, required)
- **Request Body (`PostDischargeFollowupRequest`):**
```json
{
  "task_id": "pdt-1a2b3c4d5e6f",
  "day_offset": 15,
  "measurement_id": "MEAS-PD-15",
  "weight_kg": 7.4,
  "whz": -2.9,
  "oedema_grade": "NONE",
  "danger_signs": []
}
```
  *(Validation: either `task_id` or `day_offset` must be supplied.)*
- **Response (`200` `PostDischargeFollowupResponse`):**
```json
{
  "task": {
    "task_id": "pdt-1a2b3c4d5e6f",
    "case_id": "CASE-8812AB34",
    "pseudonym_id": "PS-GDC-104A2B",
    "awc_id": "AWC-GDC-001",
    "day_offset": 15,
    "due_at": "2026-12-13T10:00:00Z",
    "status": "COMPLETED",
    "completed_measurement_id": "MEAS-PD-15",
    "escalated_at": null
  },
  "case_status": "REFERRED",
  "tier1_primary_flag": "POST_DISCHARGE_RELAPSE",
  "relapse_detected": true,
  "routed_to_express_lane": true
}
```
- **Notes:** If `weight_kg < discharge_weight_kg`, `whz < -3.0`, `oedema_grade` in `{"+", "++", "+++"}`, or `danger_signs` is non-empty -> detects relapse, sets `POST_DISCHARGE_RELAPSE`, and immediately escalates to **Express Lane**!

#### `POST /api/v1/cases/{case_id}/close`
- **Allowed Roles:** `AWW`, `ASHA`, `SUPERVISOR`, `CDPO`, `PHC_MO`
- **Parameters:** `case_id` (`path`, `string`, required)
- **Request Body (`CaseCloseRequest`):**
```json
{
  "closure_outcome": "RECOVERED_AT_AWC",
  "closure_proof": {
    "measurement_id": "MEAS-REC-991",
    "facility_id": null,
    "location_note": null,
    "outcome_date": "2026-11-28",
    "verifier_id": "demo-sup-01",
    "counselling_notes": null,
    "notes": "Sustained recovery verified"
  },
  "notes": "Closing recovered case",
  "transition_key": "close-001"
}
```
- **Response (`200`):** `CaseNamedResponse | CasePseudonymisedResponse | CasePhcConsentedResponse` with `closed_at` set.
- **Notes (`422` Closure Proof Gate):**
  - `RECOVERED_AT_AWC` / `NRC_DISCHARGED_RECOVERED` (when using measurement proof): requires `measurement_id` of an existing `VALID` measurement for this child with `oedema_grade="NONE"` AND (`whz >= -2.0` OR `>= 15%` weight gain over `admission_weight_kg`).
  - `FALSE_POSITIVE_REMEASURED`: requires existing `VALID` `measurement_id`.
  - `FAMILY_REFUSED_COUNSELLED`: requires `facility_id`, `outcome_date`, `verifier_id`, AND non-empty `counselling_notes`.
  - `MIGRATED_OUT`: requires (`facility_id` or `location_note`), `outcome_date`, `verifier_id`.
  - `PHC_OUTPATIENT_TREATED` / `DIED`: requires `facility_id`, `outcome_date`, `verifier_id`.

#### `GET /api/v1/cases/{case_id}/referral-qr`
- **Allowed Roles:** `AWW`, `ASHA`, `SUPERVISOR`, `CDPO`, `PHC_MO`
- **Parameters:** `case_id` (`path`, `string`, required)
- **Response (`200` `CaseReferralQrResponse`):**
```json
{
  "case_id": "CASE-8812AB34",
  "pseudonym_id": "PS-GDC-104A2B",
  "status": "REFERRED",
  "qr_sig8": "A9F3C812",
  "qr_payload": "PS:R:CASE-8812AB34:PS-GDC-104A2B:A9F3C812"
}
```

#### `POST /api/v1/cases/{case_id}/verify-arrival`
- **Allowed Roles:** `PHC_MO`, `SUPERVISOR`
- **Parameters:** `case_id` (`path`, `string`, required)
- **Request Body (`CaseVerifyArrivalRequest`):**
```json
{
  "qr_payload": "PS:R:CASE-8812AB34:PS-GDC-104A2B:A9F3C812",
  "sig8": null,
  "notes": "Child arrived at PHC with caregiver",
  "transition_key": "arr-001"
}
```
  *(Validation: provide either `qr_payload` or 8-char `sig8`.)*
- **Response (`200` `CaseVerifyArrivalResponse`):**
```json
{
  "case_id": "CASE-8812AB34",
  "pseudonym_id": "PS-GDC-104A2B",
  "status": "ARRIVED_VERIFIED",
  "referral_qr_sig8": "A9F3C812",
  "arrival_verified_at": "2026-11-28T11:20:00Z",
  "arrival_latency_hours": 1.45,
  "idempotent_replay": false
}
```
- **Notes:** Tampered HMAC / mismatched signature fails with `400` and writes `QR_VERIFY_FAILED` audit record.

---

### 3.9 PHC Inbox & Doctor-Time Protection (`/api/v1/phc`)

#### `GET /api/v1/phc/inbox`
- **Allowed Roles:** `PHC_MO`, `SUPERVISOR`, `CDPO`
- **Parameters:** None (automatically scoped via PostgreSQL RLS)
- **Response (`200` `PhcInboxResponse`):**
```json
{
  "express_lane": [
    {
      "case_id": "CASE-8812AB34",
      "pseudonym_id": "PS-GDC-104A2B",
      "awc_id": "AWC-GDC-001",
      "phc_id": "PHC-GDC-01",
      "status": "REFERRED",
      "tier1_primary_flag": "SAM_COMPLICATED",
      "care_level": "EXPRESS_LANE_NRC",
      "is_express_lane": true,
      "is_overflow_queue": false,
      "sla_due_at": "2026-11-28T12:45:00Z",
      "escalation_level": 0,
      "acknowledged_at": null,
      "consent_active": true,
      "child_name": "Aarav Madavi",
      "mother_name": "Sunita Madavi"
    }
  ],
  "same_day_overflow": [],
  "routine_referrals": [],
  "shadow_alerts_count": 0,
  "daily_cap_used": 1,
  "daily_cap_limit": 5,
  "batch_triage_active": false
}
```
- **Notes:** For `PHC_MO`, items lacking active `phc_referral_sharing` consent show `consent_active: false`, `"REDACTED"` strings for clinical status/flag/care_level, and `null` names. For `CDPO`, `child_name`/`mother_name`/`consent_active` are `null`. Urgent notifications exceeding `daily_cap_limit` (`MO_DAILY_URGENT_CAP`, default `5`) land in `same_day_overflow`.

---

### 3.10 CDPO Triage Circuit Breakers (`/api/v1/cdpo`)

#### `POST /api/v1/cdpo/shadow-mode`
- **Allowed Roles:** `CDPO`
- **Request Body (`ShadowModeToggleRequest`):**
```json
{
  "block_id": "GDC-BLK-01",
  "enabled": true,
  "duration_days": 14
}
```
  *(Validation: `duration_days` `1..90`; if `block_id` is omitted, defaults to principal's `block_id`)*
- **Response (`200` `BlockTriageStateResponse`):**
```json
{
  "block_id": "GDC-BLK-01",
  "shadow_mode_until": "2026-12-12T10:50:00Z",
  "batch_triage_active": false,
  "batch_triage_expires_at": null,
  "toggled_by": "demo-cdpo-01",
  "updated_at": "2026-11-28T10:50:00Z"
}
```
- **Notes:** While active, Express Lane alerts log silently to `shadow_alert_logs` and assign cases to `SUPERVISOR` instead of pinging PHC MOs.

#### `POST /api/v1/cdpo/batch-triage`
- **Allowed Roles:** `CDPO`, `SUPERVISOR`
- **Request Body (`BatchTriageToggleRequest`):**
```json
{
  "block_id": "GDC-BLK-01",
  "active": true,
  "duration_hours": 24
}
```
  *(Validation: `duration_hours` `1..72`)*
- **Response (`200` `BlockTriageStateResponse`):** Same schema as `/shadow-mode` with `batch_triage_active` & `batch_triage_expires_at`.
- **Notes:** Automatically triggers as a surge circuit breaker whenever `>= 6` non-post-discharge/non-terminal Express Lane alerts occur in 24h AND `> 3x` trailing 7-day average.

---

### 3.11 QR Cryptographic Signing & Verification (`/api/v1/qr`)

#### `POST /api/v1/qr/sign-batch`
- **Allowed Roles:** `AWW`, `SUPERVISOR`, `CDPO`
- **Request Body (`QrBatchSignRequest`):**
```json
{
  "batch_id": "THR-2611-01",
  "awc_id": "AWC-GDC-001",
  "item_type": "THR_ENERGIZED_MIX",
  "exp_yymm": "2712"
}
```
  *(Validation: `exp_yymm` 4-digit `YYMM`; rejects expired batches with `400`)*
- **Response (`200` `QrBatchSignResponse`):**
```json
{
  "batch_id": "THR-2611-01",
  "awc_id": "AWC-GDC-001",
  "item_type": "THR_ENERGIZED_MIX",
  "exp_yymm": "2712",
  "qr_sig8": "C4D1E902",
  "qr_payload": "PS:B:THR-2611-01:THR_ENERGIZED_MIX:2712:C4D1E902",
  "issued_by": "demo-aww-01",
  "created_at": "2026-11-28T10:50:00Z"
}
```

#### `POST /api/v1/qr/sign-child-card`
- **Allowed Roles:** `AWW`, `ASHA`, `SUPERVISOR`
- **Request Body (`QrChildCardSignRequest`):**
```json
{
  "pseudonym_id": "PS-GDC-104A2B",
  "awc_id": "AWC-GDC-001"
}
```
- **Response (`200` `QrChildCardSignResponse`):**
```json
{
  "pseudonym_id": "PS-GDC-104A2B",
  "awc_id": "AWC-GDC-001",
  "qr_sig8": "F8A2109B",
  "qr_payload": "PS:C:PS-GDC-104A2B:AWC-GDC-001:F8A2109B"
}
```

#### `POST /api/v1/qr/verify`
- **Allowed Roles:** `AWW`, `ASHA`, `SUPERVISOR`, `CDPO`, `PHC_MO`
- **Request Body (`QrVerifyRequest`):** `{"qr_payload": "PS:B:THR-2611-01:THR_ENERGIZED_MIX:2712:C4D1E902"}`
- **Response (`200` `QrVerifyResponse`):**
```json
{
  "valid": true,
  "qr_type": "B",
  "sig8": "C4D1E902",
  "pseudonym_id": null,
  "awc_id": null,
  "batch_id": "THR-2611-01",
  "item_type": "THR_ENERGIZED_MIX",
  "exp_yymm": "2712",
  "case_id": null
}
```
- **Notes:** Tampered, corrupted, or expired payloads raise `400` and log `QR_VERIFY_FAILED`.

---

### 3.12 Anti-Ghost Dual-Party Ration Handovers (`/api/v1/handovers`) — QR-First + Yes/No Fallback

#### `GET /api/v1/handovers`
- **Allowed Roles:** `AWW`, `ASHA`, `SUPERVISOR`, `CDPO` (**`DPO` and `PHC_MO` rejected with `HTTP 403`**)
- **Parameters:**
  - `status` (`query`, `HandoverStatus | null`, optional)
  - `pseudonym_id` (`query`, `string | null`, optional)
  - `awc_id` (`query`, `string | null`, optional)
  - `limit` (`query`, `integer`, optional, default `50`, range `1..200`)
  - `offset` (`query`, `integer`, optional, default `0`, `>= 0`)
- **Response (`200` `HandoverListResponse`):**
```json
{
  "items": [
    {
      "handover_id": "HO-GDC-001",
      "pseudonym_id": "PS-GDC-104A2B",
      "awc_id": "AWC-GDC-001",
      "aww_user_id": "demo-aww-01",
      "batch_id": "THR-2611-01",
      "item_type": "THR_ENERGIZED_MIX",
      "status": "PENDING_BENEFICIARY_ACK",
      "verification_path": null,
      "audio_played_flag": true,
      "captured_at_device_utc": "2026-11-28T10:50:00Z",
      "initiated_at": "2026-11-28T10:50:00Z",
      "verified_at": null,
      "verified_by_user_id": null,
      "child_qr_present": true,
      "no_qr_reason": null,
      "qr_reissue_recommended": false,
      "allowed_verification_paths": ["MOTHER_OTP", "ONE_TAP_SMS", "OFFLINE_CANVAS", "ASHA_COSIGN"]
    }
  ],
  "total": 1,
  "limit": 50,
  "offset": 0
}
```
- **Notes:** Enforces PostgreSQL RLS via `apply_rls_context` and orders newest-first by `initiated_at DESC`. Ration Packet QR (`PS:B:...`) scanning is no longer required at handover; `batch_id` is an optional plain-text stock lot reference.

#### `POST /api/v1/handovers/initiate`
- **Allowed Roles:** `AWW`, `SUPERVISOR`
- **Request Body (`HandoverInitiateRequest` — Single Child Unique QR Scan `"Yes"` OR Fallback `"No"`):**
```json
{
  "pseudonym_id": "PS-GDC-104A2B",
  "awc_id": "AWC-GDC-001",
  "item_type": "THR_ENERGIZED_MIX",
  "child_qr_present": true,
  "child_qr_payload": "PS:C:PS-GDC-104A2B:AWC-GDC-001:F8A2109B",
  "no_qr_reason": null,
  "batch_id": "THR-2611-01",
  "audio_played_flag": false,
  "captured_at_device_utc": "2026-11-28T10:50:00Z"
}
```
- **Validation Rules:**
  - **When `child_qr_present: true` ("Yes"):** `child_qr_payload` is mandatory (`422` if omitted/blank); HMAC signature, `PS:C` type, matching `pseudonym_id`, and `awc_id` are verified (`400` on mismatch or invalid QR).
  - **When `child_qr_present: false` ("No"):** `no_qr_reason` (`"CARD_FORGOTTEN" | "CARD_LOST" | "NOT_ISSUED_YET"`) is mandatory (`422` if omitted), `child_qr_payload` must be `null` (`422` if supplied), `OFFLINE_CANVAS` is excluded from `allowed_verification_paths`, and `qr_reissue_recommended: true` when `no_qr_reason` is `"CARD_LOST"` or `"NOT_ISSUED_YET"`.
- **Response (`200` `HandoverInitiateResponse`):**
```json
{
  "handover_id": "HO-12AB34CD56",
  "pseudonym_id": "PS-GDC-104A2B",
  "awc_id": "AWC-GDC-001",
  "aww_user_id": "demo-aww-01",
  "batch_id": "THR-2611-01",
  "item_type": "THR_ENERGIZED_MIX",
  "status": "PENDING_BENEFICIARY_ACK",
  "verification_path": null,
  "audio_played_flag": false,
  "captured_at_device_utc": "2026-11-28T10:50:00Z",
  "initiated_at": "2026-11-28T10:50:00Z",
  "verified_at": null,
  "verified_by_user_id": null,
  "child_qr_present": true,
  "no_qr_reason": null,
  "qr_reissue_recommended": false,
  "allowed_verification_paths": ["MOTHER_OTP", "ONE_TAP_SMS", "OFFLINE_CANVAS", "ASHA_COSIGN"],
  "debug_otp": "5910",
  "debug_ack_token": "tok_urlsafe_ack"
}
```
- **Notes:** Initiates in **`PENDING_BENEFICIARY_ACK`** and records `child_qr_present` / `no_qr_reason` in audit metadata and the handover ledger. `debug_otp` (`4`-digit) and `debug_ack_token` are returned only in `ENV=demo` & `MOCK_SMS=true`.

#### `GET /api/v1/handovers/kpi`
- **Allowed Roles:** `AWW`, `ASHA`, `SUPERVISOR`, `CDPO`
- **Response (`200` `HandoverKpiResponse`):**
```json
{
  "verified_deliveries": 14,
  "pending_ack": 3,
  "disputed": 1,
  "expired_unconfirmed": 0,
  "total_handovers": 18,
  "no_qr_handovers": 2,
  "no_qr_rate_pct": 11.11,
  "no_qr_anomaly_alert": false
}
```
- **Notes:** Computes `no_qr_rate_pct` over trailing 30 days and sets `no_qr_anomaly_alert: true` whenever any AWC in scope has `total >= 5` handovers and `no_qr_rate_pct > 20.0`. Hourly anti-collusion watchdog also alerts supervisors when rolling 7-day No-QR fallback exceeds `20%` (`HIGH_NO_QR_FALLBACK_RATE`).

#### `POST /api/v1/handovers/{handover_id}/confirm-otp`
- **Allowed Roles:** `AWW`, `ASHA`, `SUPERVISOR`, `CDPO`
- **Parameters:** `handover_id` (`path`, `string`, required)
- **Request Body (`HandoverOtpConfirmRequest`):** `{"otp": "5910"}` *(4-digit pattern `^\d{4}$`)*
- **Response (`200` `HandoverEventResponse`):** `status: "VERIFIED_COMPLETED"`, `verification_path: "OTP"`.
- **Notes:** Returns `409` if handover already finalized/expired; `400` on wrong/expired OTP (`429` after 5 failed attempts).

#### `POST /api/v1/handovers/offline-confirm`
- **Allowed Roles:** `AWW`, `SUPERVISOR`
- **Request Body (`HandoverOfflineConfirmRequest`):**
```json
{
  "handover_id": "HO-12AB34CD56",
  "child_qr_present": true,
  "child_qr_payload": null,
  "pseudonym_id": null,
  "awc_id": null,
  "batch_id": null,
  "item_type": null,
  "signature_hash": null,
  "signature_payload_b64": "iVBOR...",
  "audio_played_flag": true,
  "captured_at_device_utc": "2026-11-28T10:52:00Z"
}
```
- **Response (`200` `HandoverEventResponse`):** `status: "VERIFIED_COMPLETED"`, `verification_path: "OFFLINE_CANVAS"`.
- **Notes:** Anti-collusion guardrail: returns **`409 Conflict`** if `child_qr_present: false` OR if the handover was initiated with `child_qr_present: false` and no valid `child_qr_payload` is supplied. When `handover_id` is omitted, requires valid `child_qr_payload` (`PS:C:...`), `audio_played_flag=true`, and non-empty signature (`400` on invalid/mismatched `PS:C` QR, `422` on missing audio/signature).

#### `POST /api/v1/handovers/asha-cosign`
- **Allowed Roles:** `ASHA`, `SUPERVISOR`
- **Request Body (`HandoverAshaCosignRequest`):**
```json
{
  "handover_id": "HO-12AB34CD56",
  "child_qr_present": true,
  "child_qr_payload": "PS:C:PS-GDC-104A2B:AWC-GDC-001:F8A2109B",
  "no_qr_reason": null,
  "notes": "Household confirmed ration packet received"
}
```
- **Response (`200` `HandoverEventResponse`):** `status: "VERIFIED_BY_ASHA_COSIGN"`, `verification_path: "ASHA_COSIGN"`.
- **Notes:** When `child_qr_present: true`, verifies `child_qr_payload` (`PS:C`) and matching child/AWC (`400` on mismatch). When `child_qr_present: false`, requires `no_qr_reason` (`422` if omitted) and completes physical independent witness co-sign without denying nutrition.

---

### 3.13 Public Zero-PII 1-Tap Handover Acknowledgment (`/api/v1/ack`)

#### `GET /api/v1/ack/{token}`
- **Allowed Roles:** Public (unauthenticated caregiver SMS deep-link)
- **Parameters:** `token` (`path`, `string`, required)
- **Response (`200` `HandoverAckViewResponse`):**
```json
{
  "handover_id": "ho-12ab34cd56ef",
  "awc_id": "AWC-GDC-001",
  "batch_id": "THR-2611-01",
  "item_type": "THR_ENERGIZED_MIX",
  "status": "PENDING_BENEFICIARY_ACK",
  "initiated_at": "2026-11-28T10:50:00Z",
  "can_respond": true
}
```
- **Notes:** Strictly zero PII (`pseudonym_id` is omitted too).

#### `POST /api/v1/ack/{token}`
- **Allowed Roles:** Public
- **Parameters:** `token` (`path`, `string`, required)
- **Request Body (`HandoverAckSubmitRequest`):**
```json
{
  "choice": "CONFIRMED"
}
```
  *(Valid choices: `"CONFIRMED"` -> `VERIFIED_COMPLETED`, `"DISPUTED"` -> `DISPUTED`)*
- **Response (`200` `HandoverAckSubmitResponse`):**
```json
{
  "handover_id": "ho-12ab34cd56ef",
  "status": "VERIFIED_COMPLETED",
  "verification_path": "ONE_TAP_ACK",
  "verified_at": "2026-11-28T11:02:00Z"
}
```
- **Notes:** Rejects (`409`) if already responded or `> 72 hours` have elapsed since initiation (automatically marks `EXPIRED_UNCONFIRMED`).

---

### 3.14 Audit Hash-Chain Verification (`/api/v1/audit`)

#### `GET /api/v1/audit/verify`
- **Allowed Roles:** `DPO`, `CDPO`, `SUPERVISOR`
- **Parameters:** None
- **Response (`200` `AuditVerifyResponse`):**
```json
{
  "verified": true,
  "records_checked": 124,
  "latest_seq_id": 124,
  "head_hash": "8f3c9d104b7e2a661f51e0e2a8c9b4d71934f019d2b3c4a5e6f708192a3b4c5d",
  "tampered_at_seq": null,
  "expected_hash": null,
  "actual_hash": null
}
```
- **Notes:** Streams all `clinical_core.audit_log` rows ordered by `seq_id` and verifies SHA-256 hash linkage (`prev_hash -> row_hash`). If tampered, returns `verified: false` plus `tampered_at_seq`, `expected_hash`, `actual_hash`.

---

### 3.15 Governance & NDGFP Open Data Export (`/api/v1/governance`)

#### `GET /api/v1/governance/ndgfp-export`
- **Allowed Roles:** `CDPO`, `DPO` (`CDPO` cannot query another block -> `403`)
- **Parameters:**
  - `format` (`query`, `"json" | "csv"`, optional, default `"json"`)
  - `block_id` (`query`, `string | null`, optional, default `null`)
- **Response (`200`):**
  - When `format=json` (`NdgfpExportResponse`):
```json
{
  "metadata": {
    "policy_framework": "National Data Governance Framework Policy (NDGFP), MeitY 2022",
    "dataset_version": "1.0.0",
    "lgd_scope": "DISTRICT:GDC",
    "suppression_rule": "Primary suppression for counts 1..4 (<5) + complementary secondary suppression",
    "avg_awc_quality_score": 84.2,
    "generated_at_utc": "2026-11-28T11:05:00Z",
    "pii_contained": false
  },
  "rows": [
    {
      "block_id": "GDC-BLK-01",
      "sector_id": "GDC-SEC-01",
      "village_lgd_code": "538401",
      "total_beneficiaries": 140,
      "active_cases": 12,
      "express_lane_cases": "<5",
      "sam_cases": "<5",
      "mam_cases": 8,
      "recovered_cases": 5,
      "avg_awc_quality_score": 86.5
    }
  ]
}
```
  - When `format=csv`: Returns `Content-Type: text/csv; charset=utf-8` with `Content-Disposition: attachment; filename="poshansetu_ndgfp_export.csv"` and `#` metadata header lines.
- **Important Small-Cell Note:** Any non-zero count `< 5` **AND** complementary 2D row/column totals are returned as the literal string **`"<5"`** (`number | string`), **NEVER coerce unconditionally with `Number(...)`**.

---

### 3.16 Ingestion Pipelines (`/api/v1/ingest` & `/api/v1/measurements`)

#### `POST /api/v1/ingest/poshan-csv`
- **Allowed Roles:** `AWW`, `SUPERVISOR`, `CDPO`
- **Content-Type:** `multipart/form-data`
- **Request Body:** Form field **`file`** (`UploadFile`, CSV or `.xlsx` Poshan Tracker export). Recognizes flexible header aliases (`awc_id`/`awc`, `source_child_ref`/`beneficiary_id`/`pt_id`, `child_name`, `mother_name`, `sex`, `dob`, `measurement_date`, `weight_kg`, `height_cm`, `posture`, `muac_cm`, `oedema_grade`, `feeding_difficulty_flag`, `danger_signs`, `appetite_test_passed`, `guardian_phone`, `abha_raw`, `village_lgd_code`, `sector_id`, `block_id`, `district_id`, `client_event_id`).
- **Response (`200` `IngestionReceiptDTO`):**
```json
{
  "batch_id": "BATCH-CSV-A1B2C3D4",
  "source_type": "POSHAN_CSV",
  "total_rows": 1,
  "new_rows": 1,
  "skipped_duplicates": 0,
  "routed_quality_guardian": 0,
  "routed_clinical_valid": 1,
  "routed_express_lane": 1,
  "routed_splink": 0,
  "row_errors": [],
  "evaluations": [
    {
      "pseudonym_id": "PS-GDC-104A2B",
      "awc_id": "AWC-GDC-001",
      "village_lgd_code": "538401",
      "source_type": "MEASUREMENT",
      "source_record_id": "MEAS-001",
      "measurement_id": "MEAS-001",
      "measurement_date": "2026-11-28",
      "ingested_at": "2026-11-28T10:40:00Z",
      "quality_status": "VALID",
      "validation_error_codes": [],
      "biv_root_cause": null,
      "whz": -3.41,
      "waz": -2.85,
      "haz": -1.52,
      "baz": -3.1,
      "tier1_flags": ["SAM_COMPLICATED"],
      "care_level": "EXPRESS_LANE_NRC",
      "danger_signs": ["LETHARGY"],
      "oedema_grade": "++",
      "appetite_test_passed": null,
      "requires_express_lane": true,
      "ml_priority_score": 88.4,
      "referral_dropout_prob": 0.42,
      "shap_reasons": ["Low WHZ (-3.41 SD)", "High-vulnerability age (14 months)"]
    }
  ],
  "created_at": "2026-11-28T10:40:00Z"
}
```
- **Notes:** Do **NOT** force `Content-Type: application/json` when uploading `FormData`. Enforces streaming **`10 MB`** upload cap (**`413 Payload Too Large`**), **`5000`-row limit** (**`400`**), and magic-byte (`PK\x03\x04` for XLSX) / UTF-8 CSV checks (**`400`** on empty, binary, corrupt ZIP, or non-UTF-8 files). SHA-256 fingerprints deduplicate identical rows on replay (`skipped_duplicates`).

#### `POST /api/v1/ingest/rch-uwin`
- **Allowed Roles:** `AWW`, `ASHA`, `SUPERVISOR`, `CDPO`, `PHC_MO`
- **Content-Type:** `application/json`, `text/csv`, or `multipart/form-data`
- **Request Body:** HL7 FHIR R4/R4B `Bundle` dict (`resourceType: "Bundle"`, `Patient` + `Observation` resources with LOINC `718-7`, `8339-4`, etc.) OR RCH/U-WIN maternal & newborn CSV payload (`text/csv` / `multipart/form-data`).
- **Response (`200` `IngestionReceiptDTO`):** `source_type: "RCH_FHIR"` or `"RCH_CSV"`, with `evaluations` containing `source_type: "MATERNAL"` and `"BIRTH"` entries (`measurement_id: null`), persisted into `maternal_profiles`, `birth_records`, and `cases`! Non-Bundle JSON or invalid FHIR payload returns **`400`**.

#### `POST /api/v1/ingest/register-bulk`
- **Allowed Roles:** `AWW`, `SUPERVISOR`, `CDPO`
- **Content-Type:** `application/json`
- **Request Body (`RegisterBulkRequest`):** Typed wrapped object `{ "rows": [ ... ] }` (`1..5000` `RegisterBulkRow` items using the CSV column aliases; optional `client_event_id` must be a valid UUID). Missing `"rows"`, empty `rows: []`, `> 5000` rows, or invalid `client_event_id` returns **`422`**.
- **Response (`200` `IngestionReceiptDTO`):** `source_type: "REGISTER_BULK"`.

#### `GET /api/v1/ingest/batches`
- **Allowed Roles:** `AWW`, `SUPERVISOR`, `CDPO`, `DPO`
- **Response (`200` `list[IngestionReceiptDTO]`):** Up to `50` most recent `ingestion_batches` ordered newest-first (`evaluations` omitted/`[]` on list view; `routed_express_lane` computed from `ingestion_fingerprints` + `clinical_evaluations`; `source_type` may also be `"POSHAN_EXPORT"` for seeded batches).

#### `GET /api/v1/ingest/batches/{batch_id}/receipt`
- **Allowed Roles:** `SUPERVISOR`, `CDPO`
- **Response (`200` `IngestionReceiptDTO`):** Single persisted batch receipt with `routed_express_lane`, `row_errors`, and counts (`404 Not Found` if `batch_id` does not exist).

#### `GET /api/v1/measurements`
- **Allowed Roles:** `AWW`, `ASHA`, `SUPERVISOR`, `CDPO`, `PHC_MO` (**`DPO` rejected with `HTTP 403`**)
- **Parameters:**
  - `pseudonym_id` (`query`, `string | null`, optional)
  - `awc_id` (`query`, `string | null`, optional)
  - `quality_status` (`query`, `QualityStatus | null`, optional)
  - `limit` (`query`, `integer`, optional, default `50`, range `1..200`)
  - `offset` (`query`, `integer | null`, optional, mutually exclusive with `cursor`, `>= 0`)
  - `cursor` (`query`, `string | null`, optional keyset cursor returned as `next_cursor`, mutually exclusive with `offset`)
- **Response (`200` `MeasurementListResponse`):**
```json
{
  "items": [
    {
      "measurement_id": "MEAS-GDC-001",
      "pseudonym_id": "PS-GDC-104A2B",
      "awc_id": "AWC-GDC-001",
      "measurement_date": "2026-11-28",
      "poshan_sync_timestamp": null,
      "ingested_at": "2026-11-28T08:30:00Z",
      "weight_kg": 6.9,
      "height_cm": 75.0,
      "posture": "RECUMBENT",
      "muac_cm": 11.1,
      "oedema_grade": "NONE",
      "feeding_difficulty_flag": false,
      "whz": -3.41,
      "waz": -2.85,
      "haz": -1.52,
      "baz": -3.1,
      "quality_status": "VALID",
      "source": "POSHAN_EXPORT",
      "client_event_id": null,
      "consent_active": true
    }
  ],
  "total": 1,
  "limit": 50,
  "offset": 0,
  "next_cursor": null
}
```
- **Notes:** Supports either `offset` OR keyset `cursor`/`next_cursor` pagination — sending **both** `cursor` and `offset` simultaneously is rejected with **`HTTP 422`**. Ordered by `measurement_date DESC, ingested_at DESC, measurement_id DESC`. Enforces RLS + PHC consent masking (`consent_active: false` masks anthropometry to `null`).

---

### 3.17 Anthropometric Quality Guardian (`/api/v1/quality`)

#### `GET /api/v1/quality/who-lms-bundle`
- **Allowed Roles:** `AWW`, `ASHA`, `SUPERVISOR`, `CDPO`, `PHC_MO`, `DPO`
- **Response (`200`):** Compact WHO 2006 Growth Standards LMS lookup tables JSON for offline PWA Z-score calculation (`wfa`, `lhfa`, `bfa`, `wfl`, `wfh` for `boys` and `girls`).

#### `POST /api/v1/quality/evaluate`
- **Allowed Roles:** `AWW`, `ASHA`, `SUPERVISOR`, `CDPO`, `PHC_MO`
- **Request Body (`QualityEvaluateApiRequest`):** `prior_valid_measurements` validates typed `PriorMeasurement` objects (`weight_kg > 0 <= 60`, `height_cm 30..150`, valid `measurement_date`, max `120` priors -> malformed items return **`422`**).
```json
{
  "pseudonym_id": "PS-GDC-104A2B",
  "awc_id": "AWC-GDC-001",
  "sex": "M",
  "dob": "2025-09-15",
  "measurement_date": "2026-11-28",
  "weight_kg": 6.9,
  "height_cm": 75.0,
  "posture": "RECUMBENT",
  "muac_cm": 11.1,
  "oedema_grade": "NONE",
  "feeding_difficulty_flag": false,
  "source": "POSHAN_EXPORT",
  "prior_valid_measurements": [
    {
      "measurement_date": "2026-10-28",
      "weight_kg": 7.2,
      "height_cm": 74.2
    }
  ]
}
```
- **Response (`200` `QualityEvaluationResult`):**
```json
{
  "quality_status": "VALID",
  "validation_error_codes": [],
  "biv_root_cause": null,
  "biv_action_hint": null,
  "longitudinal_flags": [],
  "zscores": {
    "whz": -3.41,
    "waz": -2.85,
    "haz": -1.52,
    "baz": -3.1,
    "age_days": 439,
    "adjusted_lenhei_cm": 75.0,
    "posture_adjusted": false,
    "out_of_bounds": []
  }
}
```
- **CRITICAL Frontend Warning:** Rejects non-null `muac_cm` when infant age `< 6 months` (`ERR_MUAC_UNDER_6M`) and malformed `prior_valid_measurements` with **`HTTP 422`**. However, **dirty anthropometry (unit traps `ERR_UNIT_GRAMS`, swapped height/weight `ERR_SWAPPED_HW`, WHO BIVs, and shrinkage errors) returns `HTTP 200` with `quality_status: "FLAGGED_STRUCTURAL" | "FLAGGED_BIV" | "FLAGGED_LONGITUDINAL"`** and `validation_error_codes: ["ERR_*"]`. Frontend forms **MUST** inspect `response.quality_status === "VALID"`, NOT HTTP status code alone!

#### `GET /api/v1/quality/awc-scores`
- **Allowed Roles:** `AWW`, `SUPERVISOR`, `CDPO`, `DPO`
- **Response (`200` `list[AwcQualityScoreResult]`):**
```json
[
  {
    "awc_id": "AWC-GDC-001",
    "sector_id": "GDC-SEC-01",
    "computed_date": "2026-11-28",
    "quality_score": 91.5,
    "digit_heaping_pct": 12.0,
    "digit_heaping_alert": false,
    "scale_drift_alert": false,
    "mean_whz_shift": -0.08,
    "trailing_90d_count": 48,
    "trailing_30d_count": 18,
    "valid_rate_pct": 95.8,
    "copy_paste_rate_pct": 0.0
  }
]
```

#### `GET /api/v1/quality/scale-drift-alerts`
- **Allowed Roles:** `SUPERVISOR`, `CDPO`, `DPO`
- **Response (`200` `list[AwcQualityScoreResult]`):** Filtered subset of `/awc-scores` where `scale_drift_alert === true`.

---

### 3.18 Tier 1 Clinical Decision Engine (`/api/v1/clinical`)

#### `POST /api/v1/clinical/evaluate`
- **Allowed Roles:** `AWW`, `ASHA`, `SUPERVISOR`, `CDPO`, `PHC_MO`
- **Request Body (`ClinicalEvaluateApiRequest`):** Enforces `sex: "M" | "F"`, non-future `measurement_date`, `age_months 0..72`, `weight_kg 0.3..60`, `height_cm 30..150`, `muac_cm 5..30`, `temperature_c 30..45` -> invalid payloads return **`422`**.
```json
{
  "pseudonym_id": "PS-GDC-104A2B",
  "awc_id": "AWC-GDC-001",
  "village_lgd_code": "538401",
  "measurement_id": "MEAS-LIVE-001",
  "sex": "M",
  "dob": "2025-09-15",
  "measurement_date": "2026-11-28",
  "weight_kg": 6.9,
  "height_cm": 75.0,
  "posture": "RECUMBENT",
  "muac_cm": 11.1,
  "oedema_grade": "++",
  "feeding_difficulty_flag": false,
  "source": "POSHAN_EXPORT",
  "danger_signs": ["LETHARGY"],
  "temperature_c": 37.8,
  "appetite_consumed_g": null,
  "appetite_test_passed": null,
  "prior_visits": [],
  "post_discharge": null
}
```
- **Response (`200` `EvaluatedMeasurementDTO`):** Runs Quality Guardian first; if non-`VALID`, returns empty `tier1_flags: []` and `care_level: "ROUTINE_AWC"`. If `VALID`, returns full Tier 1 flags + CareLevel + `requires_express_lane`.

#### `POST /api/v1/clinical/evaluate-maternal`
- **Allowed Roles:** `AWW`, `ASHA`, `SUPERVISOR`, `CDPO`, `PHC_MO`
- **Request Body (`MaternalAncInput`):** (`hb_g_dl 1..25`, `gestational_week 1..45`, non-future visit dates -> `422` otherwise)
```json
{
  "mother_pseudonym_id": "PS-GDC-900MMM",
  "source_record_id": "RCH-ANC-001",
  "awc_id": "AWC-GDC-001",
  "village_lgd_code": "538401",
  "visit_date": "2026-11-28",
  "gestational_week": 32,
  "hb_g_dl": 6.5,
  "anc_weight_kg": 44.0,
  "prior_anc_weight_kg": 43.2,
  "prior_visit_date": "2026-10-28",
  "ifa_compliant": false
}
```
- **Response (`200` `EvaluatedMeasurementDTO`):** `source_type: "MATERNAL"`, `measurement_id: null`. `Hb < 7.0` sets `PW_SEVERE_ANAEMIA` + `PW_EXPRESS_PHC` + `requires_express_lane: true`.

#### `POST /api/v1/clinical/evaluate-birth`
- **Allowed Roles:** `AWW`, `ASHA`, `SUPERVISOR`, `CDPO`, `PHC_MO`
- **Request Body (`NewbornBirthInput`):** (`birth_weight_kg 0.3..7.0`, `gestational_age_weeks 20..45`, non-future `delivery_date` -> `422` otherwise)
```json
{
  "pseudonym_id": "PS-GDC-NB01",
  "source_record_id": "UWIN-NB-001",
  "awc_id": "AWC-GDC-001",
  "village_lgd_code": "538401",
  "delivery_date": "2026-11-28",
  "birth_weight_kg": 1.65,
  "gestational_age_weeks": 34,
  "facility_id": "PHC-GDC-01"
}
```
- **Response (`200` `EvaluatedMeasurementDTO`):** `source_type: "BIRTH"`, `measurement_id: null`. Cutoffs: `< 1.5 kg` (`DAY1_VLBW_URGENT`), `< 1.8 kg` (`DAY1_FACILITY_CARE_LBW` + `SNCU_FACILITY_REFERRAL` + `requires_express_lane: true`), `< 2.5 kg` (`DAY1_LBW_WATCHLIST` + `HBNC_LBW_WATCHLIST`), `< 37 wk` (`DAY1_PRETERM`).

#### `POST /api/v1/clinical/appetite-test`
- **Allowed Roles:** `AWW`, `ASHA`, `SUPERVISOR`, `CDPO`, `PHC_MO`
- **Request Body (`AppetiteTestRequest`):** `{"weight_kg": 7.5, "age_months": 14.0, "consumed_g": 28.0}` (`weight_kg 0.3..60`, `age_months 0..72`, `consumed_g 0..500`)
- **Response (`200` `AppetiteTestResponse`):** `{"required_min_dose_g": 25.0, "passed": true}`

---

### 3.19 Tier 2 LightGBM + SHAP Priority Ranker (`/api/v1/ml`)

#### `POST /api/v1/ml/score`
- **Allowed Roles:** `AWW`, `SUPERVISOR`, `PHC_MO`, `CDPO`
- **Request Body (`ChildMlFeatures`):** (`sex_binary: 0 | 1`, `age_months 0..72`, `whz`/`waz`/`haz -10..10`, valid `pseudonym_id`)
```json
{
  "pseudonym_id": "PS-GDC-104A2B",
  "whz": -3.1,
  "waz": -2.8,
  "haz": -1.9,
  "age_months": 14.0,
  "sex_binary": 1,
  "whz_velocity_30d": -0.4,
  "weight_velocity_30d": -0.15,
  "consecutive_faltering_months": 2,
  "prior_missed_followups": 1,
  "prior_nrc_discharge_flag": 0,
  "birth_lbw_flag": 1,
  "maternal_anaemia_flag": 0,
  "is_migrant_flag": 1,
  "awc_quality_score": 82.0,
  "distance_to_phc_km": 14.2,
  "monsoon_season_flag": 0
}
```
- **Response (`200` `MlRankResult`):**
```json
{
  "pseudonym_id": "PS-GDC-104A2B",
  "priority_rank_score": 84.7,
  "referral_dropout_prob": 0.412,
  "shap_reasons": [
    "Low WHZ (-3.10 SD)",
    "Long distance to PHC (14.2 km)",
    "2 consecutive faltering months"
  ],
  "recommended_protocol_actions": [
    {
      "feature_key": "whz",
      "risk_driver": "Low weight-for-height SD indicating acute wasting risk",
      "action_code": "CMAM_MUAC_APPETITE_ASSESS",
      "protocol_action": "Conduct MUAC verification, appetite check, and EDNP/CMAM counselling per Poshan 2.0 SAM/MAM protocol",
      "responsible_role": "AWW / ANM",
      "sla_window": "Within 24h",
      "protocol_reference": "MoHFW / Mission Poshan 2.0",
      "advisory_only": true
    },
    {
      "feature_key": "distance_to_phc_km",
      "risk_driver": "High distance to facility or seasonal migration",
      "action_code": "OFFLINE_QR_PASSPORT_ESCORT",
      "protocol_action": "Issue offline QR continuity passport and arrange ASHA facility escort if danger signs appear",
      "responsible_role": "ASHA / Supervisor",
      "sla_window": "Priority / 48h",
      "protocol_reference": "MoHFW / Mission Poshan 2.0",
      "advisory_only": true
    },
    {
      "feature_key": "consecutive_faltering_months",
      "risk_driver": "Acute weight-for-height drop or growth faltering",
      "action_code": "AWW_BIWEEKLY_TRACKING_THR",
      "protocol_action": "Initiate bi-weekly weight/length tracking, feeding counselling, and THR compliance verification",
      "responsible_role": "AWW",
      "sla_window": "Bi-weekly",
      "protocol_reference": "MoHFW / Mission Poshan 2.0",
      "advisory_only": true
    }
  ],
  "model_version": "lgbm-gadchiroli-v1",
  "mode": "shadow_only"
}
```
- **Notes:** Architectural firewall: Tier 2 is strictly read-only metadata (`priority_rank_score`, `shap_reasons`, and deterministic `recommended_protocol_actions` mapped directly from `pred_contrib=True` TreeSHAP attributions with zero causal simulation / counterfactual risk-drop fabrication and `advisory_only: true`); when `TIER2_MODEL_ENABLED=off`, scores are `null` and `recommended_protocol_actions` is `[]`.

#### `POST /api/v1/ml/batch-score`
- **Allowed Roles:** `AWW`, `SUPERVISOR`, `PHC_MO`, `CDPO`
- **Request Body:** `list[ChildMlFeatures]` (`1..500` items -> `422` if empty or `> 500`)
- **Response (`200` `list[MlRankResult]`):** Sorted descending by `priority_rank_score`, including deterministic advisory-only `recommended_protocol_actions` per child.

#### `GET /api/v1/ml/model-info`
- **Allowed Roles:** `SUPERVISOR`, `PHC_MO`, `CDPO`, `DPO`
- **Response (`200` `MlModelInfo`):** `{"model_version": "...", "mode": "shadow_only", "feature_names": [...], "artifact_exists": true, "training_rows": ..., "training_seconds": ...}` *(Filesystem `artifact_path` is intentionally omitted for security; artifacts are verified against `.sha256` sidecars at startup.)*

#### `GET /api/v1/ml/evaluation-metrics`
- **Allowed Roles:** `SUPERVISOR`, `CDPO`, `DPO`
- **Response (`200` `MlEvaluationMetricsResponse`):** Held-out deterministic LightGBM precision, recall, F1, and PR-AUC vs Tier-1 WHZ baseline (`deterioration_*`, `dropout_*`, `tier1_baseline_*`), without exposing `artifact_path`.

#### `POST /api/v1/ml/toggle-mode`
- **Allowed Roles:** `CDPO`, `DPO`
- **Request Body (`MlToggleModeRequest`):** `{"mode": "off" | "shadow_only" | "active"}`
- **Response (`200` `MlToggleModeResponse`):** Updates runtime Tier 2 ML mode with tamper-evident audit logging (`ML_TOGGLE_MODE`).

---

### 3.20 Bhashini Multilingual Voice Triage (`/api/v1/voice`)

#### `GET /api/v1/voice/supported-languages`
- **Allowed Roles:** Any authenticated role (`AWW`, `ASHA`, `SUPERVISOR`, `CDPO`, `PHC_MO`, `DPO`)
- **Response (`200`):**
```json
[
  {"code": "mr", "name": "Marathi"},
  {"code": "hi", "name": "Hindi"},
  {"code": "gon", "name": "Gondi"},
  {"code": "en", "name": "English"}
]
```

#### `POST /api/v1/voice/triage`
- **Allowed Roles:** `AWW`, `ASHA`, `SUPERVISOR`, `PHC_MO`
- **Request Body (`VoiceTriageRequest`):** (`transcript_text` max 4000 chars non-blank, `audio_base64` max 7_000_000 chars)
```json
{
  "pseudonym_id": "PS-GDC-104A2B",
  "awc_id": "AWC-GDC-001",
  "language": "mr",
  "transcript_text": "बाळाचे वजन 6.8 किलो उंची 74 सेमी आणि पायावर सूज आहे",
  "audio_base64": null
}
```
- **Response (`200` `VoiceTriageResponse`):**
```json
{
  "pseudonym_id": "PS-GDC-104A2B",
  "language": "mr",
  "mode": "offline_fallback",
  "normalized_english_text": "weight=6.8kg; height=74.0cm; oedema=+",
  "extracted_measurements": {
    "weight_kg": 6.8,
    "height_cm": 74.0,
    "oedema_grade": "+"
  },
  "extracted_danger_signs": [],
  "spoken_guidance_text": "तात्काळ चेतावणी: बाळामध्ये सूज किंवा धोक्याची लक्षणे आहेत. कृपया त्वरित PHC किंवा NRC येथे संदर्भित करा.",
  "audio_base64": null
}
```
- **Notes:** Never fails when Bhashini cloud credentials are absent — falls back deterministically to `mode: "offline_fallback"` across `mr`, `hi`, `gon`, and `en`.

---

### 3.21 Notification Firewall, Digest Queue & Templates (`/api/v1/webhooks`, `/api/v1/notifications`)

#### `GET /api/v1/webhooks/templates`
- **Allowed Roles:** Any authenticated role (`AWW`, `ASHA`, `SUPERVISOR`, `CDPO`, `PHC_MO`, `DPO`)
- **Response (`200`):**
```json
{
  "EXPRESS_SAM_REFERRAL": ["en", "gon", "hi", "mr"],
  "DAY1_LBW_HBNC": ["en", "gon", "hi", "mr"],
  "PW_SEVERE_ANAEMIA": ["en", "gon", "hi", "mr"],
  "POST_DISCHARGE_FOLLOWUP": ["en", "gon", "hi", "mr"],
  "REMEASURE_QUALITY_ALERT": ["en", "gon", "hi", "mr"]
}
```

#### `POST /api/v1/webhooks/dispatch-safe`
- **Allowed Roles:** `AWW`, `ASHA`, `SUPERVISOR`, `CDPO`, `PHC_MO`
- **Request Body (`SafeNotificationPayload` — `extra="forbid"`):**
```json
{
  "pseudonym_id": "PS-GDC-104A2B",
  "template_code": "EXPRESS_SAM_REFERRAL",
  "language": "mr",
  "urgency": "EXPRESS",
  "awc_name": "AWC-GDC-001",
  "village_name": "Bhamragad",
  "visit_window": "Within 2 hours",
  "action_summary": "Refer to PHC-GDC-01",
  "deep_link": null,
  "sla_deadline": "2026-11-28T12:45:00Z",
  "recipient_user_id": "demo-phc-01",
  "channel_preference": "SMS"
}
```
- **Response (`200`):**
```json
{
  "notif_id": "notif-e4c19a08b221",
  "pseudonym_id": "PS-GDC-104A2B",
  "template_code": "EXPRESS_SAM_REFERRAL",
  "language": "mr",
  "urgency": "EXPRESS",
  "rendered_body": "...",
  "delivery_status": "MOCK_SENT",
  "dispatched_at": "2026-11-28T10:55:00Z"
}
```
- **Notes:** Rejects unknown extra fields (`child_name`, `mother_name`, `phone`, `abha`) OR PII strings/phone patterns in `rendered_body` with `422` (`PiiFirewallError`). Enforces `ROUTINE_DAILY_CAP` (excess `ROUTINE` alerts persist as `delivery_status: "DIGEST_QUEUED"`; non-critical Express-Lane overflow `#6+` persists with `urgency: "OVERFLOW_DIGEST"`, `delivery_status: "DIGEST_QUEUED"`; `EXPRESS`, `OTP`, and life-threatening emergencies bypass caps immediately).

#### `POST /api/v1/notifications/flush-digest`
- **Allowed Roles:** All 6 roles (`AWW`, `ASHA`, `PHC_MO` may only flush their own queue -> `403` on another `recipient_user_id`; `SUPERVISOR`, `CDPO`, `DPO` may flush all queues or pass `recipient_user_id`)
- **Query / JSON Body Parameters (`FlushDigestRequest` — optional):**
  - `recipient_user_id` (`string | null`, optional filter)
  - `dry_run` (`boolean`, default `false` — preview consolidated summaries without mutating `notification_logs`)
- **Response (`200` `DigestFlushResponse`):**
```json
{
  "flushed_groups": 1,
  "bundled_notifications_count": 2,
  "summary_messages_sent": 1,
  "dry_run": false,
  "summaries": [
    {
      "recipient_user_id": "demo-phc-01",
      "recipient_role": "PHC_MO",
      "channel": "SMS",
      "locale": "mr",
      "overflow_count": 1,
      "routine_count": 1,
      "bundled_count": 2,
      "pseudonym_ids": ["PS-GDC-104A2B", "PS-GDC-209C4D"],
      "summary_notif_id": "digest-9a41c8e201f3",
      "delivery_status": "MOCK_SENT",
      "rendered_summary": "PoshanSetu संकलन: 1 प्राधान्य ओव्हरफ्लो प्रकरणे व 1 नियमित सूचना प्रलंबित (IDs: PS-GDC-104A2B, PS-GDC-209C4D)..."
    }
  ]
}
```
- **Notes:** Bundles all `DIGEST_QUEUED` rows (`OVERFLOW_DIGEST` + `ROUTINE`) per `(recipient_user_id, recipient_role, channel)` into 1 localized zero-PII `DIGEST_SUMMARY` message (`delivery_status: "DIGEST_SENT"` on bundled items). Life-threatening emergencies (`PW_SEVERE_ANAEMIA`, `DAY1_VLBW_URGENT`, `POST_DISCHARGE_RELAPSE`, `++`/`+++` oedema, `+` oedema with danger signs, failed appetite test, or acute danger signs like `CONVULSIONS`/`LETHARGY`) ALWAYS bypass `MO_DAILY_URGENT_CAP` (`is_overflow_queue: false`, immediate `EXPRESS` alert).

#### `POST /api/v1/webhooks/notifications`
- **Allowed Roles:** `AWW`, `ASHA`, `SUPERVISOR`, `CDPO`, `PHC_MO`
- **Request Body (`NotificationWebhookRequest`):** `{"notif_id": "notif-...", "event": "SENT" | "DELIVERED" | "FAILED" | "CLICKED", "event_timestamp": null}`
- **Response (`200` `NotificationWebhookResponse`):** Updates `delivery_status` and `sent_at` / `delivered_at` / `clicked_at` on `clinical_core.notification_logs` (`404` if `notif_id` is missing).

---

### 3.22 District Analytics & Supply Forecast (`/api/v1/analytics`)

#### `GET /api/v1/analytics/district-summary`
- **Allowed Roles:** `CDPO`, `DPO`
- **Response (`200` `DistrictSummaryKPI`):**
```json
{
  "computed_at": "2026-11-28T11:00:00Z",
  "district_id": "GDC",
  "total_children": 6000,
  "total_measurements": 22100,
  "valid_measurements": 20850,
  "biv_flagged_count": 320,
  "sam_count": 720,
  "mam_count": 1950,
  "wasting_pct": 29.8,
  "severe_wasting_pct": 16.4,
  "express_lane_count": 112,
  "lbw_watchlist_count": 210,
  "pw_severe_anaemia_count": 18,
  "mean_awc_quality_score": 84.15,
  "scale_drift_alerts": 2,
  "digit_heaping_alerts": 5
}
```

#### `GET /api/v1/analytics/supply-forecast`
- **Allowed Roles:** `SUPERVISOR`, `CDPO`, `DPO`
- **Response (`200` `list[BlockSupplyForecast]`):** Unsuppressed integer counts per block for internal procurement (`rutf_sachets_30d`, `f75_f100_packets_30d`, `ifa_tablets_30d`, `current_rutf_stock`, `current_ifa_stock`, `rutf_days_of_stock`, `ifa_days_of_stock`, `rutf_stockout_alert`, `ifa_stockout_alert`, `weekly_thr_packets`, `weekly_ifa_doses`, `weekly_ors_zinc_kits`, `nrc_bed_utilization_pct`).
```json
[
  {
    "block_id": "GDC-BLK-01",
    "block_name": "Gadchiroli",
    "uncomplicated_sam_count": 14,
    "complicated_sam_count": 3,
    "anaemic_pw_count": 6,
    "rutf_sachets_30d": 1050,
    "f75_f100_packets_30d": 120,
    "ifa_tablets_30d": 210,
    "current_rutf_stock": 350,
    "current_ifa_stock": 77,
    "rutf_days_of_stock": 10.0,
    "ifa_days_of_stock": 11.0,
    "rutf_stockout_alert": true,
    "ifa_stockout_alert": true,
    "weekly_thr_packets": 98,
    "weekly_ifa_doses": 49,
    "weekly_ors_zinc_kits": 17,
    "nrc_bed_utilization_pct": 30.0
  }
]
```

#### `GET /api/v1/analytics/supply-forecast/suppressed`
- **Allowed Roles:** `CDPO`, `DPO`
- **Response (`200`):** Same objects as `/supply-forecast`, except `uncomplicated_sam_count`, `complicated_sam_count`, `anaemic_pw_count`, and all derived supply columns (`rutf_sachets_30d`, `f75_f100_packets_30d`, `ifa_tablets_30d`, `current_*`, `*_days_of_stock`, `weekly_*`, `nrc_bed_utilization_pct`) are masked to **`"<5"`** whenever their underlying caseload cell is suppressed.

#### `GET /api/v1/analytics/nfhs-benchmarks`
- **Allowed Roles:** `CDPO`, `DPO`
- **Response (`200` `NfhsBenchmarksResponse`):** Compares live district/scoped wasting and severe wasting prevalence against NFHS-5 Gadchiroli (`30.0%` / `16.5%`), Maharashtra, and India baselines.

#### `GET /api/v1/analytics/random-audit-sample`
- **Allowed Roles:** `SUPERVISOR`, `CDPO`, `DPO`
- **Query Parameters:** `sample_size` (`1..50`, default `10`), `block_id` (`string | null`, optional)
- **Response (`200` `RandomAuditSampleResponse`):** Randomized zero-PII sample of children whose latest measurement is `VALID` + `ROUTINE_AWC` (`["NORMAL"]`) with zero quality flags and no open cases, for false-negative clinical audits.

#### `GET /api/v1/analytics/cross-portal-dropoffs`
- **Allowed Roles:** Any authenticated domain role (`AWW`, `ASHA`, `SUPERVISOR`, `CDPO`, `PHC_MO`, `DPO`)
- **Query Parameters:** `awc_id` (`string | null`, optional)
- **Response (`200` `CrossPortalConvergenceResponse`):** Reconciles high-risk RCH/U-WIN maternal (`hb_g_dl < 9.0` / `RCH_ANC_SEVERE_ANAEMIA` / `RCH_ANC_HIGH_RISK`) and newborn (`birth_weight_kg < 2.5` / `gestational_weeks < 37` / `RCH_DELIVERY_LBW` / `RCH_DELIVERY_PRETERM`) events against AWC visit logs to surface `>14`-day silent drop-offs ranked by `convergence_urgency_score` (`0.0–100.0`, combining >14d clinical acuity + read-only LightGBM `referral_dropout_prob` + `pred_contrib=True` TreeSHAP `shap_reasons`, `advisory_only: true`).

#### `POST /api/v1/analytics/cross-portal-dropoffs/reconcile`
- **Allowed Roles:** Any authenticated domain role (`AWW`, `ASHA`, `SUPERVISOR`, `CDPO`, `PHC_MO`, `DPO`)
- **Request Body (`CrossPortalReconcileRequest`):** `{ "rch_events": RchSharedEvent[], "awc_visits": AwcVisitRecord[], "reference_date": "YYYY-MM-DD" | null }`
- **Response (`200` `CrossPortalConvergenceResponse`):** Deterministic reconciliation + read-only LightGBM/TreeSHAP urgency ranking over the submitted RCH and AWC records.

---

### 3.23 Demo Harness & Mock SMS Viewer (`/api/v1/demo` — `ENV=demo` Only)

> All 5 endpoints below return **`404 Not Found`** when `ENV=production`.

#### `POST /api/v1/demo/switch-role`
- **Allowed Roles:** Public (when `ENV=demo`)
- **Request Body (`DemoSwitchRoleRequest`):**
```json
{
  "role": "PHC_MO",
  "scope_id": "PHC-GDC-01"
}
```
- **Response (`200` `DemoSwitchRoleResponse`):**
```json
{
  "access_token": "eyJhbGciOiJIUzI1NiIs...",
  "token_type": "bearer",
  "principal": {
    "user_id": "demo-phc-01",
    "role": "PHC_MO",
    "awc_id": null,
    "village_lgd_code": null,
    "sector_id": null,
    "block_id": null,
    "phc_id": "PHC-GDC-01",
    "district_id": null
  },
  "now_utc": "2026-11-28T11:00:00+00:00"
}
```

#### `POST /api/v1/demo/time-warp`
- **Allowed Roles:** Public (when `ENV=demo`; requires `DEMO_TIME_WARP=true` for clock offset to apply)
- **Request Body (`DemoTimeWarpRequest`):**
```json
{
  "preset": "+2h",
  "delta_hours": null
}
```
  *(Valid `preset`: `"+2h"`, `"+48h"`, `"+7d"`, or supply positive float `delta_hours`)*
- **Response (`200` `DemoTimeWarpResponse`):**
```json
{
  "previous_now_utc": "2026-11-28T11:00:00+00:00",
  "new_now_utc": "2026-11-28T13:00:00+00:00",
  "offset_seconds": 7200,
  "triggered_escalations": [
    {
      "case_id": "CASE-8812AB34",
      "escalation_level": 2,
      "owner_role": "CDPO"
    }
  ],
  "overdue_post_discharge_tasks": [],
  "expired_handovers": 0,
  "flagged_awws": []
}
```
- **Side Effects:** Advances virtual clock across FastAPI + JWT validation, immediately runs the SLA watchdog + handover 72h anti-collusion check, and dispatches alerts.

#### `POST /api/v1/demo/reset`
- **Allowed Roles:** Public (when `ENV=demo`)
- **Request Body:** None
- **Response (`200` `DemoResetResponse`):**
```json
{
  "status": "reset_complete",
  "now_utc": "2026-11-28T11:05:00+00:00",
  "offset_seconds": 0,
  "seed_hook_invoked": true
}
```
- **Side Effects:** Resets virtual clock offset to `0`, clears MO daily cap & OTP stores, and re-runs `seed_gadchiroli(reset=True)`.

#### `GET /api/v1/demo/mock-sms-outbox`
- **Allowed Roles:** Public (when `ENV=demo`)
- **Response (`200`):**
```json
{
  "module": "mock-sms-outbox",
  "status": "ok",
  "messages": [
    {
      "notif_id": "notif-e4c19a08b221",
      "recipient_user_id": "demo-phc-01",
      "beneficiary_pseudonym_id": "PS-GDC-104A2B",
      "channel": "SMS",
      "template_key": "EXPRESS_SAM_REFERRAL",
      "locale": "mr",
      "urgency": "EXPRESS",
      "rendered_body": "...",
      "delivery_status": "MOCK_SENT",
      "created_at": "2026-11-28T10:55:00Z"
    }
  ]
}
```
- **Notes:** Combines Redis/local live mock previews (including `otp_code` / `masked_body` in demo mode) with the latest 50 rows from `clinical_core.notification_logs`. Never contains child name, mother name, or phone PII.

---

### 3.24 Module Readiness Probes (`22` `/*/status` Endpoints)

Every module exposes a standardized `{"status": "ok", "module": "<name>"}` readiness probe:

| Method | Path | Allowed Roles | Module Payload |
| :--- | :--- | :--- | :--- |
| `GET` | `/api/v1/auth/status` | Any authenticated role | `{"status": "ok", "module": "auth"}` |
| `GET` | `/api/v1/sync/status` | Any authenticated role | `{"status": "ok", "module": "sync"}` |
| `GET` | `/api/v1/identity/status` | Any authenticated role | `{"status": "ok", "module": "identity"}` |
| `GET` | `/api/v1/splink/status` | Any authenticated role | `{"status": "ok", "module": "splink"}` |
| `GET` | `/api/v1/consent/status` | Any authenticated role | `{"status": "ok", "module": "consent"}` |
| `GET` | `/api/v1/fhir/status` | Any authenticated role | `{"status": "ok", "module": "fhir"}` |
| `GET` | `/api/v1/cases/status` | Any authenticated role | `{"status": "ok", "module": "cases"}` |
| `GET` | `/api/v1/phc/status` | Any authenticated role | `{"status": "ok", "module": "phc"}` |
| `GET` | `/api/v1/cdpo/status` | Any authenticated role | `{"status": "ok", "module": "cdpo"}` |
| `GET` | `/api/v1/qr/status` | Any authenticated role | `{"status": "ok", "module": "qr"}` |
| `GET` | `/api/v1/handovers/status` | Any authenticated role | `{"status": "ok", "module": "handovers"}` |
| `GET` | `/api/v1/ack/status` | Any authenticated role | `{"status": "ok", "module": "ack"}` |
| `GET` | `/api/v1/audit/status` | Any authenticated role | `{"status": "ok", "module": "audit"}` |
| `GET` | `/api/v1/ingest/status` | Any authenticated role | `{"status": "ok", "module": "ingestion"}` |
| `GET` | `/api/v1/measurements/status` | Any authenticated role | `{"status": "ok", "module": "measurements"}` |
| `GET` | `/api/v1/quality/status` | Any authenticated role | `{"status": "ok", "module": "quality"}` |
| `GET` | `/api/v1/clinical/status` | Any authenticated role | `{"status": "ok", "module": "clinical"}` |
| `GET` | `/api/v1/ml/status` | Any authenticated role | `{"status": "ok", "module": "ml_ranker"}` |
| `GET` | `/api/v1/voice/status` | Any authenticated role | `{"status": "ok", "module": "voice"}` |
| `GET` | `/api/v1/webhooks/status` | Any authenticated role | `{"status": "ok", "module": "notifications"}` |
| `GET` | `/api/v1/analytics/status` | Any authenticated role | `{"status": "ok", "module": "analytics"}` |
| `GET` | `/api/v1/demo/status` | Public (`ENV=demo` only; `404` otherwise) | `{"status": "ok", "module": "demo"}` |

---

## 4. Locked Enums & End-to-End Storyboard Flow Recipes

### 4.1 Locked Backend String Enums (`backend/app/shared/enums.py`)

| Enum | Exact String Values |
| :--- | :--- |
| `Role` | `"AWW"`, `"ASHA"`, `"SUPERVISOR"`, `"CDPO"`, `"PHC_MO"`, `"DPO"` |
| `QualityStatus` | `"VALID"`, `"FLAGGED_STRUCTURAL"`, `"FLAGGED_BIV"`, `"FLAGGED_LONGITUDINAL"` |
| `BivRootCause` | `"SUSPECT_HEIGHT"`, `"SUSPECT_WEIGHT"`, `"SUSPECT_DOB_AGE"`, `"SUSPECT_MULTIPLE"` |
| `ClinicalFlag` | `"NORMAL"`, `"MAM"`, `"SAM_UNCOMPLICATED"`, `"SAM_COMPLICATED"`, `"SUW"`, `"MUW"`, `"STUNTED"`, `"FALTERING_WEIGHT_2M"`, `"ACUTE_WHZ_DROP"`, `"STAGNANT_MAM"`, `"DAY1_LBW_WATCHLIST"`, `"DAY1_FACILITY_CARE_LBW"`, `"DAY1_VLBW_URGENT"`, `"DAY1_PRETERM"`, `"PW_ANAEMIA"`, `"PW_SEVERE_ANAEMIA"`, `"PW_POOR_GWG"`, `"POST_DISCHARGE_RELAPSE"` |
| `CaseStatus` | `"FLAGGED"`, `"PENDING_REMEASURE"`, `"CONFIRMED_CASE"`, `"REFERRED"`, `"ARRIVED_VERIFIED"`, `"IN_NRC_CARE"`, `"IN_FOLLOWUP"`, `"POST_DISCHARGE_FOLLOWUP"`, `"CLOSED_RECOVERED"`, `"CLOSED_WITH_PROOF"`, `"CLOSED_FALSE_POSITIVE"`, `"CLOSED_MIGRATED_OUT"`, `"CLOSED_DIED"` |
| `ClosureOutcome` | `"RECOVERED_AT_AWC"`, `"NRC_DISCHARGED_RECOVERED"`, `"PHC_OUTPATIENT_TREATED"`, `"FAMILY_REFUSED_COUNSELLED"`, `"FALSE_POSITIVE_REMEASURED"`, `"MIGRATED_OUT"`, `"DIED"` |
| `HandoverStatus` | `"PENDING_BENEFICIARY_ACK"`, `"VERIFIED_COMPLETED"`, `"VERIFIED_BY_ASHA_COSIGN"`, `"DISPUTED"`, `"EXPIRED_UNCONFIRMED"` |
| `QrPayloadType` | `"C"` (Child Card), `"B"` (THR Batch), `"R"` (Referral Slip) |
| `ConsentPurpose` | `"phc_referral_sharing"`, `"abdm_record_sync"`, `"sms_notifications"` |
| `UrgencyTier` | `"EXPRESS"`, `"ROUTINE"`, `"OTP"` |
| `EvaluationSourceType` | `"MEASUREMENT"`, `"MATERNAL"`, `"BIRTH"` |
| `MeasurementSource` | `"POSHAN_EXPORT"`, `"REMEASURE"`, `"REGISTER"` |
| `CareLevel` | `"ROUTINE_AWC"`, `"MAM_SUW_MONITORING"`, `"AT_RISK_EARLY_WARNING"`, `"SAM_UNCOMPLICATED_AWC_PHC"`, `"EXPRESS_LANE_NRC"`, `"HBNC_LBW_WATCHLIST"`, `"SNCU_FACILITY_REFERRAL"`, `"PW_ROUTINE_JOINT"`, `"PW_EXPRESS_PHC"` |

---

### 4.2 End-to-End Call Recipes (5 Storyboard Flows)

1. **Flow 1 — Ingestion / Measurement -> Quality Guardian -> Clinical Tier 1 + ML Tier 2 -> Case Created**
   1. `(Optional Auth)` `POST /api/v1/demo/switch-role` `{"role": "SUPERVISOR", "scope_id": "GDC-SEC-01"}` -> save `access_token`.
   2. `POST /api/v1/ingest/poshan-csv` (`multipart/form-data`, `file`) -> returns `batch_id` + `evaluations[]` (with `pseudonym_id`, `quality_status`, `tier1_flags`, `ml_priority_score`, `shap_reasons`).
   3. Alternatively for single-child voice capture: `POST /api/v1/voice/triage` -> prefill form -> `POST /api/v1/quality/evaluate` -> `POST /api/v1/clinical/evaluate` -> `POST /api/v1/ml/score`.
   4. View created/escalated cases: `GET /api/v1/phc/inbox` -> pick `case_id` -> `GET /api/v1/cases/{case_id}`.

2. **Flow 2 — Migrant Duplicate -> Splink Queue -> Supervisor Resolve + DPDP OTP / Offline Witness Consent**
   1. As `SUPERVISOR`: `POST /api/v1/splink/run` `{"include_mother_child": true}` (or `GET /api/v1/splink/queue?status=PENDING`) -> obtain `review_id`, `left_pseudonym_id`, `right_pseudonym_id`.
   2. Resolve pair: `POST /api/v1/splink/{review_id}/resolve` `{"decision": "CONFIRMED_MERGE", "canonical_pseudonym_id": "<left_pseudonym_id>"}`.
   3. Capture DPDP consent for the canonical `pseudonym_id`:
      - Online OTP: `POST /api/v1/consent/initiate-otp` (read `debug_otp` in demo mode or from `/demo/mock-sms-outbox`) -> `POST /api/v1/consent/verify` `{"pseudonym_id": "...", "otp": "..."}` -> saves `consent_id`.
      - Offline Witness: `POST /api/v1/consent/offline-witness` with `verbal_affirmation: true` + `signature_payload_b64` -> saves `consent_id`.
   4. Revocation test (Live Gate): `POST /api/v1/consent/{consent_id}/revoke` -> verify `GET /api/v1/identity/beneficiaries/{pseudonym_id}` as `PHC_MO` returns `consent_active: false` (`REDACTED`), and `GET /api/v1/fhir/cases/{case_id}/referral-bundle` returns `403`.

3. **Flow 3 — Express Lane -> PHC MO Inbox -> QR Arrival Verify -> FHIR R4 Modal -> NRC Discharge + Day 15–60 Relapse**
   1. Switch to `PHC_MO` (`POST /api/v1/demo/switch-role`) -> `GET /api/v1/phc/inbox` -> read `express_lane[]`, `same_day_overflow[]`, `daily_cap_used` / `daily_cap_limit`.
   2. Acknowledge SLA: `POST /api/v1/cases/{case_id}/acknowledge` `{"transition_key": "..."}` (stops 2h escalation; or run `POST /api/v1/demo/time-warp` `{"preset": "+2h"}` before acknowledging to demo L2 CDPO escalation).
   3. Fetch slip QR (as `AWW`/`SUPERVISOR`) via `GET /api/v1/cases/{case_id}/referral-qr` -> at PHC, call `POST /api/v1/cases/{case_id}/verify-arrival` `{"qr_payload": "<qr_payload>"}` -> transitions to `ARRIVED_VERIFIED`.
   4. Inspect FHIR R4B modal (with active consent): `GET /api/v1/fhir/cases/{case_id}/referral-bundle`.
   5. Admit to NRC: `POST /api/v1/cases/{case_id}/transition` `{"to_status": "IN_NRC_CARE", "admission_weight_kg": 6.8}`.
   6. Discharge: `POST /api/v1/cases/{case_id}/discharge` `{"admission_weight_kg": 6.8, "discharge_weight_kg": 7.9}` -> transitions to `POST_DISCHARGE_FOLLOWUP` and spawns Day 15/30/45/60 tasks.
   7. Inspect timeline: `GET /api/v1/cases/{case_id}/post-discharge-timeline` -> record Day 15 check via `POST /api/v1/cases/{case_id}/post-discharge-followup` (drop `weight_kg` below `discharge_weight_kg` to trigger `relapse_detected: true` -> Express Lane!).
   8. Terminal closure (with proof): `POST /api/v1/cases/{case_id}/close` `{"closure_outcome": "RECOVERED_AT_AWC", "closure_proof": {"measurement_id": "<valid_meas_id>"}}`.

4. **Flow 4 — DPO Governance -> Small-Cell Suppression -> NDGFP CSV/JSON Export -> Live Audit Chain Verify**
   1. Switch to `DPO` (`POST /api/v1/demo/switch-role` `{"role": "DPO", "scope_id": "GDC"}`).
   2. District overview: `GET /api/v1/analytics/district-summary` + `GET /api/v1/analytics/supply-forecast/suppressed` + `GET /api/v1/quality/awc-scores`.
   3. NDGFP exports (treat `"<5"` cells as strings!):
      - Preview table: `GET /api/v1/governance/ndgfp-export?format=json`
      - Download CSV: `GET /api/v1/governance/ndgfp-export?format=csv`
   4. Tamper-evident audit check: `GET /api/v1/audit/verify` -> inspect `verified`, `records_checked`, `head_hash` (`tampered_at_seq`).

5. **Flow 5 — Single Child Unique QR Scan + Yes/No Fallback -> Anti-Ghost Ration Handover**
   1. Issue signed Child Card QR: `POST /api/v1/qr/sign-child-card` -> `qr_payload` (`PS:C:...`). *(Optional packet QR `/api/v1/qr/sign-batch` is no longer required at handover; `batch_id` is plain-text optional stock reference).*
   2. Verify scanned QR offline/online: `POST /api/v1/qr/verify`.
   3. Initiate handover (`AWW`): `POST /api/v1/handovers/initiate`:
      - **Yes (Child QR Present):** `{"pseudonym_id": "...", "awc_id": "AWC-GDC-001", "item_type": "THR_ENERGIZED_MIX", "child_qr_present": true, "child_qr_payload": "<PS:C:...>", "audio_played_flag": false}` -> `allowed_verification_paths` includes `OFFLINE_CANVAS`.
      - **No (Fallback):** `{"pseudonym_id": "...", "awc_id": "AWC-GDC-001", "item_type": "THR_ENERGIZED_MIX", "child_qr_present": false, "no_qr_reason": "CARD_LOST"}` -> sets `qr_reissue_recommended: true`, omits `OFFLINE_CANVAS` (`POST /api/v1/handovers/offline-confirm` and `HANDOVER_OFFLINE_CONFIRM` outbox return `409`), and returns `debug_otp` + `debug_ack_token`.
   4. Check `GET /api/v1/handovers/kpi` -> confirms `pending_ack` incremented while `verified_deliveries` has **NOT** incremented yet, and tracks `no_qr_rate_pct` / `no_qr_anomaly_alert`.
   5. Complete verification via permitted paths:
      - Caregiver SMS 1-Tap (`Public`): `GET /api/v1/ack/{debug_ack_token}` -> `POST /api/v1/ack/{debug_ack_token}` `{"choice": "CONFIRMED"}`.
      - OTP Confirm (`AWW`/`ASHA`): `POST /api/v1/handovers/{handover_id}/confirm-otp` `{"otp": "<debug_otp>"}`.
      - Offline Canvas (only when `child_qr_present: true`): queued via `POST /api/v1/sync/outbox` (`event_type: "HANDOVER_OFFLINE_CONFIRM"`) or directly `POST /api/v1/handovers/offline-confirm` (`409` if `child_qr_present: false`).
      - ASHA Co-Sign: `POST /api/v1/handovers/asha-cosign` (`child_qr_present: true` + `child_qr_payload`, OR `child_qr_present: false` + `no_qr_reason`).
   6. Re-check `GET /api/v1/handovers/kpi` -> `verified_deliveries` increments cleanly!

---

## 5. Frontend Contract Drift Audit — Zero Unresolved Drift (`frontend/src/api/` vs Live Backend)

> **Status:** **ZERO UNRESOLVED DRIFT** (`npm run typecheck` and `npm run build` both exit `0`; automated 103-route `test_security_role_matrix.py` passes against live PostgreSQL). Every discrepancy between [`frontend/src/api/client.ts`](../frontend/src/api/client.ts), [`frontend/src/api/types.ts`](../frontend/src/api/types.ts), [`frontend/src/api/mocks/index.ts`](../frontend/src/api/mocks/index.ts), and the live OpenAPI schema (`docs/openapi.json`) has been resolved:

### 5.1 Transport, Auth Lifecycle & HTTP Client Fixes (`frontend/src/api/client.ts`)
- **Full Auth Lifecycle (`login`, `refresh`, `logout`):** Exposes `apiClient.login(phoneOrLogin, mpin)`, `apiClient.refresh()`, `apiClient.logout()`, `getPrincipal()`, and `clearSession()` with `credentials: "include"` so rotating `poshan_refresh_token` `HttpOnly` cookies persist cleanly.
- **Single-Flight Silent `401` Refresh:** Concurrent authenticated requests receiving `401` (outside `/auth/login` and `/auth/refresh`) share a single in-flight `POST /api/v1/auth/refresh` promise, update the stored Bearer access token, and retry each request once; on refresh failure, session state is cleared and `ApiError(401, ...)` is thrown.
- **`VITE_ENV === "demo"` Header Gate:** `X-Dev-Role` and `X-Dev-Scope-Id` headers are NEVER sent over the wire in `live` mode unless `import.meta.env.VITE_ENV === "demo"` is explicitly true.
- **Typed `ApiError` & Response Parsing:** Exposes `status`, `code`, `detail`, `request_id`, `path`, and `retryAfterSeconds` (`Retry-After` on `429`), covering `400 / 401 / 403 / 404 / 409 / 413 / 422 / 429 / 500 / 503`. Automatically skips forcing `Content-Type: application/json` for `FormData` uploads and parses `text/csv`, `text/plain`, `application/fhir+json`, `application/json`, and `204`.

### 5.2 Exact Mock Routing & Complete Fixtures (`frontend/src/api/mocks/index.ts`)
- Replaced all broad `.startsWith(...)` catch-alls with strict method + path/regex matching covering all distinct endpoint shapes:
  - **Auth & Sync:** `POST /api/v1/auth/{login,refresh,logout}`, `GET /api/v1/auth/me`, `POST /api/v1/sync/outbox`
  - **Cases, PHC & CDPO:** `/api/v1/cases`, `/api/v1/phc/inbox`, `/api/v1/cases/{id}`, `/transition`, `/acknowledge`, `/discharge`, `/post-discharge-timeline`, `/post-discharge-followup`, `/close`, `/referral-qr`, `/verify-arrival`, `/cdpo/{shadow-mode,batch-triage}`
  - **QR, Handovers & Ack:** `/api/v1/qr/{sign-batch,sign-child-card,verify}`, `/api/v1/handovers`, `/initiate`, `/kpi`, `/{id}/confirm-otp`, `/offline-confirm`, `/asha-cosign`, `GET`/`POST /api/v1/ack/{token}`
  - **Identity, Splink, Consent & FHIR:** `/identity/mint`, `/identity/beneficiaries/{id}`, `/splink/{run,queue}`, `/splink/{id}/resolve`, `/consent/{initiate-otp,verify,offline-witness}`, `/consent/{id}/revoke`, `GET /consent/{id}`, `/fhir/cases/{id}/{referral-bundle,discharge-bundle}`, `POST /fhir/parse-rch-bundle`
  - **Dev B & Demo:** `/ingest/{poshan-csv,rch-uwin,register-bulk,batches,batches/{id}/receipt}`, `/measurements`, `/quality/{who-lms-bundle,evaluate,evaluate-batch,awc-scores,scale-drift-alerts}`, `/clinical/{evaluate,evaluate-maternal,evaluate-birth,appetite-test}`, `/ml/{score,batch-score,model-info,evaluation-metrics,toggle-mode}` (without `artifact_path`), `/voice/{supported-languages,triage}`, `/webhooks/{templates,dispatch-safe,notifications}`, `/notifications/flush-digest`, `/analytics/{district-summary,supply-forecast,supply-forecast/suppressed,nfhs-benchmarks,random-audit-sample}`, `/governance/ndgfp-export`, `/audit/verify`, `/demo/*`, `/health`, and all 22 `/*/status` probes.

### 5.3 Strict TypeScript Model Sync (`frontend/src/api/types.ts`)
- Implemented **required `view`-discriminated unions** across [`BeneficiaryDetailResponse`](../frontend/src/api/types.ts), [`CaseDetail`](../frontend/src/api/types.ts), [`CaseWorklistItem`](../frontend/src/api/types.ts), and [`SplinkQueueItem`](../frontend/src/api/types.ts) (`view: "named" | "pseudonymised" | "phc_consented"` and `view: "supervisor" | "pseudonymised"`), plus [`SplinkResolveResponse`](../frontend/src/api/types.ts) with `merged_duplicate_pseudonym_id` clearly JSDoc-separated from `canonical_pseudonym_id`, `next_cursor?: string | null` on paginated lists (`CaseListResponse`, `MeasurementListResponse`), `ApiErrorBody` (`code`, `detail`, `request_id`), `MintedBeneficiaryResult`, `MlModelInfo` (without `artifact_path`), `HealthStatusResponse`, `ModuleStatusResponse`, `AppetiteTestResponse`, `DispatchSafeResponse`, `NotificationDeliveryStatus`, `DigestGroupSummary`, `DigestFlushResponse`, `NoQrReason`, `HandoverInitiateRequest`, `HandoverOfflineConfirmRequest`, `HandoverAshaCosignRequest`, `HandoverEvent` (`child_qr_present`, `no_qr_reason`, `qr_reissue_recommended`, `allowed_verification_paths`), `HandoverKpiResponse` (`no_qr_handovers`, `no_qr_rate_pct`, `no_qr_anomaly_alert`), `WhoLmsBundleResponse`, and JSDoc-documented `QualityEvaluationResult` highlighting HTTP `200` `FLAGGED_*` branching.
- Preserved `SuppressedCount = number | "<5"`, `LocaleCode = "en" | "mr" | "hi" | "gon"`, and full interfaces for every domain DTO across all 6 portals.
