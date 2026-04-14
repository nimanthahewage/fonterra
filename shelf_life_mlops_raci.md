# Fonterra Shelf‑life MLOps — RACI Matrix

**R** = Responsible, **A** = Accountable, **C** = Consulted, **I** = Informed

| Activity | Data Engineering Team | ML Engineering Team | Platform/Provisioning Team | Data Owner/Steward | Business Stakeholder |
|---|---|---|---|---|---|
| Define use case & success criteria | C | C | I | I | **R/A** |
| Source data identification & access | **R** | C | I | **A** | I |
| UC catalog/schema setup | I | I | **R/A** | C | I |
| Ingestion pipeline (Auto Loader/COPY INTO) | **R** | I | C | I | I |
| DLT Silver/Gold transformations + quality rules | **R** | C | C | C | I |
| Feature Store table creation | C | **R** | I | C | I |
| Training dataset definition & split | C | **R/A** | I | C | I |
| Model training & evaluation | I | **R/A** | I | C | I |
| MLflow experiment tracking | I | **R** | C | I | I |
| Model validation (bias/drift/perf gates) | C | **R/A** | I | C | I |
| Model registry & versioning | I | **R** | C | I | I |
| Promotion to Staging/Production | I | **R** | **A** | I | I |
| Batch scoring / model serving setup | C | **R** | C | I | I |
| Monitoring (Lakehouse Monitoring, alerts) | C | **R** | **A** | I | I |
| Security & access controls (RBAC/ABAC, masking) | I | I | **R** | **A** | I |
| Cost management & capacity planning | I | I | **R/A** | I | I |
| Incident response & rollback | C | **R** | **R** | I | I |
| Change management & release approvals | I | **R** | **A** | I | C |

## Role Notes
- **Data Engineering Team**: ingestion, DLT pipelines, data quality enforcement.
- **ML Engineering Team**: feature store, training, MLflow, registry, scoring, monitoring.
- **Platform/Provisioning Team**: workspace/UC provisioning, cluster policies, governance controls, cost management.
- **Data Owner/Steward**: data access approvals, classification, stewardship rules.
- **Business Stakeholder**: owns use case and success criteria.
