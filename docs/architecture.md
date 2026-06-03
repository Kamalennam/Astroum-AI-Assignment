# Astroum — System Architecture & Design

## 1. Problem statement

Enterprise knowledge graphs contain hundreds of nodes (policies, decisions, constraints). Showing **everything** to an AI is a security failure; manual tagging does not scale.

**Goal:** For user *Priya* (Ortho ward nurse), return only the ~15–28 nodes she may use — deterministically, in **&lt;500ms**, with **no LLM** in the Rules Engine (L2).

Output is a **candidate set** (annotated JSON), not the final AI prompt. A downstream Composition Agent (out of scope) compresses and assembles context.

---

## 2. High-level architecture

```mermaid
flowchart TB
    subgraph Client
        UI[Next.js Demo UI]
    end

    subgraph API["FastAPI (L2 Rules Engine)"]
        PC[Permission Compiler]
        EP[Entry Point Resolver]
        BFS[BFS Traversal]
        KC[Knowledge Collector]
        Z2[Zone 2 Injector]
        FC[Five-Check Filter]
        CA[Candidate Assembler]
    end

    subgraph Data
        DB[(Supabase PostgreSQL)]
    end

    UI -->|POST /pipeline/run| API
    API --> DB
    PC --> EP --> BFS --> KC --> Z2 --> FC --> CA
    CA -->|PipelineResponse| UI
```

### Layers

| Layer | Responsibility | LLM? |
|-------|----------------|------|
| **L1 Data** | Organizations, hierarchy DAG, knowledge nodes, users, edges | No |
| **L2 Rules Engine** | BFS + Zone 2 + 5 checks → candidate set | **No** |
| **L3 Composition** | Token budget, compression (not built here) | Yes (later) |
| **L4 Generation** | Chat / answers | Yes (later) |

---

## 3. Data model

### Core tables

- **`organizations`** — tenant (`supra`), JSON `config` (derivability threshold, permission_rules, candidate_limit)
- **`hierarchy_levels`** — DAG vertices: `level_number` 1–15, `parent_ids[]` (multi-parent allowed), `zone` 1=addressed, 2=global hierarchy
- **`knowledge_nodes`** — content attached to a hierarchy level; `zone` 2 = global clinical safety; `compliance_tags`, `derivability_score`, `status`, `valid_until`
- **`users`** — `role`, `department`, `ceiling_level`, `compliance_clearance[]`
- **`edges`** — typed links between nodes (SUPPORTS, SUPERSEDES, etc.)

### Level numbering convention

- **Smaller `level_number` = higher organizational authority** (L1 = hospital root).
- **`ceiling_level`** = deepest (numerically largest) hierarchy level the user may read.
- Permission check: `level_number <= user.ceiling_level` (user sees hospital → … → their ward, not levels above their rank like L4 HOD-only decisions on restricted nodes).

---

## 4. Pipeline workflow (step by step)

```mermaid
sequenceDiagram
    participant U as User session
    participant P as PipelineService
    participant DB as Database

    U->>P: user_id, include_zone2
    P->>DB: load user, org config
    P->>P: PermissionCompiler.compile (once)
    P->>P: EntryPointResolver → hierarchy id
    P->>P: BFS.up(parent_ids) → reachable hierarchy + distances
    P->>DB: knowledge nodes for reachable levels (scoped)
    alt include_zone2
        P->>DB: merge zone=2 global nodes
    end
    P->>P: Check1 Isolation (org_id)
    P->>P: Check2 Compliance (tags ⊆ clearance)
    P->>P: Check3 Permission (level + title rules)
    P->>P: Check4 Temporal (status, valid_until)
    P->>P: Check5 Derivability (score ≤ threshold)
    P->>P: Assemble + sort by importance + limit
    P-->>U: funnel counts + candidate_set JSON
```

### Step details

| Step | Module | Input → Output |
|------|--------|----------------|
| 1 | `PermissionCompiler` | User + org config → `PermissionContext` (clearance, role rules, ceiling) |
| 2 | `EntryPointResolver` | `department` + `ceiling_level` → hierarchy id (e.g. `HL-10-ORTHO-W`) |
| 3 | `BFSTraversal` | Entry id → `{hierarchy_id: distance}` walking **up** `parent_ids`; **visited set** for multi-parent / cycles; **HOD** roles also walk **down** the department subtree (`organizations.config.bfs.collect_descendants_roles`) |
| 4 | `KnowledgeCollector` | Reachable hierarchy ids → knowledge rows (ADMIN: all org nodes) |
| 5 | `Zone2Injector` | Adds `zone=2` nodes not already in set (optional via `include_zone2`) |
| 6 | `FiveCheckFilter` | Sequential filters; each check uses previous output only |
| 7 | `CandidateAssembler` | Top-N by importance, `compression_hint`, edges |

