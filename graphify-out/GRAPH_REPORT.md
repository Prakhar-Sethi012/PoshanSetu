# Graph Report - PoshanSetu  (2026-12-08)

## Corpus Check
- 344 files · ~373,780 words
- Verdict: corpus is large enough that graph structure adds value.
- Unclassified: 26 file(s) not represented in the graph (top: (none) 11, .csv 11, .example 1)

## Summary
- 4129 nodes · 17690 edges · 114 communities (80 shown, 34 thin omitted)
- Extraction: 92% EXTRACTED · 8% INFERRED · 0% AMBIGUOUS · INFERRED: 1394 edges (avg confidence: 0.93)
- Token cost: 0 input · 0 output

## Graph Freshness
- Built from commit: `4b4acc77`
- Run `git rev-parse HEAD` and compare to check if the graph is stale.
- Run `graphify update .` after code changes (no API cost).

## Community Hubs (Navigation)
- App.tsx
- seed_phase3.py
- set_system_rls_context
- 3.21 Notification Firewall, Digest Queue & Templates (`/api/v1/webhooks`, `/api/v1/notifications`)
- sqlalchemy
- types.ts
- SignaturePad
- beneficiary/service.py
- auth/service.py
- ExtraPages.tsx
- ConsentGrantResponse
- CasePages.tsx
- 3. Complete Endpoint Reference (All 102 Paths / 103 Operations)
- get_now
- SecurityIncident
- DashboardPage.tsx
- EvaluatedMeasurementDTO
- engine.py
- FamilyDashboard.tsx
- main.py
- pipeline.py
- phase3Client.ts
- oversight/service.py
- useStitch
- apply_rls_context
- typing
- test_ml_ranker.py
- mocks/index.ts
- 0001_initial_schema.py
- ConsentService
- usePrincipal
- stock/service.py
- MeasurePages.tsx
- AshaVisit
- test_dev_b_spec_audit.py
- phase4Client.ts
- test_phase4_voice_notif_analytics.py
- AsyncSession
- demo/service.py
- PoshanApiClient
- getMockFixture
- portalState.ts
- parser.py
- ledger.py
- CdpoMorePages.tsx
- test_validation_and_refactors_batch2.py
- identity/router.py
- enums.py
- get_redis_client
- cases/router.py
- 3.6 DPDP Act 2023 Granular Consent (`/api/v1/consent`)
- package.json
- create_access_token
- ChildPages.tsx
- test_handovers.py
- PoshanSetu — Complete Frontend API Contract & Integration Audit
- dispose_db_pool_between_tests
- analytics/router.py
- handovers/router.py
- splink_engine.py
- AuditLog
- _dispose_db_pool_per_test
- 3.8 Case Management & Strict FSM (`/api/v1/cases`)
- media/router.py
- validate_maternal_lmp_and_week
- upsert_record
- 5.3 Strict TypeScript Model Sync (`frontend/src/api/types.ts`)
- DashboardPage.tsx
- compilerOptions
- reset_local_mo_caps
- dependencies
- autoTranslate.ts
- 3.12 Anti-Ghost Dual-Party Ration Handovers (`/api/v1/handovers`) — QR-First + Yes/No Fallback
- _validate_child_qr_choice
- i18n/index.ts
- AncManagement.tsx
- CitizenPages.tsx
- seed_gadchiroli.py
- identity/schemas.py
- qr.py
- 3.22 District Analytics & Supply Forecast (`/api/v1/analytics`)
- test_section5_observability_health_ml_and_production_mode
- useHold
- splink_router.py
- 3.17 Anthropometric Quality Guardian (`/api/v1/quality`)
- IngestionBatch
- AwcQualityScore
- scripts
- active_consent_filters
- MlRiskScore
- NotificationLog
- _dispose_db_pool
- _dispose_db_pool
- _dispose_db_pool
- test_security_role_matrix.py
- README.md

## God Nodes (most connected - your core abstractions)
1. `get_now()` - 243 edges
2. `set_system_rls_context()` - 206 edges
3. `Principal` - 190 edges
4. `Role` - 176 edges
5. `log_audit_event()` - 166 edges
6. `apply_rls_context()` - 140 edges
7. `Icon()` - 128 edges
8. `Header()` - 115 edges
9. `LanguageSelect()` - 115 edges
10. `post()` - 111 edges

## Surprising Connections (you probably didn't know these)
- ``GET /health`` --references--> `get_now()`  [INFERRED]
  docs/FRONTEND_API_CONTRACT.md → backend/app/shared/clock.py
