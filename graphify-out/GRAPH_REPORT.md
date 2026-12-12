# Graph Report - PoshanSetu  (2026-12-12)

## Corpus Check
- 360 files · ~424,656 words
- Verdict: corpus is large enough that graph structure adds value.
- Unclassified: 33 file(s) not represented in the graph (top: (none) 16, .csv 11, .example 2)

## Summary
- 4576 nodes · 18960 edges · 146 communities (112 shown, 34 thin omitted)
- Extraction: 95% EXTRACTED · 5% INFERRED · 0% AMBIGUOUS · INFERRED: 1006 edges (avg confidence: 0.92)
- Token cost: 0 input · 0 output

## Graph Freshness
- Built from commit: `a2288643`
- Run `git rev-parse HEAD` and compare to check if the graph is stale.
- Run `graphify update .` after code changes (no API cost).

## Community Hubs (Navigation)
- Role
- apply_rls_context
- main.py
- NotificationRequestDTO
- asha/router.py
- types.ts
- stock/service.py
- demo/service.py
- useToast
- FamilyDashboard.tsx
- CentreReportPages.tsx
- sqlalchemy
- parsers.py
- aww/service.py
- seed_gadchiroli.py
- getMockFixture
- handovers/router.py
- apply_rls_context
- immunizations/service.py
- 3. Complete Endpoint Reference (All 102 Paths / 103 Operations)
- sqlalchemy
- phase3Client.ts
- dispatcher.py
- CitizenPages.tsx
- log_audit_event
- get_now
- splink_engine.py
- mocks/index.ts
- pipeline.py
- GrowthTrajectoryCard.tsx
- SupervisorPages.tsx
- stock/service.py
- App.tsx
- MorePages.tsx
- CaseService
- parser.py
- test_dev_b_spec_audit.py
- AsyncSession
- acknowledge_escalation
- PoshanApiClient
- IngestionReceiptDTO
- portalState.ts
- get_redis_client
- RationPages.tsx
- test_ml_ranker.py
- auth/router.py
- analytics/live_queries.py
- test_express_lane.py
- startAutoTranslate
- cases/schemas.py
- beneficiary/service.py
- package.json
- print_demo_credentials.py
- client.ts
- _validate_child_qr_choice
- ml_ranker/router.py
- CdpoMorePages.tsx
- convergence.py
- ledger.py
- environment
- .verify_mobile_update
- AsyncSession
- CaseCloseRequest
- .get_phc_inbox
- pydantic
- consent/router.py
- SecurityIncident
- 3.12 Anti-Ghost Dual-Party Ration Handovers (`/api/v1/handovers`) — QR-First + Yes/No Fallback
- people.ts
- 5.3 Strict TypeScript Model Sync (`frontend/src/api/types.ts`)
- cases/router.py
- get_now
- .get_pending_otp
- compilerOptions
- upload_media
- dependencies
- autoTranslate.ts
- run_benchmark.py
- test_security_role_matrix.py
- i18n/index.ts
- set_system_rls_context
- AncManagement.tsx
- analytics/router.py
- PoshanSetu
- who_lms.py
- phase4Client.ts
- suppress_table_rows
- Role
- BlockSupplyForecast
- toDateKey
- run_nightly_quality_analytics
- export_discharge_bundle
- auth/service.py
- 3.22 District Analytics & Supply Forecast (`/api/v1/analytics`)
- IdentityMintRequest
- useHold
- Icon
- layout.tsx
- services
- _dispose_db_pool
- test_dev_b_spec_audit.py
- args
- .reset_mpin
- run_flush_notification_digests
- scripts
- .record_remeasure_measurement_dto
- dispose_db_pool_between_tests
- backend
- postgres
- healthcheck
- ConsentService
- test_section5_cursor_pagination_role_views_splits_and_pinned_deps
- IngestionBatch
- _dispose_db_pool
- _dispose_db_pool
- train_and_save_tier2_models
- NotificationLog
- start.sh
- OtpStore
- ConsentGrantResponse
- resolve_principal_from_headers
- 3.10 CDPO Triage Circuit Breakers (`/api/v1/cdpo`)
- _require_view_in_schema
- flush_digest_notifications
- Beneficiary

## God Nodes (most connected - your core abstractions)
1. `get_now()` - 262 edges
2. `set_system_rls_context()` - 233 edges
3. `log_audit_event()` - 170 edges
4. `apply_rls_context()` - 151 edges
5. `Role` - 148 edges
6. `Icon()` - 131 edges
7. `Principal` - 125 edges
8. `Header()` - 115 edges
9. `LanguageSelect()` - 115 edges
10. `post()` - 115 edges

## Surprising Connections (you probably didn't know these)
- ``POST /api/v1/ml/score`` --references--> `ChildMlFeatures`  [INFERRED]
  docs/FRONTEND_API_CONTRACT.md → backend/app/ml_ranker/features.py
- ``GET /api/v1/cases`` --references--> `apply_rls_context()`  [INFERRED]
  docs/FRONTEND_API_CONTRACT.md → backend/app/shared/auth_stub.py
- ``GET /api/v1/handovers`` --references--> `apply_rls_context()`  [INFERRED]
  docs/FRONTEND_API_CONTRACT.md → backend/app/shared/auth_stub.py
- ``GET /api/v1/identity/beneficiaries/{pseudonym_id}`` --references--> `BeneficiaryDetailResponse`  [INFERRED]
  docs/FRONTEND_API_CONTRACT.md → frontend/src/api/types.ts
