# Production Readiness Checklist

## Application

- [x] Modular FastAPI service with typed schemas
- [x] Environment-based config
- [x] API authentication guard (API key)
- [x] Health endpoint with DB check
- [x] Request-ID propagation
- [x] Structured JSON logging

## Data Layer

- [x] SQLAlchemy models for predictions, reviews, data pointers
- [x] PostgreSQL-capable configuration
- [ ] Alembic migrations
- [ ] DB backups and retention policy

## ML Lifecycle

- [x] Inference + fallback model behavior
- [x] Human correction workflow
- [x] Data pointer generation
- [x] Approved dataset builder
- [x] Retraining trigger with threshold guardrail
- [x] Model version tracking
- [ ] Feature store integration
- [ ] Drift detection and alert thresholds

## Platform

- [x] Docker image (non-root)
- [x] Docker Compose stack with Postgres/MinIO/Prometheus/Grafana
- [x] Kubernetes manifests with probes and HPA
- [x] Kubeflow pipeline skeleton
- [ ] Ingress + TLS + WAF
- [ ] Secret manager integration

## Observability

- [x] Prometheus metrics endpoint
- [x] Key counters and latency histogram
- [ ] Alert rules
- [ ] SLO dashboards

## Quality and Delivery

- [x] Basic tests and CI workflow
- [x] Compile checks in CI
- [ ] Full integration/e2e tests
- [ ] Security scanning (SAST/DAST/dependency)
- [ ] Canary model deployment strategy
