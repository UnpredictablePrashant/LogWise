from __future__ import annotations

import csv
import io
import json
import logging
import subprocess

from fastapi import Depends, FastAPI, File, HTTPException, UploadFile
from fastapi.responses import PlainTextResponse
from prometheus_client import CONTENT_TYPE_LATEST, Counter, Gauge, Histogram, generate_latest
from sqlalchemy import text
from sqlalchemy.orm import Session

from app.config import ROOT_DIR, get_settings
from app.database import Base, engine, get_db
from app.log_setup import RequestContextMiddleware, setup_logging
from app.ml import ModelService
from app.models import DataPointer, PredictionRecord, ReviewRecord
from app.preprocessing import clean_log_text
from app.schemas import (
    DataPointerOut,
    DatasetBuildResponse,
    LogInput,
    PredictRequest,
    PredictionOut,
    RetrainResponse,
    ReviewRequest,
)
from app.security import require_api_key
from app.services import build_training_dataset, create_prediction, create_review_and_pointer

settings = get_settings()
setup_logging(settings.log_level)
logger = logging.getLogger(__name__)

app = FastAPI(title=settings.app_name, version=settings.app_version)
app.add_middleware(RequestContextMiddleware)
Base.metadata.create_all(bind=engine)
model_service = ModelService()

PREDICTION_COUNTER = Counter("logwise_predictions_total", "Total predictions made")
ANOMALY_COUNTER = Counter("logwise_anomalies_total", "Total anomalies predicted")
REVIEW_COUNTER = Counter("logwise_reviews_total", "Total reviews submitted")
CORRECTION_COUNTER = Counter("logwise_corrections_total", "Total corrected predictions")
LATENCY_HISTOGRAM = Histogram("logwise_prediction_latency_seconds", "Prediction latency")
DATASET_SIZE_GAUGE = Gauge("logwise_training_dataset_size", "Approved datapoints count")


@app.on_event("startup")
def startup_event() -> None:
    logger.info("app_startup", extra={"environment": settings.environment, "version": settings.app_version})


@app.get("/health")
def health(db: Session = Depends(get_db)) -> dict[str, str]:
    db.execute(text("SELECT 1"))
    return {"status": "ok", "version": settings.app_version, "environment": settings.environment}


@app.post("/v1/logs/predict", response_model=list[PredictionOut], dependencies=[Depends(require_api_key)])
def predict_logs(payload: PredictRequest, db: Session = Depends(get_db)):
    responses: list[PredictionOut] = []
    with LATENCY_HISTOGRAM.time():
        for entry in payload.logs:
            cleaned_log = clean_log_text(entry.raw_log)
            pred = model_service.predict(cleaned_log)
            record = create_prediction(
                db=db,
                raw_log=entry.raw_log,
                predicted_label=pred.label,
                predicted_category=pred.category,
                confidence=pred.confidence,
                severity=pred.severity,
                model_version=model_service.version,
            )
            PREDICTION_COUNTER.inc()
            if pred.label == "anomaly":
                ANOMALY_COUNTER.inc()

            responses.append(
                PredictionOut(
                    prediction_id=record.id,
                    record_id=record.record_id,
                    raw_log=record.raw_log,
                    cleaned_log=record.cleaned_log,
                    source_service=record.source_service,
                    predicted_label=record.predicted_label,
                    predicted_category=record.predicted_category,
                    severity=record.severity,
                    confidence=record.confidence,
                    model_version=record.model_version,
                    timestamp=record.created_at,
                )
            )
    return responses


@app.get("/v1/predictions", response_model=list[PredictionOut], dependencies=[Depends(require_api_key)])
def list_predictions(limit: int = 100, db: Session = Depends(get_db)):
    records = (
        db.query(PredictionRecord)
        .order_by(PredictionRecord.created_at.desc())
        .limit(max(1, min(limit, 1000)))
        .all()
    )
    return [
        PredictionOut(
            prediction_id=record.id,
            record_id=record.record_id,
            raw_log=record.raw_log,
            cleaned_log=record.cleaned_log,
            source_service=record.source_service,
            predicted_label=record.predicted_label,
            predicted_category=record.predicted_category,
            severity=record.severity,
            confidence=record.confidence,
            model_version=record.model_version,
            timestamp=record.created_at,
        )
        for record in records
    ]


