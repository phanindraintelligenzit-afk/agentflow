from typing import Dict, Any
from app.agents import (
    build_order_to_cash_graph,
    build_reconciliation_graph,
    build_sim_lifecycle_graph,
    build_dms_integration_graph,
    build_cross_system_sync_graph,
    AGENT_REGISTRY
)
from langgraph.checkpoint.postgres.aio import AsyncPostgresSaver
from langgraph.graph import CompiledStateGraph
import asyncio


class AgentRegistry:
    """Registry for managing and executing LangGraph agents"""
    
    def __init__(self, checkpointer_url: str = None):
        self.checkpointer_url = checkpointer_url
        self._graphs: Dict[str, CompiledStateGraph] = {}
        self._checkpointer = None
    
    async def initialize(self):
        """Initialize all agent graphs"""
        for key, config in AGENT_REGISTRY.items():
            self._graphs[key] = config["graph_builder"]()
        
        # Initialize PostgreSQL checkpointer if URL provided
        if self.checkpointer_url:
            self._checkpointer = AsyncPostgresSaver.from_conn_string(self.checkpointer_url)
            await self._checkpointer.setup()
    
    def get_graph(self, agent_key: str) -> CompiledStateGraph:
        """Get compiled graph for agent"""
        if agent_key not in self._graphs:
            raise ValueError(f"Agent '{agent_key}' not found in registry")
        return self._graphs[agent_key]
    
    def list_agents(self) -> Dict[str, Dict[str, Any]]:
        """List all registered agents with metadata"""
        return {
            key: {
                "name": config["name"],
                "slug": config["slug"],
                "category": config["category"],
                "description": config["description"],
                "icon": config["icon"],
                "tags": config["tags"],
                "difficulty": config["difficulty"],
                "estimated_setup_time": config["estimated_setup_time"],
                "requirements": config["requirements"],
                "config_schema": config["config_schema"]
            }
            for key, config in AGENT_REGISTRY.items()
        }
    
    async def execute(
        self,
        agent_key: str,
        input_data: Dict[str, Any],
        config: Dict[str, Any] = None,
        thread_id: str = None
    ) -> Dict[str, Any]:
        """Execute an agent graph"""
        graph = self.get_graph(agent_key)
        
        run_config = {"configurable": {"thread_id": thread_id or f"run-{agent_key}-{asyncio.current_task().get_name()}"}}
        if config:
            run_config["configurable"].update(config)
        
        result = await graph.ainvoke(input_data, config=run_config)
        return result
    
    async def stream(
        self,
        agent_key: str,
        input_data: Dict[str, Any],
        config: Dict[str, Any] = None,
        thread_id: str = None
    ):
        """Stream execution events"""
        graph = self.get_graph(agent_key)
        
        run_config = {"configurable": {"thread_id": thread_id or f"run-{agent_key}-{asyncio.current_task().get_name()}"}}
        if config:
            run_config["configurable"].update(config)
        
        async for event in graph.astream(input_data, config=run_config, stream_mode="values"):
            yield event
    
    async def get_state(self, agent_key: str, thread_id: str) -> Dict[str, Any]:
        """Get current state of a running execution"""
        graph = self.get_graph(agent_key)
        config = {"configurable": {"thread_id": thread_id}}
        state = await graph.aget_state(config)
        return state.values if state else {}
    
    async def update_state(self, agent_key: str, thread_id: str, values: Dict[str, Any]) -> Dict[str, Any]:
        """Update state (e.g., for human-in-the-loop responses)"""
        graph = self.get_graph(agent_key)
        config = {"configurable": {"thread_id": thread_id}}
        await graph.aupdate_state(config, values)
        state = await graph.aget_state(config)
        return state.values if state else {}


# Global registry instance
agent_registry = AgentRegistry()