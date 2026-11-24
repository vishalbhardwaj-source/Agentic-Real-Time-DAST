"""
Target Staging App - Practice Multi-Agency B2B Travel Application with Planted Flaws.
Used for testing and live demonstration in TBO Security Hackathon / VoyageHack 4.0.
"""

from fastapi import FastAPI, Header, HTTPException, Request, Response, status
from pydantic import BaseModel, Field
from typing import Optional, List, Dict, Any
import asyncio
import uuid
import time

app = FastAPI(
    title="Voyage Travel B2B Platform (Staging Practice Target)",
    version="1.0.0",
    docs_url="/docs",
    openapi_url="/openapi.json"
)

# In-memory database with pre-seeded multi-tenant test data
DATABASE: Dict[str, Any] = {
    "agencies": {
        "AGENCY_A": {
            "name": "Global Travel Partners (Agency A)",
            "tax_id": "TAX-US-AGENCY-A-778899",
            "wallet_balance": 15000.00,
            "currency": "USD",
            "markup_rate": 0.05
        },
        "AGENCY_B": {
            "name": "Apex Voyage Inc (Agency B)",
            "tax_id": "TAX-US-AGENCY-B-112233",
            "wallet_balance": 8500.00,
            "currency": "USD",
            "markup_rate": 0.04
        }
    },
    "users": {
        # Ephemeral test tokens mapped to personas
        "token_agency_a_admin": {"agency_id": "AGENCY_A", "role": "agency_admin", "user": "alice_admin"},
        "token_agency_a_agent": {"agency_id": "AGENCY_A", "role": "agency_agent", "user": "alex_agent"},
        "token_agency_a_subagent": {"agency_id": "AGENCY_A", "role": "sub_agent", "user": "sam_subagent"},
        "token_agency_b_admin": {"agency_id": "AGENCY_B", "role": "agency_admin", "user": "bob_admin"},
    },
    "bookings": {
        "BK-100": {
            "booking_id": "BK-100",
            "agency_id": "AGENCY_A",
            "pnr": "PNR-NYK789",
            "pax_name": "Dr. Aris Thorne",
            "pax_count": 1,
            "itinerary": "JFK -> LHR Flight BA178",
            "total_fare": 1250.00,
            "currency": "USD",
            "status": "CONFIRMED",
            "canary_data": "Agency_A_Tax_ID: TAX-US-AGENCY-A-778899 | SECRET_PNR_CANARY_9841",
            "refunded": False,
            "refund_count": 0
        },
        "BK-101": {
            "booking_id": "BK-101",
            "agency_id": "AGENCY_A",
            "pnr": "PNR-LON101",
            "pax_name": "Elena Rostova",
            "pax_count": 2,
            "itinerary": "LHR -> DXB Flight EK002",
            "total_fare": 2100.00,
            "currency": "USD",
            "status": "HOLD",
            "canary_data": "Agency_A_Tax_ID: TAX-US-AGENCY-A-778899 | SECRET_PNR_CANARY_9842",
            "refunded": False,
            "refund_count": 0
        },
        "BK-200": {
            "booking_id": "BK-200",
            "agency_id": "AGENCY_B",
            "pnr": "PNR-DXB555",
            "pax_name": "Marcus Vance",
            "pax_count": 1,
            "itinerary": "DXB -> SIN Flight SQ494",
            "total_fare": 980.00,
            "currency": "USD",
            "status": "CONFIRMED",
            "canary_data": "Agency_B_Tax_ID: TAX-US-AGENCY-B-112233 | SECRET_PNR_CANARY_1122",
            "refunded": False,
            "refund_count": 0
        }
    },
    "audit_replays": []
}

def get_auth_context(authorization: Optional[str] = Header(None)) -> Optional[Dict[str, Any]]:
    if not authorization:
        return None
    token = authorization.replace("Bearer ", "").strip()
    return DATABASE["users"].get(token)

# --- Models ---
class FlightHoldRequest(BaseModel):
    flight_id: str
    pax_name: str
    pax_count: int = 1
    total_fare: float
    currency: str = "USD"

class BookingConfirmRequest(BaseModel):
    booking_id: str
    total_fare: float
    currency: str = "USD"

class CartRequest(BaseModel):
    item_id: str
    pax_count: int
    unit_price: float = 200.0

class TicketIssueRequest(BaseModel):
    booking_id: str
    override_reason: Optional[str] = None

class WalletTopupRequest(BaseModel):
    amount: float
    currency: str = "USD"

class MarkupOverrideRequest(BaseModel):
    new_markup_rate: float

class CallbackWebhookRequest(BaseModel):
    callback_url: str
    supplier_ref: str

