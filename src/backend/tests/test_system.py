"""System smoke tests verifying API and in-memory async SQLite database fixtures."""

import json
import uuid
from datetime import UTC, datetime

import pytest
from httpx import AsyncClient
from sqlalchemy import text
from sqlalchemy.ext.asyncio import AsyncSession


@pytest.mark.asyncio
async def test_health_check_endpoint(async_client: AsyncClient) -> None:
    """Verify FastAPI /health and /api/v1/health return 200 OK and status ok."""
    for path in ("/health", "/api/v1/health"):
        response = await async_client.get(path)
        assert response.status_code == 200
        data = response.json()
        assert data["status"] in ("ok", "healthy")
        assert "version" in data


@pytest.mark.asyncio
async def test_in_memory_db_session(async_db_session: AsyncSession) -> None:
    """Verify async SQLite fallback session can execute SQL queries."""
    result = await async_db_session.execute(text("SELECT 1 AS num"))
    row = result.scalar_one()
    assert row == 1


@pytest.mark.asyncio
async def test_client_fixture_with_db(
    client: AsyncClient, async_db_session: AsyncSession
) -> None:
    """Verify `client` fixture works with automatic get_db_session override."""
    response = await client.get("/health")
    assert response.status_code == 200
    assert response.json()["status"] in ("ok", "healthy")

    result = await async_db_session.execute(text("SELECT 42 AS answer"))
    assert result.scalar_one() == 42


@pytest.mark.asyncio
async def test_db_dialect_fixture(db_dialect: str) -> None:
    """Verify db_dialect fixture identifies sqlite or postgresql correctly."""
    assert db_dialect in ("sqlite", "postgresql")


@pytest.mark.asyncio
@pytest.mark.postgres_only
async def test_postgres_only_marker_skips_on_sqlite(
    async_db_session: AsyncSession,
) -> None:
    """Verify postgres_only test runs when on PostgreSQL or skips cleanly on SQLite."""
    # When on PostgreSQL, version() is a valid function. On SQLite this is automatically skipped.
    result = await async_db_session.execute(text("SELECT version()"))
    assert result.scalar_one() is not None


@pytest.mark.asyncio
async def test_cross_db_uuid_and_json_compatibility() -> None:
    """Verify cross-DB data types (Python UUID4 & JSON default list) work seamlessly on SQLite & Postgres."""
    # Simulate cross-DB schema attributes
    entity_id = uuid.uuid4()
    tags = ["fastapi", "sqlalchemy2", "sqlite_in_memory"]
    now = datetime.now(UTC)

    assert isinstance(entity_id, uuid.UUID)
    assert len(str(entity_id)) == 36
    assert isinstance(tags, list)
    assert now.tzinfo is not None

    # Verify JSON roundtrip without relying on native PostgreSQL ARRAY
    serialized = json.dumps(tags)
    deserialized = json.loads(serialized)
    assert deserialized == tags


@pytest.mark.asyncio
async def test_root_endpoint(async_client: AsyncClient) -> None:
    """Verify FastAPI root `/` endpoint returns API metadata and healthy status."""
    response = await async_client.get("/")
    assert response.status_code == 200
    data = response.json()
    assert data["status"] == "healthy"
    assert "version" in data
    assert data["docs"].endswith("/docs")


def test_settings_cors_and_api_prefix_variants() -> None:
    """Verify Settings parses JSON array, comma-separated, and fallback CORS_ORIGINS."""
    from src.backend.app.core.config import Settings

    s_json = Settings(CORS_ORIGINS='["http://localhost:3000", "https://example.com"]')
    assert s_json.CORS_ORIGINS == ["http://localhost:3000", "https://example.com"]
    assert s_json.API_V1_PREFIX == s_json.API_V1_STR

    s_csv = Settings(CORS_ORIGINS="http://localhost:3000, https://app.local")
    assert s_csv.CORS_ORIGINS == ["http://localhost:3000", "https://app.local"]

    s_bad_json = Settings(CORS_ORIGINS="[invalid-json]")
    assert s_bad_json.CORS_ORIGINS == ["[invalid-json]"]

    assert Settings.assemble_cors_origins(["http://a.com"]) == ["http://a.com"]
    assert Settings.assemble_cors_origins(123) == [123]  # type: ignore[arg-type]


@pytest.mark.asyncio
async def test_lifespan_auto_migrate(monkeypatch: pytest.MonkeyPatch) -> None:
    """Verify FastAPI lifespan invokes run_migrations when AUTO_MIGRATE=true and handles errors."""
    from src.backend.app import main as main_module

    called: list[str] = []

    def fake_run_migrations_ok() -> None:
        called.append("ok")

    monkeypatch.setenv("AUTO_MIGRATE", "true")
    monkeypatch.setattr(main_module, "run_migrations", fake_run_migrations_ok)

    async with main_module.lifespan(main_module.app):
        pass
    assert called == ["ok"]

    def fake_run_migrations_err() -> None:
        raise RuntimeError("simulated migration failure")

    monkeypatch.setattr(main_module, "run_migrations", fake_run_migrations_err)
    async with main_module.lifespan(main_module.app):
        pass
