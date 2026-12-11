# Graph Report - PoshanSetu  (2026-12-11)

## Corpus Check
- 359 files · ~413,510 words
- Verdict: corpus is large enough that graph structure adds value.
- Unclassified: 33 file(s) not represented in the graph (top: (none) 16, .csv 11, .example 2)

## Summary
- 4488 nodes · 18685 edges · 135 communities (101 shown, 34 thin omitted)
- Extraction: 95% EXTRACTED · 5% INFERRED · 0% AMBIGUOUS · INFERRED: 964 edges (avg confidence: 0.92)
- Token cost: 0 input · 0 output

## Graph Freshness
- Built from commit: `af618dd5`
- Run `git rev-parse HEAD` and compare to check if the graph is stale.
- Run `graphify update .` after code changes (no API cost).

## Community Hubs (Navigation)
- Role
- apply_rls_context
- get_settings
- auth/service.py
- asha/router.py
- types.ts
- stock/service.py
- demo/service.py
- MorePages.tsx
- FamilyDashboard.tsx
- CentreReportPages.tsx
- config.py
- parsers.py
- aww/service.py
- seed_gadchiroli.py
- getMockFixture
- handovers/router.py
- protocol_2023.py
- immunizations/service.py
- hmac
- sqlalchemy
- phase3Client.ts
- test_module6_voice_httpx_mock_and_notifications_mock_outbox
- CitizenPages.tsx
- log_audit_event
- get_now
- splink_engine.py
- mocks/index.ts
- pipeline.py
- GrowthTrajectoryCard.tsx
- SupervisorPages.tsx
- App.tsx
- CaseTransitionService
- CaseService
- parser.py
- dispatcher.py
- HandoverService
- ShadowModeToggleRequest
- PoshanApiClient
- qr.py
- portalState.ts
- test_hour0_contract.py
- SignaturePad
- test_ml_ranker.py
- auth/service.py
- seed_phase4.py
- Settings
- startAutoTranslate
- cases/schemas.py
- beneficiary/service.py
- package.json
- buildMockSupplyForecast
- client.ts
- ledger.py
- PoshanSetu — Complete Frontend API Contract & Integration Audit
- CdpoMorePages.tsx
- analytics/live_queries.py
- .initiate_handover
- environment
- GuidePages.tsx
- identity/service.py
- CaseCloseRequest
- .get_phc_inbox
- pydantic
- test_phase4_voice_notif_analytics.py
- HandoverEventResponse
- HandoverOtpStore
- 3.19 Tier 2 LightGBM + SHAP Priority Ranker (`/api/v1/ml`)
- cases/router.py
- enums.py
- compilerOptions
- upload_media
- dependencies
- autoTranslate.ts
- notification_delivery_webhook
- i18n/index.ts
- set_system_rls_context
- AncManagement.tsx
- services
- who_lms.py
- phase4Client.ts
- suppress_table_rows
- Role
- maternal_lifecycle_exit
- toDateKey
- run_nightly_quality_analytics
- export_discharge_bundle
- .resend_otp
- 3.22 District Analytics & Supply Forecast (`/api/v1/analytics`)
- useHold
- Icon
- layout.tsx
- services
- _dispose_db_pool
- test_dev_b_spec_audit.py
- args
- run_flush_notification_digests
- scripts
- dispose_db_pool_between_tests
- backend
- postgres
- healthcheck
- test_section5_cursor_pagination_role_views_splits_and_pinned_deps
- IngestionBatch
- _dispose_db_pool
- _dispose_db_pool
- NotificationLog
- start.sh
- README.md
- vercel.json
- notification_delivery_webhook
- Beneficiary
- flush_queued_digests

## God Nodes (most connected - your core abstractions)
1. `get_now()` - 261 edges
2. `set_system_rls_context()` - 228 edges
3. `log_audit_event()` - 170 edges
4. `apply_rls_context()` - 148 edges
5. `Icon()` - 133 edges
6. `Role` - 130 edges
7. `Header()` - 117 edges
8. `LanguageSelect()` - 117 edges
9. `post()` - 115 edges
10. `Beneficiary` - 106 edges

## Surprising Connections (you probably didn't know these)
- ``POST /api/v1/cases/{case_id}/post-discharge-followup`` --references--> `PostDischargeFollowupRequest`  [INFERRED]
  docs/FRONTEND_API_CONTRACT.md → backend/app/cases/schemas.py
- ``POST /api/v1/voice/triage`` --references--> `VoiceTriageRequest`  [INFERRED]
  docs/FRONTEND_API_CONTRACT.md → backend/app/voice/clinical_voice_parser.py
- ``POST /api/v1/ml/score`` --references--> `ChildMlFeatures`  [INFERRED]
  docs/FRONTEND_API_CONTRACT.md → backend/app/ml_ranker/features.py
