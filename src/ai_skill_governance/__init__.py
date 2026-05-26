"""
AI Skill Governance
Intelligent merging of similar AI capabilities to prevent skill bloat.
"""

from .registry import SkillRegistry
from .merger import MergeEngine
from .models import Skill
from .semantic_similarity import calculate_semantic_similarity, is_semantic_available
from .visualization import SkillGraph

__version__ = "0.3.0"  # Visualization layer + Phase 3 completion
__all__ = ["SkillRegistry", "MergeEngine", "Skill", "calculate_semantic_similarity", "is_semantic_available", "SkillGraph"]