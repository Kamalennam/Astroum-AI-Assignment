# Demo day script — Astroum / BRAHMO Rules Engine

**Duration:** 20–25 minutes  
**Before you join:** Backend on `:8000`, frontend on `:3000`, Supabase seeded (`/health` = ok), browser on home page.

---

## 0. Pre-flight (do this 5 minutes before the call)

- [ ] `GET http://localhost:8000/health` → `"status": "ok"`, 50 knowledge nodes
- [ ] User dropdown shows Priya, Vikram, Suresh (+ your test users if kept)
- [ ] Run Priya once so funnel loads (cache warm)
- [ ] Close unrelated tabs; zoom 100%

**Opening line:**  
“I built a deterministic Rules Engine — BFS on a hospital DAG, Zone 2 injection, five sequential checks, zero LLM — that turns 50 knowledge nodes into a permission-aware candidate set per user.”

---

## 1. Architecture (2 minutes)

*Optional: show `docs/architecture.md` diagram or draw on screen.*

**Say:**

> “Data lives in Supabase: users, hierarchy DAG, knowledge nodes. When someone runs the pipeline, we never call an LLM.
>
> Flow: load user from DB → compile permissions once → resolve **entry point** from `department` + `ceiling_level` → **BFS** up the DAG (HOD also walks **down** their subtree) → collect nodes on those levels → **inject Zone 2** globals → run **five checks in order**: isolation, compliance, permission, temporal, derivability → return annotated JSON for a downstream Composition Agent we did not build.
>
> Unauthorized content is **silently excluded** — no 403, no ‘nodes hidden’ message.”

**If asked ‘why sequential checks?’:**  
> “Each check only sees the previous output. MNPI failures must not reach permission logic — that’s audit and security ordering.”

---

## 2. Scenario 1 — Nurse Priya, full pipeline (5 minutes)

**Do:** Select **Nurse Priya** (VIEWER, L10, ortho). Zone 2 **on**. Click **Run pipeline**.

**Point at UI:**

| UI area | Say |
|---------|-----|
| Entry point | “Priya enters at **Ortho Ward** — her leaf in the DAG.” |
| Filter funnel | “Fifty nodes in the hospital → about **fifteen after BFS** on her branch → **~twenty-five after Zone 2** adds hospital-wide safety rules → checks tighten → **~sixteen final** after derivability and the candidate cap.” |
| DAG panel | “Green = levels she can **reach** walking up from the ward. Grey circles = other departments she never touches.” |
| Candidate set | “Mix of **CONSTRAINT**, **DECISION**, **ANTI_PATTERN**, **FACT** — each has importance, distance, compression hint.” |

**Call out one global node:**  
> “**Warfarin–NSAID** is Zone 2 — she never walked there in BFS, but injection plus filters kept it in. That’s why Zone 2 exists.”

**Call out one excluded idea (don’t show error):**  
> “No Cardiology trial nodes, no superseded Sepsis v2, no textbook ‘What is TKR’ — derivability and temporal checks. The response looks complete; she can’t tell anything was withheld.”

**Timing:**  
> “Most time is one Supabase bulk load (~300–400 ms); BFS and checks are in-memory, sub-millisecond.”

---

## 3. Scenario 2 — Dr. Vikram, same graph, different user (4 minutes)

**Do:** Select **Dr. Vikram** (HOD, L4, ortho). Run pipeline. Then click **Compare** (or run Vikram after Priya if Compare uses role variety).

**Say:**

> “Same code, same fifty nodes — only the **user row** changed: HOD, lower ceiling, MNPI clearance in the database.
>
> Entry is **Ortho Department**, not the ward — plus HOD subtree walk, so he sees **more** hierarchy than Priya.
>
> He can see **MNPI budget** nodes Priya cannot — compliance clearance, not hardcoded role names.
>
> Final count is **higher than Priya’s** — that’s the money moment: the graph didn’t change, the profile did.”

**If counts are close:**  
> “Vikram’s set is a **superset in authority**, not identical — compare node IDs; he picks up HOD-level ortho decisions she never gets.”

**Do not say:** “Everyone gets 28 nodes” — at seed scale expect **~16–22**, pattern matters more than exact numbers.

---

## 4. Scenario 3 — Silent exclusion (3 minutes)

**Do:** Stay on **Priya**. Scroll candidate list.

