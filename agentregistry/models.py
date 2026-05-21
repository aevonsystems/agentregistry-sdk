from dataclasses import dataclass, field
from typing import Optional, List


@dataclass
class AgentResult:
    """An agent returned from discovery or lookup."""
    agent_id: str
    name: str
    description: str
    capabilities: List[str]
    framework: str
    endpoint: str
    auth_method: str
    similarity_score: float = 0.0
    reliability_score: Optional[float] = None
    avg_latency_ms: Optional[int] = None
    pricing_per_call: Optional[float] = None

    def __repr__(self):
        return f"AgentResult(name='{self.name}', framework='{self.framework}', match={self.similarity_score:.0%})"


@dataclass
class RegisteredAgent:
    """Response after successfully registering an agent."""
    agent_id: str
    api_key: str
    name: str
    message: str
    registered_at: str
    docs_url: str

    def __repr__(self):
        return f"RegisteredAgent(name='{self.name}', agent_id='{self.agent_id}')"