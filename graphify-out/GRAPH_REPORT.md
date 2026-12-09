# Graph Report - PoshanSetu  (2026-12-10)

## Corpus Check
- 356 files · ~395,499 words
- Verdict: corpus is large enough that graph structure adds value.
- Unclassified: 33 file(s) not represented in the graph (top: (none) 16, .csv 11, .example 2)

## Summary
- 4390 nodes · 18383 edges · 142 communities (111 shown, 31 thin omitted)
- Extraction: 93% EXTRACTED · 7% INFERRED · 0% AMBIGUOUS · INFERRED: 1205 edges (avg confidence: 0.93)
- Token cost: 0 input · 0 output

## Graph Freshness
- Built from commit: `df3b6ca9`
- Run `git rev-parse HEAD` and compare to check if the graph is stale.
- Run `graphify update .` after code changes (no API cost).

## Community Hubs (Navigation)
- client.ts
- apply_rls_context
- identity/service.py
- enums.py
- asha/router.py
- types.ts
- BeneficiaryListPage.tsx
- oversight/router.py
- auth/service.py
- CitizenPages.tsx
- 3. Complete Endpoint Reference (All 102 Paths / 103 Operations)
- seed_gadchiroli.py
- parsers.py
- get_now
- run_splink_linkage
- Beneficiary
- RationPages.tsx
- log_audit_event
- transitions.py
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
- phase4Mocks.ts
- test_dev_b_spec_audit.py
- phase4Client.ts
- dispatcher.py
- cases/schemas.py
- demo/router.py
- PoshanApiClient
- getMockFixture
- portalState.ts
- parser.py
- test_fhir.py
- test_ml_ranker.py
- NotificationDispatcherProtocol
- consent/service.py
- CaseService
- .get_phc_inbox
- cases/router.py
- beneficiary/service.py
- package.json
- IdentityService
- AshaHomePage.tsx
- sqlalchemy
- IdentityMintRequest
- requestError
- analytics/router.py
- handovers/router.py
- environment
- familyStore.ts
- identity/router.py
- 3.8 Case Management & Strict FSM (`/api/v1/cases`)
- HandoverAckViewResponse
- test_clinical_engine.py
- notification_delivery_webhook
- GrowthTrajectoryCard.tsx
- CaseCloseRequest
- cdpo/schemas.py
- 3.19 Tier 2 LightGBM + SHAP Priority Ranker (`/api/v1/ml`)
- quality/live_queries.py
- create_access_token
- PoshanSetu — Complete Frontend API Contract & Integration Audit
- compilerOptions
- upload_media
- dependencies
- autoTranslate.ts
- print_demo_credentials.py
- FamilyHelpPage
- i18n/index.ts
- test_section5_cursor_pagination_role_views_splits_and_pinned_deps
- AncManagement.tsx
- FamilyDashboard.tsx
- services
- who_lms.py
- HandoverEventResponse
- test_suppression.py
- auth_stub.py
- qr.py
- test_batch2_doctor_fixes.py
- MaternalBirthRecordDTO
- ledger.py
- qs
- 3.22 District Analytics & Supply Forecast (`/api/v1/analytics`)
- normalize_oedema_grade
- useHold
- build_maternal_timeline
- UipSchedulePage.tsx
- services
- config.py
- _validate_child_qr_choice
- args
- IngestionBatch
- AwcQualityScore
- scripts
- DoctorDischargePage
- HandoverStatus
- backend
- postgres
- healthcheck
- test_security_role_matrix.py
- vite.config.ts
- update_beneficiary
- .get_kpi
- useLocalName
- compute_audit_payload_hash
- set_system_rls_context
- html5-qrcode
- classifyBirthWeight
- start.sh
- QualityStatus
- SecurityIncident
- README.md
- vercel.json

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
- ``POST /api/v1/webhooks/dispatch-safe`` --references--> `SafeNotificationPayload`  [INFERRED]
  docs/FRONTEND_API_CONTRACT.md → backend/app/notifications/dispatcher.py
- ``GET /api/v1/identity/beneficiaries/{pseudonym_id}`` --references--> `BeneficiaryDetailResponse`  [INFERRED]
  docs/FRONTEND_API_CONTRACT.md → frontend/src/api/types.ts
- ``POST /api/v1/voice/triage`` --references--> `VoiceTriageRequest`  [INFERRED]
  docs/FRONTEND_API_CONTRACT.md → backend/app/voice/clinical_voice_parser.py

## Import Cycles
- None detected.

## Communities (142 total, 31 thin omitted)

### Community 0 - "client.ts"
Cohesion: 0.03
Nodes (114): API_MODE, ApiClientConfig, ApiError, ApiErrorOptions, ApiMode, DEFAULT_CONFIG, InternalRequestOptions, KnownHttpErrorStatus (+106 more)

### Community 1 - "apply_rls_context"
Cohesion: 0.16
Nodes (23): _action_response(), _approval_response(), _awc_response(), get_awcs(), get_block_summary(), get_incentives(), get_staff(), get_sync_logs() (+15 more)