- ``POST /api/v1/consent/{consent_id}/revoke`` --references--> `ConsentGrantResponse`  [INFERRED]
  docs/FRONTEND_API_CONTRACT.md → backend/app/consent/schemas.py
- ``POST /api/v1/consent/initiate-otp`` --references--> `InitiateOtpRequest`  [INFERRED]
  docs/FRONTEND_API_CONTRACT.md → backend/app/consent/schemas.py
- ``GET /api/v1/audit/verify`` --references--> `AuditVerifyResponse`  [INFERRED]
  docs/FRONTEND_API_CONTRACT.md → backend/app/governance/schemas.py
- `Role-Based Data Shaping Rules (`view` Discriminator Unions)` --references--> `ConsentGrant`  [INFERRED]
  docs/FRONTEND_API_CONTRACT.md → backend/app/identity/models.py

## Import Cycles
- None detected.

## Communities (114 total, 34 thin omitted)

### Community 0 - "App.tsx"
Cohesion: 0.07
Nodes (102): App(), ArrivalRoute(), CaseRoute(), EVERYONE, FRONTLINE, HomePage(), InboxRoute(), Loading() (+94 more)

### Community 1 - "seed_phase3.py"
Cohesion: 0.12
Nodes (13): AdolescentAssessment, AwcDailyStatus, AwcDailyTrack, HomeVisit, BeneficiaryKycFrs, compute_phonetic_surname(), encrypt_pii(), hmac_aadhaar() (+5 more)

### Community 2 - "set_system_rls_context"
Cohesion: 0.05
Nodes (84): AuthSession, SyncProcessedEvent, User, hash_mpin(), CaseRecord, MeasurementReadOnly, PostDischargeTask, build_discharge_bundle() (+76 more)

### Community 3 - "3.21 Notification Firewall, Digest Queue & Templates (`/api/v1/webhooks`, `/api/v1/notifications`)"
Cohesion: 0.29
Nodes (6): FlushDigestRequest, NotificationWebhookPayload, 3.21 Notification Firewall, Digest Queue & Templates (`/api/v1/webhooks`, `/api/v1/notifications`), `GET /api/v1/webhooks/templates`, `POST /api/v1/notifications/flush-digest`, `POST /api/v1/webhooks/dispatch-safe`

### Community 4 - "sqlalchemy"
Cohesion: 0.08
Nodes (23): build_nightly_worklists(), run_build_nightly_worklists(), run_missed_anc_watchdog(), run_sla_watchdog(), run_spawn_post_discharge_tasks(), _run_with_db(), sla_watchdog(), spawn_post_discharge_tasks() (+15 more)

### Community 5 - "types.ts"
Cohesion: 0.02
Nodes (100): `POST /api/v1/webhooks/notifications`, AcknowledgementAssuranceLevel, AncInterventionHistoryItem, AntiCollusionIndicator, AntiCollusionIndicatorCode, AppetiteTestResponse, AuditVerifyResult, AwcVisitRecord (+92 more)

### Community 6 - "SignaturePad"
Cohesion: 0.47
Nodes (4): SignaturePad(), move(), point(), start()

### Community 7 - "beneficiary/service.py"
Cohesion: 0.07
Nodes (65): AuthOtpStore, hash_auth_otp(), verify_auth_otp_hash(), AuthorizedNominee, BeneficiaryAuthAccount, FamilyRegistrationRequest, GrievanceTicket, HouseholdMember (+57 more)

### Community 8 - "auth/service.py"
Cohesion: 0.07
Nodes (57): auth_status(), forgot_mpin_initiate(), initiate_mobile_update(), login(), logout(), me(), process_sync_outbox(), refresh() (+49 more)

### Community 9 - "ExtraPages.tsx"
Cohesion: 0.04
Nodes (82): API_MODE, ApiClientConfig, ApiError, ApiErrorOptions, ApiMode, DEFAULT_CONFIG, InternalRequestOptions, KnownHttpErrorStatus (+74 more)

### Community 10 - "ConsentGrantResponse"
Cohesion: 0.27
Nodes (7): offline_witness(), renew_consent(), revoke_consent(), verify_otp(), ConsentGrantResponse, _assert_beneficiary_household_access(), _to_grant_response()

### Community 11 - "CasePages.tsx"
Cohesion: 0.07
Nodes (56): usePortalState(), CaseListResponse, CaseWorklistItem, PhcInboxItem, PostDischargeTimelineResponse, OnlinePill(), resources, FORM (+48 more)

