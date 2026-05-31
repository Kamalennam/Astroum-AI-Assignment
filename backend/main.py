"""Astroum AI Rules Engine - FastAPI Application."""

import logging
import os

from dotenv import load_dotenv
from fastapi import FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware

from backend.database.factory import create_queries
from backend.schemas.candidate_response import PipelineResponse
from backend.schemas.pipeline_request import PipelineRunRequest
from backend.services.pipeline_service import PipelineService
from backend.services.user_service import UserService

load_dotenv()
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
    data_source = (
        "supabase"
        if _queries.__class__.__name__ == "DatabaseQueries"
        else "in-memory-seed"
    )
    logger.info("Pipeline data source: %s", data_source)


@app.get("/health")
async def health_check():
    data_source = (
        "supabase"
        if _queries.__class__.__name__ == "DatabaseQueries"
        else "in-memory-seed"
    )
    user_count = 0
    try:
        if data_source == "supabase":
            result = _queries.supabase.table("users").select("id", count="exact").execute()
            user_count = result.count or 0
        else:
            user_count = len(_queries._seed.get("users", []))
    except Exception:
        pass

    return {
        "status": "ok",
        "service": "Astroum AI Rules Engine",
        "data_source": data_source,
        "users_loaded": user_count,
    }


@app.post("/pipeline/run", response_model=PipelineResponse)
async def run_pipeline(request: PipelineRunRequest) -> PipelineResponse:
    try:
        return pipeline_service.run(request.user_id)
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
async def list_users():
    return [user.model_dump() for user in user_service.list_all_users()]


@app.get("/")
async def root():
    return {
        "service": "Astroum AI Rules Engine",
        "version": "1.0.0",
        "endpoints": {
            "health": "/health",
            "pipeline": "POST /pipeline/run",
            "users": "/users",
        },
    }


if __name__ == "__main__":
    import uvicorn

    port = int(os.getenv("PORT", 8000))
    uvicorn.run(app, host="0.0.0.0", port=port)