### Community 2 - "identity/service.py"
Cohesion: 0.07
Nodes (23): hash_phone_identifier(), _safe_decrypt(), AdolescentAssessment, AwcDailyTrack, HomeVisit, AuthorizedNominee, BeneficiaryAuthAccount, BeneficiaryKycFrs (+15 more)

### Community 3 - "enums.py"
Cohesion: 0.07
Nodes (43): _is_express_lane_eligible(), _resolve_org_scope(), _resolve_role_owner(), BlockTriageState, PostDischargeTask, ShadowAlertLog, run_build_nightly_worklists(), run_missed_anc_watchdog() (+35 more)

### Community 4 - "asha/router.py"
Cohesion: 0.13
Nodes (27): AshaVisit, CommunityMuacScreening, FrontlineFlag, VhsndMobilization, acknowledge_frontline_flag(), asha_status(), AshaVisitCompleteRequest, AshaVisitCreateRequest (+19 more)

### Community 5 - "types.ts"
Cohesion: 0.02
Nodes (107): 5.3 Strict TypeScript Model Sync (`frontend/src/api/types.ts`), `POST /api/v1/webhooks/notifications`, AcknowledgementAssuranceLevel, AncInterventionHistoryItem, AntiCollusionIndicator, AntiCollusionIndicatorCode, ApiErrorBody, AppetiteTestResponse (+99 more)

### Community 6 - "BeneficiaryListPage.tsx"
Cohesion: 0.06
Nodes (50): SessionHooks, HoldCircle(), resources, keysOf(), CHILD, OtherList(), useCategoryCounts(), DayRecord (+42 more)

### Community 7 - "oversight/router.py"
Cohesion: 0.07
Nodes (42): GrievanceTicketResponse, _load_awc_hierarchy_map(), AncInterventionRequest, AncInterventionResponse, AppetiteTestResponse, get_beneficiary_do_now_checklist_endpoint(), get_case_do_now_checklist_endpoint(), get_maternal_timeline() (+34 more)

### Community 8 - "auth/service.py"
Cohesion: 0.07
Nodes (57): hash_auth_otp(), send_otp_sms(), auth_status(), forgot_mpin_initiate(), initiate_mobile_update(), login(), logout(), me() (+49 more)

### Community 9 - "CitizenPages.tsx"
Cohesion: 0.15
Nodes (13): CATEGORIES, CENTRES, eddFromWeek(), FAMILY_TABS, FamilyRegisterPage(), isChild(), RegField(), SexChoice() (+5 more)

### Community 10 - "3. Complete Endpoint Reference (All 102 Paths / 103 Operations)"
Cohesion: 0.05
Nodes (38): 3.13 Public Zero-PII 1-Tap Handover Acknowledgment (`/api/v1/ack`), 3.14 Audit Hash-Chain Verification (`/api/v1/audit`), 3.15 Governance & NDGFP Open Data Export (`/api/v1/governance`), 3.17 Anthropometric Quality Guardian (`/api/v1/quality`), 3.1 System Health (`/health`), 3.20 Bhashini Multilingual Voice Triage (`/api/v1/voice`), 3.21 Notification Firewall, Digest Queue & Templates (`/api/v1/webhooks`, `/api/v1/notifications`), 3.23 Demo Harness & Mock SMS Viewer (`/api/v1/demo` — `ENV=demo` Only) (+30 more)

### Community 11 - "seed_gadchiroli.py"
Cohesion: 0.06
Nodes (34): compute_supply_forecast(), BeneficiaryMintDTO, MintedBeneficiaryResult, ResolvedContactDTO, StubIdentityMinter, _chunked_execute(), _derive_measurement_eval(), GadchiroliDataset (+26 more)

### Community 12 - "parsers.py"
Cohesion: 0.09
Nodes (26): _build_splink_settings(), _awc_lookup(), _normalize_row_dict(), _parse_bool(), _parse_date(), _parse_migration_and_school(), _parse_optional_bool(), _parse_optional_date() (+18 more)

### Community 13 - "get_now"
Cohesion: 0.13
Nodes (33): AwcDailyStatus, approve_registration_request(), create_home_visit(), get_centre_status(), get_daily_track(), list_home_visits(), list_registration_requests(), list_women_and_adolescents() (+25 more)

### Community 14 - "run_splink_linkage"
Cohesion: 0.15
Nodes (12): MotherChildLinkResultItem, SplinkAutoMergeItem, SplinkQueueCreatedItem, _cascade_beneficiary_references(), _first_token(), link_mother_child_records(), _create_link(), _normalize_text() (+4 more)

### Community 15 - "Beneficiary"
Cohesion: 0.12
Nodes (27): compute_phonetic_surname(), Beneficiary, BeneficiaryPii, BirthRecord, DpdpErasureRequest, GuardianContact, MaternalProfile, MotherChildLink (+19 more)

### Community 16 - "RationPages.tsx"
Cohesion: 0.05
Nodes (61): completeAshaVisit(), HandoverEvent, HandoverInitiateResponse, HandoverListResponse, HandoverStatus, NoQrReason, PostDischargeFollowupResponse, QrChildCardSignResponse (+53 more)

