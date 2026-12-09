# Graph Report - PoshanSetu  (2026-12-09)

## Corpus Check
- 351 files · ~387,547 words
- Verdict: corpus is large enough that graph structure adds value.
- Unclassified: 26 file(s) not represented in the graph (top: (none) 11, .csv 11, .example 1)

## Summary
- 4273 nodes · 18134 edges · 127 communities (93 shown, 34 thin omitted)
- Extraction: 93% EXTRACTED · 7% INFERRED · 0% AMBIGUOUS · INFERRED: 1207 edges (avg confidence: 0.93)
- Token cost: 0 input · 0 output

## Graph Freshness
- Built from commit: `ce86dcc5`
- Run `git rev-parse HEAD` and compare to check if the graph is stale.
- Run `graphify update .` after code changes (no API cost).

## Community Hubs (Navigation)
- react
- Beneficiary
- Role
- test_notification_digest.py
- sqlalchemy
- types.ts
- ChildPages.tsx
- cases/schemas.py
- auth/service.py
- CitizenPages.tsx
- consent/service.py
- AshaHomePage.tsx
- 3.2 Authentication (`/api/v1/auth`)
- get_now
- SecurityIncident
- RationPages.tsx
- CentreReportPages.tsx
- QualityStatus
- .login
- auth/otp_store.py
- CaseRecord
- phase3Client.ts
- client.ts
- CdpoMorePages.tsx
- Principal
- sqlalchemy_dialects
- test_ml_ranker.py
- mocks/index.ts
- get_now
- App.tsx
- SupervisorPages.tsx
- stock/service.py
- CasePages.tsx
- AshaVisit
- BatchTriageToggleRequest
- phase4Client.ts
- test_phase4_voice_notif_analytics.py
- log_audit_event
- demo/service.py
- PoshanApiClient
- getMockFixture
- portalState.ts
- parser.py
- HandoverService
- .get_phc_inbox
- get_settings
- identity/router.py
- typing
- test_security_role_matrix.py
- cases/router.py
- post
- package.json
- run_benchmark.py
- layout.tsx
- test_security_remediation_c1_c7.py
- PoshanSetu — Complete Frontend API Contract & Integration Audit
- dispose_db_pool_between_tests
- analytics/router.py
- HandoverService
- splink_engine.py
- hmac
- get_now
- 3.8 Case Management & Strict FSM (`/api/v1/cases`)
- _resolve_checklist_context
- clinical/router.py
- AsyncSession
- GrowthTrajectoryCard.tsx
- CaseCloseRequest
- upsert_record
- 5.3 Strict TypeScript Model Sync (`frontend/src/api/types.ts`)
- .resend_otp
- create_access_token
- build_maternal_timeline
- compilerOptions
- _load_authorized_media
- dependencies
- autoTranslate.ts
- HandoverAckViewResponse
- handovers/router.py
- i18n/index.ts
- test_section5_cursor_pagination_role_views_splits_and_pinned_deps
- AncManagement.tsx
- FamilyDashboard.tsx
- HandoverInitiateRequest
- who_lms.py
- 3.12 Anti-Ghost Dual-Party Ration Handovers (`/api/v1/handovers`) — QR-First + Yes/No Fallback
- MigratedOut
- identity/schemas.py
- qr.py
- StockFlow
- .initiate_handover
- 3.22 District Analytics & Supply Forecast (`/api/v1/analytics`)
- useHold
- handovers/router.py
- splink_router.py
- suppress_table_rows
- IngestionBatch
- AwcQualityScore
- scripts
- CaseService
- NotificationLog
- _dispose_db_pool
- _dispose_db_pool
- _dispose_db_pool
- set_system_rls_context
- seed_gadchiroli.py
- cdpo/service.py
- README.md

## God Nodes (most connected - your core abstractions)
1. `get_now()` - 256 edges
2. `set_system_rls_context()` - 217 edges
3. `Role` - 169 edges
4. `log_audit_event()` - 166 edges
5. `apply_rls_context()` - 144 edges
6. `Icon()` - 130 edges
7. `Principal` - 127 edges
8. `Header()` - 115 edges
9. `LanguageSelect()` - 115 edges
10. `post()` - 111 edges

## Surprising Connections (you probably didn't know these)
- ``POST /api/v1/cases/{case_id}/acknowledge`` --references--> `CaseAcknowledgeRequest`  [INFERRED]
  docs/FRONTEND_API_CONTRACT.md → backend/app/cases/schemas.py
- ``POST /api/v1/cases/{case_id}/transition`` --references--> `CaseTransitionRequest`  [INFERRED]
  docs/FRONTEND_API_CONTRACT.md → backend/app/cases/schemas.py
