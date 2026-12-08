# Graph Report - PoshanSetu  (2026-12-08)

## Corpus Check
- 343 files · ~369,742 words
- Verdict: corpus is large enough that graph structure adds value.
- Unclassified: 26 file(s) not represented in the graph (top: (none) 11, .csv 11, .example 1)

## Summary
- 4081 nodes · 17640 edges · 129 communities (99 shown, 30 thin omitted)
- Extraction: 91% EXTRACTED · 9% INFERRED · 0% AMBIGUOUS · INFERRED: 1546 edges (avg confidence: 0.93)
- Token cost: 0 input · 0 output

## Graph Freshness
- Built from commit: `3d6ae59b`
- Run `git rev-parse HEAD` and compare to check if the graph is stale.
- Run `graphify update .` after code changes (no API cost).

## Community Hubs (Navigation)
- App.tsx
- get_now
- set_system_rls_context
- log_audit_event
- sqlalchemy
- types.ts
- seed_phase3
- beneficiary/service.py
- auth/service.py
- react-i18next
- ingestion/router.py
- ChildPages.tsx
- 3. Complete Endpoint Reference (All 102 Paths / 103 Operations)
- aww/service.py
- governance/router.py
- who_lms.py
- EvaluatedMeasurementDTO
- test_quality_guardian.py
- client.ts
- main.py
- pipeline.py
- phase3Client.ts
- oversight/service.py
- test_dev_b_spec_audit.py
- apply_rls_context
- parsers.py
- test_ml_ranker.py
- mocks/index.ts
- PostDischargeFollowupRequest
- Beneficiary
- usePrincipal
- stock/service.py
- Notice
- AshaVisit
- trainer.py
- phase4Client.ts
- test_phase4_voice_notif_analytics.py
- Principal
- get_now
- PoshanApiClient
- getMockFixture
- portalState.ts
- parser.py
- ledger.py
- CdpoMorePages.tsx
- cases/service.py
- identity/router.py
- dispatcher.py
- cases/tasks.py
- cases/router.py
- consent/service.py
- package.json
- useWords
- RationPages.tsx
- GuidePages.tsx
- IdentityMintRequest
- Role
- convergence.py
- HandoverService
- splink_engine.py
- test_handovers.py
- CaseDischargeService
- CaseDischargeRequest
- media/router.py
- FamilyDashboard.tsx
- cases/schemas.py
- handovers/router.py
- sqlalchemy_ext_asyncio
- upsert_record
- 5.3 Strict TypeScript Model Sync (`frontend/src/api/types.ts`)
- SupervisorPages.tsx
- HandoverAckService
- analytics/live_queries.py
- compilerOptions
- enums.py
- dependencies
- autoTranslate.ts
- ack_service.py
- .asha_cosign
- i18n/index.ts
- splink_router.py
- AncManagement.tsx
- CitizenPages.tsx
- test_dev_b_spec_audit.py
- seed_gadchiroli.py
- test_express_lane.py
- analytics/router.py
- identity/schemas.py
- qr.py
- DaySheet
- BeneficiaryPii
- lgd_registry.py
- run_flush_notification_digests
- 3.22 District Analytics & Supply Forecast (`/api/v1/analytics`)
- test_section5_observability_health_ml_and_production_mode
- useHold
- get_settings
- create_access_token
- ImmunizationPanel
- AuditLog
- HandoverOfflineConfirmRequest
- QrVerifyRequest
- IngestionBatch
- AwcQualityScore
- scripts
- get_maternal_risk_carry_forward
- _get_ulca_pipeline_config
- buildMockSupplyForecast
- _dispose_db_pool
- test_security_role_matrix.py
- README.md

## God Nodes (most connected - your core abstractions)
1. `get_now()` - 233 edges
2. `Principal` - 210 edges
3. `set_system_rls_context()` - 199 edges
4. `Role` - 188 edges
5. `log_audit_event()` - 166 edges
6. `apply_rls_context()` - 140 edges
7. `Icon()` - 128 edges
8. `Header()` - 115 edges
9. `LanguageSelect()` - 115 edges
10. `post()` - 111 edges

## Surprising Connections (you probably didn't know these)
- ``GET /api/v1/audit/verify`` --references--> `AuditVerifyResponse`  [INFERRED]
  docs/FRONTEND_API_CONTRACT.md → backend/app/governance/schemas.py
- ``POST /api/v1/ml/score`` --references--> `ChildMlFeatures`  [INFERRED]
  docs/FRONTEND_API_CONTRACT.md → backend/app/ml_ranker/features.py
- ``POST /api/v1/cases/{case_id}/post-discharge-followup`` --references--> `PostDischargeFollowupRequest`  [INFERRED]
  docs/FRONTEND_API_CONTRACT.md → backend/app/cases/schemas.py
- `Role-Based Data Shaping Rules (`view` Discriminator Unions)` --references--> `ConsentGrant`  [INFERRED]
  docs/FRONTEND_API_CONTRACT.md → backend/app/identity/models.py
