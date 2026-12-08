# Graph Report - PoshanSetu  (2026-12-08)

## Corpus Check
- 343 files · ~357,598 words
- Verdict: corpus is large enough that graph structure adds value.
- Unclassified: 26 file(s) not represented in the graph (top: (none) 11, .csv 11, .example 1)

## Summary
- 4080 nodes · 17605 edges · 117 communities (86 shown, 31 thin omitted)
- Extraction: 91% EXTRACTED · 9% INFERRED · 0% AMBIGUOUS · INFERRED: 1547 edges (avg confidence: 0.93)
- Token cost: 0 input · 0 output

## Graph Freshness
- Built from commit: `dcf18dd7`
- Run `git rev-parse HEAD` and compare to check if the graph is stale.
- Run `graphify update .` after code changes (no API cost).

## Community Hubs (Navigation)
- App.tsx
- record_maternal_visit
- set_system_rls_context
- log_audit_event
- sqlalchemy
- types.ts
- seed_phase3.py
- beneficiary/service.py
- auth/service.py
- CentreReportPages.tsx
- 0001_initial_schema.py
- ConsentPage.tsx
- 3. Complete Endpoint Reference (All 102 Paths / 103 Operations)
- aww/service.py
- governance/router.py
- who_lms.py
- EvaluatedMeasurementDTO
- test_quality_guardian.py
- AuthContext.tsx
- create_app
- pipeline.py
- phase3Client.ts
- oversight/service.py
- ConsentGrant
- apply_rls_context
- parsers.py
- test_ml_ranker.py
- mocks/index.ts
- PostDischargeFollowupRequest
- Beneficiary
- SupervisorPages.tsx
- stock/service.py
- Notice
- AshaVisit
- CasePages.tsx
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
- identity/service.py
- dispatcher.py
- celery_app.py
- cases/router.py
- consent/service.py
- package.json
- useStitch
- RationPages.tsx
- GuidePages.tsx
- PoshanSetu — Complete Frontend API Contract & Integration Audit
- Role
- analytics/router.py
- qr.py
- splink_router.py
- GuideArt.tsx
- CaseDischargeService
- CaseDischargeRequest
- media/router.py
- client.ts
- cases/schemas.py
- handovers/router.py
- sqlalchemy_ext_asyncio
- upsert_record
- 5.3 Strict TypeScript Model Sync (`frontend/src/api/types.ts`)
- layout.tsx
- HandoverAckService
- longitudinal_trends.py
- compilerOptions
- StrEnum
- dependencies
- autoTranslate.ts
- 3.12 Anti-Ghost Dual-Party Ration Handovers (`/api/v1/handovers`) — QR-First + Yes/No Fallback
- _validate_child_qr_choice
- i18n/index.ts
- ClinicalEvaluation
- CitizenPages.tsx
- test_dev_b_spec_audit.py
- seed_gadchiroli.py
- BeneficiaryPii
- 3.22 District Analytics & Supply Forecast (`/api/v1/analytics`)
- useHold
- get_settings
- ImmunizationPanel
- IngestionBatch
- AwcQualityScore
- scripts
- MlRiskScore
- NotificationLog
- _dispose_db_pool
- _dispose_db_pool
- _dispose_db_pool
- dispose_db_pool_between_tests
- README.md

## God Nodes (most connected - your core abstractions)
1. `get_now()` - 233 edges
2. `Principal` - 210 edges
3. `set_system_rls_context()` - 199 edges
4. `Role` - 188 edges
5. `log_audit_event()` - 166 edges
6. `apply_rls_context()` - 140 edges
7. `Icon()` - 131 edges
8. `Header()` - 115 edges
9. `LanguageSelect()` - 115 edges
10. `post()` - 111 edges

## Surprising Connections (you probably didn't know these)
- ``POST /api/v1/cases/{case_id}/transition`` --references--> `CaseTransitionRequest`  [INFERRED]
  docs/FRONTEND_API_CONTRACT.md → backend/app/cases/schemas.py
- ``POST /api/v1/cases/{case_id}/acknowledge`` --references--> `CaseAcknowledgeRequest`  [INFERRED]
  docs/FRONTEND_API_CONTRACT.md → backend/app/cases/schemas.py
- ``POST /api/v1/cases/{case_id}/post-discharge-followup`` --references--> `PostDischargeFollowupRequest`  [INFERRED]
  docs/FRONTEND_API_CONTRACT.md → backend/app/cases/schemas.py
