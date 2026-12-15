# Graph Report - PoshanSetu  (2026-12-13)

## Corpus Check
- 360 files · ~425,319 words
- Verdict: corpus is large enough that graph structure adds value.
- Unclassified: 33 file(s) not represented in the graph (top: (none) 16, .csv 11, .example 2)

## Summary
- 4587 nodes · 18984 edges · 143 communities (111 shown, 32 thin omitted)
- Extraction: 95% EXTRACTED · 5% INFERRED · 0% AMBIGUOUS · INFERRED: 997 edges (avg confidence: 0.92)
- Token cost: 0 input · 0 output

## Graph Freshness
- Built from commit: `18217c4c`
- Run `git rev-parse HEAD` and compare to check if the graph is stale.
- Run `graphify update .` after code changes (no API cost).

## Community Hubs (Navigation)
- Role
- test_hour0_contract.py
- get_settings
- test_handovers.py
- asha/router.py
- types.ts
- stock/service.py
- demo/service.py
- useToast
- FamilyDashboard.tsx
- CentreReportPages.tsx
- typing
- parsers.py
- aww/service.py
- seed_gadchiroli.py
- getMockFixture
- HandoverService
- apply_rls_context
- immunizations/service.py
- 3. Complete Endpoint Reference (All 102 Paths / 103 Operations)
- sqlalchemy
- phase3Client.ts
- dispatcher.py
- CitizenPages.tsx
- config.py
- get_now
- splink_router.py
- mocks/index.ts
- pipeline.py
- GrowthTrajectoryCard.tsx
- SupervisorPages.tsx
- BeneficiaryMintDTO
- App.tsx
- MorePages.tsx
- CaseService
- parser.py
- test_phase4_voice_notif_analytics.py
- test_security_remediation_c1_c7.py
- splink_engine.py
- PoshanApiClient
- IngestionReceiptDTO
- portalState.ts
- get_redis_client
- SignaturePad
- test_ml_ranker.py
- auth/service.py
- analytics/live_queries.py
- handovers/router.py
- startAutoTranslate
- cases/schemas.py
- beneficiary/service.py
- package.json
- test_express_lane.py
- RegisterPages.tsx
- identity/service.py
- aww/service.py
- CdpoMorePages.tsx
- convergence.py
- ledger.py
- environment
- qr.py
- AsyncSession
- CaseCloseRequest
- queries.py
- pydantic
- consent/service.py
- AuditLog
- HandoverEventResponse
- VisitPages.tsx
- 3.19 Tier 2 LightGBM + SHAP Priority Ranker (`/api/v1/ml`)
- cases/router.py
- get_now
- log_audit_event
- compilerOptions
- upload_media
- dependencies
- autoTranslate.ts
- run_benchmark.py
- set_system_rls_context
- i18n/index.ts
- Role
- AncManagement.tsx
- analytics/router.py
- PoshanSetu
- who_lms.py
- phase4Client.ts
- suppress_table_rows
- audit_stub.py
- BlockSupplyForecast
- toDateKey
- quality/tasks.py
- .submit_ack
- decrypt_pii
- 3.22 District Analytics & Supply Forecast (`/api/v1/analytics`)
- IdentityMintRequest
- useHold
- client.ts
- layout.tsx
- services
- _dispose_db_pool
- enums.py
- args
- aww/models.py
- sqlalchemy_ext_asyncio
- scripts
- DaySheet
- dispose_db_pool_between_tests
- backend
- postgres
- healthcheck
- PoshanSetu — Complete Frontend API Contract & Integration Audit
- NotificationDispatcherProtocol
- IngestionBatch
- _dispose_db_pool
- district_summary.py
- _dispose_db_pool
- _get_ulca_pipeline_config
- train_and_save_tier2_models
- NotificationLog
- start.sh
- buildMockSupplyForecast
- StockFlow
- create_access_token
- notification_delivery_webhook
- IdentityService

## God Nodes (most connected - your core abstractions)
1. `get_now()` - 263 edges
2. `set_system_rls_context()` - 234 edges
3. `log_audit_event()` - 170 edges
4. `apply_rls_context()` - 151 edges
5. `Role` - 142 edges
6. `Icon()` - 131 edges
7. `post()` - 115 edges
8. `Header()` - 115 edges
9. `LanguageSelect()` - 115 edges
10. `Principal` - 111 edges

## Surprising Connections (you probably didn't know these)
- ``POST /api/v1/identity/mint`` --references--> `IdentityMintRequest`  [INFERRED]
  docs/FRONTEND_API_CONTRACT.md → backend/app/identity/schemas.py
- `Core Engineering Invariants (5 Golden Rules)` --references--> `get_now()`  [INFERRED]
  README.md → backend/app/shared/clock.py
- `3. Local Sandbox Testing Credentials (`SB1`–`SB4`)` --references--> `BeneficiaryAuthAccount`  [INFERRED]
  README.md → backend/app/beneficiary/models.py
- ``POST /api/v1/ack/{token}`` --references--> `HandoverAckSubmitRequest`  [INFERRED]
  docs/FRONTEND_API_CONTRACT.md → backend/app/handovers/schemas.py
- ``POST /api/v1/webhooks/dispatch-safe`` --references--> `SafeNotificationPayload`  [INFERRED]
  docs/FRONTEND_API_CONTRACT.md → backend/app/notifications/dispatcher.py

## Import Cycles
- None detected.

## Communities (143 total, 32 thin omitted)

