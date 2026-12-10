# Graph Report - PoshanSetu  (2026-12-10)

## Corpus Check
- 358 files · ~402,107 words
- Verdict: corpus is large enough that graph structure adds value.
- Unclassified: 33 file(s) not represented in the graph (top: (none) 16, .csv 11, .example 2)

## Summary
- 4433 nodes · 18608 edges · 175 communities (129 shown, 46 thin omitted)
- Extraction: 94% EXTRACTED · 6% INFERRED · 0% AMBIGUOUS · INFERRED: 1128 edges (avg confidence: 0.93)
- Token cost: 0 input · 0 output

## Graph Freshness
- Built from commit: `a87b76b2`
- Run `git rev-parse HEAD` and compare to check if the graph is stale.
- Run `graphify update .` after code changes (no API cost).

## Community Hubs (Navigation)
- UipSchedulePage.tsx
- apply_rls_context
- .get_pending_otp
- uuid
- asha/router.py
- types.ts
- oversight/router.py
- demo/router.py
- outbox.ts
- CitizenPages.tsx
- 3. Complete Endpoint Reference (All 102 Paths / 103 Operations)
- log_audit_event
- parsers.py
- aww/service.py
- beneficiary/router.py
- .validate_closure_proof
- CasePages.tsx
- analytics/live_queries.py
- immunizations/service.py
- hmac
- sqlalchemy
- phase3Client.ts
- ChildPages.tsx
- qs
- set_system_rls_context
- _resolve_checklist_context
- splink_engine.py
- mocks/index.ts
- pipeline.py
- App.tsx
- SupervisorPages.tsx
- stock/service.py
- usePrincipal
- .resend_otp
- query_live_awc_quality_scores
- phase4Client.ts
- dispatcher.py
- HandoverService
- identity/service.py
- PoshanApiClient
- DoctorTriagePage.tsx
- portalState.ts
- parser.py
- MeasurementReadOnly
- test_ml_ranker.py
- auth/service.py
- list_measurements
- Settings
- train_and_save_tier2_models
- enums.py
- beneficiary/service.py
- package.json
- analytics/router.py
- client.ts
- handovers/schemas.py
- 1. Quickstart, Base URL & Authentication Rules
- requestError
- convergence.py
- ledger.py
- environment
- CentreReportPages.tsx
- AsyncSession
- PostDischargeFollowupRequest
- test_clock_uses_shared_pool_and_warns_on_unreachable_redis
- seed_gadchiroli.py
- seed_phase3.py
- GrowthTrajectoryCard.tsx
- HandoverEventResponse
- HandoverOtpStore
- 3.19 Tier 2 LightGBM + SHAP Priority Ranker (`/api/v1/ml`)
- AsyncSession
- run_nightly_quality_analytics
- get_now
- compilerOptions
- upload_media
- dependencies
- autoTranslate.ts
- seed_phase4.py
- .submit_ack
- i18n/index.ts
- test_section5_cursor_pagination_role_views_splits_and_pinned_deps
- AncManagement.tsx
- FamilyDashboard.tsx
- services
- who_lms.py
- phase4Mocks.ts
- test_suppression.py
- governance/router.py
- .get_phc_inbox
- BaseModel
- buildSectorSample
- handovers/router.py
- create_access_token
- 3.22 District Analytics & Supply Forecast (`/api/v1/analytics`)
- 3.23 Demo Harness & Mock SMS Viewer (`/api/v1/demo` — `ENV=demo` Only)
- useHold
- 3.7 FHIR R4/R4B Clinical Interoperability (`/api/v1/fhir`)
- FamilyConsent.tsx
- services
- clock.py
- test_clinical_engine.py
- args
- IngestionBatch
- AwcQualityScore
- scripts
- NotificationLog
- dispose_db_pool_between_tests
- backend
- postgres
- healthcheck
- _dispose_db_pool
- familyStore.ts
- CaseService
- _dispose_db_pool
- normalize_oedema_grade
- _dispose_db_pool
- BatchTriageToggleRequest
- run_benchmark.py
- evaluate_clinical_measurement
- start.sh
- record_maternal_visit
- AuditLog
- README.md
- vercel.json
- get_compressed_lms_bundle
- guides.ts
- BlockSupplyForecast
- notification_delivery_webhook
- test_module6_voice_httpx_mock_and_notifications_mock_outbox
- build_sandbox_credentials
- validate_maternal_lmp_and_week
- maternal_lifecycle_exit
- flush_queued_digests
- csv
- 3.16 Ingestion Pipelines (`/api/v1/ingest` & `/api/v1/measurements`)
- project_case_list_item
- build_maternal_timeline
- _predict_probs_and_shap
- run_flush_notification_digests
- vite.config.ts
- run_age_out_children_over_6y
- ActiveOtpCard.tsx
- useLocalName
- extract_features_from_history
- 3.17 Anthropometric Quality Guardian (`/api/v1/quality`)
- test_golden_rules_1_2_3_5_static_invariants
- html5-qrcode
- classifyBirthWeight
- demo_status
- advance_time_offset

## God Nodes (most connected - your core abstractions)
1. `get_now()` - 259 edges
2. `set_system_rls_context()` - 226 edges
3. `log_audit_event()` - 170 edges
4. `Role` - 162 edges
5. `apply_rls_context()` - 148 edges
6. `Icon()` - 133 edges
7. `Principal` - 117 edges
8. `Header()` - 117 edges
9. `LanguageSelect()` - 117 edges
10. `post()` - 115 edges

## Surprising Connections (you probably didn't know these)
- ``GET /api/v1/identity/beneficiaries/{pseudonym_id}`` --references--> `BeneficiaryDetailResponse`  [INFERRED]
  docs/FRONTEND_API_CONTRACT.md → frontend/src/api/types.ts
- ``POST /api/v1/splink/{review_id}/resolve`` --references--> `SplinkResolveRequest`  [INFERRED]
  docs/FRONTEND_API_CONTRACT.md → backend/app/identity/schemas.py
- ``POST /api/v1/splink/run`` --references--> `SplinkRunRequest`  [INFERRED]
  docs/FRONTEND_API_CONTRACT.md → backend/app/identity/schemas.py
- ``POST /api/v1/webhooks/dispatch-safe`` --references--> `SafeNotificationPayload`  [INFERRED]
  docs/FRONTEND_API_CONTRACT.md → backend/app/notifications/dispatcher.py
