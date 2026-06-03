"""Astroum AI Rules Engine - FastAPI Application."""

import logging
import os

import backend.config  # noqa: F401 — loads PROJECT_ROOT/.env before other imports
from fastapi import FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware

from backend.database.factory import create_queries
from backend.database.supabase_client import get_key_mode
from backend.schemas.candidate_response import PipelineResponse
from backend.schemas.pipeline_request import PipelineRunRequest
from backend.schemas.user_request import UserCreateRequest
from backend.services.pipeline_service import PipelineService
from backend.services.user_service import UserService

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

app = FastAPI(
    title="Astroum AI Rules Engine",
    description="Deterministic knowledge node filtering pipeline using BFS + 5-check filter",
    version="1.0.0",
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

_queries = create_queries()
pipeline_service = PipelineService(queries=_queries)
user_service = UserService(queries=_queries)


@app.on_event("startup")
async def startup_event():
    counts = _table_counts()
    logger.info("Astroum Rules Engine — Supabase only. Row counts: %s", counts)


def _table_counts() -> dict[str, int]:
    counts: dict[str, int] = {}
    for table in ("users", "hierarchy_levels", "knowledge_nodes", "organizations"):
        try:
            result = (
                _queries.supabase.table(table)
                .select("id", count="exact")
                .limit(1)
                .execute()
            )
            counts[table] = int(result.count or 0)
        except Exception:
            counts[table] = -1
    return counts


@app.get("/health")
async def health_check():
    counts = _table_counts()
    user_count = counts.get("users", 0)
    supabase_empty = user_count == 0

    return {
        "status": "degraded" if supabase_empty else "ok",
        "service": "Astroum AI Rules Engine",
        "data_source": "supabase",
        "users_loaded": user_count,
        "table_counts": counts,
        "supabase_url": os.getenv("SUPABASE_URL"),
        "supabase_key_mode": get_key_mode(),
        "hint": (
            "Supabase connected but API sees 0 rows. SQL Editor may show data (admin bypasses RLS). "
            "Run supabase/policies.sql in the SAME project as SUPABASE_URL, then restart backend. "
            "Or set SUPABASE_SERVICE_ROLE_KEY + SUPABASE_USE_SERVICE_ROLE=true in .env for local dev."
            if supabase_empty
            else None
        ),
    }


@app.get("/hierarchy/{org_id}")
async def get_hierarchy(org_id: str):
    levels = _queries.get_hierarchy_levels(org_id)
    if not levels:
        raise HTTPException(status_code=404, detail=f"No hierarchy for org {org_id}")
    return sorted(levels, key=lambda level: (level.get("level_number", 0), level.get("id", "")))


@app.post("/pipeline/run", response_model=PipelineResponse)
async def run_pipeline(request: PipelineRunRequest) -> PipelineResponse:
    try:
        return pipeline_service.run(
            request.user_id,
            include_zone2=request.include_zone2,
        )
    except ValueError as exc:
        raise HTTPException(status_code=404, detail=str(exc)) from exc
    except Exception as exc:
        raise HTTPException(
            status_code=500,
            detail=f"Pipeline execution failed: {exc}",
        ) from exc


@app.get("/users/{user_id}")
async def get_user(user_id: str):
    user = user_service.get_user(user_id)
    if not user:
        raise HTTPException(status_code=404, detail=f"User {user_id} not found")
    return user.model_dump()


@app.get("/users")
async def list_users(org_id: str | None = None):
    return [user.model_dump() for user in user_service.list_all_users(org_id)]


@app.post("/users", status_code=201)
async def create_user(request: UserCreateRequest):
    try:
        user = user_service.create_user(request)
        return user.model_dump()
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc
    except Exception as exc:
        raise HTTPException(status_code=500, detail=str(exc)) from exc


@app.get("/")
async def root():
    return {
        "service": "Astroum AI Rules Engine",
        "version": "1.0.0",
        "endpoints": {
            "health": "/health",
            "pipeline": "POST /pipeline/run",
            "users": "GET/POST /users",
            "hierarchy": "GET /hierarchy/{org_id}",
        },
    }


if __name__ == "__main__":
    import uvicorn

    port = int(os.getenv("PORT", 8000))
    uvicorn.run(app, host="0.0.0.0", port=port)