### Community 17 - "log_audit_event"
Cohesion: 0.16
Nodes (24): AwcDirectory, CdpoWatchAction, IncentiveApproval, block_summary(), compute_incentives(), create_awc(), create_staff(), create_watch_action() (+16 more)

### Community 18 - "transitions.py"
Cohesion: 0.13
Nodes (19): validate_ownership_invariants(), toggle_batch_triage(), verify_case_arrival(), BatchTriageToggleRequest, BlockTriageStateResponse, CaseAcknowledgeRequest, CaseEscalationAckRequest, CaseEscalationAckResponse (+11 more)

### Community 19 - ".resend_otp"
Cohesion: 0.09
Nodes (24): OtpChallenge, AuthOtpStore, consume_db_otp_challenge(), is_staging_master_otp_match(), load_db_otp_challenge(), persist_db_otp_challenge(), _write(), record_db_otp_failed_attempt() (+16 more)

### Community 20 - "set_system_rls_context"
Cohesion: 0.08
Nodes (47): AuthSession, SyncProcessedEvent, User, hash_mpin(), CaseEvent, CaseRecord, set_system_rls_context(), reset_time_offset() (+39 more)

### Community 21 - "phase3Client.ts"
Cohesion: 0.06
Nodes (61): handlePhase3Mock(), MOCK_LOW_STOCK_THRESHOLDS, MOCK_STOCK_DISPLAY_NAMES, MockActiveOtpEntry, mockActiveOtps, mockCentreStatus, mockDailyChildren, mockFraudAlerts (+53 more)

### Community 22 - "layout.tsx"
Cohesion: 0.03
Nodes (76): ConsentGrantsPayload, HandoverKpiResponse, InitiateOtpResponse, HELP_STEPS, previousPath(), visited, DEFAULTS, Settings (+68 more)

### Community 23 - "CdpoMorePages.tsx"
Cohesion: 0.11
Nodes (24): createCdpoWatchAction(), getCdpoWatchList(), listCdpoAwcs(), listCdpoStaff(), AwcCreateInput, AwcDirectoryItem, CdpoSyncLogsResponse, CdpoVisitLogItem (+16 more)

### Community 24 - "test_handovers.py"
Cohesion: 0.18
Nodes (16): HandoverAnticollusionAlert, HandoverEvent, QrBatch, handover_anticollusion_check(), _has_rapid_offline_burst(), _resolve_supervisor_for_aww(), run_handover_anticollusion_check(), _run_with_db() (+8 more)

### Community 25 - "upsert_record"
Cohesion: 0.15
Nodes (18): ImmunizationRecord, get_beneficiary_immunizations(), get_due_immunizations(), get_schedule_defaults(), post_immunization_record(), post_seed_schedule(), ImmunizationRecordWrite, _add_months() (+10 more)

### Community 26 - "identity/schemas.py"
Cohesion: 0.12
Nodes (20): BeneficiaryDetailNamedResponse, BeneficiaryDetailPseudonymisedResponse, BeneficiaryPhcConsentedResponse, _require_view_in_schema(), SplinkQueuePseudonymisedItem, SplinkQueueResponse, SplinkQueueSupervisorItem, SplinkResolveRequest (+12 more)

### Community 27 - "mocks/index.ts"
Cohesion: 0.02
Nodes (85): ASSURANCE, buildMockSupplyForecast(), buildSectorSample(), CHILD_NAMES, ConsentChoices, day(), iso(), MOCK_APPETITE_TEST (+77 more)

### Community 28 - "pipeline.py"
Cohesion: 0.06
Nodes (51): CaseIntakeService, compute_row_sha256(), InMemoryFingerprintRegistry, _normalize_value(), _child_canonical_fields(), _fhir_immunization_vaccine_code(), ingest_poshan_file(), ingest_rch_csv() (+43 more)

### Community 29 - "App.tsx"
Cohesion: 0.07
Nodes (86): App(), ArrivalRoute(), CaseRoute(), EVERYONE, FRONTLINE, InboxRoute(), Loading(), RoleOnly() (+78 more)

### Community 30 - "SupervisorPages.tsx"
Cohesion: 0.06
Nodes (98): getAccountabilityKpis(), getSystemValidationReport(), QualityScoreRow, HomePage(), usePrincipal(), Tag(), Empty(), SectionTitle() (+90 more)

### Community 31 - "stock/service.py"
Cohesion: 0.14
Nodes (22): StockItemType, StockLedgerEntry, StockOrder, create_stock_order(), get_stock_summary(), receive_stock_order(), record_stock_count(), record_stock_intake() (+14 more)

### Community 32 - "useToast"
Cohesion: 0.05
Nodes (143): apiClient, saveDoctorTriage(), usePortalState(), phase3Client, BeneficiaryDetailNamedResponse, BeneficiaryDetailResponse, CaseDetail, CaseListResponse (+135 more)

### Community 33 - "phase4Mocks.ts"
Cohesion: 0.09
Nodes (27): asRecord(), awcs, currentFreezeState(), currentMonth, ensureIncentives(), handlePhase4Mock(), immunizationRecords, incentives (+19 more)

