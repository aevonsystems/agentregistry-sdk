"""
AgentRegistry Python SDK
The neutral cross-platform registry for AI agents.
https://agentregistry.dev
"""

from .registry import Registry
from .models import AgentResult, RegisteredAgent

__version__ = "0.1.0"
__all__ = ["Registry", "AgentResult", "RegisteredAgent"]