- ``POST /api/v1/cases/{case_id}/close`` --references--> `CaseCloseRequest`  [INFERRED]
  docs/FRONTEND_API_CONTRACT.md → backend/app/cases/schemas.py
- ``POST /api/v1/clinical/appetite-test`` --references--> `AppetiteTestRequest`  [INFERRED]
  docs/FRONTEND_API_CONTRACT.md → backend/app/clinical/router.py

## Import Cycles
- None detected.

## Communities (117 total, 31 thin omitted)

### Community 0 - "App.tsx"
Cohesion: 0.06
Nodes (92): App(), ArrivalRoute(), CaseRoute(), EVERYONE, FRONTLINE, HomePage(), InboxRoute(), Loading() (+84 more)

### Community 1 - "record_maternal_visit"
Cohesion: 0.10
Nodes (21): build_maternal_timeline(), AncIntervention, evaluate_appetite_test(), get_appetite_test_thresholds(), AncInterventionRequest, AncInterventionResponse, AppetiteTestRequest, AppetiteTestResponse (+13 more)

### Community 2 - "set_system_rls_context"
Cohesion: 0.06
Nodes (48): User, hash_mpin(), reset_local_mo_caps(), _resolve_supervisor_for_aww(), set_system_rls_context(), reset_time_offset(), _find_demo_household_pid(), _find_staff_logins() (+40 more)

### Community 3 - "log_audit_event"
Cohesion: 0.08
Nodes (21): run_age_out_children_over_6y(), DigestFlushResponse, DigestGroupSummary, flush_queued_digests(), _format_id_list(), render_digest_summary(), get_local_demo_outbox(), record_demo_outbox_preview() (+13 more)

### Community 4 - "sqlalchemy"
Cohesion: 0.16
Nodes (8): upgrade(), AuthSession, SyncProcessedEvent, QrBatch, _has_rapid_offline_burst(), _dispose_db_pool_per_test(), _dispose_db_pool_per_test(), _dispose_db_pool_per_test()

### Community 5 - "types.ts"
Cohesion: 0.02
Nodes (97): AcknowledgementAssuranceLevel, AncInterventionHistoryItem, AncInterventionResponse, AntiCollusionIndicator, AntiCollusionIndicatorCode, AppetiteTestResponse, AuditVerifyResult, AwcVisitRecord (+89 more)

### Community 6 - "seed_phase3.py"
Cohesion: 0.09
Nodes (19): AdolescentAssessment, AwcDailyStatus, AwcDailyTrack, HomeVisit, AuthorizedNominee, BeneficiaryAuthAccount, BeneficiaryKycFrs, FamilyRegistrationRequest (+11 more)

### Community 7 - "beneficiary/service.py"
Cohesion: 0.09
Nodes (58): hash_auth_otp(), verify_auth_otp_hash(), add_nominee(), beneficiary_dpdp_erase(), beneficiary_login(), beneficiary_register_account(), beneficiary_register_initiate_otp(), create_grievance() (+50 more)

### Community 8 - "auth/service.py"
Cohesion: 0.08
Nodes (54): auth_status(), forgot_mpin_initiate(), initiate_mobile_update(), login(), logout(), me(), process_sync_outbox(), refresh() (+46 more)

### Community 9 - "CentreReportPages.tsx"
Cohesion: 0.09
Nodes (33): MeasurementHistoryItem, QualityScoreRow, ChildGrowth, GrowthStatus, growthStatus(), GrowthTab, TABS, TONE (+25 more)

### Community 10 - "0001_initial_schema.py"
Cohesion: 0.12
Nodes (5): upgrade(), upgrade(), upgrade(), upgrade(), upgrade()

### Community 11 - "ConsentPage.tsx"
Cohesion: 0.05
Nodes (78): phase3Client, CaseListResponse, HandoverKpiResponse, MeasurementListResponse, MaternalTimelineCard(), useSettings(), IconName, PATHS (+70 more)

### Community 12 - "3. Complete Endpoint Reference (All 102 Paths / 103 Operations)"
Cohesion: 0.06
Nodes (35): 3.13 Public Zero-PII 1-Tap Handover Acknowledgment (`/api/v1/ack`), 3.14 Audit Hash-Chain Verification (`/api/v1/audit`), 3.15 Governance & NDGFP Open Data Export (`/api/v1/governance`), 3.17 Anthropometric Quality Guardian (`/api/v1/quality`), 3.1 System Health (`/health`), 3.20 Bhashini Multilingual Voice Triage (`/api/v1/voice`), 3.21 Notification Firewall, Digest Queue & Templates (`/api/v1/webhooks`, `/api/v1/notifications`), 3.23 Demo Harness & Mock SMS Viewer (`/api/v1/demo` — `ENV=demo` Only) (+27 more)

