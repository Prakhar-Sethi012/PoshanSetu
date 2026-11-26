from datetime import date, datetime
from typing import Any, Protocol
from pydantic import BaseModel, Field, model_validator
from sqlalchemy.ext.asyncio import AsyncSession
from app.shared.enums import (
    BivRootCause,
    CareLevel,
    CaseStatus,
    ClinicalFlag,
    EvaluationSourceType,
    QualityStatus,
)


class EvaluatedMeasurementDTO(BaseModel):
    pseudonym_id: str
    awc_id: str
    village_lgd_code: str
    source_type: EvaluationSourceType = EvaluationSourceType.MEASUREMENT
    source_record_id: str
    measurement_id: str | None = None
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
    care_level: CareLevel = CareLevel.ROUTINE_AWC
    danger_signs: list[str] = Field(default_factory=list)
    oedema_grade: str | None = None
    appetite_test_passed: bool | None = None
    requires_express_lane: bool = False

    # Tier 2 LightGBM + SHAP Metadata (architecturally read-only; never mutates tier1_flags)
    ml_priority_score: float | None = None
    referral_dropout_prob: float | None = None
    shap_reasons: list[str] = Field(default_factory=list)

    @model_validator(mode="before")
    @classmethod
    def _default_source_record_id(cls, data: Any) -> Any:
        if isinstance(data, dict):
            src_type = data.get("source_type", EvaluationSourceType.MEASUREMENT)
            is_measurement = (
                src_type == EvaluationSourceType.MEASUREMENT
                or src_type == EvaluationSourceType.MEASUREMENT.value
            )
            if (
                is_measurement
                and data.get("source_record_id") is None
                and data.get("measurement_id") is not None
            ):
                updated = dict(data)
                updated["source_record_id"] = updated["measurement_id"]
                return updated
        return data

    @model_validator(mode="after")
    def _validate_source_ids(self) -> "EvaluatedMeasurementDTO":
        if self.source_type == EvaluationSourceType.MEASUREMENT:
            if not self.measurement_id:
                raise ValueError(
                    "measurement_id is required when source_type is MEASUREMENT"
                )
            if self.source_record_id != self.measurement_id:
                raise ValueError(
                    "source_record_id must match measurement_id when source_type is MEASUREMENT"
                )
        elif not self.source_record_id:
            raise ValueError(
                f"source_record_id is required when source_type is {self.source_type}"
            )
        return self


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