- ``POST /api/v1/voice/triage`` --references--> `VoiceTriageRequest`  [INFERRED]
  docs/FRONTEND_API_CONTRACT.md → backend/app/voice/clinical_voice_parser.py

## Import Cycles
- None detected.

## Communities (175 total, 46 thin omitted)

### Community 0 - "UipSchedulePage.tsx"
Cohesion: 0.19
Nodes (21): getBeneficiaryImmunizations(), seedImmunizationSchedule(), upsertImmunizationRecord(), BeneficiaryImmunizationsResponse, ImmunizationRecordItem, ImmunizationUpsertInput, addDaysToIso(), buildSynthesizedChildSchedule() (+13 more)

### Community 1 - "apply_rls_context"
Cohesion: 0.12
Nodes (51): AwcDirectory, CdpoWatchAction, IncentiveApproval, _action_response(), _approval_response(), _awc_response(), get_awcs(), get_block_summary() (+43 more)

### Community 2 - ".get_pending_otp"
Cohesion: 0.12
Nodes (9): OtpChallenge, AuthOtpStore, consume_db_otp_challenge(), hash_phone_identifier(), load_db_otp_challenge(), persist_db_otp_challenge(), _write(), record_db_otp_failed_attempt() (+1 more)

### Community 3 - "uuid"
Cohesion: 0.05
Nodes (54): BlockTriageState, ShadowAlertLog, run_missed_anc_watchdog(), run_sla_watchdog(), apply_express_lane_routing(), _cap_key(), check_or_trigger_batch_triage(), get_mo_daily_cap_limit() (+46 more)

### Community 4 - "asha/router.py"
Cohesion: 0.12
Nodes (29): AshaVisit, CommunityMuacScreening, FrontlineFlag, VhsndMobilization, acknowledge_frontline_flag(), asha_status(), AshaVisitCompleteRequest, AshaVisitCreateRequest (+21 more)

### Community 5 - "types.ts"
Cohesion: 0.02
Nodes (107): 5.3 Strict TypeScript Model Sync (`frontend/src/api/types.ts`), `POST /api/v1/webhooks/notifications`, AcknowledgementAssuranceLevel, AncInterventionHistoryItem, AntiCollusionIndicator, AntiCollusionIndicatorCode, ApiErrorBody, AppetiteTestResponse (+99 more)

### Community 6 - "oversight/router.py"
Cohesion: 0.12
Nodes (27): WorkerTask, create_centre_visit(), create_worker_task(), list_centre_visits(), list_centre_workers(), list_fraud_alerts(), list_oversight_grievances(), list_worker_tasks() (+19 more)

### Community 7 - "demo/router.py"
Cohesion: 0.35
Nodes (9): reset_demo(), switch_role(), time_warp(), DemoResetResponse, DemoSwitchRoleRequest, DemoSwitchRoleResponse, DemoTimeWarpRequest, DemoTimeWarpResponse (+1 more)

### Community 8 - "outbox.ts"
Cohesion: 0.17
Nodes (22): countAllPendingOutboxItems(), discardOutboxItem(), enqueue(), finish(), flushOutbox(), OutboxItem, OutboxType, Owner (+14 more)

### Community 9 - "CitizenPages.tsx"
Cohesion: 0.13
Nodes (20): PhotoButton(), CATEGORIES, CENTRES, eddFromWeek(), FAMILY_TABS, FamilyHeader(), FamilyHelpPage(), submitTicket() (+12 more)

### Community 10 - "3. Complete Endpoint Reference (All 102 Paths / 103 Operations)"
Cohesion: 0.08
Nodes (25): 3.13 Public Zero-PII 1-Tap Handover Acknowledgment (`/api/v1/ack`), 3.14 Audit Hash-Chain Verification (`/api/v1/audit`), 3.15 Governance & NDGFP Open Data Export (`/api/v1/governance`), 3.1 System Health (`/health`), 3.20 Bhashini Multilingual Voice Triage (`/api/v1/voice`), 3.24 Module Readiness Probes (`22` `/*/status` Endpoints), 3.3 Offline Sync Outbox (`/api/v1/sync`), 3.4 Identity Vault & Beneficiary Lookup (`/api/v1/identity`) (+17 more)

### Community 11 - "log_audit_event"
Cohesion: 0.12
Nodes (7): bind_beneficiary_ids(), BeneficiaryDetailPseudonymisedResponse, BeneficiaryIdsBindRequest, BeneficiaryIdsBindResponse, IdentityService, project_beneficiary_detail(), log_audit_event()

### Community 12 - "parsers.py"
Cohesion: 0.17
Nodes (17): _normalize_row_dict(), _parse_bool(), _parse_date(), _parse_migration_and_school(), _parse_optional_bool(), _parse_optional_date(), _parse_optional_datetime(), _parse_optional_float() (+9 more)

### Community 13 - "aww/service.py"
Cohesion: 0.16
Nodes (31): AwcDailyStatus, approve_registration_request(), create_home_visit(), get_centre_status(), get_daily_track(), list_home_visits(), list_registration_requests(), list_women_and_adolescents() (+23 more)

### Community 14 - "beneficiary/router.py"
Cohesion: 0.16
Nodes (29): add_nominee(), beneficiary_dpdp_erase(), beneficiary_forgot_mpin_initiate(), beneficiary_login(), beneficiary_register_account(), beneficiary_register_initiate_otp(), beneficiary_reset_mpin(), create_grievance() (+21 more)

### Community 15 - ".validate_closure_proof"
Cohesion: 0.83
Nodes (3): _validate_measurement(), _validate_structured_proof(), has_text()

### Community 16 - "CasePages.tsx"
Cohesion: 0.06
Nodes (59): AshaVisitApiItem, BeneficiaryDetailNamedResponse, EvaluatedMeasurement, OutboxState, downloadQrPdf(), QrImage(), AskBox(), CheckRow() (+51 more)

### Community 17 - "analytics/live_queries.py"
Cohesion: 0.17
Nodes (11): DistrictSummaryKPI, _child_min_dob(), _parse_flags(), _prepare_scope(), query_accountability_kpis(), query_centre_scorecards(), query_live_district_summary(), query_live_supply_forecast() (+3 more)