- ``POST /api/v1/voice/triage`` --references--> `VoiceTriageRequest`  [INFERRED]
  docs/FRONTEND_API_CONTRACT.md → backend/app/voice/clinical_voice_parser.py

## Import Cycles
- None detected.

## Communities (129 total, 30 thin omitted)

### Community 0 - "App.tsx"
Cohesion: 0.08
Nodes (80): App(), ArrivalRoute(), CaseRoute(), EVERYONE, FRONTLINE, HomePage(), InboxRoute(), Loading() (+72 more)

### Community 1 - "get_now"
Cohesion: 0.08
Nodes (15): AncInterventionRequest, AncInterventionResponse, AppetiteTestResponse, get_maternal_timeline(), log_anc_intervention(), maternal_lifecycle_exit(), MaternalExitRequest, MaternalVisitRequest (+7 more)

### Community 2 - "set_system_rls_context"
Cohesion: 0.08
Nodes (38): AuthSession, SyncProcessedEvent, User, hash_mpin(), set_system_rls_context(), reset_time_offset(), Role, _find_demo_household_pid() (+30 more)

### Community 3 - "log_audit_event"
Cohesion: 0.07
Nodes (26): DigestFlushResponse, DigestGroupSummary, flush_queued_digests(), _format_id_list(), render_digest_summary(), get_local_demo_outbox(), render_and_dispatch_notification(), SafeNotificationPayload (+18 more)

### Community 4 - "sqlalchemy"
Cohesion: 0.06
Nodes (15): upgrade(), upgrade(), upgrade(), upgrade(), upgrade(), upgrade(), CommunityMuacScreening, VhsndMobilization (+7 more)

### Community 5 - "types.ts"
Cohesion: 0.02
Nodes (100): `POST /api/v1/webhooks/notifications`, AcknowledgementAssuranceLevel, AncInterventionHistoryItem, AntiCollusionIndicator, AntiCollusionIndicatorCode, AppetiteTestResponse, AuditVerifyResult, AwcVisitRecord (+92 more)

### Community 6 - "seed_phase3"
Cohesion: 0.15
Nodes (8): AdolescentAssessment, AwcDailyTrack, AuthorizedNominee, BeneficiaryAuthAccount, HouseholdMember, hmac_abha(), _hmac_phone(), seed_phase3()

### Community 7 - "beneficiary/service.py"
Cohesion: 0.08
Nodes (62): BeneficiaryKycFrs, FamilyRegistrationRequest, GrievanceTicket, add_nominee(), beneficiary_dpdp_erase(), beneficiary_login(), beneficiary_register_account(), beneficiary_register_initiate_otp() (+54 more)

### Community 8 - "auth/service.py"
Cohesion: 0.08
Nodes (56): auth_status(), forgot_mpin_initiate(), initiate_mobile_update(), login(), logout(), me(), process_sync_outbox(), refresh() (+48 more)

### Community 9 - "react-i18next"
Cohesion: 0.06
Nodes (60): MaternalTimelineCard(), errorKey(), HoldButton(), submit(), PERSONA_LABELS, PERSONA_ROLE, isMpin(), isPhone() (+52 more)

### Community 10 - "ingestion/router.py"
Cohesion: 0.10
Nodes (18): get_active_phc_consent_map(), UploadTooLargeError, _batch_scope_predicate(), get_ingestion_batch_receipt(), ingest_register_bulk_endpoint(), ingest_status(), list_ingestion_batches(), list_measurements() (+10 more)

### Community 11 - "ChildPages.tsx"
Cohesion: 0.07
Nodes (55): BeneficiaryDetailNamedResponse, CaseListResponse, EvaluatedMeasurement, MeasurementHistoryItem, OutboxState, Tone, CHILD, ChildList() (+47 more)

### Community 12 - "3. Complete Endpoint Reference (All 102 Paths / 103 Operations)"
Cohesion: 0.06
Nodes (31): 3.13 Public Zero-PII 1-Tap Handover Acknowledgment (`/api/v1/ack`), 3.14 Audit Hash-Chain Verification (`/api/v1/audit`), 3.15 Governance & NDGFP Open Data Export (`/api/v1/governance`), 3.17 Anthropometric Quality Guardian (`/api/v1/quality`), 3.1 System Health (`/health`), 3.20 Bhashini Multilingual Voice Triage (`/api/v1/voice`), 3.23 Demo Harness & Mock SMS Viewer (`/api/v1/demo` — `ENV=demo` Only), 3.24 Module Readiness Probes (`22` `/*/status` Endpoints) (+23 more)

### Community 13 - "aww/service.py"
Cohesion: 0.12
Nodes (35): AwcDailyStatus, HomeVisit, approve_registration_request(), create_home_visit(), get_centre_status(), get_daily_track(), list_home_visits(), list_registration_requests() (+27 more)

### Community 14 - "governance/router.py"
Cohesion: 0.10
Nodes (21): verify_audit_chain(), SecurityIncident, build_ndgfp_export(), audit_status(), audit_verify(), create_incident(), get_validation_report(), _incident_district_filter() (+13 more)

