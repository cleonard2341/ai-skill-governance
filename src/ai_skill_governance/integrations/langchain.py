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

from typing import Callable, List, Optional

from ..registry import SkillRegistry


class LangChainSkillGovernor:
    """
    Wraps LangChain tools with intelligent skill governance.
    Automatically detects and suggests merges for similar tools.
    """

    def __init__(self, threshold: float = 0.75, merge_mode: str = "suggest"):
        self.registry = SkillRegistry(default_threshold=threshold, merge_mode=merge_mode)

    def register_tool(self, func: Optional[Callable] = None, description: str = ""):
        """Decorator to register a LangChain tool with governance."""

        def decorator(f: Callable):
            desc = description or (getattr(f, "__doc__", None) or f.__name__)
            self.registry.register(description=desc)(f)
            return f

        if func is not None:
            return decorator(func)
        return decorator

    def get_tools(self) -> List[Callable]:
        """Return the tools currently in the registry, including merges."""
        return [skill.func for skill in self.registry.skills.values()]

    def suggest_merges(self):
        """Get merge suggestions for current tools."""
        return self.registry.suggest_merges()

    def perform_merge(
        self,
        tool1_name: str,
        tool2_name: str,
        new_name: Optional[str] = None,
        force: bool = False,
    ) -> str:
        """Explicitly merge two tools and return the merged skill name."""
        return self.registry.perform_merge(tool1_name, tool2_name, new_name=new_name, force=force)

    def get_status(self):
        return self.registry.get_status()