- `Core Engineering Invariants (5 Golden Rules)` --references--> `get_now()`  [INFERRED]
  README.md → backend/app/shared/clock.py

## Import Cycles
- None detected.

## Communities (146 total, 34 thin omitted)

### Community 0 - "Role"
Cohesion: 0.14
Nodes (31): _action_response(), get_awcs(), get_block_summary(), get_incentives(), get_staff(), get_sync_logs(), get_visit_logs(), get_watch_actions() (+23 more)

### Community 1 - "apply_rls_context"
Cohesion: 0.14
Nodes (21): IncentiveApproval, _approval_response(), _awc_response(), patch_awc(), patch_staff(), post_awc(), post_incentive_decision(), post_staff() (+13 more)

### Community 2 - "main.py"
Cohesion: 0.05
Nodes (44): OtpChallenge, is_staging_master_otp_match(), persist_db_otp_challenge(), _write(), send_otp_sms(), hash_consent_otp(), verify_consent_otp_hash(), _cached_settings() (+36 more)

### Community 3 - "NotificationRequestDTO"
Cohesion: 0.08
Nodes (26): run_missed_anc_watchdog(), run_sla_watchdog(), _is_critical_or_worsening_anc_vitals(), log_anc_intervention(), _has_rapid_offline_burst(), _resolve_supervisor_for_aww(), run_handover_anticollusion_check(), LiveNotificationDispatcher (+18 more)

### Community 4 - "asha/router.py"
Cohesion: 0.14
Nodes (26): AshaVisit, CommunityMuacScreening, FrontlineFlag, acknowledge_frontline_flag(), asha_status(), AshaVisitCompleteRequest, AshaVisitCreateRequest, AshaVisitResponse (+18 more)

### Community 5 - "types.ts"
Cohesion: 0.02
Nodes (99): `POST /api/v1/webhooks/notifications`, AcknowledgementAssuranceLevel, AncInterventionHistoryItem, AntiCollusionIndicator, AntiCollusionIndicatorCode, AppetiteTestResponse, AuditVerifyResult, AwcVisitRecord (+91 more)

### Community 6 - "stock/service.py"
Cohesion: 0.10
Nodes (27): _load_awc_hierarchy_map(), create_centre_visit(), create_worker_task(), list_centre_visits(), list_centre_workers(), list_fraud_alerts(), list_oversight_grievances(), list_worker_tasks() (+19 more)

### Community 7 - "demo/service.py"
Cohesion: 0.16
Nodes (16): demo_status(), reset_demo(), switch_role(), time_warp(), DemoResetResponse, DemoSwitchRoleRequest, DemoSwitchRoleResponse, DemoTimeWarpRequest (+8 more)

### Community 8 - "useToast"
Cohesion: 0.04
Nodes (108): completeAshaVisit(), saveCounterReferralNote(), saveDoctorTriage(), usePortalState(), AshaVisitApiItem, BeneficiaryDetailNamedResponse, EvaluatedMeasurement, newEventId() (+100 more)

### Community 9 - "FamilyDashboard.tsx"
Cohesion: 0.11
Nodes (36): ActiveOtpCard(), formatCountdown(), formatOtpCode(), otpPurposeText(), useWords(), useLocalName(), localName(), resolveMemberCategory() (+28 more)

### Community 10 - "CentreReportPages.tsx"
Cohesion: 0.10
Nodes (32): QualityScoreRow, growthStatus(), WeightChart(), CentreMonth, CentreReportListPage(), CentreReportPage(), save(), CompareCentresPage() (+24 more)

### Community 11 - "sqlalchemy"
Cohesion: 0.09
Nodes (13): upgrade(), upgrade(), upgrade(), upgrade(), upgrade(), upgrade(), upgrade(), assert_exports_not_frozen() (+5 more)

### Community 12 - "parsers.py"
Cohesion: 0.14
Nodes (20): _awc_lookup(), _normalize_row_dict(), _parse_bool(), _parse_date(), _parse_migration_and_school(), _parse_optional_bool(), _parse_optional_date(), _parse_optional_datetime() (+12 more)

### Community 13 - "aww/service.py"
Cohesion: 0.09
Nodes (29): approve_registration_request(), create_home_visit(), get_centre_status(), get_daily_track(), list_home_visits(), list_registration_requests(), list_women_and_adolescents(), record_adolescent_assessment() (+21 more)

### Community 14 - "seed_gadchiroli.py"
Cohesion: 0.07
Nodes (31): _load_lms_tables(), BeneficiaryMintDTO, IdentityMintProtocol, MintedBeneficiaryResult, ResolvedContactDTO, StubIdentityMinter, _chunked_execute(), _derive_measurement_eval() (+23 more)

### Community 15 - "getMockFixture"
Cohesion: 0.07
Nodes (39): ackMockGiven(), buildMockSupplyForecast(), buildPostDischargeTimeline(), changeMockCase(), defaultConsentsMap(), getLiveMockCases(), getMockFixture(), givenToHandover() (+31 more)

### Community 16 - "handovers/router.py"
Cohesion: 0.07
Nodes (40): enforce_rate_limit(), QrService, ack_status(), asha_cosign_handover(), confirm_handover_otp(), get_handover_kpi(), get_public_ack_prompt(), handovers_status() (+32 more)

