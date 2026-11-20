"""
Frontend Static AST & Script Bundle Extractor.
Parses JavaScript bundles and frontend assets to extract hidden endpoints,
undocumented parameters, feature flags, and administrative routes.
"""

import re
from typing import Dict, List, Set, Any

ROUTE_LITERAL_REGEX = re.compile(
    r"""(?:"|'|`)(/(?:api|v[0-9]+|admin|internal|supplier|auth|agency)/[a-zA-Z0-9_\-/{}$]+)(?:"|'|`)"""
)

FETCH_AXIOS_REGEX = re.compile(
    r"""(?:fetch|axios\.(?:get|post|put|delete|patch)|\$\.ajax)\(\s*(?:"|'|`)(/[^"'`\s]+)(?:"|'|`)"""
)

FEATURE_FLAG_REGEX = re.compile(
    r"""(?:isFeatureEnabled|flags|hasPermission|featureFlag)\(['"]([a-zA-Z0-9_\-]+)['"]\)"""
)

PARAM_REGEX = re.compile(
    r"""(?:params|query|body)\s*:\s*\{([^}]+)\}"""
)

class FrontendBundleExtractor:
    def __init__(self):
        self.discovered_routes: Set[str] = set()
        self.feature_flags: Set[str] = set()
        self.extracted_params: Dict[str, Set[str]] = {}

    def extract_from_source(self, js_content: str) -> Dict[str, Any]:
        """
        Scans JavaScript source or webpack chunks and extracts endpoints,
        feature flags, and potential parameters.
        """
        # 1. Route literals
        for match in ROUTE_LITERAL_REGEX.finditer(js_content):
            route = match.group(1)
            # Normalize JS template literals ${id} -> {id}
            route = re.sub(r"\$\{[^}]+\}", "{id}", route)
            self.discovered_routes.add(route)

        # 2. Fetch/Axios calls
        for match in FETCH_AXIOS_REGEX.finditer(js_content):
            self.discovered_routes.add(match.group(1))

        # 3. Feature flags
        for match in FEATURE_FLAG_REGEX.finditer(js_content):
            self.feature_flags.add(match.group(1))

        return {
            "routes": sorted(list(self.discovered_routes)),
            "feature_flags": sorted(list(self.feature_flags))
        }
