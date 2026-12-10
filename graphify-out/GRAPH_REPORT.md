# Graph Report - PoshanSetu  (2026-12-11)

## Corpus Check
- 358 files · ~403,608 words
- Verdict: corpus is large enough that graph structure adds value.
- Unclassified: 33 file(s) not represented in the graph (top: (none) 16, .csv 11, .example 2)

## Summary
- 4446 nodes · 18621 edges · 149 communities (107 shown, 42 thin omitted)
- Extraction: 94% EXTRACTED · 6% INFERRED · 0% AMBIGUOUS · INFERRED: 1101 edges (avg confidence: 0.93)
- Token cost: 0 input · 0 output

## Graph Freshness
- Built from commit: `6881ab24`
- Run `git rev-parse HEAD` and compare to check if the graph is stale.
- Run `graphify update .` after code changes (no API cost).

## Community Hubs (Navigation)
- ImmunizationUpsertInput
- apply_rls_context
- get_settings
- uuid
- asha/router.py
- types.ts
- oversight/router.py
- demo/router.py
- MorePages.tsx
- CitizenPages.tsx
- 3. Complete Endpoint Reference (All 102 Paths / 103 Operations)
- .update_beneficiary
- parsers.py
- aww/service.py
- seed_gadchiroli.py
- getMockFixture
- triage_controls.py
- analytics/live_queries.py
- immunizations/service.py
- hmac
- sqlalchemy
- phase3Client.ts
- toDateKey
- qs
- Role
- _resolve_checklist_context
- splink_engine.py
- mocks/index.ts
- pipeline.py
- App.tsx
- Icon
- stock/service.py
- Main
- .record_remeasure_measurement_dto
- lgd_registry.py
- phase4Client.ts
- dispatcher.py
- HandoverService
- splink_engine.py
- PoshanApiClient
- qr.py
- portalState.ts
- parser.py
- get_now
- test_ml_ranker.py
- auth/service.py
- ingestion/router.py
- Settings
- train_and_save_tier2_models
- log_audit_event
- beneficiary/service.py
- package.json
- analytics/router.py
- layout.tsx
- ledger.py
- IdentityMintRequest
- requestError
- convergence.py
- .initiate_handover
- environment
- DoNowChecklistCard.tsx
- AsyncSession
- 3.8 Case Management & Strict FSM (`/api/v1/cases`)
- notification_delivery_webhook
- pydantic
- _validate_child_qr_choice
- GrowthTrajectoryCard.tsx
- HandoverEventResponse
- HandoverOtpStore
- 5.3 Strict TypeScript Model Sync (`frontend/src/api/types.ts`)
- CaseService
- mask_abha_display
- decrypt_pii
- compilerOptions
- upload_media
- dependencies
- autoTranslate.ts
- 3.5 Splink Record Linkage & Deduplication (`/api/v1/splink`)
- .submit_ack
- i18n/index.ts
- test_section5_cursor_pagination_role_views_splits_and_pinned_deps
- AncManagement.tsx
- buildMockSupplyForecast
- services
- quality/router.py
- phase4Mocks.ts
- test_suppression.py
- governance/router.py
- 3.13 Public Zero-PII 1-Tap Handover Acknowledgment (`/api/v1/ack`)
- 3.4 Identity Vault & Beneficiary Lookup (`/api/v1/identity`)
- createSecurityIncident
- handovers/router.py
- create_access_token
- 3.22 District Analytics & Supply Forecast (`/api/v1/analytics`)
- recordMaternalExit
- useHold
- updateSecurityIncident
- RationPages.tsx
- services
- main.py
- test_dev_b_spec_audit.py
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
- _dispose_db_pool
- _dispose_db_pool
- start.sh
- clinical/router.py
- AuditLog
- README.md
- vercel.json
- ExtraPages.tsx
- supply_forecast.py
- notification_delivery_webhook
- test_module6_voice_httpx_mock_and_notifications_mock_outbox
- set_system_rls_context
- flush_queued_digests
- _predict_probs_and_shap
- run_flush_notification_digests
- cdpo/schemas.py
- cases/tasks.py
- 3.17 Anthropometric Quality Guardian (`/api/v1/quality`)

## God Nodes (most connected - your core abstractions)
1. `get_now()` - 259 edges
2. `set_system_rls_context()` - 227 edges
3. `log_audit_event()` - 170 edges
4. `Role` - 160 edges
5. `apply_rls_context()` - 148 edges
6. `Icon()` - 133 edges
7. `Header()` - 117 edges
8. `LanguageSelect()` - 117 edges
9. `post()` - 115 edges
10. `Principal` - 107 edges

## Surprising Connections (you probably didn't know these)
- ``POST /api/v1/cases/{case_id}/close`` --references--> `CaseCloseRequest`  [INFERRED]
  docs/FRONTEND_API_CONTRACT.md → backend/app/cases/schemas.py
- ``POST /api/v1/cdpo/batch-triage`` --references--> `BatchTriageToggleRequest`  [INFERRED]
  docs/FRONTEND_API_CONTRACT.md → backend/app/cases/schemas.py
- ``POST /api/v1/cdpo/shadow-mode`` --references--> `ShadowModeToggleRequest`  [INFERRED]
  docs/FRONTEND_API_CONTRACT.md → backend/app/cases/schemas.py
