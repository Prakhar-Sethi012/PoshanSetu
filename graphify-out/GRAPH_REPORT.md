# Graph Report - PoshanSetu  (2026-12-07)

## Corpus Check
- 341 files · ~346,433 words
- Verdict: corpus is large enough that graph structure adds value.
- Unclassified: 26 file(s) not represented in the graph (top: (none) 11, .csv 11, .example 1)

## Summary
- 3981 nodes · 17448 edges · 141 communities (103 shown, 38 thin omitted)
- Extraction: 90% EXTRACTED · 10% INFERRED · 0% AMBIGUOUS · INFERRED: 1729 edges (avg confidence: 0.94)
- Token cost: 0 input · 0 output

## Graph Freshness
- Built from commit: `d3c5d81e`
- Run `git rev-parse HEAD` and compare to check if the graph is stale.
- Run `graphify update .` after code changes (no API cost).

## Community Hubs (Navigation)
- App.tsx
- ChildPages.tsx
- set_system_rls_context
- test_dev_b_spec_audit.py
- sqlalchemy
- types.ts
- RationPages.tsx
- beneficiary/service.py
- post
- enums.py
- mocks/index.ts
- ExtraPages.tsx
- BeneficiaryListPage.tsx
- aww/service.py
- get_now
- seed_gadchiroli.py
- EvaluatedMeasurementDTO
- test_quality_guardian.py
- MorePages.tsx
- get_settings
- pipeline.py
- phase3Client.ts
- oversight/service.py
- ConsentGrant
- apply_rls_context
- parsers.py
- test_ml_ranker.py
- analytics/router.py
- who_lms.py
- test_phase1_parity.py
- SupervisorPages.tsx
- stock/service.py
- CentreReportPages.tsx
- AshaVisit
- readNumber
- phase4Client.ts
- convergence.py
- Principal
- demo/service.py
- PoshanApiClient
- getMockFixture
- portalState.ts
- parser.py
- handovers/router.py
- CdpoMorePages.tsx
- cases/service.py
- identity/router.py
- bhashini_client.py
- cases/tasks.py
- cases/router.py
- 3. Complete Endpoint Reference (All 102 Paths / 103 Operations)
- package.json
- FamilyDashboard.tsx
- ledger.py
- upload_poshan_csv
- 5.3 Strict TypeScript Model Sync (`frontend/src/api/types.ts`)
- phase4Mocks.ts
- create_app
- HandoverService
- splink_router.py
- GuideArt.tsx
- CaseDischargeService
- CaseCloseRequest
- identity/schemas.py
- familyStore.ts
- cases/schemas.py
- ml_ranker/router.py
- handovers/service.py
- upsert_record
- upload_media
- record_maternal_visit
- consent/router.py
- useWords
- compilerOptions
- flush_digest_notifications
- dependencies
- autoTranslate.ts
- seed_phase3
- trainer.py
- i18n/index.ts
- qr.py
- test_security_remediation_c1_c7.py
- FamilyRegisterPage
- AsyncSession
- HandoverEventResponse
- .asha_cosign
- ConsentService
- suppress_table_rows
- IdentityMintRequest
- run_splink_linkage
- re
- .update_beneficiary
- seed_phase4.py
- 3.22 District Analytics & Supply Forecast (`/api/v1/analytics`)
- qs
- useHold
- create_access_token
- ImmunizationPanel
- test_section5_cursor_pagination_role_views_splits_and_pinned_deps
- asyncio
- 3.6 DPDP Act 2023 Granular Consent (`/api/v1/consent`)
- AuditLog
- IngestionBatch
- AwcQualityScore
- scripts
- mock_sms_outbox_list
- 3.17 Anthropometric Quality Guardian (`/api/v1/quality`)
- handlePhase3Mock
- StockFlow
- MlRiskScore
- NotificationLog
- dispose_db_pool_between_tests
- _dispose_db_pool
- _dispose_db_pool
- _dispose_db_pool
- createSecurityIncident
- recordMaternalExit
- updateSecurityIncident
- README.md

## God Nodes (most connected - your core abstractions)
1. `Principal` - 269 edges
2. `get_now()` - 227 edges
3. `Role` - 203 edges
4. `set_system_rls_context()` - 188 edges
5. `log_audit_event()` - 164 edges
6. `apply_rls_context()` - 140 edges
7. `Icon()` - 131 edges
8. `Header()` - 115 edges
9. `LanguageSelect()` - 115 edges
10. `Beneficiary` - 113 edges

## Surprising Connections (you probably didn't know these)
- ``POST /api/v1/analytics/cross-portal-dropoffs/reconcile`` --references--> `CrossPortalReconcileRequest`  [INFERRED]
  docs/FRONTEND_API_CONTRACT.md → backend/app/analytics/convergence.py
- ``POST /api/v1/cases/{case_id}/transition`` --references--> `CaseTransitionRequest`  [INFERRED]
  docs/FRONTEND_API_CONTRACT.md → backend/app/cases/schemas.py
- ``POST /api/v1/cases/{case_id}/acknowledge`` --references--> `CaseAcknowledgeRequest`  [INFERRED]
  docs/FRONTEND_API_CONTRACT.md → backend/app/cases/schemas.py
