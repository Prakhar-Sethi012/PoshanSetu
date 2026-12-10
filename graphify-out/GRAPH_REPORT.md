# Graph Report - PoshanSetu  (2026-12-10)

## Corpus Check
- 356 files · ~396,248 words
- Verdict: corpus is large enough that graph structure adds value.
- Unclassified: 33 file(s) not represented in the graph (top: (none) 16, .csv 11, .example 2)

## Summary
- 4392 nodes · 18389 edges · 139 communities (101 shown, 38 thin omitted)
- Extraction: 93% EXTRACTED · 7% INFERRED · 0% AMBIGUOUS · INFERRED: 1205 edges (avg confidence: 0.93)
- Token cost: 0 input · 0 output

## Graph Freshness
- Built from commit: `72e647ec`
- Run `git rev-parse HEAD` and compare to check if the graph is stale.
- Run `graphify update .` after code changes (no API cost).

## Community Hubs (Navigation)
- client.ts
- apply_rls_context
- beneficiary/service.py
- test_hour0_contract.py
- asha/router.py
- types.ts
- oversight/router.py
- demo/service.py
- auth/schemas.py
- CitizenPages.tsx
- 3. Complete Endpoint Reference (All 102 Paths / 103 Operations)
- seed_gadchiroli.py
- parsers.py
- get_now
- CentreReportPages.tsx
- discharge.py
- MeasurePages.tsx
- analytics/router.py
- transitions.py
- get_now
- enums.py
- phase3Client.ts
- layout.tsx
- CdpoMorePages.tsx
- set_system_rls_context
- clinical/router.py
- splink_engine.py
- mocks/index.ts
- pipeline.py
- App.tsx
- SupervisorPages.tsx
- stock/service.py
- useToast
- phase4Mocks.ts
- QualityStatus
- phase4Client.ts
- dispatcher.py
- cases/schemas.py
- handovers/tasks.py
- PoshanApiClient
- getMockFixture
- portalState.ts
- parser.py
- identity/service.py
- test_ml_ranker.py
- auth/service.py
- ingestion/router.py
- CaseService
- test_validation_and_refactors_batch2.py
- cases/router.py
- beneficiary/service.py
- package.json
- UipSchedulePage.tsx
- AshaHomePage.tsx
- auth/router.py
- 1. Quickstart, Base URL & Authentication Rules
- requestError
- convergence.py
- run_benchmark.py
- environment
- familyStore.ts
- identity/router.py
- 3.8 Case Management & Strict FSM (`/api/v1/cases`)
- FamilyHelpPage
- test_clinical_engine.py
- .resend_otp
- GrowthTrajectoryCard.tsx
- _resolve_checklist_context
- BatchTriageToggleRequest
- 3.19 Tier 2 LightGBM + SHAP Priority Ranker (`/api/v1/ml`)
- CaseTriageRequest
- run_nightly_quality_analytics
- PoshanSetu — Complete Frontend API Contract & Integration Audit
- compilerOptions
- upload_media
- dependencies
- autoTranslate.ts
- seed_phase4.py
- ._dispatch_event
- i18n/index.ts
- test_section5_cursor_pagination_role_views_splits_and_pinned_deps
- AncManagement.tsx
- FamilyDashboard.tsx
- services
- who_lms.py
- compute_row_sha256
- test_suppression.py
- governance/router.py
- qr.py
- buildMockSupplyForecast
- ledger.py
- qs
- 3.22 District Analytics & Supply Forecast (`/api/v1/analytics`)
- useHold
- classifyBirthWeight
- BeneficiaryListPage.tsx
- services
- Role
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
- vite.config.ts
- _dispose_db_pool
- useLocalName
- _dispose_db_pool
- test_phase1_parity.py
- html5-qrcode
- start.sh
- QualityStatus
- AuditLog
- README.md
- vercel.json

## God Nodes (most connected - your core abstractions)
1. `get_now()` - 257 edges
2. `set_system_rls_context()` - 218 edges
3. `Role` - 169 edges
4. `log_audit_event()` - 166 edges
5. `apply_rls_context()` - 144 edges
6. `Icon()` - 132 edges
7. `Principal` - 127 edges
8. `Header()` - 117 edges
9. `LanguageSelect()` - 117 edges
10. `post()` - 111 edges

## Surprising Connections (you probably didn't know these)
- ``POST /api/v1/cases/{case_id}/close`` --references--> `CaseCloseRequest`  [INFERRED]
  docs/FRONTEND_API_CONTRACT.md → backend/app/cases/schemas.py
- ``POST /api/v1/cases/{case_id}/acknowledge`` --references--> `CaseAcknowledgeRequest`  [INFERRED]
  docs/FRONTEND_API_CONTRACT.md → backend/app/cases/schemas.py
- ``POST /api/v1/cases/{case_id}/transition`` --references--> `CaseTransitionRequest`  [INFERRED]
  docs/FRONTEND_API_CONTRACT.md → backend/app/cases/schemas.py