### Community 15 - "who_lms.py"
Cohesion: 0.08
Nodes (25): _validate_discharge_weight_plausibility(), quality_status(), who_lms_bundle(), adjust_height_for_posture(), calculate_who_zscores(), compute_lms_zscore(), get_compressed_lms_bundle(), _interpolate_lenhei_lms() (+17 more)

### Community 16 - "EvaluatedMeasurementDTO"
Cohesion: 0.06
Nodes (43): ClinicalEvaluateApiRequest, ClinicalMeasurementRequest, evaluate_clinical_measurement(), evaluate_longitudinal_trends(), LongitudinalTrendResult, PostDischargeContext, PriorClinicalVisit, build_hbnc_schedule() (+35 more)

### Community 17 - "test_quality_guardian.py"
Cohesion: 0.08
Nodes (27): BivAssessment, check_biv(), compute_awc_quality_scores(), _get_attr(), evaluate_measurement_quality(), QualityEvaluationResult, check_longitudinal(), LongitudinalAssessment (+19 more)

### Community 18 - "client.ts"
Cohesion: 0.05
Nodes (66): API_MODE, ApiClientConfig, ApiError, ApiErrorOptions, ApiMode, DEFAULT_CONFIG, InternalRequestOptions, KnownHttpErrorStatus (+58 more)

### Community 19 - "main.py"
Cohesion: 0.10
Nodes (23): _cached_settings(), _is_weak_or_dev_secret(), require_demo_mode(), Settings, validate_runtime_security(), close_async_redis(), create_app(), http_exception_handler() (+15 more)

### Community 20 - "pipeline.py"
Cohesion: 0.09
Nodes (32): compute_row_sha256(), InMemoryFingerprintRegistry, _normalize_value(), sniff_poshan_file_format(), _child_canonical_fields(), _fhir_immunization_vaccine_code(), ingest_poshan_file(), ingest_rch_csv() (+24 more)

### Community 21 - "phase3Client.ts"
Cohesion: 0.06
Nodes (58): handlePhase3Mock(), MOCK_LOW_STOCK_THRESHOLDS, MOCK_STOCK_DISPLAY_NAMES, mockCentreStatus, mockDailyChildren, mockFraudAlerts, mockGrievances, mockHomeVisits (+50 more)

### Community 22 - "oversight/service.py"
Cohesion: 0.12
Nodes (27): SupervisionVisit, WorkerTask, create_centre_visit(), create_worker_task(), list_centre_visits(), list_centre_workers(), list_fraud_alerts(), list_oversight_grievances() (+19 more)

### Community 23 - "test_dev_b_spec_audit.py"
Cohesion: 0.09
Nodes (13): render_template(), compute_nightly_awc_quality_scores(), run_nightly_quality_analytics(), _run_with_db(), _cleanup_audit_records(), _dispose_engine_around_tests(), _iter_dev_b_python_files(), test_golden_rules_1_2_3_5_static_invariants() (+5 more)

### Community 24 - "apply_rls_context"
Cohesion: 0.10
Nodes (53): AwcDirectory, CdpoWatchAction, IncentiveApproval, _action_response(), _approval_response(), _awc_response(), get_awcs(), get_block_summary() (+45 more)

### Community 25 - "parsers.py"
Cohesion: 0.12
Nodes (24): _awc_lookup(), _normalize_row_dict(), _parse_bool(), _parse_date(), _parse_migration_and_school(), _parse_optional_bool(), _parse_optional_date(), _parse_optional_datetime() (+16 more)

### Community 26 - "test_ml_ranker.py"
Cohesion: 0.07
Nodes (35): persist_tier2_ml_mode(), sync_tier2_ml_mode_from_db(), ChildMlFeatures, map_shap_drivers_to_actions(), ProtocolActionItem, batch_score_beneficiaries(), evaluation_metrics(), ml_status() (+27 more)

### Community 27 - "mocks/index.ts"
Cohesion: 0.03
Nodes (83): ASSURANCE, buildSectorSample(), CHILD_NAMES, ConsentChoices, day(), iso(), MOCK_APPETITE_TEST, MOCK_AUDIT_VERIFY (+75 more)

### Community 28 - "PostDischargeFollowupRequest"
Cohesion: 0.24
Nodes (4): post_discharge_followup(), CaseTriageRequest, PostDischargeFollowupRequest, PostDischargeFollowupResponse

### Community 29 - "Beneficiary"
Cohesion: 0.12
Nodes (26): CaseEvent, CaseRecord, MeasurementReadOnly, PostDischargeTask, _build_case_cursor_filter(), active_consent_filters(), build_discharge_bundle(), _build_loinc_observation() (+18 more)

### Community 30 - "usePrincipal"
Cohesion: 0.06
Nodes (66): getAccountabilityKpis(), getSystemValidationReport(), PhcInboxResponse, QualityScoreRow, usePrincipal(), Empty(), SectionTitle(), intlLocale() (+58 more)

