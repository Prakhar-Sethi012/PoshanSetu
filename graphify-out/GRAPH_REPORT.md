# Graph Report - PoshanSetu  (2026-12-10)

## Corpus Check
- 352 files · ~394,818 words
- Verdict: corpus is large enough that graph structure adds value.
- Unclassified: 26 file(s) not represented in the graph (top: (none) 11, .csv 11, .example 1)

## Summary
- 4306 nodes · 18283 edges · 136 communities (98 shown, 38 thin omitted)
- Extraction: 93% EXTRACTED · 7% INFERRED · 0% AMBIGUOUS · INFERRED: 1207 edges (avg confidence: 0.93)
- Token cost: 0 input · 0 output

## Graph Freshness
- Built from commit: `31615f92`
- Run `git rev-parse HEAD` and compare to check if the graph is stale.
- Run `graphify update .` after code changes (no API cost).

## Community Hubs (Navigation)
- client.ts
- apply_rls_context
- get_now
- enums.py
- asha/router.py
- types.ts
- usePrincipal
- oversight/router.py
- auth/service.py
- CitizenPages.tsx
- 3. Complete Endpoint Reference (All 102 Paths / 103 Operations)
- seed_gadchiroli.py
- parsers.py
- get_now
- splink_engine.py
- AsyncSession
- readJson
- analytics/live_queries.py
- get_ingestion_batch_receipt
- .resend_otp
- set_system_rls_context
- phase3Client.ts
- layout.tsx
- CdpoMorePages.tsx
- test_handovers.py
- upsert_record
- identity/schemas.py
- mocks/index.ts
- pipeline.py
- App.tsx
- SupervisorPages.tsx
- stock/service.py
- useToast
- BlockSupplyForecast
- trainer.py
- phase4Client.ts
- bhashini_client.py
- log_audit_event
- demo/router.py
- PoshanApiClient
- getMockFixture
- portalState.ts
- parser.py
- analytics/router.py
- test_ml_ranker.py
- .login
- consent/router.py
- test_notification_pii_firewall_and_multilingual_dispatch
- .initiate_otp
- cases/router.py
- beneficiary/service.py
- package.json
- BaseModel
- DashboardPage.tsx
- sqlalchemy
- IdentityMintRequest
- dispose_db_pool_between_tests
- convergence.py
- handovers/router.py
- .resolve_review
- priors.py
- identity/router.py
- 3.8 Case Management & Strict FSM (`/api/v1/cases`)
- maternal_lifecycle_exit
- test_clinical_engine.py
- flush_digest_notifications
- GrowthTrajectoryCard.tsx
- CaseCloseRequest
- test_module6_voice_httpx_mock_and_notifications_mock_outbox
- 3.19 Tier 2 LightGBM + SHAP Priority Ranker (`/api/v1/ml`)
- IdentityService
- create_access_token
- PoshanSetu — Complete Frontend API Contract & Integration Audit
- compilerOptions
- upload_media
- dependencies
- autoTranslate.ts
- seed_phase4.py
- export_discharge_bundle
- i18n/index.ts
- test_section5_cursor_pagination_role_views_splits_and_pinned_deps
- AncManagement.tsx
- FamilyDashboard.tsx
- run_nightly_quality_analytics
- who_lms.py
- 3.12 Anti-Ghost Dual-Party Ration Handovers (`/api/v1/handovers`) — QR-First + Yes/No Fallback
- useWords
- log_audit_event
- qr.py
- test_batch2_doctor_fixes.py
- ConsentGrantResponse
- ledger.py
- _resolve_checklist_context
- 3.22 District Analytics & Supply Forecast (`/api/v1/analytics`)
- _predict_probs_and_shap
- useHold
- run_flush_notification_digests
- ChildPages.tsx
- get_counter_status
- clock.py
- _validate_child_qr_choice
- mock_sms_outbox_list
- IngestionBatch
- AwcQualityScore
- scripts
- _get_ulca_pipeline_config
- NotificationLog
- _dispose_db_pool
- _dispose_db_pool
- _dispose_db_pool
- set_system_rls_context
- QualityStatus
- governance/router.py
- README.md

## God Nodes (most connected - your core abstractions)
1. `get_now()` - 257 edges
2. `set_system_rls_context()` - 217 edges
3. `Role` - 169 edges
4. `log_audit_event()` - 166 edges
5. `apply_rls_context()` - 144 edges
6. `Icon()` - 132 edges
7. `Principal` - 127 edges
8. `Header()` - 117 edges
9. `LanguageSelect()` - 117 edges
10. `post()` - 111 edges

## Surprising Connections (you probably didn't know these)
- ``GET /api/v1/audit/verify`` --references--> `AuditVerifyResponse`  [INFERRED]
  docs/FRONTEND_API_CONTRACT.md → backend/app/governance/schemas.py
- `Role-Based Data Shaping Rules (`view` Discriminator Unions)` --references--> `ConsentGrant`  [INFERRED]
  docs/FRONTEND_API_CONTRACT.md → backend/app/identity/models.py
