from datetime import date, datetime
from typing import Protocol
from pydantic import BaseModel, Field
from sqlalchemy.ext.asyncio import AsyncSession
from app.shared.enums import BivRootCause, CaseStatus, ClinicalFlag, QualityStatus


class EvaluatedMeasurementDTO(BaseModel):
    pseudonym_id: str
    awc_id: str
    village_lgd_code: str
    measurement_id: str
    measurement_date: date
    ingested_at: datetime

    # Quality Guardian output
    quality_status: QualityStatus
    validation_error_codes: list[str] = Field(default_factory=list)
    biv_root_cause: BivRootCause | None = None
    whz: float | None = None
    waz: float | None = None
    haz: float | None = None
    baz: float | None = None

    # Tier 1 Deterministic Clinical Output (sole authority over clinical flags)
    tier1_flags: list[ClinicalFlag] = Field(default_factory=list)
    care_level: str = "ROUTINE_AWC"
    danger_signs: list[str] = Field(default_factory=list)
    oedema_grade: str | None = None
    appetite_test_passed: bool | None = None
    requires_express_lane: bool = False

    # Tier 2 LightGBM + SHAP Metadata (architecturally read-only; never mutates tier1_flags)
    ml_priority_score: float | None = None
    referral_dropout_prob: float | None = None
    shap_reasons: list[str] = Field(default_factory=list)


class CaseIntakeResultDTO(BaseModel):
    case_id: str | None = None
    resulting_status: CaseStatus | None = None
    routed_to_express_lane: bool = False


class CaseIntakeProtocol(Protocol):
    async def process_evaluation(
        self, db: AsyncSession | None, dto: EvaluatedMeasurementDTO
    ) -> CaseIntakeResultDTO: ...


class StubCaseIntakeService:
    """Allows Dev B to test ingestion + quality + clinical rules independently before wiring Dev A."""
    async def process_evaluation(
        self, db: AsyncSession | None, dto: EvaluatedMeasurementDTO
    ) -> CaseIntakeResultDTO:
        if dto.quality_status != QualityStatus.VALID:
            return CaseIntakeResultDTO(
                case_id="stub-case-remeasure",
                resulting_status=CaseStatus.PENDING_REMEASURE,
            )
        return CaseIntakeResultDTO(
            case_id="stub-case-clinical",
            resulting_status=CaseStatus.FLAGGED,
            routed_to_express_lane=dto.requires_express_lane,
        )