- ``POST /api/v1/cases/{case_id}/verify-arrival`` --references--> `CaseVerifyArrivalRequest`  [INFERRED]
  docs/FRONTEND_API_CONTRACT.md → backend/app/cases/schemas.py
- ``POST /api/v1/cdpo/shadow-mode`` --references--> `ShadowModeToggleRequest`  [INFERRED]
  docs/FRONTEND_API_CONTRACT.md → backend/app/cases/schemas.py

## Import Cycles
- None detected.

## Communities (139 total, 38 thin omitted)

### Community 0 - "client.ts"
Cohesion: 0.04
Nodes (97): API_MODE, ApiClientConfig, ApiError, ApiErrorOptions, ApiMode, DEFAULT_CONFIG, InternalRequestOptions, KnownHttpErrorStatus (+89 more)

### Community 1 - "apply_rls_context"
Cohesion: 0.07
Nodes (70): AwcDirectory, CdpoWatchAction, IncentiveApproval, _action_response(), _approval_response(), _awc_response(), get_awcs(), get_block_summary() (+62 more)

### Community 2 - "beneficiary/service.py"
Cohesion: 0.08
Nodes (29): AdolescentAssessment, AwcDailyStatus, AwcDailyTrack, AuthorizedNominee, BeneficiaryAuthAccount, BeneficiaryKycFrs, FamilyRegistrationRequest, GrievanceTicket (+21 more)

### Community 3 - "test_hour0_contract.py"
Cohesion: 0.04
Nodes (41): run_missed_anc_watchdog(), run_handover_anticollusion_check(), DigestFlushResponse, DigestGroupSummary, flush_queued_digests(), _format_id_list(), render_digest_summary(), _check_and_record_routine_cap() (+33 more)

### Community 4 - "asha/router.py"
Cohesion: 0.13
Nodes (27): AshaVisit, CommunityMuacScreening, FrontlineFlag, VhsndMobilization, acknowledge_frontline_flag(), asha_status(), AshaVisitCompleteRequest, AshaVisitCreateRequest (+19 more)

### Community 5 - "types.ts"
Cohesion: 0.02
Nodes (107): 5.3 Strict TypeScript Model Sync (`frontend/src/api/types.ts`), `POST /api/v1/webhooks/notifications`, AcknowledgementAssuranceLevel, AncInterventionHistoryItem, AntiCollusionIndicator, AntiCollusionIndicatorCode, ApiErrorBody, AppetiteTestResponse (+99 more)

### Community 6 - "oversight/router.py"
Cohesion: 0.12
Nodes (28): GrievanceTicketResponse, _load_awc_hierarchy_map(), create_centre_visit(), create_worker_task(), list_centre_visits(), list_centre_workers(), list_fraud_alerts(), list_oversight_grievances() (+20 more)

### Community 7 - "demo/service.py"
Cohesion: 0.08
Nodes (28): run_sla_watchdog(), reset_local_mo_caps(), reset_mo_caps_async(), demo_status(), reset_demo(), switch_role(), time_warp(), DemoResetResponse (+20 more)

### Community 8 - "auth/schemas.py"
Cohesion: 0.13
Nodes (24): initiate_mobile_update(), AshaCosignOutboxPayload, AshaVisitOutboxPayload, CaseClosureProofPayload, ConsentOfflineWitnessPayload, HandoverOfflineConfirmPayload, LoginRequest, LogoutRequest (+16 more)

### Community 9 - "CitizenPages.tsx"
Cohesion: 0.15
Nodes (13): CATEGORIES, CENTRES, eddFromWeek(), FAMILY_TABS, FamilyRegisterPage(), isChild(), RegField(), SexChoice() (+5 more)

### Community 10 - "3. Complete Endpoint Reference (All 102 Paths / 103 Operations)"
Cohesion: 0.05
Nodes (41): 3.13 Public Zero-PII 1-Tap Handover Acknowledgment (`/api/v1/ack`), 3.14 Audit Hash-Chain Verification (`/api/v1/audit`), 3.15 Governance & NDGFP Open Data Export (`/api/v1/governance`), 3.17 Anthropometric Quality Guardian (`/api/v1/quality`), 3.1 System Health (`/health`), 3.20 Bhashini Multilingual Voice Triage (`/api/v1/voice`), 3.21 Notification Firewall, Digest Queue & Templates (`/api/v1/webhooks`, `/api/v1/notifications`), 3.23 Demo Harness & Mock SMS Viewer (`/api/v1/demo` — `ENV=demo` Only) (+33 more)

### Community 11 - "seed_gadchiroli.py"
Cohesion: 0.07
Nodes (31): get_awc_hierarchy(), get_lgd_hierarchy_map(), LgdAwcEntry, validate_mint_lgd_hierarchy(), BeneficiaryMintDTO, MintedBeneficiaryResult, ResolvedContactDTO, StubIdentityMinter (+23 more)

