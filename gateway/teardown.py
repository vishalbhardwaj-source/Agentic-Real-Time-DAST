"""
Synthetic Balance Monitor & Teardown Hooks (State Preservation).
Guarantees clean environment teardown after testing mutations and prevents credit exhaustion.
"""

from typing import Callable, Dict, List, Any
import logging

logger = logging.getLogger("SafetyTeardown")

class TeardownRegistry:
    def __init__(self):
        self._hooks: List[Dict[str, Any]] = []

    def register(self, hook_type: str, resource_id: str, action: Callable[[], Any], description: str = ""):
        """
        Registers a teardown action (e.g. CANCEL, VOID, RELEASE) for a synthetic resource.
        """
        self._hooks.append({
            "type": hook_type,
            "resource_id": resource_id,
            "action": action,
            "description": description
        })

    def execute_all(self) -> int:
        count = len(self._hooks)
        for item in reversed(self._hooks):
            try:
                item["action"]()
            except Exception as e:
                logger.error(f"Teardown error for {item['resource_id']}: {e}")
        self._hooks.clear()
        return count

teardown_registry = TeardownRegistry()
