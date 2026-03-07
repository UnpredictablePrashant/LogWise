# LogWise AI

Production-oriented MLOps platform for log anomaly detection, human review, data pointer generation, retraining, and redeployment.

## Run Documentation

For complete run instructions (local, Docker Compose, Kubernetes, end-to-end API workflow, and troubleshooting), use:

- [docs/RUNBOOK.md](./docs/RUNBOOK.md)

## Production Scope Included

- FastAPI inference/review platform with API-key security
- Structured data lifecycle:
  - prediction records
  - human review records
  - training-ready data pointers
- Retraining pipeline trigger with minimum datapoint guardrails
- Model versioning and hot-reload after retrain
- PostgreSQL-ready persistence
- Artifact storage paths for S3/MinIO workflows
- Prometheus metrics + Grafana/Prometheus local stack
- Dockerized runtime (non-root)
- Kubernetes deployment with probes, HPA, config, secrets
- Kubeflow pipeline skeleton aligned to production stages
- Basic CI + tests

## Repository Layout

- `app/`: API + ML services + persistence layer
- `scripts/`: training/seed operational scripts
- `kubeflow/`: retraining pipeline definition
- `k8s/`: production deployment manifests
- `monitoring/`: Prometheus configuration
- `docs/`: architecture and operational documentation
- `tests/`: API test suite

## Quick Start (Local)

### 1) Setup

```bash
cp .env.example .env
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
```

### 2) Run API

```bash
uvicorn app.main:app --host 0.0.0.0 --port 8000 --reload
```

### 3) Predict logs

```bash
curl -X POST http://localhost:8000/v1/logs/predict \
  -H 'x-api-key: change-me' \
  -H 'Content-Type: application/json' \
  -d '{
    "logs": [
      {"raw_log": "2026-03-06 10:12:41 ERROR Database timeout on service auth-service"},
      {"raw_log": "2026-03-06 10:12:43 INFO User login success"}
    ]
  }'
```

### 4) Submit review and create data pointer

```bash
curl -X POST http://localhost:8000/v1/reviews/1 \
  -H 'x-api-key: change-me' \
  -H 'Content-Type: application/json' \
  -d '{
    "reviewer": "trainer_01",
    "final_label": "anomaly",
    "final_category": "database_issue",
    "notes": "timeout confirmed",
    "mark_for_retraining": true,
    "review_status": "approved"
  }'
```

### 5) Build training set + retrain

```bash
curl -X POST http://localhost:8000/v1/dataset/build -H 'x-api-key: change-me'
curl -X POST http://localhost:8000/v1/retrain/trigger -H 'x-api-key: change-me'
```

### 6) Metrics and health

```bash
curl http://localhost:8000/health
curl http://localhost:8000/metrics
```

## API Endpoints

- `POST /v1/logs/predict`
- `POST /v1/logs/upload`
- `GET /v1/predictions`
- `POST /v1/reviews/{prediction_id}`
- `GET /v1/datapointers`
- `POST /v1/dataset/build`
- `POST /v1/retrain/trigger`
- `GET /health`
- `GET /metrics`

All `/v1/*` endpoints require `x-api-key` unless `REQUIRE_API_KEY=false`.

## Run with Docker Compose (Recommended local production-like stack)

```bash
cp .env.example .env
docker compose up --build
```

Services:
- API: `http://localhost:8000`
- Postgres: `localhost:5432`
- MinIO: `http://localhost:9001`
- Prometheus: `http://localhost:9090`
- Grafana: `http://localhost:3000`

## Kubernetes Deployment

```bash
kubectl apply -f k8s/logwise-api.yaml
kubectl apply -f k8s/monitoring-scrape-config.yaml
```

## Kubeflow Pipeline

```bash
python3 kubeflow/pipeline.py
```

Compiled output:
- `kubeflow/logwise_pipeline.yaml`

## CI and Tests

```bash
pytest -q
python3 -m compileall app scripts kubeflow
```

GitHub Actions workflow is included in `.github/workflows/ci.yml`.

## Production Hardening TODOs

- Replace API key with OIDC/JWT + RBAC
- Add migrations (Alembic) and backup policy
- Add model registry backend (MLflow/SageMaker Model Registry)
- Add data quality checks and drift monitors
- Add SLO dashboards and alerting rules
- Add canary deployment for model rollout
