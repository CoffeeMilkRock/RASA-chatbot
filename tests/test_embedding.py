# tests/test_embedding.py
import pytest
from httpx import AsyncClient
from app.main import app

@pytest.mark.asyncio
async def test_update_embedding():
    payload = {
        "id": "P1",
        "unitId": "U1",
        "description": "Bright studio",
        "physical_features": {"size": {"sqm": 30}},
    }
    async with AsyncClient(app=app, base_url="http://test") as ac:
        r = await ac.put("/api/v2/property/embedding", json=payload)
    assert r.status_code == 200
    data = r.json()
    assert data["unitId"] == "U1"
    assert data["success"] is True
    assert "message" in data
    # optional details live in additionalProp1
    assert "additionalProp1" in data
    assert data["additionalProp1"].get("id") == "P1"
    assert isinstance(data["additionalProp1"].get("dim"), int)