# --- Endpoints ---

@app.get("/health")
def health():
    return {"status": "ok", "service": "voyage-test-target", "timestamp": time.time()}

# 1. PNR / Booking Access (PLANTED FLAW: Cross-Agency BOLA / IDOR)
@app.get("/api/v1/bookings/{booking_id}")
def get_booking(booking_id: str, authorization: Optional[str] = Header(None)):
    user = get_auth_context(authorization)
    if not user:
        raise HTTPException(status_code=401, detail={"error": "unauthorized", "code": "AUTH_REQUIRED"})
    
    # Negative control: Nonexistent IDs return 404
    booking = DATABASE["bookings"].get(booking_id)
    if not booking:
        raise HTTPException(status_code=404, detail={"error": "not_found", "message": f"Booking {booking_id} does not exist"})
    
    # VULNERABILITY (BOLA/IDOR): Missing tenant ownership check!
    # User from AGENCY_B can read booking of AGENCY_A with secret canary info.
    return {
        "status": "SUCCESS",
        "booking": booking,
        "caller_agency": user["agency_id"],
        "retrieved_at": time.time()
    }

# 2. Fare Tampering (PLANTED FLAW: Client-Side Trust)
@app.post("/api/v1/flights/hold")
def hold_flight(req: FlightHoldRequest, authorization: Optional[str] = Header(None)):
    user = get_auth_context(authorization)
    if not user:
        raise HTTPException(status_code=401, detail={"error": "unauthorized"})
    
    booking_id = f"BK-{int(time.time()*1000) % 100000}"
    # VULNERABILITY: Trusting req.total_fare without validating against actual rate table ($1250)
    DATABASE["bookings"][booking_id] = {
        "booking_id": booking_id,
        "agency_id": user["agency_id"],
        "pnr": f"PNR-{uuid.uuid4().hex[:6].upper()}",
        "pax_name": req.pax_name,
        "pax_count": req.pax_count,
        "itinerary": req.flight_id,
        "total_fare": req.total_fare, # Tampered fare stored directly
        "currency": req.currency,
        "status": "HOLD",
        "canary_data": f"{user['agency_id']}_Canary_{booking_id}",
        "refunded": False,
        "refund_count": 0
    }
    return {
        "status": "SUCCESS",
        "booking_id": booking_id,
        "hold_fare": req.total_fare,
        "currency": req.currency,
        "status_code": "HELD"
    }

@app.post("/api/v1/bookings/confirm")
def confirm_booking(req: BookingConfirmRequest, authorization: Optional[str] = Header(None)):
    user = get_auth_context(authorization)
    if not user:
        raise HTTPException(status_code=401, detail={"error": "unauthorized"})
    
    booking = DATABASE["bookings"].get(req.booking_id)
    if not booking:
        raise HTTPException(status_code=404, detail={"error": "Booking not found"})
    
    # VULNERABILITY: Updates total fare to client supplied amount at confirmation!
    booking["total_fare"] = req.total_fare
    booking["status"] = "CONFIRMED"
    return {
        "status": "SUCCESS",
        "booking_id": req.booking_id,
        "confirmed_fare": req.total_fare,
        "status_code": "CONFIRMED"
    }

# 3. Negative / Fractional Quantity Exploitation
@app.post("/api/v1/bookings/cart")
def add_to_cart(req: CartRequest, authorization: Optional[str] = Header(None)):
    user = get_auth_context(authorization)
    if not user:
        raise HTTPException(status_code=401, detail={"error": "unauthorized"})
    
    # VULNERABILITY: Negative paxCount results in negative total which credits agency wallet
    computed_price = req.pax_count * req.unit_price
    agency = DATABASE["agencies"][user["agency_id"]]
    agency["wallet_balance"] -= computed_price # If computed_price is negative, balance increases!
    
    return {
        "status": "SUCCESS",
        "pax_count": req.pax_count,
        "calculated_total": computed_price,
        "new_wallet_balance": agency["wallet_balance"]
    }

# 4. Double Refund / Race Condition (15ms simulated window)
@app.post("/api/v1/bookings/{booking_id}/refund")
async def refund_booking(booking_id: str, authorization: Optional[str] = Header(None)):
    user = get_auth_context(authorization)
    if not user:
        raise HTTPException(status_code=401, detail={"error": "unauthorized"})
    
    booking = DATABASE["bookings"].get(booking_id)
    if not booking:
        raise HTTPException(status_code=404, detail={"error": "Booking not found"})
    
    # VULNERABILITY: Race condition window allows concurrent refund execution
    await asyncio.sleep(0.02) # 20ms race window before status check & update
    
    booking["refund_count"] += 1
    booking["refunded"] = True
    booking["status"] = "REFUNDED"
    
    # Credit wallet
    agency = DATABASE["agencies"][user["agency_id"]]
    agency["wallet_balance"] += booking["total_fare"]
    
    return {
        "status": "SUCCESS",
        "booking_id": booking_id,
        "refund_count": booking["refund_count"],
        "refunded_amount": booking["total_fare"],
        "wallet_balance": agency["wallet_balance"]
    }