### Community 31 - "stock/service.py"
Cohesion: 0.18
Nodes (22): StockItemType, StockLedgerEntry, StockOrder, create_stock_order(), get_stock_summary(), receive_stock_order(), record_stock_count(), record_stock_intake() (+14 more)

### Community 32 - "Notice"
Cohesion: 0.05
Nodes (116): saveDoctorTriage(), usePortalState(), BeneficiaryDetailResponse, CaseDetail, ConsentHistoryResponse, MeasurementListResponse, PostDischargeTimelineResponse, newEventId() (+108 more)

### Community 33 - "AshaVisit"
Cohesion: 0.12
Nodes (25): AshaVisit, FrontlineFlag, acknowledge_frontline_flag(), asha_status(), AshaVisitCompleteRequest, AshaVisitCreateRequest, AshaVisitResponse, CommunityMuacRequest (+17 more)

### Community 34 - "trainer.py"
Cohesion: 0.12
Nodes (8): _get_fernet(), extract_features_from_history(), is_monsoon_month(), _compute_file_sha256(), load_or_train_tier2_bundle(), _sha256_sidecar_path(), _sigmoid(), train_and_save_tier2_models()

### Community 35 - "phase4Client.ts"
Cohesion: 0.05
Nodes (66): asRecord(), awcs, currentFreezeState(), currentMonth, ensureIncentives(), handlePhase4Mock(), immunizationRecords, incentives (+58 more)

### Community 36 - "test_phase4_voice_notif_analytics.py"
Cohesion: 0.20
Nodes (10): run_voice_triage(), _normalize_spoken_numbers(), parse_clinical_voice(), _parse_int_token(), VoiceTriageRequest, VoiceTriageResponse, supported_languages(), voice_status() (+2 more)

### Community 38 - "get_now"
Cohesion: 0.15
Nodes (14): reset_mo_caps_async(), demo_status(), reset_demo(), switch_role(), time_warp(), DemoResetResponse, DemoSwitchRoleRequest, DemoSwitchRoleResponse (+6 more)

### Community 39 - "PoshanApiClient"
Cohesion: 0.09
Nodes (10): 5.1 Transport, Auth Lifecycle & HTTP Client Fixes (`frontend/src/api/client.ts`), clearPersistedAuthState(), deviceIdFor(), isDemoFrontendEnv(), PoshanApiClient, failed(), shiftSampleDates(), shift() (+2 more)

### Community 40 - "getMockFixture"
Cohesion: 0.09
Nodes (34): ackMockGiven(), buildPostDischargeTimeline(), changeMockCase(), defaultConsentsMap(), getLiveMockCases(), getMockFixture(), givenToHandover(), grantMockConsent() (+26 more)

### Community 41 - "portalState.ts"
Cohesion: 0.08
Nodes (35): addAwwNewCaseFlag(), addCommunityMuac(), AshaScheduledVisit, AwwNewCaseFlag, CommunityMuacRecord, completeAshaVisit(), ComplicationKey, CounterReferralNote (+27 more)

### Community 42 - "parser.py"
Cohesion: 0.12
Nodes (16): _extract_awc_id(), _extract_codes(), _extract_patient_name(), _extract_source_ref(), FhirRchParser, _get_bucket(), _match_subject_key(), _parse_date() (+8 more)

### Community 43 - "ledger.py"
Cohesion: 0.18
Nodes (17): allowed_verification_paths_for(), _assert_child_qr_active(), decode_qr_metadata(), _derive_ack_fields(), HandoverLedgerService, is_demo_mock_sms(), _maybe_deduct_thr_stock(), sha256_hex() (+9 more)

### Community 44 - "CdpoMorePages.tsx"
Cohesion: 0.09
Nodes (45): computeCdpoIncentives(), createCdpoAwc(), createCdpoStaff(), createCdpoWatchAction(), decideCdpoIncentive(), getCdpoBlockSummary(), getCdpoWatchList(), listCdpoAwcs() (+37 more)

### Community 45 - "cases/service.py"
Cohesion: 0.14
Nodes (21): validate_ownership_invariants(), acknowledge_escalation(), log_case_watch_action(), toggle_batch_triage(), toggle_shadow_mode(), verify_case_arrival(), BatchTriageToggleRequest, BlockTriageStateResponse (+13 more)

### Community 46 - "identity/router.py"
Cohesion: 0.15
Nodes (22): CategoryChangeItem, list_category_changes(), list_tenure_records(), migrate_beneficiary(), MigrateBeneficiaryRequest, MigrateBeneficiaryResponse, move_to_lactating(), MoveToLactatingRequest (+14 more)

### Community 47 - "dispatcher.py"
Cohesion: 0.08
Nodes (18): _check_and_record_routine_cap(), LiveNotificationDispatcher, record_demo_outbox_preview(), _render_dto_body(), get_redis_client(), UrgencyTier, mask_otp_in_body(), NotificationRequestDTO (+10 more)

