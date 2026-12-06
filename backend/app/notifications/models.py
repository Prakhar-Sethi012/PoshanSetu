from datetime import datetime
from sqlalchemy import DateTime, String, Text, text
from sqlalchemy.orm import Mapped, mapped_column
from app.shared.db import Base


class NotificationLog(Base):
    """ORM model for clinical_core.notification_logs."""

    __tablename__ = "notification_logs"
    __table_args__ = {"schema": "clinical_core"}

    notif_id: Mapped[str] = mapped_column(String, primary_key=True)
    recipient_user_id: Mapped[str | None] = mapped_column(String, nullable=True)
    beneficiary_pseudonym_id: Mapped[str | None] = mapped_column(String, nullable=True)
    channel: Mapped[str] = mapped_column(String, nullable=False)
    template_key: Mapped[str] = mapped_column(String, nullable=False)
    locale: Mapped[str] = mapped_column(String(5), nullable=False)
    urgency: Mapped[str] = mapped_column(String, nullable=False)
    rendered_body: Mapped[str] = mapped_column(Text, nullable=False)
    delivery_status: Mapped[str] = mapped_column(String, nullable=False)
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), nullable=False, server_default=text("now()")
    )
    sent_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    delivered_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    clicked_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