### Community 18 - "immunizations/service.py"
Cohesion: 0.17
Nodes (17): ImmunizationRecord, get_beneficiary_immunizations(), get_due_immunizations(), get_schedule_defaults(), post_immunization_record(), post_seed_schedule(), ImmunizationRecordWrite, _add_months() (+9 more)

### Community 19 - "hmac"
Cohesion: 0.12
Nodes (28): is_staging_master_otp_match(), verify_mpin(), hash_consent_otp(), verify_consent_otp_hash(), consent_status(), get_consent_history(), initiate_otp(), initiate_revoke_otp() (+20 more)

### Community 20 - "sqlalchemy"
Cohesion: 0.06
Nodes (30): upgrade(), upgrade(), upgrade(), upgrade(), upgrade(), upgrade(), upgrade(), build_nightly_worklists() (+22 more)

### Community 21 - "phase3Client.ts"
Cohesion: 0.06
Nodes (61): handlePhase3Mock(), MOCK_LOW_STOCK_THRESHOLDS, MOCK_STOCK_DISPLAY_NAMES, MockActiveOtpEntry, mockActiveOtps, mockCentreStatus, mockDailyChildren, mockFraudAlerts (+53 more)

### Community 22 - "ChildPages.tsx"
Cohesion: 0.06
Nodes (72): CaseListResponse, CaseWorklistItem, QrChildCardSignResponse, Tone, Empty(), FORM, OWNER, CHILD (+64 more)

### Community 23 - "qs"
Cohesion: 0.20
Nodes (11): computeCdpoIncentives(), getCdpoBlockSummary(), getMaternalTimeline(), listCdpoIncentives(), listCdpoSyncLogs(), listCdpoVisitLogs(), listDueImmunizations(), listSecurityIncidents() (+3 more)

### Community 24 - "set_system_rls_context"
Cohesion: 0.05
Nodes (107): AuthSession, SyncProcessedEvent, User, hash_mpin(), CaseRecord, reset_rate_limits(), HandoverEvent, QrBatch (+99 more)

### Community 25 - "_resolve_checklist_context"
Cohesion: 0.24
Nodes (9): _add_unique(), _assert_scope(), build_do_now_checklist(), DoNowChecklistItem, DoNowChecklistResponse, get_beneficiary_do_now_checklist(), get_case_do_now_checklist(), _resolve_checklist_context() (+1 more)

### Community 26 - "splink_engine.py"
Cohesion: 0.13
Nodes (14): MotherChildLinkResultItem, _cascade_beneficiary_references(), _first_token(), link_mother_child_records(), _create_link(), _normalize_text(), run_splink_linkage(), _scope_filter_beneficiaries() (+6 more)

### Community 27 - "mocks/index.ts"
Cohesion: 0.02
Nodes (116): ackMockGiven(), ASSURANCE, buildMockSupplyForecast(), buildPostDischargeTimeline(), changeMockCase(), CHILD_NAMES, ConsentChoices, defaultConsentsMap() (+108 more)

### Community 28 - "pipeline.py"
Cohesion: 0.05
Nodes (53): CaseIntakeService, FhirRchParser, compute_row_sha256(), InMemoryFingerprintRegistry, _normalize_value(), _child_canonical_fields(), _fhir_immunization_vaccine_code(), ingest_poshan_file() (+45 more)

### Community 29 - "App.tsx"
Cohesion: 0.05
Nodes (110): App(), ArrivalRoute(), CaseRoute(), EVERYONE, FRONTLINE, HomePage(), InboxRoute(), Loading() (+102 more)

### Community 30 - "SupervisorPages.tsx"
Cohesion: 0.06
Nodes (61): phase3Client, getAccountabilityKpis(), getSystemValidationReport(), HandoverStatus, PhcInboxItem, PhcInboxResponse, Row(), LoadView() (+53 more)

### Community 31 - "stock/service.py"
Cohesion: 0.16
Nodes (21): StockItemType, StockLedgerEntry, create_stock_order(), get_stock_summary(), receive_stock_order(), record_stock_count(), record_stock_intake(), LowStockAlert (+13 more)

### Community 32 - "usePrincipal"
Cohesion: 0.06
Nodes (79): toggleVhsndMobilized(), HandoverEvent, HandoverInitiateResponse, HandoverListResponse, NoQrReason, MaternalTimelineCard(), MaternalTimelineCardProps, usePrincipal() (+71 more)

### Community 33 - ".resend_otp"
Cohesion: 0.10
Nodes (18): hash_auth_otp(), send_otp_sms(), verify_auth_otp_hash(), derive_offline_verifier(), generate_refresh_token(), hash_refresh_token(), refresh_expiry_from_now(), AuthService (+10 more)

### Community 34 - "query_live_awc_quality_scores"
Cohesion: 0.19
Nodes (6): get_awc_hierarchy(), get_lgd_hierarchy_map(), LgdAwcEntry, validate_mint_lgd_hierarchy(), query_live_awc_quality_scores(), _scoped_lgd_awcs()

### Community 35 - "phase4Client.ts"
Cohesion: 0.08
Nodes (40): createSecurityIncident(), QueryValue, recordMaternalExit(), updateSecurityIncident(), AccountabilityKpisResponse, AwcCreateInput, AwcDirectoryItem, AwcUpdateInput (+32 more)

### Community 36 - "dispatcher.py"
Cohesion: 0.19
Nodes (12): _extract_ulca_endpoint(), _get_ulca_pipeline_config(), run_voice_triage(), _normalize_spoken_numbers(), parse_clinical_voice(), _parse_int_token(), VoiceTriageRequest, VoiceTriageResponse (+4 more)

### Community 37 - "HandoverService"
Cohesion: 0.16
Nodes (11): ChildQrCard, QrService, sign_batch_qr_endpoint(), sign_child_card_qr_endpoint(), QrBatchSignRequest, QrBatchSignResponse, QrChildCardSignRequest, QrChildCardSignResponse (+3 more)

### Community 38 - "identity/service.py"
Cohesion: 0.06
Nodes (40): compute_phonetic_surname(), _get_fernet(), hmac_abha(), mask_aadhaar_last4(), mask_abha_display(), move_to_lactating(), MoveToLactatingRequest, MoveToLactatingResponse (+32 more)