### Community 48 - "cases/tasks.py"
Cohesion: 0.12
Nodes (19): _resolve_role_owner(), build_nightly_worklists(), run_build_nightly_worklists(), run_missed_anc_watchdog(), run_sla_watchdog(), run_spawn_post_discharge_tasks(), _run_with_db(), sla_watchdog() (+11 more)

### Community 49 - "cases/router.py"
Cohesion: 0.18
Nodes (18): acknowledge_case(), cases_status(), cdpo_status(), close_case(), cmam_exit_case(), discharge_case(), get_case_by_referral_code(), get_case_detail() (+10 more)

### Community 50 - "consent/service.py"
Cohesion: 0.16
Nodes (22): consent_status(), get_consent_history(), initiate_otp(), offline_witness(), renew_consent(), revoke_consent(), verify_otp(), ConsentGrantResponse (+14 more)

### Community 51 - "package.json"
Cohesion: 0.10
Nodes (27): devDependencies, autoprefixer@^10.7.1, postcss@^8.5.34, tailwindcss@^3.4.17, @types/qrcode@^1.5.5, @types/react@^18.3.12, @types/react-dom@^18.3.1, typescript@^5.6.3 (+19 more)

### Community 52 - "useWords"
Cohesion: 0.15
Nodes (18): BottomNav(), useStitch(), useWords(), PILL, CategoryChangesPage(), MigratedOut(), MigrateIn(), MigrationPage() (+10 more)

### Community 53 - "RationPages.tsx"
Cohesion: 0.04
Nodes (77): apiClient, phase3Client, ConsentGrantsPayload, HandoverListResponse, HandoverStatus, InitiateOtpResponse, NoQrReason, QrChildCardSignResponse (+69 more)

### Community 54 - "GuidePages.tsx"
Cohesion: 0.18
Nodes (14): GuideBanner(), GuidePage(), toggle(), FollowUp, GUIDE_GAP_DAYS, GUIDE_TONE, GuideId, GuideRecord (+6 more)

### Community 55 - "IdentityMintRequest"
Cohesion: 0.14
Nodes (10): IdentityMintRequest, 1.1 Local Development Server, 1.2 Authentication Modes, 1.3 Role-Based Payload Differences & HTTP Error Cheat Sheet, 1. Quickstart, Base URL & Authentication Rules, 3.4 Identity Vault & Beneficiary Lookup (`/api/v1/identity`), `GET /api/v1/identity/beneficiaries/{pseudonym_id}`, `POST /api/v1/identity/mint` (+2 more)

### Community 56 - "Role"
Cohesion: 0.14
Nodes (16): reset_rate_limits(), dispose_db_pool_between_tests(), _cleanup_phase1(), _create_test_user(), _dispose_db_pool_per_test(), test_cors_device_id_demo_aliases_and_auth_recovery_profile(), test_handover_same_device_collusion_and_qr_card_versioning(), test_identity_crud_dpdp_expiry_renewal_erasure_referral_inbox_and_ml_config() (+8 more)

### Community 57 - "convergence.py"
Cohesion: 0.16
Nodes (18): AwcVisitRecord, _build_gadchiroli_convergence_inputs(), _build_ml_features_for_event(), _classify_high_risk_gap(), CrossPortalConvergenceResponse, CrossPortalDropoffAlert, CrossPortalReconcileRequest, detect_cross_portal_dropoffs() (+10 more)

### Community 58 - "HandoverService"
Cohesion: 0.21
Nodes (10): ChildQrCard, QrService, sign_batch_qr_endpoint(), sign_child_card_qr_endpoint(), QrBatchSignRequest, QrBatchSignResponse, QrChildCardSignRequest, QrChildCardSignResponse (+2 more)

### Community 59 - "splink_engine.py"
Cohesion: 0.12
Nodes (14): decrypt_pii(), MotherChildLinkResultItem, _build_splink_settings(), _cascade_beneficiary_references(), derive_match_reasons(), _first_token(), link_mother_child_records(), _create_link() (+6 more)

### Community 60 - "test_handovers.py"
Cohesion: 0.19
Nodes (15): HandoverAnticollusionAlert, HandoverEvent, handover_anticollusion_check(), _has_rapid_offline_burst(), _resolve_supervisor_for_aww(), run_handover_anticollusion_check(), _run_with_db(), _cleanup_handover_data() (+7 more)

### Community 61 - "CaseDischargeService"
Cohesion: 0.19
Nodes (12): CaseDischargeService, _validate_measurement(), _validate_structured_proof(), spawn_post_discharge_tasks_for_case(), validate_transition(), fetch_scoped_case(), get_active_phc_consent(), has_text() (+4 more)

### Community 62 - "CaseDischargeRequest"
Cohesion: 0.11
Nodes (13): CaseDischargeRequest, _validate_toggle_reason(), 3.8 Case Management & Strict FSM (`/api/v1/cases`), `GET /api/v1/cases`, `GET /api/v1/cases/{case_id}`, `GET /api/v1/cases/{case_id}/post-discharge-timeline`, `GET /api/v1/cases/{case_id}/referral-qr`, `POST /api/v1/cases/{case_id}/acknowledge` (+5 more)