- `Role-Based Data Shaping Rules (`view` Discriminator Unions)` --references--> `ConsentGrant`  [INFERRED]
  docs/FRONTEND_API_CONTRACT.md → backend/app/identity/models.py
- ``POST /api/v1/webhooks/dispatch-safe`` --references--> `SafeNotificationPayload`  [INFERRED]
  docs/FRONTEND_API_CONTRACT.md → backend/app/notifications/dispatcher.py

## Import Cycles
- None detected.

## Communities (149 total, 42 thin omitted)

### Community 1 - "apply_rls_context"
Cohesion: 0.12
Nodes (38): IncentiveApproval, _action_response(), _approval_response(), _awc_response(), get_awcs(), get_block_summary(), get_incentives(), get_staff() (+30 more)

### Community 2 - "get_settings"
Cohesion: 0.08
Nodes (24): OtpChallenge, AuthOtpStore, consume_db_otp_challenge(), load_db_otp_challenge(), persist_db_otp_challenge(), _write(), record_db_otp_failed_attempt(), OtpStore (+16 more)

### Community 3 - "uuid"
Cohesion: 0.05
Nodes (33): _has_rapid_offline_burst(), _resolve_supervisor_for_aww(), run_handover_anticollusion_check(), _check_and_record_routine_cap(), get_local_demo_outbox(), LiveNotificationDispatcher, render_and_dispatch_notification(), _render_dto_body() (+25 more)

### Community 4 - "asha/router.py"
Cohesion: 0.14
Nodes (23): FrontlineFlag, acknowledge_frontline_flag(), asha_status(), AshaVisitCompleteRequest, AshaVisitCreateRequest, AshaVisitResponse, CommunityMuacRequest, CommunityMuacResponse (+15 more)

### Community 5 - "types.ts"
Cohesion: 0.02
Nodes (100): `POST /api/v1/webhooks/notifications`, AcknowledgementAssuranceLevel, AncInterventionHistoryItem, AntiCollusionIndicator, AntiCollusionIndicatorCode, AppetiteTestResponse, AuditVerifyResult, AwcVisitRecord (+92 more)

### Community 6 - "oversight/router.py"
Cohesion: 0.12
Nodes (26): create_centre_visit(), create_worker_task(), list_centre_visits(), list_centre_workers(), list_fraud_alerts(), list_oversight_grievances(), list_worker_tasks(), mark_worker_task_done() (+18 more)

### Community 7 - "demo/router.py"
Cohesion: 0.15
Nodes (17): demo_status(), reset_demo(), switch_role(), time_warp(), DemoResetResponse, DemoSwitchRoleRequest, DemoSwitchRoleResponse, DemoTimeWarpRequest (+9 more)

### Community 8 - "MorePages.tsx"
Cohesion: 0.08
Nodes (42): HELP_STEPS, helpTopic(), previousPath(), visited, countAllPendingOutboxItems(), discardOutboxItem(), enqueue(), finish() (+34 more)

### Community 9 - "CitizenPages.tsx"
Cohesion: 0.05
Nodes (74): ActiveOtpCard(), formatCountdown(), formatOtpCode(), otpPurposeText(), useSettings(), hideBroken(), LangCode(), LanguagePill() (+66 more)

### Community 10 - "3. Complete Endpoint Reference (All 102 Paths / 103 Operations)"
Cohesion: 0.09
Nodes (22): 3.10 CDPO Triage Circuit Breakers (`/api/v1/cdpo`), 3.14 Audit Hash-Chain Verification (`/api/v1/audit`), 3.15 Governance & NDGFP Open Data Export (`/api/v1/governance`), 3.1 System Health (`/health`), 3.20 Bhashini Multilingual Voice Triage (`/api/v1/voice`), 3.24 Module Readiness Probes (`22` `/*/status` Endpoints), 3.3 Offline Sync Outbox (`/api/v1/sync`), 3.7 FHIR R4/R4B Clinical Interoperability (`/api/v1/fhir`) (+14 more)

### Community 11 - ".update_beneficiary"
Cohesion: 0.15
Nodes (7): get_beneficiary_detail(), list_beneficiaries(), update_beneficiary(), BeneficiaryDetailPseudonymisedResponse, BeneficiaryListResponse, BeneficiaryUpdateRequest, project_beneficiary_detail()

### Community 12 - "parsers.py"
Cohesion: 0.10
Nodes (25): _awc_lookup(), _normalize_row_dict(), _parse_bool(), _parse_date(), _parse_migration_and_school(), _parse_optional_bool(), _parse_optional_date(), _parse_optional_datetime() (+17 more)

### Community 13 - "aww/service.py"
Cohesion: 0.13
Nodes (33): approve_registration_request(), create_home_visit(), get_centre_status(), get_daily_track(), list_home_visits(), list_registration_requests(), list_women_and_adolescents(), record_adolescent_assessment() (+25 more)

### Community 14 - "seed_gadchiroli.py"
Cohesion: 0.07
Nodes (27): _interpolate_lenhei_lms(), BeneficiaryMintDTO, MintedBeneficiaryResult, ResolvedContactDTO, StubIdentityMinter, _chunked_execute(), _derive_measurement_eval(), generate_gadchiroli_dataset() (+19 more)