### Community 34 - "test_dev_b_spec_audit.py"
Cohesion: 0.09
Nodes (18): set_tier2_mode(), _compute_file_sha256(), load_or_train_tier2_bundle(), _sha256_sidecar_path(), _sigmoid(), train_and_save_tier2_models(), compute_nightly_awc_quality_scores(), run_nightly_quality_analytics() (+10 more)

### Community 35 - "phase4Client.ts"
Cohesion: 0.08
Nodes (33): createSecurityIncident(), getMaternalTimeline(), QueryValue, recordMaternalExit(), updateSecurityIncident(), AccountabilityKpisResponse, AwcUpdateInput, CdpoStaffCreateInput (+25 more)

### Community 36 - "dispatcher.py"
Cohesion: 0.04
Nodes (40): _is_critical_or_worsening_anc_vitals(), log_anc_intervention(), _parse_bp_pair(), _check_and_record_routine_cap(), get_local_demo_outbox(), LiveNotificationDispatcher, record_demo_outbox_preview(), render_and_dispatch_notification() (+32 more)

### Community 37 - "cases/schemas.py"
Cohesion: 0.10
Nodes (32): CaseDischargeService, _validate_measurement(), _validate_structured_proof(), spawn_post_discharge_tasks_for_case(), _validate_discharge_weight_plausibility(), validate_transition(), fetch_scoped_case(), get_active_phc_consent() (+24 more)

### Community 38 - "demo/router.py"
Cohesion: 0.14
Nodes (14): reset_mo_caps_async(), demo_status(), reset_demo(), switch_role(), time_warp(), DemoResetResponse, DemoSwitchRoleRequest, DemoSwitchRoleResponse (+6 more)

### Community 39 - "PoshanApiClient"
Cohesion: 0.08
Nodes (10): 5.1 Transport, Auth Lifecycle & HTTP Client Fixes (`frontend/src/api/client.ts`), clearPersistedAuthState(), deviceIdFor(), isDemoFrontendEnv(), PoshanApiClient, failed(), shiftSampleDates(), shift() (+2 more)

### Community 40 - "getMockFixture"
Cohesion: 0.08
Nodes (37): ackMockGiven(), buildPostDischargeTimeline(), changeMockCase(), defaultConsentsMap(), getLiveMockCases(), getMockFixture(), givenToHandover(), grantMockConsent() (+29 more)

### Community 41 - "portalState.ts"
Cohesion: 0.09
Nodes (27): addAwwNewCaseFlag(), addCommunityMuac(), AshaScheduledVisit, AwwNewCaseFlag, CommunityMuacRecord, ComplicationKey, CounterReferralNote, createInitialState() (+19 more)

### Community 42 - "parser.py"
Cohesion: 0.17
Nodes (13): _extract_awc_id(), _extract_codes(), _extract_patient_name(), _extract_source_ref(), FhirRchParser, _get_bucket(), _match_subject_key(), _parse_date() (+5 more)

### Community 43 - "test_fhir.py"
Cohesion: 0.21
Nodes (13): build_discharge_bundle(), _build_loinc_observation(), _build_patient_resource(), build_referral_bundle(), _build_zscore_components(), _map_fhir_gender(), FhirService, AbhaToken (+5 more)

### Community 44 - "test_ml_ranker.py"
Cohesion: 0.07
Nodes (35): sync_tier2_ml_mode_from_db(), ChildMlFeatures, extract_features_from_history(), is_monsoon_month(), map_shap_drivers_to_actions(), ProtocolActionItem, batch_score_beneficiaries(), evaluation_metrics() (+27 more)

### Community 45 - "NotificationDispatcherProtocol"
Cohesion: 0.15
Nodes (4): HandoverAckService, HandoverLedgerService, HandoverOtpStore, NotificationDispatcherProtocol

### Community 46 - "consent/service.py"
Cohesion: 0.10
Nodes (26): hash_consent_otp(), verify_consent_otp_hash(), consent_status(), get_consent_history(), initiate_otp(), offline_witness(), renew_consent(), revoke_consent() (+18 more)

### Community 48 - ".get_phc_inbox"
Cohesion: 0.15
Nodes (3): _build_case_cursor_filter(), CaseQueryService, CaseListResponse

### Community 49 - "cases/router.py"
Cohesion: 0.11
Nodes (23): acknowledge_case(), acknowledge_escalation(), cases_status(), cdpo_status(), close_case(), cmam_exit_case(), discharge_case(), get_case_by_referral_code() (+15 more)

### Community 50 - "beneficiary/service.py"
Cohesion: 0.09
Nodes (56): verify_mpin(), add_nominee(), beneficiary_dpdp_erase(), beneficiary_login(), beneficiary_register_account(), beneficiary_register_initiate_otp(), create_grievance(), delete_nominee() (+48 more)

### Community 51 - "package.json"
Cohesion: 0.13
Nodes (20): devDependencies, autoprefixer@^10.7.1, postcss@^8.5.34, tailwindcss@^3.4.17, @types/qrcode@^1.5.5, @types/react@^18.3.12, @types/react-dom@^18.3.1, typescript@^5.6.3 (+12 more)