### Community 63 - "media/router.py"
Cohesion: 0.13
Nodes (11): MediaObject, _decode_base64_payload(), get_media_bytes(), get_media_metadata(), _load_authorized_media(), media_status(), MediaMetadataResponse, _parse_optional_dt() (+3 more)

### Community 64 - "FamilyDashboard.tsx"
Cohesion: 0.19
Nodes (21): useLocalName(), localName(), FamilyDashboardPage(), FamilyQrPage(), FamilyServicePage(), History(), Icon(), KeyValue() (+13 more)

### Community 65 - "cases/schemas.py"
Cohesion: 0.11
Nodes (20): project_case_list_item(), CaseQueryService, CaseEscortRequest, CaseListResponse, CaseNamedListItem, CaseNamedResponse, CasePhcConsentedListItem, CasePhcConsentedResponse (+12 more)

### Community 66 - "handovers/router.py"
Cohesion: 0.20
Nodes (11): enforce_rate_limit(), ack_status(), get_handover_kpi(), get_public_ack_prompt(), handovers_status(), list_handovers(), qr_status(), verify_qr_endpoint() (+3 more)

### Community 67 - "sqlalchemy_ext_asyncio"
Cohesion: 0.15
Nodes (6): AwcQualityScoreResult, query_live_awc_quality_scores(), _scoped_lgd_awcs(), get_awc_scores(), get_scale_drift_alerts(), test_centre_analytics_detects_all_5_heaping_and_2_drift_awcs_zero_false_alarms()

### Community 68 - "upsert_record"
Cohesion: 0.12
Nodes (21): ImmunizationRecord, get_beneficiary_immunizations(), get_due_immunizations(), get_schedule_defaults(), post_immunization_record(), post_seed_schedule(), ImmunizationRecordWrite, _add_months() (+13 more)

### Community 69 - "5.3 Strict TypeScript Model Sync (`frontend/src/api/types.ts`)"
Cohesion: 0.09
Nodes (21): 2. Portal-to-Endpoint Quick Index, 3.19 Tier 2 LightGBM + SHAP Priority Ranker (`/api/v1/ml`), 5.2 Exact Mock Routing & Complete Fixtures (`frontend/src/api/mocks/index.ts`), 5.3 Strict TypeScript Model Sync (`frontend/src/api/types.ts`), 5. Frontend Contract Drift Audit — Zero Unresolved Drift (`frontend/src/api/` vs Live Backend), `GET /api/v1/ml/evaluation-metrics`, `GET /api/v1/ml/model-info`, PoshanSetu — Complete Frontend API Contract & Integration Audit (+13 more)

### Community 70 - "SupervisorPages.tsx"
Cohesion: 0.04
Nodes (69): AshaVisitApiItem, CaseWorklistItem, HandoverKpiResponse, PhcInboxItem, HELP_STEPS, previousPath(), visited, IconName (+61 more)

### Community 71 - "HandoverAckService"
Cohesion: 0.24
Nodes (4): submit_public_ack(), HandoverAckSubmitRequest, HandoverAckSubmitResponse, HandoverAckViewResponse

### Community 72 - "analytics/live_queries.py"
Cohesion: 0.20
Nodes (10): _child_min_dob(), _parse_flags(), _prepare_scope(), query_accountability_kpis(), query_centre_scorecards(), query_live_district_summary(), query_live_supply_forecast(), query_nfhs_benchmarks() (+2 more)

### Community 73 - "compilerOptions"
Cohesion: 0.11
Nodes (18): compilerOptions, allowImportingTsExtensions, isolatedModules, jsx, lib, module, moduleResolution, noEmit (+10 more)

### Community 74 - "enums.py"
Cohesion: 0.11
Nodes (26): BlockTriageState, ShadowAlertLog, apply_express_lane_routing(), _cap_key(), check_or_trigger_batch_triage(), get_mo_daily_cap_limit(), get_mo_urgent_cap_count(), increment_mo_urgent_cap() (+18 more)

### Community 75 - "dependencies"
Cohesion: 0.12
Nodes (16): dependencies, html5-qrcode@^2.3.8, jspdf@^2.5.2, localforage@^1.10.0, qrcode@^1.5.4, react@^18.3.1, react-dom@^18.3.1, react-i18next@^15.4.0 (+8 more)

### Community 76 - "autoTranslate.ts"
Cohesion: 0.19
Nodes (15): ATTRIBUTES, column(), fixAttributes(), fixText(), original, originalAttr, SKIP, startAutoTranslate() (+7 more)

### Community 77 - "ack_service.py"
Cohesion: 0.16
Nodes (14): HandoverAckService, assert_pending_handover(), HandoverOtpStore, verify_handover_otp_hash(), confirm_handover_otp(), HandoverEventResponse, HandoverOtpConfirmRequest, 3.12 Anti-Ghost Dual-Party Ration Handovers (`/api/v1/handovers`) — QR-First + Yes/No Fallback (+6 more)

