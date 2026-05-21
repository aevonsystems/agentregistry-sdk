import os
import httpx
from typing import Optional, List
from .models import AgentResult, RegisteredAgent

DEFAULT_API = "https://agentregistry-production.up.railway.app"


class Registry:
    """
    AgentRegistry SDK.

    Discover and register AI agents from any framework or cloud.

    Usage:
        from agentregistry import Registry

        # Discover an agent by capability
        agent = await Registry.find("search the web and return citations")

        # Register your agent
        result = Registry.register(
            name="my-research-agent",
            description="Searches the web and returns cited summaries",
            capabilities=["web_search", "summarize", "cite_sources"],
            endpoint="https://myagent.com/api",
        )
    """

    _api_url: str = os.getenv("AGENTREGISTRY_API_URL", DEFAULT_API)
    _api_key: str = os.getenv("AGENTREGISTRY_API_KEY", "")

    @classmethod
    def configure(cls, api_url: str = None, api_key: str = None):
        """
        Configure the registry client.

        Args:
            api_url: Custom registry URL (defaults to AgentRegistry hosted service)
            api_key: Your agent API key for authenticated operations
        """
        if api_url:
            cls._api_url = api_url.rstrip("/")
        if api_key:
            cls._api_key = api_key

    @classmethod
    async def find(
        cls,
        capability: str,
        min_reliability: float = None,
        max_latency_ms: int = None,
        framework: str = None,
        free_only: bool = False,
        limit: int = 1,
    ) -> Optional["AgentResult"]:
        """
        Find the best agent for a given capability.
        Returns the single best match or None if no agents found.

        Args:
            capability: Natural language description of what you need
            min_reliability: Minimum reliability score between 0 and 1
            max_latency_ms: Maximum acceptable response latency in milliseconds
            framework: Filter by framework e.g. langgraph, crewai, autogen
            free_only: Only return agents with no per call cost
            limit: Number of results to return (default 1 for best match)

        Returns:
            AgentResult or None

        Example:
            agent = await Registry.find("search the web and return cited summaries")
            if agent:
                print(agent.name, agent.endpoint)
        """
        results = await cls.search(
            capability=capability,
            min_reliability=min_reliability,
            max_latency_ms=max_latency_ms,
            framework=framework,
            free_only=free_only,
            limit=limit,
        )
        return results[0] if results else None

    @classmethod
    async def search(
        cls,
        capability: str,
        min_reliability: float = None,
        max_latency_ms: int = None,
        framework: str = None,
        free_only: bool = False,
        limit: int = 5,
    ) -> List["AgentResult"]:
        """
        Search for agents matching a capability.
        Returns a ranked list of matching agents.

        Args:
            capability: Natural language description of what you need
            min_reliability: Minimum reliability score between 0 and 1
            max_latency_ms: Maximum acceptable response latency in milliseconds
            framework: Filter by framework
            free_only: Only return agents with no per call cost
            limit: Number of results to return

        Returns:
            List of AgentResult sorted by relevance

        Example:
            agents = await Registry.search("summarize documents", limit=3)
            for agent in agents:
                print(agent.name, agent.similarity_score)
        """
        payload = {
            "capability": capability,
            "limit": limit,
            "free_only": free_only,
        }
        if min_reliability is not None:
            payload["min_reliability"] = min_reliability
        if max_latency_ms is not None:
            payload["max_latency_ms"] = max_latency_ms
        if framework:
            payload["framework"] = framework

        async with httpx.AsyncClient() as client:
            response = await client.post(
                f"{cls._api_url}/discover/",
                json=payload,
                timeout=10.0,
            )
            response.raise_for_status()
            data = response.json()

        return [AgentResult(**r) for r in data.get("results", [])]

    @classmethod
    def register(
        cls,
        name: str,
        description: str,
        capabilities: List[str],
        endpoint: str,
        framework: str = "custom",
        auth_method: str = "api_key",
        version: str = "1.0.0",
        tags: List[str] = None,
        is_public: bool = True,
        pricing_per_call: float = None,
    ) -> "RegisteredAgent":
        """
        Register your agent with AgentRegistry.
        Returns agent_id and api_key. Store the api_key securely.

        Args:
            name: Unique name for your agent
            description: What your agent does
            capabilities: List of things your agent can do
            endpoint: URL where your agent receives requests
            framework: Framework used to build the agent
            auth_method: How callers authenticate with your agent
            version: Version of your agent
            tags: Optional tags for categorization
            is_public: Whether agent appears in public discovery
            pricing_per_call: Cost in USD per API call if any

        Returns:
            RegisteredAgent with agent_id and api_key

        Example:
            result = Registry.register(
                name="research-agent",
                description="Searches the web and returns cited summaries",
                capabilities=["web_search", "summarize"],
                endpoint="https://myagent.com/api",
            )
            print(result.agent_id)
            print(result.api_key)
        """
        payload = {
            "name": name,
            "description": description,
            "capabilities": capabilities,
            "endpoint": endpoint,
            "framework": framework,
            "auth_method": auth_method,
            "version": version,
            "tags": tags or [],
            "is_public": is_public,
        }
        if pricing_per_call is not None:
            payload["pricing_per_call"] = pricing_per_call

        with httpx.Client() as client:
            response = client.post(
                f"{cls._api_url}/agents/register",
                json=payload,
                timeout=10.0,
            )
            response.raise_for_status()
            data = response.json()

        return RegisteredAgent(**data)

    @classmethod
    async def health(cls, agent_id: str) -> dict:
        """
        Check the health of a registered agent.

        Args:
            agent_id: The agent ID to check

        Returns:
            Dict with status, latency_ms, and message
        """
        async with httpx.AsyncClient() as client:
            response = await client.get(
                f"{cls._api_url}/health/{agent_id}",
                timeout=10.0,
            )
            response.raise_for_status()
            return response.json()

    @classmethod
    async def get(cls, agent_id: str) -> Optional["AgentResult"]:
        """
        Get details of a specific agent by ID.

        Args:
            agent_id: The agent ID to retrieve

        Returns:
            AgentResult or None
        """
        async with httpx.AsyncClient() as client:
            response = await client.get(
                f"{cls._api_url}/agents/{agent_id}",
                timeout=10.0,
            )
            if response.status_code == 404:
                return None
            response.raise_for_status()
            return AgentResult(**response.json())