### Community 12 - "3. Complete Endpoint Reference (All 102 Paths / 103 Operations)"
Cohesion: 0.07
Nodes (28): 3.10 CDPO Triage Circuit Breakers (`/api/v1/cdpo`), 3.13 Public Zero-PII 1-Tap Handover Acknowledgment (`/api/v1/ack`), 3.14 Audit Hash-Chain Verification (`/api/v1/audit`), 3.15 Governance & NDGFP Open Data Export (`/api/v1/governance`), 3.1 System Health (`/health`), 3.20 Bhashini Multilingual Voice Triage (`/api/v1/voice`), 3.24 Module Readiness Probes (`22` `/*/status` Endpoints), 3.3 Offline Sync Outbox (`/api/v1/sync`) (+20 more)

### Community 13 - "get_now"
Cohesion: 0.08
Nodes (46): toggle_vhsnd_mobilization(), approve_registration_request(), create_home_visit(), get_centre_status(), get_daily_track(), list_home_visits(), list_registration_requests(), list_women_and_adolescents() (+38 more)

### Community 14 - "SecurityIncident"
Cohesion: 0.11
Nodes (20): verify_audit_chain(), SecurityIncident, build_ndgfp_export(), audit_status(), audit_verify(), create_incident(), get_validation_report(), _incident_district_filter() (+12 more)

### Community 15 - "DashboardPage.tsx"
Cohesion: 0.05
Nodes (46): SessionHooks, phase3Client, HandoverKpiResponse, MeasurementListResponse, errorKey(), IconName, PATHS, HoldButtonProps (+38 more)

### Community 16 - "EvaluatedMeasurementDTO"
Cohesion: 0.05
Nodes (45): ClinicalEvaluateApiRequest, ClinicalMeasurementRequest, evaluate_clinical_measurement(), evaluate_longitudinal_trends(), LongitudinalTrendResult, PostDischargeContext, PriorClinicalVisit, build_hbnc_schedule() (+37 more)

### Community 17 - "engine.py"
Cohesion: 0.04
Nodes (52): compute_district_summary(), BivAssessment, check_biv(), AwcQualityScoreResult, compute_awc_quality_scores(), _get_attr(), evaluate_measurement_quality(), QualityEvaluationResult (+44 more)

### Community 18 - "FamilyDashboard.tsx"
Cohesion: 0.19
Nodes (24): useWords(), useLocalName(), localName(), FamilyNav(), FamilyDashboardPage(), FamilyQrPage(), FamilyServicePage(), History() (+16 more)

### Community 19 - "main.py"
Cohesion: 0.07
Nodes (30): hash_consent_otp(), OtpStore, verify_consent_otp_hash(), _cached_settings(), get_settings(), _is_weak_or_dev_secret(), require_demo_mode(), Settings (+22 more)

### Community 20 - "pipeline.py"
Cohesion: 0.10
Nodes (25): compute_row_sha256(), InMemoryFingerprintRegistry, _normalize_value(), _child_canonical_fields(), _fhir_immunization_vaccine_code(), ingest_poshan_file(), ingest_rch_csv(), ingest_rch_fhir_bundle() (+17 more)

### Community 21 - "phase3Client.ts"
Cohesion: 0.06
Nodes (58): handlePhase3Mock(), MOCK_LOW_STOCK_THRESHOLDS, MOCK_STOCK_DISPLAY_NAMES, mockCentreStatus, mockDailyChildren, mockFraudAlerts, mockGrievances, mockHomeVisits (+50 more)

### Community 22 - "oversight/service.py"
Cohesion: 0.12
Nodes (27): SupervisionVisit, WorkerTask, create_centre_visit(), create_worker_task(), list_centre_visits(), list_centre_workers(), list_fraud_alerts(), list_oversight_grievances() (+19 more)

### Community 23 - "useStitch"
Cohesion: 0.15
Nodes (12): PhotoButton(), useStitch(), CategoryChangesPage(), MigratedOut(), MigrateIn(), MigrationPage(), MoveToLactatingPage(), TenurePage() (+4 more)

### Community 24 - "apply_rls_context"
Cohesion: 0.10
Nodes (52): AwcDirectory, CdpoWatchAction, IncentiveApproval, _action_response(), _approval_response(), _awc_response(), get_awcs(), get_block_summary() (+44 more)