- ``POST /api/v1/cdpo/batch-triage`` --references--> `BatchTriageToggleRequest`  [INFERRED]
  docs/FRONTEND_API_CONTRACT.md → backend/app/cases/schemas.py
- ``POST /api/v1/cases/{case_id}/acknowledge`` --references--> `CaseAcknowledgeRequest`  [INFERRED]
  docs/FRONTEND_API_CONTRACT.md → backend/app/cases/schemas.py

## Import Cycles
- None detected.

## Communities (135 total, 34 thin omitted)

### Community 0 - "Role"
Cohesion: 0.22
Nodes (24): sam_nrc_open_case_filters(), _awc_directory_scope_filters(), block_summary(), compute_incentives(), create_awc(), create_staff(), create_watch_action(), decide_incentive() (+16 more)

### Community 1 - "apply_rls_context"
Cohesion: 0.13
Nodes (29): _action_response(), _approval_response(), _awc_response(), get_awcs(), get_block_summary(), get_incentives(), get_staff(), get_sync_logs() (+21 more)

### Community 2 - "get_settings"
Cohesion: 0.06
Nodes (32): OtpChallenge, AuthOtpStore, consume_db_otp_challenge(), hash_phone_identifier(), is_staging_master_otp_match(), load_db_otp_challenge(), persist_db_otp_challenge(), _write() (+24 more)

### Community 3 - "auth/service.py"
Cohesion: 0.09
Nodes (31): build_nightly_worklists(), run_build_nightly_worklists(), run_missed_anc_watchdog(), run_sla_watchdog(), run_spawn_post_discharge_tasks(), _run_with_db(), sla_watchdog(), spawn_post_discharge_tasks() (+23 more)

### Community 4 - "asha/router.py"
Cohesion: 0.14
Nodes (26): AshaVisit, CommunityMuacScreening, FrontlineFlag, acknowledge_frontline_flag(), asha_status(), AshaVisitCompleteRequest, AshaVisitCreateRequest, AshaVisitResponse (+18 more)

### Community 5 - "types.ts"
Cohesion: 0.02
Nodes (108): 5.3 Strict TypeScript Model Sync (`frontend/src/api/types.ts`), `POST /api/v1/webhooks/notifications`, AcknowledgementAssuranceLevel, AncInterventionHistoryItem, AncInterventionResponse, AntiCollusionIndicator, AntiCollusionIndicatorCode, ApiErrorBody (+100 more)

### Community 6 - "stock/service.py"
Cohesion: 0.06
Nodes (49): _load_awc_hierarchy_map(), WorkerTask, create_centre_visit(), create_worker_task(), list_centre_visits(), list_centre_workers(), list_fraud_alerts(), list_oversight_grievances() (+41 more)

### Community 7 - "demo/service.py"
Cohesion: 0.09
Nodes (25): create_access_token(), decode_access_token(), generate_refresh_token(), _get_jwt_secret(), hash_refresh_token(), refresh_expiry_from_now(), reset_mo_caps_async(), demo_status() (+17 more)

### Community 8 - "MorePages.tsx"
Cohesion: 0.04
Nodes (73): completeAshaVisit(), saveDoctorTriage(), BeneficiaryDetailNamedResponse, HELP_STEPS, helpTopic(), previousPath(), visited, countAllPendingOutboxItems() (+65 more)

### Community 9 - "FamilyDashboard.tsx"
Cohesion: 0.17
Nodes (25): useWords(), useLocalName(), localName(), FamilyDashboardPage(), FamilyQrPage(), FamilyServicePage(), History(), Icon() (+17 more)

### Community 10 - "CentreReportPages.tsx"
Cohesion: 0.22
Nodes (18): QualityScoreRow, CentreMonth, CentreReportListPage(), CentreReportPage(), CompareCentresPage(), formatSuppressedCount(), Line(), Mini() (+10 more)

### Community 11 - "config.py"
Cohesion: 0.09
Nodes (14): _is_weak_or_dev_secret(), require_demo_mode(), validate_runtime_security(), create_app(), http_exception_handler(), request_id_and_structured_logging(), unhandled_exception_handler(), validation_exception_handler() (+6 more)

### Community 12 - "parsers.py"
Cohesion: 0.10
Nodes (25): _awc_lookup(), _normalize_row_dict(), _parse_bool(), _parse_date(), _parse_migration_and_school(), _parse_optional_bool(), _parse_optional_date(), _parse_optional_datetime() (+17 more)

### Community 13 - "aww/service.py"
Cohesion: 0.14
Nodes (33): HomeVisit, approve_registration_request(), create_home_visit(), get_centre_status(), get_daily_track(), list_home_visits(), list_registration_requests(), list_women_and_adolescents() (+25 more)