- ``POST /api/v1/cases/{case_id}/verify-arrival`` --references--> `CaseVerifyArrivalRequest`  [INFERRED]
  docs/FRONTEND_API_CONTRACT.md → backend/app/cases/schemas.py
- `Role-Based Data Shaping Rules (`view` Discriminator Unions)` --references--> `ConsentGrant`  [INFERRED]
  docs/FRONTEND_API_CONTRACT.md → backend/app/identity/models.py
- ``POST /api/v1/ml/score`` --references--> `ChildMlFeatures`  [INFERRED]
  docs/FRONTEND_API_CONTRACT.md → backend/app/ml_ranker/features.py

## Import Cycles
- None detected.

## Communities (127 total, 34 thin omitted)

### Community 0 - "react"
Cohesion: 0.04
Nodes (108): phase3Client, getDoNowChecklist(), DoNowChecklistItem, badgeClasses(), DoNowChecklistCard(), toggleItem(), DoNowChecklistCardProps, formatSummary() (+100 more)

### Community 1 - "Beneficiary"
Cohesion: 0.09
Nodes (36): compute_phonetic_surname(), encrypt_pii(), _get_fernet(), hmac_abha(), mask_aadhaar_last4(), mask_abha_display(), move_to_lactating(), MoveToLactatingResponse (+28 more)

### Community 2 - "Role"
Cohesion: 0.08
Nodes (36): AuthSession, SyncProcessedEvent, User, hash_mpin(), verify_mpin(), close_async_redis(), _lifespan(), MlRiskScore (+28 more)

### Community 3 - "test_notification_digest.py"
Cohesion: 0.05
Nodes (46): CaseIntakeService, build_nightly_worklists(), run_build_nightly_worklists(), run_missed_anc_watchdog(), run_sla_watchdog(), run_spawn_post_discharge_tasks(), _run_with_db(), sla_watchdog() (+38 more)

### Community 4 - "sqlalchemy"
Cohesion: 0.08
Nodes (30): upgrade(), AdolescentAssessment, AwcDailyStatus, AwcDailyTrack, AuthorizedNominee, BeneficiaryAuthAccount, BeneficiaryKycFrs, FamilyRegistrationRequest (+22 more)

### Community 5 - "types.ts"
Cohesion: 0.02
Nodes (98): `POST /api/v1/webhooks/notifications`, AcknowledgementAssuranceLevel, AncInterventionHistoryItem, AntiCollusionIndicator, AntiCollusionIndicatorCode, AppetiteTestResponse, AuditVerifyResult, AwcVisitRecord (+90 more)

### Community 6 - "ChildPages.tsx"
Cohesion: 0.10
Nodes (36): apiClient, getBeneficiaryImmunizations(), seedImmunizationSchedule(), upsertImmunizationRecord(), CaseListResponse, Tone, HoldButton(), CHILD (+28 more)

### Community 7 - "cases/schemas.py"
Cohesion: 0.14
Nodes (25): CaseDischargeService, CaseAcknowledgeRequest, CaseCmamExitRequest, CaseDischargeRequest, CaseEscortRequest, CaseListResponse, CaseNamedListItem, CaseNamedResponse (+17 more)

### Community 8 - "auth/service.py"
Cohesion: 0.11
Nodes (37): auth_status(), forgot_mpin_initiate(), login(), logout(), process_sync_outbox(), refresh(), resend_otp(), reset_mpin() (+29 more)

### Community 9 - "CitizenPages.tsx"
Cohesion: 0.08
Nodes (33): CATEGORIES, CENTRES, eddFromWeek(), FAMILY_TABS, submitTicket(), FamilyRegisterPage(), isChild(), RegField() (+25 more)

### Community 10 - "consent/service.py"
Cohesion: 0.05
Nodes (55): consent_status(), get_consent_history(), initiate_otp(), offline_witness(), renew_consent(), revoke_consent(), verify_otp(), ConsentGrantResponse (+47 more)

### Community 11 - "AshaHomePage.tsx"
Cohesion: 0.13
Nodes (17): CaseWorklistItem, PostDischargeTimelineResponse, OnlinePill(), useOnline(), AshaHomePage(), AshaTab, PostNrcEntry, QuickAction() (+9 more)

### Community 12 - "3.2 Authentication (`/api/v1/auth`)"
Cohesion: 0.40
Nodes (5): 3.2 Authentication (`/api/v1/auth`), `GET /api/v1/auth/me`, `POST /api/v1/auth/login`, `POST /api/v1/auth/logout`, `POST /api/v1/auth/refresh`

### Community 13 - "get_now"
Cohesion: 0.13
Nodes (33): HomeVisit, approve_registration_request(), create_home_visit(), get_centre_status(), get_daily_track(), list_home_visits(), list_registration_requests(), list_women_and_adolescents() (+25 more)

