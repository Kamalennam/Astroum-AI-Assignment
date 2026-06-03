# Demo checklist, edge cases, and interview guide

## Known issues (honest list)

| # | Issue | Severity | Status / mitigation |
|---|--------|----------|---------------------|
| 1 | **GAP 5**: demo loads all org nodes into memory, then filters in Python | Medium | Documented in `architecture.md`; production → SQL `WHERE` + RLS |
| 2 | **RLS** policies allow `SELECT` for all rows (demo API) | Medium | `policies.sql` enables publishable key; not MNPI-safe at DB layer |
| 3 | **Production scale** (842→28) vs seed (50→~16) | Low | FAQ allows 50-node demo; narrate the *pattern* |
| 4 | Permission model uses `level_number <= ceiling` + title keywords, not spec’s `{level: can_read}` map | Low | Explain org-driven `permission_rules` in `organizations.config` |
| 5 | **Re-seed Supabase** after `seed.sql` changes (Vikram profile, `bfs` config) | Ops | Re-run `seed.sql` or `seed_database.py` before live demo |
| 6 | Git noise (`.next`, `__pycache__`) | Low | Keep out of submission zip / PR |

**Fixed in codebase:** HOD downward subtree (Vikram sees more than Priya); Vikram MNPI-only (sees N-O11, not N-O12); derivability strict `< 0.7`; `.env.example` placeholders.

---

## Edge cases — behavior and tests

| Edge case | Expected behavior | Where |
|-----------|-------------------|--------|
| Multi-parent DAG node | Visited once; reachable from either branch | `bfs_traversal.py`, `test_bfs_supports_multi_parent_dag` |
| Accidental cycle in hierarchy | BFS terminates; no infinite loop | `test_bfs_cycle_safe` |
| HOD entry above ward | Upward + **downward subtree** for same dept | `bfs.collect_descendants_roles: ["HOD"]` |
| Zone 2 global nodes | Injected after BFS; still pass 5 checks | `zone2_injector.py`, UI toggle |
| MNPI without clearance | Silent drop (check 2) | Priya: no N-O11/N-O12 |
| MNPI with clearance | Visible if BFS+checks pass | Vikram: N-O11 yes; Auditor: N-C04 |
| CONFIDENTIAL without clearance | Silent drop | Vikram: N-O12 no |
| SUPERSEDED / EXPIRED | Dropped check 4 | N-M08 never in Priya set |
| LEGAL_HOLD | Kept; `immutable: true` | Suresh demo |
| Derivability ≥ 0.7 | Excluded check 5 | N-D01, N-D04 not for Priya |
| Unknown `user_id` | 404, no partial leak | `ValueError` → HTTP 404 |
| New user / department | Entry resolver + pipeline; no code change | `POST /users`, surprise test |
| Pharmacy / admin dept | `org_wide_departments` → hospital-wide entry | Ravi → `HL-06-PHARM` |
| `include_zone2: false` | Globals missing from set | Scenario 4 demo |
| Candidate limit | Top-N by importance after filters | `organizations.config` |
| Same graph, different users | Different funnel counts | Compare view |

---

## Questions to ask the interviewer

Shows depth and product thinking — pick 2–3 that fit the conversation.

1. **Production GAP 5:** “For MNPI, do you enforce row filters in Postgres/RLS only, or also in the API layer?”
2. **Ceiling semantics:** “Is `ceiling_level` the deepest level a user *works at*, or the highest authority they *can read*? That drives BFS entry vs check 3.”
3. **HOD scope:** “Should an HOD’s candidate set include all ward-level nodes under their department without walking down from each ward entry?”
4. **Derivability:** “Is `derivability_score` maintained by a batch job at ingest, and who owns threshold per org?”
5. **Surprise users:** “In production, are users only from IdP sync, or can admins create profiles like our `POST /users`?”
6. **Downstream:** “What does the Composition Agent expect in `compression_hint` — is the contract frozen?”
7. **Scale:** “At 15k nodes, is hierarchy still one org table, or sharded per hospital in the chain?”

---

## Questions they will ask you — how to answer

### “Why zero LLM in this pipeline?”