### Five checks (order is mandatory)

| # | Name | Rule |
|---|------|------|
| 1 | Isolation | `org_id` matches user |
| 2 | Compliance | Node `compliance_tags` ⊆ user clearance (else silent drop) |
| 3 | Permission | `level_number <= ceiling`; optional `deny_title_keywords` from org config |
| 4 | Temporal | Exclude `SUPERSEDED` / `EXPIRED`; respect `valid_until`; keep `LEGAL_HOLD` as immutable |
| 5 | Derivability | Exclude if `derivability_score > threshold` (default 0.7) |

**Why sequential?** Check 3 must not run on nodes already failed by compliance (security ordering). Parallel checks would break dependency and audit story.

### Zone 2

Global hospital safety nodes (`zone=2`) are **not** reachable by department BFS alone. They are **injected** after BFS, then **still filtered** by all five checks. Demo: turn off injection → Warfarin–NSAID rule missing from Priya’s set.

### Silent exclusion

Unauthorized nodes are **omitted** from the response — no 403, no “12 nodes hidden.” Attackers must not learn that restricted content exists.

---

## 5. Security & GAP 5

**GAP 5:** Restricted data must not be fetched before permission checks.

| Approach | This project |
|----------|----------------|
| **Production ideal** | SQL `WHERE` + RLS so MNPI rows never leave DB for unauthorized roles |
| **Demo** | Fetch scoped to BFS hierarchy ids (non-ADMIN); filters in Python |
| **ADMIN** | Loads all org nodes (acceptable for Suresh demo) |

`supabase/policies.sql` documents RLS direction for production.

---

## 6. Scalability (15,000 nodes)

- BFS touches only the user’s **ancestor chain** (~tens of hierarchy levels), not the full graph.
- Knowledge fetch is bounded by **reachable hierarchy ids**, not 15k rows.
- Checks 1–4 map to indexed SQL predicates in production.
- `derivability_score` is **precomputed** at seed time (batch job in production), not LLM at query time.
- Pipeline time scales with **reachable subgraph**, not total hospital chain size.

---

## 7. Frontend demo

- User dropdown (7 seeded profiles)
- Zone 2 checkbox → `include_zone2` on API
- Filter funnel bar chart (50 → … → final)
- DAG list with reachable / entry highlighting
- Candidate table by type with metadata
- Compare Priya / Vikram / Suresh

---

## 8. Dynamic data (database-driven runtime)

- **Runtime:** `create_queries()` always returns `DatabaseQueries` (Supabase). There is **no** in-memory `seed.sql` fallback in the API.
- **Users:** Loaded via `GET /users`; added via `POST /users` or Supabase SQL. `role`, `ceiling_level`, `compliance_clearance` drive filtering.
- **Rules:** `backend/pipeline/role_policy.py` maps `users.role` → level filter / HOD subtree / ADMIN unrestricted. Optional **overrides** only if present in `organizations.config` in the DB (editable via Supabase without redeploy).
- **Entry point:** Resolved from `hierarchy_levels` + `users.department`; org-wide users are detected when their department has no row on the graph.
- **`seed.sql`:** Bootstrap INSERTs only (empty DB → demo data). Not read when you click Run pipeline.
- **Tests only:** `in_memory_db.py` parses `seed.sql` for offline pytest (not used by uvicorn).

## 9. How to add & test a new user

### A. Database (recommended)

```sql
-- 1. Hierarchy entry if new department
INSERT INTO hierarchy_levels (id, org_id, level_number, level_name, department, parent_ids, zone)
VALUES ('HL-06-PHARM', 'supra', 6, 'Hospital Pharmacy', 'pharmacy', '{"HL-03-CLIN"}', 1);

-- 2. User profile
INSERT INTO users (id, org_id, name, role, department, ceiling_level, write_ceiling, compliance_clearance)
VALUES ('U-AUDIT', 'supra', 'External Auditor', 'AUDITOR', 'admin', 3, NULL, '{"MNPI","CONFIDENTIAL"}');
```

### B. API test

```powershell
curl -X POST http://localhost:8000/pipeline/run `
  -H "Content-Type: application/json" `
  -d '{"user_id":"U-AUDIT","include_zone2":true}'
```

### C. UI

Select user in dropdown → **Run pipeline**. No backend code change if profile + hierarchy exist.

### D. Automated test pattern

