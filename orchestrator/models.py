"""
Orchestration Event Models and Execution Schemas.
"""

from pydantic import BaseModel, Field
from typing import List, Dict, Any, Optional
import time

class TriggerType:
    CICD_DEPLOY = "cicd_deploy"
    CICD_FIX_DEPLOY = "cicd_fix_deploy"
    GATEWAY_LOG = "gateway_log"
    BUNDLE_DIFF = "bundle_diff"
    MANUAL = "manual"

class ChangeEvent(BaseModel):
    event_id: str
    trigger_type: str = TriggerType.CICD_DEPLOY
    service_name: str = "voyage-b2b-api"
    commit_sha: Optional[str] = "commit-abc123"
    modified_routes: List[str] = Field(default_factory=list)
    timestamp: float = Field(default_factory=time.time)
    metadata: Dict[str, Any] = Field(default_factory=dict)