### Community 12 - "parsers.py"
Cohesion: 0.14
Nodes (21): _awc_lookup(), _normalize_row_dict(), _parse_bool(), _parse_date(), _parse_migration_and_school(), _parse_optional_bool(), _parse_optional_date(), _parse_optional_datetime() (+13 more)

### Community 13 - "get_now"
Cohesion: 0.13
Nodes (33): HomeVisit, approve_registration_request(), create_home_visit(), get_centre_status(), get_daily_track(), list_home_visits(), list_registration_requests(), list_women_and_adolescents() (+25 more)

### Community 14 - "CentreReportPages.tsx"
Cohesion: 0.09
Nodes (36): QualityScoreRow, Tone, GrowthStatus, growthStatus(), GrowthTab, TABS, TONE, WeightChart() (+28 more)

### Community 15 - "discharge.py"
Cohesion: 0.23
Nodes (11): CaseDischargeService, _validate_measurement(), _validate_structured_proof(), spawn_post_discharge_tasks_for_case(), validate_transition(), fetch_scoped_case(), has_text(), CaseCloseRequest (+3 more)

### Community 16 - "MeasurePages.tsx"
Cohesion: 0.05
Nodes (61): BeneficiaryDetailNamedResponse, EvaluatedMeasurement, HELP_STEPS, helpTopic(), previousPath(), visited, countAllPendingOutboxItems(), enqueue() (+53 more)

### Community 17 - "analytics/router.py"
Cohesion: 0.09
Nodes (26): DistrictSummaryKPI, _child_min_dob(), _parse_flags(), _prepare_scope(), query_accountability_kpis(), query_centre_scorecards(), query_live_district_summary(), query_live_supply_forecast() (+18 more)

### Community 18 - "transitions.py"
Cohesion: 0.23
Nodes (13): validate_ownership_invariants(), toggle_shadow_mode(), BlockTriageStateResponse, CaseAcknowledgeRequest, CaseEscalationAckRequest, CaseEscalationAckResponse, CaseTransitionRequest, CaseVerifyArrivalRequest (+5 more)

### Community 19 - "get_now"
Cohesion: 0.09
Nodes (27): _build_case_cursor_filter(), consent_status(), get_consent_history(), initiate_otp(), offline_witness(), renew_consent(), revoke_consent(), verify_otp() (+19 more)

### Community 20 - "enums.py"
Cohesion: 0.07
Nodes (43): upgrade(), upgrade(), upgrade(), upgrade(), upgrade(), upgrade(), upgrade(), CaseIntakeService (+35 more)

### Community 21 - "phase3Client.ts"
Cohesion: 0.06
Nodes (62): handlePhase3Mock(), MOCK_LOW_STOCK_THRESHOLDS, MOCK_STOCK_DISPLAY_NAMES, MockActiveOtpEntry, mockActiveOtps, mockCentreStatus, mockDailyChildren, mockFraudAlerts (+54 more)

### Community 22 - "layout.tsx"
Cohesion: 0.04
Nodes (104): apiClient, phase3Client, BeneficiaryDetailResponse, CaseDetail, CaseListResponse, ConsentGrantsPayload, ConsentHistoryResponse, InitiateOtpResponse (+96 more)

### Community 23 - "CdpoMorePages.tsx"
Cohesion: 0.10
Nodes (24): createCdpoWatchAction(), getCdpoWatchList(), listCdpoWatchActions(), AwcUpdateInput, CdpoStaffCreateInput, CdpoStaffItem, CdpoVisitLogItem, CdpoWatchAction (+16 more)

### Community 24 - "set_system_rls_context"
Cohesion: 0.07
Nodes (54): AuthSession, SyncProcessedEvent, User, hash_mpin(), run_age_out_children_over_6y(), HandoverEvent, QrBatch, Beneficiary (+46 more)

### Community 25 - "clinical/router.py"
Cohesion: 0.10
Nodes (22): build_maternal_timeline(), evaluate_appetite_test(), get_appetite_test_thresholds(), AncInterventionRequest, AncInterventionResponse, AppetiteTestResponse, check_appetite_test(), get_beneficiary_do_now_checklist_endpoint() (+14 more)

### Community 26 - "splink_engine.py"
Cohesion: 0.07
Nodes (33): decrypt_pii(), BeneficiaryDetailNamedResponse, BeneficiaryDetailPseudonymisedResponse, BeneficiaryListResponse, BeneficiaryPhcConsentedResponse, MotherChildLinkResultItem, _require_view_in_schema(), SplinkAutoMergeItem (+25 more)

### Community 27 - "mocks/index.ts"
Cohesion: 0.03
Nodes (85): ASSURANCE, buildSectorSample(), CHILD_NAMES, ConsentChoices, day(), iso(), MOCK_APPETITE_TEST, MOCK_AUDIT_VERIFY (+77 more)

