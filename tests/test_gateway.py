import pytest
import httpx
from gateway.proxy import SafetyGateway
from gateway.config import SafetyConfig
from gateway.vault import vault
from test_target.app import app

@pytest.mark.anyio
async def test_scope_allowlist_drop():
    gw = SafetyGateway()
    # Destination not in allowlist
    res = await gw.forward_request("GET", "https://evil-external-target.com/api/steal")
    assert res["blocked"] is True
    assert res["status_code"] == 403
    assert "SCOPE_VIOLATION" in res["detail"]

@pytest.mark.anyio
async def test_scope_allowlist_blocks_arbitrary_internal():
    gw = SafetyGateway()
    # Arbitrary .internal host not explicitly allowlisted must be blocked
    res = await gw.forward_request("GET", "https://attacker.internal/exfiltrate")
    assert res["blocked"] is True
    assert res["status_code"] == 403
    assert "SCOPE_VIOLATION" in res["detail"]

@pytest.mark.anyio
async def test_public_canary_webhook_blocked():
    gw = SafetyGateway()
    # SSRF test attempting to use public interactsh
    res = await gw.forward_request(
        "POST",
        "http://127.0.0.1:8000/api/v1/supplier/callback/confirm",
        json_data={"callback_url": "http://burpcollaborator.net/callback", "supplier_ref": "SUP-1"}
    )
    assert res["blocked"] is True
    assert res["status_code"] == 400
    assert "CANARY_DISCIPLINE_VIOLATION" in res["detail"]

@pytest.mark.anyio
async def test_rate_limiter_throttling():
    config = SafetyConfig(endpoint_rate_limit_rps=2.0, global_rate_limit_rps=10.0)
    gw = SafetyGateway(config=config)
    
    # Send quick burst
    url = "http://127.0.0.1:8000/health"
    r1 = await gw.forward_request("GET", url)
    r2 = await gw.forward_request("GET", url)
    r3 = await gw.forward_request("GET", url)
    
    # At least one should be throttled
    results = [r1["blocked"], r2["blocked"], r3["blocked"]]
    assert any(results)

@pytest.mark.anyio
async def test_forwarding_to_test_target_with_vault():
    transport = httpx.ASGITransport(app=app)
    async with httpx.AsyncClient(transport=transport, base_url="http://localhost:8000") as client:
        gw = SafetyGateway(forward_client=client)
        
        # Test forwarding with Agency A Agent persona
        res = await gw.forward_request(
            method="GET",
            url="http://localhost:8000/api/v1/bookings/BK-100",
            persona="Agency_A_Agent"
        )
        assert res["blocked"] is False
        assert res["status_code"] == 200
        assert res["data"]["booking"]["booking_id"] == "BK-100"