- ``GET /api/v1/identity/beneficiaries/{pseudonym_id}`` --references--> `BeneficiaryDetailResponse`  [INFERRED]
  docs/FRONTEND_API_CONTRACT.md → frontend/src/api/types.ts
- ``POST /api/v1/voice/triage`` --references--> `VoiceTriageRequest`  [INFERRED]
  docs/FRONTEND_API_CONTRACT.md → backend/app/voice/clinical_voice_parser.py
- ``POST /api/v1/cdpo/batch-triage`` --references--> `BatchTriageToggleRequest`  [INFERRED]
  docs/FRONTEND_API_CONTRACT.md → backend/app/cases/schemas.py

## Import Cycles
- None detected.

## Communities (136 total, 38 thin omitted)

### Community 0 - "client.ts"
Cohesion: 0.09
Nodes (33): API_MODE, ApiClientConfig, ApiError, ApiErrorOptions, ApiMode, DEFAULT_CONFIG, InternalRequestOptions, KnownHttpErrorStatus (+25 more)

### Community 1 - "apply_rls_context"
Cohesion: 0.10
Nodes (43): IncentiveApproval, _action_response(), _approval_response(), _awc_response(), get_awcs(), get_block_summary(), get_incentives(), get_staff() (+35 more)

### Community 2 - "get_now"
Cohesion: 0.05
Nodes (66): User, hash_mpin(), verify_mpin(), AdolescentAssessment, AwcDailyStatus, AwcDailyTrack, HomeVisit, AuthorizedNominee (+58 more)

### Community 3 - "enums.py"
Cohesion: 0.04
Nodes (73): _load_awc_hierarchy_map(), _resolve_org_scope(), _resolve_role_owner(), build_nightly_worklists(), run_build_nightly_worklists(), run_missed_anc_watchdog(), run_sla_watchdog(), run_spawn_post_discharge_tasks() (+65 more)

### Community 4 - "asha/router.py"
Cohesion: 0.13
Nodes (27): AshaVisit, CommunityMuacScreening, FrontlineFlag, VhsndMobilization, acknowledge_frontline_flag(), asha_status(), AshaVisitCompleteRequest, AshaVisitCreateRequest (+19 more)

### Community 5 - "types.ts"
Cohesion: 0.02
Nodes (107): 5.3 Strict TypeScript Model Sync (`frontend/src/api/types.ts`), `POST /api/v1/webhooks/notifications`, AcknowledgementAssuranceLevel, AncInterventionHistoryItem, AntiCollusionIndicator, AntiCollusionIndicatorCode, ApiErrorBody, AppetiteTestResponse (+99 more)

### Community 6 - "usePrincipal"
Cohesion: 0.05
Nodes (64): phase3Client, AddBeneficiaryPage(), fail(), reset(), submit(), Field, Migration, MintResult (+56 more)

### Community 7 - "oversight/router.py"
Cohesion: 0.07
Nodes (36): create_centre_visit(), create_worker_task(), list_centre_visits(), list_centre_workers(), list_fraud_alerts(), list_oversight_grievances(), list_worker_tasks(), mark_worker_task_done() (+28 more)

### Community 8 - "auth/service.py"
Cohesion: 0.10
Nodes (43): auth_status(), forgot_mpin_initiate(), initiate_mobile_update(), login(), logout(), process_sync_outbox(), refresh(), resend_otp() (+35 more)

### Community 9 - "CitizenPages.tsx"
Cohesion: 0.09
Nodes (29): PhotoButton(), CATEGORIES, CENTRES, eddFromWeek(), FAMILY_TABS, FamilyHeader(), FamilyHelpPage(), submitTicket() (+21 more)

### Community 10 - "3. Complete Endpoint Reference (All 102 Paths / 103 Operations)"
Cohesion: 0.06
Nodes (32): 3.10 CDPO Triage Circuit Breakers (`/api/v1/cdpo`), 3.13 Public Zero-PII 1-Tap Handover Acknowledgment (`/api/v1/ack`), 3.14 Audit Hash-Chain Verification (`/api/v1/audit`), 3.15 Governance & NDGFP Open Data Export (`/api/v1/governance`), 3.17 Anthropometric Quality Guardian (`/api/v1/quality`), 3.1 System Health (`/health`), 3.20 Bhashini Multilingual Voice Triage (`/api/v1/voice`), 3.24 Module Readiness Probes (`22` `/*/status` Endpoints) (+24 more)

### Community 11 - "seed_gadchiroli.py"
Cohesion: 0.08
Nodes (24): compute_supply_forecast(), _chunked_execute(), _derive_measurement_eval(), GadchiroliDataset, generate_gadchiroli_dataset(), _next_unique_mint(), _inverse_lms(), main() (+16 more)

### Community 12 - "parsers.py"
Cohesion: 0.14
Nodes (20): _awc_lookup(), _normalize_row_dict(), _parse_bool(), _parse_date(), _parse_migration_and_school(), _parse_optional_bool(), _parse_optional_date(), _parse_optional_datetime() (+12 more)