### Community 15 - "getMockFixture"
Cohesion: 0.08
Nodes (37): ackMockGiven(), buildPostDischargeTimeline(), changeMockCase(), defaultConsentsMap(), getLiveMockCases(), getMockFixture(), givenToHandover(), grantMockConsent() (+29 more)

### Community 16 - "triage_controls.py"
Cohesion: 0.12
Nodes (19): _is_express_lane_eligible(), _resolve_org_scope(), apply_express_lane_routing(), _cap_key(), check_or_trigger_batch_triage(), get_mo_daily_cap_limit(), get_mo_urgent_cap_count(), increment_mo_urgent_cap() (+11 more)

### Community 17 - "analytics/live_queries.py"
Cohesion: 0.18
Nodes (10): _child_min_dob(), _parse_flags(), _prepare_scope(), query_accountability_kpis(), query_centre_scorecards(), query_live_district_summary(), query_live_supply_forecast(), query_nfhs_benchmarks() (+2 more)

### Community 18 - "immunizations/service.py"
Cohesion: 0.23
Nodes (13): get_beneficiary_immunizations(), get_due_immunizations(), get_schedule_defaults(), post_immunization_record(), post_seed_schedule(), beneficiary_records(), due_records(), _get_authorized_beneficiary() (+5 more)

### Community 19 - "hmac"
Cohesion: 0.13
Nodes (27): hash_consent_otp(), verify_consent_otp_hash(), consent_status(), get_consent_history(), initiate_otp(), initiate_revoke_otp(), offline_witness(), renew_consent() (+19 more)

### Community 20 - "sqlalchemy"
Cohesion: 0.05
Nodes (37): upgrade(), upgrade(), upgrade(), upgrade(), upgrade(), upgrade(), upgrade(), AshaVisit (+29 more)

### Community 21 - "phase3Client.ts"
Cohesion: 0.06
Nodes (61): handlePhase3Mock(), MOCK_LOW_STOCK_THRESHOLDS, MOCK_STOCK_DISPLAY_NAMES, MockActiveOtpEntry, mockActiveOtps, mockCentreStatus, mockDailyChildren, mockFraudAlerts (+53 more)

### Community 22 - "toDateKey"
Cohesion: 0.09
Nodes (40): getBeneficiaryImmunizations(), seedImmunizationSchedule(), upsertImmunizationRecord(), MaternalTimelineCard(), MaternalTimelineCardProps, toDateKey(), ActiveBeneficiaryOption, IncomingProfile (+32 more)

### Community 23 - "qs"
Cohesion: 0.15
Nodes (14): computeCdpoIncentives(), decideCdpoIncentive(), getCdpoBlockSummary(), getMaternalTimeline(), listCdpoIncentives(), listCdpoSyncLogs(), listCdpoVisitLogs(), listDueImmunizations() (+6 more)

### Community 24 - "Role"
Cohesion: 0.08
Nodes (62): AuthSession, SyncProcessedEvent, User, hash_mpin(), BlockTriageState, CaseEvent, CaseRecord, MeasurementReadOnly (+54 more)

### Community 25 - "_resolve_checklist_context"
Cohesion: 0.15
Nodes (13): _add_unique(), _assert_scope(), build_do_now_checklist(), DoNowChecklistItem, DoNowChecklistResponse, get_beneficiary_do_now_checklist(), get_case_do_now_checklist(), _resolve_checklist_context() (+5 more)

### Community 26 - "splink_engine.py"
Cohesion: 0.17
Nodes (10): MotherChildLinkResultItem, _cascade_beneficiary_references(), _first_token(), link_mother_child_records(), _create_link(), _normalize_text(), run_splink_linkage(), _scope_filter_beneficiaries() (+2 more)

### Community 27 - "mocks/index.ts"
Cohesion: 0.03
Nodes (84): ASSURANCE, buildSectorSample(), CHILD_NAMES, ConsentChoices, day(), iso(), MOCK_APPETITE_TEST, MOCK_AUDIT_VERIFY (+76 more)

### Community 28 - "pipeline.py"
Cohesion: 0.08
Nodes (39): CaseIntakeService, FhirRchParser, IdentityService, compute_row_sha256(), InMemoryFingerprintRegistry, _normalize_value(), _child_canonical_fields(), _fhir_immunization_vaccine_code() (+31 more)

### Community 29 - "App.tsx"
Cohesion: 0.06
Nodes (73): App(), ArrivalRoute(), CaseRoute(), EVERYONE, FRONTLINE, InboxRoute(), Loading(), RoleOnly() (+65 more)

### Community 30 - "Icon"
Cohesion: 0.05
Nodes (117): getAccountabilityKpis(), getSystemValidationReport(), HandoverListResponse, QualityScoreRow, HomePage(), usePrincipal(), Tag(), Icon() (+109 more)

### Community 31 - "stock/service.py"
Cohesion: 0.17
Nodes (20): StockItemType, create_stock_order(), get_stock_summary(), receive_stock_order(), record_stock_count(), record_stock_intake(), LowStockAlert, StockCountRequest (+12 more)

### Community 32 - "Main"
Cohesion: 0.03
Nodes (187): API_MODE, saveDoctorTriage(), usePortalState(), listCdpoAwcs(), AshaVisitApiItem, BeneficiaryDetailNamedResponse, BeneficiaryDetailResponse, CaseDetail (+179 more)