- ``POST /api/v1/cases/{case_id}/verify-arrival`` --references--> `CaseVerifyArrivalRequest`  [INFERRED]
  docs/FRONTEND_API_CONTRACT.md → backend/app/cases/schemas.py
- ``POST /api/v1/consent/initiate-otp`` --references--> `InitiateOtpRequest`  [INFERRED]
  docs/FRONTEND_API_CONTRACT.md → backend/app/consent/schemas.py

## Import Cycles
- None detected.

## Communities (141 total, 38 thin omitted)

### Community 0 - "App.tsx"
Cohesion: 0.07
Nodes (136): App(), ArrivalRoute(), CaseRoute(), EVERYONE, FRONTLINE, HomePage(), InboxRoute(), Loading() (+128 more)

### Community 1 - "ChildPages.tsx"
Cohesion: 0.05
Nodes (127): API_MODE, apiClient, ApiClientConfig, ApiErrorOptions, ApiMode, DEFAULT_CONFIG, InternalRequestOptions, KnownHttpErrorStatus (+119 more)

### Community 2 - "set_system_rls_context"
Cohesion: 0.06
Nodes (60): AuthSession, SyncProcessedEvent, User, hash_mpin(), build_maternal_timeline(), get_maternal_risk_carry_forward(), QrBatch, move_to_lactating() (+52 more)

### Community 3 - "test_dev_b_spec_audit.py"
Cohesion: 0.04
Nodes (41): compute_district_summary(), compute_supply_forecast(), apply_express_lane_routing(), is_shadow_mode_active(), handover_anticollusion_check(), _has_rapid_offline_burst(), _resolve_supervisor_for_aww(), run_handover_anticollusion_check() (+33 more)

### Community 4 - "sqlalchemy"
Cohesion: 0.07
Nodes (20): upgrade(), upgrade(), upgrade(), upgrade(), upgrade(), upgrade(), MaternalAncVisit, MaternalExitRequest (+12 more)

### Community 5 - "types.ts"
Cohesion: 0.02
Nodes (95): `POST /api/v1/webhooks/notifications`, AcknowledgementAssuranceLevel, AncInterventionHistoryItem, AncInterventionResponse, AntiCollusionIndicator, AntiCollusionIndicatorCode, AppetiteTestResponse, AuditVerifyResult (+87 more)

### Community 6 - "RationPages.tsx"
Cohesion: 0.03
Nodes (74): ApiError, ConsentGrantsPayload, HandoverListResponse, HandoverStatus, InitiateOtpResponse, QrChildCardSignResponse, useSettings(), loadVoices() (+66 more)

### Community 7 - "beneficiary/service.py"
Cohesion: 0.09
Nodes (57): hash_auth_otp(), verify_auth_otp_hash(), add_nominee(), beneficiary_dpdp_erase(), beneficiary_login(), beneficiary_register_account(), beneficiary_register_initiate_otp(), create_grievance() (+49 more)

### Community 8 - "post"
Cohesion: 0.08
Nodes (57): auth_status(), forgot_mpin_initiate(), initiate_mobile_update(), login(), logout(), me(), process_sync_outbox(), refresh() (+49 more)

### Community 9 - "enums.py"
Cohesion: 0.09
Nodes (50): _ensure_urgent_phc_case(), CaseIntakeService, _is_express_lane_eligible(), _resolve_org_scope(), _resolve_role_owner(), BlockTriageState, CaseEvent, CaseRecord (+42 more)

### Community 10 - "mocks/index.ts"
Cohesion: 0.03
Nodes (81): ASSURANCE, buildSectorSample(), CHILD_NAMES, ConsentChoices, day(), iso(), MOCK_APPETITE_TEST, MOCK_AUDIT_VERIFY (+73 more)

### Community 11 - "ExtraPages.tsx"
Cohesion: 0.05
Nodes (67): AuthProvider(), fetchDemoSession(), DEFAULTS, Settings, SettingsContext, SettingsProvider(), SettingsValue, readJson() (+59 more)

### Community 12 - "BeneficiaryListPage.tsx"
Cohesion: 0.06
Nodes (61): errorKey(), submit(), run(), submit(), PERSONA_LABELS, PERSONA_ROLE, isMpin(), isPhone() (+53 more)

### Community 13 - "aww/service.py"
Cohesion: 0.10
Nodes (38): AdolescentAssessment, AwcDailyStatus, AwcDailyTrack, HomeVisit, approve_registration_request(), create_home_visit(), get_centre_status(), get_daily_track() (+30 more)

### Community 14 - "get_now"
Cohesion: 0.07
Nodes (38): AwcDirectory, compute_incentives(), create_awc(), create_staff(), create_watch_action(), _month_range(), reset_staff_mpin(), update_awc() (+30 more)

### Community 15 - "seed_gadchiroli.py"
Cohesion: 0.06
Nodes (36): get_awc_hierarchy(), get_lgd_hierarchy_map(), LgdAwcEntry, validate_mint_lgd_hierarchy(), IdentityService, _validate_mint_scope(), _interpolate_lenhei_lms(), BivRootCause (+28 more)

