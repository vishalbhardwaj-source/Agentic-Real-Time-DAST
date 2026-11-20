import pytest
import httpx
from gateway.proxy import SafetyGateway
from executors.fast_lane import FastLaneExecutor
from executors.deep_lane import DeepLaneExecutor
from test_target.app import app

@pytest.fixture
def test_setup():
    transport = httpx.ASGITransport(app=app)
    client = httpx.AsyncClient(transport=transport, base_url="http://localhost:8000")
    gw = SafetyGateway(forward_client=client)
    return client, gw

@pytest.mark.anyio
async def test_fast_lane_two_tenant_idor(test_setup):
    client, gw = test_setup
    async with client:
        fast_lane = FastLaneExecutor(gateway=gw, base_url="http://localhost:8000")
        result = await fast_lane.execute_two_tenant_idor("/api/v1/bookings/{bookingId}", test_id="BK-100")
        
        assert result["candidate_finding"] is True
        assert result["cross_tenant_status"] == 200
        assert result["negative_control_status"] == 404
        assert "Agency_A_Tax_ID" in result["raw_proof"]["cross_tenant_response"]["booking"]["canary_data"]

@pytest.mark.anyio
async def test_deep_lane_fare_tampering(test_setup):
    client, gw = test_setup
    async with client:
        deep_lane = DeepLaneExecutor(gateway=gw, base_url="http://localhost:8000")
        result = await deep_lane.execute_fare_tampering_check()
        
        assert result["candidate_finding"] is True
        assert result["tampered_fare"] == 12.00
        assert result["status_code"] == 200

@pytest.mark.anyio
async def test_deep_lane_step_skipping(test_setup):
    client, gw = test_setup
    async with client:
        deep_lane = DeepLaneExecutor(gateway=gw, base_url="http://localhost:8000")
        result = await deep_lane.execute_step_skipping_check("BK-101")
        
        assert result["candidate_finding"] is True
        assert result["proof"]["ticket_status"] == "ISSUED/CONF"
