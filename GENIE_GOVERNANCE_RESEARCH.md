# Databricks AI/BI Genie — Governance, Provisioning & Best Practices Research

> **Research Date:** 19 March 2026  
> **Sources:** Databricks Official Docs (AWS + Azure), Microsoft Learn  
> **Scope:** Provisioning/Management, Implementation, Governance (RACI)

---

## PART 1: PROVISIONING & MANAGEMENT TEAM

### 1.1 Technical Requirements & Limits

| Requirement | Detail |
|---|---|
| **Data Platform** | Unity Catalog — all data must be registered (managed tables, external tables, foreign tables, views, metric views, materialized views) |
| **Compute** | **Pro SQL Warehouse** or **Serverless SQL Warehouse** (Serverless recommended for optimal performance) |
| **Table Limit** | Max **30 tables or views** per Genie space |
| **Throughput (UI)** | **20 questions/minute/workspace** across all Genie spaces |
| **Throughput (API free tier)** | Best-effort **5 questions/minute/workspace** across all spaces |
| **Capacity** | 10,000 conversations per space; 10,000 messages per conversation |
| **Instructions Limit** | Up to **100 instructions total** per space (each example SQL query = 1, each SQL function = 1, entire general instructions text block = 1) |
| **Benchmark Limit** | Up to **500 benchmark questions** per space |
| **Entity Matching** | Up to **120 columns** with entity matching; each column max **1,024 distinct values**, each up to **127 characters** |
| **AI Feature Dependency** | Genie uses **Partner-powered AI features** — must be enabled at **both account and workspace levels** |
| **Cross-Geo Processing** | If workspace is in a region where data cannot be processed in the same Geo, **cross-Geo processing** must be enabled by account admin |

### 1.2 How to Provision and Manage Genie Workspaces

#### Account-Level Setup
1. **Enable Partner-powered AI features** at the account level (account admin required)
2. **Configure SCIM provisioning** — sync users/groups from identity provider (Azure AD / Okta) to Databricks account
3. **Configure SSO with Unified Login** — recommended for all accounts
4. **Enable cross-Geo processing** if required for your region

#### Workspace-Level Setup
1. **Enable Partner-powered AI features** at the workspace level
2. **Provision a Pro or Serverless SQL Warehouse** — Serverless recommended
3. **Configure entitlements** for users:
   - **Databricks SQL entitlement** → can create/edit dashboards and Genie spaces
   - **Consumer access entitlement** → can view/run published dashboards and Genie spaces
4. **Grant Unity Catalog privileges** — at minimum `SELECT` on data objects
5. **Configure IP Access Lists** if network restrictions are in place (applies to all Genie users)

#### Workspace Admin Settings Affecting Genie
| Setting | Location | Impact |
|---|---|---|
| Partner-powered AI features | Account & Workspace settings | Enables/disables Genie entirely |
| SQL results download | Settings → Security | Controls whether users can download Genie results as CSV |
| Dashboard email subscriptions | Settings → Notifications | Controls email subscription sharing |
| Previews management | Settings → Previews | Controls access to beta features (e.g., Inspect mode) |
| IP access lists | Security → Network | Restricts access to approved IP ranges (VPN) |

### 1.3 Compute & Cost — What Does Genie Use?

#### Compute Model
- Genie spaces require a **Pro SQL Warehouse** or **Serverless SQL Warehouse**
- When an author creates/configures a Genie space, they select a warehouse and their **compute credentials are embedded** into the space
- **All queries for all users** run using the embedded compute credentials of the author who configured the warehouse
- If a different author changes the warehouse later, **their credentials replace** the original
- End users do **NOT** need direct warehouse permissions — they get compute access via the embedded credentials
- However, end users have their **own data credentials** applied, so they only see data they have permission to access (Unity Catalog row/column-level security is enforced)