### Community 33 - ".record_remeasure_measurement_dto"
Cohesion: 0.15
Nodes (5): persist_tier2_ml_mode(), sync_tier2_ml_mode_from_db(), MlToggleModeRequest, toggle_ml_mode(), set_tier2_mode()

### Community 34 - "lgd_registry.py"
Cohesion: 0.43
Nodes (4): get_awc_hierarchy(), get_lgd_hierarchy_map(), LgdAwcEntry, validate_mint_lgd_hierarchy()

### Community 35 - "phase4Client.ts"
Cohesion: 0.10
Nodes (30): QueryValue, AccountabilityKpisResponse, AwcCreateInput, AwcDirectoryItem, AwcUpdateInput, BeneficiaryImmunizationsResponse, CdpoBlockSummary, CdpoStaffCreateInput (+22 more)

### Community 36 - "dispatcher.py"
Cohesion: 0.13
Nodes (16): list_notification_templates(), webhooks_status(), _extract_ulca_endpoint(), _get_ulca_pipeline_config(), run_voice_triage(), _normalize_spoken_numbers(), parse_clinical_voice(), _parse_int_token() (+8 more)

### Community 37 - "HandoverService"
Cohesion: 0.23
Nodes (12): QrService, HandoverInitiateRequest, HandoverInitiateResponse, QrBatchSignRequest, QrBatchSignResponse, QrChildCardSignRequest, QrChildCardSignResponse, HandoverService (+4 more)

### Community 38 - "splink_engine.py"
Cohesion: 0.15
Nodes (17): BeneficiaryDetailNamedResponse, BeneficiaryPhcConsentedResponse, _require_view_in_schema(), SplinkAutoMergeItem, SplinkQueueCreatedItem, SplinkQueuePseudonymisedItem, SplinkQueueResponse, SplinkQueueSupervisorItem (+9 more)

### Community 39 - "PoshanApiClient"
Cohesion: 0.08
Nodes (10): 5.1 Transport, Auth Lifecycle & HTTP Client Fixes (`frontend/src/api/client.ts`), clearPersistedAuthState(), deviceIdFor(), isDemoFrontendEnv(), PoshanApiClient, failed(), shiftSampleDates(), shift() (+2 more)

### Community 40 - "qr.py"
Cohesion: 0.34
Nodes (11): compute_qr_sig8(), _fail_verify(), _get_qr_secret(), is_yymm_expired(), sign_child_card_qr(), sign_thr_batch_qr(), _validate_token_part(), validate_yymm() (+3 more)

### Community 41 - "portalState.ts"
Cohesion: 0.09
Nodes (32): addAwwNewCaseFlag(), addCommunityMuac(), AshaScheduledVisit, AwwNewCaseFlag, CommunityMuacRecord, completeAshaVisit(), ComplicationKey, CounterReferralNote (+24 more)

### Community 42 - "parser.py"
Cohesion: 0.14
Nodes (14): _extract_awc_id(), _extract_codes(), _extract_patient_name(), _extract_source_ref(), _get_bucket(), _match_subject_key(), _parse_date(), _weight_to_kg() (+6 more)

### Community 43 - "get_now"
Cohesion: 0.09
Nodes (26): build_discharge_bundle(), _build_loinc_observation(), _build_patient_resource(), build_referral_bundle(), _build_zscore_components(), _map_fhir_gender(), FhirService, AbhaToken (+18 more)

### Community 44 - "test_ml_ranker.py"
Cohesion: 0.11
Nodes (26): ChildMlFeatures, map_shap_drivers_to_actions(), ProtocolActionItem, batch_score_beneficiaries(), evaluation_metrics(), ml_status(), model_info(), score_beneficiary() (+18 more)

### Community 45 - "auth/service.py"
Cohesion: 0.07
Nodes (56): auth_status(), forgot_mpin_initiate(), initiate_mobile_update(), login(), logout(), me(), process_sync_outbox(), refresh() (+48 more)

### Community 46 - "ingestion/router.py"
Cohesion: 0.08
Nodes (24): _batch_scope_predicate(), get_ingestion_batch_receipt(), ingest_register_bulk_endpoint(), ingest_status(), list_ingestion_batches(), list_measurements(), measurements_status(), _receipt_from_batch_row() (+16 more)

### Community 47 - "Settings"
Cohesion: 0.11
Nodes (6): _cached_settings(), is_local_db_host(), normalize_async_database_url(), normalize_sync_database_url(), Settings, test_neon_url_ssl_cors_and_jwt_alias_normalization()

### Community 48 - "train_and_save_tier2_models"
Cohesion: 0.18
Nodes (8): estimate_distance_to_phc_km(), extract_features_from_history(), is_monsoon_month(), _compute_file_sha256(), load_or_train_tier2_bundle(), _sha256_sidecar_path(), _sigmoid(), train_and_save_tier2_models()

### Community 49 - "log_audit_event"
Cohesion: 0.06
Nodes (58): CaseDischargeService, _validate_measurement(), _validate_structured_proof(), spawn_post_discharge_tasks_for_case(), _validate_discharge_weight_plausibility(), validate_ownership_invariants(), validate_transition(), _resolve_role_owner() (+50 more)

