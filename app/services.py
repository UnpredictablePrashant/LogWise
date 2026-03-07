from __future__ import annotations

import json
from datetime import datetime, timezone
from pathlib import Path
from uuid import uuid4

import pandas as pd
from sqlalchemy.orm import Session

from app.config import get_settings
from app.models import DataPointer, PredictionRecord, ReviewRecord
from app.preprocessing import clean_log_text, extract_service


def create_prediction(
    db: Session,
    raw_log: str,
    predicted_label: str,
    predicted_category: str,
    confidence: float,
    severity: float,
    model_version: str,
) -> PredictionRecord:
    cleaned = clean_log_text(raw_log)
    record = PredictionRecord(
        record_id=f"log-{uuid4().hex[:10]}",
        raw_log=raw_log,
        cleaned_log=cleaned,
        source_service=extract_service(raw_log),
        predicted_label=predicted_label,
        predicted_category=predicted_category,
        severity=severity,
        confidence=confidence,
        model_version=model_version,
    )
    db.add(record)
    db.commit()
    db.refresh(record)
    return record


def create_review_and_pointer(
    db: Session,
    prediction: PredictionRecord,
    reviewer: str,
    final_label: str,
    final_category: str,
    notes: str | None,
    mark_for_retraining: bool,
    review_status: str,
) -> DataPointer:
    settings = get_settings()
    review = ReviewRecord(
        prediction_id=prediction.id,
        reviewer=reviewer,
        final_label=final_label,
        final_category=final_category,
        notes=notes,
        mark_for_retraining=mark_for_retraining,
        review_status=review_status,
    )
    db.add(review)
    db.commit()
    db.refresh(review)

    feature_path = Path(settings.features_dir) / f"{prediction.record_id}.json"
    feature_payload = {
        "cleaned_text": prediction.cleaned_log,
        "confidence": prediction.confidence,
        "severity": prediction.severity,
    }
    feature_path.write_text(json.dumps(feature_payload), encoding="utf-8")

    pointer = DataPointer(
        pointer_id=f"dp-{uuid4().hex[:8]}",
        prediction_id=prediction.id,
        input_text=prediction.raw_log,
        cleaned_text=prediction.cleaned_log,
        predicted_label=prediction.predicted_label,
        corrected_label=final_label,
        predicted_category=prediction.predicted_category,
        corrected_category=final_category,
        confidence=prediction.confidence,
        model_version=prediction.model_version,
        review_status=review_status,
        approved_for_training=mark_for_retraining and review_status != "rejected",
        source_service=prediction.source_service,
        feature_uri=str(feature_path),
        reviewed_by=reviewer,
    )
    db.add(pointer)
    db.commit()
    db.refresh(pointer)
    return pointer


def build_training_dataset(db: Session, out_file: Path | None = None) -> tuple[Path, int]:
    settings = get_settings()
    rows = db.query(DataPointer).filter(DataPointer.approved_for_training.is_(True)).all()
    dataset = [
        {
            "text": r.cleaned_text,
            "label": r.corrected_label,
            "category": r.corrected_category,
            "source_service": r.source_service,
            "created_at": r.created_at.isoformat(),
        }
        for r in rows
    ]

    if out_file is None:
        stamp = datetime.now(timezone.utc).strftime("%Y%m%d_%H%M%S")
        out_file = Path(settings.artifacts_dir) / f"training_dataset_{stamp}.csv"

    df = pd.DataFrame(dataset)
    if df.empty:
        df = pd.DataFrame(columns=["text", "label", "category", "source_service", "created_at"])
    df.to_csv(out_file, index=False)
    return out_file, len(dataset)