### Community 13 - "get_now"
Cohesion: 0.11
Nodes (34): approve_registration_request(), create_home_visit(), get_centre_status(), get_daily_track(), list_home_visits(), list_registration_requests(), list_women_and_adolescents(), record_adolescent_assessment() (+26 more)

### Community 14 - "splink_engine.py"
Cohesion: 0.12
Nodes (16): MotherChildLinkResultItem, SplinkAutoMergeItem, SplinkQueueCreatedItem, SplinkQueuePseudonymisedItem, SplinkQueueSupervisorItem, _build_splink_settings(), derive_match_reasons(), _first_token() (+8 more)

### Community 15 - "AsyncSession"
Cohesion: 0.12
Nodes (24): BeneficiaryKycFrs, beneficiary_dpdp_erase(), create_grievance(), delete_nominee(), enroll_frs(), get_beneficiary_active_otp(), get_beneficiary_dashboard(), get_beneficiary_me() (+16 more)

### Community 16 - "readJson"
Cohesion: 0.05
Nodes (61): getDoNowChecklist(), DoNowChecklistItem, badgeClasses(), DoNowChecklistCard(), toggleItem(), DoNowChecklistCardProps, formatSummary(), AuthProvider() (+53 more)

### Community 17 - "analytics/live_queries.py"
Cohesion: 0.17
Nodes (11): DistrictSummaryKPI, _child_min_dob(), _parse_flags(), _prepare_scope(), query_accountability_kpis(), query_centre_scorecards(), query_live_district_summary(), query_live_supply_forecast() (+3 more)

### Community 18 - "get_ingestion_batch_receipt"
Cohesion: 0.25
Nodes (6): _batch_scope_predicate(), get_ingestion_batch_receipt(), ingest_status(), list_ingestion_batches(), measurements_status(), _receipt_from_batch_row()

### Community 19 - ".resend_otp"
Cohesion: 0.10
Nodes (14): OtpChallenge, AuthOtpStore, consume_db_otp_challenge(), hash_auth_otp(), load_db_otp_challenge(), persist_db_otp_challenge(), _write(), record_db_otp_failed_attempt() (+6 more)

### Community 20 - "set_system_rls_context"
Cohesion: 0.06
Nodes (65): AuthSession, SyncProcessedEvent, CaseIntakeService, _is_express_lane_eligible(), CaseEvent, CaseRecord, MeasurementReadOnly, PostDischargeTask (+57 more)

### Community 21 - "phase3Client.ts"
Cohesion: 0.05
Nodes (64): buildMockSupplyForecast(), getMockStockState(), handlePhase3Mock(), MOCK_LOW_STOCK_THRESHOLDS, MOCK_STOCK_DISPLAY_NAMES, MockActiveOtpEntry, mockActiveOtps, mockCentreStatus (+56 more)

### Community 22 - "layout.tsx"
Cohesion: 0.04
Nodes (68): ConsentGrantsPayload, InitiateOtpResponse, HELP_STEPS, helpTopic(), previousPath(), visited, OutboxState, DEFAULTS (+60 more)

### Community 23 - "CdpoMorePages.tsx"
Cohesion: 0.08
Nodes (46): computeCdpoIncentives(), createCdpoAwc(), createCdpoStaff(), createCdpoWatchAction(), decideCdpoIncentive(), getCdpoWatchList(), listCdpoIncentives(), listCdpoStaff() (+38 more)

### Community 24 - "test_handovers.py"
Cohesion: 0.20
Nodes (15): HandoverEvent, QrBatch, handover_anticollusion_check(), _has_rapid_offline_burst(), _resolve_supervisor_for_aww(), run_handover_anticollusion_check(), _run_with_db(), _cleanup_handover_data() (+7 more)

### Community 25 - "upsert_record"
Cohesion: 0.20
Nodes (15): ImmunizationRecord, get_beneficiary_immunizations(), get_due_immunizations(), get_schedule_defaults(), post_immunization_record(), post_seed_schedule(), _add_months(), beneficiary_records() (+7 more)

### Community 26 - "identity/schemas.py"
Cohesion: 0.18
Nodes (14): _require_view_in_schema(), SplinkQueueResponse, SplinkResolveRequest, SplinkResolveResponse, SplinkRunRequest, SplinkRunResponse, get_splink_queue(), resolve_splink_review() (+6 more)

### Community 27 - "mocks/index.ts"
Cohesion: 0.03
Nodes (85): ASSURANCE, buildSectorSample(), CHILD_NAMES, ConsentChoices, day(), iso(), MOCK_APPETITE_TEST, MOCK_AUDIT_VERIFY (+77 more)

### Community 28 - "pipeline.py"
Cohesion: 0.07
Nodes (40): FhirRchParser, compute_row_sha256(), InMemoryFingerprintRegistry, _normalize_value(), _child_canonical_fields(), _fhir_immunization_vaccine_code(), ingest_poshan_file(), ingest_rch_csv() (+32 more)