### Community 39 - "PoshanApiClient"
Cohesion: 0.08
Nodes (10): 5.1 Transport, Auth Lifecycle & HTTP Client Fixes (`frontend/src/api/client.ts`), clearPersistedAuthState(), deviceIdFor(), isDemoFrontendEnv(), PoshanApiClient, failed(), shiftSampleDates(), shift() (+2 more)

### Community 40 - "DoctorTriagePage.tsx"
Cohesion: 0.08
Nodes (44): saveDoctorTriage(), usePortalState(), BeneficiaryDetailResponse, CaseDetail, PostDischargeTimelineResponse, newEventId(), Checks(), readNumber() (+36 more)

### Community 41 - "portalState.ts"
Cohesion: 0.09
Nodes (32): addAwwNewCaseFlag(), addCommunityMuac(), AshaScheduledVisit, AwwNewCaseFlag, CommunityMuacRecord, completeAshaVisit(), ComplicationKey, CounterReferralNote (+24 more)

### Community 42 - "parser.py"
Cohesion: 0.18
Nodes (12): _extract_awc_id(), _extract_codes(), _extract_patient_name(), _extract_source_ref(), _get_bucket(), _match_subject_key(), _parse_date(), _weight_to_kg() (+4 more)

### Community 43 - "MeasurementReadOnly"
Cohesion: 0.16
Nodes (13): MeasurementReadOnly, PostDischargeTask, active_consent_filters(), get_active_phc_consent_map(), has_active_phc_consent(), build_discharge_bundle(), _build_loinc_observation(), _build_patient_resource() (+5 more)

### Community 44 - "test_ml_ranker.py"
Cohesion: 0.08
Nodes (31): persist_tier2_ml_mode(), sync_tier2_ml_mode_from_db(), ChildMlFeatures, map_shap_drivers_to_actions(), ProtocolActionItem, batch_score_beneficiaries(), evaluation_metrics(), ml_status() (+23 more)

### Community 45 - "auth/service.py"
Cohesion: 0.10
Nodes (46): auth_status(), forgot_mpin_initiate(), initiate_mobile_update(), login(), logout(), me(), process_sync_outbox(), refresh() (+38 more)

### Community 46 - "list_measurements"
Cohesion: 0.12
Nodes (10): _batch_scope_predicate(), get_ingestion_batch_receipt(), ingest_status(), list_ingestion_batches(), list_measurements(), measurements_status(), _receipt_from_batch_row(), upload_poshan_csv() (+2 more)

### Community 47 - "Settings"
Cohesion: 0.20
Nodes (4): is_local_db_host(), normalize_async_database_url(), normalize_sync_database_url(), test_neon_url_ssl_cors_and_jwt_alias_normalization()

### Community 48 - "train_and_save_tier2_models"
Cohesion: 0.27
Nodes (5): _compute_file_sha256(), load_or_train_tier2_bundle(), _sha256_sidecar_path(), _sigmoid(), train_and_save_tier2_models()

### Community 49 - "enums.py"
Cohesion: 0.07
Nodes (45): CaseDischargeService, spawn_post_discharge_tasks_for_case(), validate_ownership_invariants(), validate_transition(), _is_express_lane_eligible(), _resolve_org_scope(), _resolve_role_owner(), CaseEvent (+37 more)

### Community 50 - "beneficiary/service.py"
Cohesion: 0.12
Nodes (35): ActiveOtpItem, BeneficiaryAuthResponse, BeneficiaryDashboardResponse, BeneficiaryDpdpEraseRequest, BeneficiaryForgotMpinInitiateRequest, BeneficiaryLoginRequest, BeneficiaryProfileResponse, BeneficiaryProfileUpdateRequest (+27 more)

### Community 51 - "package.json"
Cohesion: 0.13
Nodes (21): devDependencies, autoprefixer@^10.7.1, postcss@^8.5.34, tailwindcss@^3.4.17, @types/qrcode@^1.5.5, @types/react@^18.3.12, @types/react-dom@^18.3.1, typescript@^5.6.3 (+13 more)

### Community 52 - "analytics/router.py"
Cohesion: 0.38
Nodes (8): accountability_kpis(), analytics_status(), centre_scorecards(), district_summary(), nfhs_benchmarks(), random_audit_sample(), supply_forecast(), supply_forecast_suppressed()

### Community 53 - "client.ts"
Cohesion: 0.04
Nodes (103): API_MODE, apiClient, ApiClientConfig, ApiError, ApiErrorOptions, ApiMode, DEFAULT_CONFIG, InternalRequestOptions (+95 more)

### Community 54 - "handovers/schemas.py"
Cohesion: 0.22
Nodes (9): AntiCollusionIndicatorSchema, HandoverAshaCosignRequest, HandoverInitiateRequest, HandoverInitiateResponse, HandoverKpiResponse, HandoverOfflineConfirmRequest, _validate_child_qr_choice(), HandoverService (+1 more)

### Community 55 - "1. Quickstart, Base URL & Authentication Rules"
Cohesion: 0.20
Nodes (9): 1.1 Local Development Server, 1.2 Authentication Modes, 1.3 Role-Based Payload Differences & HTTP Error Cheat Sheet, 1. Quickstart, Base URL & Authentication Rules, 2. Portal-to-Endpoint Quick Index, 5.2 Exact Mock Routing & Complete Fixtures (`frontend/src/api/mocks/index.ts`), 5. Frontend Contract Drift Audit — Zero Unresolved Drift (`frontend/src/api/` vs Live Backend), PoshanSetu — Complete Frontend API Contract & Integration Audit (+1 more)

### Community 56 - "requestError"
Cohesion: 0.10
Nodes (37): createCdpoAwc(), createCdpoStaff(), createCdpoWatchAction(), decideCdpoIncentive(), getCdpoWatchList(), listCdpoAwcs(), listCdpoStaff(), listCdpoWatchActions() (+29 more)

### Community 57 - "convergence.py"
Cohesion: 0.17
Nodes (18): AwcVisitRecord, _build_gadchiroli_convergence_inputs(), _build_ml_features_for_event(), _classify_high_risk_gap(), CrossPortalConvergenceResponse, CrossPortalDropoffAlert, CrossPortalReconcileRequest, detect_cross_portal_dropoffs() (+10 more)