### Community 16 - "EvaluatedMeasurementDTO"
Cohesion: 0.08
Nodes (36): ClinicalEvaluateApiRequest, ClinicalMeasurementRequest, evaluate_clinical_measurement(), evaluate_longitudinal_trends(), LongitudinalTrendResult, PostDischargeContext, PriorClinicalVisit, build_hbnc_schedule() (+28 more)

### Community 17 - "test_quality_guardian.py"
Cohesion: 0.07
Nodes (26): AwcQualityScoreResult, compute_awc_quality_scores(), _get_attr(), evaluate_measurement_quality(), QualityEvaluationResult, query_live_awc_quality_scores(), check_longitudinal(), LongitudinalAssessment (+18 more)

### Community 18 - "MorePages.tsx"
Cohesion: 0.06
Nodes (56): HELP_STEPS, helpTopic(), previousPath(), rememberPath(), visited, countAllPendingOutboxItems(), enqueue(), finish() (+48 more)

### Community 19 - "get_settings"
Cohesion: 0.09
Nodes (20): AuthOtpStore, _cap_key(), get_mo_daily_cap_limit(), get_mo_urgent_cap_count(), increment_mo_urgent_cap(), hash_consent_otp(), OtpStore, verify_consent_otp_hash() (+12 more)

### Community 20 - "pipeline.py"
Cohesion: 0.10
Nodes (28): compute_row_sha256(), InMemoryFingerprintRegistry, _normalize_value(), _child_canonical_fields(), _fhir_immunization_vaccine_code(), ingest_poshan_file(), ingest_rch_csv(), ingest_rch_fhir_bundle() (+20 more)

### Community 21 - "phase3Client.ts"
Cohesion: 0.07
Nodes (51): mockCentreStatus, mockDailyChildren, mockFraudAlerts, mockGrievances, mockHomeVisits, mockNominees, mockRegRequests, mockSmsPrefs (+43 more)

### Community 22 - "oversight/service.py"
Cohesion: 0.12
Nodes (28): _load_awc_hierarchy_map(), SupervisionVisit, WorkerTask, create_centre_visit(), create_worker_task(), list_centre_visits(), list_centre_workers(), list_fraud_alerts() (+20 more)

### Community 23 - "ConsentGrant"
Cohesion: 0.08
Nodes (24): active_consent_filters(), get_active_phc_consent_map(), has_active_phc_consent(), build_discharge_bundle(), _build_loinc_observation(), _build_patient_resource(), build_referral_bundle(), _build_zscore_components() (+16 more)

### Community 24 - "apply_rls_context"
Cohesion: 0.11
Nodes (33): CdpoWatchAction, IncentiveApproval, _action_response(), _approval_response(), _awc_response(), get_awcs(), get_block_summary(), get_incentives() (+25 more)

### Community 25 - "parsers.py"
Cohesion: 0.10
Nodes (25): _build_splink_settings(), _awc_lookup(), _normalize_row_dict(), _parse_bool(), _parse_date(), _parse_migration_and_school(), _parse_optional_bool(), _parse_optional_date() (+17 more)

### Community 26 - "test_ml_ranker.py"
Cohesion: 0.11
Nodes (26): ChildMlFeatures, map_shap_drivers_to_actions(), ProtocolActionItem, batch_score_beneficiaries(), score_beneficiary(), _build_ranked_results(), enrich_evaluated_dto_with_ml(), _extract_positive_shap_matrix() (+18 more)

### Community 27 - "analytics/router.py"
Cohesion: 0.12
Nodes (22): DistrictSummaryKPI, _child_min_dob(), _parse_flags(), _prepare_scope(), query_accountability_kpis(), query_centre_scorecards(), query_live_district_summary(), query_live_supply_forecast() (+14 more)

### Community 28 - "who_lms.py"
Cohesion: 0.08
Nodes (25): BivAssessment, check_biv(), quality_status(), adjust_height_for_posture(), calculate_who_zscores(), compute_lms_zscore(), get_compressed_lms_bundle(), _load_csv_rows() (+17 more)

### Community 29 - "test_phase1_parity.py"
Cohesion: 0.10
Nodes (24): reset_rate_limits(), DpdpErasureRequest, _cleanup_phase1(), _create_test_user(), _dispose_db_pool_per_test(), test_cors_device_id_demo_aliases_and_auth_recovery_profile(), test_handover_same_device_collusion_and_qr_card_versioning(), test_identity_crud_dpdp_expiry_renewal_erasure_referral_inbox_and_ml_config() (+16 more)

### Community 30 - "SupervisorPages.tsx"
Cohesion: 0.09
Nodes (24): HandoverKpiResponse, IconName, HoldButtonProps, CATEGORIES, CENTRES, FAMILY_TABS, SpeechLike, MEMBER_ART (+16 more)

### Community 31 - "stock/service.py"
Cohesion: 0.19
Nodes (22): StockItemType, StockLedgerEntry, StockOrder, create_stock_order(), get_stock_summary(), receive_stock_order(), record_stock_count(), record_stock_intake() (+14 more)

### Community 32 - "CentreReportPages.tsx"
Cohesion: 0.11
Nodes (32): MeasurementHistoryItem, QualityScoreRow, GrowthTable(), useDateText(), ChildGrowth, GrowthChildPage(), GrowthStatus, growthStatus() (+24 more)

