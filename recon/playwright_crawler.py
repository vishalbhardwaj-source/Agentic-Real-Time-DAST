"""
Enterprise Headless Playwright Multi-Role Reconnaissance Crawler.
Automates authenticated browser sessions across distinct agency personas,
intercepts asynchronous XHR/Fetch network traffic, inspects DOM elements,
and extracts dynamic API route surfaces into the App Knowledge Graph.
"""

import asyncio
from typing import Dict, Any, List, Set, Optional
from urllib.parse import urlparse
from playwright.async_api import async_playwright, Page, BrowserContext
from recon.trie_collapser import PathTrieCollapser

class PlaywrightReconCrawler:
    def __init__(self, base_url: str = "http://127.0.0.1:8000"):
        self.base_url = base_url.rstrip("/")
        self.trie = PathTrieCollapser()
        self.captured_requests: List[Dict[str, Any]] = []
        self.role_route_map: Dict[str, Set[str]] = {}

    def _normalize_route(self, url: str) -> Optional[str]:
        parsed = urlparse(url)
        path = parsed.path
        if not path or path.endswith((".png", ".jpg", ".jpeg", ".css", ".ico", ".svg")):
            return None
        return self.trie.insert(path, method="GET")

    async def crawl_role(
        self,
        persona: str,
        token: Optional[str] = None,
        paths_to_visit: Optional[List[str]] = None,
        timeout_ms: int = 5000
    ) -> Dict[str, Any]:
        """
        Launches an isolated headless browser context for a specific agency persona,
        intercepts all client-side network requests, and crawls accessible links.
        """
        paths_to_visit = paths_to_visit or ["/", "/docs", "/health"]
        discovered_for_role: Set[str] = set()

        async with async_playwright() as p:
            browser = await p.chromium.launch(headless=True)
            headers = {}
            if token:
                headers["Authorization"] = f"Bearer {token}"
            
            context = await browser.new_context(
                extra_http_headers=headers,
                user_agent=f"Voyage-DAST-Recon/{persona}"
            )
            page = await context.new_page()

            # Network request listener
            async def handle_request(req):
                req_url = req.url
                method = req.method
                parsed = urlparse(req_url)
                if self.base_url in req_url or parsed.netloc == urlparse(self.base_url).netloc:
                    normalized = self.trie.insert(parsed.path, method=method)
                    discovered_for_role.add(normalized)
                    self.captured_requests.append({
                        "persona": persona,
                        "method": method,
                        "raw_url": req_url,
                        "collapsed_route": normalized
                    })

            page.on("request", handle_request)

            for path in paths_to_visit:
                if path.startswith(("http://", "https://", "file://")):
                    target_url = path
                else:
                    target_url = f"{self.base_url}{path}"
                try:
                    resp = await page.goto(target_url, timeout=timeout_ms, wait_until="domcontentloaded")
                    if resp is None or resp.status < 400:
                        # Extract on-page links and buttons
                        links = await page.eval_on_selector_all("a[href]", "elements => elements.map(el => el.getAttribute('href'))")
                        for l in links:
                            if l and l.startswith("/"):
                                collapsed = self.trie.insert(l)
                                discovered_for_role.add(collapsed)

                        # Trigger interactive buttons that may issue AJAX / fetch calls
                        buttons = await page.query_selector_all("button")
                        for btn in buttons[:5]: # Click first few to discover dynamic endpoints
                            try:
                                await btn.click(timeout=1000)
                                await page.wait_for_timeout(200)
                            except Exception:
                                pass
                except Exception:
                    # Non-fatal if specific page fails to load or timeout occurs
                    pass

            await context.close()
            await browser.close()

        self.role_route_map[persona] = discovered_for_role
        return {
            "persona": persona,
            "routes_discovered": sorted(list(discovered_for_role)),
            "count": len(discovered_for_role)
        }

    async def crawl_all_roles(
        self,
        role_tokens: Optional[Dict[str, str]] = None,
        paths: Optional[List[str]] = None
    ) -> Dict[str, Any]:
        """
        Executes multi-tenant browser crawling across all agency roles to map role-based attack surfaces.
        """
        role_tokens = role_tokens or {
            "Agency_A_Admin": "token_agency_a_admin",
            "Agency_A_Agent": "token_agency_a_agent",
            "Agency_B_Admin": "token_agency_b_admin",
            "Unauthenticated": None
        }

        all_discovered: Set[str] = set()
        role_summaries = {}

        for role, token in role_tokens.items():
            res = await self.crawl_role(persona=role, token=token, paths_to_visit=paths)
            role_summaries[role] = res["routes_discovered"]
            all_discovered.update(res["routes_discovered"])

        return {
            "all_routes": sorted(list(all_discovered)),
            "role_route_map": {k: sorted(list(v)) for k, v in role_summaries.items()},
            "total_network_probes": len(self.captured_requests)
        }