### Community 17 - "apply_rls_context"
Cohesion: 0.09
Nodes (10): AwwService, _resolve_asha_home_visit_awcs(), _resolve_awc_id(), _to_centre_status(), _to_home_visit(), erase_beneficiary_dpdp(), DpdpErasureResponse, IdentityService (+2 more)

### Community 18 - "immunizations/service.py"
Cohesion: 0.18
Nodes (16): get_beneficiary_immunizations(), get_due_immunizations(), get_schedule_defaults(), post_immunization_record(), post_seed_schedule(), ImmunizationRecordWrite, _add_months(), beneficiary_records() (+8 more)

### Community 19 - "3. Complete Endpoint Reference (All 102 Paths / 103 Operations)"
Cohesion: 0.07
Nodes (30): 3.13 Public Zero-PII 1-Tap Handover Acknowledgment (`/api/v1/ack`), 3.14 Audit Hash-Chain Verification (`/api/v1/audit`), 3.15 Governance & NDGFP Open Data Export (`/api/v1/governance`), 3.17 Anthropometric Quality Guardian (`/api/v1/quality`), 3.1 System Health (`/health`), 3.20 Bhashini Multilingual Voice Triage (`/api/v1/voice`), 3.24 Module Readiness Probes (`22` `/*/status` Endpoints), 3.3 Offline Sync Outbox (`/api/v1/sync`) (+22 more)

### Community 20 - "sqlalchemy"
Cohesion: 0.04
Nodes (72): VhsndMobilization, hash_phone_identifier(), verify_mpin(), AdolescentAssessment, AwcDailyStatus, AwcDailyTrack, HomeVisit, _beneficiary_in_asha_scope() (+64 more)

### Community 21 - "phase3Client.ts"
Cohesion: 0.06
Nodes (60): handlePhase3Mock(), MOCK_LOW_STOCK_THRESHOLDS, MockActiveOtpEntry, mockActiveOtps, mockCentreStatus, mockDailyChildren, mockFraudAlerts, mockGrievances (+52 more)

### Community 22 - "dispatcher.py"
Cohesion: 0.10
Nodes (15): _check_and_record_routine_cap(), get_local_demo_outbox(), record_demo_outbox_preview(), render_and_dispatch_notification(), SafeNotificationPayload, assert_no_pii_in_template_vars(), assert_no_pii_in_text(), sanitize_notification_text() (+7 more)

### Community 23 - "CitizenPages.tsx"
Cohesion: 0.07
Nodes (43): CATEGORIES, CENTRES, eddFromWeek(), FAMILY_TABS, FamilyHeader(), FamilyHelpPage(), submitTicket(), FamilyNav() (+35 more)

### Community 24 - "log_audit_event"
Cohesion: 0.13
Nodes (17): CaseDischargeService, _validate_measurement(), _validate_structured_proof(), spawn_post_discharge_tasks_for_case(), validate_transition(), _resolve_role_owner(), fetch_scoped_case(), get_active_phc_consent() (+9 more)

### Community 25 - "get_now"
Cohesion: 0.07
Nodes (21): _add_unique(), build_do_now_checklist(), DoNowChecklistItem, DoNowChecklistResponse, get_beneficiary_do_now_checklist(), get_case_do_now_checklist(), _resolve_checklist_context(), build_maternal_timeline() (+13 more)

### Community 26 - "splink_engine.py"
Cohesion: 0.07
Nodes (39): decrypt_pii(), mask_aadhaar_last4(), mask_abha_display(), bind_beneficiary_ids(), BeneficiaryDetailNamedResponse, BeneficiaryDetailPseudonymisedResponse, BeneficiaryIdsBindRequest, BeneficiaryIdsBindResponse (+31 more)

### Community 27 - "mocks/index.ts"
Cohesion: 0.03
Nodes (84): ASSURANCE, buildSectorSample(), CHILD_NAMES, ConsentChoices, day(), iso(), MOCK_APPETITE_TEST, MOCK_AUDIT_VERIFY (+76 more)

### Community 28 - "pipeline.py"
Cohesion: 0.08
Nodes (33): CaseIntakeService, FhirRchParser, compute_row_sha256(), InMemoryFingerprintRegistry, _normalize_value(), _child_canonical_fields(), _fhir_immunization_vaccine_code(), ingest_poshan_file() (+25 more)

### Community 29 - "GrowthTrajectoryCard.tsx"
Cohesion: 0.28
Nodes (12): computeVelocity(), formatShortDate(), GrowthTrajectoryCard(), renderMainChart(), renderWhzMiniStrip(), GrowthTrajectoryCardProps, MetricView, muacColor() (+4 more)

### Community 30 - "SupervisorPages.tsx"
Cohesion: 0.06
Nodes (103): getAccountabilityKpis(), getSystemValidationReport(), HandoverKpiResponse, PhcInboxItem, PhcInboxResponse, usePrincipal(), QrInput(), Row() (+95 more)

### Community 31 - "stock/service.py"
Cohesion: 0.16
Nodes (25): get_awc_hierarchy(), get_lgd_hierarchy_map(), LgdAwcEntry, validate_mint_lgd_hierarchy(), StockItemType, create_stock_order(), get_stock_summary(), receive_stock_order() (+17 more)

### Community 32 - "App.tsx"
Cohesion: 0.06
Nodes (91): App(), ArrivalRoute(), CaseRoute(), EVERYONE, FRONTLINE, HomePage(), InboxRoute(), Loading() (+83 more)