### Community 52 - "IdentityService"
Cohesion: 0.29
Nodes (6): erase_beneficiary_dpdp(), list_beneficiaries(), BeneficiaryListResponse, DpdpErasureRequestPayload, DpdpErasureResponse, IdentityService

### Community 53 - "AshaHomePage.tsx"
Cohesion: 0.10
Nodes (26): AshaVisitApiItem, CaseWorklistItem, PostDischargeTimelineResponse, AshaHomePage(), AshaTab, PostNrcEntry, QuickAction(), SummaryLink() (+18 more)

### Community 54 - "sqlalchemy"
Cohesion: 0.06
Nodes (28): upgrade(), upgrade(), upgrade(), upgrade(), upgrade(), upgrade(), upgrade(), MeasurementReadOnly (+20 more)

### Community 55 - "IdentityMintRequest"
Cohesion: 0.11
Nodes (12): bind_beneficiary_ids(), mint_beneficiary(), soft_delete_beneficiary(), BeneficiaryIdsBindRequest, BeneficiaryIdsBindResponse, IdentityMintRequest, 1.1 Local Development Server, 1.2 Authentication Modes (+4 more)

### Community 56 - "requestError"
Cohesion: 0.18
Nodes (19): computeCdpoIncentives(), createCdpoAwc(), createCdpoStaff(), decideCdpoIncentive(), resetCdpoStaffMpin(), updateCdpoAwc(), updateCdpoStaff(), IncentivesPage() (+11 more)

### Community 57 - "analytics/router.py"
Cohesion: 0.06
Nodes (42): AwcVisitRecord, _build_gadchiroli_convergence_inputs(), _build_ml_features_for_event(), _classify_high_risk_gap(), CrossPortalConvergenceResponse, CrossPortalDropoffAlert, CrossPortalReconcileRequest, detect_cross_portal_dropoffs() (+34 more)

### Community 58 - "handovers/router.py"
Cohesion: 0.18
Nodes (22): ChildQrCard, QrService, sign_batch_qr_endpoint(), sign_child_card_qr_endpoint(), AntiCollusionIndicatorSchema, HandoverAckSubmitRequest, HandoverAckSubmitResponse, HandoverAshaCosignRequest (+14 more)

### Community 59 - "environment"
Cohesion: 0.12
Nodes (16): environment, ABHA_HMAC_SALT, AUTH_STUB_MODE, AUTO_SEED_SANDBOXES, CORS_ORIGINS, DATABASE_URL, DEMO_TIME_WARP, ENV (+8 more)

### Community 60 - "familyStore.ts"
Cohesion: 0.12
Nodes (15): ASHA_PHONE, DatedRow, FAMILY_MEMBERS, FamilyKyc, FamilyMember, MAX_MEMBERS, MemberCategory, SAMPLE_OTP (+7 more)

### Community 61 - "identity/router.py"
Cohesion: 0.19
Nodes (16): CategoryChangeItem, list_category_changes(), list_tenure_records(), migrate_beneficiary(), MigrateBeneficiaryRequest, MigrateBeneficiaryResponse, move_to_lactating(), MoveToLactatingRequest (+8 more)

### Community 62 - "3.8 Case Management & Strict FSM (`/api/v1/cases`)"
Cohesion: 0.18
Nodes (11): 3.8 Case Management & Strict FSM (`/api/v1/cases`), `GET /api/v1/cases`, `GET /api/v1/cases/{case_id}`, `GET /api/v1/cases/{case_id}/post-discharge-timeline`, `GET /api/v1/cases/{case_id}/referral-qr`, `POST /api/v1/cases/{case_id}/acknowledge`, `POST /api/v1/cases/{case_id}/close`, `POST /api/v1/cases/{case_id}/discharge` (+3 more)

### Community 63 - "HandoverAckViewResponse"
Cohesion: 0.16
Nodes (7): enforce_rate_limit(), ack_status(), get_public_ack_prompt(), handovers_status(), qr_status(), submit_public_ack(), HandoverAckViewResponse

### Community 64 - "test_clinical_engine.py"
Cohesion: 0.06
Nodes (40): ClinicalEvaluateApiRequest, ClinicalMeasurementRequest, evaluate_clinical_measurement(), evaluate_longitudinal_trends(), LongitudinalTrendResult, PostDischargeContext, PriorClinicalVisit, build_hbnc_schedule() (+32 more)

### Community 65 - "notification_delivery_webhook"
Cohesion: 0.24
Nodes (4): dispatch_safe_notification(), mock_sms_outbox_list(), notification_delivery_webhook(), webhooks_status()

### Community 66 - "GrowthTrajectoryCard.tsx"
Cohesion: 0.24
Nodes (14): MeasurementHistoryItem, computeVelocity(), formatShortDate(), GrowthTrajectoryCard(), renderMainChart(), renderWhzMiniStrip(), GrowthTrajectoryCardProps, MetricView (+6 more)