#### Billing Implications
| Cost Component | Details |
|---|---|
| **SQL Warehouse compute** | All Genie queries run on the configured warehouse — billed as Databricks SQL compute (DBU) |
| **Pro SQL Warehouse** | Standard per-DBU pricing; must be running to serve queries |
| **Serverless SQL Warehouse** | Pay-per-query; auto-scales; recommended for Genie (better cold-start performance) |
| **AI/BI Genie AI processing** | Genie uses partner-powered AI (LLM inference) — billed as part of AI/BI features |
| **System tables storage** | Audit logs stored in `system.access.audit` — minimal storage cost |

#### Capacity Planning Considerations
- **Throughput cap**: 20 questions/minute/workspace (contact Databricks to scale beyond)
- **Warehouse sizing**: Size the SQL warehouse based on expected concurrent users and query complexity
- **Serverless is preferred**: Auto-scales, no idle cost, better UX for sporadic usage patterns
- **Multiple spaces share the same throughput limit** per workspace
- **Entity matching data** is stored in workspace storage bucket — plan for storage

### 1.4 User Provisioning & Access Management

#### Identity Hierarchy
```
Databricks Account
 ├── Account Users (can view published dashboards with shared data permissions)
 └── Workspace(s)
      ├── Workspace Users with "Databricks SQL" entitlement → full create/edit/manage
      └── Workspace Users with "Consumer access" entitlement → view/run only
```

#### Genie Space ACL Permissions
| Permission Level | Capabilities |
|---|---|
| **CAN VIEW** | View the space (read-only) |
| **CAN RUN** | View and run queries in the space |
| **CAN EDIT** | Edit instructions, add/remove trusted assets, add data objects, change warehouse |
| **CAN MANAGE** | Full control including sharing, monitoring, deleting |

#### End User Requirements to Use a Genie Space
1. **Consumer access** or **Databricks SQL** entitlement
2. At least `SELECT` privileges on **all** Unity Catalog data objects used in the space
3. At least **CAN VIEW / CAN RUN** on the Genie space itself
4. Must be a **member of the originating workspace**
5. For trusted assets (UDFs): `CAN USE` on catalog/schema + `EXECUTE` on the function

#### Sharing Model
- New Genie spaces are saved to the creator's **user folder** by default
- Spaces inherit permissions from their enclosing folder
- Authors can share with specific users/groups at specific permission levels
- Individual users and small group members receive **email notifications** when shared
- A **shareable link** can be copied from the Share dialog

### 1.5 Monitoring Usage & Adoption

#### In-App Monitoring Tab
- Available to users with **CAN MANAGE** permissions
- Shows **all questions and answers** asked in the space
- Filter by **time, rating, user, or status**
- View user feedback (upvotes, downvotes, "Fix it", "Request review")
- Click any question to see the full chat thread

#### Audit Logs (System Tables)
All Genie activity is logged in `system.access.audit` with `service_name = 'aibiGenie'`.

**Key Audit Log Queries:**

##### 1. Track Feedback Ratings (last 30 days)
```sql
SELECT
  user_identity.email as user_email,
  action_name,
  request_params.space_id,
  request_params.feedback_rating,
  *
FROM system.access.audit
WHERE
  service_name = 'aibiGenie'
  AND action_name = 'updateConversationMessageFeedback'
  AND event_date >= current_date() - interval 30 days
```

##### 2. Track Review Requests (last 30 days)
```sql
SELECT
  user_identity.email as user_email,
  action_name,
  request_params.space_id,
  *
FROM system.access.audit
WHERE
  service_name = 'aibiGenie'
  AND action_name = 'createConversationMessageComment'
  AND event_date >= current_date() - interval 30 days
```

##### 3. Monitor API Response Codes & Throughput
```sql
SELECT
  date_trunc('minute', event_time) as event_minute,
  response.status_code,
  COUNT(*) as request_count
FROM system.access.audit
WHERE
  service_name = 'aibiGenie'
  AND action_name IN ('genieStartConversationMessage', 'genieCreateConversationMessage')
  AND event_date >= current_date() - interval 30 days
GROUP BY
  date_trunc('minute', event_time),
  response.status_code
ORDER BY event_minute, response.status_code
```