### Community 14 - "seed_gadchiroli.py"
Cohesion: 0.07
Nodes (29): compute_district_summary(), DistrictSummaryKPI, BlockSupplyForecast, build_block_supply_forecast(), compute_supply_forecast(), SupplyItemSnapshot, BivRootCause, _chunked_execute() (+21 more)

### Community 15 - "getMockFixture"
Cohesion: 0.08
Nodes (37): ackMockGiven(), buildPostDischargeTimeline(), changeMockCase(), defaultConsentsMap(), getLiveMockCases(), getMockFixture(), givenToHandover(), grantMockConsent() (+29 more)

### Community 16 - "handovers/router.py"
Cohesion: 0.14
Nodes (8): ack_status(), get_handover_kpi(), handovers_status(), list_handovers(), qr_status(), sign_batch_qr_endpoint(), sign_child_card_qr_endpoint(), verify_qr_endpoint()

### Community 17 - "protocol_2023.py"
Cohesion: 0.20
Nodes (6): evaluate_appetite_test(), evaluate_child_protocol_2023(), get_appetite_test_thresholds(), normalize_oedema_grade(), Protocol2023Assessment, test_appetite_test_brackets_and_4_level_oedema_pure()

### Community 18 - "immunizations/service.py"
Cohesion: 0.20
Nodes (15): get_beneficiary_immunizations(), get_due_immunizations(), get_schedule_defaults(), post_immunization_record(), post_seed_schedule(), _add_months(), beneficiary_records(), _due_date_for() (+7 more)

### Community 19 - "hmac"
Cohesion: 0.07
Nodes (50): consent_status(), get_consent_history(), initiate_otp(), initiate_revoke_otp(), offline_witness(), renew_consent(), revoke_consent(), verify_otp() (+42 more)

### Community 20 - "sqlalchemy"
Cohesion: 0.04
Nodes (53): upgrade(), upgrade(), upgrade(), upgrade(), upgrade(), upgrade(), upgrade(), VhsndMobilization (+45 more)

### Community 21 - "phase3Client.ts"
Cohesion: 0.06
Nodes (61): handlePhase3Mock(), MOCK_LOW_STOCK_THRESHOLDS, MOCK_STOCK_DISPLAY_NAMES, MockActiveOtpEntry, mockActiveOtps, mockCentreStatus, mockDailyChildren, mockFraudAlerts (+53 more)

### Community 22 - "test_module6_voice_httpx_mock_and_notifications_mock_outbox"
Cohesion: 0.15
Nodes (4): assert_no_pii_in_template_vars(), assert_no_pii_in_text(), sanitize_notification_text(), test_module6_voice_httpx_mock_and_notifications_mock_outbox()

### Community 23 - "CitizenPages.tsx"
Cohesion: 0.07
Nodes (41): PhotoButton(), CATEGORIES, CENTRES, eddFromWeek(), FAMILY_TABS, FamilyHeader(), FamilyHelpPage(), submitTicket() (+33 more)

### Community 24 - "log_audit_event"
Cohesion: 0.14
Nodes (13): CaseDischargeService, _validate_measurement(), _validate_structured_proof(), _validate_discharge_weight_plausibility(), validate_transition(), fetch_scoped_case(), get_active_phc_consent(), has_text() (+5 more)

### Community 25 - "get_now"
Cohesion: 0.09
Nodes (23): _add_unique(), _assert_scope(), build_do_now_checklist(), DoNowChecklistItem, DoNowChecklistResponse, get_beneficiary_do_now_checklist(), get_case_do_now_checklist(), _resolve_checklist_context() (+15 more)

### Community 26 - "splink_engine.py"
Cohesion: 0.06
Nodes (43): BeneficiaryDetailNamedResponse, BeneficiaryPhcConsentedResponse, IdentityMintRequest, MotherChildLinkResultItem, _require_view_in_schema(), SplinkAutoMergeItem, SplinkQueueCreatedItem, SplinkQueuePseudonymisedItem (+35 more)

### Community 27 - "mocks/index.ts"
Cohesion: 0.03
Nodes (83): ASSURANCE, buildSectorSample(), CHILD_NAMES, ConsentChoices, day(), iso(), MOCK_APPETITE_TEST, MOCK_AUDIT_VERIFY (+75 more)

### Community 28 - "pipeline.py"
Cohesion: 0.05
Nodes (53): SyncOutboxService, CaseIntakeService, compute_row_sha256(), InMemoryFingerprintRegistry, _normalize_value(), _child_canonical_fields(), _fhir_immunization_vaccine_code(), ingest_poshan_file() (+45 more)