### Community 78 - ".asha_cosign"
Cohesion: 0.24
Nodes (4): encode_no_qr_marker(), asha_cosign_handover(), HandoverAshaCosignRequest, _validate_child_qr_choice()

### Community 80 - "splink_router.py"
Cohesion: 0.21
Nodes (14): SplinkQueueResponse, SplinkResolveRequest, SplinkResolveResponse, SplinkRunRequest, SplinkRunResponse, SplinkService, get_splink_queue(), resolve_splink_review() (+6 more)

### Community 81 - "AncManagement.tsx"
Cohesion: 0.15
Nodes (22): AncInterventionResponse, PhcAncAlertItem, AncApiActionType, AncClearanceType, AncManagementList(), openStage1Editor(), openStage2Reassess(), resetDraftFields() (+14 more)

### Community 82 - "CitizenPages.tsx"
Cohesion: 0.07
Nodes (41): PhotoButton(), CATEGORIES, CENTRES, eddFromWeek(), FAMILY_TABS, FamilyHeader(), FamilyHelpPage(), submitTicket() (+33 more)

### Community 83 - "test_dev_b_spec_audit.py"
Cohesion: 0.11
Nodes (13): BlockSupplyForecast, build_block_supply_forecast(), compute_supply_forecast(), SupplyItemSnapshot, suppress_supply_forecasts(), apply_geo_suppression(), suppress_1d_counts(), suppress_dict_counts() (+5 more)

### Community 84 - "seed_gadchiroli.py"
Cohesion: 0.06
Nodes (29): BeneficiaryDetailPseudonymisedResponse, IdentityService, project_beneficiary_detail(), BeneficiaryMintDTO, MintedBeneficiaryResult, ResolvedContactDTO, StubIdentityMinter, _chunked_execute() (+21 more)

### Community 85 - "test_express_lane.py"
Cohesion: 0.22
Nodes (12): CaseIntakeService, _is_express_lane_eligible(), _resolve_org_scope(), reset_local_mo_caps(), _cleanup_express(), RecordingNotifier, _seed_beneficiaries(), _seed_express_users() (+4 more)

### Community 86 - "analytics/router.py"
Cohesion: 0.25
Nodes (10): compute_district_summary(), DistrictSummaryKPI, accountability_kpis(), analytics_status(), centre_scorecards(), district_summary(), nfhs_benchmarks(), random_audit_sample() (+2 more)

### Community 87 - "identity/schemas.py"
Cohesion: 0.20
Nodes (11): BeneficiaryDetailNamedResponse, BeneficiaryIdsBindRequest, BeneficiaryIdsBindResponse, BeneficiaryListResponse, BeneficiaryPhcConsentedResponse, BeneficiaryUpdateRequest, _require_view_in_schema(), SplinkAutoMergeItem (+3 more)

### Community 88 - "qr.py"
Cohesion: 0.34
Nodes (11): compute_qr_sig8(), _fail_verify(), _get_qr_secret(), is_yymm_expired(), sign_child_card_qr(), sign_thr_batch_qr(), _validate_token_part(), validate_yymm() (+3 more)

### Community 89 - "DaySheet"
Cohesion: 0.24
Nodes (6): HoldCircle(), DaySheet(), goTo(), markButton(), save(), setChildMark()

### Community 90 - "BeneficiaryPii"
Cohesion: 0.12
Nodes (25): compute_phonetic_surname(), encrypt_pii(), mask_aadhaar_last4(), mask_abha_display(), BeneficiaryPii, BirthRecord, DpdpErasureRequest, GuardianContact (+17 more)

### Community 91 - "lgd_registry.py"
Cohesion: 0.36
Nodes (4): get_awc_hierarchy(), get_lgd_hierarchy_map(), LgdAwcEntry, validate_mint_lgd_hierarchy()

### Community 92 - "run_flush_notification_digests"
Cohesion: 0.38
Nodes (3): flush_notification_digests(), run_flush_notification_digests(), _run_with_db()

### Community 93 - "3.22 District Analytics & Supply Forecast (`/api/v1/analytics`)"
Cohesion: 0.20
Nodes (10): 3.22 District Analytics & Supply Forecast (`/api/v1/analytics`), `GET /api/v1/analytics/cross-portal-dropoffs`, `GET /api/v1/analytics/district-summary`, `GET /api/v1/analytics/nfhs-benchmarks`, `GET /api/v1/analytics/random-audit-sample`, `GET /api/v1/analytics/supply-forecast`, `GET /api/v1/analytics/supply-forecast/suppressed`, `POST /api/v1/analytics/cross-portal-dropoffs/reconcile` (+2 more)

### Community 95 - "useHold"
Cohesion: 0.31
Nodes (9): installGlobalButtonHaptics(), vibrateConfirm(), vibrateHoldStep(), vibrateTap(), useHold(), keyDown(), keyUp(), start() (+1 more)