### Community 25 - "typing"
Cohesion: 0.04
Nodes (52): upgrade(), get_active_phc_consent_map(), _awc_lookup(), _normalize_row_dict(), _parse_bool(), _parse_date(), _parse_migration_and_school(), _parse_optional_bool() (+44 more)

### Community 26 - "test_ml_ranker.py"
Cohesion: 0.07
Nodes (35): persist_tier2_ml_mode(), sync_tier2_ml_mode_from_db(), ChildMlFeatures, map_shap_drivers_to_actions(), ProtocolActionItem, batch_score_beneficiaries(), evaluation_metrics(), ml_status() (+27 more)

### Community 27 - "mocks/index.ts"
Cohesion: 0.03
Nodes (84): ASSURANCE, buildSectorSample(), CHILD_NAMES, ConsentChoices, day(), iso(), MOCK_APPETITE_TEST, MOCK_AUDIT_VERIFY (+76 more)

### Community 28 - "0001_initial_schema.py"
Cohesion: 0.12
Nodes (5): upgrade(), upgrade(), upgrade(), upgrade(), upgrade()

### Community 29 - "ConsentService"
Cohesion: 0.30
Nodes (9): consent_status(), get_consent_history(), initiate_otp(), ConsentHistoryResponse, InitiateOtpRequest, InitiateOtpResponse, OfflineWitnessConsentRequest, VerifyOtpRequest (+1 more)

### Community 30 - "usePrincipal"
Cohesion: 0.06
Nodes (96): getAccountabilityKpis(), getSystemValidationReport(), HandoverListResponse, HandoverStatus, NoQrReason, PhcInboxResponse, QrChildCardSignResponse, usePrincipal() (+88 more)

### Community 31 - "stock/service.py"
Cohesion: 0.18
Nodes (22): StockItemType, StockLedgerEntry, StockOrder, create_stock_order(), get_stock_summary(), receive_stock_order(), record_stock_count(), record_stock_intake() (+14 more)

### Community 32 - "MeasurePages.tsx"
Cohesion: 0.04
Nodes (62): saveDoctorTriage(), AshaVisitApiItem, BeneficiaryDetailNamedResponse, BeneficiaryDetailResponse, CaseDetail, EvaluatedMeasurement, newEventId(), OutboxState (+54 more)

### Community 33 - "AshaVisit"
Cohesion: 0.14
Nodes (25): AshaVisit, CommunityMuacScreening, FrontlineFlag, VhsndMobilization, acknowledge_frontline_flag(), asha_status(), AshaVisitCompleteRequest, AshaVisitCreateRequest (+17 more)

### Community 34 - "test_dev_b_spec_audit.py"
Cohesion: 0.05
Nodes (26): _get_fernet(), extract_features_from_history(), _compute_file_sha256(), load_or_train_tier2_bundle(), _sha256_sidecar_path(), _sigmoid(), train_and_save_tier2_models(), assert_no_pii_in_template_vars() (+18 more)

### Community 35 - "phase4Client.ts"
Cohesion: 0.06
Nodes (64): asRecord(), awcs, currentFreezeState(), currentMonth, ensureIncentives(), handlePhase4Mock(), immunizationRecords, incentives (+56 more)

### Community 36 - "test_phase4_voice_notif_analytics.py"
Cohesion: 0.16
Nodes (13): _extract_ulca_endpoint(), _get_ulca_pipeline_config(), run_voice_triage(), _normalize_spoken_numbers(), parse_clinical_voice(), _parse_int_token(), VoiceTriageRequest, VoiceTriageResponse (+5 more)

### Community 37 - "AsyncSession"
Cohesion: 0.20
Nodes (8): bind_beneficiary_ids(), erase_beneficiary_dpdp(), get_beneficiary_detail(), identity_status(), list_beneficiaries(), mint_beneficiary(), soft_delete_beneficiary(), update_beneficiary()

### Community 38 - "demo/service.py"
Cohesion: 0.15
Nodes (17): demo_status(), reset_demo(), switch_role(), time_warp(), DemoResetResponse, DemoSwitchRoleRequest, DemoSwitchRoleResponse, DemoTimeWarpRequest (+9 more)

### Community 39 - "PoshanApiClient"
Cohesion: 0.09
Nodes (10): 5.1 Transport, Auth Lifecycle & HTTP Client Fixes (`frontend/src/api/client.ts`), clearPersistedAuthState(), deviceIdFor(), isDemoFrontendEnv(), PoshanApiClient, failed(), shiftSampleDates(), shift() (+2 more)

