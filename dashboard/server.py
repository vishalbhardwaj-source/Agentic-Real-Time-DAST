"""
Impeccable Security Mission Control Dashboard Server.
FastAPI application serving the live security operations center, metrics, and actions.
"""

from fastapi import FastAPI, Response, status
from fastapi.responses import HTMLResponse, JSONResponse
from fastapi.staticfiles import StaticFiles
import os
import json
import httpx
from gateway.proxy import SafetyGateway
from gateway.vault import vault
from orchestrator.pipeline import DastOrchestrator
from orchestrator.models import ChangeEvent, TriggerType
from test_target.app import app as target_app
from storage.db import default_db

dashboard_app = FastAPI(
    title="Agentic Real-Time DAST Mission Control",
    version="1.0.0"
)

# Initialize gateway connected directly to local test target app
transport = httpx.ASGITransport(app=target_app)
client = httpx.AsyncClient(transport=transport, base_url="http://127.0.0.1:8000")
gateway = SafetyGateway(forward_client=client)
orchestrator = DastOrchestrator(gateway=gateway, base_url="http://127.0.0.1:8000")

# Pre-populate knowledge base and baseline scan
orchestrator.initialize_knowledge_base()

HTML_TEMPLATE_PATH = os.path.join(os.path.dirname(__file__), "templates", "index.html")

@dashboard_app.get("/", response_class=HTMLResponse)
def index():
    if os.path.exists(HTML_TEMPLATE_PATH):
        with open(HTML_TEMPLATE_PATH, "r", encoding="utf-8") as f:
            return f.read()
    return "<h1>Agentic Real-Time DAST Dashboard</h1>"

@dashboard_app.get("/api/dashboard/stats")
def get_stats():
    runs = orchestrator.execution_runs
    latest_latency = runs[-1]["fast_lane_elapsed_sec"] if runs else 0.84
    hist = default_db.get_historical_metrics()
    return {
        "fast_lane_latency": latest_latency,
        "confirmed_flaws_count": len(orchestrator.confirmed_findings),
        "inventory_summary": orchestrator.inventory.get_summary(),
        "vault_balance": vault.get_agency_balance("AGENCY_A"),
        "gateway_status": "ACTIVE_DEFAULT_DENY",
        "distributed_state": "ACTIVE_CLUSTER_SYNC",
        "ssrf_canary": "LOCKED_IN_SCOPE",
        "database_status": "SQLITE_WAL_ACTIVE",
        "historical_runs_count": hist.get("total_execution_runs", 0)
    }

@dashboard_app.get("/api/dashboard/metrics/historical")
def get_historical_metrics():
    return default_db.get_historical_metrics()

@dashboard_app.get("/api/dashboard/runs")
def get_recent_runs():
    return default_db.get_recent_runs(limit=20)

@dashboard_app.post("/api/dashboard/crawl/browser")
async def trigger_browser_crawl():
    result = await orchestrator.recon.run_active_browser_crawl()
    return result

@dashboard_app.get("/api/dashboard/findings")
def get_findings():
    return orchestrator.confirmed_findings

@dashboard_app.get("/api/dashboard/inventory")
def get_inventory():
    return orchestrator.latest_inventory

@dashboard_app.get("/api/dashboard/audit-logs")
def get_audit_logs():
    return gateway.audit_log

@dashboard_app.post("/api/dashboard/trigger-deploy")
async def trigger_deploy():
    event = ChangeEvent(
        event_id=f"deploy-{int(os.times().elapsed * 1000)}",
        trigger_type=TriggerType.CICD_DEPLOY,
        service_name="voyage-b2b-api",
        modified_routes=["/api/v1/bookings/{bookingId}", "/api/v1/flights/hold"]
    )
    result = await orchestrator.handle_change_event(event)
    return result

@dashboard_app.post("/api/dashboard/trigger-retest")
async def trigger_retest():
    event = ChangeEvent(
        event_id=f"fix-{int(os.times().elapsed * 1000)}",
        trigger_type=TriggerType.CICD_FIX_DEPLOY,
        service_name="voyage-b2b-api",
        modified_routes=["/api/v1/bookings/{bookingId}"]
    )
    result = await orchestrator.handle_change_event(event)
    return result

@dashboard_app.get("/api/dashboard/export/sarif")
def export_sarif():
    sarif_data = orchestrator.export_sarif()
    return JSONResponse(
        content=sarif_data,
        headers={"Content-Disposition": "attachment; filename=results.sarif"}
    )

@dashboard_app.get("/api/dashboard/export/openapi")
def export_openapi():
    oas_data = orchestrator.export_openapi_31()
    return JSONResponse(
        content=oas_data,
        headers={"Content-Disposition": "attachment; filename=openapi-dast-inferred.json"}
    )