### Community 14 - "SecurityIncident"
Cohesion: 0.09
Nodes (22): verify_audit_chain(), AuditLog, SecurityIncident, SystemRuntimeConfig, build_ndgfp_export(), audit_status(), audit_verify(), create_incident() (+14 more)

### Community 15 - "RationPages.tsx"
Cohesion: 0.05
Nodes (41): ConsentGrantsPayload, ConsentHistoryResponse, HandoverEvent, HandoverInitiateResponse, HandoverStatus, InitiateOtpResponse, NoQrReason, QrChildCardSignResponse (+33 more)

### Community 16 - "CentreReportPages.tsx"
Cohesion: 0.11
Nodes (31): QualityScoreRow, growthStatus(), WeightChart(), CentreMonth, CentreReportListPage(), CentreReportPage(), save(), CompareCentresPage() (+23 more)

### Community 17 - "QualityStatus"
Cohesion: 0.06
Nodes (34): compute_district_summary(), DistrictSummaryKPI, BivAssessment, check_biv(), AwcQualityScoreResult, compute_awc_quality_scores(), _get_attr(), evaluate_measurement_quality() (+26 more)

### Community 18 - ".login"
Cohesion: 0.14
Nodes (14): send_otp_sms(), initiate_mobile_update(), me(), update_me(), verify_mobile_update(), PrincipalWithPrefs, derive_offline_verifier(), generate_refresh_token() (+6 more)

### Community 19 - "auth/otp_store.py"
Cohesion: 0.11
Nodes (16): OtpChallenge, AuthOtpStore, consume_db_otp_challenge(), hash_phone_identifier(), load_db_otp_challenge(), persist_db_otp_challenge(), _write(), record_db_otp_failed_attempt() (+8 more)

### Community 20 - "CaseRecord"
Cohesion: 0.20
Nodes (15): CaseRecord, MeasurementReadOnly, PostDischargeTask, build_discharge_bundle(), _build_loinc_observation(), _build_patient_resource(), build_referral_bundle(), _build_zscore_components() (+7 more)

### Community 21 - "phase3Client.ts"
Cohesion: 0.06
Nodes (61): handlePhase3Mock(), MOCK_LOW_STOCK_THRESHOLDS, MOCK_STOCK_DISPLAY_NAMES, MockActiveOtpEntry, mockActiveOtps, mockCentreStatus, mockDailyChildren, mockFraudAlerts (+53 more)

### Community 22 - "client.ts"
Cohesion: 0.12
Nodes (20): API_MODE, ApiClientConfig, ApiErrorOptions, ApiMode, DEFAULT_CONFIG, InternalRequestOptions, KnownHttpErrorStatus, SAMPLE_TODAY (+12 more)

### Community 23 - "CdpoMorePages.tsx"
Cohesion: 0.07
Nodes (56): computeCdpoIncentives(), createCdpoAwc(), createCdpoStaff(), createCdpoWatchAction(), decideCdpoIncentive(), getCdpoBlockSummary(), getCdpoWatchList(), listCdpoAwcs() (+48 more)

### Community 24 - "Principal"
Cohesion: 0.18
Nodes (27): AwcDirectory, CdpoWatchAction, IncentiveApproval, get_incentives(), post_compute_incentives(), block_summary(), compute_incentives(), create_awc() (+19 more)

### Community 25 - "sqlalchemy_dialects"
Cohesion: 0.11
Nodes (6): upgrade(), upgrade(), upgrade(), upgrade(), upgrade(), upgrade()

### Community 26 - "test_ml_ranker.py"
Cohesion: 0.06
Nodes (40): sync_tier2_ml_mode_from_db(), ChildMlFeatures, extract_features_from_history(), map_shap_drivers_to_actions(), ProtocolActionItem, batch_score_beneficiaries(), evaluation_metrics(), ml_status() (+32 more)

### Community 27 - "mocks/index.ts"
Cohesion: 0.03
Nodes (84): ASSURANCE, buildSectorSample(), CHILD_NAMES, ConsentChoices, day(), iso(), MOCK_APPETITE_TEST, MOCK_AUDIT_VERIFY (+76 more)

### Community 28 - "get_now"
Cohesion: 0.05
Nodes (67): compute_row_sha256(), InMemoryFingerprintRegistry, _normalize_value(), _awc_lookup(), _normalize_row_dict(), _parse_bool(), _parse_date(), _parse_migration_and_school() (+59 more)

### Community 29 - "App.tsx"
Cohesion: 0.07
Nodes (87): App(), ArrivalRoute(), CaseRoute(), EVERYONE, FRONTLINE, HomePage(), InboxRoute(), Loading() (+79 more)

### Community 30 - "SupervisorPages.tsx"
Cohesion: 0.05
Nodes (130): usePortalState(), getAccountabilityKpis(), getSystemValidationReport(), BeneficiaryDetailResponse, CaseDetail, PhcInboxItem, PhcInboxResponse, MaternalTimelineCard() (+122 more)