### Community 58 - "ledger.py"
Cohesion: 0.17
Nodes (16): allowed_verification_paths_for(), _assert_child_qr_active(), assert_pending_handover(), decode_qr_metadata(), _derive_ack_fields(), encode_no_qr_marker(), is_demo_mock_sms(), _maybe_deduct_thr_stock() (+8 more)

### Community 59 - "environment"
Cohesion: 0.12
Nodes (16): environment, ABHA_HMAC_SALT, AUTH_STUB_MODE, AUTO_SEED_SANDBOXES, CORS_ORIGINS, DATABASE_URL, DEMO_TIME_WARP, ENV (+8 more)

### Community 60 - "CentreReportPages.tsx"
Cohesion: 0.10
Nodes (35): QualityScoreRow, growthStatus(), WeightChart(), CentreMonth, CentreReportListPage(), CentreReportPage(), CentreVisitPage(), save() (+27 more)

### Community 61 - "AsyncSession"
Cohesion: 0.11
Nodes (16): CategoryChangeItem, list_category_changes(), list_tenure_records(), migrate_beneficiary(), MigrateBeneficiaryRequest, MigrateBeneficiaryResponse, _scope_beneficiary_query(), TenureRecordItem (+8 more)

### Community 62 - "PostDischargeFollowupRequest"
Cohesion: 0.10
Nodes (13): post_discharge_followup(), CaseDischargeRequest, PostDischargeFollowupRequest, _validate_toggle_reason(), 3.8 Case Management & Strict FSM (`/api/v1/cases`), `GET /api/v1/cases`, `GET /api/v1/cases/{case_id}`, `GET /api/v1/cases/{case_id}/post-discharge-timeline` (+5 more)

### Community 64 - "seed_gadchiroli.py"
Cohesion: 0.04
Nodes (57): compute_district_summary(), compute_supply_forecast(), evaluate_longitudinal_trends(), LongitudinalTrendResult, PostDischargeContext, PriorClinicalVisit, BivAssessment, check_biv() (+49 more)

### Community 65 - "seed_phase3.py"
Cohesion: 0.11
Nodes (16): AdolescentAssessment, AwcDailyTrack, HomeVisit, AuthorizedNominee, BeneficiaryAuthAccount, BeneficiaryKycFrs, FamilyRegistrationRequest, GrievanceTicket (+8 more)

### Community 66 - "GrowthTrajectoryCard.tsx"
Cohesion: 0.24
Nodes (14): MeasurementHistoryItem, computeVelocity(), formatShortDate(), GrowthTrajectoryCard(), renderMainChart(), renderWhzMiniStrip(), GrowthTrajectoryCardProps, MetricView (+6 more)

### Community 67 - "HandoverEventResponse"
Cohesion: 0.17
Nodes (10): asha_cosign_handover(), offline_confirm_handover(), HandoverEventResponse, 3.12 Anti-Ghost Dual-Party Ration Handovers (`/api/v1/handovers`) — QR-First + Yes/No Fallback, `GET /api/v1/handovers`, `GET /api/v1/handovers/kpi`, `POST /api/v1/handovers/asha-cosign`, `POST /api/v1/handovers/{handover_id}/confirm-otp` (+2 more)

### Community 68 - "HandoverOtpStore"
Cohesion: 0.23
Nodes (4): HandoverAckService, HandoverLedgerService, HandoverOtpStore, HandoverOtpConfirmRequest

### Community 69 - "3.19 Tier 2 LightGBM + SHAP Priority Ranker (`/api/v1/ml`)"
Cohesion: 0.22
Nodes (9): 3.19 Tier 2 LightGBM + SHAP Priority Ranker (`/api/v1/ml`), `GET /api/v1/ml/evaluation-metrics`, `GET /api/v1/ml/model-info`, `POST /api/v1/ml/batch-score`, `POST /api/v1/ml/score`, `POST /api/v1/ml/toggle-mode`, MlEvaluationMetricsResponse, MlModelInfo (+1 more)

### Community 70 - "AsyncSession"
Cohesion: 0.12
Nodes (20): acknowledge_case(), cases_status(), cdpo_status(), close_case(), cmam_exit_case(), discharge_case(), get_case_by_referral_code(), get_case_detail() (+12 more)

### Community 71 - "run_nightly_quality_analytics"
Cohesion: 0.28
Nodes (4): compute_nightly_awc_quality_scores(), run_nightly_quality_analytics(), _run_with_db(), test_module3_nightly_quality_analytics_celery_task()

### Community 72 - "get_now"
Cohesion: 0.18
Nodes (5): _resolve_awc_id(), _to_home_visit(), decrypt_pii(), mint_keyed_pseudonym(), get_now()

### Community 73 - "compilerOptions"
Cohesion: 0.11
Nodes (18): compilerOptions, allowImportingTsExtensions, isolatedModules, jsx, lib, module, moduleResolution, noEmit (+10 more)

### Community 74 - "upload_media"
Cohesion: 0.16
Nodes (9): MediaObject, get_media_bytes(), get_media_metadata(), _load_authorized_media(), media_status(), MediaMetadataResponse, _parse_optional_dt(), _parse_optional_float() (+1 more)

### Community 75 - "dependencies"
Cohesion: 0.15
Nodes (13): dependencies, jspdf@^2.5.2, localforage@^1.10.0, qrcode@^1.5.4, react@^18.3.1, react-dom@^18.3.1, react-i18next@^15.4.0, react-router-dom@^6.28.0 (+5 more)

### Community 76 - "autoTranslate.ts"
Cohesion: 0.20
Nodes (15): ATTRIBUTES, column(), fixAttributes(), fixText(), original, originalAttr, SKIP, startAutoTranslate() (+7 more)

### Community 77 - "seed_phase4.py"
Cohesion: 0.33
Nodes (7): _seed_awc_directory(), _seed_immunizations(), _seed_incentives(), _seed_maternal_continuity(), seed_phase4(), _seed_security_incidents(), _seed_watch_actions()

### Community 78 - ".submit_ack"
Cohesion: 0.18
Nodes (6): enforce_rate_limit(), get_public_ack_prompt(), submit_public_ack(), HandoverAckSubmitRequest, HandoverAckSubmitResponse, HandoverAckViewResponse