### Community 28 - "pipeline.py"
Cohesion: 0.13
Nodes (22): InMemoryFingerprintRegistry, _child_canonical_fields(), _fhir_immunization_vaccine_code(), ingest_poshan_file(), ingest_rch_csv(), ingest_rch_fhir_bundle(), ingest_register_bulk(), _is_fingerprint_seen() (+14 more)

### Community 29 - "App.tsx"
Cohesion: 0.07
Nodes (93): App(), ArrivalRoute(), CaseRoute(), EVERYONE, FRONTLINE, HomePage(), InboxRoute(), Loading() (+85 more)

### Community 30 - "SupervisorPages.tsx"
Cohesion: 0.05
Nodes (106): getAccountabilityKpis(), getSystemValidationReport(), listCdpoAwcs(), AshaVisitApiItem, CaseWorklistItem, HandoverKpiResponse, PhcInboxResponse, usePrincipal() (+98 more)

### Community 31 - "stock/service.py"
Cohesion: 0.17
Nodes (20): StockItemType, create_stock_order(), get_stock_summary(), receive_stock_order(), record_stock_count(), record_stock_intake(), LowStockAlert, StockCountRequest (+12 more)

### Community 32 - "useToast"
Cohesion: 0.05
Nodes (94): saveDoctorTriage(), usePortalState(), HandoverListResponse, HandoverStatus, NoQrReason, QrChildCardSignResponse, newEventId(), QrInput() (+86 more)

### Community 33 - "phase4Mocks.ts"
Cohesion: 0.09
Nodes (27): asRecord(), awcs, currentFreezeState(), currentMonth, ensureIncentives(), handlePhase4Mock(), immunizationRecords, incentives (+19 more)

### Community 34 - "QualityStatus"
Cohesion: 0.11
Nodes (12): compute_district_summary(), _compute_file_sha256(), load_or_train_tier2_bundle(), _sha256_sidecar_path(), _sigmoid(), train_and_save_tier2_models(), AwcQualityScoreResult, compute_awc_quality_scores() (+4 more)

### Community 35 - "phase4Client.ts"
Cohesion: 0.08
Nodes (32): createSecurityIncident(), QueryValue, recordMaternalExit(), updateSecurityIncident(), AccountabilityKpisResponse, AwcCreateInput, AwcDirectoryItem, CdpoBlockSummary (+24 more)

### Community 36 - "dispatcher.py"
Cohesion: 0.10
Nodes (17): list_notification_templates(), _extract_ulca_endpoint(), _get_ulca_pipeline_config(), run_voice_triage(), _normalize_spoken_numbers(), parse_clinical_voice(), _parse_int_token(), VoiceTriageRequest (+9 more)

### Community 37 - "cases/schemas.py"
Cohesion: 0.11
Nodes (20): get_active_phc_consent(), project_case_detail(), project_case_list_item(), CaseListResponse, CaseNamedListItem, CaseNamedResponse, CasePhcConsentedListItem, CasePhcConsentedResponse (+12 more)

### Community 38 - "handovers/tasks.py"
Cohesion: 0.09
Nodes (19): build_nightly_worklists(), run_build_nightly_worklists(), run_spawn_post_discharge_tasks(), _run_with_db(), sla_watchdog(), spawn_post_discharge_tasks(), age_out_children_over_6y(), execute_job() (+11 more)

### Community 39 - "PoshanApiClient"
Cohesion: 0.08
Nodes (13): 5.1 Transport, Auth Lifecycle & HTTP Client Fixes (`frontend/src/api/client.ts`), clearPersistedAuthState(), deviceIdFor(), isDemoFrontendEnv(), PoshanApiClient, failed(), SessionHooks, shiftSampleDates() (+5 more)

### Community 40 - "getMockFixture"
Cohesion: 0.08
Nodes (36): ackMockGiven(), buildPostDischargeTimeline(), changeMockCase(), defaultConsentsMap(), getLiveMockCases(), getMockFixture(), givenToHandover(), grantMockConsent() (+28 more)

### Community 41 - "portalState.ts"
Cohesion: 0.09
Nodes (32): addAwwNewCaseFlag(), addCommunityMuac(), AshaScheduledVisit, AwwNewCaseFlag, CommunityMuacRecord, completeAshaVisit(), ComplicationKey, CounterReferralNote (+24 more)

### Community 42 - "parser.py"
Cohesion: 0.12
Nodes (16): _extract_awc_id(), _extract_codes(), _extract_patient_name(), _extract_source_ref(), FhirRchParser, _get_bucket(), _match_subject_key(), _parse_date() (+8 more)

### Community 43 - "identity/service.py"
Cohesion: 0.07
Nodes (34): build_discharge_bundle(), _build_loinc_observation(), _build_patient_resource(), build_referral_bundle(), _build_zscore_components(), _map_fhir_gender(), FhirService, compute_phonetic_surname() (+26 more)