### Community 13 - "aww/service.py"
Cohesion: 0.12
Nodes (33): approve_registration_request(), create_home_visit(), get_centre_status(), get_daily_track(), list_home_visits(), list_registration_requests(), list_women_and_adolescents(), record_adolescent_assessment() (+25 more)

### Community 14 - "governance/router.py"
Cohesion: 0.07
Nodes (28): verify_audit_chain(), AuditLog, SecurityIncident, SystemRuntimeConfig, build_ndgfp_export(), audit_status(), audit_verify(), create_incident() (+20 more)

### Community 15 - "who_lms.py"
Cohesion: 0.08
Nodes (22): BivAssessment, check_biv(), quality_status(), adjust_height_for_posture(), calculate_who_zscores(), compute_lms_zscore(), get_compressed_lms_bundle(), _load_csv_rows() (+14 more)

### Community 16 - "EvaluatedMeasurementDTO"
Cohesion: 0.08
Nodes (30): ClinicalEvaluateApiRequest, ClinicalMeasurementRequest, evaluate_clinical_measurement(), build_hbnc_schedule(), evaluate_maternal_anc(), evaluate_newborn_birth(), MaternalAncInput, NewbornBirthInput (+22 more)

### Community 17 - "test_quality_guardian.py"
Cohesion: 0.08
Nodes (25): compute_district_summary(), evaluate_child_protocol_2023(), normalize_oedema_grade(), Protocol2023Assessment, compute_awc_quality_scores(), _get_attr(), evaluate_measurement_quality(), QualityEvaluationResult (+17 more)

### Community 18 - "AuthContext.tsx"
Cohesion: 0.04
Nodes (89): ApiError, AuthContext, AuthProvider(), DEMO_SCOPE, fetchDemoSession(), SessionKind, errorKey(), countAllPendingOutboxItems() (+81 more)

### Community 19 - "create_app"
Cohesion: 0.06
Nodes (26): require_demo_mode(), validate_runtime_security(), close_async_redis(), create_app(), http_exception_handler(), request_id_and_structured_logging(), unhandled_exception_handler(), validation_exception_handler() (+18 more)

### Community 20 - "pipeline.py"
Cohesion: 0.05
Nodes (54): get_active_phc_consent_map(), FhirRchParser, compute_row_sha256(), InMemoryFingerprintRegistry, _normalize_value(), _child_canonical_fields(), _fhir_immunization_vaccine_code(), ingest_poshan_file() (+46 more)

### Community 21 - "phase3Client.ts"
Cohesion: 0.06
Nodes (55): handlePhase3Mock(), MOCK_LOW_STOCK_THRESHOLDS, MOCK_STOCK_DISPLAY_NAMES, mockCentreStatus, mockDailyChildren, mockFraudAlerts, mockGrievances, mockHomeVisits (+47 more)

### Community 22 - "oversight/service.py"
Cohesion: 0.12
Nodes (28): _load_awc_hierarchy_map(), SupervisionVisit, WorkerTask, create_centre_visit(), create_worker_task(), list_centre_visits(), list_centre_workers(), list_fraud_alerts() (+20 more)

### Community 23 - "ConsentGrant"
Cohesion: 0.23
Nodes (6): build_discharge_bundle(), _build_loinc_observation(), _build_patient_resource(), build_referral_bundle(), _build_zscore_components(), _map_fhir_gender()

### Community 24 - "apply_rls_context"
Cohesion: 0.10
Nodes (53): AwcDirectory, CdpoWatchAction, IncentiveApproval, _action_response(), _approval_response(), _awc_response(), get_awcs(), get_block_summary() (+45 more)

### Community 25 - "parsers.py"
Cohesion: 0.12
Nodes (24): _awc_lookup(), _normalize_row_dict(), _parse_bool(), _parse_date(), _parse_migration_and_school(), _parse_optional_bool(), _parse_optional_date(), _parse_optional_datetime() (+16 more)

### Community 26 - "test_ml_ranker.py"
Cohesion: 0.06
Nodes (41): sync_tier2_ml_mode_from_db(), ChildMlFeatures, extract_features_from_history(), is_monsoon_month(), map_shap_drivers_to_actions(), ProtocolActionItem, batch_score_beneficiaries(), evaluation_metrics() (+33 more)