### Community 0 - "Role"
Cohesion: 0.08
Nodes (54): CdpoWatchAction, IncentiveApproval, _action_response(), _approval_response(), _awc_response(), get_awcs(), get_block_summary(), get_incentives() (+46 more)

### Community 1 - "test_hour0_contract.py"
Cohesion: 0.15
Nodes (9): mask_otp_in_body(), NotificationRequestDTO, StubNotificationDispatcher, test_all_four_cross_boundary_stubs_work(), test_audit_log_append_only_trigger(), test_evaluated_measurement_dto_source_variants_and_care_level(), test_mask_otp_in_body(), test_measurements_source_and_client_event_id_uniqueness() (+1 more)

### Community 2 - "get_settings"
Cohesion: 0.07
Nodes (25): OtpChallenge, consume_db_otp_challenge(), hash_phone_identifier(), load_db_otp_challenge(), persist_db_otp_challenge(), _write(), record_db_otp_failed_attempt(), reset_mo_caps_async() (+17 more)

### Community 3 - "test_handovers.py"
Cohesion: 0.22
Nodes (14): HandoverEvent, handover_anticollusion_check(), _has_rapid_offline_burst(), _resolve_supervisor_for_aww(), run_handover_anticollusion_check(), _run_with_db(), _cleanup_handover_data(), _login_map() (+6 more)

### Community 4 - "asha/router.py"
Cohesion: 0.14
Nodes (26): AshaVisit, CommunityMuacScreening, FrontlineFlag, acknowledge_frontline_flag(), asha_status(), AshaVisitCompleteRequest, AshaVisitCreateRequest, AshaVisitResponse (+18 more)

### Community 5 - "types.ts"
Cohesion: 0.02
Nodes (104): 5.3 Strict TypeScript Model Sync (`frontend/src/api/types.ts`), AcknowledgementAssuranceLevel, AncInterventionHistoryItem, AncInterventionResponse, AntiCollusionIndicator, AntiCollusionIndicatorCode, ApiErrorBody, AppetiteTestResponse (+96 more)

### Community 6 - "stock/service.py"
Cohesion: 0.06
Nodes (49): create_centre_visit(), create_worker_task(), list_centre_visits(), list_centre_workers(), list_fraud_alerts(), list_oversight_grievances(), list_worker_tasks(), mark_worker_task_done() (+41 more)

### Community 7 - "demo/service.py"
Cohesion: 0.16
Nodes (16): demo_status(), reset_demo(), switch_role(), time_warp(), DemoResetResponse, DemoSwitchRoleRequest, DemoSwitchRoleResponse, DemoTimeWarpRequest (+8 more)

### Community 8 - "useToast"
Cohesion: 0.04
Nodes (91): saveDoctorTriage(), toggleVhsndMobilized(), usePortalState(), BeneficiaryDetailNamedResponse, BeneficiaryDetailResponse, EvaluatedMeasurement, PhcInboxItem, newEventId() (+83 more)

### Community 9 - "FamilyDashboard.tsx"
Cohesion: 0.08
Nodes (48): ActiveOtpCard(), formatCountdown(), formatOtpCode(), otpPurposeText(), useWords(), useLocalName(), DEVANAGARI, localName() (+40 more)

### Community 10 - "CentreReportPages.tsx"
Cohesion: 0.12
Nodes (31): QualityScoreRow, growthStatus(), CentreMonth, CentreReportListPage(), CentreReportPage(), save(), CompareCentresPage(), formatSuppressedCount() (+23 more)

### Community 11 - "typing"
Cohesion: 0.05
Nodes (15): upgrade(), upgrade(), upgrade(), upgrade(), upgrade(), upgrade(), upgrade(), export_discharge_bundle() (+7 more)

### Community 12 - "parsers.py"
Cohesion: 0.14
Nodes (20): _awc_lookup(), _normalize_row_dict(), _parse_bool(), _parse_date(), _parse_migration_and_school(), _parse_optional_bool(), _parse_optional_date(), _parse_optional_datetime() (+12 more)

### Community 13 - "aww/service.py"
Cohesion: 0.10
Nodes (13): approve_registration_request(), create_home_visit(), get_centre_status(), get_daily_track(), list_home_visits(), list_registration_requests(), list_women_and_adolescents(), record_adolescent_assessment() (+5 more)

### Community 14 - "seed_gadchiroli.py"
Cohesion: 0.11
Nodes (21): MeasurementSource, _chunked_execute(), _derive_measurement_eval(), GadchiroliDataset, generate_gadchiroli_dataset(), _inverse_lms(), main(), seed_database() (+13 more)

### Community 15 - "getMockFixture"
Cohesion: 0.08
Nodes (37): ackMockGiven(), buildPostDischargeTimeline(), changeMockCase(), defaultConsentsMap(), getLiveMockCases(), getMockFixture(), givenToHandover(), grantMockConsent() (+29 more)

### Community 16 - "HandoverService"
Cohesion: 0.11
Nodes (20): QrService, sign_batch_qr_endpoint(), sign_child_card_qr_endpoint(), AntiCollusionIndicatorSchema, HandoverAshaCosignRequest, HandoverInitiateRequest, HandoverInitiateResponse, HandoverKpiResponse (+12 more)

### Community 17 - "apply_rls_context"
Cohesion: 0.11
Nodes (11): AwwService, _beneficiary_in_asha_scope(), _resolve_asha_home_visit_awcs(), _resolve_awc_id(), _to_centre_status(), _to_home_visit(), ensure_household_account_link(), mint_keyed_pseudonym() (+3 more)