##### 4. Set Up Automated Alerts
- Use Databricks SQL Alerts to automate monitoring on any of the above queries
- Set thresholds (e.g., alert when 429 rate-limit errors exceed X per hour)
- See: `Create an alert` in Databricks SQL

### 1.6 Network & Security Considerations

| Area | Details |
|---|---|
| **Data Access Governance** | Unity Catalog controls all access — row filters and column masks are enforced |
| **IP Access Lists** | If configured, Genie is only accessible from approved IP ranges (VPN required) |
| **SSO / Unified Login** | Recommended; if switched from OTP to SSO, verify all Genie recipients can still authenticate |
| **SCIM Provisioning** | Automates user lifecycle; deactivated users lose access immediately |
| **OAuth** | Recommended over PATs for API authentication |
| **Generated SQL is read-only** | Genie never generates write/modify operations — queries are always SELECT |
| **Embedded Credentials** | Author's compute credentials are embedded; user's data credentials are applied at runtime |
| **Download Controls** | Workspace admins can disable CSV downloads from Genie (Settings → Security → SQL results download) |
| **Cross-Geo Processing** | Must be explicitly enabled if workspace region requires it |
| **Partner-powered AI** | Data is sent to partner AI models for processing — review Databricks AI trust & safety docs |

---

## PART 2: IMPLEMENTATION TEAM

### 2.1 Genie Space Configuration Best Practices

#### Guiding Principles
1. **Think of Genie as a new data analyst joining your company** — it needs clear context
2. **Provide concise, well-documented datasets** — quality UC metadata is critical
3. **Prioritize SQL expressions and example SQL over text instructions**
4. **Write clear, specific text instructions** — avoid vague guidance
5. **Avoid conflicting instructions** — ensure consistency across all instruction types
6. **Curating is iterative** — start small, add over time based on feedback

#### Start Small
- Include only tables necessary to answer the target questions
- Aim for **≤5 tables** initially
- Limit the number of columns (hide irrelevant ones)
- Work within the **30 table limit** — prejoin related tables into views or metric views if needed
- Start with minimal instructions and basic examples
- Plan to iterate based on real user needs

#### Define the Purpose
- Identify the **specific audience and purpose** for each space
- A space should answer questions for a **particular topic** and **specific audience**
- Do NOT create general-purpose cross-domain spaces
- Simplify datasets by prejoining tables and removing unnecessary columns

#### Have a Domain Expert Define the Space
- The space creator should understand both the **data** and the **business insights**
- **Data analysts proficient in SQL** are ideal space curators

### 2.2 Table Selection & Preparation

#### Selection Criteria
- Unity Catalog registered data only (managed tables, external tables, foreign tables, views, metric views, materialized views)
- Well-annotated with clear column names and descriptions
- Inspect AI-generated descriptions for accuracy before using
- Resolve ambiguous column names across tables
- Prejoin related tables into views to reduce complexity

#### Data Preparation Checklist
- [ ] Define primary keys and foreign keys in Unity Catalog (auto-imported as join relationships)
- [ ] Add clear `COMMENT` on all tables and columns in Unity Catalog
- [ ] Create views for complex joins or pre-aggregated metrics
- [ ] Use metric views for pre-defined metrics, dimensions, and aggregations
- [ ] Remove/hide unnecessary columns
- [ ] Ensure data types are correct (especially date/time columns)
- [ ] For foreign tables: create materialized views to ensure column comments are accessible

#### Important: Genie Can Query Beyond Added Tables
> **Note:** Genie can query tables beyond those explicitly added to a space. Access is controlled by Unity Catalog permissions, not by the Genie space itself. If instructions or metadata reference external tables, Genie can include them in generated queries.

### 2.3 Knowledge Store Configuration

The knowledge store is scoped to the Genie space and does **NOT** affect Unity Catalog metadata.