### Community 80 - "test_section5_cursor_pagination_role_views_splits_and_pinned_deps"
Cohesion: 0.38
Nodes (3): test_section4_former_500_paths_and_input_validation_bounds(), test_section5_cursor_pagination_role_views_splits_and_pinned_deps(), test_section5_observability_health_ml_and_production_mode()

### Community 81 - "AncManagement.tsx"
Cohesion: 0.13
Nodes (26): AncInterventionResponse, PhcAncAlertItem, AncApiActionType, AncClearanceDraft, AncClearanceType, AncManagementList(), handleVitalsChange(), openStage1Editor() (+18 more)

### Community 82 - "FamilyDashboard.tsx"
Cohesion: 0.22
Nodes (21): useWords(), FamilyDashboardPage(), FamilyQrPage(), FamilyServicePage(), History(), Icon(), KeyValue(), Line() (+13 more)

### Community 83 - "services"
Cohesion: 0.14
Nodes (13): generateValue, key, sync, value, services, buildCommand, envVars, healthCheckPath (+5 more)

### Community 84 - "who_lms.py"
Cohesion: 0.12
Nodes (14): _validate_discharge_weight_plausibility(), adjust_height_for_posture(), calculate_who_zscores(), compute_lms_zscore(), _interpolate_lenhei_lms(), _normalize_posture(), _normalize_sex(), _sd_cutoff() (+6 more)

### Community 85 - "phase4Mocks.ts"
Cohesion: 0.10
Nodes (24): asRecord(), awcs, currentFreezeState(), currentMonth, ensureIncentives(), handlePhase4Mock(), immunizationRecords, incentives (+16 more)

### Community 86 - "test_suppression.py"
Cohesion: 0.27
Nodes (5): apply_geo_suppression(), suppress_1d_counts(), suppress_dict_counts(), suppress_table_rows(), test_small_cell_1d_and_2d_suppression_prevents_back_calculation()

### Community 87 - "governance/router.py"
Cohesion: 0.11
Nodes (20): verify_audit_chain(), SecurityIncident, build_ndgfp_export(), audit_status(), audit_verify(), create_incident(), get_validation_report(), _incident_district_filter() (+12 more)

### Community 88 - ".get_phc_inbox"
Cohesion: 0.14
Nodes (6): _build_case_cursor_filter(), CaseQueryService, PhcInboxItem, PhcInboxResponse, PostDischargeMeasurementItem, PostDischargeTimelineResponse

### Community 89 - "BaseModel"
Cohesion: 0.18
Nodes (11): acknowledge_escalation(), CaseAcknowledgeRequest, CaseEscalationAckRequest, CaseEscalationAckResponse, CaseTransitionRequest, CaseWatchActionRequest, CaseWatchActionResponse, ClosureProofPayload (+3 more)

### Community 90 - "buildSectorSample"
Cohesion: 0.40
Nodes (6): buildSectorSample(), day(), iso(), round1(), round2(), sampleRandom()

### Community 91 - "handovers/router.py"
Cohesion: 0.13
Nodes (12): ack_status(), confirm_handover_otp(), get_handover_kpi(), handovers_status(), initiate_handover(), list_handovers(), qr_status(), verify_qr_endpoint() (+4 more)

### Community 92 - "create_access_token"
Cohesion: 0.29
Nodes (5): create_access_token(), decode_access_token(), _get_jwt_secret(), _dep(), resolve_principal_from_headers()

### Community 93 - "3.22 District Analytics & Supply Forecast (`/api/v1/analytics`)"
Cohesion: 0.20
Nodes (10): 3.22 District Analytics & Supply Forecast (`/api/v1/analytics`), `GET /api/v1/analytics/cross-portal-dropoffs`, `GET /api/v1/analytics/district-summary`, `GET /api/v1/analytics/nfhs-benchmarks`, `GET /api/v1/analytics/random-audit-sample`, `GET /api/v1/analytics/supply-forecast`, `GET /api/v1/analytics/supply-forecast/suppressed`, `POST /api/v1/analytics/cross-portal-dropoffs/reconcile` (+2 more)

### Community 94 - "3.23 Demo Harness & Mock SMS Viewer (`/api/v1/demo` — `ENV=demo` Only)"
Cohesion: 0.40
Nodes (5): 3.23 Demo Harness & Mock SMS Viewer (`/api/v1/demo` — `ENV=demo` Only), `GET /api/v1/demo/mock-sms-outbox`, `POST /api/v1/demo/reset`, `POST /api/v1/demo/switch-role`, `POST /api/v1/demo/time-warp`

### Community 95 - "useHold"
Cohesion: 0.31
Nodes (9): installGlobalButtonHaptics(), vibrateConfirm(), vibrateHoldStep(), vibrateTap(), useHold(), keyDown(), keyUp(), start() (+1 more)

### Community 96 - "3.7 FHIR R4/R4B Clinical Interoperability (`/api/v1/fhir`)"
Cohesion: 0.50
Nodes (4): 3.7 FHIR R4/R4B Clinical Interoperability (`/api/v1/fhir`), `GET /api/v1/fhir/cases/{case_id}/discharge-bundle`, `GET /api/v1/fhir/cases/{case_id}/referral-bundle`, `POST /api/v1/fhir/parse-rch-bundle`

### Community 97 - "FamilyConsent.tsx"
Cohesion: 0.04
Nodes (68): ConsentGrantsPayload, HandoverKpiResponse, InitiateOtpResponse, MeasurementListResponse, DEFAULTS, Settings, SettingsContext, SettingsValue (+60 more)

### Community 98 - "services"
Cohesion: 0.22
Nodes (8): depends_on, ports, image, services, frontend, redis, volumes, postgres_data

### Community 99 - "clock.py"
Cohesion: 0.05
Nodes (41): reset_mo_caps_async(), _cached_settings(), get_settings(), _is_weak_or_dev_secret(), require_demo_mode(), Settings, validate_runtime_security(), get_counter_status() (+33 more)

### Community 100 - "test_clinical_engine.py"
Cohesion: 0.20
Nodes (14): build_hbnc_schedule(), evaluate_maternal_anc(), evaluate_newborn_birth(), MaternalAncInput, NewbornBirthInput, clinical_status(), evaluate_birth(), evaluate_maternal() (+6 more)

### Community 101 - "args"
Cohesion: 0.25
Nodes (9): VITE_API_BASE_URL, VITE_API_MODE, VITE_ENV, VITE_USE_MOCKS, build, args, context, dockerfile (+1 more)