### Community 18 - "immunizations/service.py"
Cohesion: 0.23
Nodes (13): get_beneficiary_immunizations(), get_due_immunizations(), get_schedule_defaults(), post_immunization_record(), post_seed_schedule(), beneficiary_records(), due_records(), _get_authorized_beneficiary() (+5 more)

### Community 19 - "3. Complete Endpoint Reference (All 102 Paths / 103 Operations)"
Cohesion: 0.06
Nodes (36): 3.13 Public Zero-PII 1-Tap Handover Acknowledgment (`/api/v1/ack`), 3.14 Audit Hash-Chain Verification (`/api/v1/audit`), 3.15 Governance & NDGFP Open Data Export (`/api/v1/governance`), 3.17 Anthropometric Quality Guardian (`/api/v1/quality`), 3.1 System Health (`/health`), 3.20 Bhashini Multilingual Voice Triage (`/api/v1/voice`), 3.21 Notification Firewall, Digest Queue & Templates (`/api/v1/webhooks`, `/api/v1/notifications`), 3.24 Module Readiness Probes (`22` `/*/status` Endpoints) (+28 more)

### Community 20 - "sqlalchemy"
Cohesion: 0.08
Nodes (38): VhsndMobilization, normalize_household_phone(), BeneficiaryAuthAccount, GrievanceTicket, HouseholdMember, _hmac_phone(), AwcDirectory, ClinicalEvaluation (+30 more)

### Community 21 - "phase3Client.ts"
Cohesion: 0.06
Nodes (58): handlePhase3Mock(), MOCK_LOW_STOCK_THRESHOLDS, MOCK_STOCK_DISPLAY_NAMES, MockActiveOtpEntry, mockActiveOtps, mockCentreStatus, mockDailyChildren, mockFraudAlerts (+50 more)

### Community 22 - "dispatcher.py"
Cohesion: 0.10
Nodes (11): _check_and_record_routine_cap(), get_local_demo_outbox(), record_demo_outbox_preview(), render_and_dispatch_notification(), _render_dto_body(), SafeNotificationPayload, assert_no_pii_in_template_vars(), assert_no_pii_in_text() (+3 more)

### Community 23 - "CitizenPages.tsx"
Cohesion: 0.08
Nodes (34): BeneficiaryProfileResponse, GrievanceTicketResponse, HouseholdMemberSummary, CATEGORIES, CENTRES, eddFromWeek(), FAMILY_TABS, FamilyHeader() (+26 more)

### Community 24 - "config.py"
Cohesion: 0.09
Nodes (7): _cached_settings(), is_local_db_host(), normalize_async_database_url(), normalize_sync_database_url(), require_demo_mode(), Settings, test_neon_url_ssl_cors_and_jwt_alias_normalization()

### Community 25 - "get_now"
Cohesion: 0.09
Nodes (17): _add_unique(), _assert_scope(), build_do_now_checklist(), DoNowChecklistItem, DoNowChecklistResponse, get_beneficiary_do_now_checklist(), get_case_do_now_checklist(), _resolve_checklist_context() (+9 more)

### Community 26 - "splink_router.py"
Cohesion: 0.15
Nodes (14): SplinkResolveRequest, SplinkResolveResponse, SplinkRunRequest, SplinkRunResponse, _cascade_beneficiary_references(), SplinkService, get_splink_queue(), resolve_splink_review() (+6 more)

### Community 27 - "mocks/index.ts"
Cohesion: 0.03
Nodes (84): ASSURANCE, buildSectorSample(), CHILD_NAMES, ConsentChoices, day(), iso(), MOCK_APPETITE_TEST, MOCK_AUDIT_VERIFY (+76 more)

### Community 28 - "pipeline.py"
Cohesion: 0.08
Nodes (35): CaseIntakeService, compute_row_sha256(), InMemoryFingerprintRegistry, _normalize_value(), _child_canonical_fields(), _fhir_immunization_vaccine_code(), ingest_poshan_file(), ingest_rch_csv() (+27 more)

### Community 29 - "GrowthTrajectoryCard.tsx"
Cohesion: 0.24
Nodes (14): MeasurementHistoryItem, computeVelocity(), formatShortDate(), GrowthTrajectoryCard(), renderMainChart(), renderWhzMiniStrip(), GrowthTrajectoryCardProps, MetricView (+6 more)

### Community 30 - "SupervisorPages.tsx"
Cohesion: 0.05
Nodes (129): getAccountabilityKpis(), getSystemValidationReport(), PhcInboxResponse, usePrincipal(), QrInput(), AskBox(), Notice(), Row() (+121 more)

### Community 31 - "BeneficiaryMintDTO"
Cohesion: 0.12
Nodes (15): get_awc_hierarchy(), get_lgd_hierarchy_map(), LgdAwcEntry, resolve_awc_hierarchy(), _validate_dto_against_entry(), validate_mint_lgd_hierarchy(), validate_mint_lgd_hierarchy_db(), BeneficiaryMintDTO (+7 more)

### Community 32 - "App.tsx"
Cohesion: 0.05
Nodes (115): App(), ArrivalRoute(), CaseRoute(), EVERYONE, FRONTLINE, HomePage(), InboxRoute(), Loading() (+107 more)

