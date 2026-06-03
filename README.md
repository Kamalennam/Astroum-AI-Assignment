# Astroum — BRAHMO Rules Engine

Deterministic knowledge-graph pipeline: **BFS upward traversal** → **Zone 2 injection** → **5 sequential checks** → **candidate set** for AI context. **Zero LLM** in the filter layer.

## Stack

- **Backend:** Python 3.11+, FastAPI, Supabase (PostgreSQL)
- **Frontend:** Next.js, React, Tailwind CSS
- **Data:** 50 seed knowledge nodes, 7 users, 15-level hospital DAG

## Quick start

### 1. Environment

Copy templates and fill in your Supabase project (Dashboard → Settings → API):

```powershell
copy .env.template .env
copy frontend\.env.local.example frontend\.env.local
```

Never commit `.env` or real keys. `.env.example` is gitignored if it contains secrets.

### 2. Database (required)

Your `.env` must include `SUPABASE_URL` and `SUPABASE_KEY`.  
**The API does not read `seed.sql` at runtime** — that file is **one-time bootstrap** data (50 nodes, 7 users, DAG). The running app loads **live rows from Supabase only**. Pipeline behavior comes from `users` + `hierarchy_levels` + `knowledge_nodes` + optional `organizations.config` in the database — not from Python or SQL file rules at request time.

In [Supabase SQL Editor](https://supabase.com/dashboard) for the **same project** as `SUPABASE_URL`:

1. Run `supabase/schema.sql`
2. Run `supabase/seed.sql`
3. Run `supabase/policies.sql` (allows SELECT/INSERT via publishable key)
4. Run `supabase/verify.sql` — expect users **7**, knowledge_nodes **50**

Alternative (CLI seed): add `SUPABASE_SERVICE_ROLE_KEY` to `.env`, then:

```powershell
python backend/scripts/seed_database.py
```

**Troubleshooting `404` / `0 users`:** connection works but tables are empty. Re-run seed SQL or check `/health` → `"status":"degraded"` and `table_counts`.

### 3. Backend

```powershell
cd D:\Astroum
python -m venv venv
.\venv\Scripts\Activate.ps1
pip install -r backend/requirements.txt
$env:PYTHONPATH = "."
uvicorn backend.main:app --reload --port 8000
```

If `/health` shows `0 users`, run `schema.sql`, `seed.sql`, and `policies.sql` in Supabase SQL Editor.

### 4. Frontend

```powershell
cd frontend
npm install
npm run dev
```

Open [http://localhost:3000](http://localhost:3000). API default: `http://localhost:8000`.

### 5. Tests

```powershell
cd D:\Astroum
$env:PYTHONPATH = "."
python -m pytest backend/tests -q
```

## API

| Method | Path | Description |
|--------|------|-------------|
| GET | `/health` | Service + data source |
| GET | `/users` | All user profiles |
| GET | `/hierarchy/{org_id}` | DAG hierarchy levels |
| POST | `/pipeline/run` | Run pipeline |

**Body:**

```json
{
  "user_id": "U-PRIYA",
  "include_zone2": true
}
```

## Demo scenarios

1. **Priya** — full funnel, ~15 final nodes, no Cardio/MNPI/superseded/high-derivability noise  
2. **Vikram** — more nodes than Priya (HOD ceiling + MNPI clearance in seed)  
3. **Silent exclusion** — unauthorized nodes absent (no “access denied”)  
4. **Zone 2 toggle** — uncheck “Zone 2 global injection” and re-run; drug-safety globals drop out  

Use **Compare Priya / Vikram / Suresh** for side-by-side counts.

## Add a new user (surprise test — no code changes)

**Option A — UI:** Click **+ Add user (database)**, fill profile, save. Select user → **Run pipeline**.

**Option B — API:**

```http
POST http://localhost:8000/users
Content-Type: application/json

{
  "id": "U-AUDIT-01",
  "org_id": "supra",
  "name": "External Auditor",
  "role": "AUDITOR",
  "department": "admin",
  "ceiling_level": 3,
  "compliance_clearance": ["MNPI", "CONFIDENTIAL"]
}
```

Ensure a **hierarchy_levels** row exists for that `department` (add in Supabase if needed). Pipeline reads only database fields — no hardcoded user list.

## Project layout

```
Astroum/
├── backend/           # FastAPI + pipeline modules
├── frontend/          # Next.js demo UI
├── supabase/          # schema.sql, seed.sql, policies.sql
├── docs/architecture.md
└── README.md
```

## Documentation

- [docs/architecture.md](docs/architecture.md) — system design and scalability
- [docs/demo-and-interview.md](docs/demo-and-interview.md) — edge cases, interview Q&A
- [docs/demo-day-script.md](docs/demo-day-script.md) — **line-by-line demo day script (20–25 min)**

## License

Assessment submission — Supra Hospital fictional scenario.