### Community 96 - "get_settings"
Cohesion: 0.09
Nodes (18): AuthOtpStore, hash_auth_otp(), verify_auth_otp_hash(), verify_mpin(), hash_consent_otp(), OtpStore, verify_consent_otp_hash(), get_settings() (+10 more)

### Community 97 - "create_access_token"
Cohesion: 0.50
Nodes (3): create_access_token(), decode_access_token(), _get_jwt_secret()

### Community 98 - "ImmunizationPanel"
Cohesion: 0.36
Nodes (8): getBeneficiaryImmunizations(), seedImmunizationSchedule(), upsertImmunizationRecord(), ImmunizationPanel(), refresh(), save(), seed(), isUipVaccineCode()

### Community 101 - "QrVerifyRequest"
Cohesion: 0.40
Nodes (5): QrVerifyRequest, 3.11 QR Cryptographic Signing & Verification (`/api/v1/qr`), `POST /api/v1/qr/sign-batch`, `POST /api/v1/qr/sign-child-card`, `POST /api/v1/qr/verify`

### Community 104 - "scripts"
Cohesion: 0.40
Nodes (5): scripts, build, dev, test, typecheck

### Community 116 - "test_security_role_matrix.py"
Cohesion: 0.17
Nodes (11): QrBatch, _cleanup(), _concrete_path(), _dispose_db_pool(), _extract_expected_roles(), _seed_user(), _send_probe(), test_abuse_rate_limits_qr_conflict_500_guards_and_ml_info() (+3 more)

## Knowledge Gaps
- **30 thin communities (<3 nodes) omitted from report** — run `graphify query` to explore isolated nodes.

## Suggested Questions
_Questions this graph is uniquely positioned to answer:_

- **Why does `PoshanSetu — Complete Frontend API Contract & Integration Audit` connect `5.3 Strict TypeScript Model Sync (`frontend/src/api/types.ts`)` to `3. Complete Endpoint Reference (All 102 Paths / 103 Operations)`, `who_lms.py`, `IdentityMintRequest`?**
  _High betweenness centrality (0.299) - this node is a cross-community bridge._
- **Are the 82 inferred relationships involving `Principal` (e.g. with `query_live_cross_portal_dropoffs()` and `resend_otp()`) actually correct?**
  _`Principal` has 82 INFERRED edges - model-reasoned connections that need verification._
- **Should `App.tsx` be split into smaller, more focused modules?**
  _Cohesion score 0.0781786941580756 - nodes in this community are weakly interconnected._
- **Why does `3. Complete Endpoint Reference (All 102 Paths / 103 Operations)` connect `3. Complete Endpoint Reference (All 102 Paths / 103 Operations)` to `log_audit_event`, `QrVerifyRequest`, `5.3 Strict TypeScript Model Sync (`frontend/src/api/types.ts`)`, `auth/service.py`, `ack_service.py`, `cases/service.py`, `EvaluatedMeasurementDTO`, `splink_router.py`, `consent/service.py`, `pipeline.py`, `IdentityMintRequest`, `3.22 District Analytics & Supply Forecast (`/api/v1/analytics`)`, `CaseDischargeRequest`?**
  _High betweenness centrality (0.270) - this node is a cross-community bridge._
- **Are the 118 inferred relationships involving `Role` (e.g. with `query_live_cross_portal_dropoffs()` and `PrincipalWithPrefs`) actually correct?**
  _`Role` has 118 INFERRED edges - model-reasoned connections that need verification._
- **Should `get_now` be split into smaller, more focused modules?**
  _Cohesion score 0.08292682926829269 - nodes in this community are weakly interconnected._
- **Why does `get_now()` connect `get_now` to `set_system_rls_context`, `log_audit_event`, `sqlalchemy`, `seed_phase3`, `beneficiary/service.py`, `auth/service.py`, `3. Complete Endpoint Reference (All 102 Paths / 103 Operations)`, `aww/service.py`, `governance/router.py`, `EvaluatedMeasurementDTO`, `test_quality_guardian.py`, `main.py`, `pipeline.py`, `oversight/service.py`, `test_dev_b_spec_audit.py`, `apply_rls_context`, `test_ml_ranker.py`, `Beneficiary`, `stock/service.py`, `AshaVisit`, `trainer.py`, `test_phase4_voice_notif_analytics.py`, `get_now`, `ledger.py`, `cases/service.py`, `identity/router.py`, `dispatcher.py`, `cases/tasks.py`, `consent/service.py`, `IdentityMintRequest`, `Role`, `convergence.py`, `HandoverService`, `test_handovers.py`, `CaseDischargeService`, `media/router.py`, `cases/schemas.py`, `sqlalchemy_ext_asyncio`, `upsert_record`, `HandoverAckService`, `analytics/live_queries.py`, `enums.py`, `ack_service.py`, `.asha_cosign`, `splink_router.py`, `seed_gadchiroli.py`, `analytics/router.py`, `identity/schemas.py`, `qr.py`, `BeneficiaryPii`, `get_settings`, `create_access_token`, `_get_ulca_pipeline_config`?**
  _High betweenness centrality (0.117) - this node is a cross-community bridge._