### Community 29 - "GrowthTrajectoryCard.tsx"
Cohesion: 0.24
Nodes (14): MeasurementHistoryItem, computeVelocity(), formatShortDate(), GrowthTrajectoryCard(), renderMainChart(), renderWhzMiniStrip(), GrowthTrajectoryCardProps, MetricView (+6 more)

### Community 30 - "SupervisorPages.tsx"
Cohesion: 0.04
Nodes (132): getAccountabilityKpis(), getSystemValidationReport(), HandoverKpiResponse, PhcInboxItem, PhcInboxResponse, HomePage(), usePrincipal(), AskBox() (+124 more)

### Community 32 - "App.tsx"
Cohesion: 0.06
Nodes (105): saveCounterReferralNote(), usePortalState(), EvaluatedMeasurement, App(), ArrivalRoute(), CaseRoute(), EVERYONE, FRONTLINE (+97 more)

### Community 33 - "CaseTransitionService"
Cohesion: 0.31
Nodes (3): validate_ownership_invariants(), BlockTriageStateResponse, CaseTransitionService

### Community 35 - "parser.py"
Cohesion: 0.31
Nodes (9): _extract_awc_id(), _extract_codes(), _extract_patient_name(), _extract_source_ref(), FhirRchParser, _get_bucket(), _match_subject_key(), _parse_date() (+1 more)

### Community 36 - "dispatcher.py"
Cohesion: 0.21
Nodes (9): _extract_ulca_endpoint(), _get_ulca_pipeline_config(), run_voice_triage(), _normalize_spoken_numbers(), parse_clinical_voice(), _parse_int_token(), VoiceTriageRequest, VoiceTriageResponse (+1 more)

### Community 37 - "HandoverService"
Cohesion: 0.26
Nodes (10): QrService, QrBatchSignRequest, QrBatchSignResponse, QrChildCardSignRequest, QrChildCardSignResponse, HandoverService, 3.11 QR Cryptographic Signing & Verification (`/api/v1/qr`), `POST /api/v1/qr/sign-batch` (+2 more)

### Community 38 - "ShadowModeToggleRequest"
Cohesion: 0.22
Nodes (6): acknowledge_escalation(), toggle_shadow_mode(), ShadowModeToggleRequest, 3.10 CDPO Triage Circuit Breakers (`/api/v1/cdpo`), `POST /api/v1/cdpo/batch-triage`, `POST /api/v1/cdpo/shadow-mode`

### Community 39 - "PoshanApiClient"
Cohesion: 0.08
Nodes (10): 5.1 Transport, Auth Lifecycle & HTTP Client Fixes (`frontend/src/api/client.ts`), clearPersistedAuthState(), deviceIdFor(), isDemoFrontendEnv(), PoshanApiClient, failed(), shiftSampleDates(), shift() (+2 more)

### Community 40 - "qr.py"
Cohesion: 0.33
Nodes (12): compute_qr_sig8(), _fail_verify(), _get_qr_secret(), is_yymm_expired(), sign_child_card_qr(), sign_referral_slip_qr(), sign_thr_batch_qr(), _validate_token_part() (+4 more)

### Community 41 - "portalState.ts"
Cohesion: 0.09
Nodes (27): addAwwNewCaseFlag(), addCommunityMuac(), AshaScheduledVisit, AwwNewCaseFlag, CommunityMuacRecord, ComplicationKey, CounterReferralNote, createInitialState() (+19 more)

### Community 42 - "test_hour0_contract.py"
Cohesion: 0.06
Nodes (22): CaseIntakeResultDTO, StubCaseIntakeService, get_redis_client(), ConsentPurpose, MaternalBirthRecordDTO, FhirRchParserProtocol, StubFhirRchParser, BeneficiaryMintDTO (+14 more)

### Community 43 - "SignaturePad"
Cohesion: 0.47
Nodes (4): SignaturePad(), move(), point(), start()

### Community 44 - "test_ml_ranker.py"
Cohesion: 0.06
Nodes (42): persist_tier2_ml_mode(), sync_tier2_ml_mode_from_db(), ChildMlFeatures, extract_features_from_history(), is_monsoon_month(), map_shap_drivers_to_actions(), ProtocolActionItem, batch_score_beneficiaries() (+34 more)

### Community 45 - "auth/service.py"
Cohesion: 0.08
Nodes (50): auth_status(), forgot_mpin_initiate(), initiate_mobile_update(), login(), logout(), me(), process_sync_outbox(), refresh() (+42 more)

### Community 46 - "seed_phase4.py"
Cohesion: 0.33
Nodes (7): _seed_awc_directory(), _seed_immunizations(), _seed_incentives(), _seed_maternal_continuity(), seed_phase4(), _seed_security_incidents(), _seed_watch_actions()