### Community 29 - "App.tsx"
Cohesion: 0.06
Nodes (89): App(), ArrivalRoute(), CaseRoute(), EVERYONE, FRONTLINE, InboxRoute(), Loading(), RoleOnly() (+81 more)

### Community 30 - "SupervisorPages.tsx"
Cohesion: 0.05
Nodes (113): getAccountabilityKpis(), getCdpoBlockSummary(), getSystemValidationReport(), listCdpoAwcs(), QualityScoreRow, HomePage(), usePrincipal(), Row() (+105 more)

### Community 31 - "stock/service.py"
Cohesion: 0.44
Nodes (10): StockItemType, LowStockAlert, StockCountRequest, StockCountResponse, StockIntakeRequest, StockLedgerEntryResponse, StockOrderCreateRequest, StockOrderReceiveRequest (+2 more)

### Community 32 - "useToast"
Cohesion: 0.04
Nodes (145): apiClient, saveDoctorTriage(), toggleVhsndMobilized(), usePortalState(), BeneficiaryDetailResponse, CaseDetail, ConsentHistoryResponse, EvaluatedMeasurement (+137 more)

### Community 33 - "BlockSupplyForecast"
Cohesion: 0.16
Nodes (8): BlockSupplyForecast, build_block_supply_forecast(), SupplyItemSnapshot, test_supply_forecast_single_source_of_truth_thresholds_and_labels(), _iter_dev_b_python_files(), test_golden_rules_1_2_3_5_static_invariants(), test_module5_ml_cross_process_determinism_metrics_and_toggle(), test_module7_analytics_supply_math_suppression_and_zero_pii()

### Community 34 - "trainer.py"
Cohesion: 0.20
Nodes (7): extract_features_from_history(), is_monsoon_month(), _compute_file_sha256(), load_or_train_tier2_bundle(), _sha256_sidecar_path(), _sigmoid(), train_and_save_tier2_models()

### Community 35 - "phase4Client.ts"
Cohesion: 0.05
Nodes (63): asRecord(), awcs, currentFreezeState(), currentMonth, ensureIncentives(), handlePhase4Mock(), immunizationRecords, incentives (+55 more)

### Community 36 - "bhashini_client.py"
Cohesion: 0.32
Nodes (7): run_voice_triage(), _normalize_spoken_numbers(), parse_clinical_voice(), _parse_int_token(), VoiceTriageRequest, VoiceTriageResponse, voice_triage()

### Community 37 - "log_audit_event"
Cohesion: 0.07
Nodes (47): CaseDischargeService, _validate_measurement(), _validate_structured_proof(), spawn_post_discharge_tasks_for_case(), _validate_discharge_weight_plausibility(), validate_ownership_invariants(), validate_transition(), fetch_scoped_case() (+39 more)

### Community 38 - "demo/router.py"
Cohesion: 0.16
Nodes (16): demo_status(), reset_demo(), switch_role(), time_warp(), DemoResetResponse, DemoSwitchRoleRequest, DemoSwitchRoleResponse, DemoTimeWarpRequest (+8 more)

### Community 39 - "PoshanApiClient"
Cohesion: 0.08
Nodes (10): 5.1 Transport, Auth Lifecycle & HTTP Client Fixes (`frontend/src/api/client.ts`), clearPersistedAuthState(), deviceIdFor(), isDemoFrontendEnv(), PoshanApiClient, failed(), shiftSampleDates(), shift() (+2 more)

### Community 40 - "getMockFixture"
Cohesion: 0.08
Nodes (36): ackMockGiven(), buildPostDischargeTimeline(), changeMockCase(), defaultConsentsMap(), getLiveMockCases(), getMockFixture(), givenToHandover(), grantMockConsent() (+28 more)

### Community 41 - "portalState.ts"
Cohesion: 0.09
Nodes (32): addAwwNewCaseFlag(), addCommunityMuac(), AshaScheduledVisit, AwwNewCaseFlag, CommunityMuacRecord, completeAshaVisit(), ComplicationKey, CounterReferralNote (+24 more)

### Community 42 - "parser.py"
Cohesion: 0.17
Nodes (11): _extract_awc_id(), _extract_codes(), _extract_patient_name(), _extract_source_ref(), _get_bucket(), _match_subject_key(), _parse_date(), _weight_to_kg() (+3 more)

### Community 43 - "analytics/router.py"
Cohesion: 0.29
Nodes (9): accountability_kpis(), analytics_status(), centre_scorecards(), district_summary(), nfhs_benchmarks(), random_audit_sample(), supply_forecast(), supply_forecast_suppressed() (+1 more)

### Community 44 - "test_ml_ranker.py"
Cohesion: 0.09
Nodes (30): sync_tier2_ml_mode_from_db(), ChildMlFeatures, map_shap_drivers_to_actions(), ProtocolActionItem, batch_score_beneficiaries(), evaluation_metrics(), ml_status(), MlToggleModeRequest (+22 more)