### Community 31 - "stock/service.py"
Cohesion: 0.17
Nodes (20): StockItemType, create_stock_order(), get_stock_summary(), receive_stock_order(), record_stock_count(), record_stock_intake(), LowStockAlert, StockCountRequest (+12 more)

### Community 32 - "CasePages.tsx"
Cohesion: 0.03
Nodes (100): completeAshaVisit(), saveCounterReferralNote(), saveDoctorTriage(), AshaVisitApiItem, BeneficiaryDetailNamedResponse, CaseReferralQrResponse, CaseVerifyArrivalResponse, EvaluatedMeasurement (+92 more)

### Community 33 - "AshaVisit"
Cohesion: 0.13
Nodes (27): AshaVisit, CommunityMuacScreening, FrontlineFlag, VhsndMobilization, acknowledge_frontline_flag(), asha_status(), AshaVisitCompleteRequest, AshaVisitCreateRequest (+19 more)

### Community 34 - "BatchTriageToggleRequest"
Cohesion: 0.18
Nodes (9): log_case_watch_action(), toggle_batch_triage(), toggle_shadow_mode(), BatchTriageToggleRequest, BlockTriageStateResponse, ShadowModeToggleRequest, 3.10 CDPO Triage Circuit Breakers (`/api/v1/cdpo`), `POST /api/v1/cdpo/batch-triage` (+1 more)

### Community 35 - "phase4Client.ts"
Cohesion: 0.05
Nodes (71): asRecord(), awcs, currentFreezeState(), currentMonth, ensureIncentives(), handlePhase4Mock(), immunizationRecords, incentives (+63 more)

### Community 36 - "test_phase4_voice_notif_analytics.py"
Cohesion: 0.06
Nodes (26): suppress_supply_forecasts(), compute_nightly_awc_quality_scores(), run_nightly_quality_analytics(), _run_with_db(), _extract_ulca_endpoint(), _get_ulca_pipeline_config(), run_voice_triage(), _normalize_spoken_numbers() (+18 more)

### Community 37 - "log_audit_event"
Cohesion: 0.06
Nodes (45): spawn_post_discharge_tasks_for_case(), _validate_discharge_weight_plausibility(), validate_ownership_invariants(), validate_transition(), _is_express_lane_eligible(), _resolve_org_scope(), _resolve_role_owner(), BlockTriageState (+37 more)

### Community 38 - "demo/service.py"
Cohesion: 0.15
Nodes (17): demo_status(), reset_demo(), switch_role(), time_warp(), DemoResetResponse, DemoSwitchRoleRequest, DemoSwitchRoleResponse, DemoTimeWarpRequest (+9 more)

### Community 39 - "PoshanApiClient"
Cohesion: 0.08
Nodes (10): 5.1 Transport, Auth Lifecycle & HTTP Client Fixes (`frontend/src/api/client.ts`), clearPersistedAuthState(), deviceIdFor(), isDemoFrontendEnv(), PoshanApiClient, failed(), shiftSampleDates(), shift() (+2 more)

### Community 40 - "getMockFixture"
Cohesion: 0.07
Nodes (39): ackMockGiven(), buildMockSupplyForecast(), buildPostDischargeTimeline(), changeMockCase(), defaultConsentsMap(), getLiveMockCases(), getMockFixture(), givenToHandover() (+31 more)

### Community 41 - "portalState.ts"
Cohesion: 0.09
Nodes (27): addAwwNewCaseFlag(), addCommunityMuac(), AshaScheduledVisit, AwwNewCaseFlag, CommunityMuacRecord, ComplicationKey, CounterReferralNote, createInitialState() (+19 more)

### Community 42 - "parser.py"
Cohesion: 0.12
Nodes (16): _extract_awc_id(), _extract_codes(), _extract_patient_name(), _extract_source_ref(), FhirRchParser, _get_bucket(), _match_subject_key(), _parse_date() (+8 more)

### Community 43 - "HandoverService"
Cohesion: 0.20
Nodes (4): HandoverAckService, HandoverLedgerService, sha256_hex(), HandoverOtpStore

### Community 45 - "get_settings"
Cohesion: 0.11
Nodes (15): _cached_settings(), get_settings(), _is_weak_or_dev_secret(), require_demo_mode(), Settings, validate_runtime_security(), ping_async_redis(), create_app() (+7 more)

### Community 46 - "identity/router.py"
Cohesion: 0.17
Nodes (14): CategoryChangeItem, list_category_changes(), list_tenure_records(), migrate_beneficiary(), MigrateBeneficiaryRequest, MigrateBeneficiaryResponse, MoveToLactatingRequest, _scope_beneficiary_query() (+6 more)