### Community 50 - "beneficiary/service.py"
Cohesion: 0.06
Nodes (75): hash_auth_otp(), hash_phone_identifier(), is_staging_master_otp_match(), send_otp_sms(), verify_auth_otp_hash(), verify_mpin(), AuthorizedNominee, BeneficiaryKycFrs (+67 more)

### Community 51 - "package.json"
Cohesion: 0.10
Nodes (27): devDependencies, autoprefixer@^10.7.1, postcss@^8.5.34, tailwindcss@^3.4.17, @types/qrcode@^1.5.5, @types/react@^18.3.12, @types/react-dom@^18.3.1, typescript@^5.6.3 (+19 more)

### Community 52 - "analytics/router.py"
Cohesion: 0.23
Nodes (11): DistrictSummaryKPI, accountability_kpis(), analytics_status(), centre_scorecards(), cross_portal_dropoffs(), district_summary(), nfhs_benchmarks(), random_audit_sample() (+3 more)

### Community 53 - "layout.tsx"
Cohesion: 0.03
Nodes (144): ApiClientConfig, ApiError, ApiErrorOptions, ApiMode, DEFAULT_CONFIG, InternalRequestOptions, KnownHttpErrorStatus, SAMPLE_TODAY (+136 more)

### Community 54 - "ledger.py"
Cohesion: 0.20
Nodes (13): allowed_verification_paths_for(), _derive_ack_fields(), to_event_response(), AntiCollusionIndicatorSchema, BeneficiaryAckRecordSchema, HandoverAckSubmitResponse, HandoverAshaCosignRequest, HandoverKpiResponse (+5 more)

### Community 55 - "IdentityMintRequest"
Cohesion: 0.17
Nodes (8): BeneficiaryIdsBindRequest, IdentityMintRequest, 1.1 Local Development Server, 1.2 Authentication Modes, 1.3 Role-Based Payload Differences & HTTP Error Cheat Sheet, 1. Quickstart, Base URL & Authentication Rules, Role-Based Data Shaping Rules (`view` Discriminator Unions), Structured Error Format & HTTP Error Codes Cheat Sheet

### Community 56 - "requestError"
Cohesion: 0.15
Nodes (18): createCdpoAwc(), createCdpoStaff(), createCdpoWatchAction(), getCdpoWatchList(), listCdpoStaff(), listCdpoWatchActions(), resetCdpoStaffMpin(), updateCdpoAwc() (+10 more)

### Community 57 - "convergence.py"
Cohesion: 0.19
Nodes (15): AwcVisitRecord, _build_gadchiroli_convergence_inputs(), _build_ml_features_for_event(), _classify_high_risk_gap(), CrossPortalConvergenceResponse, CrossPortalDropoffAlert, CrossPortalReconcileRequest, detect_cross_portal_dropoffs() (+7 more)

### Community 58 - ".initiate_handover"
Cohesion: 0.15
Nodes (7): _assert_child_qr_active(), assert_pending_handover(), decode_qr_metadata(), encode_no_qr_marker(), HandoverLedgerService, is_demo_mock_sms(), _maybe_deduct_thr_stock()

### Community 59 - "environment"
Cohesion: 0.12
Nodes (17): environment, ABHA_HMAC_SALT, APP_DATABASE_URL, AUTH_STUB_MODE, AUTO_SEED_SANDBOXES, CORS_ORIGINS, DATABASE_URL, DEMO_TIME_WARP (+9 more)

### Community 60 - "DoNowChecklistCard.tsx"
Cohesion: 0.29
Nodes (9): getDoNowChecklist(), DoNowChecklistItem, DoNowChecklistResponse, badgeClasses(), DoNowChecklistCard(), toggleItem(), DoNowChecklistCardProps, formatSummary() (+1 more)

### Community 61 - "AsyncSession"
Cohesion: 0.12
Nodes (22): CategoryChangeItem, list_category_changes(), list_tenure_records(), migrate_beneficiary(), MigrateBeneficiaryRequest, MigrateBeneficiaryResponse, move_to_lactating(), MoveToLactatingRequest (+14 more)

### Community 62 - "3.8 Case Management & Strict FSM (`/api/v1/cases`)"
Cohesion: 0.18
Nodes (11): 3.8 Case Management & Strict FSM (`/api/v1/cases`), `GET /api/v1/cases`, `GET /api/v1/cases/{case_id}`, `GET /api/v1/cases/{case_id}/post-discharge-timeline`, `GET /api/v1/cases/{case_id}/referral-qr`, `POST /api/v1/cases/{case_id}/acknowledge`, `POST /api/v1/cases/{case_id}/close`, `POST /api/v1/cases/{case_id}/discharge` (+3 more)

### Community 64 - "pydantic"
Cohesion: 0.09
Nodes (24): BivAssessment, check_biv(), evaluate_measurement_quality(), QualityEvaluationResult, check_longitudinal(), LongitudinalAssessment, evaluate_quality(), compute_age_months() (+16 more)

### Community 66 - "GrowthTrajectoryCard.tsx"
Cohesion: 0.24
Nodes (14): MeasurementHistoryItem, computeVelocity(), formatShortDate(), GrowthTrajectoryCard(), renderMainChart(), renderWhzMiniStrip(), GrowthTrajectoryCardProps, MetricView (+6 more)