### Community 33 - "MorePages.tsx"
Cohesion: 0.12
Nodes (30): HELP_STEPS, previousPath(), visited, countAllPendingOutboxItems(), discardOutboxItem(), enqueue(), finish(), flushOutbox() (+22 more)

### Community 35 - "parser.py"
Cohesion: 0.38
Nodes (8): _extract_awc_id(), _extract_codes(), _extract_patient_name(), _extract_source_ref(), _get_bucket(), _match_subject_key(), _parse_date(), _weight_to_kg()

### Community 36 - "test_dev_b_spec_audit.py"
Cohesion: 0.08
Nodes (21): _extract_ulca_endpoint(), _get_ulca_pipeline_config(), run_voice_triage(), _normalize_spoken_numbers(), parse_clinical_voice(), _parse_int_token(), VoiceTriageRequest, VoiceTriageResponse (+13 more)

### Community 37 - "AsyncSession"
Cohesion: 0.15
Nodes (19): beneficiary_dpdp_erase(), create_grievance(), delete_nominee(), get_beneficiary_active_otp(), get_beneficiary_dashboard(), get_beneficiary_me(), get_kyc_status(), get_sms_prefs() (+11 more)

### Community 38 - "acknowledge_escalation"
Cohesion: 0.17
Nodes (4): acknowledge_escalation(), log_case_watch_action(), toggle_batch_triage(), toggle_shadow_mode()

### Community 39 - "PoshanApiClient"
Cohesion: 0.08
Nodes (10): 5.1 Transport, Auth Lifecycle & HTTP Client Fixes (`frontend/src/api/client.ts`), clearPersistedAuthState(), deviceIdFor(), isDemoFrontendEnv(), PoshanApiClient, failed(), shiftSampleDates(), shift() (+2 more)

### Community 40 - "IngestionReceiptDTO"
Cohesion: 0.11
Nodes (18): _batch_scope_predicate(), get_ingestion_batch_receipt(), ingest_rch_uwin(), ingest_register_bulk_endpoint(), ingest_status(), list_ingestion_batches(), measurements_status(), _receipt_from_batch_row() (+10 more)

### Community 41 - "portalState.ts"
Cohesion: 0.09
Nodes (27): addAwwNewCaseFlag(), addCommunityMuac(), AshaScheduledVisit, AwwNewCaseFlag, CommunityMuacRecord, ComplicationKey, CounterReferralNote, createInitialState() (+19 more)

### Community 42 - "get_redis_client"
Cohesion: 0.18
Nodes (4): get_redis_client(), mask_otp_in_body(), test_clock_uses_shared_pool_and_warns_on_unreachable_redis(), test_mask_otp_in_body()

### Community 43 - "RationPages.tsx"
Cohesion: 0.06
Nodes (32): HandoverEvent, HandoverInitiateResponse, HandoverStatus, NoQrReason, QrChildCardSignResponse, saveEvent(), loadVoices(), pickVoice() (+24 more)

### Community 44 - "test_ml_ranker.py"
Cohesion: 0.11
Nodes (26): ChildMlFeatures, map_shap_drivers_to_actions(), ProtocolActionItem, batch_score_beneficiaries(), score_beneficiary(), _build_ranked_results(), enrich_evaluated_dto_with_ml(), _extract_positive_shap_matrix() (+18 more)

### Community 45 - "auth/router.py"
Cohesion: 0.16
Nodes (24): forgot_mpin_initiate(), initiate_mobile_update(), process_sync_outbox(), resend_otp(), AshaCosignOutboxPayload, AshaVisitOutboxPayload, CaseClosureProofPayload, ConsentOfflineWitnessPayload (+16 more)

### Community 46 - "analytics/live_queries.py"
Cohesion: 0.17
Nodes (11): DistrictSummaryKPI, _child_min_dob(), _parse_flags(), _prepare_scope(), query_accountability_kpis(), query_centre_scorecards(), query_live_district_summary(), query_live_supply_forecast() (+3 more)

### Community 47 - "test_express_lane.py"
Cohesion: 0.16
Nodes (16): ShadowAlertLog, apply_express_lane_routing(), _cap_key(), check_or_trigger_batch_triage(), get_mo_urgent_cap_count(), increment_mo_urgent_cap(), is_shadow_mode_active(), reset_local_mo_caps() (+8 more)

### Community 48 - "startAutoTranslate"
Cohesion: 0.60
Nodes (5): startAutoTranslate(), flush(), onRoute(), run(), schedule()

### Community 49 - "cases/schemas.py"
Cohesion: 0.16
Nodes (28): validate_ownership_invariants(), BatchTriageToggleRequest, BlockTriageStateResponse, CaseAcknowledgeRequest, CaseCmamExitRequest, CaseEscalationAckRequest, CaseEscalationAckResponse, CaseEscortRequest (+20 more)

### Community 50 - "beneficiary/service.py"
Cohesion: 0.11
Nodes (43): hash_auth_otp(), verify_auth_otp_hash(), add_nominee(), beneficiary_forgot_mpin_initiate(), beneficiary_login(), beneficiary_register_account(), beneficiary_register_initiate_otp(), enroll_frs() (+35 more)

