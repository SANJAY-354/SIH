import pytest
from httpx import AsyncClient
from app.core.errors import ComplianceRuleViolationError, EntityNotFoundError
from app.main import app


@pytest.mark.asyncio
async def test_custom_exception_handling():
    # Dynamically mount test routes to verify error envelopes
    @app.get("/test-not-found")
    async def route_not_found():
        raise EntityNotFoundError("ComplianceDocument", "doc-12345")

    @app.get("/test-compliance-error")
    async def route_compliance_error():
        raise ComplianceRuleViolationError("ENV-001", "Threshold exceeded")

    from httpx import ASGITransport
    transport = ASGITransport(app=app)
    async with AsyncClient(transport=transport, base_url="http://testserver") as client:
        # Test 404
        r404 = await client.get("/test-not-found")
        assert r404.status_code == 404
        data404 = r404.json()
        assert data404["success"] is False
        assert data404["error"]["type"] == "EntityNotFoundError"
        assert "doc-12345" in data404["error"]["message"]

        # Test 422
        r422 = await client.get("/test-compliance-error")
        assert r422.status_code == 422
        data422 = r422.json()
        assert data422["success"] is False
        assert data422["error"]["type"] == "ComplianceRuleViolationError"