### Community 45 - ".login"
Cohesion: 0.14
Nodes (13): send_otp_sms(), me(), update_me(), verify_mobile_update(), PrincipalWithPrefs, derive_offline_verifier(), generate_refresh_token(), hash_refresh_token() (+5 more)

### Community 46 - "consent/router.py"
Cohesion: 0.25
Nodes (12): consent_status(), get_consent_history(), initiate_otp(), offline_witness(), renew_consent(), revoke_consent(), verify_otp(), ConsentHistoryResponse (+4 more)

### Community 47 - "test_notification_pii_firewall_and_multilingual_dispatch"
Cohesion: 0.33
Nodes (5): supported_languages(), voice_status(), _run_sync_no_await(), test_notification_pii_firewall_and_multilingual_dispatch(), test_voice_triage_marathi_and_hindi_offline_fallback()

### Community 48 - ".initiate_otp"
Cohesion: 0.36
Nodes (3): _assert_beneficiary_household_access(), ConsentService, _to_grant_response()

### Community 49 - "cases/router.py"
Cohesion: 0.08
Nodes (25): acknowledge_case(), acknowledge_escalation(), cases_status(), cdpo_status(), close_case(), cmam_exit_case(), discharge_case(), get_case_by_referral_code() (+17 more)

### Community 50 - "beneficiary/service.py"
Cohesion: 0.14
Nodes (33): add_nominee(), beneficiary_login(), beneficiary_register_account(), beneficiary_register_initiate_otp(), initiate_family_registration_otp(), initiate_kyc_otp(), initiate_mobile_change(), ActiveOtpItem (+25 more)

### Community 51 - "package.json"
Cohesion: 0.10
Nodes (27): devDependencies, autoprefixer@^10.7.1, postcss@^8.5.34, tailwindcss@^3.4.17, @types/qrcode@^1.5.5, @types/react@^18.3.12, @types/react-dom@^18.3.1, typescript@^5.6.3 (+19 more)

### Community 52 - "BaseModel"
Cohesion: 0.23
Nodes (9): erase_beneficiary_dpdp(), list_beneficiaries(), BeneficiaryDetailNamedResponse, BeneficiaryDetailPseudonymisedResponse, BeneficiaryListResponse, BeneficiaryPhcConsentedResponse, DpdpErasureRequestPayload, DpdpErasureResponse (+1 more)

### Community 53 - "DashboardPage.tsx"
Cohesion: 0.07
Nodes (38): listDueImmunizations(), AshaVisitApiItem, CaseListResponse, CaseWorklistItem, HandoverKpiResponse, HandoverListResponse, MeasurementListResponse, PostDischargeTimelineResponse (+30 more)

### Community 54 - "sqlalchemy"
Cohesion: 0.08
Nodes (15): upgrade(), upgrade(), upgrade(), upgrade(), upgrade(), upgrade(), upgrade(), build_maternal_timeline() (+7 more)

### Community 55 - "IdentityMintRequest"
Cohesion: 0.17
Nodes (8): BeneficiaryIdsBindRequest, IdentityMintRequest, 1.1 Local Development Server, 1.2 Authentication Modes, 1.3 Role-Based Payload Differences & HTTP Error Cheat Sheet, 1. Quickstart, Base URL & Authentication Rules, Role-Based Data Shaping Rules (`view` Discriminator Unions), Structured Error Format & HTTP Error Codes Cheat Sheet

### Community 57 - "convergence.py"
Cohesion: 0.17
Nodes (17): AwcVisitRecord, _build_gadchiroli_convergence_inputs(), _build_ml_features_for_event(), _classify_high_risk_gap(), CrossPortalConvergenceResponse, CrossPortalDropoffAlert, CrossPortalReconcileRequest, detect_cross_portal_dropoffs() (+9 more)

### Community 58 - "handovers/router.py"
Cohesion: 0.08
Nodes (41): enforce_rate_limit(), ChildQrCard, QrService, ack_status(), asha_cosign_handover(), confirm_handover_otp(), get_handover_kpi(), get_public_ack_prompt() (+33 more)

### Community 61 - "identity/router.py"
Cohesion: 0.11
Nodes (22): CategoryChangeItem, list_category_changes(), list_tenure_records(), migrate_beneficiary(), MigrateBeneficiaryRequest, MigrateBeneficiaryResponse, MoveToLactatingRequest, MoveToLactatingResponse (+14 more)

### Community 62 - "3.8 Case Management & Strict FSM (`/api/v1/cases`)"
Cohesion: 0.18
Nodes (11): 3.8 Case Management & Strict FSM (`/api/v1/cases`), `GET /api/v1/cases`, `GET /api/v1/cases/{case_id}`, `GET /api/v1/cases/{case_id}/post-discharge-timeline`, `GET /api/v1/cases/{case_id}/referral-qr`, `POST /api/v1/cases/{case_id}/acknowledge`, `POST /api/v1/cases/{case_id}/close`, `POST /api/v1/cases/{case_id}/discharge` (+3 more)