### Community 51 - "package.json"
Cohesion: 0.10
Nodes (26): devDependencies, autoprefixer@^10.7.1, postcss@^8.5.34, tailwindcss@^3.4.17, @types/qrcode@^1.5.5, @types/react@^18.3.12, @types/react-dom@^18.3.1, typescript@^5.6.3 (+18 more)

### Community 52 - "print_demo_credentials.py"
Cohesion: 0.12
Nodes (14): build_nightly_worklists(), run_build_nightly_worklists(), run_spawn_post_discharge_tasks(), _run_with_db(), sla_watchdog(), spawn_post_discharge_tasks(), age_out_children_over_6y(), execute_job() (+6 more)

### Community 53 - "client.ts"
Cohesion: 0.04
Nodes (99): ApiClientConfig, SessionHooks, toggleVhsndMobilized(), phase3Client, getDoNowChecklist(), Principal, Role, badgeClasses() (+91 more)

### Community 55 - "ml_ranker/router.py"
Cohesion: 0.17
Nodes (9): persist_tier2_ml_mode(), sync_tier2_ml_mode_from_db(), evaluation_metrics(), ml_status(), MlToggleModeRequest, model_info(), toggle_ml_mode(), get_tier2_mode() (+1 more)

### Community 56 - "CdpoMorePages.tsx"
Cohesion: 0.07
Nodes (58): computeCdpoIncentives(), createCdpoAwc(), createCdpoStaff(), createCdpoWatchAction(), decideCdpoIncentive(), getCdpoBlockSummary(), getCdpoWatchList(), getMaternalTimeline() (+50 more)

### Community 57 - "convergence.py"
Cohesion: 0.14
Nodes (19): AwcVisitRecord, _build_gadchiroli_convergence_inputs(), _build_ml_features_for_event(), _classify_high_risk_gap(), CrossPortalConvergenceResponse, CrossPortalDropoffAlert, CrossPortalReconcileRequest, detect_cross_portal_dropoffs() (+11 more)

### Community 58 - "ledger.py"
Cohesion: 0.09
Nodes (18): HandoverAckService, allowed_verification_paths_for(), _assert_child_qr_active(), assert_pending_handover(), decode_qr_metadata(), _derive_ack_fields(), encode_no_qr_marker(), HandoverLedgerService (+10 more)

### Community 59 - "environment"
Cohesion: 0.12
Nodes (17): environment, ABHA_HMAC_SALT, APP_DATABASE_URL, AUTH_STUB_MODE, AUTO_SEED_SANDBOXES, CORS_ORIGINS, DATABASE_URL, DEMO_TIME_WARP (+9 more)

### Community 60 - ".verify_mobile_update"
Cohesion: 0.14
Nodes (15): auth_status(), me(), sync_status(), update_me(), verify_mobile_update(), MobileUpdateVerifyRequest, PrincipalWithPrefs, ProfileUpdateRequest (+7 more)

### Community 61 - "AsyncSession"
Cohesion: 0.11
Nodes (14): list_category_changes(), list_tenure_records(), migrate_beneficiary(), MigrateBeneficiaryRequest, _scope_beneficiary_query(), get_beneficiary_category_changes(), get_beneficiary_detail(), get_beneficiary_tenure() (+6 more)

### Community 62 - "CaseCloseRequest"
Cohesion: 0.07
Nodes (15): post_discharge_followup(), CaseCloseRequest, PostDischargeFollowupRequest, _validate_toggle_reason(), normalize_oedema_grade(), 3.8 Case Management & Strict FSM (`/api/v1/cases`), `GET /api/v1/cases`, `GET /api/v1/cases/{case_id}` (+7 more)

### Community 63 - ".get_phc_inbox"
Cohesion: 0.16
Nodes (4): _build_case_cursor_filter(), _case_scope_filters(), CaseQueryService, sam_nrc_open_case_filters()

### Community 64 - "pydantic"
Cohesion: 0.06
Nodes (30): BivAssessment, check_biv(), AwcQualityScoreResult, evaluate_measurement_quality(), QualityEvaluationResult, query_live_awc_quality_scores(), _scoped_lgd_awcs(), check_longitudinal() (+22 more)

### Community 65 - "consent/router.py"
Cohesion: 0.24
Nodes (14): consent_status(), get_consent_history(), initiate_otp(), initiate_revoke_otp(), offline_witness(), renew_consent(), revoke_consent(), verify_otp() (+6 more)

### Community 66 - "SecurityIncident"
Cohesion: 0.14
Nodes (12): AuditLog, SecurityIncident, SystemRuntimeConfig, audit_status(), audit_verify(), create_incident(), get_validation_report(), _incident_district_filter() (+4 more)

### Community 67 - "3.12 Anti-Ghost Dual-Party Ration Handovers (`/api/v1/handovers`) — QR-First + Yes/No Fallback"
Cohesion: 0.33
Nodes (6): 3.12 Anti-Ghost Dual-Party Ration Handovers (`/api/v1/handovers`) — QR-First + Yes/No Fallback, `GET /api/v1/handovers`, `GET /api/v1/handovers/kpi`, `POST /api/v1/handovers/asha-cosign`, `POST /api/v1/handovers/initiate`, `POST /api/v1/handovers/offline-confirm`

### Community 68 - "people.ts"
Cohesion: 0.14
Nodes (17): FORM, OWNER, check(), AGE_WEIGHT_WARN_MIN, CloseForm, closeProblem(), DANGER_SIGNS, MEASUREMENT_ONLY (+9 more)