### Community 33 - "MorePages.tsx"
Cohesion: 0.11
Nodes (33): HELP_STEPS, previousPath(), visited, countAllPendingOutboxItems(), discardOutboxItem(), enqueue(), finish(), flushOutbox() (+25 more)

### Community 35 - "parser.py"
Cohesion: 0.21
Nodes (10): _extract_awc_id(), _extract_codes(), _extract_patient_name(), _extract_source_ref(), FhirRchParser, _get_bucket(), _match_subject_key(), _parse_date() (+2 more)

### Community 36 - "test_phase4_voice_notif_analytics.py"
Cohesion: 0.18
Nodes (13): list_notification_templates(), run_voice_triage(), _normalize_spoken_numbers(), parse_clinical_voice(), _parse_int_token(), VoiceTriageRequest, VoiceTriageResponse, supported_languages() (+5 more)

### Community 37 - "test_security_remediation_c1_c7.py"
Cohesion: 0.16
Nodes (19): _is_weak_or_dev_secret(), validate_runtime_security(), QrBatch, create_app(), http_exception_handler(), request_id_and_structured_logging(), unhandled_exception_handler(), validation_exception_handler() (+11 more)

### Community 38 - "splink_engine.py"
Cohesion: 0.14
Nodes (14): MotherChildLinkResultItem, SplinkAutoMergeItem, SplinkQueueCreatedItem, _build_splink_settings(), derive_match_reasons(), _first_token(), link_mother_child_records(), _create_link() (+6 more)

### Community 39 - "PoshanApiClient"
Cohesion: 0.08
Nodes (10): 5.1 Transport, Auth Lifecycle & HTTP Client Fixes (`frontend/src/api/client.ts`), clearPersistedAuthState(), deviceIdFor(), isDemoFrontendEnv(), PoshanApiClient, failed(), shiftSampleDates(), shift() (+2 more)

### Community 40 - "IngestionReceiptDTO"
Cohesion: 0.10
Nodes (17): _batch_scope_predicate(), get_ingestion_batch_receipt(), ingest_rch_uwin(), ingest_status(), list_ingestion_batches(), list_measurements(), measurements_status(), _receipt_from_batch_row() (+9 more)

### Community 41 - "portalState.ts"
Cohesion: 0.09
Nodes (32): addAwwNewCaseFlag(), addCommunityMuac(), AshaScheduledVisit, AwwNewCaseFlag, CommunityMuacRecord, completeAshaVisit(), ComplicationKey, CounterReferralNote (+24 more)

### Community 43 - "SignaturePad"
Cohesion: 0.47
Nodes (4): SignaturePad(), move(), point(), start()

### Community 44 - "test_ml_ranker.py"
Cohesion: 0.08
Nodes (34): sync_tier2_ml_mode_from_db(), ChildMlFeatures, map_shap_drivers_to_actions(), ProtocolActionItem, batch_score_beneficiaries(), evaluation_metrics(), ml_status(), MlToggleModeRequest (+26 more)

### Community 45 - "auth/service.py"
Cohesion: 0.07
Nodes (55): auth_status(), forgot_mpin_initiate(), initiate_mobile_update(), login(), logout(), me(), process_sync_outbox(), refresh() (+47 more)

### Community 46 - "analytics/live_queries.py"
Cohesion: 0.18
Nodes (10): _child_min_dob(), _parse_flags(), _prepare_scope(), query_accountability_kpis(), query_centre_scorecards(), query_live_district_summary(), query_live_supply_forecast(), query_nfhs_benchmarks() (+2 more)

### Community 47 - "handovers/router.py"
Cohesion: 0.14
Nodes (9): ack_status(), get_handover_kpi(), handovers_status(), initiate_handover(), list_handovers(), offline_confirm_handover(), qr_status(), verify_qr_endpoint() (+1 more)

### Community 48 - "startAutoTranslate"
Cohesion: 0.60
Nodes (5): startAutoTranslate(), flush(), onRoute(), run(), schedule()

### Community 49 - "cases/schemas.py"
Cohesion: 0.19
Nodes (18): validate_ownership_invariants(), fetch_scoped_case(), BatchTriageToggleRequest, BlockTriageStateResponse, CaseAcknowledgeRequest, CaseEscalationAckRequest, CaseEscalationAckResponse, CaseTransitionRequest (+10 more)

### Community 50 - "beneficiary/service.py"
Cohesion: 0.09
Nodes (63): verify_mpin(), AuthorizedNominee, BeneficiaryKycFrs, FamilyRegistrationRequest, add_nominee(), beneficiary_dpdp_erase(), beneficiary_forgot_mpin_initiate(), beneficiary_login() (+55 more)

### Community 51 - "package.json"
Cohesion: 0.10
Nodes (27): devDependencies, autoprefixer@^10.7.1, postcss@^8.5.34, tailwindcss@^3.4.17, @types/qrcode@^1.5.5, @types/react@^18.3.12, @types/react-dom@^18.3.1, typescript@^5.6.3 (+19 more)

### Community 52 - "test_express_lane.py"
Cohesion: 0.09
Nodes (26): build_nightly_worklists(), run_build_nightly_worklists(), run_missed_anc_watchdog(), run_sla_watchdog(), run_spawn_post_discharge_tasks(), _run_with_db(), sla_watchdog(), spawn_post_discharge_tasks() (+18 more)

### Community 53 - "RegisterPages.tsx"
Cohesion: 0.08
Nodes (47): phase3Client, MaternalTimelineCard(), MaternalTimelineCardProps, CHILD, ChildList(), CategoryId, useCategoryCounts(), ageInMonths() (+39 more)