### Community 104 - "scripts"
Cohesion: 0.40
Nodes (5): scripts, build, dev, test, typecheck

### Community 107 - "backend"
Cohesion: 0.29
Nodes (7): depends_on, ports, postgres, redis, condition, condition, backend

### Community 108 - "postgres"
Cohesion: 0.29
Nodes (7): POSTGRES_DB, POSTGRES_PASSWORD, POSTGRES_USER, environment, image, volumes, postgres

### Community 109 - "healthcheck"
Cohesion: 0.43
Nodes (7): interval, retries, start_period, test, timeout, healthcheck, healthcheck

### Community 111 - "familyStore.ts"
Cohesion: 0.10
Nodes (19): SmsSettings(), MEMBER_ART, ASHA_PHONE, DatedRow, FAMILY_MEMBERS, FamilyKyc, FamilyMember, MAX_MEMBERS (+11 more)

### Community 114 - "normalize_oedema_grade"
Cohesion: 0.13
Nodes (7): evaluate_appetite_test(), evaluate_child_protocol_2023(), get_appetite_test_thresholds(), normalize_oedema_grade(), Protocol2023Assessment, check_appetite_test(), test_appetite_test_brackets_and_4_level_oedema_pure()

### Community 116 - "BatchTriageToggleRequest"
Cohesion: 0.16
Nodes (9): log_case_watch_action(), toggle_batch_triage(), toggle_shadow_mode(), BatchTriageToggleRequest, BlockTriageStateResponse, ShadowModeToggleRequest, 3.10 CDPO Triage Circuit Breakers (`/api/v1/cdpo`), `POST /api/v1/cdpo/batch-triage` (+1 more)

### Community 119 - "run_benchmark.py"
Cohesion: 0.20
Nodes (6): _build_splink_settings(), _benchmark_clinical_and_latency(), _benchmark_ingestion(), _benchmark_splink(), main(), _typo_drift()

### Community 120 - "evaluate_clinical_measurement"
Cohesion: 0.18
Nodes (10): ClinicalEvaluateApiRequest, ClinicalMeasurementRequest, effective_local_today(), evaluate_clinical_measurement(), evaluate_measurement(), test_dirty_measurement_produces_zero_clinical_flags(), test_early_warning_trends_and_post_discharge_relapse(), test_infant_under_6m_sam_always_complicated_express_lane() (+2 more)

### Community 124 - "record_maternal_visit"
Cohesion: 0.14
Nodes (11): AppetiteTestRequest, AppetiteTestResponse, MaternalVisitRequest, MaternalVisitResponse, _parse_hypertension(), record_maternal_visit(), 3.18 Tier 1 Clinical Decision Engine (`/api/v1/clinical`), `POST /api/v1/clinical/appetite-test` (+3 more)

### Community 142 - "get_compressed_lms_bundle"
Cohesion: 0.16
Nodes (10): quality_status(), who_lms_bundle(), get_compressed_lms_bundle(), _load_lms_tables(), _run_sync_no_await(), test_quality_router_who_lms_bundle_endpoint(), 4.1 Locked Backend String Enums (`backend/app/shared/enums.py`), 4.2 End-to-End Call Recipes (5 Storyboard Flows) (+2 more)

### Community 143 - "guides.ts"
Cohesion: 0.16
Nodes (12): GuideBanner(), toggle(), FollowUp, GUIDE_GAP_DAYS, GUIDE_TONE, GuideId, GuideRecord, GUIDES (+4 more)

### Community 144 - "BlockSupplyForecast"
Cohesion: 0.19
Nodes (6): BlockSupplyForecast, build_block_supply_forecast(), SupplyItemSnapshot, suppress_supply_forecasts(), test_supply_forecast_single_source_of_truth_thresholds_and_labels(), test_module7_analytics_supply_math_suppression_and_zero_pii()

### Community 145 - "notification_delivery_webhook"
Cohesion: 0.18
Nodes (8): dispatch_safe_notification(), FlushDigestRequest, notification_delivery_webhook(), NotificationWebhookPayload, 3.21 Notification Firewall, Digest Queue & Templates (`/api/v1/webhooks`, `/api/v1/notifications`), `GET /api/v1/webhooks/templates`, `POST /api/v1/notifications/flush-digest`, `POST /api/v1/webhooks/dispatch-safe`

### Community 146 - "test_module6_voice_httpx_mock_and_notifications_mock_outbox"
Cohesion: 0.21
Nodes (5): test_module1_reference_files_and_live_seeded_database(), test_module2_live_ingestion_messy_csv_idempotency_bulk_and_fhir(), test_module3_quality_guardian_endpoints_and_live_centre_analytics(), test_module5_ml_cross_process_determinism_metrics_and_toggle(), test_module6_voice_httpx_mock_and_notifications_mock_outbox()

### Community 147 - "build_sandbox_credentials"
Cohesion: 0.24
Nodes (8): build_sandbox_credentials(), _cleanup_sandbox(), format_credentials_table(), _main(), SandboxCredential, _sandboxes_already_seeded(), seed_all_sandboxes(), test_seed_sandboxes_imports_and_credentials_matrix()

### Community 149 - "maternal_lifecycle_exit"
Cohesion: 0.36
Nodes (5): get_beneficiary_do_now_checklist_endpoint(), get_case_do_now_checklist_endpoint(), get_maternal_timeline(), maternal_lifecycle_exit(), MaternalExitRequest

### Community 150 - "flush_queued_digests"
Cohesion: 0.28
Nodes (4): DigestFlushResponse, DigestGroupSummary, flush_queued_digests(), flush_digest_notifications()

### Community 151 - "csv"
Cohesion: 0.29
Nodes (4): _awc_lookup(), _load_csv_rows(), AwcNode, load_gadchiroli_awcs()

### Community 152 - "3.16 Ingestion Pipelines (`/api/v1/ingest` & `/api/v1/measurements`)"
Cohesion: 0.25
Nodes (7): RegisterBulkRow, 3.16 Ingestion Pipelines (`/api/v1/ingest` & `/api/v1/measurements`), `GET /api/v1/ingest/batches`, `GET /api/v1/ingest/batches/{batch_id}/receipt`, `POST /api/v1/ingest/poshan-csv`, `POST /api/v1/ingest/rch-uwin`, `POST /api/v1/ingest/register-bulk`