### Community 40 - "getMockFixture"
Cohesion: 0.08
Nodes (36): ackMockGiven(), buildMockSupplyForecast(), buildPostDischargeTimeline(), changeMockCase(), defaultConsentsMap(), getLiveMockCases(), getMockFixture(), givenToHandover() (+28 more)

### Community 41 - "portalState.ts"
Cohesion: 0.08
Nodes (35): addAwwNewCaseFlag(), addCommunityMuac(), AshaScheduledVisit, AwwNewCaseFlag, CommunityMuacRecord, completeAshaVisit(), ComplicationKey, CounterReferralNote (+27 more)

### Community 42 - "parser.py"
Cohesion: 0.12
Nodes (16): _extract_awc_id(), _extract_codes(), _extract_patient_name(), _extract_source_ref(), FhirRchParser, _get_bucket(), _match_subject_key(), _parse_date() (+8 more)

### Community 43 - "ledger.py"
Cohesion: 0.13
Nodes (17): HandoverAckService, allowed_verification_paths_for(), _assert_child_qr_active(), assert_pending_handover(), decode_qr_metadata(), _derive_ack_fields(), encode_no_qr_marker(), is_demo_mock_sms() (+9 more)

### Community 44 - "CdpoMorePages.tsx"
Cohesion: 0.08
Nodes (51): computeCdpoIncentives(), createCdpoAwc(), createCdpoStaff(), createCdpoWatchAction(), decideCdpoIncentive(), getCdpoBlockSummary(), getCdpoWatchList(), getMaternalTimeline() (+43 more)

### Community 45 - "test_validation_and_refactors_batch2.py"
Cohesion: 0.21
Nodes (4): spawn_post_discharge_tasks_for_case(), _cleanup(), _seed_user(), test_section5_cursor_pagination_role_views_splits_and_pinned_deps()

### Community 46 - "identity/router.py"
Cohesion: 0.30
Nodes (15): CategoryChangeItem, list_category_changes(), list_tenure_records(), migrate_beneficiary(), MigrateBeneficiaryRequest, MigrateBeneficiaryResponse, move_to_lactating(), MoveToLactatingRequest (+7 more)

### Community 47 - "enums.py"
Cohesion: 0.04
Nodes (68): CaseIntakeService, _is_express_lane_eligible(), _load_awc_hierarchy_map(), _resolve_org_scope(), BlockTriageState, ShadowAlertLog, apply_express_lane_routing(), _cap_key() (+60 more)

### Community 49 - "cases/router.py"
Cohesion: 0.04
Nodes (78): _ensure_urgent_phc_case(), CaseDischargeService, _validate_measurement(), _validate_structured_proof(), _validate_discharge_weight_plausibility(), validate_ownership_invariants(), validate_transition(), _resolve_role_owner() (+70 more)

### Community 50 - "3.6 DPDP Act 2023 Granular Consent (`/api/v1/consent`)"
Cohesion: 0.33
Nodes (6): 3.6 DPDP Act 2023 Granular Consent (`/api/v1/consent`), `GET /api/v1/consent/{pseudonym_id}`, `POST /api/v1/consent/{consent_id}/revoke`, `POST /api/v1/consent/initiate-otp`, `POST /api/v1/consent/offline-witness`, `POST /api/v1/consent/verify`

### Community 51 - "package.json"
Cohesion: 0.10
Nodes (27): devDependencies, autoprefixer@^10.7.1, postcss@^8.5.34, tailwindcss@^3.4.17, @types/qrcode@^1.5.5, @types/react@^18.3.12, @types/react-dom@^18.3.1, typescript@^5.6.3 (+19 more)

### Community 52 - "create_access_token"
Cohesion: 0.50
Nodes (3): create_access_token(), decode_access_token(), _get_jwt_secret()

### Community 53 - "ChildPages.tsx"
Cohesion: 0.04
Nodes (98): apiClient, getBeneficiaryImmunizations(), seedImmunizationSchedule(), upsertImmunizationRecord(), ConsentGrantsPayload, ConsentHistoryResponse, InitiateOtpResponse, MeasurementHistoryItem (+90 more)

### Community 54 - "test_handovers.py"
Cohesion: 0.23
Nodes (13): QrBatch, handover_anticollusion_check(), _resolve_supervisor_for_aww(), run_handover_anticollusion_check(), _run_with_db(), _cleanup_handover_data(), _login_map(), _seed_handover_users() (+5 more)