### Community 69 - "5.3 Strict TypeScript Model Sync (`frontend/src/api/types.ts`)"
Cohesion: 0.08
Nodes (24): 2. Portal-to-Endpoint Quick Index, 3.19 Tier 2 LightGBM + SHAP Priority Ranker (`/api/v1/ml`), 4.1 Locked Backend String Enums (`backend/app/shared/enums.py`), 4.2 End-to-End Call Recipes (5 Storyboard Flows), 4. Locked Enums & End-to-End Storyboard Flow Recipes, 5.2 Exact Mock Routing & Complete Fixtures (`frontend/src/api/mocks/index.ts`), 5.3 Strict TypeScript Model Sync (`frontend/src/api/types.ts`), 5. Frontend Contract Drift Audit — Zero Unresolved Drift (`frontend/src/api/` vs Live Backend) (+16 more)

### Community 70 - "cases/router.py"
Cohesion: 0.10
Nodes (21): acknowledge_case(), cases_status(), cdpo_status(), close_case(), cmam_exit_case(), discharge_case(), get_case_by_referral_code(), get_case_detail() (+13 more)

### Community 71 - "get_now"
Cohesion: 0.10
Nodes (21): decode_access_token(), _get_jwt_secret(), MeasurementReadOnly, build_discharge_bundle(), _build_loinc_observation(), _build_patient_resource(), build_referral_bundle(), _build_zscore_components() (+13 more)

### Community 72 - ".get_pending_otp"
Cohesion: 0.20
Nodes (5): AuthOtpStore, consume_db_otp_challenge(), load_db_otp_challenge(), record_db_otp_failed_attempt(), beneficiary_reset_mpin()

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

### Community 77 - "run_benchmark.py"
Cohesion: 0.21
Nodes (6): _build_splink_settings(), _benchmark_clinical_and_latency(), _benchmark_ingestion(), _benchmark_splink(), main(), _typo_drift()

### Community 78 - "test_security_role_matrix.py"
Cohesion: 0.22
Nodes (9): _cleanup(), _concrete_path(), _extract_expected_roles(), _seed_user(), _send_probe(), test_abuse_rate_limits_qr_conflict_500_guards_and_ml_info(), test_complete_route_role_matrix_and_anon_401(), test_fail_closed_production_boot_docs_demo_and_cors() (+1 more)

### Community 80 - "set_system_rls_context"
Cohesion: 0.07
Nodes (74): AuthSession, SyncProcessedEvent, User, hash_mpin(), BlockTriageState, CaseEvent, CaseRecord, PostDischargeTask (+66 more)

### Community 81 - "AncManagement.tsx"
Cohesion: 0.13
Nodes (26): AncInterventionResponse, PhcAncAlertItem, AncApiActionType, AncClearanceDraft, AncClearanceType, AncManagementList(), handleVitalsChange(), openStage1Editor() (+18 more)

### Community 82 - "analytics/router.py"
Cohesion: 0.31
Nodes (8): accountability_kpis(), analytics_status(), centre_scorecards(), district_summary(), nfhs_benchmarks(), random_audit_sample(), supply_forecast(), supply_forecast_suppressed()

### Community 83 - "PoshanSetu"
Cohesion: 0.05
Nodes (36): rewrites, 1. Start the Full Stack in One Command, 2. Common Docker Lifecycle Commands, 3. Local Sandbox Testing Credentials (`SB1`–`SB4`), 7 Operational Roles & Multi-Tenant Geographic Scope, Backend (`pytest`), Backend (Python `.venv`), Cloud Deployment Overview (+28 more)

### Community 84 - "who_lms.py"
Cohesion: 0.10
Nodes (19): _validate_discharge_weight_plausibility(), quality_status(), adjust_height_for_posture(), calculate_who_zscores(), compute_lms_zscore(), get_compressed_lms_bundle(), _interpolate_lenhei_lms(), _load_csv_rows() (+11 more)

### Community 85 - "phase4Client.ts"
Cohesion: 0.05
Nodes (72): asRecord(), awcs, currentFreezeState(), currentMonth, ensureIncentives(), handlePhase4Mock(), immunizationRecords, incentives (+64 more)

### Community 86 - "suppress_table_rows"
Cohesion: 0.27
Nodes (5): apply_geo_suppression(), suppress_1d_counts(), suppress_dict_counts(), suppress_table_rows(), test_small_cell_1d_and_2d_suppression_prevents_back_calculation()

### Community 87 - "Role"
Cohesion: 0.04
Nodes (48): compute_district_summary(), get_mo_daily_cap_limit(), reset_mo_caps_async(), _assert_scope(), active_consent_filters(), get_active_phc_consent_map(), has_active_phc_consent(), verify_audit_chain() (+40 more)

### Community 88 - "BlockSupplyForecast"
Cohesion: 0.16
Nodes (7): BlockSupplyForecast, build_block_supply_forecast(), compute_supply_forecast(), SupplyItemSnapshot, suppress_supply_forecasts(), test_supply_forecast_single_source_of_truth_thresholds_and_labels(), test_district_summary_and_supply_forecast()

### Community 89 - "toDateKey"
Cohesion: 0.18
Nodes (22): getBeneficiaryImmunizations(), seedImmunizationSchedule(), upsertImmunizationRecord(), MaternalTimelineCard(), MaternalTimelineCardProps, toDateKey(), WomanPage(), ageYears() (+14 more)