### Community 27 - "mocks/index.ts"
Cohesion: 0.03
Nodes (84): ASSURANCE, buildSectorSample(), CHILD_NAMES, ConsentChoices, day(), iso(), MOCK_APPETITE_TEST, MOCK_AUDIT_VERIFY (+76 more)

### Community 28 - "PostDischargeFollowupRequest"
Cohesion: 0.24
Nodes (4): post_discharge_followup(), CaseTriageRequest, PostDischargeFollowupRequest, PostDischargeFollowupResponse

### Community 29 - "Beneficiary"
Cohesion: 0.09
Nodes (45): spawn_post_discharge_tasks_for_case(), CaseIntakeService, _is_express_lane_eligible(), _resolve_org_scope(), _resolve_role_owner(), BlockTriageState, CaseEvent, CaseRecord (+37 more)

### Community 30 - "SupervisorPages.tsx"
Cohesion: 0.05
Nodes (108): getAccountabilityKpis(), getSystemValidationReport(), AshaVisitApiItem, CaseWorklistItem, HandoverListResponse, PhcInboxItem, PhcInboxResponse, PostDischargeTimelineResponse (+100 more)

### Community 31 - "stock/service.py"
Cohesion: 0.18
Nodes (22): StockItemType, StockLedgerEntry, StockOrder, create_stock_order(), get_stock_summary(), receive_stock_order(), record_stock_count(), record_stock_intake() (+14 more)

### Community 32 - "Notice"
Cohesion: 0.06
Nodes (90): apiClient, saveDoctorTriage(), usePortalState(), BeneficiaryDetailNamedResponse, CaseDetail, ConsentGrantsPayload, ConsentHistoryResponse, EvaluatedMeasurement (+82 more)

### Community 33 - "AshaVisit"
Cohesion: 0.13
Nodes (27): AshaVisit, CommunityMuacScreening, FrontlineFlag, VhsndMobilization, acknowledge_frontline_flag(), asha_status(), AshaVisitCompleteRequest, AshaVisitCreateRequest (+19 more)

### Community 34 - "CasePages.tsx"
Cohesion: 0.13
Nodes (23): Tone, resources, FORM, OWNER, CloseCasePage(), check(), close(), DAYS (+15 more)

### Community 35 - "phase4Client.ts"
Cohesion: 0.05
Nodes (66): asRecord(), awcs, currentFreezeState(), currentMonth, ensureIncentives(), handlePhase4Mock(), immunizationRecords, incentives (+58 more)

### Community 36 - "test_phase4_voice_notif_analytics.py"
Cohesion: 0.12
Nodes (15): _extract_ulca_endpoint(), _get_ulca_pipeline_config(), run_voice_triage(), _normalize_spoken_numbers(), parse_clinical_voice(), _parse_int_token(), VoiceTriageRequest, VoiceTriageResponse (+7 more)

### Community 38 - "get_now"
Cohesion: 0.12
Nodes (17): create_access_token(), decode_access_token(), generate_refresh_token(), _get_jwt_secret(), demo_status(), reset_demo(), switch_role(), time_warp() (+9 more)

### Community 39 - "PoshanApiClient"
Cohesion: 0.09
Nodes (10): 5.1 Transport, Auth Lifecycle & HTTP Client Fixes (`frontend/src/api/client.ts`), clearPersistedAuthState(), deviceIdFor(), isDemoFrontendEnv(), PoshanApiClient, failed(), shiftSampleDates(), shift() (+2 more)

### Community 40 - "getMockFixture"
Cohesion: 0.08
Nodes (36): ackMockGiven(), buildMockSupplyForecast(), buildPostDischargeTimeline(), changeMockCase(), defaultConsentsMap(), getLiveMockCases(), getMockFixture(), givenToHandover() (+28 more)

### Community 41 - "portalState.ts"
Cohesion: 0.09
Nodes (32): addAwwNewCaseFlag(), addCommunityMuac(), AshaScheduledVisit, AwwNewCaseFlag, CommunityMuacRecord, completeAshaVisit(), ComplicationKey, CounterReferralNote (+24 more)

### Community 42 - "parser.py"
Cohesion: 0.13
Nodes (12): _extract_awc_id(), _extract_codes(), _extract_patient_name(), _extract_source_ref(), _get_bucket(), _match_subject_key(), _parse_date(), _weight_to_kg() (+4 more)

### Community 43 - "ledger.py"
Cohesion: 0.16
Nodes (25): allowed_verification_paths_for(), _assert_child_qr_active(), assert_pending_handover(), decode_qr_metadata(), _derive_ack_fields(), encode_no_qr_marker(), HandoverLedgerService, is_demo_mock_sms() (+17 more)