### Community 55 - "PoshanSetu — Complete Frontend API Contract & Integration Audit"
Cohesion: 0.18
Nodes (7): IdentityMintRequest, 1.1 Local Development Server, 1.2 Authentication Modes, 1.3 Role-Based Payload Differences & HTTP Error Cheat Sheet, 1. Quickstart, Base URL & Authentication Rules, Role-Based Data Shaping Rules (`view` Discriminator Unions), Structured Error Format & HTTP Error Codes Cheat Sheet

### Community 57 - "analytics/router.py"
Cohesion: 0.05
Nodes (49): AwcVisitRecord, _build_gadchiroli_convergence_inputs(), _build_ml_features_for_event(), _classify_high_risk_gap(), CrossPortalConvergenceResponse, CrossPortalDropoffAlert, CrossPortalReconcileRequest, detect_cross_portal_dropoffs() (+41 more)

### Community 58 - "handovers/router.py"
Cohesion: 0.10
Nodes (40): enforce_rate_limit(), HandoverLedgerService, ack_status(), asha_cosign_handover(), confirm_handover_otp(), get_handover_kpi(), get_public_ack_prompt(), handovers_status() (+32 more)

### Community 59 - "splink_engine.py"
Cohesion: 0.14
Nodes (14): MotherChildLink, SplinkReviewQueue, SplinkQueuePseudonymisedItem, SplinkQueueSupervisorItem, _build_splink_settings(), _first_token(), link_mother_child_records(), _create_link() (+6 more)

### Community 62 - "3.8 Case Management & Strict FSM (`/api/v1/cases`)"
Cohesion: 0.18
Nodes (11): 3.8 Case Management & Strict FSM (`/api/v1/cases`), `GET /api/v1/cases`, `GET /api/v1/cases/{case_id}`, `GET /api/v1/cases/{case_id}/post-discharge-timeline`, `GET /api/v1/cases/{case_id}/referral-qr`, `POST /api/v1/cases/{case_id}/acknowledge`, `POST /api/v1/cases/{case_id}/close`, `POST /api/v1/cases/{case_id}/discharge` (+3 more)

### Community 63 - "media/router.py"
Cohesion: 0.16
Nodes (11): MediaObject, _decode_base64_payload(), get_media_bytes(), get_media_metadata(), _load_authorized_media(), media_status(), MediaMetadataResponse, _parse_optional_dt() (+3 more)

### Community 68 - "upsert_record"
Cohesion: 0.13
Nodes (20): ImmunizationRecord, get_beneficiary_immunizations(), get_due_immunizations(), get_schedule_defaults(), post_immunization_record(), post_seed_schedule(), ImmunizationRecordWrite, _add_months() (+12 more)

### Community 69 - "5.3 Strict TypeScript Model Sync (`frontend/src/api/types.ts`)"
Cohesion: 0.08
Nodes (24): 2. Portal-to-Endpoint Quick Index, 3.19 Tier 2 LightGBM + SHAP Priority Ranker (`/api/v1/ml`), 4.1 Locked Backend String Enums (`backend/app/shared/enums.py`), 4.2 End-to-End Call Recipes (5 Storyboard Flows), 4. Locked Enums & End-to-End Storyboard Flow Recipes, 5.2 Exact Mock Routing & Complete Fixtures (`frontend/src/api/mocks/index.ts`), 5.3 Strict TypeScript Model Sync (`frontend/src/api/types.ts`), 5. Frontend Contract Drift Audit — Zero Unresolved Drift (`frontend/src/api/` vs Live Backend) (+16 more)

### Community 70 - "DashboardPage.tsx"
Cohesion: 0.06
Nodes (77): MaternalTimelineCard(), MaternalTimelineCardProps, Choices(), Notice(), TextField(), HoldButton(), PhotoProof(), submit() (+69 more)

### Community 73 - "compilerOptions"
Cohesion: 0.11
Nodes (18): compilerOptions, allowImportingTsExtensions, isolatedModules, jsx, lib, module, moduleResolution, noEmit (+10 more)

### Community 74 - "reset_local_mo_caps"
Cohesion: 0.24
Nodes (10): reset_local_mo_caps(), reset_mo_caps_async(), reset_mo_cap_store(), _cleanup_express(), RecordingNotifier, _seed_beneficiaries(), _seed_express_users(), test_daily_mo_cap_overflow_and_measurement_only_sam_isolation() (+2 more)