### Community 67 - "HandoverEventResponse"
Cohesion: 0.15
Nodes (12): asha_cosign_handover(), confirm_handover_otp(), offline_confirm_handover(), HandoverEventResponse, HandoverOtpConfirmRequest, 3.12 Anti-Ghost Dual-Party Ration Handovers (`/api/v1/handovers`) — QR-First + Yes/No Fallback, `GET /api/v1/handovers`, `GET /api/v1/handovers/kpi` (+4 more)

### Community 69 - "5.3 Strict TypeScript Model Sync (`frontend/src/api/types.ts`)"
Cohesion: 0.08
Nodes (25): 2. Portal-to-Endpoint Quick Index, 3.19 Tier 2 LightGBM + SHAP Priority Ranker (`/api/v1/ml`), 4.1 Locked Backend String Enums (`backend/app/shared/enums.py`), 4.2 End-to-End Call Recipes (5 Storyboard Flows), 4. Locked Enums & End-to-End Storyboard Flow Recipes, 5.2 Exact Mock Routing & Complete Fixtures (`frontend/src/api/mocks/index.ts`), 5.3 Strict TypeScript Model Sync (`frontend/src/api/types.ts`), 5. Frontend Contract Drift Audit — Zero Unresolved Drift (`frontend/src/api/` vs Live Backend) (+17 more)

### Community 70 - "CaseService"
Cohesion: 0.05
Nodes (26): acknowledge_case(), acknowledge_escalation(), cases_status(), cdpo_status(), close_case(), cmam_exit_case(), discharge_case(), get_case_by_referral_code() (+18 more)

### Community 72 - "decrypt_pii"
Cohesion: 0.15
Nodes (5): decrypt_pii(), _get_fernet(), derive_match_reasons(), project_splink_queue_item(), _sanitise_comparison_payload()

### Community 73 - "compilerOptions"
Cohesion: 0.11
Nodes (18): compilerOptions, allowImportingTsExtensions, isolatedModules, jsx, lib, module, moduleResolution, noEmit (+10 more)

### Community 74 - "upload_media"
Cohesion: 0.13
Nodes (11): MediaObject, _decode_base64_payload(), get_media_bytes(), get_media_metadata(), _load_authorized_media(), media_status(), MediaMetadataResponse, _parse_optional_dt() (+3 more)

### Community 75 - "dependencies"
Cohesion: 0.12
Nodes (16): dependencies, html5-qrcode@^2.3.8, jspdf@^2.5.2, localforage@^1.10.0, qrcode@^1.5.4, react@^18.3.1, react-dom@^18.3.1, react-i18next@^15.4.0 (+8 more)

### Community 76 - "autoTranslate.ts"
Cohesion: 0.18
Nodes (16): ATTRIBUTES, column(), fixAttributes(), fixText(), original, originalAttr, SKIP, startAutoTranslate() (+8 more)

### Community 77 - "3.5 Splink Record Linkage & Deduplication (`/api/v1/splink`)"
Cohesion: 0.50
Nodes (4): 3.5 Splink Record Linkage & Deduplication (`/api/v1/splink`), `GET /api/v1/splink/queue`, `POST /api/v1/splink/{review_id}/resolve`, `POST /api/v1/splink/run`

### Community 78 - ".submit_ack"
Cohesion: 0.22
Nodes (5): sha256_hex(), get_public_ack_prompt(), submit_public_ack(), HandoverAckSubmitRequest, HandoverAckViewResponse

### Community 81 - "AncManagement.tsx"
Cohesion: 0.13
Nodes (26): AncInterventionResponse, PhcAncAlertItem, AncApiActionType, AncClearanceDraft, AncClearanceType, AncManagementList(), handleVitalsChange(), openStage1Editor() (+18 more)

### Community 83 - "services"
Cohesion: 0.14
Nodes (13): generateValue, key, sync, value, services, buildCommand, envVars, healthCheckPath (+5 more)

### Community 84 - "quality/router.py"
Cohesion: 0.07
Nodes (24): AwcQualityScoreResult, query_live_awc_quality_scores(), _scoped_lgd_awcs(), get_awc_scores(), get_scale_drift_alerts(), quality_status(), who_lms_bundle(), adjust_height_for_posture() (+16 more)

### Community 85 - "phase4Mocks.ts"
Cohesion: 0.08
Nodes (29): asRecord(), awcs, currentFreezeState(), currentMonth, ensureIncentives(), handlePhase4Mock(), immunizationRecords, incentives (+21 more)

### Community 86 - "test_suppression.py"
Cohesion: 0.27
Nodes (5): apply_geo_suppression(), suppress_1d_counts(), suppress_dict_counts(), suppress_table_rows(), test_small_cell_1d_and_2d_suppression_prevents_back_calculation()

### Community 87 - "governance/router.py"
Cohesion: 0.11
Nodes (21): verify_audit_chain(), SecurityIncident, build_ndgfp_export(), audit_status(), audit_verify(), create_incident(), get_validation_report(), _incident_district_filter() (+13 more)

### Community 88 - "3.13 Public Zero-PII 1-Tap Handover Acknowledgment (`/api/v1/ack`)"
Cohesion: 0.67
Nodes (3): 3.13 Public Zero-PII 1-Tap Handover Acknowledgment (`/api/v1/ack`), `GET /api/v1/ack/{token}`, `POST /api/v1/ack/{token}`

