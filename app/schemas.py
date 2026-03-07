from datetime import datetime
from typing import Literal

from pydantic import BaseModel, Field


class LogInput(BaseModel):
    raw_log: str


class PredictRequest(BaseModel):
    logs: list[LogInput]


class PredictionOut(BaseModel):
    prediction_id: int
    record_id: str
    raw_log: str
    cleaned_log: str
    source_service: str | None
    predicted_label: Literal["normal", "anomaly"]
    predicted_category: str
    severity: float
    confidence: float
    model_version: str
    timestamp: datetime


class ReviewRequest(BaseModel):
    reviewer: str = Field(min_length=1)
    final_label: Literal["normal", "anomaly"]
    final_category: str
    notes: str | None = None
    mark_for_retraining: bool = True
    review_status: Literal["approved", "corrected", "rejected"] = "approved"


class DataPointerOut(BaseModel):
    id: int
    pointer_id: str
    prediction_id: int
    input_text: str
    cleaned_text: str
    predicted_label: str
    corrected_label: str
    predicted_category: str
    corrected_category: str
    confidence: float
    model_version: str
    review_status: str
    approved_for_training: bool
    source_service: str | None
    feature_uri: str
    reviewed_by: str
    created_at: datetime


class DatasetBuildResponse(BaseModel):
    file_path: str
    rows: int


class RetrainResponse(BaseModel):
    status: str
    model_version: str
    trained_rows: int
