"""
Unit and integration tests for Playwright Reconnaissance Crawler.
"""

import pytest
import os
import tempfile
from recon.playwright_crawler import PlaywrightReconCrawler

@pytest.mark.anyio
async def test_playwright_crawler_dom_and_request_extraction():
    # Create a temporary HTML file simulating a B2B travel portal page
    with tempfile.NamedTemporaryFile("w", suffix=".html", delete=False) as f:
        f.write("""
        <!DOCTYPE html>
        <html>
        <head><title>Voyage Portal</title></head>
        <body>
            <a href="/api/v1/bookings/BK-100">Booking Details</a>
            <a href="/api/v1/flights/hold">Hold Flight</a>
            <a href="/external/irrelevant.png">Image</a>
            <button id="btn1">Fetch</button>
        </body>
        </html>
        """)
        temp_html_path = f.name

    try:
        file_url = f"file:///{temp_html_path.replace(os.sep, '/')}"
        crawler = PlaywrightReconCrawler(base_url="http://127.0.0.1:8000")
        
        # Test crawl_role against the local HTML
        res = await crawler.crawl_role(
            persona="Agency_A_Agent",
            paths_to_visit=[file_url],
            timeout_ms=5000
        )

        assert res["persona"] == "Agency_A_Agent"
        # Verify route normalization via Trie
        assert "/api/v1/bookings/{bookingId}" in res["routes_discovered"]
        assert "/api/v1/flights/hold" in res["routes_discovered"]
    finally:
        try:
            os.remove(temp_html_path)
        except Exception:
            pass