### Community 89 - "3.4 Identity Vault & Beneficiary Lookup (`/api/v1/identity`)"
Cohesion: 0.67
Nodes (3): 3.4 Identity Vault & Beneficiary Lookup (`/api/v1/identity`), `GET /api/v1/identity/beneficiaries/{pseudonym_id}`, `POST /api/v1/identity/mint`

### Community 91 - "handovers/router.py"
Cohesion: 0.11
Nodes (9): ack_status(), get_handover_kpi(), handovers_status(), initiate_handover(), list_handovers(), qr_status(), sign_batch_qr_endpoint(), sign_child_card_qr_endpoint() (+1 more)

### Community 92 - "create_access_token"
Cohesion: 0.29
Nodes (5): create_access_token(), decode_access_token(), _get_jwt_secret(), _dep(), resolve_principal_from_headers()

### Community 93 - "3.22 District Analytics & Supply Forecast (`/api/v1/analytics`)"
Cohesion: 0.20
Nodes (10): 3.22 District Analytics & Supply Forecast (`/api/v1/analytics`), `GET /api/v1/analytics/cross-portal-dropoffs`, `GET /api/v1/analytics/district-summary`, `GET /api/v1/analytics/nfhs-benchmarks`, `GET /api/v1/analytics/random-audit-sample`, `GET /api/v1/analytics/supply-forecast`, `GET /api/v1/analytics/supply-forecast/suppressed`, `POST /api/v1/analytics/cross-portal-dropoffs/reconcile` (+2 more)

### Community 95 - "useHold"
Cohesion: 0.31
Nodes (9): installGlobalButtonHaptics(), vibrateConfirm(), vibrateHoldStep(), vibrateTap(), useHold(), keyDown(), keyUp(), start() (+1 more)

### Community 97 - "RationPages.tsx"
Cohesion: 0.10
Nodes (20): apiClient, HandoverStatus, QrChildCardSignResponse, loadVoices(), pickVoice(), SAMPLE, SignaturePad(), move() (+12 more)

### Community 98 - "services"
Cohesion: 0.22
Nodes (8): depends_on, ports, image, services, frontend, redis, volumes, postgres_data

### Community 99 - "main.py"
Cohesion: 0.06
Nodes (45): _is_weak_or_dev_secret(), require_demo_mode(), validate_runtime_security(), reset_rate_limits(), close_async_redis(), HandoverEvent, QrBatch, create_app() (+37 more)

### Community 100 - "test_dev_b_spec_audit.py"
Cohesion: 0.05
Nodes (43): ClinicalEvaluateApiRequest, ClinicalMeasurementRequest, effective_local_today(), evaluate_clinical_measurement(), evaluate_longitudinal_trends(), LongitudinalTrendResult, PostDischargeContext, PriorClinicalVisit (+35 more)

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

### Community 124 - "clinical/router.py"
Cohesion: 0.11
Nodes (16): _ensure_urgent_phc_case(), _load_awc_hierarchy_map(), build_maternal_timeline(), get_maternal_risk_carry_forward(), AncIntervention, AncInterventionRequest, AncInterventionResponse, AppetiteTestResponse (+8 more)

### Community 143 - "ExtraPages.tsx"
Cohesion: 0.05
Nodes (59): toggleVhsndMobilized(), AuthProvider(), DEFAULTS, Settings, SettingsContext, SettingsProvider(), SettingsValue, readJson() (+51 more)

### Community 144 - "supply_forecast.py"
Cohesion: 0.12
Nodes (11): compute_district_summary(), BlockSupplyForecast, build_block_supply_forecast(), compute_supply_forecast(), SupplyItemSnapshot, suppress_supply_forecasts(), compute_awc_quality_scores(), _get_attr() (+3 more)

### Community 145 - "notification_delivery_webhook"
Cohesion: 0.29
Nodes (6): FlushDigestRequest, NotificationWebhookPayload, 3.21 Notification Firewall, Digest Queue & Templates (`/api/v1/webhooks`, `/api/v1/notifications`), `GET /api/v1/webhooks/templates`, `POST /api/v1/notifications/flush-digest`, `POST /api/v1/webhooks/dispatch-safe`

### Community 146 - "test_module6_voice_httpx_mock_and_notifications_mock_outbox"
Cohesion: 0.10
Nodes (12): compute_nightly_awc_quality_scores(), run_nightly_quality_analytics(), _run_with_db(), _cleanup_audit_records(), _iter_dev_b_python_files(), test_golden_rules_1_2_3_5_static_invariants(), test_module1_reference_files_and_live_seeded_database(), test_module2_live_ingestion_messy_csv_idempotency_bulk_and_fhir() (+4 more)

### Community 147 - "set_system_rls_context"
Cohesion: 0.06
Nodes (52): BeneficiaryAuthAccount, HouseholdMember, active_consent_filters(), get_active_phc_consent_map(), has_active_phc_consent(), run_age_out_children_over_6y(), compute_phonetic_surname(), encrypt_pii() (+44 more)

### Community 150 - "flush_queued_digests"
Cohesion: 0.15
Nodes (8): DigestFlushResponse, DigestGroupSummary, flush_queued_digests(), _format_id_list(), render_digest_summary(), record_demo_outbox_preview(), flush_digest_notifications(), test_render_digest_summary_zero_pii_guard()