### Community 33 - "AshaVisit"
Cohesion: 0.12
Nodes (26): AshaVisit, CommunityMuacScreening, FrontlineFlag, VhsndMobilization, acknowledge_frontline_flag(), asha_status(), AshaVisitCompleteRequest, AshaVisitCreateRequest (+18 more)

### Community 34 - "readNumber"
Cohesion: 0.08
Nodes (35): saveDoctorTriage(), newEventId(), readNumber(), submitFlag(), persist(), sendToCentre(), save(), check() (+27 more)

### Community 35 - "phase4Client.ts"
Cohesion: 0.10
Nodes (33): getMaternalTimeline(), QueryValue, AccountabilityKpisResponse, AwcCreateInput, BeneficiaryImmunizationsResponse, CdpoBlockSummary, CdpoStaffCreateInput, CdpoStaffItem (+25 more)

### Community 36 - "convergence.py"
Cohesion: 0.14
Nodes (19): AwcVisitRecord, _build_gadchiroli_convergence_inputs(), _build_ml_features_for_event(), _classify_high_risk_gap(), CrossPortalConvergenceResponse, CrossPortalDropoffAlert, CrossPortalReconcileRequest, detect_cross_portal_dropoffs() (+11 more)

### Community 37 - "Principal"
Cohesion: 0.16
Nodes (6): _build_case_cursor_filter(), CaseQueryService, PhcInboxItem, PhcInboxResponse, CaseService, Principal

### Community 38 - "demo/service.py"
Cohesion: 0.13
Nodes (15): refresh_expiry_from_now(), reset_mo_caps_async(), demo_status(), reset_demo(), switch_role(), time_warp(), DemoResetResponse, DemoSwitchRoleRequest (+7 more)

### Community 39 - "PoshanApiClient"
Cohesion: 0.09
Nodes (10): 5.1 Transport, Auth Lifecycle & HTTP Client Fixes (`frontend/src/api/client.ts`), clearPersistedAuthState(), deviceIdFor(), isDemoFrontendEnv(), PoshanApiClient, failed(), shiftSampleDates(), shift() (+2 more)

### Community 40 - "getMockFixture"
Cohesion: 0.09
Nodes (33): ackMockGiven(), buildPostDischargeTimeline(), changeMockCase(), defaultConsentsMap(), getLiveMockCases(), getMockFixture(), givenToHandover(), grantMockConsent() (+25 more)

### Community 41 - "portalState.ts"
Cohesion: 0.09
Nodes (32): addAwwNewCaseFlag(), addCommunityMuac(), AshaScheduledVisit, AwwNewCaseFlag, CommunityMuacRecord, completeAshaVisit(), ComplicationKey, CounterReferralNote (+24 more)

### Community 42 - "parser.py"
Cohesion: 0.12
Nodes (16): _extract_awc_id(), _extract_codes(), _extract_patient_name(), _extract_source_ref(), FhirRchParser, _get_bucket(), _match_subject_key(), _parse_date() (+8 more)

### Community 43 - "handovers/router.py"
Cohesion: 0.14
Nodes (18): enforce_rate_limit(), HandoverLedgerService, ack_status(), get_handover_kpi(), get_public_ack_prompt(), handovers_status(), initiate_handover(), list_handovers() (+10 more)

### Community 44 - "CdpoMorePages.tsx"
Cohesion: 0.12
Nodes (31): createCdpoAwc(), createCdpoStaff(), createCdpoWatchAction(), decideCdpoIncentive(), getCdpoWatchList(), listCdpoAwcs(), listCdpoStaff(), listCdpoWatchActions() (+23 more)

### Community 45 - "cases/service.py"
Cohesion: 0.16
Nodes (16): validate_ownership_invariants(), toggle_batch_triage(), toggle_shadow_mode(), verify_case_arrival(), BatchTriageToggleRequest, BlockTriageStateResponse, CaseAcknowledgeRequest, CaseTransitionRequest (+8 more)

### Community 46 - "identity/router.py"
Cohesion: 0.15
Nodes (20): CategoryChangeItem, list_category_changes(), list_tenure_records(), migrate_beneficiary(), MigrateBeneficiaryRequest, MigrateBeneficiaryResponse, MoveToLactatingRequest, MoveToLactatingResponse (+12 more)

### Community 47 - "bhashini_client.py"
Cohesion: 0.12
Nodes (13): _extract_ulca_endpoint(), _get_ulca_pipeline_config(), run_voice_triage(), _normalize_spoken_numbers(), parse_clinical_voice(), _parse_int_token(), VoiceTriageRequest, VoiceTriageResponse (+5 more)

### Community 48 - "cases/tasks.py"
Cohesion: 0.10
Nodes (15): build_nightly_worklists(), run_build_nightly_worklists(), run_spawn_post_discharge_tasks(), _run_with_db(), sla_watchdog(), spawn_post_discharge_tasks(), age_out_children_over_6y(), execute_job() (+7 more)

### Community 49 - "cases/router.py"
Cohesion: 0.17
Nodes (21): acknowledge_case(), cases_status(), cdpo_status(), close_case(), cmam_exit_case(), discharge_case(), get_case_by_referral_code(), get_case_detail() (+13 more)

