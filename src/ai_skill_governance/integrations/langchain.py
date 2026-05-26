"""
LangChain Integration for AI Skill Governance (v0.2.0)

Usage:
    from langchain.tools import tool
    from ai_skill_governance.integrations.langchain import LangChainSkillGovernor

    governor = LangChainSkillGovernor()

    @governor.register_tool
    @tool
    def greet(name: str):
        return f"Hello {name}"

    # Then use governor.get_tools() in your LangChain agent
"""

from typing import List, Callable, Optional
from ..registry import SkillRegistry


class LangChainSkillGovernor:
    """
    Wraps LangChain tools with intelligent skill governance.
    Automatically detects and suggests merges for similar tools.
    """

    def __init__(self, threshold: float = 0.75):
        self.registry = SkillRegistry(default_threshold=threshold)
        self._tools = []

    def register_tool(self, func: Optional[Callable] = None, description: str = ""):
        """Decorator to register a LangChain tool with governance."""
        def decorator(f: Callable):
            desc = description or (f.__doc__ or f.__name__)
            self.registry.register(description=desc)(f)
            self._tools.append(f)
            return f
        
        if func is not None:
            return decorator(func)
        return decorator

    def get_tools(self) -> List[Callable]:
        """Return governed tools (with merges applied if in auto mode)."""
        return self._tools

    def suggest_merges(self):
        """Get merge suggestions for current tools."""
        return self.registry.suggest_merges()

    def perform_merge(self, tool1_name: str, tool2_name: str):
        """Explicitly merge two tools."""
        return self.registry.perform_merge(tool1_name, tool2_name)

    def get_status(self):
        return self.registry.get_status()