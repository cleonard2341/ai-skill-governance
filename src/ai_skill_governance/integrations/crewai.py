"""
CrewAI Integration for AI Skill Governance (v0.2.0)

Basic wrapper for CrewAI agents.
"""

from typing import List, Callable, Optional
from ..registry import SkillRegistry


class CrewAISkillGovernor:
    """
    Governance layer for CrewAI agents.
    Helps manage and merge agent tools/skills.
    """

    def __init__(self, threshold: float = 0.75, merge_mode: str = "suggest"):
        self.registry = SkillRegistry(default_threshold=threshold, merge_mode=merge_mode)

    def register_skill(self, name: str, func: Callable, description: str = ""):
        """Register a CrewAI skill/tool."""
        self.registry.register(name=name, description=description)(func)

    def suggest_merges(self):
        return self.registry.suggest_merges()

    def get_governed_skills(self):
        return list(self.registry.skills.values())

    def get_status(self):
        return self.registry.get_status()