### Community 47 - "Settings"
Cohesion: 0.14
Nodes (6): _cached_settings(), is_local_db_host(), normalize_async_database_url(), normalize_sync_database_url(), Settings, test_neon_url_ssl_cors_and_jwt_alias_normalization()

### Community 48 - "startAutoTranslate"
Cohesion: 0.60
Nodes (5): startAutoTranslate(), flush(), onRoute(), run(), schedule()

### Community 49 - "cases/schemas.py"
Cohesion: 0.14
Nodes (28): project_case_list_item(), BatchTriageToggleRequest, CaseAcknowledgeRequest, CaseCmamExitRequest, CaseEscalationAckRequest, CaseEscalationAckResponse, CaseEscortRequest, CaseListResponse (+20 more)

### Community 50 - "beneficiary/service.py"
Cohesion: 0.08
Nodes (62): send_otp_sms(), add_nominee(), beneficiary_dpdp_erase(), beneficiary_forgot_mpin_initiate(), beneficiary_login(), beneficiary_register_account(), beneficiary_register_initiate_otp(), create_grievance() (+54 more)

### Community 51 - "package.json"
Cohesion: 0.10
Nodes (26): devDependencies, autoprefixer@^10.7.1, postcss@^8.5.34, tailwindcss@^3.4.17, @types/qrcode@^1.5.5, @types/react@^18.3.12, @types/react-dom@^18.3.1, typescript@^5.6.3 (+18 more)

### Community 53 - "client.ts"
Cohesion: 0.03
Nodes (141): API_MODE, ApiClientConfig, ApiError, ApiErrorOptions, ApiMode, DEFAULT_CONFIG, InternalRequestOptions, KnownHttpErrorStatus (+133 more)

### Community 54 - "ledger.py"
Cohesion: 0.17
Nodes (15): allowed_verification_paths_for(), decode_qr_metadata(), _derive_ack_fields(), to_event_response(), AntiCollusionIndicatorSchema, BeneficiaryAckRecordSchema, HandoverAshaCosignRequest, HandoverInitiateRequest (+7 more)

### Community 55 - "PoshanSetu — Complete Frontend API Contract & Integration Audit"
Cohesion: 0.40
Nodes (4): 2. Portal-to-Endpoint Quick Index, 5.2 Exact Mock Routing & Complete Fixtures (`frontend/src/api/mocks/index.ts`), 5. Frontend Contract Drift Audit — Zero Unresolved Drift (`frontend/src/api/` vs Live Backend), PoshanSetu — Complete Frontend API Contract & Integration Audit

### Community 56 - "CdpoMorePages.tsx"
Cohesion: 0.06
Nodes (61): computeCdpoIncentives(), createCdpoAwc(), createCdpoStaff(), createCdpoWatchAction(), decideCdpoIncentive(), getCdpoBlockSummary(), getCdpoWatchList(), getMaternalTimeline() (+53 more)

### Community 57 - "analytics/live_queries.py"
Cohesion: 0.06
Nodes (39): AwcVisitRecord, _build_gadchiroli_convergence_inputs(), _build_ml_features_for_event(), _classify_high_risk_gap(), CrossPortalConvergenceResponse, CrossPortalDropoffAlert, CrossPortalReconcileRequest, detect_cross_portal_dropoffs() (+31 more)

### Community 58 - ".initiate_handover"
Cohesion: 0.16
Nodes (5): _assert_child_qr_active(), assert_pending_handover(), encode_no_qr_marker(), is_demo_mock_sms(), _maybe_deduct_thr_stock()

### Community 59 - "environment"
Cohesion: 0.12
Nodes (17): environment, ABHA_HMAC_SALT, APP_DATABASE_URL, AUTH_STUB_MODE, AUTO_SEED_SANDBOXES, CORS_ORIGINS, DATABASE_URL, DEMO_TIME_WARP (+9 more)

### Community 60 - "GuidePages.tsx"
Cohesion: 0.15
Nodes (13): GuideBanner(), toggle(), FollowUp, GUIDE_GAP_DAYS, GUIDE_TONE, GuideId, GuideRecord, GUIDES (+5 more)

### Community 61 - "identity/service.py"
Cohesion: 0.05
Nodes (42): _safe_decrypt(), get_active_phc_consent_map(), decrypt_pii(), _get_fernet(), hmac_aadhaar(), hmac_abha(), mask_aadhaar_last4(), mask_abha_display() (+34 more)

### Community 62 - "CaseCloseRequest"
Cohesion: 0.10
Nodes (14): CaseCloseRequest, CaseDischargeRequest, _validate_toggle_reason(), 3.8 Case Management & Strict FSM (`/api/v1/cases`), `GET /api/v1/cases`, `GET /api/v1/cases/{case_id}`, `GET /api/v1/cases/{case_id}/post-discharge-timeline`, `GET /api/v1/cases/{case_id}/referral-qr` (+6 more)