### Community 54 - "identity/service.py"
Cohesion: 0.19
Nodes (14): BeneficiaryDetailNamedResponse, BeneficiaryDetailPseudonymisedResponse, BeneficiaryIdsBindRequest, BeneficiaryIdsBindResponse, BeneficiaryListResponse, BeneficiaryPhcConsentedResponse, BeneficiaryUpdateRequest, DpdpErasureRequestPayload (+6 more)

### Community 55 - "aww/service.py"
Cohesion: 0.30
Nodes (15): AdolescentAssessmentCreateRequest, AdolescentAssessmentResponse, AdolescentRegisterRequest, AwwRegistrationDecisionRequest, AwwRegistrationRequestItem, CentreStatusRequest, CentreStatusResponse, DailyTrackBatchRequest (+7 more)

### Community 56 - "CdpoMorePages.tsx"
Cohesion: 0.07
Nodes (58): computeCdpoIncentives(), createCdpoAwc(), createCdpoStaff(), createCdpoWatchAction(), decideCdpoIncentive(), getCdpoBlockSummary(), getCdpoWatchList(), getMaternalTimeline() (+50 more)

### Community 57 - "convergence.py"
Cohesion: 0.16
Nodes (17): AwcVisitRecord, _build_gadchiroli_convergence_inputs(), _build_ml_features_for_event(), _classify_high_risk_gap(), CrossPortalConvergenceResponse, CrossPortalDropoffAlert, CrossPortalReconcileRequest, detect_cross_portal_dropoffs() (+9 more)

### Community 58 - "ledger.py"
Cohesion: 0.12
Nodes (16): allowed_verification_paths_for(), _assert_child_qr_active(), assert_pending_handover(), decode_qr_metadata(), _derive_ack_fields(), encode_no_qr_marker(), is_demo_mock_sms(), _maybe_deduct_thr_stock() (+8 more)

### Community 59 - "environment"
Cohesion: 0.12
Nodes (17): environment, ABHA_HMAC_SALT, APP_DATABASE_URL, AUTH_STUB_MODE, AUTO_SEED_SANDBOXES, CORS_ORIGINS, DATABASE_URL, DEMO_TIME_WARP (+9 more)

### Community 60 - "qr.py"
Cohesion: 0.23
Nodes (13): hmac_household_phone(), ChildQrCard, compute_qr_sig8(), _fail_verify(), _get_qr_secret(), is_yymm_expired(), sign_child_card_qr(), sign_thr_batch_qr() (+5 more)

### Community 61 - "AsyncSession"
Cohesion: 0.12
Nodes (23): CategoryChangeItem, list_category_changes(), list_tenure_records(), migrate_beneficiary(), MigrateBeneficiaryRequest, MigrateBeneficiaryResponse, move_to_lactating(), MoveToLactatingRequest (+15 more)

### Community 62 - "CaseCloseRequest"
Cohesion: 0.07
Nodes (21): CaseDischargeService, _validate_measurement(), _validate_structured_proof(), has_text(), CaseCloseRequest, CaseDischargeRequest, CaseEscortRequest, CaseTriageRequest (+13 more)

### Community 63 - "queries.py"
Cohesion: 0.08
Nodes (25): get_active_phc_consent(), project_case_detail(), project_case_list_item(), _build_case_cursor_filter(), _case_scope_filters(), CaseQueryService, sam_nrc_open_case_filters(), CaseListResponse (+17 more)

### Community 64 - "pydantic"
Cohesion: 0.05
Nodes (31): effective_local_today(), BivAssessment, check_biv(), AwcQualityScoreResult, compute_awc_quality_scores(), _get_attr(), evaluate_measurement_quality(), QualityEvaluationResult (+23 more)

### Community 65 - "consent/service.py"
Cohesion: 0.14
Nodes (26): hash_consent_otp(), verify_consent_otp_hash(), consent_status(), get_consent_history(), initiate_otp(), initiate_revoke_otp(), offline_witness(), renew_consent() (+18 more)

### Community 67 - "HandoverEventResponse"
Cohesion: 0.18
Nodes (11): asha_cosign_handover(), confirm_handover_otp(), HandoverEventResponse, HandoverOtpConfirmRequest, 3.12 Anti-Ghost Dual-Party Ration Handovers (`/api/v1/handovers`) — QR-First + Yes/No Fallback, `GET /api/v1/handovers`, `GET /api/v1/handovers/kpi`, `POST /api/v1/handovers/asha-cosign` (+3 more)

### Community 68 - "VisitPages.tsx"
Cohesion: 0.08
Nodes (36): getDoNowChecklist(), CaseDetail, OnlinePill(), resources, FORM, OWNER, CloseCasePage(), check() (+28 more)

### Community 69 - "3.19 Tier 2 LightGBM + SHAP Priority Ranker (`/api/v1/ml`)"
Cohesion: 0.22
Nodes (9): 3.19 Tier 2 LightGBM + SHAP Priority Ranker (`/api/v1/ml`), `GET /api/v1/ml/evaluation-metrics`, `GET /api/v1/ml/model-info`, `POST /api/v1/ml/batch-score`, `POST /api/v1/ml/score`, `POST /api/v1/ml/toggle-mode`, MlEvaluationMetricsResponse, MlModelInfo (+1 more)

