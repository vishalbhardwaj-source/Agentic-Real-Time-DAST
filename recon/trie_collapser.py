"""
Trie-Based Dynamic Path Parameter Collapser.
Prevents route explosion from high-cardinality IDs (UUIDs, booking IDs, PNRs, numeric IDs)
and clusters dynamic route segments into canonical parameter patterns.
"""

import re
from typing import Dict, Any, List, Set, Optional

# Regex patterns for travel domain entities and standard identifiers
UUID_REGEX = re.compile(r"^[0-9a-fA-F]{8}-[0-9a-fA-F]{4}-[0-9a-fA-F]{4}-[0-9a-fA-F]{4}-[0-9a-fA-F]{12}$")
INT_REGEX = re.compile(r"^[0-9]+$")
BOOKING_REGEX = re.compile(r"^BK-[0-9]+$", re.IGNORECASE)
PNR_REGEX = re.compile(r"^PNR-[A-Z0-9]{6}$", re.IGNORECASE)
AGENCY_REGEX = re.compile(r"^AG-[0-9]+$", re.IGNORECASE)

class TrieNode:
    def __init__(self, segment: str):
        self.segment = segment
        self.children: Dict[str, "TrieNode"] = {}
        self.is_terminal = False
        self.sample_values: Set[str] = set()
        self.hit_count = 0
        self.http_methods: Set[str] = set()

class PathTrieCollapser:
    def __init__(self, high_cardinality_threshold: int = 10):
        self.root = TrieNode("/")
        self.high_cardinality_threshold = high_cardinality_threshold

    @staticmethod
    def identify_token(segment: str) -> Optional[str]:
        """
        Classifies known entity patterns into semantic path parameters.
        """
        if BOOKING_REGEX.match(segment):
            return "{bookingId}"
        if PNR_REGEX.match(segment):
            return "{pnr}"
        if AGENCY_REGEX.match(segment):
            return "{agencyId}"
        if UUID_REGEX.match(segment):
            return "{uuid}"
        if INT_REGEX.match(segment):
            return "{id}"
        return None

    def insert(self, raw_path: str, method: str = "GET") -> str:
        """
        Inserts a raw path into the Trie, normalizes tokens, and returns
        the collapsed canonical route template.
        """
        clean_path = raw_path.split("?")[0].strip("/")
        if not clean_path:
            return "/"

        segments = clean_path.split("/")
        current = self.root
        collapsed_segments: List[str] = []

        for seg in segments:
            # 1. Check known domain token patterns
            token = self.identify_token(seg)
            if token:
                key = token
            else:
                # 2. Check if sibling nodes at this depth have reached high cardinality
                matching_child = current.children.get(seg)
                if not matching_child and len(current.children) >= self.high_cardinality_threshold:
                    key = "{param}"
                else:
                    key = seg

            if key not in current.children:
                current.children[key] = TrieNode(key)

            child = current.children[key]
            child.sample_values.add(seg)
            child.hit_count += 1
            collapsed_segments.append(key)
            current = child

        current.is_terminal = True
        current.http_methods.add(method.upper())
        return "/" + "/".join(collapsed_segments)

    def get_all_routes(self) -> List[Dict[str, Any]]:
        """
        Returns all collapsed route templates with discovered methods and sample counts.
        """
        routes = []

        def _dfs(node: TrieNode, current_path: List[str]):
            if node != self.root:
                current_path.append(node.segment)
            if node.is_terminal:
                routes.append({
                    "path": "/" + "/".join(current_path),
                    "methods": list(node.http_methods),
                    "hits": node.hit_count,
                    "distinct_values": len(node.sample_values)
                })
            for child in node.children.values():
                _dfs(child, list(current_path))

        _dfs(self.root, [])
        return routes