### Community 153 - "project_case_list_item"
Cohesion: 0.29
Nodes (4): project_case_list_item(), CaseNamedListItem, CasePhcConsentedListItem, CasePseudonymisedListItem

### Community 155 - "_predict_probs_and_shap"
Cohesion: 0.43
Nodes (4): _extract_positive_shap_matrix(), _extract_positive_shap_vector(), _get_explainers(), _predict_probs_and_shap()

### Community 156 - "run_flush_notification_digests"
Cohesion: 0.38
Nodes (3): flush_notification_digests(), run_flush_notification_digests(), _run_with_db()

### Community 157 - "vite.config.ts"
Cohesion: 0.29
Nodes (6): vite@^6.0.3, vite-plugin-pwa@^0.21.1, @vitejs/plugin-react@^4.3.4, vite, vite-plugin-pwa, @vitejs/plugin-react

### Community 159 - "run_age_out_children_over_6y"
Cohesion: 0.40
Nodes (3): age_out_children_over_6y(), execute_job(), run_age_out_children_over_6y()

### Community 160 - "ActiveOtpCard.tsx"
Cohesion: 0.70
Nodes (4): ActiveOtpCard(), formatCountdown(), formatOtpCode(), otpPurposeText()

### Community 161 - "useLocalName"
Cohesion: 0.60
Nodes (3): useLocalName(), DEVANAGARI, localName()

### Community 164 - "3.17 Anthropometric Quality Guardian (`/api/v1/quality`)"
Cohesion: 0.50
Nodes (4): 3.17 Anthropometric Quality Guardian (`/api/v1/quality`), `GET /api/v1/quality/awc-scores`, `GET /api/v1/quality/scale-drift-alerts`, `GET /api/v1/quality/who-lms-bundle`

### Community 168 - "html5-qrcode"
Cohesion: 0.67
Nodes (3): html5-qrcode@^2.3.8, readPhoto(), html5-qrcode

## Knowledge Gaps
- **46 thin communities (<3 nodes) omitted from report** — run `graphify query` to explore isolated nodes.

## Suggested Questions
_Questions this graph is uniquely positioned to answer:_

- **Why does `PoshanSetu — Complete Frontend API Contract & Integration Audit` connect `1. Quickstart, Base URL & Authentication Rules` to `3. Complete Endpoint Reference (All 102 Paths / 103 Operations)`, `get_compressed_lms_bundle`?**
  _High betweenness centrality (0.267) - this node is a cross-community bridge._
- **Are the 86 inferred relationships involving `Role` (e.g. with `query_live_cross_portal_dropoffs()` and `PrincipalWithPrefs`) actually correct?**
  _`Role` has 86 INFERRED edges - model-reasoned connections that need verification._
- **Should `apply_rls_context` be split into smaller, more focused modules?**
  _Cohesion score 0.1195436507936508 - nodes in this community are weakly interconnected._
- **Why does `3. Complete Endpoint Reference (All 102 Paths / 103 Operations)` connect `3. Complete Endpoint Reference (All 102 Paths / 103 Operations)` to `3.7 FHIR R4/R4B Clinical Interoperability (`/api/v1/fhir`)`, `HandoverEventResponse`, `3.17 Anthropometric Quality Guardian (`/api/v1/quality`)`, `HandoverService`, `3.19 Tier 2 LightGBM + SHAP Priority Ranker (`/api/v1/ml`)`, `auth/service.py`, `notification_delivery_webhook`, `hmac`, `BatchTriageToggleRequest`, `1. Quickstart, Base URL & Authentication Rules`, `3.16 Ingestion Pipelines (`/api/v1/ingest` & `/api/v1/measurements`)`, `PostDischargeFollowupRequest`, `record_maternal_visit`, `3.22 District Analytics & Supply Forecast (`/api/v1/analytics`)`, `3.23 Demo Harness & Mock SMS Viewer (`/api/v1/demo` — `ENV=demo` Only)`?**
  _High betweenness centrality (0.248) - this node is a cross-community bridge._
- **Are the 3 inferred relationships involving `apply_rls_context()` (e.g. with `auth_stub.py` and ``GET /api/v1/cases``) actually correct?**
  _`apply_rls_context()` has 3 INFERRED edges - model-reasoned connections that need verification._
- **Should `.get_pending_otp` be split into smaller, more focused modules?**
  _Cohesion score 0.12258064516129032 - nodes in this community are weakly interconnected._
- **Why does `get_now()` connect `get_now` to `apply_rls_context`, `.get_pending_otp`, `uuid`, `asha/router.py`, `oversight/router.py`, `demo/router.py`, `3. Complete Endpoint Reference (All 102 Paths / 103 Operations)`, `log_audit_event`, `aww/service.py`, `analytics/live_queries.py`, `immunizations/service.py`, `hmac`, `validate_maternal_lmp_and_week`, `sqlalchemy`, `maternal_lifecycle_exit`, `flush_queued_digests`, `set_system_rls_context`, `_resolve_checklist_context`, `build_maternal_timeline`, `splink_engine.py`, `pipeline.py`, `run_age_out_children_over_6y`, `stock/service.py`, `.resend_otp`, `dispatcher.py`, `HandoverService`, `identity/service.py`, `MeasurementReadOnly`, `test_ml_ranker.py`, `auth/service.py`, `train_and_save_tier2_models`, `enums.py`, `beneficiary/service.py`, `handovers/schemas.py`, `convergence.py`, `ledger.py`, `AsyncSession`, `test_clock_uses_shared_pool_and_warns_on_unreachable_redis`, `seed_gadchiroli.py`, `seed_phase3.py`, `HandoverOtpStore`, `run_nightly_quality_analytics`, `upload_media`, `.submit_ack`, `governance/router.py`, `.get_phc_inbox`, `BaseModel`, `notification_delivery_webhook`, `create_access_token`, `test_module6_voice_httpx_mock_and_notifications_mock_outbox`, `clock.py`, `test_clinical_engine.py`, `normalize_oedema_grade`, `BatchTriageToggleRequest`, `evaluate_clinical_measurement`, `record_maternal_visit`?**
  _High betweenness centrality (0.148) - this node is a cross-community bridge._