#### Components
| Component | Purpose |
|---|---|
| **Metadata customization** | Space-specific table/column descriptions, synonyms |
| **Prompt matching** | Format assistance (auto data type sampling) + entity matching (curated value lists) |
| **Join relationships** | Define how tables join (many-to-one, one-to-many, one-to-one) |
| **SQL expressions** | Reusable measures, filters, dimensions capturing business logic |

#### Metadata Best Practices
- Add **space-specific descriptions** for tables and columns (doesn't overwrite UC metadata)
- Add **column synonyms** mapping business terms to column names (e.g., "revenue" → `total_sales_amount`)
- **Hide irrelevant columns** to keep Genie focused
- Edit column metadata using the pencil icon in Configure → Data

#### Prompt Matching
- **Format assistance** (auto): Provides representative values for all eligible columns; helps Genie understand data types/patterns
- **Entity matching** (opt-in): Curated lists of distinct values for categorical columns (e.g., state codes, product categories, department names)
- Only supports **string columns**
- Tables with **row filters or column masks** are excluded from prompt matching
- **Refresh regularly** when new values are added to columns
- Representative values are generated using **author's data permissions**

#### Join Relationships
- Define in Configure → Data → Joins
- Specify: left table, right table, join condition, relationship type
- Supports SQL expressions for complex join conditions
- Auto-generates aliases for same-table or self-joins
- FK/PK relationships from Unity Catalog are **automatically imported**

#### SQL Expressions
Three types:
| Type | Purpose | Example |
|---|---|---|
| **Measures** | KPIs and metrics | `SUM(amount) AS revenue` |
| **Filters** | Common WHERE conditions | `status = 'active' AND created_date >= '2025-01-01'` |
| **Dimensions** | Grouping/analysis attributes | `DATE_TRUNC('month', order_date)` |

- Add synonyms for each expression
- Add instructions for when/how to use each expression

#### Knowledge Mining (Auto-Suggestions)
- Genie analyzes Unity Catalog metadata and auto-suggests join relationships
- When authors thumbs-up responses or download results, Genie learns and suggests new SQL expressions
- Review suggestions via notification in the Data tab of Instructions panel

### 2.4 Writing Effective Instructions

#### Instruction Hierarchy (Priority Order)
1. **SQL Expressions** → for common business terms, KPIs, metrics, filters
2. **Example SQL Queries** → for complex, multi-part, or hard-to-interpret questions
3. **Text Instructions** → **LAST RESORT ONLY** when SQL expressions and examples can't address the need

#### Example SQL Queries Best Practices
- Write the sample question **the way a user would naturally ask it** as the title
- Focus on logic **unique to your organization** (Genie already knows general SQL)
- Use **parameterized queries** for recurring questions with variable inputs → these become **Trusted Assets**
- Can be static or parameterized
- Add **usage guidance** text to explain when the query is particularly relevant
- Review **auto-suggested queries** from workspace query history

#### Text Instructions — Guidelines
- Apply **globally** to the Genie space; for specific scenarios, use example queries instead
- Keep them **concise and well-organized**
- Format as a single comprehensive note or categorize by topic
- Include:
  - Company-specific business information (e.g., "Fiscal year starts in February")
  - Formatting rules (e.g., "Always round decimals to two places")
  - Language preferences (e.g., "Always respond in Spanish")
- Too many instructions **reduce effectiveness** — Genie may struggle to prioritize

#### Clarification Questions
Structure clarification instructions with:
1. **Trigger condition**: "When users ask about X topic..."
2. **Missing details**: "...but don't include Y details..."
3. **Required action**: "...you must ask a clarification question first..."
4. **Example clarification**: "Please specify..."

Add clarification instructions at the **end** of general instructions.

#### Summary Customization
- Add a section: **"Instructions you must follow when providing summaries"**
- Examples: "Always respond in French", "Cite table and column names used", "Use bullet points"
- Only **text instructions** affect summaries — SQL examples and expressions don't

### 2.5 Trusted Assets — Deep Dive

#### What Are They?
Trusted assets are **predefined functions and parameterized example queries** that provide verified, domain-expert-approved answers. When invoked, the response is labeled **"Trusted"**.

#### Types of Trusted Assets
| Type | How It Becomes Trusted |
|---|---|
| **Parameterized example SQL queries** | When the exact text of the parameterized query is used to generate a response |
| **User-defined table functions (UDFs)** | Registered in Unity Catalog, added to Genie space as SQL Functions |

#### Key Distinction
- **Non-parameterized example queries** guide Genie but are NOT marked "Trusted"
- **Parameterized queries** and **SQL functions** → labeled "Trusted" when used

#### When to Use Trusted Assets
- For **well-established recurring questions**
- For **mission-critical questions** where accuracy is paramount
- When **non-technical users** can't interpret SQL to verify accuracy
- NOT a substitute for other instructions — complement them

#### Creating a UDF for Trusted Assets
1. Write and test the SQL query in SQL Editor or notebook
2. Wrap it as a Unity Catalog function with parameters
3. Add detailed `COMMENT` on the function (describes when/how Genie should use it)
4. Add detailed `COMMENT` on parameters with example values
5. Use `DEFAULT NULL` for optional parameters
6. Always check for `NULL` explicitly: `WHERE (isnull(min_date) OR created_date >= min_date)`
7. Add the function to the Genie space via Configure → Instructions → SQL Queries → Add

#### Tips for Writing UDFs
- Include example parameter values in comments: `COMMENT 'List of regions. Values: ["AF","AN","AS","EU","NA","OC","SA", NULL]'`
- Specify formatting: `COMMENT 'minimum date (included) in yyyy-mm-dd format'`
- Use `DEFAULT NULL` for optional parameters
- Use `DEFAULT ARRAY()` for optional array parameters
- Databricks recommends a **dedicated Unity Catalog schema** for all Genie UDFs

#### Required Permissions for Trusted Assets
- **CAN EDIT** on Genie space to add/remove
- Users need `CAN USE` on catalog/schema + `EXECUTE` on the function

### 2.6 Benchmarks — Testing & Validation

#### Overview
- Create up to **500 benchmark questions** per space
- Each runs as a **new conversation** (no context carryover)
- Compare Genie's generated SQL and results against expected ("ground truth") SQL
- Track accuracy over time as you refine the space

#### Adding Benchmark Questions
1. Navigate to Benchmarks tab
2. Click Add benchmark
3. Enter a question the way a user would ask it
4. (Recommended) Provide a SQL query that returns the correct answer
5. (Optional) Click "Generate SQL" to have Genie write the ground truth
6. Run and review

#### Scoring
| Scenario | Rating |
|---|---|
| SQL exactly matches provided SQL Answer | ✅ Good |
| Result set exactly matches (data identical) | ✅ Good |
| Same data but different sort order | ✅ Good |
| Numeric values round to same 4 significant digits | ✅ Good |
| Empty result set or error returned | ❌ Bad |
| Extra columns in result set | ❌ Bad |
| Single-cell result differs | ❌ Bad |
| No SQL answer provided | ⚠️ Manual review needed |

#### Best Practices
- Test **2–4 alternate phrasings** of the same question
- Review results within **1 week** (result data expires after 7 days; SQL statements persist)
- Use "Update ground truth" to save better responses
- Run benchmarks after any instruction or knowledge store changes

### 2.7 Common Pitfalls & How to Avoid Them

| Pitfall | Solution |
|---|---|
| **Misunderstood business jargon** | Map jargon explicitly in instructions (e.g., "year = fiscal year starting Feb") |
| **Incorrect table/column usage** | Add clear descriptions; remove overlapping tables/columns; add example queries |
| **Filtering errors** (e.g., "California" vs "CA") | Enable entity matching on relevant columns; refresh values when data changes |
| **Incorrect joins** | Define FK/PK in Unity Catalog; define join relationships in knowledge store; provide example join queries |
| **Metric calculation errors** | Define metrics as SQL expressions; provide example SQL for roll-ups; explain pre-aggregated tables in comments |
| **Incorrect timezone calculations** | Add explicit timezone instructions with `convert_timezone()` function |
| **Ignoring instructions** | Provide example queries (more effective than text); hide irrelevant columns; simplify data model |
| **Performance issues / timeouts** | Check query history for slow queries; use trusted assets/views for complex logic; reduce example SQL length |
| **Token limit warning** | Remove unnecessary columns; streamline descriptions; prune redundant example SQL |
| **Non-deterministic responses** | Add more parameterized example queries and SQL expressions for consistency |
| **Rate limiting (429 errors)** | Monitor with audit log query; contact Databricks to increase limits |
| **Column comments not syncing (foreign tables)** | Edit metadata in Genie space UI or create materialized views |

### 2.8 Inspect Mode (Beta)

- Available as a Preview feature (workspace admins control access)
- Uses **advanced reasoning** to review and improve generated SQL
- Process: Reviews SQL → authors smaller verification SQL → identifies gaps → generates improved query → returns best result
- Use for **complex queries** involving filters, date ranges, or multiple tables

### 2.9 Additional Features

#### File Uploads (Public Preview)
- Users can blend local **CSV and Excel files** with Unity Catalog data
- Must be enabled by Databricks account team
- Controlled per Genie space in Settings

#### Cloning a Genie Space
- Creates a copy with all setup context (tables, settings, instructions, example SQL, SQL functions)
- **Does NOT copy** existing chat threads or monitoring data
- Useful for testing changes in isolation

#### Companion Genie Spaces for Dashboards (Public Preview)
- When you create an AI/BI dashboard, a companion Genie space is automatically created
- Allows business users to do self-serve analytics on the dashboard data

#### Genie API
- Programmatically import/export Genie spaces
- Use Genie conversation API for integration
- Free tier: 5 questions/minute/workspace (best effort)

---

## PART 3: GOVERNANCE (RACI FRAMEWORK)

### 3.1 Recommended RACI Matrix

| Activity | Responsible | Accountable | Consulted | Informed |
|---|---|---|---|---|
| **Enable Partner-powered AI (Account)** | Account Admin | IT/Platform Lead | Security, Compliance | All stakeholders |
| **Provision SQL Warehouses** | Platform/Infra Team | Platform Lead | Data Engineering, Finance | Space Creators |
| **Configure workspace security settings** | Workspace Admin | IT/Platform Lead | Security Team | All workspace users |
| **User provisioning (SCIM/SSO)** | IAM/IT Team | IT Lead | HR, Security | Workspace Admins |
| **Grant Unity Catalog privileges** | Data Governance / Data Owner | Data Steward | Data Engineering | Space Creators |
| **Create Genie space** | Data Analyst / Domain Expert | Business Unit Lead | Data Engineering | End Users |
| **Configure knowledge store** | Data Analyst / Domain Expert | Space Owner | Subject Matter Experts | End Users |
| **Write/maintain instructions** | Data Analyst / Domain Expert | Space Owner | Business Users (feedback) | Platform Team |
| **Add/manage trusted assets (UDFs)** | Data Engineer + Domain Expert | Space Owner | Data Governance | End Users |
| **Test & benchmark the space** | Space Creator / QA | Space Owner | Business User Testers | Stakeholders |
| **Certify space for production use** | Space Owner | Business Unit Lead | Data Governance, Compliance | All Users |
| **Monitor space (feedback, reviews)** | Space Owner / Editor | Business Unit Lead | Platform Team | Stakeholders |
| **Monitor audit logs & usage** | Platform/Admin Team | Platform Lead | Data Governance | Finance, Security |
| **Cost monitoring & billing** | Platform Team / FinOps | Finance Lead | Business Unit Leads | Account Admin |
| **Review & update instructions** | Space Owner / Editor | Business Unit Lead | Business Users | End Users |
| **Approve data access** | Data Owner / Steward | Data Governance Lead | Security, Compliance | Space Creators |
| **Decommission / archive spaces** | Space Owner | Business Unit Lead | Platform Team | End Users |

### 3.2 Who Should Own Genie Spaces?

**Recommended: The Business Domain / Data Analyst Team**

Based on Databricks' guidance:
- An effective space creator needs to understand **both the data AND the business insights**
- **Data analysts proficient in SQL** are the ideal curators
- The space should be owned by someone who:
  - Understands the target audience's questions
  - Can interpret data correctly in business context
  - Can write and validate SQL
  - Has ongoing relationship with end users to iterate

**Ownership Model:**
```
Business Unit Lead (Accountable)
  └── Data Analyst / Domain Expert (Responsible - Space Owner)
       ├── CAN MANAGE permission on the space
       ├── Maintains instructions, examples, trusted assets
       ├── Reviews feedback and monitoring data
       └── Runs benchmarks and validates accuracy
```

### 3.3 Who Approves Data Access?

| Approval Type | Approver | Mechanism |
|---|---|---|
| **Unity Catalog data access (SELECT)** | Data Owner / Data Steward | Unity Catalog GRANT statements |
| **Warehouse access (CAN USE)** | Workspace Admin / Platform Team | Warehouse ACLs |
| **Genie space sharing** | Space Owner (CAN MANAGE) | Share dialog in Genie UI |
| **Entitlements (Databricks SQL / Consumer)** | Workspace Admin | Entitlements management |
| **Trusted asset function access (EXECUTE)** | Data Governance / Function Owner | Unity Catalog GRANT on function |

**Important:** Data access is governed by Unity Catalog at the user level — even if a user has Genie space access, they only see data they have `SELECT` permission on. Row filters and column masks are enforced.

### 3.4 Who Maintains Instructions & Keeps Them Current?

**Primary: Space Owner / Editor (Data Analyst)**

Maintenance triggers:
1. **New user questions** surfaced in the Monitoring tab that Genie can't answer
2. **Feedback** (downvotes, "Fix it", review requests) from users
3. **Data schema changes** (new columns, renamed tables, new data values)
4. **Business logic changes** (new KPIs, changed fiscal year definitions)
5. **Benchmark accuracy drops** after space or data changes

Maintenance activities:
- Review the Monitoring tab weekly for unanswered or incorrect responses
- Review user feedback (upvotes/downvotes) in audit logs
- Update SQL expressions when business definitions change
- Refresh entity matching when new categorical values appear
- Add new example SQL queries for recurring question patterns
- Run benchmarks after every change to validate accuracy
- Update trusted assets (UDFs) when underlying business logic changes

### 3.5 Recommended Review Cadence

| Review Activity | Frequency | Owner | Participants |
|---|---|---|---|
| **Review Monitoring tab** (feedback, flagged questions) | **Weekly** | Space Owner | Editors |
| **Run benchmark evaluations** | **Weekly** (first month) → **Bi-weekly** (ongoing) | Space Owner | QA / Testers |
| **Audit log review** (usage trends, errors, adoption) | **Monthly** | Platform Admin | Space Owners, Finance |
| **Space accuracy review & instruction tuning** | **Monthly** | Space Owner | Domain Experts, Business Users |
| **Data freshness check** (entity matching refresh, schema changes) | **Monthly** | Space Owner / Data Engineer | Data Governance |
| **Cost & capacity review** | **Quarterly** | Platform/FinOps | Finance, Business Unit Leads |
| **Full governance review** (access, compliance, data sensitivity) | **Quarterly** | Data Governance Lead | Security, Compliance, Space Owners |
| **Space relevance & retirement review** | **Semi-annually** | Business Unit Lead | Space Owners, Platform Team |

### 3.6 Change Management Process

#### For Instruction/Content Changes (Low Risk)
```
1. Space Owner identifies need (from monitoring, feedback, or benchmarks)
2. Clone the space for testing changes
3. Make changes in the cloned space
4. Run benchmarks to validate accuracy
5. If accuracy improves → apply changes to production space
6. Document changes in a change log
7. Notify end users of significant changes
```

#### For Data Changes (Medium Risk)
```
1. Data Engineer notifies Space Owner of schema/data changes
2. Space Owner assesses impact on Genie space
3. Update knowledge store metadata (descriptions, joins, expressions)
4. Refresh prompt matching / entity matching values
5. Run full benchmark suite
6. Review and address any accuracy regressions
7. Update trusted assets (UDFs) if affected
```

#### For Access/Security Changes (High Risk)
```
1. Request submitted through standard access management process
2. Data Owner / Steward approves data access
3. Workspace Admin grants entitlements
4. Space Owner adds users/groups to Genie space
5. Audit trail captured in system.access.audit
6. Periodic access review (quarterly)
```

#### For New Space Creation (Medium Risk)
```
1. Business case and scope defined by Business Unit Lead
2. Data access approved by Data Governance
3. Warehouse provisioned / assigned by Platform Team
4. Space created by Data Analyst / Domain Expert
5. Knowledge store built and instructions added
6. Internal testing by creator (be your own first user)
7. User acceptance testing with 2-3 business users
8. Benchmark suite created and baseline accuracy established
9. Production sharing after accuracy threshold met (recommend ≥80%)
10. Ongoing monitoring and iteration
```

---

## APPENDIX A: Permission Quick Reference

### Required Permissions Matrix

| Role | Entitlement | UC Data Access | Warehouse | Space ACL |
|---|---|---|---|---|
| **Space Creator** | Databricks SQL | SELECT on tables | CAN USE (Pro/Serverless) | CAN MANAGE (auto) |
| **Space Editor** | Databricks SQL | SELECT on tables | — (uses embedded creds) | CAN EDIT |
| **Business User** | Consumer access OR Databricks SQL | SELECT on all space tables | — (uses embedded creds) | CAN VIEW / CAN RUN |
| **Workspace Admin** | Admin role | Varies | Admin | N/A (manages settings) |
| **Account Admin** | Account Admin role | N/A | N/A | N/A (enables features) |

### Genie Space ACL Details
| Permission | View | Run Queries | Edit Instructions | Manage/Share/Delete |
|---|---|---|---|---|
| CAN VIEW | ✅ | ❌ | ❌ | ❌ |
| CAN RUN | ✅ | ✅ | ❌ | ❌ |
| CAN EDIT | ✅ | ✅ | ✅ | ❌ |
| CAN MANAGE | ✅ | ✅ | ✅ | ✅ |

---

## APPENDIX B: Audit Log Reference for Genie

| `action_name` | Description |
|---|---|
| `genieStartConversationMessage` | New conversation started |
| `genieCreateConversationMessage` | New message sent in conversation |
| `updateConversationMessageFeedback` | User submitted feedback (upvote/downvote) |
| `createConversationMessageComment` | User submitted a review request with comment |

**System table:** `system.access.audit`  
**Service name filter:** `service_name = 'aibiGenie'`

---

## APPENDIX C: Key Documentation Links

| Topic | URL |
|---|---|
| Genie Overview (Azure) | https://learn.microsoft.com/en-us/azure/databricks/genie/ |
| Set Up & Manage a Genie Space | https://docs.databricks.com/en/genie/set-up.html |
| Best Practices for Genie Spaces | https://docs.databricks.com/en/genie/best-practices.html |
| Knowledge Store | https://docs.databricks.com/en/genie/knowledge-store.html |
| Trusted Assets | https://docs.databricks.com/en/genie/trusted-assets.html |
| Benchmarks | https://docs.databricks.com/en/genie/benchmarks.html |
| Troubleshooting | https://docs.databricks.com/en/genie/troubleshooting.html |
| AI/BI Admin Guide | https://docs.databricks.com/en/ai-bi/admin/index.html |
| Monitor Genie with Audit Logs | https://docs.databricks.com/en/ai-bi/admin/audit.html |
| Authentication & Access Control | https://docs.databricks.com/en/security/auth/index.html |
| Administration Overview | https://docs.databricks.com/en/admin/index.html |
| Genie API Reference | https://docs.databricks.com/api/workspace/genie |