### Community 50 - "3. Complete Endpoint Reference (All 102 Paths / 103 Operations)"
Cohesion: 0.07
Nodes (29): 3.13 Public Zero-PII 1-Tap Handover Acknowledgment (`/api/v1/ack`), 3.14 Audit Hash-Chain Verification (`/api/v1/audit`), 3.15 Governance & NDGFP Open Data Export (`/api/v1/governance`), 3.1 System Health (`/health`), 3.20 Bhashini Multilingual Voice Triage (`/api/v1/voice`), 3.23 Demo Harness & Mock SMS Viewer (`/api/v1/demo` — `ENV=demo` Only), 3.24 Module Readiness Probes (`22` `/*/status` Endpoints), 3.3 Offline Sync Outbox (`/api/v1/sync`) (+21 more)

### Community 51 - "package.json"
Cohesion: 0.10
Nodes (27): devDependencies, autoprefixer@^10.7.1, postcss@^8.5.34, tailwindcss@^3.4.17, @types/qrcode@^1.5.5, @types/react@^18.3.12, @types/react-dom@^18.3.1, typescript@^5.6.3 (+19 more)

### Community 52 - "FamilyDashboard.tsx"
Cohesion: 0.17
Nodes (22): useLocalName(), DEVANAGARI, localName(), FamilyHeader(), FamilyDashboardPage(), FamilyQrPage(), FamilyServicePage(), History() (+14 more)

### Community 53 - "ledger.py"
Cohesion: 0.18
Nodes (16): allowed_verification_paths_for(), _assert_child_qr_active(), assert_pending_handover(), decode_qr_metadata(), _derive_ack_fields(), is_demo_mock_sms(), _maybe_deduct_thr_stock(), sha256_hex() (+8 more)

### Community 54 - "upload_poshan_csv"
Cohesion: 0.10
Nodes (17): _batch_scope_predicate(), get_ingestion_batch_receipt(), ingest_register_bulk_endpoint(), ingest_status(), list_ingestion_batches(), measurements_status(), _receipt_from_batch_row(), upload_poshan_csv() (+9 more)

### Community 55 - "5.3 Strict TypeScript Model Sync (`frontend/src/api/types.ts`)"
Cohesion: 0.08
Nodes (24): 2. Portal-to-Endpoint Quick Index, 3.19 Tier 2 LightGBM + SHAP Priority Ranker (`/api/v1/ml`), 5.2 Exact Mock Routing & Complete Fixtures (`frontend/src/api/mocks/index.ts`), 5.3 Strict TypeScript Model Sync (`frontend/src/api/types.ts`), 5. Frontend Contract Drift Audit — Zero Unresolved Drift (`frontend/src/api/` vs Live Backend), `GET /api/v1/identity/beneficiaries/{pseudonym_id}`, `GET /api/v1/ml/evaluation-metrics`, `GET /api/v1/ml/model-info` (+16 more)

### Community 56 - "phase4Mocks.ts"
Cohesion: 0.10
Nodes (24): asRecord(), awcs, currentFreezeState(), currentMonth, ensureIncentives(), handlePhase4Mock(), immunizationRecords, incentives (+16 more)

### Community 57 - "create_app"
Cohesion: 0.11
Nodes (14): _cached_settings(), _is_weak_or_dev_secret(), require_demo_mode(), Settings, validate_runtime_security(), close_async_redis(), create_app(), http_exception_handler() (+6 more)

### Community 58 - "HandoverService"
Cohesion: 0.18
Nodes (7): HandoverAckService, HandoverOtpStore, submit_public_ack(), HandoverAckSubmitRequest, HandoverAckSubmitResponse, HandoverAckViewResponse, HandoverService

### Community 59 - "splink_router.py"
Cohesion: 0.19
Nodes (15): SplinkQueueResponse, SplinkResolveRequest, SplinkResolveResponse, SplinkRunRequest, SplinkRunResponse, _cascade_beneficiary_references(), SplinkService, get_splink_queue() (+7 more)

### Community 60 - "GuideArt.tsx"
Cohesion: 0.12
Nodes (13): At(), Calendar(), Cross(), delay(), Drops(), Growth(), Packet(), Pill() (+5 more)

### Community 61 - "CaseDischargeService"
Cohesion: 0.21
Nodes (10): CaseDischargeService, _validate_measurement(), _validate_structured_proof(), spawn_post_discharge_tasks_for_case(), validate_transition(), fetch_scoped_case(), get_active_phc_consent(), has_text() (+2 more)

### Community 62 - "CaseCloseRequest"
Cohesion: 0.10
Nodes (16): post_discharge_followup(), CaseCloseRequest, CaseDischargeRequest, PostDischargeFollowupRequest, PostDischargeFollowupResponse, 3.8 Case Management & Strict FSM (`/api/v1/cases`), `GET /api/v1/cases`, `GET /api/v1/cases/{case_id}` (+8 more)

### Community 63 - "identity/schemas.py"
Cohesion: 0.15
Nodes (14): list_beneficiaries(), BeneficiaryDetailNamedResponse, BeneficiaryDetailPseudonymisedResponse, BeneficiaryIdsBindRequest, BeneficiaryIdsBindResponse, BeneficiaryListResponse, BeneficiaryPhcConsentedResponse, BeneficiaryUpdateRequest (+6 more)