### Community 47 - "typing"
Cohesion: 0.04
Nodes (34): BlockSupplyForecast, build_block_supply_forecast(), compute_supply_forecast(), SupplyItemSnapshot, _check_and_record_routine_cap(), get_local_demo_outbox(), record_demo_outbox_preview(), render_and_dispatch_notification() (+26 more)

### Community 48 - "test_security_role_matrix.py"
Cohesion: 0.22
Nodes (9): _cleanup(), _concrete_path(), _extract_expected_roles(), _seed_user(), _send_probe(), test_abuse_rate_limits_qr_conflict_500_guards_and_ml_info(), test_complete_route_role_matrix_and_anon_401(), test_fail_closed_production_boot_docs_demo_and_cors() (+1 more)

### Community 49 - "cases/router.py"
Cohesion: 0.13
Nodes (21): acknowledge_case(), cases_status(), cdpo_status(), close_case(), cmam_exit_case(), discharge_case(), get_case_by_referral_code(), get_case_detail() (+13 more)

### Community 50 - "post"
Cohesion: 0.05
Nodes (84): add_nominee(), beneficiary_dpdp_erase(), beneficiary_login(), beneficiary_register_account(), beneficiary_register_initiate_otp(), create_grievance(), delete_nominee(), enroll_frs() (+76 more)

### Community 51 - "package.json"
Cohesion: 0.10
Nodes (26): devDependencies, autoprefixer@^10.7.1, postcss@^8.5.34, tailwindcss@^3.4.17, @types/qrcode@^1.5.5, @types/react@^18.3.12, @types/react-dom@^18.3.1, typescript@^5.6.3 (+18 more)

### Community 52 - "run_benchmark.py"
Cohesion: 0.10
Nodes (12): evaluate_longitudinal_trends(), LongitudinalTrendResult, PostDischargeContext, PriorClinicalVisit, load_longitudinal_priors(), LongitudinalPriors, persist_tier2_ml_mode(), _benchmark_clinical_and_latency() (+4 more)

### Community 53 - "layout.tsx"
Cohesion: 0.04
Nodes (70): ApiError, HandoverKpiResponse, MeasurementListResponse, errorKey(), DEFAULTS, Settings, SettingsContext, SettingsValue (+62 more)

### Community 54 - "test_security_remediation_c1_c7.py"
Cohesion: 0.14
Nodes (25): HandoverEvent, QrBatch, handover_anticollusion_check(), _has_rapid_offline_burst(), _resolve_supervisor_for_aww(), run_handover_anticollusion_check(), _run_with_db(), HandoverStatus (+17 more)

### Community 55 - "PoshanSetu — Complete Frontend API Contract & Integration Audit"
Cohesion: 0.18
Nodes (7): IdentityMintRequest, 1.1 Local Development Server, 1.2 Authentication Modes, 1.3 Role-Based Payload Differences & HTTP Error Cheat Sheet, 1. Quickstart, Base URL & Authentication Rules, Role-Based Data Shaping Rules (`view` Discriminator Unions), Structured Error Format & HTTP Error Codes Cheat Sheet

### Community 57 - "analytics/router.py"
Cohesion: 0.08
Nodes (36): AwcVisitRecord, _build_gadchiroli_convergence_inputs(), _build_ml_features_for_event(), _classify_high_risk_gap(), CrossPortalConvergenceResponse, CrossPortalDropoffAlert, CrossPortalReconcileRequest, detect_cross_portal_dropoffs() (+28 more)

### Community 58 - "HandoverService"
Cohesion: 0.20
Nodes (11): QrService, sign_batch_qr_endpoint(), sign_child_card_qr_endpoint(), QrBatchSignRequest, QrBatchSignResponse, QrChildCardSignRequest, QrChildCardSignResponse, 3.11 QR Cryptographic Signing & Verification (`/api/v1/qr`) (+3 more)

### Community 59 - "splink_engine.py"
Cohesion: 0.13
Nodes (13): MotherChildLinkResultItem, _build_splink_settings(), _cascade_beneficiary_references(), derive_match_reasons(), _first_token(), link_mother_child_records(), _create_link(), _normalize_text() (+5 more)

### Community 60 - "hmac"
Cohesion: 0.16
Nodes (9): hash_auth_otp(), is_staging_master_otp_match(), verify_auth_otp_hash(), hash_consent_otp(), verify_consent_otp_hash(), hash_handover_otp(), verify_handover_otp_hash(), hmac_aadhaar() (+1 more)

### Community 61 - "get_now"
Cohesion: 0.12
Nodes (11): bind_beneficiary_ids(), erase_beneficiary_dpdp(), get_beneficiary_detail(), mint_beneficiary(), soft_delete_beneficiary(), update_beneficiary(), BeneficiaryIdsBindRequest, BeneficiaryIdsBindResponse (+3 more)

