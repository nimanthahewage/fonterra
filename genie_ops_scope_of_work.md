# Databricks Genie Ops — Scope of Work & Best Practices Guide
### Prepared for Fonterra | March 2026

---

## 📌 Executive Summary

This document provides a comprehensive guide for two Fonterra teams working with Databricks AI/BI Genie:

| Audience | Focus |
|---|---|
| **Team 1 — Implementation Team** | Genie space configuration, best practices, trusted assets, knowledge store, evaluation |
| **Team 2 — Provisioning & Management Team** | Workspace provisioning, governance, cost monitoring, user management, dev-to-prod promotion |

**Key outcome:** Educate both teams on official Databricks ways of working so they can independently build, manage, and promote Genie spaces following best practices.

---

## 🗂️ Table of Contents

1. [What Is Databricks Genie?](#1-what-is-databricks-genie)
2. [Architecture Overview](#2-architecture-overview)
3. [For the Implementation Team](#3-for-the-implementation-team)
4. [For the Provisioning & Management Team](#4-for-the-provisioning--management-team)
5. [Dev-to-Prod Promotion Guide](#5-dev-to-prod-promotion-guide)
6. [Governance — RACI for Fonterra Teams](#6-governance--raci-for-fonterra-teams)
7. [Cost Monitoring & Controls](#7-cost-monitoring--controls)
8. [Scope of Work — Task Breakdown](#8-scope-of-work--task-breakdown)
9. [Appendix — API Reference & Scripts](#9-appendix--api-reference--scripts)

---

## 1. What Is Databricks Genie?

Databricks AI/BI Genie is a **natural-language interface** that lets business users ask questions about their data and receive SQL-generated answers, tables, and visualisations.

### Key Facts
- **Not a simple chatbot** — it is a **compound AI system** using multiple interacting components (not a single LLM)
- Uses **Azure OpenAI Service** under the hood (partner-powered AI feature)
- Generates **read-only SQL** queries against Unity Catalog tables
- Enforces **Unity Catalog security** — row filters, column masks, user-level data access
- Business users **do not need SQL skills** or direct warehouse access

### Core Components

| Component | Description |
|---|---|
| **Genie Space** | The top-level container — a curated chat interface scoped to a domain/topic |
| **Data Objects** | Unity Catalog tables/views (up to 30 per space, aim for ≤5 for best accuracy) |
| **Knowledge Store** | Space-scoped metadata: synonyms, entity matching, join relationships, SQL expressions |
| **Instructions** | Example SQL queries, SQL functions, text instructions (up to 100 total per space) |
| **Trusted Assets** | Parameterised queries and UDFs that get a "Trusted" badge on responses |
| **Benchmarks** | Test questions for evaluating space accuracy (up to 500 per space) |

---

## 2. Architecture Overview

```
┌─────────────────────────────────────────────────────────┐
│                    USER QUESTION                         │
│              "What was the shelf life                    │
│               variance last month?"                     │
└──────────────────────┬──────────────────────────────────┘
                       │
                       ▼
┌──────────────────────────────────────────────────────────┐
│              GENIE COMPOUND AI SYSTEM                     │
│                                                          │
│  ┌──────────┐  ┌──────────────┐  ┌───────────────────┐  │
│  │ Context  │  │ Knowledge    │  │ SQL Generation    │  │
│  │ Assembly │─▶│ Store Match  │─▶│ (Azure OpenAI)    │  │
│  │          │  │              │  │                   │  │
│  └──────────┘  └──────────────┘  └────────┬──────────┘  │
│       │                                    │             │
│  Uses: UC metadata, column descriptions,   │             │
│  synonyms, example SQL, chat history,      │             │
│  SQL expressions, entity matching          │             │
│                                            ▼             │
│                              ┌──────────────────────┐    │
│                              │ Inspect Mode (Beta)  │    │
│                              │ Reviews & improves   │    │
│                              │ the generated SQL    │    │
│                              └──────────┬───────────┘    │
└─────────────────────────────────────────┼────────────────┘
                                          │
                                          ▼
┌──────────────────────────────────────────────────────────┐
│              SQL WAREHOUSE (Pro/Serverless)               │
│  • Author's compute credentials                          │
│  • User's data credentials (UC permissions)              │
│  • Read-only queries only                                │
└──────────────────────┬───────────────────────────────────┘
                       │
                       ▼
┌──────────────────────────────────────────────────────────┐
│              RESPONSE TO USER                             │
│  • Natural language summary                              │
│  • Result table                                          │
│  • Auto-generated visualisation                          │
│  • "Trusted" badge (if from trusted asset)               │
└──────────────────────────────────────────────────────────┘
```

### Prerequisites (Must Be True)

| Requirement | Owner |
|---|---|
| Partner-powered AI enabled at **account level** | Account Admin |
| Partner-powered AI enabled at **workspace level** | Workspace Admin |
| Unity Catalog metastore attached to workspace | Platform Admin |
| Pro or Serverless SQL Warehouse provisioned | Platform Admin |
| UC `SELECT` grants on relevant tables/views | Data Owner |

> ⚠️ **If partner-powered AI is disabled, Genie is completely unavailable** — this is a binary switch, not configurable per-space.

---

## 3. For the Implementation Team

### 3.1 Creating a Genie Space — Step by Step

1. **Define the domain** — Each space should serve ONE focused topic/audience
2. **Select tables** — Add UC tables/views (aim for ≤5, max 30)
3. **Write table/column descriptions** — Rich metadata = better SQL generation
4. **Configure the Knowledge Store** — Synonyms, entity matching, joins, SQL expressions
5. **Add instructions** — Follow the priority hierarchy below
6. **Add sample questions** — Shown to users when they open the space
7. **Test with benchmarks** — Validate accuracy before sharing
8. **Set permissions** — CAN VIEW / CAN RUN for business users

### 3.2 Instruction Priority Hierarchy (Critical)

**This is the single most important best practice.** Always prefer higher-priority instruction types:

```
┌─────────────────────────────────────────────┐
│ 1. SQL EXPRESSIONS (highest priority)       │
│    • Measures: revenue, margin, active_users │
│    • Filters: is_active, last_30_days       │
│    • Dimensions: region, product_category   │
│    • Include synonyms and descriptions      │
├─────────────────────────────────────────────┤
│ 2. EXAMPLE SQL QUERIES                      │
│    • For complex multi-part questions        │
│    • Parameterise for "Trusted" badge        │
│    • Include the question they answer        │
├─────────────────────────────────────────────┤
│ 3. SQL FUNCTIONS (UDFs)                     │
│    • For encapsulated business logic         │
│    • Genie cannot see internal SQL (secure)  │
│    • Responses marked "Trusted"              │
├─────────────────────────────────────────────┤
│ 4. TEXT INSTRUCTIONS (lowest — last resort)  │
│    • Only for guidance that cannot be SQL     │
│    • E.g., "All dates are in NZST timezone"  │
│    • One text block per space (counts as 1)  │
└─────────────────────────────────────────────┘
```

**Budget:** Up to **100 instructions total** per space (each example query = 1, each function = 1, text block = 1).

### 3.3 Knowledge Store Configuration

| Feature | What It Does | Best Practice |
|---|---|---|
| **Metadata customisation** | Space-specific table/column descriptions (doesn't affect UC) | Write business-friendly descriptions, not technical ones |
| **Format assistance** | Auto-generated representative values for columns | Review auto-generated values; disable for sensitive columns |
| **Entity matching** | Curated distinct values for string columns (≤120 cols, ≤1,024 values each) | Add for columns users will filter on (product names, regions, etc.) |
| **Join relationships** | Table relationships with SQL join conditions | Define all joins explicitly; don't rely on Genie to infer |
| **SQL expressions** | Reusable measures, filters, dimensions with names + SQL + synonyms | This is your #1 tool — define every business term as a SQL expression |

### 3.4 Trusted Assets — How to Get the "Trusted" Badge

Only two types produce trusted responses:

**A) Parameterised Example SQL Queries**
```sql
-- Question: What is the total production for {product} in {month}?
SELECT product_name, SUM(production_kg) as total_kg
FROM prod_catalog.manufacturing.daily_output
WHERE product_name = '{product}'
  AND date_trunc('month', production_date) = '{month}'
GROUP BY product_name
```
- Users can edit parameter values and re-run
- The exact SQL template is used (Genie doesn't modify it)

**B) SQL UDFs (Table Functions)**
```sql
CREATE FUNCTION prod_catalog.shelf_life.get_variance(
    product STRING DEFAULT NULL COMMENT 'Product name, e.g., Whole Milk Powder',
    start_date DATE DEFAULT NULL COMMENT 'Start date in YYYY-MM-DD format'
)
RETURNS TABLE
COMMENT 'Returns shelf life variance by product and date range'
AS
SELECT ...
```
- Always use `DEFAULT NULL` and handle NULL in the function body
- Always add `COMMENT` on every parameter
- Genie cannot see or modify internal SQL

### 3.5 Benchmarking — Testing Your Space

| Setting | Recommendation |
|---|---|
| Number of test questions | Start with 20–50, grow to 500 |
| Phrasings per question | 2–4 different ways to ask the same thing |
| Include expected SQL | Yes — Genie compares generated vs expected |
| Re-run cadence | After every instruction change |
| Result expiry | 7 days — re-run regularly |

### 3.6 Common Pitfalls & Fixes

| Problem | Root Cause | Fix |
|---|---|---|
| Genie uses wrong column | Ambiguous column names | Add column descriptions + synonyms in Knowledge Store |
| Wrong filter values | Genie doesn't know valid values | Add entity matching for that column |
| Bad joins | Missing/wrong join relationships | Define explicit joins in Knowledge Store |
| Jargon not understood | Business terms not mapped | Add SQL expressions with synonyms |
| Inconsistent results | Non-deterministic AI behaviour | Use parameterised queries for critical questions (→ Trusted) |
| Slow responses | Too many tables in scope | Reduce to ≤5 tables; use Serverless warehouse |
| Token limit exceeded | Too much context | Reduce instructions; split into multiple focused spaces |
| Timezone errors | Implicit timezone assumptions | Add text instruction: "All timestamps are in NZST" |

### 3.7 Knowledge Mining (Auto-Suggestions)

Genie automatically suggests improvements:
- **From UC metadata:** Auto-imports PK/FK as join relationships
- **From author interactions:** Thumbs-up and downloads generate suggested SQL expressions and joins
- **Review these regularly** — accept good ones, reject bad ones

---

## 4. For the Provisioning & Management Team

### 4.1 Workspace Setup Checklist

| # | Task | Details |
|---|---|---|
| 1 | **Enable partner-powered AI** | Account-level → Workspace-level. If account admin enforces OFF, workspace admin cannot override |
| 2 | **Attach UC metastore** | Must be attached to all workspaces (dev + prod) |
| 3 | **Provision SQL Warehouse** | **Serverless recommended** for Genie. Pro also works. Each space is tied to one warehouse |
| 4 | **Configure access mode** | Ensure warehouse uses appropriate access mode for UC |
| 5 | **Network / IP access lists** | Configure if required by security policy |
| 6 | **Cross-geo processing** | Genie may process data cross-region — confirm with compliance team |
| 7 | **Enable Inspect Mode** (optional) | Workspace admin → Previews page. Improves SQL accuracy |
| 8 | **Enable audit logging** | Ensure `system.access.audit` is accessible |

### 4.2 User Provisioning & Access Model

| Persona | Workspace Entitlement | Warehouse Access | Data Access (UC) | Genie Space ACL |
|---|---|---|---|---|
| **Space Author** (analyst) | Databricks SQL | CAN USE on warehouse | `SELECT` on tables | CAN MANAGE (auto-assigned on create) |
| **Space Editor** | Databricks SQL | CAN USE on warehouse | `SELECT` on tables | CAN EDIT |
| **Business User** | **Consumer access only** | **Not needed** — uses author's compute | `SELECT` on tables | CAN RUN or CAN VIEW |
| **Admin** | Full workspace admin | Full | Full | CAN MANAGE |

> 💡 **Key insight:** Business users only need **Consumer access** (not a full Databricks SQL entitlement) and **do not need warehouse access**. Queries run on the author's embedded compute credentials, but the user's own UC data permissions are enforced.

### 4.3 Monitoring Genie Usage

#### A) UI Monitoring Tab
- Available to users with **CAN MANAGE** on a space
- Shows all Q&A interactions, filter by time / rating / user / status
- Review flagged responses and user feedback

#### B) System Audit Tables
Query `system.access.audit` where `service_name = 'aibiGenie'`:

| Action Name | What It Captures |
|---|---|
| `genieStartConversationMessage` | New conversation starts |
| `genieCreateConversationMessage` | Follow-up messages |
| `updateConversationMessageFeedback` | User feedback (thumbs up/down) |
| `createConversationMessageComment` | Review requests with comments |

```sql
-- Example: Daily Genie usage dashboard
SELECT
  date_trunc('day', event_time) AS day,
  action_name,
  COUNT(*) AS event_count,
  COUNT(DISTINCT user_identity.email) AS unique_users
FROM system.access.audit
WHERE service_name = 'aibiGenie'
  AND event_time >= DATEADD(DAY, -30, CURRENT_TIMESTAMP())
GROUP BY 1, 2
ORDER BY 1 DESC, 3 DESC
```

#### C) Alerts
Set Databricks SQL alerts on audit log queries to notify on:
- Usage spikes (approaching 20 QPM limit)
- High error rates
- Low feedback scores

### 4.4 Capacity Limits to Plan For

| Limit | Value | Notes |
|---|---|---|
| Tables per space | **30** (aim ≤5) | More tables = lower accuracy |
| Instructions per space | **100** | Queries + functions + 1 text block |
| Conversations per space | **10,000** | Archive/delete old conversations |
| Messages per conversation | **10,000** | |
| UI throughput | **20 QPM / workspace** | Across ALL spaces in the workspace |
| API throughput (free tier) | **5 QPM / workspace** | Contact Databricks to scale |
| API query results | **5,000 rows** per response | |
| Entity matching columns | **120 / space** | String columns only |
| Entity matching values | **1,024 / column** | Each ≤127 characters |

---

## 5. Dev-to-Prod Promotion Guide

### 5.1 Current State of Tooling

| Tool | Genie Support | Notes |
|---|---|---|
| **Databricks Asset Bundles (DABs)** | ❌ Not a first-class resource | Genie spaces cannot be defined in `databricks.yml` |
| **REST API** | ✅ Full management APIs | Create, Get (export), Update spaces programmatically |
| **Terraform** | ❌ No resource exists | No `databricks_genie_space` in the provider |
| **Databricks CLI** | ❌ No direct Genie commands | Use CLI only for authentication context |
| **UI Clone** | ✅ Within same workspace only | Copies config but NOT chat history or monitoring data |

> **Bottom line:** The REST API with `serialized_space` is the **only supported automation path** for cross-workspace promotion today.

### 5.2 The `serialized_space` Field — Your Key to CI/CD

When you export a Genie space via API, the `serialized_space` field contains the **complete configuration as JSON**:
- Data sources (tables, metric views, column configs)
- All instructions (text, example SQL, functions)
- Join specifications
- SQL expressions (measures, filters, dimensions)
- Entity matching configuration
- Benchmarks
- Sample questions

### 5.3 Promotion Workflow

```
┌─────────────────────────────────────────────────────────────────┐
│                    DEV WORKSPACE                                 │
│                                                                  │
│  1. Authors build & test Genie space                            │
│  2. Run benchmarks — confirm accuracy meets threshold            │
│  3. Get sign-off from domain stakeholders                        │
│                                                                  │
│  4. Export: GET /api/2.0/genie/spaces/{id}                      │
│     ?include_serialized_space=true                               │
│                                                                  │
└──────────────────────┬──────────────────────────────────────────┘
                       │
                       ▼
┌──────────────────────────────────────────────────────────────────┐
│                    GIT REPOSITORY                                 │
│                                                                   │
│  5. Store serialized_space.json in version control               │
│  6. Store environment config (catalog mapping, warehouse IDs)    │
│  7. Pull Request → Code Review → Approve                        │
│                                                                   │
│  genie_spaces/                                                    │
│  ├── shelf_life/                                                  │
│  │   ├── serialized_space.json    ← exported config              │
│  │   └── env_config.yaml          ← environment mappings         │
│  ├── production_quality/                                          │
│  │   ├── serialized_space.json                                    │
│  │   └── env_config.yaml                                          │
│  └── scripts/                                                     │
│      └── promote_genie.py         ← promotion script             │
│                                                                   │
└──────────────────────┬───────────────────────────────────────────┘
                       │
                       ▼
┌──────────────────────────────────────────────────────────────────┐
│               AZURE DEVOPS PIPELINE                               │
│                                                                   │
│  8. Transform: Replace catalog references                        │
│     fonterra_dev.schema.table → fonterra_prod.schema.table       │
│  9. Replace warehouse_id (dev → prod)                            │
│  10. Create or Update space in prod workspace:                    │
│      POST /api/2.0/genie/spaces  (new)                           │
│      PUT /api/2.0/genie/spaces/{id}  (existing)                  │
│  11. Set permissions via API                                      │
│                                                                   │
└──────────────────────┬───────────────────────────────────────────┘
                       │
                       ▼
┌──────────────────────────────────────────────────────────────────┐
│                    PROD WORKSPACE                                 │
│                                                                   │
│  12. Genie space live with prod catalog/warehouse                │
│  13. Validate: run benchmark questions against prod              │
│  14. Monitor via audit logs + UI monitoring tab                  │
│                                                                   │
└──────────────────────────────────────────────────────────────────┘
```

### 5.4 Environment Configuration

**Recommended naming convention:**
```
DEV:  fonterra_dev.shelf_life.predictions
PROD: fonterra_prod.shelf_life.predictions
       ^^^^^^^^^^^^
       Only the catalog name changes
```

This makes promotion a simple string replacement — the schema and table names stay the same.

**Environment config file (store alongside the serialized_space.json):**
```yaml
# genie_spaces/shelf_life/env_config.yaml
space_name: "Shelf Life Analytics"
environments:
  dev:
    workspace_url: "https://adb-dev-xxxx.azuredatabricks.net"
    catalog: "fonterra_dev"
    warehouse_id: "abc123def456"
    space_id: ""  # set after first deploy
  prod:
    workspace_url: "https://adb-prod-xxxx.azuredatabricks.net"
    catalog: "fonterra_prod"
    warehouse_id: "xyz789ghi012"
    space_id: ""  # set after first deploy
```

### 5.5 Azure DevOps Pipeline Template

```yaml
# azure-pipelines/promote-genie.yml
trigger:
  branches:
    include: [main]
  paths:
    include: [genie_spaces/*]

variables:
  - group: databricks-prod-secrets  # PROD_TOKEN, PROD_WORKSPACE_URL

stages:
  - stage: ValidateAndPromote
    jobs:
      - job: PromoteGenie
        steps:
          - task: UsePythonVersion@0
            inputs:
              versionSpec: '3.10'

          - script: pip install requests pyyaml
            displayName: 'Install dependencies'

          - script: |
              python genie_spaces/scripts/promote_genie.py \
                --space-dir genie_spaces/shelf_life \
                --target-env prod
            displayName: 'Promote Genie to Prod'
            env:
              PROD_TOKEN: $(PROD_TOKEN)
              PROD_WORKSPACE_URL: $(PROD_WORKSPACE_URL)
```

### 5.6 What Gets Promoted vs What Doesn't

| ✅ Promoted | ❌ NOT Promoted |
|---|---|
| Table selection | Chat history / conversations |
| Knowledge store config | Monitoring data |
| All instructions | User feedback / ratings |
| SQL expressions | Permissions (must be set separately) |
| Join relationships | Space-specific IDs (regenerated) |
| Benchmarks | |
| Sample questions | |
| General settings | |

---

## 6. Governance — RACI for Fonterra Teams

> **Role mapping note:** In Databricks, the **Space Author** is the person whose compute credentials are embedded in the Genie space — typically a domain analyst who configures tables, instructions, and the Knowledge Store. At Fonterra, this role sits **within the Implementation Team**. The RACI below is structured around Fonterra's two teams, with the Space Author responsibilities folded into the Implementation Team.

### 6.1 RACI Matrix

| Activity | Implementation Team (incl. Space Author) | Provisioning & Management Team | Data Owner / Steward | Business Stakeholder |
|---|---|---|---|---|
| Define use case & questions | C | I | I | **R/A** |
| Select & prepare UC tables | **R** | I | **A** | C |
| Configure Genie space (tables, descriptions, Knowledge Store) | **R/A** | I | I | C |
| Write SQL expressions & instructions | **R/A** | I | I | C |
| Create trusted assets (parameterised queries, UDFs) | **R/A** | I | I | I |
| Run benchmarks & validate accuracy | **R/A** | I | I | C |
| Provision workspace & SQL warehouse | I | **R/A** | I | I |
| Enable partner-powered AI & Inspect Mode | I | **R/A** | I | I |
| Manage user access & Genie space permissions | C | **R** | **A** | I |
| Monitor cost & warehouse capacity | I | **R/A** | I | I |
| Monitor usage, feedback & audit logs | **R** | C | I | C |
| Set up monitoring dashboards & alerts | C | **R/A** | I | I |
| Promote Genie space dev → prod | **R** | **A** | I | I |
| Approve data access (UC grants) | I | I | **R/A** | I |
| Ongoing instruction maintenance & tuning | **R/A** | I | I | C |
| Incident response & rollback | **R** | **R** | I | I |

**R** = Responsible, **A** = Accountable, **C** = Consulted, **I** = Informed

> 💡 **Embedded compute credentials — pick the right warehouse owner:** Whoever creates the Genie space becomes its "author" — their selected SQL warehouse is embedded, and **all end-user queries run on that warehouse using the author's compute credentials**. If that person loses warehouse access or leaves the organisation, the space can break. To mitigate this:
> - Assign the space to a **shared SQL Warehouse** that the Provisioning Team manages (not a personal one)
> - Consider having a **team lead or service account** within the Implementation Team create production spaces
> - Document which identity owns each space in the environment config (`env_config.yaml`)
> - The Provisioning Team should monitor warehouse ownership as part of their quarterly review

### 6.2 Review Cadence

| Frequency | Activity | Who |
|---|---|---|
| **Weekly** | Review monitoring tab — flagged questions, low-rated responses | Implementation Team |
| **Fortnightly** | Review knowledge mining suggestions, update instructions | Implementation Team |
| **Monthly** | Re-run full benchmarks, review accuracy trends | Implementation Team |
| **Monthly** | Review cost & capacity metrics, warehouse utilisation | Provisioning Team |
| **Monthly** | Verify space author accounts are still active & warehouse access is intact | Provisioning Team |
| **Quarterly** | Governance review — access, costs, new use cases, RACI refresh | All teams + Business Stakeholders |

### 6.3 Change Management Process

```
1. Clone space in dev workspace
2. Make changes to the clone
3. Run benchmarks on clone
4. If accuracy ≥ threshold → merge changes into main space
5. Export → Git → PR → Review → Approve
6. Promote to prod via pipeline
7. Validate in prod
```

---

## 7. Cost Monitoring & Controls

### 7.1 What Generates Cost

| Cost Driver | Details |
|---|---|
| **SQL Warehouse compute** | Every Genie question executes SQL on the warehouse. Author's warehouse is used |
| **Serverless compute** | If using Serverless SQL Warehouse — billed per DBU |
| **Azure OpenAI** | Partner-powered AI — included in Databricks pricing, not separate |
| **Inspect Mode** | Additional SQL queries for verification — increases compute cost per question |
| **Entity matching storage** | Stored in workspace storage bucket — minimal cost |

### 7.2 Cost Monitoring Queries

```sql
-- Genie questions per day (proxy for compute cost)
SELECT
  date_trunc('day', event_time) AS day,
  COUNT(*) AS total_questions,
  COUNT(DISTINCT user_identity.email) AS unique_users
FROM system.access.audit
WHERE service_name = 'aibiGenie'
  AND action_name IN ('genieStartConversationMessage', 'genieCreateConversationMessage')
  AND event_time >= DATEADD(DAY, -30, CURRENT_TIMESTAMP())
GROUP BY 1
ORDER BY 1 DESC
```

### 7.3 Cost Controls

| Control | How |
|---|---|
| **Warehouse auto-stop** | Set auto-stop timeout (e.g., 10 min) to avoid idle cost |
| **Warehouse max scaling** | Limit max clusters on the warehouse |
| **Throughput limits** | Built-in: 20 QPM/workspace (UI), 5 QPM (API) |
| **Budget alerts** | Azure cost management alerts on the Databricks resource |
| **Space access control** | Limit who can create spaces (fewer spaces = fewer warehouses) |

---

## 8. Scope of Work — Task Breakdown

### Phase 1: Foundation (Weeks 1–2)

| # | Task | Team | Deliverable |
|---|---|---|---|
| 1.1 | Confirm Genie requirements & success criteria | Both | Requirements doc |
| 1.2 | Review current Genie use cases built by Fonterra | Implementation | Assessment report |
| 1.3 | Review Genie architecture & prerequisites | Provisioning | Architecture checklist |
| 1.4 | Verify partner-powered AI enabled | Provisioning | ✅ Confirmed |
| 1.5 | Verify UC metastore & catalog/schema structure | Provisioning | UC readiness |

### Phase 2: Best Practices Education (Weeks 2–3)

| # | Task | Team | Deliverable |
|---|---|---|---|
| 2.1 | Genie configuration best practices workshop | Implementation | Training deck + recording |
| 2.2 | Instruction hierarchy & knowledge store deep-dive | Implementation | Best practices guide |
| 2.3 | Trusted assets & UDF design patterns | Implementation | UDF templates |
| 2.4 | Benchmarking & accuracy evaluation walkthrough | Implementation | Benchmark template |
| 2.5 | Workspace provisioning & user management guide | Provisioning | Admin runbook |
| 2.6 | Monitoring, audit logs & alerting setup | Provisioning | Monitoring dashboard + alerts |

### Phase 3: Dev-to-Prod Promotion (Weeks 3–4)

| # | Task | Team | Deliverable |
|---|---|---|---|
| 3.1 | Define dev/prod workspace strategy | Both | Environment doc |
| 3.2 | Design catalog naming convention (dev/prod) | Both | Naming standard |
| 3.3 | Create promotion script (serialized_space API) | Implementation | Python script in Git |
| 3.4 | Design Azure DevOps pipeline for Genie promotion | Implementation | Pipeline YAML |
| 3.5 | Test end-to-end dev → prod promotion | Both | Validation report |

### Phase 4: Governance & Operations (Weeks 4–5)

| # | Task | Team | Deliverable |
|---|---|---|---|
| 4.1 | Finalise RACI matrix | Both | Signed RACI |
| 4.2 | Define review cadence & change management process | Both | Process doc |
| 4.3 | Set up cost monitoring dashboards | Provisioning | Dashboard |
| 4.4 | Define capacity planning & scaling approach | Provisioning | Capacity plan |
| 4.5 | Create Genie configuration guide (internal) | Implementation | Config guide |

### Phase 5: Apply & Validate (Weeks 5–6)

| # | Task | Team | Deliverable |
|---|---|---|---|
| 5.1 | Apply best practices to selected use case | Implementation | Updated Genie space |
| 5.2 | Run benchmarks and validate accuracy | Implementation | Benchmark results |
| 5.3 | Execute dev → prod promotion for the use case | Both | Prod Genie space live |
| 5.4 | End-user acceptance testing | Both + Business | UAT sign-off |
| 5.5 | Handover & knowledge transfer | Both | KT session + docs |

---

## 9. Appendix — API Reference & Scripts

### 9.1 Key API Endpoints

| Operation | Method | Endpoint |
|---|---|---|
| **Create space** | POST | `/api/2.0/genie/spaces` |
| **Export space** | GET | `/api/2.0/genie/spaces/{space_id}?include_serialized_space=true` |
| **Update space** | PUT | `/api/2.0/genie/spaces/{space_id}` |
| **Start conversation** | POST | `/api/2.0/genie/spaces/{space_id}/start-conversation` |
| **Get message** | GET | `.../conversations/{conv_id}/messages/{msg_id}` |
| **Query result** | GET | `.../messages/{msg_id}/attachments/{att_id}/query-result` |

### 9.2 Promotion Script (Python)

```python
"""
promote_genie.py — Promote a Genie space from dev to prod
Usage: python promote_genie.py --space-dir genie_spaces/shelf_life --target-env prod
"""
import json, os, argparse, requests, yaml

def load_config(space_dir):
    with open(f"{space_dir}/env_config.yaml") as f:
        return yaml.safe_load(f)

def load_serialized_space(space_dir):
    with open(f"{space_dir}/serialized_space.json") as f:
        return json.load(f)

def transform_catalog(serialized_space, source_catalog, target_catalog):
    """Replace all catalog references in the serialized space."""
    space_str = json.dumps(serialized_space)
    space_str = space_str.replace(f"{source_catalog}.", f"{target_catalog}.")
    return json.loads(space_str)

def deploy_space(workspace_url, token, warehouse_id, title, description,
                 serialized_space, space_id=None):
    headers = {"Authorization": f"Bearer {token}", "Content-Type": "application/json"}
    body = {
        "title": title,
        "description": description,
        "warehouse_id": warehouse_id,
        "serialized_space": json.dumps(serialized_space)
    }

    if space_id:
        # Update existing space
        resp = requests.put(
            f"{workspace_url}/api/2.0/genie/spaces/{space_id}",
            headers=headers, json=body
        )
    else:
        # Create new space
        resp = requests.post(
            f"{workspace_url}/api/2.0/genie/spaces",
            headers=headers, json=body
        )

    resp.raise_for_status()
    result = resp.json()
    print(f"Space deployed: {result.get('space_id', space_id)}")
    return result

def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--space-dir", required=True)
    parser.add_argument("--target-env", required=True, choices=["dev", "prod"])
    args = parser.parse_args()

    config = load_config(args.space_dir)
    serialized = load_serialized_space(args.space_dir)

    source_env = "dev"
    target_env = args.target_env
    source_catalog = config["environments"][source_env]["catalog"]
    target_catalog = config["environments"][target_env]["catalog"]

    transformed = transform_catalog(serialized, source_catalog, target_catalog)

    env = config["environments"][target_env]
    deploy_space(
        workspace_url=env.get("workspace_url", os.environ.get("PROD_WORKSPACE_URL")),
        token=os.environ.get(f"{target_env.upper()}_TOKEN"),
        warehouse_id=env["warehouse_id"],
        title=config["space_name"],
        description=config.get("description", ""),
        serialized_space=transformed,
        space_id=env.get("space_id") or None
    )

if __name__ == "__main__":
    main()
```

### 9.3 Export Script (Python)

```python
"""
export_genie.py — Export a Genie space configuration to JSON
Usage: python export_genie.py --workspace-url https://... --space-id abc123 --output-dir genie_spaces/shelf_life
"""
import json, os, argparse, requests

def export_space(workspace_url, token, space_id, output_dir):
    headers = {"Authorization": f"Bearer {token}"}
    resp = requests.get(
        f"{workspace_url}/api/2.0/genie/spaces/{space_id}?include_serialized_space=true",
        headers=headers
    )
    resp.raise_for_status()
    data = resp.json()

    os.makedirs(output_dir, exist_ok=True)
    serialized = json.loads(data["serialized_space"])
    with open(f"{output_dir}/serialized_space.json", "w") as f:
        json.dump(serialized, f, indent=2)

    print(f"Exported: {data['title']} → {output_dir}/serialized_space.json")

def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--workspace-url", required=True)
    parser.add_argument("--space-id", required=True)
    parser.add_argument("--output-dir", required=True)
    args = parser.parse_args()

    export_space(
        args.workspace_url,
        os.environ["DATABRICKS_TOKEN"],
        args.space_id,
        args.output_dir
    )

if __name__ == "__main__":
    main()
```

### 9.4 Validation Rules for `serialized_space`

| Rule | Detail |
|---|---|
| Version field | Required, must be `2` |
| IDs | 32-character lowercase hex (UUID without hyphens) |
| Sorting | All collections must be pre-sorted alphabetically by ID |
| Uniqueness | All IDs must be unique within their scope |
| String max length | 25,000 characters |
| Array max items | 10,000 |
| Table identifiers | Three-level: `catalog.schema.table` |
| Text instructions | At most 1 per space |

---

## 📋 Quick Reference Card

### For Implementation Team
✅ Keep spaces focused (1 topic, ≤5 tables)
✅ SQL expressions > example queries > text instructions
✅ Parameterise queries for "Trusted" badge
✅ Run benchmarks after every change
✅ Review knowledge mining suggestions weekly
✅ Use entity matching for filter columns
✅ Define all joins explicitly

### For Provisioning Team
✅ Serverless SQL Warehouse recommended
✅ Partner-powered AI must be ON (account + workspace)
✅ Business users only need Consumer access
✅ Monitor via `system.access.audit` + `aibiGenie` service
✅ Set warehouse auto-stop and max scaling
✅ Budget: 20 QPM/workspace (UI), 5 QPM (API)
✅ Use REST API for cross-workspace promotion

---

*Document version: 1.0 | Generated: March 2026*