### Community 63 - "maternal_lifecycle_exit"
Cohesion: 0.27
Nodes (6): AppetiteTestResponse, get_beneficiary_do_now_checklist_endpoint(), get_case_do_now_checklist_endpoint(), get_maternal_timeline(), maternal_lifecycle_exit(), MaternalExitRequest

### Community 64 - "test_clinical_engine.py"
Cohesion: 0.07
Nodes (38): ClinicalMeasurementRequest, evaluate_clinical_measurement(), evaluate_longitudinal_trends(), LongitudinalTrendResult, PostDischargeContext, PriorClinicalVisit, build_hbnc_schedule(), evaluate_maternal_anc() (+30 more)

### Community 65 - "flush_digest_notifications"
Cohesion: 0.15
Nodes (9): dispatch_safe_notification(), flush_digest_notifications(), FlushDigestRequest, notification_delivery_webhook(), NotificationWebhookPayload, 3.21 Notification Firewall, Digest Queue & Templates (`/api/v1/webhooks`, `/api/v1/notifications`), `GET /api/v1/webhooks/templates`, `POST /api/v1/notifications/flush-digest` (+1 more)

### Community 66 - "GrowthTrajectoryCard.tsx"
Cohesion: 0.24
Nodes (14): MeasurementHistoryItem, computeVelocity(), formatShortDate(), GrowthTrajectoryCard(), renderMainChart(), renderWhzMiniStrip(), GrowthTrajectoryCardProps, MetricView (+6 more)

### Community 69 - "3.19 Tier 2 LightGBM + SHAP Priority Ranker (`/api/v1/ml`)"
Cohesion: 0.22
Nodes (9): 3.19 Tier 2 LightGBM + SHAP Priority Ranker (`/api/v1/ml`), `GET /api/v1/ml/evaluation-metrics`, `GET /api/v1/ml/model-info`, `POST /api/v1/ml/batch-score`, `POST /api/v1/ml/score`, `POST /api/v1/ml/toggle-mode`, MlEvaluationMetricsResponse, MlModelInfo (+1 more)

### Community 70 - "IdentityService"
Cohesion: 0.08
Nodes (16): get_awc_hierarchy(), get_lgd_hierarchy_map(), LgdAwcEntry, validate_mint_lgd_hierarchy(), IdentityService, _validate_mint_scope(), BeneficiaryMintDTO, MintedBeneficiaryResult (+8 more)

### Community 71 - "create_access_token"
Cohesion: 0.29
Nodes (5): create_access_token(), decode_access_token(), _get_jwt_secret(), _dep(), resolve_principal_from_headers()

### Community 72 - "PoshanSetu — Complete Frontend API Contract & Integration Audit"
Cohesion: 0.40
Nodes (4): 2. Portal-to-Endpoint Quick Index, 5.2 Exact Mock Routing & Complete Fixtures (`frontend/src/api/mocks/index.ts`), 5. Frontend Contract Drift Audit — Zero Unresolved Drift (`frontend/src/api/` vs Live Backend), PoshanSetu — Complete Frontend API Contract & Integration Audit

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
Cohesion: 0.20
Nodes (15): ATTRIBUTES, column(), fixAttributes(), fixText(), original, originalAttr, SKIP, startAutoTranslate() (+7 more)

### Community 77 - "seed_phase4.py"
Cohesion: 0.33
Nodes (7): _seed_awc_directory(), _seed_immunizations(), _seed_incentives(), _seed_maternal_continuity(), seed_phase4(), _seed_security_incidents(), _seed_watch_actions()

### Community 78 - "export_discharge_bundle"
Cohesion: 0.39
Nodes (4): export_discharge_bundle(), export_referral_bundle(), fhir_status(), parse_rch_bundle_endpoint()

### Community 81 - "AncManagement.tsx"
Cohesion: 0.13
Nodes (26): AncInterventionResponse, PhcAncAlertItem, AncApiActionType, AncClearanceDraft, AncClearanceType, AncManagementList(), handleVitalsChange(), openStage1Editor() (+18 more)

### Community 82 - "FamilyDashboard.tsx"
Cohesion: 0.09
Nodes (42): useWords(), useLocalName(), DEVANAGARI, localName(), ActiveVerificationCodeCard(), FamilyDashboardPage(), FamilyQrPage(), FamilyServicePage() (+34 more)

### Community 83 - "run_nightly_quality_analytics"
Cohesion: 0.32
Nodes (3): compute_nightly_awc_quality_scores(), run_nightly_quality_analytics(), _run_with_db()

### Community 84 - "who_lms.py"
Cohesion: 0.09
Nodes (18): who_lms_bundle(), adjust_height_for_posture(), calculate_who_zscores(), compute_lms_zscore(), get_compressed_lms_bundle(), _interpolate_lenhei_lms(), _load_csv_rows(), _load_lms_tables() (+10 more)