### Community 63 - ".get_phc_inbox"
Cohesion: 0.17
Nodes (3): _build_case_cursor_filter(), _case_scope_filters(), CaseQueryService

### Community 64 - "pydantic"
Cohesion: 0.06
Nodes (30): effective_local_today(), AwcQualityScoreResult, compute_awc_quality_scores(), _get_attr(), evaluate_measurement_quality(), QualityEvaluationResult, query_live_awc_quality_scores(), _scoped_lgd_awcs() (+22 more)

### Community 66 - "test_phase4_voice_notif_analytics.py"
Cohesion: 0.26
Nodes (7): SafeNotificationPayload, list_notification_templates(), supported_languages(), voice_status(), _run_sync_no_await(), test_notification_pii_firewall_and_multilingual_dispatch(), test_voice_triage_marathi_and_hindi_offline_fallback()

### Community 67 - "HandoverEventResponse"
Cohesion: 0.11
Nodes (14): asha_cosign_handover(), confirm_handover_otp(), initiate_handover(), offline_confirm_handover(), HandoverEventResponse, HandoverInitiateResponse, HandoverOtpConfirmRequest, 3.12 Anti-Ghost Dual-Party Ration Handovers (`/api/v1/handovers`) — QR-First + Yes/No Fallback (+6 more)

### Community 68 - "HandoverOtpStore"
Cohesion: 0.15
Nodes (11): enforce_rate_limit(), HandoverAckService, HandoverLedgerService, sha256_hex(), HandoverOtpStore, get_public_ack_prompt(), submit_public_ack(), HandoverAckSubmitRequest (+3 more)

### Community 69 - "3.19 Tier 2 LightGBM + SHAP Priority Ranker (`/api/v1/ml`)"
Cohesion: 0.22
Nodes (9): 3.19 Tier 2 LightGBM + SHAP Priority Ranker (`/api/v1/ml`), `GET /api/v1/ml/evaluation-metrics`, `GET /api/v1/ml/model-info`, `POST /api/v1/ml/batch-score`, `POST /api/v1/ml/score`, `POST /api/v1/ml/toggle-mode`, MlEvaluationMetricsResponse, MlModelInfo (+1 more)

### Community 70 - "cases/router.py"
Cohesion: 0.10
Nodes (22): acknowledge_case(), cases_status(), cdpo_status(), close_case(), cmam_exit_case(), discharge_case(), get_case_by_referral_code(), get_case_detail() (+14 more)

### Community 71 - "enums.py"
Cohesion: 0.06
Nodes (45): spawn_post_discharge_tasks_for_case(), _is_express_lane_eligible(), _resolve_org_scope(), _resolve_role_owner(), BlockTriageState, CaseEvent, CaseRecord, MeasurementReadOnly (+37 more)

### Community 73 - "compilerOptions"
Cohesion: 0.11
Nodes (18): compilerOptions, allowImportingTsExtensions, isolatedModules, jsx, lib, module, moduleResolution, noEmit (+10 more)

### Community 74 - "upload_media"
Cohesion: 0.14
Nodes (10): MediaObject, get_media_bytes(), get_media_metadata(), _load_authorized_media(), media_status(), MediaMetadataResponse, _parse_optional_dt(), _parse_optional_float() (+2 more)

### Community 75 - "dependencies"
Cohesion: 0.12
Nodes (16): dependencies, html5-qrcode@^2.3.8, jspdf@^2.5.2, localforage@^1.10.0, qrcode@^1.5.4, react@^18.3.1, react-dom@^18.3.1, react-i18next@^15.4.0 (+8 more)

### Community 76 - "autoTranslate.ts"
Cohesion: 0.14
Nodes (19): PORTAL_STRINGS, ATTRIBUTES, column(), fixAttributes(), fixText(), ID_SOURCE, ID_TOKEN, ONLY_ID_OR_NUMBER (+11 more)

### Community 78 - "notification_delivery_webhook"
Cohesion: 0.24
Nodes (4): dispatch_safe_notification(), mock_sms_outbox_list(), notification_delivery_webhook(), webhooks_status()

### Community 80 - "set_system_rls_context"
Cohesion: 0.05
Nodes (91): AuthSession, SyncProcessedEvent, User, hash_mpin(), verify_mpin(), reset_rate_limits(), HandoverEvent, QrBatch (+83 more)

### Community 81 - "AncManagement.tsx"
Cohesion: 0.14
Nodes (25): PhcAncAlertItem, AncApiActionType, AncClearanceDraft, AncClearanceType, AncManagementList(), handleVitalsChange(), openStage1Editor(), openStage2Reassess() (+17 more)

