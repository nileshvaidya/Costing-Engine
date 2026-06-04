"""Unit tests for backend/server.py — FastAPI routes and Pydantic models."""

import os
from unittest.mock import AsyncMock, patch, MagicMock
from datetime import datetime, timezone

import pytest
from httpx import AsyncClient, ASGITransport

# Set required env vars before importing server module
os.environ.setdefault("MONGO_URL", "mongodb://localhost:27017")
os.environ.setdefault("DB_NAME", "test_db")

from backend.server import app, StatusCheck, StatusCheckCreate


# ---------------------------------------------------------------------------
# Model tests
# ---------------------------------------------------------------------------


class TestStatusCheckModel:
    def test_default_fields(self):
        obj = StatusCheck(client_name="test-client")
        assert obj.client_name == "test-client"
        assert obj.id  # auto-generated uuid
        assert isinstance(obj.timestamp, datetime)

    def test_explicit_fields(self):
        ts = datetime(2024, 1, 1, tzinfo=timezone.utc)
        obj = StatusCheck(id="custom-id", client_name="acme", timestamp=ts)
        assert obj.id == "custom-id"
        assert obj.client_name == "acme"
        assert obj.timestamp == ts

    def test_extra_fields_ignored(self):
        """MongoDB _id field should be ignored due to ConfigDict(extra='ignore')."""
        obj = StatusCheck(client_name="x", _id="mongo-oid")
        assert obj.client_name == "x"


class TestStatusCheckCreateModel:
    def test_valid(self):
        obj = StatusCheckCreate(client_name="foo")
        assert obj.client_name == "foo"

    def test_missing_client_name_raises(self):
        with pytest.raises(Exception):
            StatusCheckCreate()


# ---------------------------------------------------------------------------
# API route tests (mocked DB)
# ---------------------------------------------------------------------------


@pytest.fixture
def mock_db():
    """Patch the module-level `db` object so routes don't hit real MongoDB."""
    mock_collection = MagicMock()
    mock_collection.insert_one = AsyncMock(return_value=MagicMock(inserted_id="abc"))
    mock_collection.find = MagicMock()

    mock_database = MagicMock()
    mock_database.status_checks = mock_collection
    with patch("backend.server.db", mock_database):
        yield mock_database


@pytest.mark.asyncio
async def test_root_endpoint(mock_db):
    transport = ASGITransport(app=app)
    async with AsyncClient(transport=transport, base_url="http://test") as ac:
        resp = await ac.get("/api/")
    assert resp.status_code == 200
    assert resp.json() == {"message": "Hello World"}


@pytest.mark.asyncio
async def test_create_status_check(mock_db):
    transport = ASGITransport(app=app)
    async with AsyncClient(transport=transport, base_url="http://test") as ac:
        resp = await ac.post("/api/status", json={"client_name": "integration-test"})
    assert resp.status_code == 200
    data = resp.json()
    assert data["client_name"] == "integration-test"
    assert "id" in data
    assert "timestamp" in data
    # Verify DB was called
    mock_db.status_checks.insert_one.assert_awaited_once()


@pytest.mark.asyncio
async def test_create_status_check_missing_field(mock_db):
    transport = ASGITransport(app=app)
    async with AsyncClient(transport=transport, base_url="http://test") as ac:
        resp = await ac.post("/api/status", json={})
    assert resp.status_code == 422  # validation error


@pytest.mark.asyncio
async def test_get_status_checks_empty(mock_db):
    mock_cursor = AsyncMock()
    mock_cursor.to_list = AsyncMock(return_value=[])
    mock_db.status_checks.find = MagicMock(return_value=mock_cursor)

    transport = ASGITransport(app=app)
    async with AsyncClient(transport=transport, base_url="http://test") as ac:
        resp = await ac.get("/api/status")
    assert resp.status_code == 200
    assert resp.json() == []


@pytest.mark.asyncio
async def test_get_status_checks_with_data(mock_db):
    sample = {
        "id": "abc-123",
        "client_name": "demo",
        "timestamp": "2024-06-01T12:00:00+00:00",
    }
    mock_cursor = AsyncMock()
    mock_cursor.to_list = AsyncMock(return_value=[sample])
    mock_db.status_checks.find = MagicMock(return_value=mock_cursor)

    transport = ASGITransport(app=app)
    async with AsyncClient(transport=transport, base_url="http://test") as ac:
        resp = await ac.get("/api/status")
    assert resp.status_code == 200
    data = resp.json()
    assert len(data) == 1
    assert data[0]["client_name"] == "demo"
    assert data[0]["id"] == "abc-123"


@pytest.mark.asyncio
async def test_cors_headers(mock_db):
    transport = ASGITransport(app=app)
    async with AsyncClient(transport=transport, base_url="http://test") as ac:
        resp = await ac.options(
            "/api/",
            headers={
                "Origin": "http://localhost:3000",
                "Access-Control-Request-Method": "GET",
            },
        )
    # CORS middleware should allow the origin
    assert resp.status_code == 200
    assert "access-control-allow-origin" in resp.headers