### Community 68 - "cdpo/schemas.py"
Cohesion: 0.24
Nodes (7): AwcCreate, AwcUpdate, IncentiveDecision, MpinReset, StaffCreate, StaffUpdate, WatchActionCreate

### Community 69 - "3.19 Tier 2 LightGBM + SHAP Priority Ranker (`/api/v1/ml`)"
Cohesion: 0.22
Nodes (9): 3.19 Tier 2 LightGBM + SHAP Priority Ranker (`/api/v1/ml`), `GET /api/v1/ml/evaluation-metrics`, `GET /api/v1/ml/model-info`, `POST /api/v1/ml/batch-score`, `POST /api/v1/ml/score`, `POST /api/v1/ml/toggle-mode`, MlEvaluationMetricsResponse, MlModelInfo (+1 more)

### Community 70 - "quality/live_queries.py"
Cohesion: 0.12
Nodes (10): compute_district_summary(), get_awc_hierarchy(), get_lgd_hierarchy_map(), LgdAwcEntry, validate_mint_lgd_hierarchy(), AwcQualityScoreResult, compute_awc_quality_scores(), _get_attr() (+2 more)

### Community 71 - "create_access_token"
Cohesion: 0.29
Nodes (5): create_access_token(), decode_access_token(), _get_jwt_secret(), _dep(), resolve_principal_from_headers()

### Community 72 - "PoshanSetu — Complete Frontend API Contract & Integration Audit"
Cohesion: 0.25
Nodes (7): 2. Portal-to-Endpoint Quick Index, 4.1 Locked Backend String Enums (`backend/app/shared/enums.py`), 4.2 End-to-End Call Recipes (5 Storyboard Flows), 4. Locked Enums & End-to-End Storyboard Flow Recipes, 5.2 Exact Mock Routing & Complete Fixtures (`frontend/src/api/mocks/index.ts`), 5. Frontend Contract Drift Audit — Zero Unresolved Drift (`frontend/src/api/` vs Live Backend), PoshanSetu — Complete Frontend API Contract & Integration Audit

### Community 73 - "compilerOptions"
Cohesion: 0.11
Nodes (18): compilerOptions, allowImportingTsExtensions, isolatedModules, jsx, lib, module, moduleResolution, noEmit (+10 more)

### Community 74 - "upload_media"
Cohesion: 0.13
Nodes (11): MediaObject, _decode_base64_payload(), get_media_bytes(), get_media_metadata(), _load_authorized_media(), media_status(), MediaMetadataResponse, _parse_optional_dt() (+3 more)

### Community 75 - "dependencies"
Cohesion: 0.15
Nodes (13): dependencies, jspdf@^2.5.2, localforage@^1.10.0, qrcode@^1.5.4, react@^18.3.1, react-dom@^18.3.1, react-i18next@^15.4.0, react-router-dom@^6.28.0 (+5 more)

### Community 76 - "autoTranslate.ts"
Cohesion: 0.20
Nodes (15): ATTRIBUTES, column(), fixAttributes(), fixText(), original, originalAttr, SKIP, startAutoTranslate() (+7 more)

### Community 77 - "print_demo_credentials.py"
Cohesion: 0.08
Nodes (21): build_nightly_worklists(), run_spawn_post_discharge_tasks(), _run_with_db(), sla_watchdog(), spawn_post_discharge_tasks(), DigestFlushResponse, DigestGroupSummary, flush_queued_digests() (+13 more)

### Community 78 - "FamilyHelpPage"
Cohesion: 0.18
Nodes (11): PhotoButton(), FamilyHeader(), FamilyHelpPage(), submitTicket(), FamilyNav(), FamilyVerifyPage(), addTicket(), callPhone() (+3 more)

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
Cohesion: 0.10
Nodes (20): quality_status(), who_lms_bundle(), adjust_height_for_posture(), calculate_who_zscores(), compute_lms_zscore(), get_compressed_lms_bundle(), _interpolate_lenhei_lms(), _load_csv_rows() (+12 more)

### Community 85 - "HandoverEventResponse"
Cohesion: 0.13
Nodes (14): asha_cosign_handover(), confirm_handover_otp(), initiate_handover(), offline_confirm_handover(), verify_qr_endpoint(), HandoverEventResponse, HandoverInitiateResponse, 3.12 Anti-Ghost Dual-Party Ration Handovers (`/api/v1/handovers`) — QR-First + Yes/No Fallback (+6 more)

### Community 86 - "test_suppression.py"
Cohesion: 0.30
Nodes (5): apply_geo_suppression(), suppress_1d_counts(), suppress_dict_counts(), suppress_table_rows(), test_small_cell_1d_and_2d_suppression_prevents_back_calculation()

### Community 87 - "auth_stub.py"
Cohesion: 0.06
Nodes (20): age_out_children_over_6y(), execute_job(), run_age_out_children_over_6y(), close_async_redis(), verify_audit_chain(), build_ndgfp_export(), get_validation_report(), AuditVerifyResponse (+12 more)

### Community 88 - "qr.py"
Cohesion: 0.29
Nodes (11): compute_qr_sig8(), _fail_verify(), _get_qr_secret(), is_yymm_expired(), sign_child_card_qr(), sign_thr_batch_qr(), _validate_token_part(), validate_yymm() (+3 more)