### Community 44 - "CdpoMorePages.tsx"
Cohesion: 0.07
Nodes (53): computeCdpoIncentives(), createCdpoAwc(), createCdpoStaff(), createCdpoWatchAction(), decideCdpoIncentive(), getCdpoBlockSummary(), getCdpoWatchList(), listCdpoAwcs() (+45 more)

### Community 45 - "cases/service.py"
Cohesion: 0.15
Nodes (18): validate_ownership_invariants(), acknowledge_escalation(), log_case_watch_action(), toggle_batch_triage(), toggle_shadow_mode(), BatchTriageToggleRequest, BlockTriageStateResponse, CaseAcknowledgeRequest (+10 more)

### Community 46 - "identity/service.py"
Cohesion: 0.08
Nodes (36): CategoryChangeItem, list_category_changes(), list_tenure_records(), migrate_beneficiary(), MigrateBeneficiaryRequest, MigrateBeneficiaryResponse, move_to_lactating(), MoveToLactatingRequest (+28 more)

### Community 47 - "dispatcher.py"
Cohesion: 0.08
Nodes (20): apply_express_lane_routing(), run_handover_anticollusion_check(), _check_and_record_routine_cap(), LiveNotificationDispatcher, render_and_dispatch_notification(), _render_dto_body(), SafeNotificationPayload, assert_no_pii_in_template_vars() (+12 more)

### Community 48 - "celery_app.py"
Cohesion: 0.08
Nodes (17): age_out_children_over_6y(), execute_job(), handover_anticollusion_check(), _run_with_db(), flush_notification_digests(), run_flush_notification_digests(), _run_with_db(), compute_nightly_awc_quality_scores() (+9 more)

### Community 49 - "cases/router.py"
Cohesion: 0.16
Nodes (19): acknowledge_case(), cases_status(), cdpo_status(), close_case(), cmam_exit_case(), discharge_case(), get_case_by_referral_code(), get_case_detail() (+11 more)

### Community 50 - "consent/service.py"
Cohesion: 0.12
Nodes (28): hash_consent_otp(), verify_consent_otp_hash(), consent_status(), get_consent_history(), initiate_otp(), offline_witness(), renew_consent(), revoke_consent() (+20 more)

### Community 51 - "package.json"
Cohesion: 0.10
Nodes (27): devDependencies, autoprefixer@^10.7.1, postcss@^8.5.34, tailwindcss@^3.4.17, @types/qrcode@^1.5.5, @types/react@^18.3.12, @types/react-dom@^18.3.1, typescript@^5.6.3 (+19 more)

### Community 52 - "useStitch"
Cohesion: 0.18
Nodes (10): CategoryChangeItem, TenureRecordItem, WomanAdolescentRecord, useStitch(), CategoryChangesPage(), MigratedOut(), MigrateIn(), MigrationPage() (+2 more)

### Community 53 - "RationPages.tsx"
Cohesion: 0.08
Nodes (32): HandoverStatus, NoQrReason, QrChildCardSignResponse, downloadQrPdf(), loadVoices(), pickVoice(), QrImage(), SAMPLE (+24 more)

### Community 54 - "GuidePages.tsx"
Cohesion: 0.14
Nodes (16): GuideArt(), GuideBanner(), toggle(), update(), Player(), FollowUp, GUIDE_GAP_DAYS, GUIDE_TONE (+8 more)

### Community 55 - "PoshanSetu — Complete Frontend API Contract & Integration Audit"
Cohesion: 0.14
Nodes (13): 1.1 Local Development Server, 1.2 Authentication Modes, 1.3 Role-Based Payload Differences & HTTP Error Cheat Sheet, 1. Quickstart, Base URL & Authentication Rules, 2. Portal-to-Endpoint Quick Index, 4.1 Locked Backend String Enums (`backend/app/shared/enums.py`), 4.2 End-to-End Call Recipes (5 Storyboard Flows), 4. Locked Enums & End-to-End Storyboard Flow Recipes (+5 more)

### Community 56 - "Role"
Cohesion: 0.20
Nodes (22): reset_rate_limits(), Role, _cleanup_users_and_data(), _seed_user(), test_c1_dev_b_and_status_endpoints_require_jwt_and_rbac(), test_c4_consent_and_handover_otp_lockout_salted_hmac_and_ack_rate_limit(), test_c4_login_rate_limit_constant_time_and_reset(), test_c5_qr_batch_ownership_and_resign_conflict() (+14 more)

