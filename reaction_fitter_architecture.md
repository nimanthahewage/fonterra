# Reaction Fitter (Databricks) Architecture

## Overview
This notebook implements a **reaction-fitting workflow** for chemical equilibrium modeling. It pulls experimental data from a Databricks SQL source, invokes an external solver to compute intermediate variables, performs **symbolic regression** to discover a new equation, and validates the updated model against a separate dataset.

## What the notebook does (flow summary)
1. **Environment setup**
   - Installs proprietary wheels and `pysr`.
   - Loads credentials from Databricks secrets.
2. **Load training data (SQL → Spark → Pandas)**
   - Selects named ingredient quantities and measured pH/temperature.
3. **Load validation data (SQL → Spark → Pandas)**
   - Selects different ingredient naming (validation composition).
4. **Load DMA model files**
   - Reads text-based equilibrium model templates from `models/`.
5. **Modify training model**
   - Converts `pa_Hplus_a` from variable to constant; frees `pK83`.
6. **Run external solver (FI Solver)**
   - Computes `pK83` and ionic strength for each row.
7. **Symbolic regression**
   - Fits expression for `pK83` using `pH` and ionic strength.
8. **Update validation model**
   - Replaces old equation with new expression.
9. **Validation**
   - Solver predicts pH; compares predicted vs measured.

## Target Databricks Architecture (production-ready)
### Components
- **Databricks Workspace**
  - **Jobs** for scheduled pipelines
  - **Delta Lake** for curated datasets
  - **MLflow** for experiment tracking and model registry
  - **Feature Store** (optional) for reused features
- **External Solver Service**
  - Authenticated REST client (`dtml.frdc.solver.client`)
- **Secret Management**
  - Databricks Secrets for solver URL/username/password
- **Model Store**
  - Versioned equilibrium model files in DBFS or UC Volume

### Data layers
- **Bronze**: raw experimental datapoints
- **Silver**: cleaned, standardized ingredient mappings
- **Gold**: training/validation tables with consistent schema

### Deployment Units
- **Notebook → Python package**
  - Extract logic into reusable modules
- **Databricks Jobs**
  - Training job (compute `pK83`, fit symbolic regression)
  - Validation job (apply expression, compare results)
- **MLflow**
  - Track regression expression and evaluation metrics
  - Store final equation as model artifact

## Planning Checklist
- **Refactor** notebook to modular code:
  - data_loader, model_io, solver_client, regression, validation
- **Parameterize**:
  - experiment_id, ingredient mappings, model file names
- **Data management**:
  - Store training/validation tables in Delta
  - Add run metadata (timestamps, dataset version)
- **Governance**:
  - Access control via Unity Catalog and secrets
- **Observability**:
  - Job run logs + MLflow metrics
- **CI/CD**:
  - Deploy notebooks/modules via Databricks Repos or ADO

---

# Mermaid Architecture Diagram

```mermaid
flowchart LR
  subgraph DBX[Databricks Workspace]
    A[Notebook/Job: Reaction Fitter]
    B[Delta Lake: Training/Validation Tables]
    C[MLflow Tracking & Registry]
    D[Model Files in DBFS/UC Volume]
  end

  subgraph SRC[Data Sources]
    S1[Databricks SQL Table: datapoints_named_ingredients]
  end

  subgraph EXT[External Services]
    E1[FI Solver Service]
  end

  S1 -->|SQL -> Spark -> Pandas| A
  D --> A
  A -->|run() with model+data| E1
  E1 -->|pK83 + Ionic Strength| A
  A -->|symbolic regression| C
  A -->|write curated tables| B
  A -->|update model equation| D
  A -->|validate pH| C
```

---

# MLOps + DevOps Pipeline Architecture (Databricks)

```mermaid
flowchart LR
  subgraph DEV[Dev & CI]
    GIT[Git Repo]
    CI[CI Pipeline<br/>Tests/Lint/Build]
    PKG[Build Artifacts<br/>Wheel/Notebooks]
  end

  subgraph CD[Release & IaC]
    IAC[Terraform/Databricks Bundles]
    CDP[CD Pipeline<br/>Deploy to Databricks]
  end

  subgraph UC[Unity Catalog Governance]
    RBAC[RBAC/ABAC]
    LINEAGE[Lineage & Audit Logs]
    MASK[Row/Column Masking]
    CLASS[Data Classification]
    RET[Retention/Detection Policies]
  end

  subgraph DBX[Databricks Workflows]
    ING[Ingestion Pipeline]
    TRN[Training Pipeline]
    SCR[Scoring Pipeline]
  end

  subgraph SRC[Sources]
    LIMS[LIMS/ERP/IoT/CSV]
  end

  subgraph DLT[Delta Live Tables]
    BRONZE[Bronze]
    SILVER[Silver]
    GOLD[Gold]
  end

  subgraph ML[ML Lifecycle]
    JOB[Model Training<br/>Job Cluster]
    MLF[MLflow Tracking]
    REG[Model Registry]
    GATE[Approval Gate<br/>Staging → Production]
  end

  subgraph FEAT[Feature & Prediction Stores]
    FS[Feature Store (UC)]
    PRED[Predictions to Delta (UC)]
  end

  subgraph MON[Monitoring]
    LHM[Lakehouse Monitoring<br/>Drift/Performance]
  end

  subgraph EXT[External Solver]
    SOL[FI Solver Service]
  end

  GIT --> CI --> PKG --> CDP --> DBX
  IAC --> CDP

  LIMS --> ING --> BRONZE --> SILVER --> GOLD
  GOLD --> FS
  TRN --> JOB --> MLF --> REG --> GATE --> PRED --> LHM

  JOB --> SOL
  SCR --> PRED

  UC --- BRONZE
  UC --- SILVER
  UC --- GOLD
  UC --- FS
  UC --- REG
  UC --- PRED
```