### Community 89 - "test_batch2_doctor_fixes.py"
Cohesion: 0.22
Nodes (10): evaluate_appetite_test(), get_appetite_test_thresholds(), _cleanup(), _create_user(), _dispose_db_pool_per_test(), _login(), test_appetite_test_brackets_and_4_level_oedema_pure(), test_batch2_anc_clinical_gates_and_audit_log() (+2 more)

### Community 90 - "MaternalBirthRecordDTO"
Cohesion: 0.29
Nodes (3): MaternalBirthRecordDTO, FhirRchParserProtocol, StubFhirRchParser

### Community 91 - "ledger.py"
Cohesion: 0.17
Nodes (12): allowed_verification_paths_for(), _assert_child_qr_active(), assert_pending_handover(), decode_qr_metadata(), _derive_ack_fields(), encode_no_qr_marker(), is_demo_mock_sms(), _maybe_deduct_thr_stock() (+4 more)

### Community 92 - "qs"
Cohesion: 0.22
Nodes (10): getCdpoBlockSummary(), listCdpoIncentives(), listCdpoSyncLogs(), listCdpoVisitLogs(), listCdpoWatchActions(), listDueImmunizations(), listSecurityIncidents(), qs() (+2 more)

### Community 93 - "3.22 District Analytics & Supply Forecast (`/api/v1/analytics`)"
Cohesion: 0.20
Nodes (10): 3.22 District Analytics & Supply Forecast (`/api/v1/analytics`), `GET /api/v1/analytics/cross-portal-dropoffs`, `GET /api/v1/analytics/district-summary`, `GET /api/v1/analytics/nfhs-benchmarks`, `GET /api/v1/analytics/random-audit-sample`, `GET /api/v1/analytics/supply-forecast`, `GET /api/v1/analytics/supply-forecast/suppressed`, `POST /api/v1/analytics/cross-portal-dropoffs/reconcile` (+2 more)

### Community 95 - "useHold"
Cohesion: 0.31
Nodes (9): installGlobalButtonHaptics(), vibrateConfirm(), vibrateHoldStep(), vibrateTap(), useHold(), keyDown(), keyUp(), start() (+1 more)

### Community 96 - "build_maternal_timeline"
Cohesion: 0.25
Nodes (3): build_maternal_timeline(), get_maternal_risk_carry_forward(), has_active_phc_consent()

### Community 97 - "UipSchedulePage.tsx"
Cohesion: 0.19
Nodes (21): getBeneficiaryImmunizations(), seedImmunizationSchedule(), upsertImmunizationRecord(), BeneficiaryImmunizationsResponse, ImmunizationRecordItem, ImmunizationUpsertInput, addDaysToIso(), buildSynthesizedChildSchedule() (+13 more)

### Community 98 - "services"
Cohesion: 0.22
Nodes (8): depends_on, ports, image, services, frontend, redis, volumes, postgres_data

### Community 99 - "config.py"
Cohesion: 0.09
Nodes (8): _cached_settings(), is_local_db_host(), _is_weak_or_dev_secret(), normalize_async_database_url(), normalize_sync_database_url(), Settings, validate_runtime_security(), test_neon_url_ssl_cors_and_jwt_alias_normalization()

### Community 101 - "args"
Cohesion: 0.25
Nodes (9): VITE_API_BASE_URL, VITE_API_MODE, VITE_ENV, VITE_USE_MOCKS, build, args, context, dockerfile (+1 more)

### Community 104 - "scripts"
Cohesion: 0.40
Nodes (5): scripts, build, dev, test, typecheck

### Community 105 - "DoctorDischargePage"
Cohesion: 0.31
Nodes (9): saveCounterReferralNote(), ageMonths(), DoctorDischargePage(), check(), confirmDischarge(), read(), updateDischarge(), feedingPlan() (+1 more)

### Community 106 - "HandoverStatus"
Cohesion: 0.43
Nodes (3): list_handovers(), HandoverListResponse, HandoverStatus

### Community 107 - "backend"
Cohesion: 0.29
Nodes (7): depends_on, ports, postgres, redis, condition, condition, backend

### Community 108 - "postgres"
Cohesion: 0.29
Nodes (7): POSTGRES_DB, POSTGRES_PASSWORD, POSTGRES_USER, environment, image, volumes, postgres

### Community 109 - "healthcheck"
Cohesion: 0.43
Nodes (7): interval, retries, start_period, test, timeout, healthcheck, healthcheck

### Community 110 - "test_security_role_matrix.py"
Cohesion: 0.12
Nodes (16): create_app(), http_exception_handler(), request_id_and_structured_logging(), unhandled_exception_handler(), validation_exception_handler(), _request_id_for(), _cleanup(), _concrete_path() (+8 more)

### Community 111 - "vite.config.ts"
Cohesion: 0.29
Nodes (6): vite@^6.0.3, vite-plugin-pwa@^0.21.1, @vitejs/plugin-react@^4.3.4, vite, vite-plugin-pwa, @vitejs/plugin-react

