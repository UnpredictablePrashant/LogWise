# LogWise AI Runbook

This document provides complete instructions to run LogWise AI in three modes:

1. Local developer mode (single machine, SQLite)
2. Docker Compose mode (production-like local stack)
3. Kubernetes mode (cluster deployment)

It also includes end-to-end API workflow commands, verification checks, and troubleshooting.

## 1. Prerequisites

Install these first:

- Python 3.12+
- pip
- Docker + Docker Compose (for compose mode)
- kubectl (for Kubernetes mode)
- Optional: access to a Kubernetes cluster and Kubeflow instance

Check installed versions:

```bash
python3 --version
docker --version
docker compose version
kubectl version --client
```

## 2. Repository Setup

From project root:

```bash
cd /mnt/d/teaching/LogWise
cp .env.example .env
```

`NOTE`: `.env.example` is configured for Docker Compose with PostgreSQL host `postgres`.

## 3. Mode A: Local Developer Run (No Docker)

Use this when you want quick local execution.

### 3.1 Configure local `.env` values

Edit `.env` and set at least:

```env
ENVIRONMENT=dev
DATABASE_URL=sqlite:///./data/logwise.db
API_KEY=change-me
REQUIRE_API_KEY=true
RETRAIN_MIN_DATAPOINTS=1
```

`RETRAIN_MIN_DATAPOINTS=1` is recommended for quick demo validation.

### 3.2 Create virtual environment and install dependencies

```bash
python3 -m venv .venv
source .venv/bin/activate
pip install --upgrade pip
pip install -r requirements.txt
```

### 3.3 Start API

```bash
uvicorn app.main:app --host 0.0.0.0 --port 8000 --reload
```

API docs:

- Swagger UI: `http://localhost:8000/docs`
- OpenAPI: `http://localhost:8000/openapi.json`

### 3.4 Verify health

In a new terminal:

```bash
curl http://localhost:8000/health
```

Expected: JSON with `status: ok`.

## 4. Mode B: Docker Compose Run (Recommended)

Use this for a production-like local stack with API + Postgres + MinIO + Prometheus + Grafana.

### 4.1 Keep compose-compatible `.env`

Use `.env.example` defaults (or ensure these values exist):

```env
DATABASE_URL=postgresql+psycopg2://logwise:logwise@postgres:5432/logwise
API_KEY=replace-with-secure-value
REQUIRE_API_KEY=true
```

### 4.2 Start all services

```bash
docker compose up --build
```

### 4.3 Verify service availability

- API: `http://localhost:8000/health`
- Prometheus: `http://localhost:9090`
- Grafana: `http://localhost:3000` (default admin/admin)
- MinIO Console: `http://localhost:9001` (minio/minio123)
- Postgres: `localhost:5432`

### 4.4 Stop services

```bash
docker compose down
```

To also remove volumes:

```bash
docker compose down -v
```

## 5. Mode C: Kubernetes Run

Use this for cluster deployment.

`NOTE`: Current repo includes API manifests, not an in-cluster PostgreSQL deployment manifest.
You must provide PostgreSQL service in cluster or update `DATABASE_URL` to your DB endpoint.

### 5.1 Build and push image

```bash
docker build -t <registry>/logwise-ai:<tag> .
docker push <registry>/logwise-ai:<tag>
```

### 5.2 Update manifest image

Edit `k8s/logwise-api.yaml` and replace:

- `image: logwise-ai:latest`

with:

- `image: <registry>/logwise-ai:<tag>`

### 5.3 Set API key secret

Edit `k8s/logwise-api.yaml` secret value or apply a separate secret manifest.

### 5.4 Apply manifests

```bash
kubectl apply -f k8s/logwise-api.yaml
kubectl apply -f k8s/monitoring-scrape-config.yaml
```

### 5.5 Verify rollout

```bash
kubectl get deploy,svc,pods | grep logwise
kubectl rollout status deployment/logwise-api
```

### 5.6 Access service

Use port-forward for quick validation:

```bash
kubectl port-forward svc/logwise-api 8000:80
curl http://localhost:8000/health
```

## 6. End-to-End API Workflow (Inference -> Review -> Data Pointer -> Retrain)

Set API endpoint and key:

```bash
export API_URL=http://localhost:8000
export API_KEY=change-me
```

If using Compose and `.env.example` defaults, set `API_KEY` accordingly.

### 6.1 Predict logs via JSON payload

```bash
curl -X POST "$API_URL/v1/logs/predict" \
  -H "x-api-key: $API_KEY" \
  -H 'Content-Type: application/json' \
  -d '{
    "logs": [
      {"raw_log": "2026-03-06 10:12:41 ERROR Database timeout on service auth-service"},
      {"raw_log": "2026-03-06 10:12:43 INFO User login success"},
      {"raw_log": "2026-03-06 10:12:48 WARNING CPU spike on payment-service"}
    ]
  }'
```

### 6.2 List stored predictions

```bash
curl -H "x-api-key: $API_KEY" "$API_URL/v1/predictions?limit=10"
```

### 6.3 Submit review for prediction id `1`

```bash
curl -X POST "$API_URL/v1/reviews/1" \
  -H "x-api-key: $API_KEY" \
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

### 6.4 List generated data pointers

```bash
curl -H "x-api-key: $API_KEY" "$API_URL/v1/datapointers?approved_only=true"
```

### 6.5 Build training dataset

```bash
curl -X POST "$API_URL/v1/dataset/build" -H "x-api-key: $API_KEY"
```

Response includes CSV path under `artifacts/`.

### 6.6 Trigger retraining

```bash
curl -X POST "$API_URL/v1/retrain/trigger" -H "x-api-key: $API_KEY"
```

`NOTE`: Retraining will fail until approved datapoints >= `RETRAIN_MIN_DATAPOINTS`.

### 6.7 Check observability endpoints

```bash
curl "$API_URL/metrics"
curl "$API_URL/health"
```

## 7. File Upload Workflow

### 7.1 Generate sample CSV

```bash
python3 scripts/seed_sample_data.py
```

### 7.2 Upload logs file

```bash
curl -X POST "$API_URL/v1/logs/upload" \
  -H "x-api-key: $API_KEY" \
  -F 'file=@data/sample_logs.csv'
```

Supported file formats:

- CSV with `raw_log`, `log`, or `message` column
- JSON array/object with `raw_log`, `log`, or `message`

## 8. Testing and Validation

Run static compile check:

```bash
python3 -m compileall app scripts kubeflow tests
```

Run tests:

```bash
python3 -m pytest -q
```

## 9. Kubeflow Pipeline Compilation

Compile pipeline spec:

```bash
python3 kubeflow/pipeline.py
```

Generated file:

- `kubeflow/logwise_pipeline.yaml`

Upload this YAML to your Kubeflow Pipelines instance and bind runtime parameters/environment.

## 10. Common Operations

### Rotate API key

1. Update `API_KEY` in `.env` (local/compose) or Secret (Kubernetes).
2. Restart API service.

### Reset local SQLite database

```bash
rm -f data/logwise.db
```

Then restart API.

### Clear local artifacts

```bash
rm -rf artifacts/features/* artifacts/models/* artifacts/training_dataset_*.csv
```

## 11. Troubleshooting

### Error: `Invalid API key`

- Ensure `x-api-key` header matches server `API_KEY`.
- Verify `REQUIRE_API_KEY=true` behavior.

### Error: DB connection fails in local mode

- If running without Docker, `DATABASE_URL` must be SQLite or reachable Postgres host.
- For local quick run use: `sqlite:///./data/logwise.db`.

### Error: `Need at least N approved datapoints`

- Submit more approved reviews.
- Or lower `RETRAIN_MIN_DATAPOINTS` for dev/test.

### Error: `ModuleNotFoundError`

- Activate virtual environment.
- Reinstall dependencies:
  - `pip install -r requirements.txt`

### Kubernetes pod not ready

- Check logs: `kubectl logs deploy/logwise-api`
- Check env values and DB reachability.
- Verify API key Secret exists.

## 12. Production Notes

This repository is production-oriented but still requires these before real production launch:

- Alembic migrations and backup/restore process
- OIDC/JWT auth + RBAC
- TLS ingress and network policies
- Secret manager integration
- Data quality/drift monitoring and alerting
- Canary rollout strategy for new models