### Community 44 - "test_ml_ranker.py"
Cohesion: 0.07
Nodes (35): load_longitudinal_priors(), LongitudinalPriors, persist_tier2_ml_mode(), sync_tier2_ml_mode_from_db(), ChildMlFeatures, map_shap_drivers_to_actions(), ProtocolActionItem, batch_score_beneficiaries() (+27 more)

### Community 45 - "auth/service.py"
Cohesion: 0.15
Nodes (16): me(), update_me(), verify_mobile_update(), MobileUpdateVerifyRequest, PrincipalWithPrefs, ProfileUpdateRequest, TokenResponse, derive_offline_verifier() (+8 more)

### Community 46 - "ingestion/router.py"
Cohesion: 0.10
Nodes (25): _batch_scope_predicate(), get_ingestion_batch_receipt(), ingest_rch_uwin(), ingest_register_bulk_endpoint(), ingest_status(), list_ingestion_batches(), list_measurements(), measurements_status() (+17 more)

### Community 48 - "test_validation_and_refactors_batch2.py"
Cohesion: 0.10
Nodes (12): _find_demo_household_pid(), _find_staff_logins(), run_smoke(), _cleanup(), _concrete_path(), _extract_expected_roles(), _seed_user(), _send_probe() (+4 more)

### Community 49 - "cases/router.py"
Cohesion: 0.12
Nodes (20): acknowledge_case(), acknowledge_escalation(), cases_status(), cdpo_status(), close_case(), cmam_exit_case(), discharge_case(), get_case_by_referral_code() (+12 more)

### Community 50 - "beneficiary/service.py"
Cohesion: 0.06
Nodes (64): OtpChallenge, AuthOtpStore, consume_db_otp_challenge(), hash_auth_otp(), load_db_otp_challenge(), persist_db_otp_challenge(), _write(), record_db_otp_failed_attempt() (+56 more)

### Community 51 - "package.json"
Cohesion: 0.13
Nodes (21): devDependencies, autoprefixer@^10.7.1, postcss@^8.5.34, tailwindcss@^3.4.17, @types/qrcode@^1.5.5, @types/react@^18.3.12, @types/react-dom@^18.3.1, typescript@^5.6.3 (+13 more)

### Community 52 - "UipSchedulePage.tsx"
Cohesion: 0.19
Nodes (21): getBeneficiaryImmunizations(), seedImmunizationSchedule(), upsertImmunizationRecord(), BeneficiaryImmunizationsResponse, ImmunizationRecordItem, ImmunizationUpsertInput, addDaysToIso(), buildSynthesizedChildSchedule() (+13 more)

### Community 53 - "AshaHomePage.tsx"
Cohesion: 0.12
Nodes (21): getDoNowChecklist(), badgeClasses(), DoNowChecklistCard(), toggleItem(), formatSummary(), GuideBanner(), CONDITION_PRESETS, ConditionPillKey (+13 more)

### Community 54 - "auth/router.py"
Cohesion: 0.22
Nodes (12): auth_status(), forgot_mpin_initiate(), login(), logout(), process_sync_outbox(), refresh(), reset_mpin(), _set_refresh_cookie() (+4 more)

### Community 55 - "1. Quickstart, Base URL & Authentication Rules"
Cohesion: 0.33
Nodes (6): 1.1 Local Development Server, 1.2 Authentication Modes, 1.3 Role-Based Payload Differences & HTTP Error Cheat Sheet, 1. Quickstart, Base URL & Authentication Rules, Role-Based Data Shaping Rules (`view` Discriminator Unions), Structured Error Format & HTTP Error Codes Cheat Sheet

### Community 56 - "requestError"
Cohesion: 0.16
Nodes (18): createCdpoAwc(), createCdpoStaff(), decideCdpoIncentive(), listCdpoStaff(), resetCdpoStaffMpin(), updateCdpoAwc(), updateCdpoStaff(), IncentivesPage() (+10 more)

### Community 57 - "convergence.py"
Cohesion: 0.14
Nodes (19): AwcVisitRecord, _build_gadchiroli_convergence_inputs(), _build_ml_features_for_event(), _classify_high_risk_gap(), CrossPortalConvergenceResponse, CrossPortalDropoffAlert, CrossPortalReconcileRequest, detect_cross_portal_dropoffs() (+11 more)

### Community 58 - "run_benchmark.py"
Cohesion: 0.26
Nodes (5): _benchmark_clinical_and_latency(), _benchmark_ingestion(), _benchmark_splink(), main(), _typo_drift()

### Community 59 - "environment"
Cohesion: 0.12
Nodes (16): environment, ABHA_HMAC_SALT, AUTH_STUB_MODE, AUTO_SEED_SANDBOXES, CORS_ORIGINS, DATABASE_URL, DEMO_TIME_WARP, ENV (+8 more)

