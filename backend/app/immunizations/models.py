from datetime import date, datetime

from sqlalchemy import Date, DateTime, ForeignKey, Integer, String, Text, UniqueConstraint, text
from sqlalchemy.orm import Mapped, mapped_column

from app.shared.db import Base


class ImmunizationRecord(Base):
    __tablename__ = "immunization_records"
    __table_args__ = (
        UniqueConstraint("pseudonym_id", "vaccine_code", "dose_number", name="uq_immunization_records_pseudonym_vaccine_dose"),
        {"schema": "clinical_core"},
    )

    immunization_id: Mapped[str] = mapped_column(String, primary_key=True)
    pseudonym_id: Mapped[str] = mapped_column(ForeignKey("clinical_core.beneficiaries.pseudonym_id"), nullable=False, index=True)
    awc_id: Mapped[str] = mapped_column(String, nullable=False, index=True)
    vaccine_code: Mapped[str] = mapped_column(String, nullable=False)
    dose_number: Mapped[int] = mapped_column(Integer, nullable=False, server_default=text("1"))
    due_date: Mapped[date] = mapped_column(Date, nullable=False, index=True)
    administered_date: Mapped[date | None] = mapped_column(Date, nullable=True)
    status: Mapped[str] = mapped_column(String, nullable=False, server_default=text("'DUE'"))
    facility_or_awc_id: Mapped[str | None] = mapped_column(String, nullable=True)
    batch_number: Mapped[str | None] = mapped_column(String, nullable=True)
    source: Mapped[str] = mapped_column(String, nullable=False, server_default=text("'MANUAL'"))
    recorded_by: Mapped[str | None] = mapped_column(String, nullable=True)
    recorded_role: Mapped[str | None] = mapped_column(String, nullable=True)
    notes: Mapped[str | None] = mapped_column(Text, nullable=True)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False, server_default=text("now()"))
    updated_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False, server_default=text("now()"))