### Community 62 - "3.8 Case Management & Strict FSM (`/api/v1/cases`)"
Cohesion: 0.20
Nodes (10): 3.8 Case Management & Strict FSM (`/api/v1/cases`), `GET /api/v1/cases`, `GET /api/v1/cases/{case_id}`, `GET /api/v1/cases/{case_id}/post-discharge-timeline`, `GET /api/v1/cases/{case_id}/referral-qr`, `POST /api/v1/cases/{case_id}/acknowledge`, `POST /api/v1/cases/{case_id}/close`, `POST /api/v1/cases/{case_id}/post-discharge-followup` (+2 more)

### Community 63 - "_resolve_checklist_context"
Cohesion: 0.24
Nodes (9): _add_unique(), _assert_scope(), build_do_now_checklist(), DoNowChecklistItem, DoNowChecklistResponse, get_beneficiary_do_now_checklist(), get_case_do_now_checklist(), _resolve_checklist_context() (+1 more)

### Community 64 - "clinical/router.py"
Cohesion: 0.05
Nodes (57): _load_awc_hierarchy_map(), ClinicalEvaluateApiRequest, ClinicalMeasurementRequest, evaluate_clinical_measurement(), build_hbnc_schedule(), evaluate_maternal_anc(), evaluate_newborn_birth(), MaternalAncInput (+49 more)

### Community 66 - "GrowthTrajectoryCard.tsx"
Cohesion: 0.24
Nodes (14): MeasurementHistoryItem, computeVelocity(), formatShortDate(), GrowthTrajectoryCard(), renderMainChart(), renderWhzMiniStrip(), GrowthTrajectoryCardProps, MetricView (+6 more)

### Community 67 - "CaseCloseRequest"
Cohesion: 0.21
Nodes (5): _validate_measurement(), _validate_structured_proof(), has_text(), CaseCloseRequest, _validate_toggle_reason()

### Community 68 - "upsert_record"
Cohesion: 0.12
Nodes (18): ImmunizationRecord, get_beneficiary_immunizations(), get_due_immunizations(), get_schedule_defaults(), post_immunization_record(), post_seed_schedule(), ImmunizationRecordWrite, _add_months() (+10 more)

### Community 69 - "5.3 Strict TypeScript Model Sync (`frontend/src/api/types.ts`)"
Cohesion: 0.08
Nodes (24): 2. Portal-to-Endpoint Quick Index, 3.19 Tier 2 LightGBM + SHAP Priority Ranker (`/api/v1/ml`), 4.1 Locked Backend String Enums (`backend/app/shared/enums.py`), 4.2 End-to-End Call Recipes (5 Storyboard Flows), 4. Locked Enums & End-to-End Storyboard Flow Recipes, 5.2 Exact Mock Routing & Complete Fixtures (`frontend/src/api/mocks/index.ts`), 5.3 Strict TypeScript Model Sync (`frontend/src/api/types.ts`), 5. Frontend Contract Drift Audit — Zero Unresolved Drift (`frontend/src/api/` vs Live Backend) (+16 more)

### Community 71 - "create_access_token"
Cohesion: 0.29
Nodes (5): create_access_token(), decode_access_token(), _get_jwt_secret(), _dep(), resolve_principal_from_headers()

### Community 73 - "compilerOptions"
Cohesion: 0.11
Nodes (18): compilerOptions, allowImportingTsExtensions, isolatedModules, jsx, lib, module, moduleResolution, noEmit (+10 more)

### Community 74 - "_load_authorized_media"
Cohesion: 0.14
Nodes (10): MediaObject, get_media_bytes(), get_media_metadata(), _load_authorized_media(), media_status(), MediaMetadataResponse, _parse_optional_dt(), _parse_optional_float() (+2 more)

### Community 75 - "dependencies"
Cohesion: 0.12
Nodes (16): dependencies, html5-qrcode@^2.3.8, jspdf@^2.5.2, localforage@^1.10.0, qrcode@^1.5.4, react@^18.3.1, react-dom@^18.3.1, react-i18next@^15.4.0 (+8 more)

### Community 76 - "autoTranslate.ts"
Cohesion: 0.19
Nodes (15): ATTRIBUTES, column(), fixAttributes(), fixText(), original, originalAttr, SKIP, startAutoTranslate() (+7 more)

### Community 77 - "HandoverAckViewResponse"
Cohesion: 0.28
Nodes (3): enforce_rate_limit(), get_public_ack_prompt(), HandoverAckViewResponse

### Community 78 - "handovers/router.py"
Cohesion: 0.20
Nodes (18): asha_cosign_handover(), initiate_handover(), offline_confirm_handover(), submit_public_ack(), BeneficiaryAckRecordSchema, HandoverAckSubmitRequest, HandoverAckSubmitResponse, HandoverAshaCosignRequest (+10 more)