### Community 60 - "familyStore.ts"
Cohesion: 0.12
Nodes (15): ASHA_PHONE, DatedRow, FAMILY_MEMBERS, FamilyKyc, FamilyMember, MAX_MEMBERS, MemberCategory, SAMPLE_OTP (+7 more)

### Community 61 - "identity/router.py"
Cohesion: 0.07
Nodes (30): CategoryChangeItem, list_category_changes(), list_tenure_records(), migrate_beneficiary(), MigrateBeneficiaryRequest, MigrateBeneficiaryResponse, move_to_lactating(), MoveToLactatingRequest (+22 more)

### Community 62 - "3.8 Case Management & Strict FSM (`/api/v1/cases`)"
Cohesion: 0.09
Nodes (15): post_discharge_followup(), CaseDischargeRequest, PostDischargeFollowupRequest, _validate_toggle_reason(), 3.8 Case Management & Strict FSM (`/api/v1/cases`), `GET /api/v1/cases`, `GET /api/v1/cases/{case_id}`, `GET /api/v1/cases/{case_id}/post-discharge-timeline` (+7 more)

### Community 63 - "FamilyHelpPage"
Cohesion: 0.18
Nodes (11): PhotoButton(), FamilyHeader(), FamilyHelpPage(), submitTicket(), FamilyNav(), FamilyVerifyPage(), addTicket(), callPhone() (+3 more)

### Community 64 - "test_clinical_engine.py"
Cohesion: 0.06
Nodes (41): ClinicalEvaluateApiRequest, ClinicalMeasurementRequest, evaluate_clinical_measurement(), PriorClinicalVisit, build_hbnc_schedule(), evaluate_maternal_anc(), evaluate_newborn_birth(), MaternalAncInput (+33 more)

### Community 65 - ".resend_otp"
Cohesion: 0.35
Nodes (4): resend_otp(), ResendOtpRequest, ResendOtpResponse, OtpStore

### Community 66 - "GrowthTrajectoryCard.tsx"
Cohesion: 0.24
Nodes (14): MeasurementHistoryItem, computeVelocity(), formatShortDate(), GrowthTrajectoryCard(), renderMainChart(), renderWhzMiniStrip(), GrowthTrajectoryCardProps, MetricView (+6 more)

### Community 67 - "_resolve_checklist_context"
Cohesion: 0.24
Nodes (9): _add_unique(), _assert_scope(), build_do_now_checklist(), DoNowChecklistItem, DoNowChecklistResponse, get_beneficiary_do_now_checklist(), get_case_do_now_checklist(), _resolve_checklist_context() (+1 more)

### Community 68 - "BatchTriageToggleRequest"
Cohesion: 0.20
Nodes (6): log_case_watch_action(), toggle_batch_triage(), BatchTriageToggleRequest, 3.10 CDPO Triage Circuit Breakers (`/api/v1/cdpo`), `POST /api/v1/cdpo/batch-triage`, `POST /api/v1/cdpo/shadow-mode`

### Community 69 - "3.19 Tier 2 LightGBM + SHAP Priority Ranker (`/api/v1/ml`)"
Cohesion: 0.22
Nodes (9): 3.19 Tier 2 LightGBM + SHAP Priority Ranker (`/api/v1/ml`), `GET /api/v1/ml/evaluation-metrics`, `GET /api/v1/ml/model-info`, `POST /api/v1/ml/batch-score`, `POST /api/v1/ml/score`, `POST /api/v1/ml/toggle-mode`, MlEvaluationMetricsResponse, MlModelInfo (+1 more)

### Community 71 - "run_nightly_quality_analytics"
Cohesion: 0.28
Nodes (4): compute_nightly_awc_quality_scores(), run_nightly_quality_analytics(), _run_with_db(), test_module3_nightly_quality_analytics_celery_task()

### Community 72 - "PoshanSetu — Complete Frontend API Contract & Integration Audit"
Cohesion: 0.25
Nodes (7): 2. Portal-to-Endpoint Quick Index, 4.1 Locked Backend String Enums (`backend/app/shared/enums.py`), 4.2 End-to-End Call Recipes (5 Storyboard Flows), 4. Locked Enums & End-to-End Storyboard Flow Recipes, 5.2 Exact Mock Routing & Complete Fixtures (`frontend/src/api/mocks/index.ts`), 5. Frontend Contract Drift Audit — Zero Unresolved Drift (`frontend/src/api/` vs Live Backend), PoshanSetu — Complete Frontend API Contract & Integration Audit

### Community 73 - "compilerOptions"
Cohesion: 0.11
Nodes (18): compilerOptions, allowImportingTsExtensions, isolatedModules, jsx, lib, module, moduleResolution, noEmit (+10 more)

### Community 74 - "upload_media"
Cohesion: 0.14
Nodes (12): MediaObject, _decode_base64_payload(), get_media_bytes(), get_media_metadata(), _load_authorized_media(), media_status(), MediaMetadataResponse, _parse_optional_dt() (+4 more)