### Community 85 - "3.12 Anti-Ghost Dual-Party Ration Handovers (`/api/v1/handovers`) — QR-First + Yes/No Fallback"
Cohesion: 0.29
Nodes (7): 3.12 Anti-Ghost Dual-Party Ration Handovers (`/api/v1/handovers`) — QR-First + Yes/No Fallback, `GET /api/v1/handovers`, `GET /api/v1/handovers/kpi`, `POST /api/v1/handovers/asha-cosign`, `POST /api/v1/handovers/{handover_id}/confirm-otp`, `POST /api/v1/handovers/initiate`, `POST /api/v1/handovers/offline-confirm`

### Community 86 - "useWords"
Cohesion: 0.18
Nodes (12): BottomNav(), useStitch(), MigrateIn(), handleMigrateIn(), callPhone(), LegacyIncentivesPage(), LegacyStaffPage(), resetPin() (+4 more)

### Community 87 - "log_audit_event"
Cohesion: 0.06
Nodes (27): get_active_phc_consent(), project_case_detail(), project_case_list_item(), _build_case_cursor_filter(), CasePseudonymisedResponse, active_consent_filters(), get_active_phc_consent_map(), decrypt_pii() (+19 more)

### Community 88 - "qr.py"
Cohesion: 0.34
Nodes (11): compute_qr_sig8(), _fail_verify(), _get_qr_secret(), is_yymm_expired(), sign_child_card_qr(), sign_thr_batch_qr(), _validate_token_part(), validate_yymm() (+3 more)

### Community 89 - "test_batch2_doctor_fixes.py"
Cohesion: 0.11
Nodes (13): ClinicalEvaluateApiRequest, evaluate_appetite_test(), evaluate_child_protocol_2023(), get_appetite_test_thresholds(), normalize_oedema_grade(), Protocol2023Assessment, _cleanup(), _dispose_db_pool_per_test() (+5 more)

### Community 90 - "ConsentGrantResponse"
Cohesion: 0.38
Nodes (7): ConsentGrantResponse, 3.6 DPDP Act 2023 Granular Consent (`/api/v1/consent`), `GET /api/v1/consent/{pseudonym_id}`, `POST /api/v1/consent/{consent_id}/revoke`, `POST /api/v1/consent/initiate-otp`, `POST /api/v1/consent/offline-witness`, `POST /api/v1/consent/verify`

### Community 91 - "ledger.py"
Cohesion: 0.10
Nodes (16): HandoverAckService, allowed_verification_paths_for(), _assert_child_qr_active(), assert_pending_handover(), decode_qr_metadata(), _derive_ack_fields(), encode_no_qr_marker(), HandoverLedgerService (+8 more)

### Community 92 - "_resolve_checklist_context"
Cohesion: 0.24
Nodes (9): _add_unique(), _assert_scope(), build_do_now_checklist(), DoNowChecklistItem, DoNowChecklistResponse, get_beneficiary_do_now_checklist(), get_case_do_now_checklist(), _resolve_checklist_context() (+1 more)

### Community 93 - "3.22 District Analytics & Supply Forecast (`/api/v1/analytics`)"
Cohesion: 0.20
Nodes (10): 3.22 District Analytics & Supply Forecast (`/api/v1/analytics`), `GET /api/v1/analytics/cross-portal-dropoffs`, `GET /api/v1/analytics/district-summary`, `GET /api/v1/analytics/nfhs-benchmarks`, `GET /api/v1/analytics/random-audit-sample`, `GET /api/v1/analytics/supply-forecast`, `GET /api/v1/analytics/supply-forecast/suppressed`, `POST /api/v1/analytics/cross-portal-dropoffs/reconcile` (+2 more)

### Community 94 - "_predict_probs_and_shap"
Cohesion: 0.43
Nodes (4): _extract_positive_shap_matrix(), _extract_positive_shap_vector(), _get_explainers(), _predict_probs_and_shap()

### Community 95 - "useHold"
Cohesion: 0.31
Nodes (9): installGlobalButtonHaptics(), vibrateConfirm(), vibrateHoldStep(), vibrateTap(), useHold(), keyDown(), keyUp(), start() (+1 more)

### Community 96 - "run_flush_notification_digests"
Cohesion: 0.38
Nodes (3): flush_notification_digests(), run_flush_notification_digests(), _run_with_db()

### Community 97 - "ChildPages.tsx"
Cohesion: 0.05
Nodes (55): getBeneficiaryImmunizations(), getMaternalTimeline(), seedImmunizationSchedule(), upsertImmunizationRecord(), BeneficiaryDetailNamedResponse, HandoverStatus, NoQrReason, QrChildCardSignResponse (+47 more)

### Community 98 - "get_counter_status"
Cohesion: 0.40
Nodes (3): assert_not_locked_out(), get_counter_status(), _local_get_count()

### Community 99 - "clock.py"
Cohesion: 0.05
Nodes (36): hash_phone_identifier(), is_staging_master_otp_match(), BlockTriageState, ShadowAlertLog, apply_express_lane_routing(), _cap_key(), check_or_trigger_batch_triage(), get_mo_daily_cap_limit() (+28 more)