### Community 57 - "analytics/router.py"
Cohesion: 0.08
Nodes (36): AwcVisitRecord, _build_gadchiroli_convergence_inputs(), _build_ml_features_for_event(), _classify_high_risk_gap(), CrossPortalConvergenceResponse, CrossPortalDropoffAlert, CrossPortalReconcileRequest, detect_cross_portal_dropoffs() (+28 more)

### Community 58 - "qr.py"
Cohesion: 0.13
Nodes (23): ChildQrCard, compute_qr_sig8(), _fail_verify(), _get_qr_secret(), is_yymm_expired(), QrService, sign_child_card_qr(), sign_thr_batch_qr() (+15 more)

### Community 59 - "splink_router.py"
Cohesion: 0.08
Nodes (34): BeneficiaryDetailNamedResponse, BeneficiaryPhcConsentedResponse, MotherChildLinkResultItem, _require_view_in_schema(), SplinkAutoMergeItem, SplinkQueueCreatedItem, SplinkQueuePseudonymisedItem, SplinkQueueResponse (+26 more)

### Community 60 - "GuideArt.tsx"
Cohesion: 0.12
Nodes (13): At(), Calendar(), Cross(), delay(), Drops(), Growth(), Packet(), Pill() (+5 more)

### Community 61 - "CaseDischargeService"
Cohesion: 0.23
Nodes (10): CaseDischargeService, _validate_measurement(), _validate_structured_proof(), _validate_discharge_weight_plausibility(), validate_transition(), fetch_scoped_case(), has_text(), CaseCloseRequest (+2 more)

### Community 62 - "CaseDischargeRequest"
Cohesion: 0.10
Nodes (16): verify_case_arrival(), CaseDischargeRequest, CaseVerifyArrivalRequest, CaseVerifyArrivalResponse, _validate_toggle_reason(), 3.8 Case Management & Strict FSM (`/api/v1/cases`), `GET /api/v1/cases`, `GET /api/v1/cases/{case_id}` (+8 more)

### Community 63 - "media/router.py"
Cohesion: 0.16
Nodes (11): MediaObject, _decode_base64_payload(), get_media_bytes(), get_media_metadata(), _load_authorized_media(), media_status(), MediaMetadataResponse, _parse_optional_dt() (+3 more)

### Community 64 - "client.ts"
Cohesion: 0.09
Nodes (23): API_MODE, ApiClientConfig, ApiErrorOptions, ApiMode, DEFAULT_CONFIG, InternalRequestOptions, KnownHttpErrorStatus, SAMPLE_TODAY (+15 more)

### Community 65 - "cases/schemas.py"
Cohesion: 0.10
Nodes (22): get_active_phc_consent(), project_case_detail(), project_case_list_item(), _build_case_cursor_filter(), CaseQueryService, list_cases(), CaseListResponse, CaseNamedListItem (+14 more)

### Community 66 - "handovers/router.py"
Cohesion: 0.16
Nodes (15): enforce_rate_limit(), ack_status(), asha_cosign_handover(), confirm_handover_otp(), get_handover_kpi(), get_public_ack_prompt(), handovers_status(), initiate_handover() (+7 more)

### Community 67 - "sqlalchemy_ext_asyncio"
Cohesion: 0.13
Nodes (8): AwcQualityScoreResult, query_live_awc_quality_scores(), _scoped_lgd_awcs(), get_awc_scores(), get_scale_drift_alerts(), who_lms_bundle(), get_db(), test_centre_analytics_detects_all_5_heaping_and_2_drift_awcs_zero_false_alarms()

### Community 68 - "upsert_record"
Cohesion: 0.09
Nodes (21): ImmunizationRecord, get_beneficiary_immunizations(), get_due_immunizations(), get_schedule_defaults(), post_immunization_record(), post_seed_schedule(), ImmunizationRecordWrite, _add_months() (+13 more)

### Community 69 - "5.3 Strict TypeScript Model Sync (`frontend/src/api/types.ts`)"
Cohesion: 0.10
Nodes (21): 3.19 Tier 2 LightGBM + SHAP Priority Ranker (`/api/v1/ml`), 3.4 Identity Vault & Beneficiary Lookup (`/api/v1/identity`), 5.3 Strict TypeScript Model Sync (`frontend/src/api/types.ts`), `GET /api/v1/identity/beneficiaries/{pseudonym_id}`, `GET /api/v1/ml/evaluation-metrics`, `GET /api/v1/ml/model-info`, `POST /api/v1/identity/mint`, `POST /api/v1/ml/batch-score` (+13 more)