### Community 83 - "services"
Cohesion: 0.14
Nodes (13): generateValue, key, sync, value, services, buildCommand, envVars, healthCheckPath (+5 more)

### Community 84 - "who_lms.py"
Cohesion: 0.07
Nodes (25): BivAssessment, check_biv(), quality_status(), adjust_height_for_posture(), calculate_who_zscores(), compute_lms_zscore(), get_compressed_lms_bundle(), _interpolate_lenhei_lms() (+17 more)

### Community 85 - "phase4Client.ts"
Cohesion: 0.05
Nodes (70): asRecord(), awcs, currentFreezeState(), currentMonth, ensureIncentives(), handlePhase4Mock(), immunizationRecords, incentives (+62 more)

### Community 86 - "suppress_table_rows"
Cohesion: 0.27
Nodes (5): apply_geo_suppression(), suppress_1d_counts(), suppress_dict_counts(), suppress_table_rows(), test_small_cell_1d_and_2d_suppression_prevents_back_calculation()

### Community 87 - "Role"
Cohesion: 0.06
Nodes (33): derive_offline_verifier(), age_out_children_over_6y(), execute_job(), run_age_out_children_over_6y(), verify_audit_chain(), SecurityIncident, build_ndgfp_export(), audit_status() (+25 more)

### Community 88 - "maternal_lifecycle_exit"
Cohesion: 0.42
Nodes (4): get_beneficiary_do_now_checklist_endpoint(), get_case_do_now_checklist_endpoint(), get_maternal_timeline(), maternal_lifecycle_exit()

### Community 89 - "toDateKey"
Cohesion: 0.12
Nodes (28): getBeneficiaryImmunizations(), seedImmunizationSchedule(), upsertImmunizationRecord(), MaternalTimelineCard(), MaternalTimelineCardProps, ChecksProps, ChoicesProps, COLUMNS (+20 more)

### Community 90 - "run_nightly_quality_analytics"
Cohesion: 0.32
Nodes (3): compute_nightly_awc_quality_scores(), run_nightly_quality_analytics(), _run_with_db()

### Community 91 - "export_discharge_bundle"
Cohesion: 0.39
Nodes (4): export_discharge_bundle(), export_referral_bundle(), fhir_status(), parse_rch_bundle_endpoint()

### Community 92 - ".resend_otp"
Cohesion: 0.16
Nodes (8): hash_auth_otp(), verify_auth_otp_hash(), PrincipalWithPrefs, AuthService, _find_user_by_identifier(), _user_to_principal_prefs(), _check_and_record_routine_cap(), record_demo_outbox_preview()

### Community 93 - "3.22 District Analytics & Supply Forecast (`/api/v1/analytics`)"
Cohesion: 0.20
Nodes (10): 3.22 District Analytics & Supply Forecast (`/api/v1/analytics`), `GET /api/v1/analytics/cross-portal-dropoffs`, `GET /api/v1/analytics/district-summary`, `GET /api/v1/analytics/nfhs-benchmarks`, `GET /api/v1/analytics/random-audit-sample`, `GET /api/v1/analytics/supply-forecast`, `GET /api/v1/analytics/supply-forecast/suppressed`, `POST /api/v1/analytics/cross-portal-dropoffs/reconcile` (+2 more)

### Community 95 - "useHold"
Cohesion: 0.31
Nodes (9): installGlobalButtonHaptics(), vibrateConfirm(), vibrateHoldStep(), vibrateTap(), useHold(), keyDown(), keyUp(), start() (+1 more)

### Community 96 - "Icon"
Cohesion: 0.05
Nodes (58): phase3Client, errorKey(), Icon(), IconName, HoldButton(), HoldButtonProps, HoldCircle(), Photo (+50 more)

### Community 97 - "layout.tsx"
Cohesion: 0.04
Nodes (105): apiClient, AshaVisitApiItem, BeneficiaryDetailResponse, CaseDetail, CaseListResponse, CaseReferralQrResponse, CaseVerifyArrivalResponse, CaseWorklistItem (+97 more)

### Community 98 - "services"
Cohesion: 0.22
Nodes (8): depends_on, ports, image, services, frontend, redis, volumes, postgres_data

### Community 100 - "test_dev_b_spec_audit.py"
Cohesion: 0.06
Nodes (45): suppress_supply_forecasts(), ClinicalEvaluateApiRequest, ClinicalMeasurementRequest, evaluate_clinical_measurement(), evaluate_longitudinal_trends(), LongitudinalTrendResult, PostDischargeContext, PriorClinicalVisit (+37 more)

### Community 101 - "args"
Cohesion: 0.25
Nodes (9): VITE_API_BASE_URL, VITE_API_MODE, VITE_ENV, VITE_USE_MOCKS, build, args, context, dockerfile (+1 more)