### Community 101 - "mock_sms_outbox_list"
Cohesion: 0.40
Nodes (3): list_notification_templates(), mock_sms_outbox_list(), webhooks_status()

### Community 104 - "scripts"
Cohesion: 0.40
Nodes (5): scripts, build, dev, test, typecheck

### Community 116 - "set_system_rls_context"
Cohesion: 0.08
Nodes (39): reset_local_rate_limits(), reset_rate_limits(), _jurisdiction_filter(), Role, _cleanup_users_and_data(), _seed_user(), _set_valid_prod_env(), test_c1_dev_b_and_status_endpoints_require_jwt_and_rbac() (+31 more)

### Community 124 - "QualityStatus"
Cohesion: 0.05
Nodes (37): compute_district_summary(), BivAssessment, check_biv(), AwcQualityScoreResult, compute_awc_quality_scores(), _get_attr(), evaluate_measurement_quality(), QualityEvaluationResult (+29 more)

### Community 125 - "governance/router.py"
Cohesion: 0.07
Nodes (27): verify_audit_chain(), AuditLog, SecurityIncident, SystemRuntimeConfig, build_ndgfp_export(), audit_status(), audit_verify(), create_incident() (+19 more)

## Knowledge Gaps
- **38 thin communities (<3 nodes) omitted from report** — run `graphify query` to explore isolated nodes.

## Suggested Questions
_Questions this graph is uniquely positioned to answer:_

- **Why does `PoshanSetu — Complete Frontend API Contract & Integration Audit` connect `PoshanSetu — Complete Frontend API Contract & Integration Audit` to `3. Complete Endpoint Reference (All 102 Paths / 103 Operations)`, `QualityStatus`, `IdentityMintRequest`?**
  _High betweenness centrality (0.306) - this node is a cross-community bridge._
- **Are the 94 inferred relationships involving `Role` (e.g. with `query_live_cross_portal_dropoffs()` and `PrincipalWithPrefs`) actually correct?**
  _`Role` has 94 INFERRED edges - model-reasoned connections that need verification._
- **Should `client.ts` be split into smaller, more focused modules?**
  _Cohesion score 0.09102564102564102 - nodes in this community are weakly interconnected._
- **Why does `3. Complete Endpoint Reference (All 102 Paths / 103 Operations)` connect `3. Complete Endpoint Reference (All 102 Paths / 103 Operations)` to `test_clinical_engine.py`, `flush_digest_notifications`, `identity/schemas.py`, `3.19 Tier 2 LightGBM + SHAP Priority Ranker (`/api/v1/ml`)`, `demo/router.py`, `ConsentGrantResponse`, `auth/service.py`, `PoshanSetu — Complete Frontend API Contract & Integration Audit`, `3.12 Anti-Ghost Dual-Party Ration Handovers (`/api/v1/handovers`) — QR-First + Yes/No Fallback`, `handovers/router.py`, `pipeline.py`, `3.22 District Analytics & Supply Forecast (`/api/v1/analytics`)`, `3.8 Case Management & Strict FSM (`/api/v1/cases`)`?**
  _High betweenness centrality (0.278) - this node is a cross-community bridge._
- **Are the 3 inferred relationships involving `apply_rls_context()` (e.g. with `auth_stub.py` and ``GET /api/v1/cases``) actually correct?**
  _`apply_rls_context()` has 3 INFERRED edges - model-reasoned connections that need verification._
- **Should `apply_rls_context` be split into smaller, more focused modules?**
  _Cohesion score 0.10327868852459017 - nodes in this community are weakly interconnected._
- **Why does `get_now()` connect `get_now` to `apply_rls_context`, `enums.py`, `asha/router.py`, `oversight/router.py`, `auth/service.py`, `3. Complete Endpoint Reference (All 102 Paths / 103 Operations)`, `seed_gadchiroli.py`, `get_now`, `AsyncSession`, `analytics/live_queries.py`, `.resend_otp`, `set_system_rls_context`, `test_handovers.py`, `upsert_record`, `identity/schemas.py`, `pipeline.py`, `stock/service.py`, `trainer.py`, `log_audit_event`, `demo/router.py`, `test_ml_ranker.py`, `.login`, `consent/router.py`, `.initiate_otp`, `beneficiary/service.py`, `BaseModel`, `sqlalchemy`, `IdentityMintRequest`, `convergence.py`, `handovers/router.py`, `.resolve_review`, `identity/router.py`, `maternal_lifecycle_exit`, `test_clinical_engine.py`, `flush_digest_notifications`, `IdentityService`, `create_access_token`, `upload_media`, `run_nightly_quality_analytics`, `log_audit_event`, `qr.py`, `test_batch2_doctor_fixes.py`, `ledger.py`, `_resolve_checklist_context`, `clock.py`, `_get_ulca_pipeline_config`, `._validate_witness_evidence`, `set_system_rls_context`, `QualityStatus`, `governance/router.py`?**
  _High betweenness centrality (0.135) - this node is a cross-community bridge._