### Community 80 - "test_section5_cursor_pagination_role_views_splits_and_pinned_deps"
Cohesion: 0.38
Nodes (3): test_section4_former_500_paths_and_input_validation_bounds(), test_section5_cursor_pagination_role_views_splits_and_pinned_deps(), test_section5_observability_health_ml_and_production_mode()

### Community 81 - "AncManagement.tsx"
Cohesion: 0.13
Nodes (25): AncInterventionResponse, PhcAncAlertItem, AncApiActionType, AncClearanceDraft, AncClearanceType, AncManagementList(), handleVitalsChange(), openStage1Editor() (+17 more)

### Community 82 - "FamilyDashboard.tsx"
Cohesion: 0.12
Nodes (34): useWords(), useLocalName(), localName(), FamilyHeader(), FamilyHelpPage(), FamilyNav(), FamilyProfilePage(), FamilyVerifyPage() (+26 more)

### Community 84 - "who_lms.py"
Cohesion: 0.10
Nodes (19): quality_status(), who_lms_bundle(), adjust_height_for_posture(), calculate_who_zscores(), compute_lms_zscore(), get_compressed_lms_bundle(), _load_csv_rows(), _load_lms_tables() (+11 more)

### Community 85 - "3.12 Anti-Ghost Dual-Party Ration Handovers (`/api/v1/handovers`) — QR-First + Yes/No Fallback"
Cohesion: 0.29
Nodes (7): 3.12 Anti-Ghost Dual-Party Ration Handovers (`/api/v1/handovers`) — QR-First + Yes/No Fallback, `GET /api/v1/handovers`, `GET /api/v1/handovers/kpi`, `POST /api/v1/handovers/asha-cosign`, `POST /api/v1/handovers/{handover_id}/confirm-otp`, `POST /api/v1/handovers/initiate`, `POST /api/v1/handovers/offline-confirm`

### Community 86 - "MigratedOut"
Cohesion: 0.40
Nodes (3): MigratedOut(), MigrateIn(), MigrationPage()

### Community 87 - "identity/schemas.py"
Cohesion: 0.16
Nodes (13): list_beneficiaries(), BeneficiaryDetailNamedResponse, BeneficiaryDetailPseudonymisedResponse, BeneficiaryListResponse, BeneficiaryPhcConsentedResponse, BeneficiaryUpdateRequest, _require_view_in_schema(), SplinkAutoMergeItem (+5 more)

### Community 88 - "qr.py"
Cohesion: 0.33
Nodes (12): compute_qr_sig8(), _fail_verify(), _get_qr_secret(), is_yymm_expired(), sign_child_card_qr(), sign_referral_slip_qr(), sign_thr_batch_qr(), _validate_token_part() (+4 more)

### Community 91 - ".initiate_handover"
Cohesion: 0.12
Nodes (11): allowed_verification_paths_for(), _assert_child_qr_active(), assert_pending_handover(), decode_qr_metadata(), _derive_ack_fields(), encode_no_qr_marker(), is_demo_mock_sms(), _maybe_deduct_thr_stock() (+3 more)

### Community 93 - "3.22 District Analytics & Supply Forecast (`/api/v1/analytics`)"
Cohesion: 0.20
Nodes (10): 3.22 District Analytics & Supply Forecast (`/api/v1/analytics`), `GET /api/v1/analytics/cross-portal-dropoffs`, `GET /api/v1/analytics/district-summary`, `GET /api/v1/analytics/nfhs-benchmarks`, `GET /api/v1/analytics/random-audit-sample`, `GET /api/v1/analytics/supply-forecast`, `GET /api/v1/analytics/supply-forecast/suppressed`, `POST /api/v1/analytics/cross-portal-dropoffs/reconcile` (+2 more)

### Community 95 - "useHold"
Cohesion: 0.31
Nodes (9): installGlobalButtonHaptics(), vibrateConfirm(), vibrateHoldStep(), vibrateTap(), useHold(), keyDown(), keyUp(), start() (+1 more)

### Community 96 - "handovers/router.py"
Cohesion: 0.24
Nodes (7): ack_status(), confirm_handover_otp(), get_handover_kpi(), handovers_status(), list_handovers(), qr_status(), verify_qr_endpoint()

### Community 98 - "splink_router.py"
Cohesion: 0.16
Nodes (13): SplinkResolveRequest, SplinkResolveResponse, SplinkRunRequest, SplinkRunResponse, SplinkService, get_splink_queue(), resolve_splink_review(), run_splink() (+5 more)

### Community 100 - "suppress_table_rows"
Cohesion: 0.27
Nodes (5): apply_geo_suppression(), suppress_1d_counts(), suppress_dict_counts(), suppress_table_rows(), test_small_cell_1d_and_2d_suppression_prevents_back_calculation()