### Community 75 - "dependencies"
Cohesion: 0.12
Nodes (16): dependencies, html5-qrcode@^2.3.8, jspdf@^2.5.2, localforage@^1.10.0, qrcode@^1.5.4, react@^18.3.1, react-dom@^18.3.1, react-i18next@^15.4.0 (+8 more)

### Community 76 - "autoTranslate.ts"
Cohesion: 0.19
Nodes (15): ATTRIBUTES, column(), fixAttributes(), fixText(), original, originalAttr, SKIP, startAutoTranslate() (+7 more)

### Community 77 - "3.12 Anti-Ghost Dual-Party Ration Handovers (`/api/v1/handovers`) — QR-First + Yes/No Fallback"
Cohesion: 0.33
Nodes (6): 3.12 Anti-Ghost Dual-Party Ration Handovers (`/api/v1/handovers`) — QR-First + Yes/No Fallback, `GET /api/v1/handovers`, `GET /api/v1/handovers/kpi`, `POST /api/v1/handovers/asha-cosign`, `POST /api/v1/handovers/initiate`, `POST /api/v1/handovers/offline-confirm`

### Community 81 - "AncManagement.tsx"
Cohesion: 0.13
Nodes (25): AncInterventionResponse, PhcAncAlertItem, AncApiActionType, AncClearanceDraft, AncClearanceType, AncManagementList(), handleVitalsChange(), openStage1Editor() (+17 more)

### Community 82 - "CitizenPages.tsx"
Cohesion: 0.07
Nodes (39): CATEGORIES, CENTRES, eddFromWeek(), FAMILY_TABS, FamilyHeader(), FamilyHelpPage(), submitTicket(), FamilyProfilePage() (+31 more)

### Community 84 - "seed_gadchiroli.py"
Cohesion: 0.05
Nodes (38): get_awc_hierarchy(), get_lgd_hierarchy_map(), LgdAwcEntry, validate_mint_lgd_hierarchy(), IdentityService, _validate_mint_scope(), _scoped_lgd_awcs(), BeneficiaryMintDTO (+30 more)

### Community 87 - "identity/schemas.py"
Cohesion: 0.22
Nodes (11): BeneficiaryDetailNamedResponse, BeneficiaryDetailPseudonymisedResponse, BeneficiaryIdsBindRequest, BeneficiaryIdsBindResponse, BeneficiaryListResponse, BeneficiaryPhcConsentedResponse, BeneficiaryUpdateRequest, MotherChildLinkResultItem (+3 more)

### Community 88 - "qr.py"
Cohesion: 0.23
Nodes (13): ChildQrCard, compute_qr_sig8(), _fail_verify(), _get_qr_secret(), is_yymm_expired(), QrService, sign_child_card_qr(), sign_thr_batch_qr() (+5 more)

### Community 93 - "3.22 District Analytics & Supply Forecast (`/api/v1/analytics`)"
Cohesion: 0.20
Nodes (10): 3.22 District Analytics & Supply Forecast (`/api/v1/analytics`), `GET /api/v1/analytics/cross-portal-dropoffs`, `GET /api/v1/analytics/district-summary`, `GET /api/v1/analytics/nfhs-benchmarks`, `GET /api/v1/analytics/random-audit-sample`, `GET /api/v1/analytics/supply-forecast`, `GET /api/v1/analytics/supply-forecast/suppressed`, `POST /api/v1/analytics/cross-portal-dropoffs/reconcile` (+2 more)

### Community 95 - "useHold"
Cohesion: 0.31
Nodes (9): installGlobalButtonHaptics(), vibrateConfirm(), vibrateHoldStep(), vibrateTap(), useHold(), keyDown(), keyUp(), start() (+1 more)

### Community 98 - "splink_router.py"
Cohesion: 0.19
Nodes (15): SplinkQueueResponse, SplinkResolveRequest, SplinkResolveResponse, SplinkRunRequest, SplinkRunResponse, _cascade_beneficiary_references(), SplinkService, get_splink_queue() (+7 more)

### Community 99 - "3.17 Anthropometric Quality Guardian (`/api/v1/quality`)"
Cohesion: 0.50
Nodes (4): 3.17 Anthropometric Quality Guardian (`/api/v1/quality`), `GET /api/v1/quality/awc-scores`, `GET /api/v1/quality/scale-drift-alerts`, `GET /api/v1/quality/who-lms-bundle`

### Community 104 - "scripts"
Cohesion: 0.40
Nodes (5): scripts, build, dev, test, typecheck

