import pytest
from recon.trie_collapser import PathTrieCollapser
from recon.ast_extractor import FrontendBundleExtractor
from recon.crawler import ReconEngine

def test_trie_collapsing_patterns():
    collapser = PathTrieCollapser()
    
    # Booking ID
    p1 = collapser.insert("/api/v1/bookings/BK-100234")
    assert p1 == "/api/v1/bookings/{bookingId}"

    # PNR
    p2 = collapser.insert("/api/v1/pnr/PNR-NYC889/status")
    assert p2 == "/api/v1/pnr/{pnr}/status"

    # UUID
    p3 = collapser.insert("/api/v2/sessions/123e4567-e89b-12d3-a456-426614174000")
    assert p3 == "/api/v2/sessions/{uuid}"

    # Numeric ID
    p4 = collapser.insert("/api/v1/users/9821/profile")
    assert p4 == "/api/v1/users/{id}/profile"

def test_trie_high_cardinality():
    collapser = PathTrieCollapser(high_cardinality_threshold=3)
    collapser.insert("/api/items/alpha")
    collapser.insert("/api/items/bravo")
    collapser.insert("/api/items/charlie")
    # 4th item should collapse to {param}
    res = collapser.insert("/api/items/delta")
    assert res == "/api/items/{param}"

def test_ast_bundle_extractor():
    sample_js = """
    function getBooking(id) {
        return axios.get(`/api/v1/bookings/${id}`);
    }
    const adminPath = "/api/v1/admin/debug-flags";
    if (isFeatureEnabled("NEW_CHECKOUT_FLOW")) {
        fetch("/api/v2/checkout/start");
    }
    """
    extractor = FrontendBundleExtractor()
    results = extractor.extract_from_source(sample_js)
    assert "/api/v1/bookings/{id}" in results["routes"]
    assert "/api/v1/admin/debug-flags" in results["routes"]
    assert "/api/v2/checkout/start" in results["routes"]
    assert "NEW_CHECKOUT_FLOW" in results["feature_flags"]

def test_knowledge_graph_traversal():
    engine = ReconEngine()
    kg = engine.populate_travel_knowledge_graph()
    
    producers = kg.get_endpoints_producing("Booking")
    assert len(producers) >= 1
    assert any("/bookings/confirm" in ep["path"] for ep in producers)

    consumers = kg.get_endpoints_consuming("Booking")
    assert len(consumers) >= 2