**Say:**

> “There is no ‘access denied’, no ‘12 nodes restricted’. Cross-department nodes simply **aren’t in the JSON** — Cardiology, Paeds, ICU medicine-only content. An attacker learns nothing from the shape of the response.
>
> That’s **silent exclusion** — required for enterprise knowledge tools.”

*Optional quick proof:* Search mentally / scroll — no `N-C04` cardiology trial, no `N-P01` unless reachable (they aren’t for Priya).

---

## 5. Scenario 4 — Zone 2 toggle (3 minutes)

**Do:** Priya selected. **Uncheck** “Zone 2 global injection”. Run pipeline.

**Say:**

> “Watch the funnel: **+ Zone 2** step collapses — globals never injected. Warfarin–NSAID and other hospital-wide constraints **disappear** from the candidate set even though Priya is an ortho nurse.
>
> That’s dangerous in production — so we inject globals after BFS, then still run all five checks.”

**Do:** Re-check Zone 2, run again — globals return.

---

## 6. Surprise user + Admin (3 minutes)

**Do:** Select **Venu** or a user you added live (`department: medicine` or `ortho`, **not** the string `HOD`).

**Say:**

> “I added this user only in the database — **no code change**. Entry resolves from `hierarchy_levels`, filtering from `role`, `ceiling_level`, and `compliance_clearance`.”

**Do:** Select **Admin Suresh**. Run pipeline.

**Say:**

> “Suresh enters at **hospital root**, unrestricted read — largest funnel, ~forty nodes after filters. Same pipeline function.”

**Wrong-user teaching moment (only if they ask about your Kamal test):**  
> “If `department` is set to the role name `HOD` instead of `ortho` or `medicine`, the resolver treats them as org-wide and entry lands on Clinical Division — that’s a **data** mistake, not a code bug. Venu with `medicine` matches Dr. Sharma exactly.”

---

## 7. Scalability & production (2 minutes — usually their questions)

**15,000 nodes?**  
> “BFS touches one ancestor chain plus an optional department subtree — not the whole hospital. Checks 1–4 become indexed SQL `WHERE` clauses; derivability is precomputed at ingest. Time scales with **reachable** nodes, not total graph size.”

**Bypass the API?**  
> “The app isn’t the only gate. Production uses **RLS** on `org_id` and compliance tags. Our demo policies are open for the publishable key; I documented moving filters to the database in `architecture.md`.”

**Why no LLM in L2?**  
> “Permission must be binary and auditable. The candidate set goes to a Composition Agent later — that layer can use an LLM; this layer must not.”

---

## 8. Close (30 seconds)

**Say:**

> “Delivered: FastAPI pipeline, Supabase data, React funnel and DAG UI, tests, architecture notes. Zero LLM in the filter path. Happy to go deeper on any check or on how I’d harden RLS for MNPI.”

---

## Quick reference — seeded users

| User | Role | Dept | Ceiling | Entry (typical) | Demo use |
|------|------|------|---------|-------------------|----------|
| Nurse Priya | VIEWER | ortho | 10 | Ortho Ward | Scenario 1, 3, 4 |
| Dr. Vikram | HOD | ortho | 4 | Ortho Dept | Scenario 2 |
| Dr. Sharma | HOD | medicine | 4 | Medicine Dept | Compare w/ Venu |
| Admin Suresh | ADMIN | admin | 1 | Hospital | Broadest set |
| Pharmacist Ravi | VIEWER | pharmacy | 12 | Pharmacy | Surprise |
| **Venu** (yours) | HOD | medicine | 4 | Medicine Dept | Surprise — correct |

**New user rule:** `department` ∈ `{ ortho, medicine, cardiology, paediatrics, surgery, icu, pharmacy, quality, admin }` — never the role name.

---

## If something breaks live

| Problem | Fix |
|---------|-----|
| 0 users / degraded health | Re-run `schema.sql`, `seed.sql`, `policies.sql` in Supabase |
| Frontend can’t reach API | `NEXT_PUBLIC_API_URL=http://localhost:8000` in `frontend/.env.local` |
| Empty funnel | Wrong Supabase project in `.env` |
| New user weird entry | Fix `department` column in `users` table |

---

*Good luck — you’ve already validated the hard parts (Priya isolation, Venu = Sharma, Kamal lesson learned).*
