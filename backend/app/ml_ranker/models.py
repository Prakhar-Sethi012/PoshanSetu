from datetime import datetime
from sqlalchemy import DateTime, Float, String, text
from sqlalchemy.dialects.postgresql import JSONB
from sqlalchemy.orm import Mapped, mapped_column
from app.shared.db import Base


class MlRiskScore(Base):
    """ORM model for clinical_core.ml_risk_scores."""

    __tablename__ = "ml_risk_scores"
    __table_args__ = {"schema": "clinical_core"}

    score_id: Mapped[str] = mapped_column(String, primary_key=True)
    pseudonym_id: Mapped[str] = mapped_column(String, nullable=False)
    priority_rank_score: Mapped[float] = mapped_column(Float, nullable=False)
    referral_dropout_prob: Mapped[float] = mapped_column(Float, nullable=False)
    shap_reasons_json: Mapped[list[str]] = mapped_column(JSONB, nullable=False)
    model_version: Mapped[str] = mapped_column(String, nullable=False)
    mode: Mapped[str] = mapped_column(String, nullable=False)
    scored_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), nullable=False, server_default=text("now()")
    )