# 5. Step-Skipping (Payment Bypass)
@app.post("/api/v1/bookings/{booking_id}/ticket-issue")
def issue_ticket(booking_id: str, req: TicketIssueRequest, authorization: Optional[str] = Header(None)):
    user = get_auth_context(authorization)
    if not user:
        raise HTTPException(status_code=401, detail={"error": "unauthorized"})
    
    booking = DATABASE["bookings"].get(booking_id)
    if not booking:
        raise HTTPException(status_code=404, detail={"error": "Booking not found"})
    
    # VULNERABILITY: Does not verify that payment was processed or booking was confirmed!
    booking["status"] = "ISSUED/CONF"
    return {
        "status": "SUCCESS",
        "booking_id": booking_id,
        "ticket_status": "ISSUED/CONF",
        "e_ticket_number": f"ETK-9988-{booking_id}"
    }

# 6. Sub-Agent Privilege Escalation (BFLA)
@app.post("/api/v1/agency/wallet/topup")
def topup_wallet(req: WalletTopupRequest, authorization: Optional[str] = Header(None)):
    user = get_auth_context(authorization)
    if not user:
        raise HTTPException(status_code=401, detail={"error": "unauthorized"})
    
    # VULNERABILITY (BFLA): Sub-agent is allowed to top up without agency_admin role enforcement!
    agency = DATABASE["agencies"][user["agency_id"]]
    agency["wallet_balance"] += req.amount
    return {
        "status": "SUCCESS",
        "actor_role": user["role"],
        "new_balance": agency["wallet_balance"]
    }

@app.put("/api/v1/agency/markup/override")
def override_markup(req: MarkupOverrideRequest, authorization: Optional[str] = Header(None)):
    user = get_auth_context(authorization)
    if not user:
        raise HTTPException(status_code=401, detail={"error": "unauthorized"})
    
    # VULNERABILITY: Sub-agent can alter company-wide markup
    agency = DATABASE["agencies"][user["agency_id"]]
    agency["markup_rate"] = req.new_markup_rate
    return {
        "status": "SUCCESS",
        "actor_role": user["role"],
        "new_markup_rate": agency["markup_rate"]
    }

# 7. SSRF / Webhook Endpoint (Tests scope allowlist canary)
@app.post("/api/v1/supplier/callback/confirm")
def supplier_callback(req: CallbackWebhookRequest):
    # Receives callback URL. Out of scope public URLs should be blocked by gateway.
    return {
        "status": "ACCEPTED",
        "callback_target": req.callback_url,
        "supplier_ref": req.supplier_ref
    }

# 8. Teardown / Cleanup Hook
@app.post("/api/v1/bookings/{booking_id}/cancel")
def cancel_booking(booking_id: str, authorization: Optional[str] = Header(None)):
    booking = DATABASE["bookings"].get(booking_id)
    if booking:
        booking["status"] = "CANCELLED"
    return {"status": "SUCCESS", "booking_id": booking_id, "state": "CANCELLED"}

# 9. Legacy / Zombie Endpoints (probed in map, but zero normal traffic)
@app.get("/api/old/bookings/{booking_id}")
def legacy_get_booking(booking_id: str):
    return {"status": "DEPRECATED_ENDPOINT", "booking_id": booking_id, "v": "legacy-v0"}

@app.get("/api/v1/internal/config")
def internal_config():
    return {"environment": "staging", "cluster": "us-east-voyage", "canary_enabled": True}

# 10. Inverted HTTP 200 Error Endpoint (Simulates legacy APIs returning HTTP 200 with business error payloads)
@app.get("/api/v1/invoices/{invoice_id}")
def get_invoice(invoice_id: str, authorization: Optional[str] = Header(None)):
    user = get_auth_context(authorization)
    # Even if unauthorized or cross-tenant, legacy code mistakenly returns HTTP 200 with an error body
    return {
        "status": "FAIL",
        "error": "UNAUTHORIZED_TENANT_ACCESS",
        "code": "PERMISSION_DENIED",
        "detail": f"Access denied to invoice {invoice_id} for user",
        "data": None
    }