### Community 103 - "run_flush_notification_digests"
Cohesion: 0.38
Nodes (3): flush_notification_digests(), run_flush_notification_digests(), _run_with_db()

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

### Community 111 - "test_section5_cursor_pagination_role_views_splits_and_pinned_deps"
Cohesion: 0.38
Nodes (3): test_section4_former_500_paths_and_input_validation_bounds(), test_section5_cursor_pagination_role_views_splits_and_pinned_deps(), test_section5_observability_health_ml_and_production_mode()

### Community 145 - "notification_delivery_webhook"
Cohesion: 0.29
Nodes (6): FlushDigestRequest, NotificationWebhookPayload, 3.21 Notification Firewall, Digest Queue & Templates (`/api/v1/webhooks`, `/api/v1/notifications`), `GET /api/v1/webhooks/templates`, `POST /api/v1/notifications/flush-digest`, `POST /api/v1/webhooks/dispatch-safe`

### Community 147 - "Beneficiary"
Cohesion: 0.11
Nodes (25): compute_phonetic_surname(), Beneficiary, BirthRecord, DpdpErasureRequest, MaternalProfile, MotherChildLink, SplinkReviewQueue, derive_match_reasons() (+17 more)

### Community 150 - "flush_queued_digests"
Cohesion: 0.18
Nodes (7): DigestFlushResponse, DigestGroupSummary, flush_queued_digests(), _format_id_list(), render_digest_summary(), flush_digest_notifications(), test_render_digest_summary_zero_pii_guard()

## Knowledge Gaps
- **34 thin communities (<3 nodes) omitted from report** — run `graphify query` to explore isolated nodes.

## Suggested Questions
_Questions this graph is uniquely positioned to answer:_

- **Why does `PoshanSetu — Complete Frontend API Contract & Integration Audit` connect `PoshanSetu — Complete Frontend API Contract & Integration Audit` to `splink_engine.py`, `hmac`, `who_lms.py`?**
  _High betweenness centrality (0.280) - this node is a cross-community bridge._
- **Are the 3 inferred relationships involving `apply_rls_context()` (e.g. with `auth_stub.py` and ``GET /api/v1/cases``) actually correct?**
  _`apply_rls_context()` has 3 INFERRED edges - model-reasoned connections that need verification._
- **Should `apply_rls_context` be split into smaller, more focused modules?**
  _Cohesion score 0.12560386473429952 - nodes in this community are weakly interconnected._
- **Why does `3. Complete Endpoint Reference (All 102 Paths / 103 Operations)` connect `hmac` to `HandoverEventResponse`, `test_dev_b_spec_audit.py`, `HandoverService`, `ShadowModeToggleRequest`, `3.19 Tier 2 LightGBM + SHAP Priority Ranker (`/api/v1/ml`)`, `demo/service.py`, `auth/service.py`, `notification_delivery_webhook`, `PoshanSetu — Complete Frontend API Contract & Integration Audit`, `splink_engine.py`, `pipeline.py`, `3.22 District Analytics & Supply Forecast (`/api/v1/analytics`)`, `CaseCloseRequest`?**
  _High betweenness centrality (0.270) - this node is a cross-community bridge._
- **Should `get_settings` be split into smaller, more focused modules?**
  _Cohesion score 0.06288568909785483 - nodes in this community are weakly interconnected._
- **Why does `get_now()` connect `auth/service.py` to `Role`, `apply_rls_context`, `get_settings`, `asha/router.py`, `stock/service.py`, `demo/service.py`, `config.py`, `aww/service.py`, `seed_gadchiroli.py`, `protocol_2023.py`, `immunizations/service.py`, `Beneficiary`, `sqlalchemy`, `hmac`, `flush_queued_digests`, `log_audit_event`, `get_now`, `splink_engine.py`, `pipeline.py`, `CaseTransitionService`, `dispatcher.py`, `HandoverService`, `qr.py`, `test_hour0_contract.py`, `test_ml_ranker.py`, `auth/service.py`, `beneficiary/service.py`, `ledger.py`, `analytics/live_queries.py`, `.initiate_handover`, `identity/service.py`, `.get_phc_inbox`, `pydantic`, `HandoverEventResponse`, `HandoverOtpStore`, `enums.py`, `upload_media`, `notification_delivery_webhook`, `set_system_rls_context`, `Role`, `maternal_lifecycle_exit`, `run_nightly_quality_analytics`, `.resend_otp`, `test_dev_b_spec_audit.py`, `._validate_pregnancy_fields`?**
  _High betweenness centrality (0.151) - this node is a cross-community bridge._
- **Should `auth/service.py` be split into smaller, more focused modules?**
  _Cohesion score 0.08571428571428572 - nodes in this community are weakly interconnected._