### Community 75 - "dependencies"
Cohesion: 0.15
Nodes (13): dependencies, jspdf@^2.5.2, localforage@^1.10.0, qrcode@^1.5.4, react@^18.3.1, react-dom@^18.3.1, react-i18next@^15.4.0, react-router-dom@^6.28.0 (+5 more)

### Community 76 - "autoTranslate.ts"
Cohesion: 0.20
Nodes (15): ATTRIBUTES, column(), fixAttributes(), fixText(), original, originalAttr, SKIP, startAutoTranslate() (+7 more)

### Community 77 - "seed_phase4.py"
Cohesion: 0.33
Nodes (7): _seed_awc_directory(), _seed_immunizations(), _seed_incentives(), _seed_maternal_continuity(), seed_phase4(), _seed_security_incidents(), _seed_watch_actions()

### Community 80 - "test_section5_cursor_pagination_role_views_splits_and_pinned_deps"
Cohesion: 0.38
Nodes (3): test_section4_former_500_paths_and_input_validation_bounds(), test_section5_cursor_pagination_role_views_splits_and_pinned_deps(), test_section5_observability_health_ml_and_production_mode()

### Community 81 - "AncManagement.tsx"
Cohesion: 0.13
Nodes (26): AncInterventionResponse, PhcAncAlertItem, AncApiActionType, AncClearanceDraft, AncClearanceType, AncManagementList(), handleVitalsChange(), openStage1Editor() (+18 more)

### Community 82 - "FamilyDashboard.tsx"
Cohesion: 0.18
Nodes (25): useWords(), ActiveVerificationCodeCard(), FamilyDashboardPage(), FamilyQrPage(), FamilyServicePage(), formatCountdown(), formatOtpCode(), History() (+17 more)

### Community 83 - "services"
Cohesion: 0.14
Nodes (13): generateValue, key, sync, value, services, buildCommand, envVars, healthCheckPath (+5 more)

### Community 84 - "who_lms.py"
Cohesion: 0.07
Nodes (23): _validate_discharge_weight_plausibility(), get_awc_scores(), get_scale_drift_alerts(), quality_status(), who_lms_bundle(), adjust_height_for_posture(), calculate_who_zscores(), compute_lms_zscore() (+15 more)

### Community 86 - "test_suppression.py"
Cohesion: 0.27
Nodes (5): apply_geo_suppression(), suppress_1d_counts(), suppress_dict_counts(), suppress_table_rows(), test_small_cell_1d_and_2d_suppression_prevents_back_calculation()

### Community 87 - "governance/router.py"
Cohesion: 0.07
Nodes (26): verify_audit_chain(), SecurityIncident, build_ndgfp_export(), audit_status(), audit_verify(), create_incident(), get_validation_report(), _incident_district_filter() (+18 more)

### Community 88 - "qr.py"
Cohesion: 0.18
Nodes (13): CaseQueryService, compute_qr_sig8(), _fail_verify(), _get_qr_secret(), is_yymm_expired(), sign_child_card_qr(), sign_referral_slip_qr(), sign_thr_batch_qr() (+5 more)

### Community 91 - "ledger.py"
Cohesion: 0.05
Nodes (64): enforce_rate_limit(), HandoverAckService, allowed_verification_paths_for(), _assert_child_qr_active(), assert_pending_handover(), decode_qr_metadata(), _derive_ack_fields(), encode_no_qr_marker() (+56 more)

### Community 92 - "qs"
Cohesion: 0.20
Nodes (10): computeCdpoIncentives(), getCdpoBlockSummary(), getMaternalTimeline(), listCdpoIncentives(), listCdpoSyncLogs(), listCdpoVisitLogs(), listDueImmunizations(), listSecurityIncidents() (+2 more)

### Community 93 - "3.22 District Analytics & Supply Forecast (`/api/v1/analytics`)"
Cohesion: 0.20
Nodes (10): 3.22 District Analytics & Supply Forecast (`/api/v1/analytics`), `GET /api/v1/analytics/cross-portal-dropoffs`, `GET /api/v1/analytics/district-summary`, `GET /api/v1/analytics/nfhs-benchmarks`, `GET /api/v1/analytics/random-audit-sample`, `GET /api/v1/analytics/supply-forecast`, `GET /api/v1/analytics/supply-forecast/suppressed`, `POST /api/v1/analytics/cross-portal-dropoffs/reconcile` (+2 more)

### Community 95 - "useHold"
Cohesion: 0.31
Nodes (9): installGlobalButtonHaptics(), vibrateConfirm(), vibrateHoldStep(), vibrateTap(), useHold(), keyDown(), keyUp(), start() (+1 more)

### Community 97 - "BeneficiaryListPage.tsx"
Cohesion: 0.07
Nodes (42): useStitch(), CHILD, ChildList(), OtherList(), CategoryId, useCategoryCounts(), DaySheet(), goTo() (+34 more)

