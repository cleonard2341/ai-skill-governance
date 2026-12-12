"""
Advanced Merge Engine — intelligently combines similar skills.
"""

import functools
import inspect
import logging
from typing import Any, Callable, Optional

from .models import Skill

logger = logging.getLogger(__name__)

# Appended by SkillRegistry.register(); not part of the author's description.
DESCRIPTION_ANNOTATION_MARKERS = (" [SUGGESTED MERGE", " [AUTO-MERGE SKIPPED")


def plain_description(text: str) -> str:
    """Drop governance annotations so they are not merged into new text."""
    cleaned = text or ""
    for marker in DESCRIPTION_ANNOTATION_MARKERS:
        index = cleaned.find(marker)
        if index != -1:
            cleaned = cleaned[:index]
    return cleaned.strip()


class MergeEngine:
    """Handles creation of merged skills with combined functionality."""

    def suggest_merged_name(self, name1: str, name2: str) -> str:
        """Generate a sensible merged name."""
        # Simple heuristic: take common prefix or combine
        if name1.startswith(name2) or name2.startswith(name1):
            return max(name1, name2, key=len)

        # Take first part of each
        parts1 = name1.split("_")
        parts2 = name2.split("_")
        common = [p for p in parts1 if p in parts2]
        if common:
            return "_".join(common) + "_merged"
        return f"{name1}_{name2}_merged"

    def are_signatures_compatible(self, skill1: Skill, skill2: Skill) -> bool:
        """Check if two skills have reasonably compatible signatures."""
        sig1 = inspect.signature(skill1.func)
        sig2 = inspect.signature(skill2.func)

        params1 = list(sig1.parameters.keys())
        params2 = list(sig2.parameters.keys())

        # Basic compatibility: same number of params OR significant name overlap
        if len(params1) == len(params2):
            return True
        overlap = len(set(params1) & set(params2))
        return overlap >= min(len(params1), len(params2)) * 0.6  # 60% name overlap

    def merge(
        self,
        skill1: Skill,
        skill2: Skill,
        new_name: Optional[str] = None,
        force: bool = False,
    ) -> Skill:
        """
        Create a merged skill that combines both capabilities.

        Returns the merged ``Skill``. The primary callable's exceptions
        propagate. If the secondary callable fails, the error is logged and
        the primary result is returned.

        Pass ``force=True`` to merge skills whose signatures are incompatible.
        """
        if not force and not self.are_signatures_compatible(skill1, skill2):
            raise ValueError(
                f"Skills '{skill1.name}' and '{skill2.name}' have incompatible signatures. "
                "Merging is not recommended. Pass force=True to override."
            )

        merged_name = new_name or self.suggest_merged_name(skill1.name, skill2.name)

        # Combine descriptions intelligently
        combined_desc = (
            f"Merged skill combining '{skill1.name}' and '{skill2.name}'.\n\n"
            f"Original 1: {plain_description(skill1.description)}\n"
            f"Original 2: {plain_description(skill2.description)}\n\n"
            "This merged capability preserves the intent of both skills."
        )

        compatible = self.are_signatures_compatible(skill1, skill2)

        def merged_func(*args, **kwargs) -> Any:
            """Dynamically merged skill wrapper."""
            try:
                result1 = skill1.func(*args, **kwargs)
            except Exception as exc:
                logger.error(
                    "Merged skill %r: primary skill %r failed: %s",
                    merged_name,
                    skill1.name,
                    exc,
                    exc_info=True,
                )
                raise

            if not compatible:
                return result1

            try:
                result2 = skill2.func(*args, **kwargs)
            except Exception as exc:
                logger.error(
                    "Merged skill %r: secondary skill %r failed: %s. "
                    "Returning the primary result.",
                    merged_name,
                    skill2.name,
                    exc,
                    exc_info=True,
                )
                return result1

            if isinstance(result1, str) and isinstance(result2, str):
                return f"{result1} | {result2}"
            if isinstance(result1, dict) and isinstance(result2, dict):
                return {**result1, **result2}
            return (result1, result2)

        merged_func.__name__ = merged_name
        merged_func.__doc__ = combined_desc
        merged_func.__qualname__ = merged_name

        return Skill(
            name=merged_name,
            func=merged_func,
            description=combined_desc,
            tags=list(set(skill1.tags + skill2.tags)),
            merged_from=[skill1.name, skill2.name],
        )

    def create_combined_wrapper(self, func1: Callable, func2: Callable) -> Callable:
        """Create a wrapper that calls both functions.

        Exceptions from ``func1`` propagate. Exceptions from ``func2`` are
        logged and the primary result is returned.
        """

        @functools.wraps(func1)
        def wrapper(*args, **kwargs):
            res1 = func1(*args, **kwargs)
            try:
                res2 = func2(*args, **kwargs)
            except Exception as exc:
                logger.error(
                    "Combined wrapper: secondary callable %r failed: %s. "
                    "Returning the primary result.",
                    getattr(func2, "__name__", repr(func2)),
                    exc,
                    exc_info=True,
                )
                return res1
            if isinstance(res1, str) and isinstance(res2, str):
                return res1 + " " + res2
            return (res1, res2)

        return wrapper