### Community 105 - "active_consent_filters"
Cohesion: 0.17
Nodes (4): build_maternal_timeline(), get_maternal_risk_carry_forward(), active_consent_filters(), has_active_phc_consent()

### Community 116 - "test_security_role_matrix.py"
Cohesion: 0.10
Nodes (31): reset_rate_limits(), _cleanup_users_and_data(), _seed_user(), _set_valid_prod_env(), test_c1_dev_b_and_status_endpoints_require_jwt_and_rbac(), test_c4_consent_and_handover_otp_lockout_salted_hmac_and_ack_rate_limit(), test_c4_login_rate_limit_constant_time_and_reset(), test_c5_qr_batch_ownership_and_resign_conflict() (+23 more)

## Knowledge Gaps
- **34 thin communities (<3 nodes) omitted from report** — run `graphify query` to explore isolated nodes.

## Suggested Questions
_Questions this graph is uniquely positioned to answer:_

- **Why does `PoshanSetu — Complete Frontend API Contract & Integration Audit` connect `5.3 Strict TypeScript Model Sync (`frontend/src/api/types.ts`)` to `3. Complete Endpoint Reference (All 102 Paths / 103 Operations)`, `PoshanSetu — Complete Frontend API Contract & Integration Audit`?**
  _High betweenness centrality (0.299) - this node is a cross-community bridge._
- **Are the 75 inferred relationships involving `Principal` (e.g. with `query_live_cross_portal_dropoffs()` and `resend_otp()`) actually correct?**
  _`Principal` has 75 INFERRED edges - model-reasoned connections that need verification._
- **Should `App.tsx` be split into smaller, more focused modules?**
  _Cohesion score 0.06768253968253968 - nodes in this community are weakly interconnected._
- **Why does `3. Complete Endpoint Reference (All 102 Paths / 103 Operations)` connect `3. Complete Endpoint Reference (All 102 Paths / 103 Operations)` to `splink_router.py`, `3.17 Anthropometric Quality Guardian (`/api/v1/quality`)`, `3.21 Notification Firewall, Digest Queue & Templates (`/api/v1/webhooks`, `/api/v1/notifications`)`, `5.3 Strict TypeScript Model Sync (`frontend/src/api/types.ts`)`, `demo/service.py`, `auth/service.py`, `3.12 Anti-Ghost Dual-Party Ration Handovers (`/api/v1/handovers`) — QR-First + Yes/No Fallback`, `EvaluatedMeasurementDTO`, `3.6 DPDP Act 2023 Granular Consent (`/api/v1/consent`)`, `typing`, `handovers/router.py`, `3.22 District Analytics & Supply Forecast (`/api/v1/analytics`)`, `3.8 Case Management & Strict FSM (`/api/v1/cases`)`?**
  _High betweenness centrality (0.275) - this node is a cross-community bridge._
- **Are the 105 inferred relationships involving `Role` (e.g. with `query_live_cross_portal_dropoffs()` and `PrincipalWithPrefs`) actually correct?**
  _`Role` has 105 INFERRED edges - model-reasoned connections that need verification._
- **Should `seed_phase3.py` be split into smaller, more focused modules?**
  _Cohesion score 0.11553030303030302 - nodes in this community are weakly interconnected._
- **Why does `get_now()` connect `get_now` to `seed_phase3.py`, `set_system_rls_context`, `sqlalchemy`, `beneficiary/service.py`, `auth/service.py`, `ConsentGrantResponse`, `3. Complete Endpoint Reference (All 102 Paths / 103 Operations)`, `SecurityIncident`, `EvaluatedMeasurementDTO`, `engine.py`, `main.py`, `pipeline.py`, `oversight/service.py`, `apply_rls_context`, `test_ml_ranker.py`, `ConsentService`, `stock/service.py`, `AshaVisit`, `test_dev_b_spec_audit.py`, `test_phase4_voice_notif_analytics.py`, `demo/service.py`, `ledger.py`, `test_validation_and_refactors_batch2.py`, `identity/router.py`, `enums.py`, `get_redis_client`, `cases/router.py`, `create_access_token`, `test_handovers.py`, `PoshanSetu — Complete Frontend API Contract & Integration Audit`, `analytics/router.py`, `handovers/router.py`, `media/router.py`, `validate_maternal_lmp_and_week`, `upsert_record`, `seed_gadchiroli.py`, `identity/schemas.py`, `qr.py`, `splink_router.py`, `active_consent_filters`, `test_security_role_matrix.py`?**
  _High betweenness centrality (0.123) - this node is a cross-community bridge._