### Community 98 - "services"
Cohesion: 0.22
Nodes (8): depends_on, ports, image, services, frontend, redis, volumes, postgres_data

### Community 99 - "Role"
Cohesion: 0.04
Nodes (51): hash_phone_identifier(), is_staging_master_otp_match(), send_otp_sms(), create_access_token(), decode_access_token(), _get_jwt_secret(), verify_mpin(), hash_consent_otp() (+43 more)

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

### Community 111 - "vite.config.ts"
Cohesion: 0.29
Nodes (6): vite@^6.0.3, vite-plugin-pwa@^0.21.1, @vitejs/plugin-react@^4.3.4, vite, vite-plugin-pwa, @vitejs/plugin-react

### Community 114 - "useLocalName"
Cohesion: 0.60
Nodes (3): useLocalName(), DEVANAGARI, localName()

### Community 116 - "test_phase1_parity.py"
Cohesion: 0.10
Nodes (26): reset_local_rate_limits(), reset_rate_limits(), DpdpErasureRequest, _cleanup(), _create_aww_user(), _dispose_db_pool_per_test(), _login(), test_daily_track_yes_is_locked_one_way() (+18 more)

### Community 119 - "html5-qrcode"
Cohesion: 0.67
Nodes (3): html5-qrcode@^2.3.8, readPhoto(), html5-qrcode

### Community 124 - "QualityStatus"
Cohesion: 0.07
Nodes (26): evaluate_longitudinal_trends(), LongitudinalTrendResult, PostDischargeContext, Protocol2023Assessment, BivAssessment, check_biv(), evaluate_measurement_quality(), QualityEvaluationResult (+18 more)

## Knowledge Gaps
- **38 thin communities (<3 nodes) omitted from report** — run `graphify query` to explore isolated nodes.

## Suggested Questions
_Questions this graph is uniquely positioned to answer:_

- **Why does `PoshanSetu — Complete Frontend API Contract & Integration Audit` connect `PoshanSetu — Complete Frontend API Contract & Integration Audit` to `3. Complete Endpoint Reference (All 102 Paths / 103 Operations)`, `1. Quickstart, Base URL & Authentication Rules`?**
  _High betweenness centrality (0.251) - this node is a cross-community bridge._
- **Are the 94 inferred relationships involving `Role` (e.g. with `query_live_cross_portal_dropoffs()` and `PrincipalWithPrefs`) actually correct?**
  _`Role` has 94 INFERRED edges - model-reasoned connections that need verification._
- **Should `client.ts` be split into smaller, more focused modules?**
  _Cohesion score 0.03829138062547673 - nodes in this community are weakly interconnected._
- **Why does `3. Complete Endpoint Reference (All 102 Paths / 103 Operations)` connect `3. Complete Endpoint Reference (All 102 Paths / 103 Operations)` to `test_clinical_engine.py`, `BatchTriageToggleRequest`, `3.19 Tier 2 LightGBM + SHAP Priority Ranker (`/api/v1/ml`)`, `auth/schemas.py`, `PoshanSetu — Complete Frontend API Contract & Integration Audit`, `ingestion/router.py`, `get_now`, `ledger.py`, `3.22 District Analytics & Supply Forecast (`/api/v1/analytics`)`, `3.8 Case Management & Strict FSM (`/api/v1/cases`)`?**
  _High betweenness centrality (0.229) - this node is a cross-community bridge._
- **Are the 3 inferred relationships involving `apply_rls_context()` (e.g. with `auth_stub.py` and ``GET /api/v1/cases``) actually correct?**
  _`apply_rls_context()` has 3 INFERRED edges - model-reasoned connections that need verification._
- **Should `apply_rls_context` be split into smaller, more focused modules?**
  _Cohesion score 0.06870799103808813 - nodes in this community are weakly interconnected._
- **Why does `get_now()` connect `get_now` to `apply_rls_context`, `beneficiary/service.py`, `test_hour0_contract.py`, `asha/router.py`, `oversight/router.py`, `demo/service.py`, `3. Complete Endpoint Reference (All 102 Paths / 103 Operations)`, `seed_gadchiroli.py`, `get_now`, `discharge.py`, `analytics/router.py`, `transitions.py`, `enums.py`, `set_system_rls_context`, `clinical/router.py`, `splink_engine.py`, `pipeline.py`, `stock/service.py`, `QualityStatus`, `dispatcher.py`, `handovers/tasks.py`, `identity/service.py`, `test_ml_ranker.py`, `auth/service.py`, `beneficiary/service.py`, `convergence.py`, `identity/router.py`, `test_clinical_engine.py`, `_resolve_checklist_context`, `run_nightly_quality_analytics`, `upload_media`, `._dispatch_event`, `who_lms.py`, `governance/router.py`, `qr.py`, `ledger.py`, `Role`, `test_phase1_parity.py`, `QualityStatus`?**
  _High betweenness centrality (0.157) - this node is a cross-community bridge._