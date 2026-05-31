"""Shared pytest fixtures."""

import pytest

from backend.services.pipeline_service import PipelineService
from backend.tests.fixtures.in_memory_db import InMemoryDatabaseQueries


@pytest.fixture
def seed_db() -> InMemoryDatabaseQueries:
    return InMemoryDatabaseQueries()


@pytest.fixture
def pipeline(seed_db: InMemoryDatabaseQueries) -> PipelineService:
    return PipelineService(queries=seed_db)