@app.post("/v1/logs/upload", response_model=list[PredictionOut], dependencies=[Depends(require_api_key)])
async def upload_logs(file: UploadFile = File(...), db: Session = Depends(get_db)):
    content = (await file.read()).decode("utf-8")
    filename = file.filename.lower()

    logs: list[str] = []
    if filename.endswith(".csv"):
        reader = csv.DictReader(io.StringIO(content))
        for row in reader:
            value = row.get("raw_log") or row.get("log") or row.get("message")
            if value:
                logs.append(value)
    elif filename.endswith(".json"):
        payload = json.loads(content)
        if isinstance(payload, list):
            for item in payload:
                if isinstance(item, dict):
                    value = item.get("raw_log") or item.get("log") or item.get("message")
                    if value:
                        logs.append(value)
                elif isinstance(item, str):
                    logs.append(item)
        elif isinstance(payload, dict):
            entries = payload.get("logs", [])
            for item in entries:
                if isinstance(item, dict):
                    value = item.get("raw_log") or item.get("log") or item.get("message")
                    if value:
                        logs.append(value)
                elif isinstance(item, str):
                    logs.append(item)
    else:
        raise HTTPException(status_code=400, detail="Only CSV and JSON uploads are supported")

    if not logs:
        raise HTTPException(status_code=400, detail="No logs found in uploaded file")

    return predict_logs(PredictRequest(logs=[LogInput(raw_log=log) for log in logs]), db)


@app.post("/v1/reviews/{prediction_id}", response_model=DataPointerOut, dependencies=[Depends(require_api_key)])
def submit_review(prediction_id: int, payload: ReviewRequest, db: Session = Depends(get_db)):
    prediction = db.query(PredictionRecord).filter(PredictionRecord.id == prediction_id).first()
    if prediction is None:
        raise HTTPException(status_code=404, detail="Prediction not found")

    existing_review = db.query(ReviewRecord).filter(ReviewRecord.prediction_id == prediction_id).first()
    if existing_review:
        raise HTTPException(status_code=409, detail="Prediction already reviewed")

    pointer = create_review_and_pointer(
        db=db,
        prediction=prediction,
        reviewer=payload.reviewer,
        final_label=payload.final_label,
        final_category=payload.final_category,
        notes=payload.notes,
        mark_for_retraining=payload.mark_for_retraining,
        review_status=payload.review_status,
    )
    REVIEW_COUNTER.inc()
    if payload.final_label != prediction.predicted_label or payload.final_category != prediction.predicted_category:
        CORRECTION_COUNTER.inc()

    approved_count = db.query(DataPointer).filter(DataPointer.approved_for_training.is_(True)).count()
    DATASET_SIZE_GAUGE.set(approved_count)

    return DataPointerOut.model_validate(pointer, from_attributes=True)


@app.get("/v1/datapointers", response_model=list[DataPointerOut], dependencies=[Depends(require_api_key)])
def list_datapointers(approved_only: bool = False, db: Session = Depends(get_db)):
    query = db.query(DataPointer)
    if approved_only:
        query = query.filter(DataPointer.approved_for_training.is_(True))
    pointers = query.order_by(DataPointer.created_at.desc()).all()
    return [DataPointerOut.model_validate(p, from_attributes=True) for p in pointers]


@app.post("/v1/dataset/build", response_model=DatasetBuildResponse, dependencies=[Depends(require_api_key)])
def build_dataset(db: Session = Depends(get_db)):
    out_file, rows = build_training_dataset(db)
    DATASET_SIZE_GAUGE.set(rows)
    return DatasetBuildResponse(file_path=str(out_file), rows=rows)


@app.post("/v1/retrain/trigger", response_model=RetrainResponse, dependencies=[Depends(require_api_key)])
def trigger_retrain(db: Session = Depends(get_db)):
    dataset_path, rows = build_training_dataset(db)
    if rows < settings.retrain_min_datapoints:
        raise HTTPException(
            status_code=400,
            detail=f"Need at least {settings.retrain_min_datapoints} approved datapoints, found {rows}",
        )

    cmd = ["python3", str(ROOT_DIR / "scripts" / "train.py"), "--dataset", str(dataset_path)]
    result = subprocess.run(cmd, capture_output=True, text=True)
    if result.returncode != 0:
        logger.error("retrain_failed", extra={"stderr": result.stderr.strip()})
        raise HTTPException(status_code=500, detail=f"Retraining failed: {result.stderr.strip()}")

    model_service.reload()
    logger.info("retrain_ok", extra={"rows": rows, "model_version": model_service.version})
    return RetrainResponse(status="ok", model_version=model_service.version, trained_rows=rows)


@app.get("/metrics")
def metrics():
    return PlainTextResponse(generate_latest().decode("utf-8"), media_type=CONTENT_TYPE_LATEST)