### Community 90 - "run_nightly_quality_analytics"
Cohesion: 0.28
Nodes (4): compute_nightly_awc_quality_scores(), run_nightly_quality_analytics(), _run_with_db(), test_module3_nightly_quality_analytics_celery_task()

### Community 91 - "export_discharge_bundle"
Cohesion: 0.39
Nodes (4): export_discharge_bundle(), export_referral_bundle(), fhir_status(), parse_rch_bundle_endpoint()

### Community 92 - "auth/service.py"
Cohesion: 0.20
Nodes (10): TokenResponse, create_access_token(), derive_offline_verifier(), generate_refresh_token(), hash_refresh_token(), refresh_expiry_from_now(), AuthService, _find_user_by_identifier() (+2 more)

### Community 93 - "3.22 District Analytics & Supply Forecast (`/api/v1/analytics`)"
Cohesion: 0.20
Nodes (10): 3.22 District Analytics & Supply Forecast (`/api/v1/analytics`), `GET /api/v1/analytics/cross-portal-dropoffs`, `GET /api/v1/analytics/district-summary`, `GET /api/v1/analytics/nfhs-benchmarks`, `GET /api/v1/analytics/random-audit-sample`, `GET /api/v1/analytics/supply-forecast`, `GET /api/v1/analytics/supply-forecast/suppressed`, `POST /api/v1/analytics/cross-portal-dropoffs/reconcile` (+2 more)

### Community 94 - "IdentityMintRequest"
Cohesion: 0.14
Nodes (10): IdentityMintRequest, 1.1 Local Development Server, 1.2 Authentication Modes, 1.3 Role-Based Payload Differences & HTTP Error Cheat Sheet, 1. Quickstart, Base URL & Authentication Rules, 3.4 Identity Vault & Beneficiary Lookup (`/api/v1/identity`), `GET /api/v1/identity/beneficiaries/{pseudonym_id}`, `POST /api/v1/identity/mint` (+2 more)

### Community 95 - "useHold"
Cohesion: 0.31
Nodes (9): installGlobalButtonHaptics(), vibrateConfirm(), vibrateHoldStep(), vibrateTap(), useHold(), keyDown(), keyUp(), start() (+1 more)

### Community 96 - "Icon"
Cohesion: 0.04
Nodes (62): errorKey(), DEFAULTS, Settings, SettingsContext, SettingsValue, useSettings(), HoldCircle(), LangCode() (+54 more)

### Community 97 - "layout.tsx"
Cohesion: 0.05
Nodes (87): API_MODE, apiClient, ApiError, ApiErrorOptions, ApiMode, DEFAULT_CONFIG, InternalRequestOptions, KnownHttpErrorStatus (+79 more)

### Community 98 - "services"
Cohesion: 0.22
Nodes (8): depends_on, ports, image, services, frontend, redis, volumes, postgres_data

### Community 100 - "test_dev_b_spec_audit.py"
Cohesion: 0.05
Nodes (46): _is_express_lane_eligible(), _resolve_org_scope(), ClinicalEvaluateApiRequest, ClinicalMeasurementRequest, effective_local_today(), evaluate_clinical_measurement(), evaluate_longitudinal_trends(), LongitudinalTrendResult (+38 more)

### Community 101 - "args"
Cohesion: 0.25
Nodes (9): VITE_API_BASE_URL, VITE_API_MODE, VITE_ENV, VITE_USE_MOCKS, build, args, context, dockerfile (+1 more)

### Community 102 - ".reset_mpin"
Cohesion: 0.28
Nodes (8): login(), logout(), refresh(), reset_mpin(), _set_refresh_cookie(), ResetMpinRequest, ResetMpinResponse, get_client_ip()

### Community 103 - "run_flush_notification_digests"
Cohesion: 0.38
Nodes (3): flush_notification_digests(), run_flush_notification_digests(), _run_with_db()

### Community 104 - "scripts"
Cohesion: 0.40
Nodes (5): scripts, build, dev, test, typecheck

### Community 105 - ".record_remeasure_measurement_dto"
Cohesion: 0.29
Nodes (3): OutboxEventItem, SyncOutboxService, record_measurement()

### Community 107 - "backend"
Cohesion: 0.29
Nodes (7): depends_on, ports, postgres, redis, condition, condition, backend

### Community 108 - "postgres"
Cohesion: 0.29
Nodes (7): POSTGRES_DB, POSTGRES_PASSWORD, POSTGRES_USER, environment, image, volumes, postgres

### Community 109 - "healthcheck"
Cohesion: 0.43
Nodes (7): interval, retries, start_period, test, timeout, healthcheck, healthcheck

### Community 110 - "ConsentService"
Cohesion: 0.45
Nodes (3): _assert_beneficiary_household_access(), ConsentService, _to_grant_response()

### Community 111 - "test_section5_cursor_pagination_role_views_splits_and_pinned_deps"
Cohesion: 0.38
Nodes (3): test_section4_former_500_paths_and_input_validation_bounds(), test_section5_cursor_pagination_role_views_splits_and_pinned_deps(), test_section5_observability_health_ml_and_production_mode()

### Community 119 - "train_and_save_tier2_models"
Cohesion: 0.27
Nodes (5): _compute_file_sha256(), load_or_train_tier2_bundle(), _sha256_sidecar_path(), _sigmoid(), train_and_save_tier2_models()