### Community 64 - "familyStore.ts"
Cohesion: 0.10
Nodes (21): FamilyHelpPage(), submitTicket(), addTicket(), ASHA_PHONE, DatedRow, FAMILY_MEMBERS, FamilyKyc, FamilyMember (+13 more)

### Community 65 - "cases/schemas.py"
Cohesion: 0.18
Nodes (14): project_case_list_item(), CaseCmamExitRequest, CaseEscortRequest, CaseNamedListItem, CaseNamedResponse, CasePhcConsentedListItem, CasePhcConsentedResponse, CasePseudonymisedListItem (+6 more)

### Community 66 - "ml_ranker/router.py"
Cohesion: 0.16
Nodes (9): persist_tier2_ml_mode(), sync_tier2_ml_mode_from_db(), evaluation_metrics(), ml_status(), MlToggleModeRequest, model_info(), toggle_ml_mode(), get_tier2_mode() (+1 more)

### Community 67 - "handovers/service.py"
Cohesion: 0.20
Nodes (12): QrService, sign_batch_qr_endpoint(), sign_child_card_qr_endpoint(), QrBatchSignRequest, QrBatchSignResponse, QrChildCardSignRequest, QrChildCardSignResponse, QrVerifyRequest (+4 more)

### Community 68 - "upsert_record"
Cohesion: 0.20
Nodes (15): ImmunizationRecord, get_beneficiary_immunizations(), get_due_immunizations(), get_schedule_defaults(), post_immunization_record(), post_seed_schedule(), _add_months(), beneficiary_records() (+7 more)

### Community 69 - "upload_media"
Cohesion: 0.14
Nodes (10): MediaObject, get_media_bytes(), get_media_metadata(), _load_authorized_media(), media_status(), MediaMetadataResponse, _parse_optional_dt(), _parse_optional_float() (+2 more)

### Community 70 - "record_maternal_visit"
Cohesion: 0.12
Nodes (11): AncIntervention, ClinicalEvaluation, AncInterventionRequest, AncInterventionResponse, AppetiteTestResponse, get_maternal_timeline(), log_anc_intervention(), MaternalVisitRequest (+3 more)

### Community 71 - "consent/router.py"
Cohesion: 0.24
Nodes (12): consent_status(), get_consent_history(), initiate_otp(), offline_witness(), renew_consent(), revoke_consent(), verify_otp(), ConsentHistoryResponse (+4 more)

### Community 72 - "useWords"
Cohesion: 0.18
Nodes (14): useStitch(), useWords(), PILL, CategoryChangesPage(), MigratedOut(), MigrateIn(), MigrationPage(), MoveToLactatingPage() (+6 more)

### Community 73 - "compilerOptions"
Cohesion: 0.11
Nodes (18): compilerOptions, allowImportingTsExtensions, isolatedModules, jsx, lib, module, moduleResolution, noEmit (+10 more)

### Community 74 - "flush_digest_notifications"
Cohesion: 0.15
Nodes (9): dispatch_safe_notification(), flush_digest_notifications(), FlushDigestRequest, notification_delivery_webhook(), NotificationWebhookPayload, 3.21 Notification Firewall, Digest Queue & Templates (`/api/v1/webhooks`, `/api/v1/notifications`), `GET /api/v1/webhooks/templates`, `POST /api/v1/notifications/flush-digest` (+1 more)

### Community 75 - "dependencies"
Cohesion: 0.12
Nodes (16): dependencies, html5-qrcode@^2.3.8, jspdf@^2.5.2, localforage@^1.10.0, qrcode@^1.5.4, react@^18.3.1, react-dom@^18.3.1, react-i18next@^15.4.0 (+8 more)

### Community 76 - "autoTranslate.ts"
Cohesion: 0.22
Nodes (14): ATTRIBUTES, column(), fixAttributes(), fixText(), original, originalAttr, SKIP, startAutoTranslate() (+6 more)

### Community 77 - "seed_phase3"
Cohesion: 0.23
Nodes (7): AuthorizedNominee, BeneficiaryAuthAccount, BeneficiaryKycFrs, FamilyRegistrationRequest, GrievanceTicket, HouseholdMember, seed_phase3()

### Community 78 - "trainer.py"
Cohesion: 0.28
Nodes (5): _compute_file_sha256(), load_or_train_tier2_bundle(), _sha256_sidecar_path(), _sigmoid(), train_and_save_tier2_models()

### Community 80 - "qr.py"
Cohesion: 0.34
Nodes (11): compute_qr_sig8(), _fail_verify(), _get_qr_secret(), is_yymm_expired(), sign_child_card_qr(), sign_thr_batch_qr(), _validate_token_part(), validate_yymm() (+3 more)

### Community 81 - "test_security_remediation_c1_c7.py"
Cohesion: 0.40
Nodes (9): _cleanup_users_and_data(), _seed_user(), _set_valid_prod_env(), test_c1_dev_b_and_status_endpoints_require_jwt_and_rbac(), test_c4_consent_and_handover_otp_lockout_salted_hmac_and_ack_rate_limit(), test_c4_login_rate_limit_constant_time_and_reset(), test_c5_qr_batch_ownership_and_resign_conflict(), test_c6_live_analytics_and_quality_rls_and_zero_pii_vault() (+1 more)

