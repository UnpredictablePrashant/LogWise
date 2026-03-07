from datetime import datetime

from sqlalchemy import Boolean, DateTime, Float, ForeignKey, Integer, String, Text
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.database import Base


class PredictionRecord(Base):
    __tablename__ = "predictions"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, index=True)
    record_id: Mapped[str] = mapped_column(String(64), unique=True, index=True)
    raw_log: Mapped[str] = mapped_column(Text)
    cleaned_log: Mapped[str] = mapped_column(Text)
    source_service: Mapped[str | None] = mapped_column(String(120), nullable=True)
    predicted_label: Mapped[str] = mapped_column(String(32))
    predicted_category: Mapped[str] = mapped_column(String(64))
    severity: Mapped[float] = mapped_column(Float)
    confidence: Mapped[float] = mapped_column(Float)
    model_version: Mapped[str] = mapped_column(String(32))
    created_at: Mapped[datetime] = mapped_column(DateTime, default=datetime.utcnow)

    review: Mapped["ReviewRecord"] = relationship(back_populates="prediction", uselist=False)
    datapointer: Mapped["DataPointer"] = relationship(back_populates="prediction", uselist=False)


class ReviewRecord(Base):
    __tablename__ = "reviews"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, index=True)
    prediction_id: Mapped[int] = mapped_column(ForeignKey("predictions.id"), unique=True)
    reviewer: Mapped[str] = mapped_column(String(64))
    final_label: Mapped[str] = mapped_column(String(32))
    final_category: Mapped[str] = mapped_column(String(64))
    notes: Mapped[str | None] = mapped_column(Text, nullable=True)
    mark_for_retraining: Mapped[bool] = mapped_column(Boolean, default=False)
    review_status: Mapped[str] = mapped_column(String(32), default="approved")
    reviewed_at: Mapped[datetime] = mapped_column(DateTime, default=datetime.utcnow)

    prediction: Mapped[PredictionRecord] = relationship(back_populates="review")


class DataPointer(Base):
    __tablename__ = "data_pointers"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, index=True)
    pointer_id: Mapped[str] = mapped_column(String(64), unique=True, index=True)
    prediction_id: Mapped[int] = mapped_column(ForeignKey("predictions.id"), unique=True)
    input_text: Mapped[str] = mapped_column(Text)
    cleaned_text: Mapped[str] = mapped_column(Text)
    predicted_label: Mapped[str] = mapped_column(String(32))
    corrected_label: Mapped[str] = mapped_column(String(32))
    predicted_category: Mapped[str] = mapped_column(String(64))
    corrected_category: Mapped[str] = mapped_column(String(64))
    confidence: Mapped[float] = mapped_column(Float)
    model_version: Mapped[str] = mapped_column(String(32))
    review_status: Mapped[str] = mapped_column(String(32))
    approved_for_training: Mapped[bool] = mapped_column(Boolean, default=False)
    source_service: Mapped[str | None] = mapped_column(String(120), nullable=True)
    feature_uri: Mapped[str] = mapped_column(String(512))
    reviewed_by: Mapped[str] = mapped_column(String(64))
    created_at: Mapped[datetime] = mapped_column(DateTime, default=datetime.utcnow)

    prediction: Mapped[PredictionRecord] = relationship(back_populates="datapointer")