### Community 70 - "layout.tsx"
Cohesion: 0.11
Nodes (21): HELP_STEPS, helpTopic(), previousPath(), visited, ASHA_TABS, CASES, CENTRES, goBack() (+13 more)

### Community 71 - "HandoverAckService"
Cohesion: 0.16
Nodes (7): HandoverAckService, HandoverOtpStore, verify_handover_otp_hash(), submit_public_ack(), HandoverAckSubmitRequest, HandoverAckSubmitResponse, HandoverAckViewResponse

### Community 72 - "longitudinal_trends.py"
Cohesion: 0.22
Nodes (7): evaluate_longitudinal_trends(), LongitudinalTrendResult, PostDischargeContext, PriorClinicalVisit, load_longitudinal_priors(), LongitudinalPriors, persist_tier2_ml_mode()

### Community 73 - "compilerOptions"
Cohesion: 0.11
Nodes (18): compilerOptions, allowImportingTsExtensions, isolatedModules, jsx, lib, module, moduleResolution, noEmit (+10 more)

### Community 74 - "StrEnum"
Cohesion: 0.29
Nodes (6): CdpoActionType, GrievanceStatus, ImmunizationStatus, IncentiveStatus, RegistrationRequestStatus, SecurityIncidentStatus

### Community 75 - "dependencies"
Cohesion: 0.12
Nodes (16): dependencies, html5-qrcode@^2.3.8, jspdf@^2.5.2, localforage@^1.10.0, qrcode@^1.5.4, react@^18.3.1, react-dom@^18.3.1, react-i18next@^15.4.0 (+8 more)

### Community 76 - "autoTranslate.ts"
Cohesion: 0.19
Nodes (15): ATTRIBUTES, column(), fixAttributes(), fixText(), original, originalAttr, SKIP, startAutoTranslate() (+7 more)

### Community 77 - "3.12 Anti-Ghost Dual-Party Ration Handovers (`/api/v1/handovers`) — QR-First + Yes/No Fallback"
Cohesion: 0.29
Nodes (7): 3.12 Anti-Ghost Dual-Party Ration Handovers (`/api/v1/handovers`) — QR-First + Yes/No Fallback, `GET /api/v1/handovers`, `GET /api/v1/handovers/kpi`, `POST /api/v1/handovers/asha-cosign`, `POST /api/v1/handovers/{handover_id}/confirm-otp`, `POST /api/v1/handovers/initiate`, `POST /api/v1/handovers/offline-confirm`

### Community 82 - "CitizenPages.tsx"
Cohesion: 0.06
Nodes (61): PhotoButton(), useWords(), useLocalName(), localName(), CATEGORIES, CENTRES, eddFromWeek(), FAMILY_TABS (+53 more)

### Community 83 - "test_dev_b_spec_audit.py"
Cohesion: 0.11
Nodes (15): BlockSupplyForecast, build_block_supply_forecast(), compute_supply_forecast(), SupplyItemSnapshot, suppress_supply_forecasts(), test_supply_forecast_single_source_of_truth_thresholds_and_labels(), _dispose_engine_around_tests(), _iter_dev_b_python_files() (+7 more)

### Community 84 - "seed_gadchiroli.py"
Cohesion: 0.05
Nodes (38): get_awc_hierarchy(), get_lgd_hierarchy_map(), LgdAwcEntry, validate_mint_lgd_hierarchy(), _interpolate_lenhei_lms(), BivRootCause, ConsentPurpose, BeneficiaryMintDTO (+30 more)

### Community 90 - "BeneficiaryPii"
Cohesion: 0.18
Nodes (18): compute_phonetic_surname(), BeneficiaryPii, BirthRecord, MaternalProfile, MotherChildLink, SplinkReviewQueue, _cleanup_oversight(), _login_headers() (+10 more)

### Community 93 - "3.22 District Analytics & Supply Forecast (`/api/v1/analytics`)"
Cohesion: 0.20
Nodes (10): 3.22 District Analytics & Supply Forecast (`/api/v1/analytics`), `GET /api/v1/analytics/cross-portal-dropoffs`, `GET /api/v1/analytics/district-summary`, `GET /api/v1/analytics/nfhs-benchmarks`, `GET /api/v1/analytics/random-audit-sample`, `GET /api/v1/analytics/supply-forecast`, `GET /api/v1/analytics/supply-forecast/suppressed`, `POST /api/v1/analytics/cross-portal-dropoffs/reconcile` (+2 more)

