"""
Multi-Role Reconnaissance Engine.
Crawls and probes the target application across distinct agency personas,
extracts dynamic routes, and populates the App Knowledge Graph.
"""

from typing import List, Dict, Any, Optional
import httpx
from recon.trie_collapser import PathTrieCollapser
from recon.knowledge_graph import AppKnowledgeGraph
from recon.playwright_crawler import PlaywrightReconCrawler

KNOWN_PROBE_PATHS = [
    "/health",
    "/api/v1/bookings/BK-100",
    "/api/v1/flights/hold",
    "/api/v1/bookings/confirm",
    "/api/v1/bookings/cart",
    "/api/v1/bookings/BK-100/refund",
    "/api/v1/bookings/BK-100/ticket-issue",
    "/api/v1/agency/wallet/topup",
    "/api/v1/agency/markup/override",
    "/api/v1/supplier/callback/confirm",
    "/api/old/bookings/BK-100",
    "/api/v1/internal/config"
]

class ReconEngine:
    def __init__(self, base_url: str = "http://127.0.0.1:8000"):
        self.base_url = base_url
        self.trie = PathTrieCollapser()
        self.knowledge_graph = AppKnowledgeGraph()
        self.playwright_crawler = PlaywrightReconCrawler(base_url=base_url)

    async def run_active_browser_crawl(
        self,
        role_tokens: Optional[Dict[str, str]] = None,
        paths: Optional[List[str]] = None
    ) -> Dict[str, Any]:
        """
        Executes active multi-role headless browser crawling with Playwright.
        """
        return await self.playwright_crawler.crawl_all_roles(role_tokens=role_tokens, paths=paths)

    def discover_from_raw_paths(self, paths: List[str]) -> List[str]:
        """
        Collapses a list of observed raw request paths into canonical templates.
        """
        collapsed = []
        for p in paths:
            norm = self.trie.insert(p)
            collapsed.append(norm)
        return sorted(list(set(collapsed)))

    def populate_travel_knowledge_graph(self):
        """
        Constructs the standard Travel Knowledge Graph based on discovered endpoints and travel domain schemas.
        """
        kg = self.knowledge_graph

        # Add Core Business Objects
        kg.add_business_object("Booking", canary_fields=["Agency_A_Tax_ID", "pax_name", "pnr"])
        kg.add_business_object("FlightHold", canary_fields=["hold_fare"])
        kg.add_business_object("Wallet", canary_fields=["wallet_balance"])

        # Add Endpoints & Relationships
        ep_hold = kg.add_endpoint("/api/v1/flights/hold", "POST", "Create flight hold")
        kg.link_produces_object(ep_hold, "FlightHold")

        ep_confirm = kg.add_endpoint("/api/v1/bookings/confirm", "POST", "Confirm hold into booking")
        kg.link_consumes_object(ep_confirm, "FlightHold")
        kg.link_produces_object(ep_confirm, "Booking")
        kg.link_flow_precedence(ep_hold, ep_confirm)

        ep_get_booking = kg.add_endpoint("/api/v1/bookings/{bookingId}", "GET", "Fetch booking details")
        kg.link_consumes_object(ep_get_booking, "Booking")

        ep_ticket = kg.add_endpoint("/api/v1/bookings/{bookingId}/ticket-issue", "POST", "Issue ticket for booking")
        kg.link_consumes_object(ep_ticket, "Booking")
        kg.link_flow_precedence(ep_confirm, ep_ticket)

        ep_refund = kg.add_endpoint("/api/v1/bookings/{bookingId}/refund", "POST", "Refund booking to wallet")
        kg.link_consumes_object(ep_refund, "Booking")
        kg.link_produces_object(ep_refund, "Wallet")

        ep_topup = kg.add_endpoint("/api/v1/agency/wallet/topup", "POST", "Topup agency wallet")
        kg.link_produces_object(ep_topup, "Wallet")
        kg.link_requires_role(ep_topup, "agency_admin")

        ep_markup = kg.add_endpoint("/api/v1/agency/markup/override", "PUT", "Override agency markup")
        kg.link_requires_role(ep_markup, "agency_admin")

        return kg