### Community 104 - "scripts"
Cohesion: 0.40
Nodes (5): scripts, build, dev, test, typecheck

### Community 105 - "CaseService"
Cohesion: 0.19
Nodes (8): acknowledge_escalation(), CaseEscalationAckRequest, CaseEscalationAckResponse, CaseVerifyArrivalRequest, CaseVerifyArrivalResponse, CaseWatchActionRequest, CaseWatchActionResponse, CaseTransitionService

### Community 116 - "set_system_rls_context"
Cohesion: 0.09
Nodes (32): reset_rate_limits(), set_system_rls_context(), _find_demo_household_pid(), _find_staff_logins(), run_smoke(), _cleanup(), _create_aww_user(), _dispose_db_pool_per_test() (+24 more)

### Community 124 - "seed_gadchiroli.py"
Cohesion: 0.06
Nodes (36): get_awc_hierarchy(), get_lgd_hierarchy_map(), LgdAwcEntry, validate_mint_lgd_hierarchy(), _interpolate_lenhei_lms(), BeneficiaryMintDTO, IdentityMintProtocol, MintedBeneficiaryResult (+28 more)

### Community 125 - "cdpo/service.py"
Cohesion: 0.13
Nodes (26): _action_response(), _approval_response(), _awc_response(), get_awcs(), get_block_summary(), get_staff(), get_sync_logs(), get_visit_logs() (+18 more)

## Knowledge Gaps
- **34 thin communities (<3 nodes) omitted from report** — run `graphify query` to explore isolated nodes.

## Suggested Questions
_Questions this graph is uniquely positioned to answer:_

- **Why does `PoshanSetu — Complete Frontend API Contract & Integration Audit` connect `5.3 Strict TypeScript Model Sync (`frontend/src/api/types.ts`)` to `consent/service.py`, `PoshanSetu — Complete Frontend API Contract & Integration Audit`?**
  _High betweenness centrality (0.295) - this node is a cross-community bridge._
- **Are the 94 inferred relationships involving `Role` (e.g. with `query_live_cross_portal_dropoffs()` and `PrincipalWithPrefs`) actually correct?**
  _`Role` has 94 INFERRED edges - model-reasoned connections that need verification._
- **Should `react` be split into smaller, more focused modules?**
  _Cohesion score 0.03983840197508697 - nodes in this community are weakly interconnected._
- **Why does `3. Complete Endpoint Reference (All 102 Paths / 103 Operations)` connect `consent/service.py` to `clinical/router.py`, `BatchTriageToggleRequest`, `splink_router.py`, `5.3 Strict TypeScript Model Sync (`frontend/src/api/types.ts`)`, `demo/service.py`, `3.2 Authentication (`/api/v1/auth`)`, `3.12 Anti-Ghost Dual-Party Ration Handovers (`/api/v1/handovers`) — QR-First + Yes/No Fallback`, `HandoverService`, `get_now`, `3.22 District Analytics & Supply Forecast (`/api/v1/analytics`)`, `3.8 Case Management & Strict FSM (`/api/v1/cases`)`?**
  _High betweenness centrality (0.268) - this node is a cross-community bridge._
- **Are the 3 inferred relationships involving `apply_rls_context()` (e.g. with `auth_stub.py` and ``GET /api/v1/cases``) actually correct?**
  _`apply_rls_context()` has 3 INFERRED edges - model-reasoned connections that need verification._
- **Should `Beneficiary` be split into smaller, more focused modules?**
  _Cohesion score 0.08944099378881988 - nodes in this community are weakly interconnected._
- **Why does `get_now()` connect `get_now` to `Beneficiary`, `Role`, `test_notification_digest.py`, `sqlalchemy`, `auth/service.py`, `consent/service.py`, `get_now`, `SecurityIncident`, `QualityStatus`, `.login`, `auth/otp_store.py`, `CaseRecord`, `Principal`, `test_ml_ranker.py`, `stock/service.py`, `AshaVisit`, `BatchTriageToggleRequest`, `test_phase4_voice_notif_analytics.py`, `log_audit_event`, `demo/service.py`, `HandoverService`, `.get_phc_inbox`, `get_settings`, `identity/router.py`, `typing`, `post`, `test_security_remediation_c1_c7.py`, `PoshanSetu — Complete Frontend API Contract & Integration Audit`, `analytics/router.py`, `HandoverService`, `get_now`, `_resolve_checklist_context`, `clinical/router.py`, `upsert_record`, `create_access_token`, `build_maternal_timeline`, `_load_authorized_media`, `identity/schemas.py`, `qr.py`, `.initiate_handover`, `splink_router.py`, `CaseService`, `set_system_rls_context`, `seed_gadchiroli.py`?**
  _High betweenness centrality (0.150) - this node is a cross-community bridge._