### Community 95 - "useHold"
Cohesion: 0.31
Nodes (9): installGlobalButtonHaptics(), vibrateConfirm(), vibrateHoldStep(), vibrateTap(), useHold(), keyDown(), keyUp(), start() (+1 more)

### Community 96 - "get_settings"
Cohesion: 0.06
Nodes (26): AuthOtpStore, derive_offline_verifier(), refresh_expiry_from_now(), verify_mpin(), _cap_key(), get_mo_daily_cap_limit(), get_mo_urgent_cap_count(), increment_mo_urgent_cap() (+18 more)

### Community 98 - "ImmunizationPanel"
Cohesion: 0.36
Nodes (8): getBeneficiaryImmunizations(), seedImmunizationSchedule(), upsertImmunizationRecord(), ImmunizationPanel(), refresh(), save(), seed(), isUipVaccineCode()

### Community 104 - "scripts"
Cohesion: 0.40
Nodes (5): scripts, build, dev, test, typecheck

## Knowledge Gaps
- **31 thin communities (<3 nodes) omitted from report** — run `graphify query` to explore isolated nodes.

## Suggested Questions
_Questions this graph is uniquely positioned to answer:_

- **Why does `PoshanSetu — Complete Frontend API Contract & Integration Audit` connect `PoshanSetu — Complete Frontend API Contract & Integration Audit` to `3. Complete Endpoint Reference (All 102 Paths / 103 Operations)`?**
  _High betweenness centrality (0.279) - this node is a cross-community bridge._
- **Are the 82 inferred relationships involving `Principal` (e.g. with `query_live_cross_portal_dropoffs()` and `resend_otp()`) actually correct?**
  _`Principal` has 82 INFERRED edges - model-reasoned connections that need verification._
- **Should `App.tsx` be split into smaller, more focused modules?**
  _Cohesion score 0.0637741046831956 - nodes in this community are weakly interconnected._
- **Why does `3. Complete Endpoint Reference (All 102 Paths / 103 Operations)` connect `3. Complete Endpoint Reference (All 102 Paths / 103 Operations)` to `5.3 Strict TypeScript Model Sync (`frontend/src/api/types.ts`)`, `auth/service.py`, `3.12 Anti-Ghost Dual-Party Ration Handovers (`/api/v1/handovers`) — QR-First + Yes/No Fallback`, `cases/service.py`, `EvaluatedMeasurementDTO`, `consent/service.py`, `pipeline.py`, `PoshanSetu — Complete Frontend API Contract & Integration Audit`, `qr.py`, `splink_router.py`, `3.22 District Analytics & Supply Forecast (`/api/v1/analytics`)`, `CaseDischargeRequest`?**
  _High betweenness centrality (0.262) - this node is a cross-community bridge._
- **Are the 118 inferred relationships involving `Role` (e.g. with `query_live_cross_portal_dropoffs()` and `PrincipalWithPrefs`) actually correct?**
  _`Role` has 118 INFERRED edges - model-reasoned connections that need verification._
- **Should `record_maternal_visit` be split into smaller, more focused modules?**
  _Cohesion score 0.10420168067226891 - nodes in this community are weakly interconnected._
- **Why does `get_now()` connect `upsert_record` to `record_maternal_visit`, `set_system_rls_context`, `log_audit_event`, `sqlalchemy`, `seed_phase3.py`, `beneficiary/service.py`, `auth/service.py`, `3. Complete Endpoint Reference (All 102 Paths / 103 Operations)`, `aww/service.py`, `governance/router.py`, `EvaluatedMeasurementDTO`, `test_quality_guardian.py`, `create_app`, `pipeline.py`, `oversight/service.py`, `ConsentGrant`, `apply_rls_context`, `test_ml_ranker.py`, `Beneficiary`, `stock/service.py`, `AshaVisit`, `test_phase4_voice_notif_analytics.py`, `get_now`, `ledger.py`, `cases/service.py`, `identity/service.py`, `dispatcher.py`, `celery_app.py`, `consent/service.py`, `Role`, `analytics/router.py`, `qr.py`, `splink_router.py`, `CaseDischargeService`, `CaseDischargeRequest`, `media/router.py`, `cases/schemas.py`, `sqlalchemy_ext_asyncio`, `HandoverAckService`, `test_dev_b_spec_audit.py`, `seed_gadchiroli.py`, `BeneficiaryPii`, `get_settings`?**
  _High betweenness centrality (0.129) - this node is a cross-community bridge._