### Community 155 - "_predict_probs_and_shap"
Cohesion: 0.43
Nodes (4): _extract_positive_shap_matrix(), _extract_positive_shap_vector(), _get_explainers(), _predict_probs_and_shap()

### Community 156 - "run_flush_notification_digests"
Cohesion: 0.38
Nodes (3): flush_notification_digests(), run_flush_notification_digests(), _run_with_db()

### Community 158 - "cdpo/schemas.py"
Cohesion: 0.24
Nodes (7): AwcCreate, AwcUpdate, IncentiveDecision, MpinReset, StaffCreate, StaffUpdate, WatchActionCreate

### Community 159 - "cases/tasks.py"
Cohesion: 0.13
Nodes (15): build_nightly_worklists(), run_build_nightly_worklists(), run_missed_anc_watchdog(), run_sla_watchdog(), run_spawn_post_discharge_tasks(), _run_with_db(), sla_watchdog(), spawn_post_discharge_tasks() (+7 more)

### Community 164 - "3.17 Anthropometric Quality Guardian (`/api/v1/quality`)"
Cohesion: 0.50
Nodes (4): 3.17 Anthropometric Quality Guardian (`/api/v1/quality`), `GET /api/v1/quality/awc-scores`, `GET /api/v1/quality/scale-drift-alerts`, `GET /api/v1/quality/who-lms-bundle`

## Knowledge Gaps
- **42 thin communities (<3 nodes) omitted from report** — run `graphify query` to explore isolated nodes.

## Suggested Questions
_Questions this graph is uniquely positioned to answer:_

- **Why does `PoshanSetu — Complete Frontend API Contract & Integration Audit` connect `5.3 Strict TypeScript Model Sync (`frontend/src/api/types.ts`)` to `3. Complete Endpoint Reference (All 102 Paths / 103 Operations)`, `IdentityMintRequest`?**
  _High betweenness centrality (0.282) - this node is a cross-community bridge._
- **Are the 83 inferred relationships involving `Role` (e.g. with `query_live_cross_portal_dropoffs()` and `PrincipalWithPrefs`) actually correct?**
  _`Role` has 83 INFERRED edges - model-reasoned connections that need verification._
- **Should `apply_rls_context` be split into smaller, more focused modules?**
  _Cohesion score 0.12156862745098039 - nodes in this community are weakly interconnected._
- **Why does `3. Complete Endpoint Reference (All 102 Paths / 103 Operations)` connect `3. Complete Endpoint Reference (All 102 Paths / 103 Operations)` to `HandoverEventResponse`, `3.17 Anthropometric Quality Guardian (`/api/v1/quality`)`, `HandoverService`, `test_dev_b_spec_audit.py`, `5.3 Strict TypeScript Model Sync (`frontend/src/api/types.ts`)`, `demo/router.py`, `auth/service.py`, `3.5 Splink Record Linkage & Deduplication (`/api/v1/splink`)`, `notification_delivery_webhook`, `hmac`, `3.13 Public Zero-PII 1-Tap Handover Acknowledgment (`/api/v1/ack`)`, `3.4 Identity Vault & Beneficiary Lookup (`/api/v1/identity`)`, `pipeline.py`, `3.22 District Analytics & Supply Forecast (`/api/v1/analytics`)`, `3.8 Case Management & Strict FSM (`/api/v1/cases`)`?**
  _High betweenness centrality (0.266) - this node is a cross-community bridge._
- **Are the 3 inferred relationships involving `apply_rls_context()` (e.g. with `auth_stub.py` and ``GET /api/v1/cases``) actually correct?**
  _`apply_rls_context()` has 3 INFERRED edges - model-reasoned connections that need verification._
- **Should `get_settings` be split into smaller, more focused modules?**
  _Cohesion score 0.08141321044546851 - nodes in this community are weakly interconnected._
- **Why does `get_now()` connect `get_now` to `apply_rls_context`, `get_settings`, `uuid`, `asha/router.py`, `oversight/router.py`, `demo/router.py`, `3. Complete Endpoint Reference (All 102 Paths / 103 Operations)`, `.update_beneficiary`, `aww/service.py`, `seed_gadchiroli.py`, `supply_forecast.py`, `analytics/live_queries.py`, `immunizations/service.py`, `hmac`, `sqlalchemy`, `set_system_rls_context`, `flush_queued_digests`, `test_module6_voice_httpx_mock_and_notifications_mock_outbox`, `Role`, `_resolve_checklist_context`, `splink_engine.py`, `pipeline.py`, `cases/tasks.py`, `stock/service.py`, `.record_remeasure_measurement_dto`, `dispatcher.py`, `HandoverService`, `splink_engine.py`, `qr.py`, `test_ml_ranker.py`, `auth/service.py`, `train_and_save_tier2_models`, `log_audit_event`, `beneficiary/service.py`, `IdentityMintRequest`, `convergence.py`, `.initiate_handover`, `AsyncSession`, `notification_delivery_webhook`, `pydantic`, `HandoverOtpStore`, `upload_media`, `.submit_ack`, `quality/router.py`, `governance/router.py`, `create_access_token`, `main.py`, `test_dev_b_spec_audit.py`, `clinical/router.py`?**
  _High betweenness centrality (0.118) - this node is a cross-community bridge._