### Community 125 - "ConsentGrantResponse"
Cohesion: 0.38
Nodes (7): ConsentGrantResponse, 3.6 DPDP Act 2023 Granular Consent (`/api/v1/consent`), `GET /api/v1/consent/{pseudonym_id}`, `POST /api/v1/consent/{consent_id}/revoke`, `POST /api/v1/consent/initiate-otp`, `POST /api/v1/consent/offline-witness`, `POST /api/v1/consent/verify`

### Community 141 - "3.10 CDPO Triage Circuit Breakers (`/api/v1/cdpo`)"
Cohesion: 0.67
Nodes (3): 3.10 CDPO Triage Circuit Breakers (`/api/v1/cdpo`), `POST /api/v1/cdpo/batch-triage`, `POST /api/v1/cdpo/shadow-mode`

### Community 145 - "flush_digest_notifications"
Cohesion: 0.15
Nodes (9): dispatch_safe_notification(), flush_digest_notifications(), FlushDigestRequest, notification_delivery_webhook(), NotificationWebhookPayload, 3.21 Notification Firewall, Digest Queue & Templates (`/api/v1/webhooks`, `/api/v1/notifications`), `GET /api/v1/webhooks/templates`, `POST /api/v1/notifications/flush-digest` (+1 more)

### Community 147 - "Beneficiary"
Cohesion: 0.09
Nodes (32): compute_phonetic_surname(), CategoryChangeItem, MigrateBeneficiaryResponse, move_to_lactating(), MoveToLactatingRequest, MoveToLactatingResponse, TenureRecordItem, Beneficiary (+24 more)

## Knowledge Gaps
- **34 thin communities (<3 nodes) omitted from report** — run `graphify query` to explore isolated nodes.

## Suggested Questions
_Questions this graph is uniquely positioned to answer:_

- **Why does `PoshanSetu — Complete Frontend API Contract & Integration Audit` connect `5.3 Strict TypeScript Model Sync (`frontend/src/api/types.ts`)` to `3. Complete Endpoint Reference (All 102 Paths / 103 Operations)`, `IdentityMintRequest`?**
  _High betweenness centrality (0.284) - this node is a cross-community bridge._
- **Are the 2 inferred relationships involving `get_now()` (e.g. with ``GET /health`` and `Core Engineering Invariants (5 Golden Rules)`) actually correct?**
  _`get_now()` has 2 INFERRED edges - model-reasoned connections that need verification._
- **Should `Role` be split into smaller, more focused modules?**
  _Cohesion score 0.1423076923076923 - nodes in this community are weakly interconnected._
- **Why does `3. Complete Endpoint Reference (All 102 Paths / 103 Operations)` connect `3. Complete Endpoint Reference (All 102 Paths / 103 Operations)` to `3.12 Anti-Ghost Dual-Party Ration Handovers (`/api/v1/handovers`) — QR-First + Yes/No Fallback`, `test_dev_b_spec_audit.py`, `5.3 Strict TypeScript Model Sync (`frontend/src/api/types.ts`)`, `demo/service.py`, `IngestionReceiptDTO`, `3.10 CDPO Triage Circuit Breakers (`/api/v1/cdpo`)`, `handovers/router.py`, `flush_digest_notifications`, `ConsentGrantResponse`, `CaseCloseRequest`, `.verify_mobile_update`, `3.22 District Analytics & Supply Forecast (`/api/v1/analytics`)`, `IdentityMintRequest`?**
  _High betweenness centrality (0.271) - this node is a cross-community bridge._
- **Are the 3 inferred relationships involving `apply_rls_context()` (e.g. with `auth_stub.py` and ``GET /api/v1/cases``) actually correct?**
  _`apply_rls_context()` has 3 INFERRED edges - model-reasoned connections that need verification._
- **Should `apply_rls_context` be split into smaller, more focused modules?**
  _Cohesion score 0.1443850267379679 - nodes in this community are weakly interconnected._
- **Why does `get_now()` connect `get_now` to `Role`, `apply_rls_context`, `main.py`, `NotificationRequestDTO`, `asha/router.py`, `stock/service.py`, `demo/service.py`, `aww/service.py`, `seed_gadchiroli.py`, `._validate_witness_evidence`, `handovers/router.py`, `apply_rls_context`, `immunizations/service.py`, `Beneficiary`, `sqlalchemy`, `flush_digest_notifications`, `dispatcher.py`, `3. Complete Endpoint Reference (All 102 Paths / 103 Operations)`, `log_audit_event`, `get_now`, `splink_engine.py`, `pipeline.py`, `stock/service.py`, `test_dev_b_spec_audit.py`, `AsyncSession`, `get_redis_client`, `test_ml_ranker.py`, `analytics/live_queries.py`, `cases/schemas.py`, `beneficiary/service.py`, `print_demo_credentials.py`, `ml_ranker/router.py`, `convergence.py`, `ledger.py`, `.verify_mobile_update`, `AsyncSession`, `.get_phc_inbox`, `pydantic`, `consent/router.py`, `SecurityIncident`, `.get_pending_otp`, `upload_media`, `set_system_rls_context`, `PoshanSetu`, `Role`, `run_nightly_quality_analytics`, `auth/service.py`, `IdentityMintRequest`, `test_dev_b_spec_audit.py`, `.reset_mpin`, `.record_remeasure_measurement_dto`, `ConsentService`, `train_and_save_tier2_models`?**
  _High betweenness centrality (0.145) - this node is a cross-community bridge._