See `backend/tests/test_pipeline.py` → `TestDynamicUsers` (`seed_db.add_user(...)`).

---

## 10. Scenario-based questions (demo / interview)

| Scenario | What they ask | How to answer / demo |
|----------|---------------|----------------------|
| **1. Core pipeline** | Walk through Priya’s funnel | Run Priya; narrate 50→BFS→+Zone2→checks→final; show Warfarin global + Paracetamol TKR decision |
| **2. Different user** | Same graph, different count? | Compare view: Priya &lt; Vikram &lt; Suresh; same code, only profile changed |
| **3. Silent exclusion** | Prove no Cardio leakage | Priya set: zero `cardiology` department nodes; no error message |
| **4. Zone 2** | Why injection? | Toggle off → global constraints gone; toggle on → reappear |
| **Surprise user** | Pharmacist / Auditor | Add SQL user; run once without deploy |
| **Priya vs Vikram node** | One node Vikram sees, Priya doesn’t | e.g. MNPI ortho budget N-O11 — compliance + ceiling/title rules |
| **Superseded protocol** | Sepsis v2 | N-M08 `SUPERSEDED` — absent after temporal check |
| **Derivability** | Why exclude “What is TKR”? | N-D01 score 0.92 &gt; 0.7 — generic textbook fact |
| **Multi-parent** | Post-TKR protocol | `HL-08-POST-TKR` has Ortho + Surgery parents; BFS visits once |
| **Bypass API** | Query DB directly? | RLS / service role policies; app must not be only control |
| **15k nodes** | What changes? | Reachable subgraph + indexes; not load-all |

---

## 11. Conceptual questions

| Question | Short answer |
|----------|----------------|
| Why **zero LLM** in L2? | Permission must be binary and auditable; LLM “guessing” access is a security failure. |
| Why **deterministic** derivability? | Pre-scored at ingest; threshold compare at query time. |
| Why **sequential** checks? | Output of check N is input to N+1; compliance before permission. |
| Candidate set vs prompt? | Rules Engine ends at filtered annotated list; Composition Agent builds prompt. |
| What is **Zone 2**? | Hospital-wide nodes outside department BFS path but still policy-relevant. |
| What is **silent exclusion**? | Denied content is invisible, not “access denied.” |
| **DAG vs tree**? | Multi-parent nodes; visited set prevents double count / cycles. |
| **Ceiling level**? | Max `level_number` user may read (ward nurse L10 ≠ HOD L4). |
| **MNPI**? | Compliance tag; visible only if `compliance_clearance` contains tag. |
| **compression_hint**? | FULL (near entry), COMPRESSED (distance 2), CONSTRAINT_ONLY (far/global). |

---

## 12. Module map

```
backend/pipeline/
  permission_compiler.py   # Session permission context
  entry_point_resolver.py  # department → hierarchy id
  bfs_traversal.py         # Upward DAG walk
  knowledge_collector.py   # Scoped node fetch
  zone2_injector.py        # Global nodes
  five_check_filter.py     # Checks 1–5
  candidate_assembler.py   # Sort, limit, hints, edges
backend/services/pipeline_service.py  # Orchestration
```

---

## 13. Performance (`OrgPipelineCache`)

Each `POST /pipeline/run` performs **one bulk load** per org:

| Query | Data |
|-------|------|
| `get_organization` | org config |
| `get_hierarchy_levels` | full DAG (~22 rows) |
| `get_knowledge_nodes_by_org` | all nodes (50 in demo) |
| `get_all_edges` | edge list |

BFS, Zone 2, five checks, and assembly use **in-memory dict lookups** — no per-node Supabase round trips.

**Before:** BFS called `get_hierarchy_level()` per visited node → ~300–1000 ms+ over HTTP.  
**After:** `bfs_ms` typically &lt; 1 ms in tests; total dominated by 4 network round trips (~100–400 ms on good networks).

Production at 15k nodes: still one hierarchy fetch + scoped node fetch (or indexed SQL); BFS stays O(depth), not O(total nodes).

Timing field `cache_load_ms` in the API shows bulk-load cost separately from `bfs_ms`.

## 14. Known tradeoffs (honest)

- HOD subtree collection is config-driven; other roles (e.g. VIEWER) still use upward-only BFS from their ward entry.
- Non-ADMIN filtering in Python is acceptable for assessment; production should push checks to SQL/RLS.
- `deny_title_keywords` in org config supplements permission for sensitive titles (budget, salary).

---

*Astroum — BRAHMO Assessment 1 — BFS + 5-Check Filter Pipeline*