### Community 70 - "cases/router.py"
Cohesion: 0.09
Nodes (26): acknowledge_case(), acknowledge_escalation(), cases_status(), cdpo_status(), close_case(), cmam_exit_case(), discharge_case(), get_case_by_referral_code() (+18 more)

### Community 71 - "get_now"
Cohesion: 0.10
Nodes (25): spawn_post_discharge_tasks_for_case(), _validate_discharge_weight_plausibility(), validate_transition(), _resolve_role_owner(), CaseEvent, CaseRecord, MeasurementReadOnly, PostDischargeTask (+17 more)

### Community 72 - "log_audit_event"
Cohesion: 0.15
Nodes (9): AuthOtpStore, hash_auth_otp(), is_staging_master_otp_match(), send_otp_sms(), verify_auth_otp_hash(), OtpChallengeResponse, _normalize_phone(), _should_show_debug_otp() (+1 more)

### Community 73 - "compilerOptions"
Cohesion: 0.11
Nodes (18): compilerOptions, allowImportingTsExtensions, isolatedModules, jsx, lib, module, moduleResolution, noEmit (+10 more)

### Community 74 - "upload_media"
Cohesion: 0.16
Nodes (11): MediaObject, _decode_base64_payload(), get_media_bytes(), get_media_metadata(), _load_authorized_media(), media_status(), MediaMetadataResponse, _parse_optional_dt() (+3 more)

### Community 75 - "dependencies"
Cohesion: 0.12
Nodes (16): dependencies, html5-qrcode@^2.3.8, jspdf@^2.5.2, localforage@^1.10.0, qrcode@^1.5.4, react@^18.3.1, react-dom@^18.3.1, react-i18next@^15.4.0 (+8 more)

### Community 76 - "autoTranslate.ts"
Cohesion: 0.15
Nodes (18): PORTAL_STRINGS, ATTRIBUTES, column(), fixAttributes(), fixText(), ID_SOURCE, ID_TOKEN, ONLY_ID_OR_NUMBER (+10 more)

### Community 77 - "run_benchmark.py"
Cohesion: 0.12
Nodes (12): evaluate_longitudinal_trends(), LongitudinalTrendResult, PostDischargeContext, PriorClinicalVisit, load_longitudinal_priors(), LongitudinalPriors, persist_tier2_ml_mode(), _benchmark_clinical_and_latency() (+4 more)

### Community 78 - "set_system_rls_context"
Cohesion: 0.07
Nodes (42): reset_rate_limits(), set_system_rls_context(), _cleanup(), _cleanup(), _create_aww_user(), _dispose_db_pool_per_test(), _login(), test_daily_track_yes_is_locked_one_way() (+34 more)

### Community 80 - "Role"
Cohesion: 0.07
Nodes (56): AuthSession, SyncProcessedEvent, User, hash_mpin(), compute_phonetic_surname(), encrypt_pii(), Beneficiary, BeneficiaryPii (+48 more)

### Community 81 - "AncManagement.tsx"
Cohesion: 0.14
Nodes (25): PhcAncAlertItem, AncApiActionType, AncClearanceDraft, AncClearanceType, AncManagementList(), handleVitalsChange(), openStage1Editor(), openStage2Reassess() (+17 more)

### Community 82 - "analytics/router.py"
Cohesion: 0.31
Nodes (8): accountability_kpis(), analytics_status(), centre_scorecards(), district_summary(), nfhs_benchmarks(), random_audit_sample(), supply_forecast(), supply_forecast_suppressed()

### Community 83 - "PoshanSetu"
Cohesion: 0.05
Nodes (37): rewrites, 1. Start the Full Stack in One Command, 2. Common Docker Lifecycle Commands, 3. Local Sandbox Testing Credentials (`SB1`–`SB4`), 7 Operational Roles & Multi-Tenant Geographic Scope, Backend (`pytest`), Backend (Python `.venv`), Cloud Deployment Overview (+29 more)

### Community 84 - "who_lms.py"
Cohesion: 0.09
Nodes (20): quality_status(), who_lms_bundle(), adjust_height_for_posture(), calculate_who_zscores(), compute_lms_zscore(), get_compressed_lms_bundle(), _interpolate_lenhei_lms(), _load_csv_rows() (+12 more)

### Community 85 - "phase4Client.ts"
Cohesion: 0.05
Nodes (71): asRecord(), awcs, currentFreezeState(), currentMonth, ensureIncentives(), handlePhase4Mock(), immunizationRecords, incentives (+63 more)

### Community 86 - "suppress_table_rows"
Cohesion: 0.27
Nodes (5): apply_geo_suppression(), suppress_1d_counts(), suppress_dict_counts(), suppress_table_rows(), test_small_cell_1d_and_2d_suppression_prevents_back_calculation()

### Community 87 - "audit_stub.py"
Cohesion: 0.10
Nodes (23): verify_audit_chain(), SecurityIncident, build_ndgfp_export(), audit_status(), audit_verify(), create_incident(), get_validation_report(), _incident_district_filter() (+15 more)

### Community 88 - "BlockSupplyForecast"
Cohesion: 0.20
Nodes (6): BlockSupplyForecast, build_block_supply_forecast(), compute_supply_forecast(), SupplyItemSnapshot, suppress_supply_forecasts(), test_supply_forecast_single_source_of_truth_thresholds_and_labels()

### Community 89 - "toDateKey"
Cohesion: 0.23
Nodes (18): getBeneficiaryImmunizations(), seedImmunizationSchedule(), upsertImmunizationRecord(), addDaysToIso(), buildSynthesizedChildSchedule(), formatDueDisplay(), ImmunizationPanel(), refresh() (+10 more)

