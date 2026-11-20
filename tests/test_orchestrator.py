import pytest
import httpx
from gateway.proxy import SafetyGateway
from orchestrator.pipeline import DastOrchestrator
from orchestrator.models import ChangeEvent, TriggerType
from test_target.app import app

@pytest.mark.anyio
async def test_orchestrator_pipeline_execution():
    transport = httpx.ASGITransport(app=app)
    async with httpx.AsyncClient(transport=transport, base_url="http://localhost:8000") as client:
        gw = SafetyGateway(forward_client=client)
        orch = DastOrchestrator(gateway=gw, base_url="http://localhost:8000")

        # 1. Initialize Knowledge Base
        summary = orch.initialize_knowledge_base()
        assert summary["active"] > 0
        assert summary["zombie"] > 0
        assert summary["shadow"] > 0

        # 2. Trigger Fast & Deep Lane via ChangeEvent
        event = ChangeEvent(
            event_id="EVT-DEPLOY-991",
            trigger_type=TriggerType.CICD_DEPLOY,
            service_name="voyage-b2b-api",
            modified_routes=["/api/v1/bookings/{bookingId}"]
        )
        res = await orch.handle_change_event(event)

        # Check Fast-Lane speed guarantee (< 20s)
        assert res["fast_lane_passed_under_20s"] is True
        assert res["fast_lane_elapsed_sec"] < 20.0
        assert res["confirmed_count"] >= 2

        # 3. Check Exports
        sarif = orch.export_sarif()
        assert sarif["version"] == "2.1.0"
        assert len(sarif["runs"][0]["results"]) >= 2

        oas = orch.export_openapi_31()
        assert oas["openapi"] == "3.1.0"
        assert "/api/v1/bookings/{bookingId}" in oas["paths"]