### Community 82 - "FamilyRegisterPage"
Cohesion: 0.15
Nodes (9): eddFromWeek(), FamilyNav(), FamilyRegisterPage(), FamilyVerifyPage(), isChild(), RegField(), SexChoice(), useFamilyKyc() (+1 more)

### Community 83 - "AsyncSession"
Cohesion: 0.39
Nodes (10): block_summary(), list_awcs(), list_incentives(), list_staff(), list_watch_actions(), _scope(), _scope_ctes(), sync_logs() (+2 more)

### Community 84 - "HandoverEventResponse"
Cohesion: 0.24
Nodes (10): confirm_handover_otp(), HandoverEventResponse, HandoverOtpConfirmRequest, 3.12 Anti-Ghost Dual-Party Ration Handovers (`/api/v1/handovers`) — QR-First + Yes/No Fallback, `GET /api/v1/handovers`, `GET /api/v1/handovers/kpi`, `POST /api/v1/handovers/asha-cosign`, `POST /api/v1/handovers/{handover_id}/confirm-otp` (+2 more)

### Community 85 - ".asha_cosign"
Cohesion: 0.24
Nodes (4): encode_no_qr_marker(), asha_cosign_handover(), HandoverAshaCosignRequest, _validate_child_qr_choice()

### Community 86 - "ConsentService"
Cohesion: 0.49
Nodes (4): ConsentGrantResponse, _assert_beneficiary_household_access(), ConsentService, _to_grant_response()

### Community 87 - "suppress_table_rows"
Cohesion: 0.27
Nodes (5): apply_geo_suppression(), suppress_1d_counts(), suppress_dict_counts(), suppress_table_rows(), test_small_cell_1d_and_2d_suppression_prevents_back_calculation()

### Community 88 - "IdentityMintRequest"
Cohesion: 0.18
Nodes (7): IdentityMintRequest, 1.1 Local Development Server, 1.2 Authentication Modes, 1.3 Role-Based Payload Differences & HTTP Error Cheat Sheet, 1. Quickstart, Base URL & Authentication Rules, Role-Based Data Shaping Rules (`view` Discriminator Unions), Structured Error Format & HTTP Error Codes Cheat Sheet

### Community 89 - "run_splink_linkage"
Cohesion: 0.29
Nodes (8): MotherChildLinkResultItem, _first_token(), link_mother_child_records(), _create_link(), _normalize_text(), run_splink_linkage(), _scope_filter_beneficiaries(), _string_similarity()

### Community 90 - "re"
Cohesion: 0.24
Nodes (3): hmac_aadhaar(), mask_aadhaar_last4(), mask_abha_display()

### Community 91 - ".update_beneficiary"
Cohesion: 0.29
Nodes (3): erase_beneficiary_dpdp(), DpdpErasureRequestPayload, DpdpErasureResponse

### Community 92 - "seed_phase4.py"
Cohesion: 0.33
Nodes (7): _seed_awc_directory(), _seed_immunizations(), _seed_incentives(), _seed_maternal_continuity(), seed_phase4(), _seed_security_incidents(), _seed_watch_actions()

### Community 93 - "3.22 District Analytics & Supply Forecast (`/api/v1/analytics`)"
Cohesion: 0.20
Nodes (10): 3.22 District Analytics & Supply Forecast (`/api/v1/analytics`), `GET /api/v1/analytics/cross-portal-dropoffs`, `GET /api/v1/analytics/district-summary`, `GET /api/v1/analytics/nfhs-benchmarks`, `GET /api/v1/analytics/random-audit-sample`, `GET /api/v1/analytics/supply-forecast`, `GET /api/v1/analytics/supply-forecast/suppressed`, `POST /api/v1/analytics/cross-portal-dropoffs/reconcile` (+2 more)

### Community 94 - "qs"
Cohesion: 0.22
Nodes (10): computeCdpoIncentives(), getCdpoBlockSummary(), listCdpoIncentives(), listCdpoSyncLogs(), listCdpoVisitLogs(), listDueImmunizations(), listSecurityIncidents(), qs() (+2 more)

### Community 95 - "useHold"
Cohesion: 0.31
Nodes (9): installGlobalButtonHaptics(), vibrateConfirm(), vibrateHoldStep(), vibrateTap(), useHold(), keyDown(), keyUp(), start() (+1 more)

### Community 96 - "create_access_token"
Cohesion: 0.29
Nodes (5): create_access_token(), decode_access_token(), _get_jwt_secret(), _dep(), resolve_principal_from_headers()

### Community 97 - "ImmunizationPanel"
Cohesion: 0.36
Nodes (8): getBeneficiaryImmunizations(), seedImmunizationSchedule(), upsertImmunizationRecord(), ImmunizationPanel(), refresh(), save(), seed(), isUipVaccineCode()

### Community 98 - "test_section5_cursor_pagination_role_views_splits_and_pinned_deps"
Cohesion: 0.38
Nodes (3): test_section4_former_500_paths_and_input_validation_bounds(), test_section5_cursor_pagination_role_views_splits_and_pinned_deps(), test_section5_observability_health_ml_and_production_mode()