### Community 90 - "quality/tasks.py"
Cohesion: 0.16
Nodes (10): compute_nightly_awc_quality_scores(), run_nightly_quality_analytics(), _run_with_db(), _cleanup_audit_records(), test_module1_reference_files_and_live_seeded_database(), test_module2_live_ingestion_messy_csv_idempotency_bulk_and_fhir(), test_module3_nightly_quality_analytics_celery_task(), test_module3_quality_guardian_endpoints_and_live_centre_analytics() (+2 more)

### Community 91 - ".submit_ack"
Cohesion: 0.20
Nodes (5): get_public_ack_prompt(), submit_public_ack(), HandoverAckSubmitRequest, HandoverAckSubmitResponse, HandoverAckViewResponse

### Community 92 - "decrypt_pii"
Cohesion: 0.22
Nodes (4): build_member_qr_payload_map(), collect_household_links(), decrypt_pii(), _get_fernet()

### Community 93 - "3.22 District Analytics & Supply Forecast (`/api/v1/analytics`)"
Cohesion: 0.20
Nodes (10): 3.22 District Analytics & Supply Forecast (`/api/v1/analytics`), `GET /api/v1/analytics/cross-portal-dropoffs`, `GET /api/v1/analytics/district-summary`, `GET /api/v1/analytics/nfhs-benchmarks`, `GET /api/v1/analytics/random-audit-sample`, `GET /api/v1/analytics/supply-forecast`, `GET /api/v1/analytics/supply-forecast/suppressed`, `POST /api/v1/analytics/cross-portal-dropoffs/reconcile` (+2 more)

### Community 94 - "IdentityMintRequest"
Cohesion: 0.18
Nodes (7): IdentityMintRequest, 1.1 Local Development Server, 1.2 Authentication Modes, 1.3 Role-Based Payload Differences & HTTP Error Cheat Sheet, 1. Quickstart, Base URL & Authentication Rules, Role-Based Data Shaping Rules (`view` Discriminator Unions), Structured Error Format & HTTP Error Codes Cheat Sheet

### Community 95 - "useHold"
Cohesion: 0.31
Nodes (9): installGlobalButtonHaptics(), vibrateConfirm(), vibrateHoldStep(), vibrateTap(), useHold(), keyDown(), keyUp(), start() (+1 more)

### Community 96 - "client.ts"
Cohesion: 0.05
Nodes (57): API_MODE, ApiClientConfig, ApiError, ApiErrorOptions, ApiMode, DEFAULT_CONFIG, InternalRequestOptions, KnownHttpErrorStatus (+49 more)

### Community 97 - "layout.tsx"
Cohesion: 0.03
Nodes (109): apiClient, AshaVisitApiItem, CaseListResponse, CaseWorklistItem, ConsentGrantsPayload, ConsentHistoryResponse, HandoverEvent, HandoverInitiateResponse (+101 more)

### Community 98 - "services"
Cohesion: 0.22
Nodes (8): depends_on, ports, image, services, frontend, redis, volumes, postgres_data

### Community 100 - "enums.py"
Cohesion: 0.04
Nodes (84): _is_express_lane_eligible(), _load_awc_hierarchy_map(), _resolve_org_scope(), BlockTriageState, ShadowAlertLog, apply_express_lane_routing(), _cap_key(), check_or_trigger_batch_triage() (+76 more)

### Community 101 - "args"
Cohesion: 0.25
Nodes (9): VITE_API_BASE_URL, VITE_API_MODE, VITE_ENV, VITE_USE_MOCKS, build, args, context, dockerfile (+1 more)

### Community 102 - "aww/models.py"
Cohesion: 0.27
Nodes (4): AdolescentAssessment, AwcDailyStatus, AwcDailyTrack, HomeVisit

### Community 103 - "sqlalchemy_ext_asyncio"
Cohesion: 0.12
Nodes (12): DigestFlushResponse, DigestGroupSummary, flush_queued_digests(), _format_id_list(), render_digest_summary(), flush_digest_notifications(), FlushDigestRequest, NotificationWebhookPayload (+4 more)

### Community 104 - "scripts"
Cohesion: 0.40
Nodes (5): scripts, build, dev, test, typecheck

### Community 105 - "DaySheet"
Cohesion: 0.24
Nodes (6): HoldCircle(), DaySheet(), goTo(), markButton(), save(), setChildMark()

### Community 107 - "backend"
Cohesion: 0.29
Nodes (7): depends_on, ports, postgres, redis, condition, condition, backend

### Community 108 - "postgres"
Cohesion: 0.29
Nodes (7): POSTGRES_DB, POSTGRES_PASSWORD, POSTGRES_USER, environment, image, volumes, postgres

### Community 109 - "healthcheck"
Cohesion: 0.43
Nodes (7): interval, retries, start_period, test, timeout, healthcheck, healthcheck

### Community 110 - "PoshanSetu — Complete Frontend API Contract & Integration Audit"
Cohesion: 0.25
Nodes (7): 2. Portal-to-Endpoint Quick Index, 4.1 Locked Backend String Enums (`backend/app/shared/enums.py`), 4.2 End-to-End Call Recipes (5 Storyboard Flows), 4. Locked Enums & End-to-End Storyboard Flow Recipes, 5.2 Exact Mock Routing & Complete Fixtures (`frontend/src/api/mocks/index.ts`), 5. Frontend Contract Drift Audit — Zero Unresolved Drift (`frontend/src/api/` vs Live Backend), PoshanSetu — Complete Frontend API Contract & Integration Audit