**Answer:** Permission and compliance must be **binary and auditable**. An LLM guessing “probably allowed” is a security failure. This layer (L2 Rules Engine) only does pass/fail sieves; the LLM belongs in L3/L4 after the candidate set is fixed.

### “Why are the five checks sequential, not parallel?”

**Answer:** Each check takes the **output of the previous** as input. A node failed for MNPI must never reach the permission check in an audit story. Parallel checks would break ordering and could imply we “considered” restricted nodes.

### “What happens at 15,000 nodes?”

**Answer:** Cost scales with the user’s **reachable subgraph**, not total graph size. BFS touches one ancestor chain plus (for HOD) a department subtree. In production, checks 1–4 become **indexed SQL predicates**; derivability is **precomputed** at ingest. Priya might still touch ~300 nodes whether the hospital has 842 or 15,000.

### “Show a node Priya can’t see but Vikram can — why?”

**Answer:** Example: **N-O11** (Ortho budget, MNPI). Priya: no MNPI clearance → compliance drop. Vikram: HOD with MNPI clearance, higher authority, department subtree → included. **N-O12** has CONFIDENTIAL too — Vikram has MNPI only, so still excluded.

### “What if someone bypasses the API and queries Supabase directly?”

**Answer:** The app must not be the only control. Production uses **RLS** with policies tied to `auth.uid()` and clearance claims. Our demo uses permissive `SELECT` policies for the publishable key; I’d tighten to `compliance_tags <@ user_clearance` and org_id match.

### “Why Zone 2 injection?”

**Answer:** Drug-safety rules (e.g. Warfarin + NSAIDs) apply **hospital-wide** but aren’t on every department’s upward path. Zone 2 adds globals **after** BFS, **before** checks, so they’re still filtered like everything else. Demo: toggle off → globals disappear.

### “What is silent exclusion?”

**Answer:** Unauthorized nodes are **absent** from the response — no 403, no “12 nodes hidden.” Otherwise an attacker learns restricted content exists.

### “How do you handle multi-parent nodes?”

**Answer:** BFS uses a **visited set**. “Post-TKR” with parents in Ortho and Surgery is enqueued once; distance is the shortest path from entry.

### “How is derivability computed without an LLM?”

**Answer:** **Precomputed score** on each node at seed/ingest (heuristic or batch embedding job). Runtime only compares `derivability_score < threshold` (0.7). Org-specific text (“Supra uses Paracetamol 650mg QDS post-TKR”) stays; textbook facts (score 0.92+) drop.

### “Priya vs Vikram — same code?”

**Answer:** Yes. Only **user profile** changes: entry point, ceiling, clearance, role (HOD gets subtree). Re-run pipeline; funnel and candidate set change.

### “Walk through the pipeline in 60 seconds.”

**Answer:** Load user → compile permissions once → resolve department entry → BFS up (+ HOD down) → collect nodes for reachable hierarchy → inject Zone 2 → checks: org → compliance → permission → temporal → derivability → assemble JSON with distance and compression hints. **No LLM.**

---

## Demo script (20 min)

| Min | Do |
|-----|-----|
| 2 | Architecture diagram: DAG → BFS → Zone 2 → 5 checks → candidate set |
| 5 | Priya: funnel numbers, candidate types, zero Cardio in set |
| 4 | Vikram: final count **higher** than Priya; mention N-O11 |
| 3 | Silent exclusion: “complete” response, no errors |
| 3 | Zone 2 off/on |
| 3 | Add surprise user or pick Ravi/Sunita from dropdown |
| 5 | Their questions + scalability |

---

## One-page mental model

```
User profile (DB only, no hardcoding)
  → PermissionContext (once per run)
  → Entry hierarchy id
  → BFS (up + optional HOD down, visited set)
  → Knowledge nodes for those hierarchy ids
  → + Zone 2 globals
  → Check1 org → Check2 tags → Check3 level/title → Check4 time → Check5 derivability
  → Sort, limit, annotate → JSON candidate set
```

**You succeed when:** switching users changes counts live, Priya has no cross-dept leakage, Zone 2 toggle changes globals, and you can defend GAP 5 / RLS tradeoffs honestly.