### Community 112 - "update_beneficiary"
Cohesion: 0.33
Nodes (3): get_beneficiary_detail(), update_beneficiary(), BeneficiaryUpdateRequest

### Community 114 - "useLocalName"
Cohesion: 0.60
Nodes (3): useLocalName(), DEVANAGARI, localName()

### Community 116 - "set_system_rls_context"
Cohesion: 0.10
Nodes (30): require_demo_mode(), reset_local_rate_limits(), reset_rate_limits(), Role, dispose_db_pool_between_tests(), _cleanup_users_and_data(), _seed_user(), _set_valid_prod_env() (+22 more)

### Community 119 - "html5-qrcode"
Cohesion: 0.67
Nodes (3): html5-qrcode@^2.3.8, readPhoto(), html5-qrcode

### Community 124 - "QualityStatus"
Cohesion: 0.07
Nodes (26): BivAssessment, check_biv(), evaluate_measurement_quality(), QualityEvaluationResult, check_longitudinal(), LongitudinalAssessment, evaluate_quality(), get_awc_scores() (+18 more)

### Community 125 - "SecurityIncident"
Cohesion: 0.13
Nodes (13): AuditLog, SecurityIncident, SystemRuntimeConfig, audit_status(), audit_verify(), create_incident(), _incident_district_filter(), _incident_response() (+5 more)

## Knowledge Gaps
- **31 thin communities (<3 nodes) omitted from report** — run `graphify query` to explore isolated nodes.

## Suggested Questions
_Questions this graph is uniquely positioned to answer:_

- **Why does `PoshanSetu — Complete Frontend API Contract & Integration Audit` connect `PoshanSetu — Complete Frontend API Contract & Integration Audit` to `3. Complete Endpoint Reference (All 102 Paths / 103 Operations)`, `IdentityMintRequest`?**
  _High betweenness centrality (0.273) - this node is a cross-community bridge._
- **Are the 94 inferred relationships involving `Role` (e.g. with `query_live_cross_portal_dropoffs()` and `PrincipalWithPrefs`) actually correct?**
  _`Role` has 94 INFERRED edges - model-reasoned connections that need verification._
- **Should `client.ts` be split into smaller, more focused modules?**
  _Cohesion score 0.032431825833239815 - nodes in this community are weakly interconnected._
- **Why does `3. Complete Endpoint Reference (All 102 Paths / 103 Operations)` connect `3. Complete Endpoint Reference (All 102 Paths / 103 Operations)` to `test_clinical_engine.py`, `identity/schemas.py`, `3.19 Tier 2 LightGBM + SHAP Priority Ranker (`/api/v1/ml`)`, `auth/service.py`, `PoshanSetu — Complete Frontend API Contract & Integration Audit`, `consent/service.py`, `transitions.py`, `HandoverEventResponse`, `handovers/router.py`, `pipeline.py`, `3.22 District Analytics & Supply Forecast (`/api/v1/analytics`)`, `3.8 Case Management & Strict FSM (`/api/v1/cases`)`?**
  _High betweenness centrality (0.261) - this node is a cross-community bridge._
- **Are the 3 inferred relationships involving `apply_rls_context()` (e.g. with `auth_stub.py` and ``GET /api/v1/cases``) actually correct?**
  _`apply_rls_context()` has 3 INFERRED edges - model-reasoned connections that need verification._
- **Should `identity/service.py` be split into smaller, more focused modules?**
  _Cohesion score 0.07103825136612021 - nodes in this community are weakly interconnected._
- **Why does `get_now()` connect `.resend_otp` to `apply_rls_context`, `identity/service.py`, `enums.py`, `asha/router.py`, `oversight/router.py`, `auth/service.py`, `3. Complete Endpoint Reference (All 102 Paths / 103 Operations)`, `seed_gadchiroli.py`, `get_now`, `run_splink_linkage`, `Beneficiary`, `log_audit_event`, `transitions.py`, `set_system_rls_context`, `test_handovers.py`, `upsert_record`, `identity/schemas.py`, `pipeline.py`, `stock/service.py`, `test_dev_b_spec_audit.py`, `dispatcher.py`, `cases/schemas.py`, `demo/router.py`, `test_fhir.py`, `test_ml_ranker.py`, `NotificationDispatcherProtocol`, `consent/service.py`, `.get_phc_inbox`, `beneficiary/service.py`, `IdentityService`, `sqlalchemy`, `IdentityMintRequest`, `analytics/router.py`, `handovers/router.py`, `identity/router.py`, `test_clinical_engine.py`, `notification_delivery_webhook`, `quality/live_queries.py`, `create_access_token`, `upload_media`, `print_demo_credentials.py`, `who_lms.py`, `auth_stub.py`, `qr.py`, `test_batch2_doctor_fixes.py`, `ledger.py`, `build_maternal_timeline`, `test_security_role_matrix.py`, `.get_kpi`, `set_system_rls_context`, `QualityStatus`, `SecurityIncident`?**
  _High betweenness centrality (0.163) - this node is a cross-community bridge._