### Community 111 - "NotificationDispatcherProtocol"
Cohesion: 0.15
Nodes (7): HandoverAckService, HandoverLedgerService, HandoverOtpStore, NotificationDispatcherProtocol, test_section4_former_500_paths_and_input_validation_bounds(), test_section5_cursor_pagination_role_views_splits_and_pinned_deps(), test_section5_observability_health_ml_and_production_mode()

### Community 114 - "district_summary.py"
Cohesion: 0.40
Nodes (3): compute_district_summary(), DistrictSummaryKPI, test_district_summary_and_supply_forecast()

### Community 119 - "train_and_save_tier2_models"
Cohesion: 0.17
Nodes (9): extract_features_from_history(), is_monsoon_month(), _compute_file_sha256(), load_or_train_tier2_bundle(), _sha256_sidecar_path(), _sigmoid(), train_and_save_tier2_models(), _iter_dev_b_python_files() (+1 more)

### Community 127 - "create_access_token"
Cohesion: 0.29
Nodes (5): create_access_token(), decode_access_token(), _get_jwt_secret(), _dep(), resolve_principal_from_headers()

### Community 145 - "notification_delivery_webhook"
Cohesion: 0.24
Nodes (4): dispatch_safe_notification(), mock_sms_outbox_list(), notification_delivery_webhook(), webhooks_status()

### Community 147 - "IdentityService"
Cohesion: 0.12
Nodes (7): get_active_phc_consent_map(), hmac_aadhaar(), hmac_abha(), mask_aadhaar_last4(), mask_abha_display(), IdentityService, _validate_mint_scope()

## Knowledge Gaps
- **32 thin communities (<3 nodes) omitted from report** — run `graphify query` to explore isolated nodes.

## Suggested Questions
_Questions this graph is uniquely positioned to answer:_

- **Why does `PoshanSetu — Complete Frontend API Contract & Integration Audit` connect `PoshanSetu — Complete Frontend API Contract & Integration Audit` to `3. Complete Endpoint Reference (All 102 Paths / 103 Operations)`, `IdentityMintRequest`?**
  _High betweenness centrality (0.289) - this node is a cross-community bridge._
- **Are the 2 inferred relationships involving `get_now()` (e.g. with ``GET /health`` and `Core Engineering Invariants (5 Golden Rules)`) actually correct?**
  _`get_now()` has 2 INFERRED edges - model-reasoned connections that need verification._
- **Should `Role` be split into smaller, more focused modules?**
  _Cohesion score 0.08491508491508491 - nodes in this community are weakly interconnected._
- **Why does `3. Complete Endpoint Reference (All 102 Paths / 103 Operations)` connect `3. Complete Endpoint Reference (All 102 Paths / 103 Operations)` to `consent/service.py`, `HandoverEventResponse`, `enums.py`, `3.19 Tier 2 LightGBM + SHAP Priority Ranker (`/api/v1/ml`)`, `demo/service.py`, `auth/service.py`, `PoshanSetu — Complete Frontend API Contract & Integration Audit`, `HandoverService`, `cases/schemas.py`, `splink_router.py`, `pipeline.py`, `3.22 District Analytics & Supply Forecast (`/api/v1/analytics`)`, `CaseCloseRequest`?**
  _High betweenness centrality (0.260) - this node is a cross-community bridge._
- **Are the 3 inferred relationships involving `apply_rls_context()` (e.g. with `auth_stub.py` and ``GET /api/v1/cases``) actually correct?**
  _`apply_rls_context()` has 3 INFERRED edges - model-reasoned connections that need verification._
- **Should `get_settings` be split into smaller, more focused modules?**
  _Cohesion score 0.07373271889400922 - nodes in this community are weakly interconnected._
- **Why does `get_now()` connect `get_now` to `Role`, `test_hour0_contract.py`, `get_settings`, `test_handovers.py`, `asha/router.py`, `stock/service.py`, `demo/service.py`, `seed_gadchiroli.py`, `HandoverService`, `apply_rls_context`, `immunizations/service.py`, `IdentityService`, `sqlalchemy`, `notification_delivery_webhook`, `dispatcher.py`, `3. Complete Endpoint Reference (All 102 Paths / 103 Operations)`, `get_now`, `splink_router.py`, `pipeline.py`, `test_phase4_voice_notif_analytics.py`, `test_security_remediation_c1_c7.py`, `get_redis_client`, `test_ml_ranker.py`, `auth/service.py`, `analytics/live_queries.py`, `cases/schemas.py`, `beneficiary/service.py`, `test_express_lane.py`, `identity/service.py`, `aww/service.py`, `convergence.py`, `ledger.py`, `qr.py`, `AsyncSession`, `CaseCloseRequest`, `queries.py`, `pydantic`, `consent/service.py`, `HandoverEventResponse`, `log_audit_event`, `upload_media`, `set_system_rls_context`, `Role`, `PoshanSetu`, `audit_stub.py`, `quality/tasks.py`, `.submit_ack`, `decrypt_pii`, `IdentityMintRequest`, `enums.py`, `sqlalchemy_ext_asyncio`, `district_summary.py`, `_get_ulca_pipeline_config`, `train_and_save_tier2_models`, `create_access_token`?**
  _High betweenness centrality (0.125) - this node is a cross-community bridge._