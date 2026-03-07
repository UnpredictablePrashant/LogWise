# LogWise AI Production Architecture

## Services

- `Inference API (FastAPI)`: ingestion, inference, review, data pointers, retrain trigger.
- `Metadata Store (PostgreSQL)`: predictions, reviews, data pointers.
- `Artifact Store (MinIO/S3)`: feature artifacts, exported datasets, model artifacts.
- `Monitoring (Prometheus + Grafana)`: API and model loop metrics.
- `Pipeline Orchestration (Kubeflow)`: scheduled/triggered retraining and deploy.

## Data Flow

1. Logs arrive via `POST /v1/logs/predict` or `POST /v1/logs/upload`.
2. Preprocessing normalizes log text and extracts service context.
3. Inference service predicts `label`, `category`, `severity`, `confidence`.
4. Prediction metadata is stored with model version and timestamps.
5. Reviewer posts correction on `POST /v1/reviews/{prediction_id}`.
6. System auto-generates a data pointer and feature artifact.
7. Approved pointers are aggregated into training datasets.
8. Retraining pipeline produces new model version and deploys.

## Reliability Controls

- API key auth for write/read data APIs.
- Health probes (`/health`) for readiness and liveness.
- Horizontal autoscaling by CPU.
- Structured JSON logs and request IDs.
- Metrics counters for prediction/review/correction/dataset growth.

## Security Controls

- API key from Kubernetes Secret.
- Non-root container runtime.
- Environment-driven configuration.
- Recommended production upgrades:
  - OIDC/JWT auth with RBAC.
  - TLS termination at ingress.
  - Network policies per namespace.
  - Secret manager integration (Vault/ASM).

## MLOps Controls

- Model version persisted and returned in predictions.
- Retraining guardrail via `RETRAIN_MIN_DATAPOINTS`.
- Data pointers explicitly marked `approved_for_training`.
- Pipeline stages mirror production loop (load->preprocess->train->evaluate->register->deploy).