### Community 99 - "asyncio"
Cohesion: 0.38
Nodes (4): _iter_dev_b_python_files(), test_golden_rules_1_2_3_5_static_invariants(), test_module5_ml_cross_process_determinism_metrics_and_toggle(), test_module7_analytics_supply_math_suppression_and_zero_pii()

### Community 100 - "3.6 DPDP Act 2023 Granular Consent (`/api/v1/consent`)"
Cohesion: 0.33
Nodes (6): 3.6 DPDP Act 2023 Granular Consent (`/api/v1/consent`), `GET /api/v1/consent/{pseudonym_id}`, `POST /api/v1/consent/{consent_id}/revoke`, `POST /api/v1/consent/initiate-otp`, `POST /api/v1/consent/offline-witness`, `POST /api/v1/consent/verify`

### Community 104 - "scripts"
Cohesion: 0.40
Nodes (5): scripts, build, dev, test, typecheck

### Community 106 - "3.17 Anthropometric Quality Guardian (`/api/v1/quality`)"
Cohesion: 0.50
Nodes (4): 3.17 Anthropometric Quality Guardian (`/api/v1/quality`), `GET /api/v1/quality/awc-scores`, `GET /api/v1/quality/scale-drift-alerts`, `GET /api/v1/quality/who-lms-bundle`

### Community 107 - "handlePhase3Mock"
Cohesion: 0.50
Nodes (4): handlePhase3Mock(), nowIso(), parseBody(), todayIso()

## Knowledge Gaps
- **38 thin communities (<3 nodes) omitted from report** — run `graphify query` to explore isolated nodes.

## Suggested Questions
_Questions this graph is uniquely positioned to answer:_

- **Why does `PoshanSetu — Complete Frontend API Contract & Integration Audit` connect `5.3 Strict TypeScript Model Sync (`frontend/src/api/types.ts`)` to `IdentityMintRequest`, `3. Complete Endpoint Reference (All 102 Paths / 103 Operations)`, `who_lms.py`?**
  _High betweenness centrality (0.279) - this node is a cross-community bridge._
- **Are the 102 inferred relationships involving `Principal` (e.g. with `query_live_cross_portal_dropoffs()` and `_prepare_scope()`) actually correct?**
  _`Principal` has 102 INFERRED edges - model-reasoned connections that need verification._
- **Should `App.tsx` be split into smaller, more focused modules?**
  _Cohesion score 0.06515540347875677 - nodes in this community are weakly interconnected._
- **Why does `3. Complete Endpoint Reference (All 102 Paths / 103 Operations)` connect `3. Complete Endpoint Reference (All 102 Paths / 103 Operations)` to `handovers/service.py`, `3.6 DPDP Act 2023 Granular Consent (`/api/v1/consent`)`, `post`, `3.17 Anthropometric Quality Guardian (`/api/v1/quality`)`, `flush_digest_notifications`, `cases/service.py`, `EvaluatedMeasurementDTO`, `HandoverEventResponse`, `upload_poshan_csv`, `5.3 Strict TypeScript Model Sync (`frontend/src/api/types.ts`)`, `splink_router.py`, `3.22 District Analytics & Supply Forecast (`/api/v1/analytics`)`, `CaseCloseRequest`?**
  _High betweenness centrality (0.261) - this node is a cross-community bridge._
- **Are the 135 inferred relationships involving `Role` (e.g. with `query_live_cross_portal_dropoffs()` and `_prepare_scope()`) actually correct?**
  _`Role` has 135 INFERRED edges - model-reasoned connections that need verification._
- **Should `ChildPages.tsx` be split into smaller, more focused modules?**
  _Cohesion score 0.04559555587619941 - nodes in this community are weakly interconnected._
- **Why does `get_now()` connect `get_now` to `set_system_rls_context`, `test_dev_b_spec_audit.py`, `sqlalchemy`, `beneficiary/service.py`, `post`, `enums.py`, `aww/service.py`, `seed_gadchiroli.py`, `EvaluatedMeasurementDTO`, `test_quality_guardian.py`, `get_settings`, `pipeline.py`, `oversight/service.py`, `ConsentGrant`, `apply_rls_context`, `test_ml_ranker.py`, `analytics/router.py`, `who_lms.py`, `test_phase1_parity.py`, `stock/service.py`, `AshaVisit`, `convergence.py`, `Principal`, `demo/service.py`, `handovers/router.py`, `cases/service.py`, `identity/router.py`, `bhashini_client.py`, `cases/tasks.py`, `3. Complete Endpoint Reference (All 102 Paths / 103 Operations)`, `ledger.py`, `create_app`, `HandoverService`, `splink_router.py`, `CaseDischargeService`, `identity/schemas.py`, `ml_ranker/router.py`, `handovers/service.py`, `upsert_record`, `upload_media`, `record_maternal_visit`, `consent/router.py`, `flush_digest_notifications`, `seed_phase3`, `trainer.py`, `qr.py`, `test_security_remediation_c1_c7.py`, `.asha_cosign`, `ConsentService`, `IdentityMintRequest`, `re`, `.update_beneficiary`, `create_access_token`, `._validate_witness_evidence`?**
  _High betweenness centrality (0.138) - this node is a cross-community bridge._