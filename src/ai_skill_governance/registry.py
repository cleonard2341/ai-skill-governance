"""
Skill Registry — Central store with intelligent merging support.
"""

from __future__ import annotations

import inspect
import json
import logging
from datetime import datetime
from pathlib import Path
from typing import Any, Callable, Dict, List, Optional, Union

from .merger import MergeEngine, plain_description
from .models import Skill
from .semantic_similarity import calculate_semantic_similarity, is_semantic_available
from .similarity import calculate_similarity

logger = logging.getLogger(__name__)


def _metadata_placeholder(name: str, parameters: Optional[List[dict]] = None) -> Callable:
    """Build a callable that preserves a saved signature but has no behavior."""

    def _unavailable(*args: Any, **kwargs: Any) -> Any:
        raise RuntimeError(
            f"Skill '{name}' was loaded from registry metadata only. "
            "Re-register the original function before calling it."
        )

    _unavailable.__name__ = name
    _unavailable.__qualname__ = name
    _unavailable._metadata_only = True  # type: ignore[attr-defined]

    if parameters:
        try:
            signature = inspect.Signature(
                parameters=[
                    inspect.Parameter(
                        item["name"],
                        getattr(inspect.Parameter, item.get("kind", "POSITIONAL_OR_KEYWORD")),
                    )
                    for item in parameters
                ]
            )
        except (AttributeError, KeyError, TypeError, ValueError):
            signature = None
        if signature is not None:
            _unavailable.__signature__ = signature  # type: ignore[attr-defined]
    return _unavailable


def _signature_parameters(func: Callable) -> List[dict]:
    try:
        signature = inspect.signature(func)
    except (TypeError, ValueError):
        return []
    return [{"name": param.name, "kind": param.kind.name} for param in signature.parameters.values()]


class SkillRegistry:
    """
    Central registry for AI skills with built-in similarity detection and merging.
    """

    def __init__(self, default_threshold: float = 0.75, merge_mode: str = "suggest"):
        self.skills: Dict[str, Skill] = {}
        self.default_threshold = default_threshold
        self.merge_mode = merge_mode  # "suggest" or "auto"
        self.merge_engine = MergeEngine()
        self._history: List[Dict] = []

    @staticmethod
    def _comparison_text(name: str, description: str) -> str:
        """Text used for similarity, without governance annotations."""
        return f"{name} {plain_description(description)}".strip()

    def _best_match(self, skill_name: str, description: str) -> Optional[tuple]:
        """Return ``(existing_name, score)`` for the closest other skill, if any."""
        query = self._comparison_text(skill_name, description)
        best_name = None
        best_score = 0.0
        for existing in self.skills.values():
            if existing.name == skill_name:
                continue
            score = calculate_similarity(
                query,
                self._comparison_text(existing.name, existing.description),
            )
            if score >= self.default_threshold and score > best_score:
                best_score = score
                best_name = existing.name
        if best_name is None:
            return None
        return best_name, best_score

    def _store_merged(self, merged: Skill, *replaced: str) -> str:
        """Replace ``replaced`` skills with ``merged``, avoiding name collisions."""
        for old in replaced:
            self.skills.pop(old, None)
        name = merged.name
        if name in self.skills:
            suffix = 2
            while f"{merged.name}_{suffix}" in self.skills:
                suffix += 1
            name = f"{merged.name}_{suffix}"
            merged.name = name
            merged.func.__name__ = name
            merged.func.__qualname__ = name
        self.skills[name] = merged
        return name

    def register(
        self,
        name: Optional[str] = None,
        description: str = "",
        tags: Optional[List[str]] = None,
        force: bool = False,
    ):
        """Decorator to register a skill.

        In ``auto`` mode, a similar existing skill is replaced by one merged
        skill. Pass ``force=True`` to auto-merge even when signatures differ.
        Re-registering a metadata-only skill (after ``load``) restores its callable.
        """

        def decorator(func: Callable) -> Callable:
            skill_name = name or func.__name__
            desc = description or (func.__doc__ or "").strip()

            if skill_name in self.skills and getattr(self.skills[skill_name].func, "_metadata_only", False):
                existing = self.skills[skill_name]
                existing.func = func
                if description:
                    existing.description = description
                elif not existing.description:
                    existing.description = (func.__doc__ or "").strip()
                if tags is not None:
                    existing.tags = list(tags)
                return func

            skill = Skill(
                name=skill_name,
                func=func,
                description=desc,
                tags=list(tags or []),
            )

            match = self._best_match(skill_name, desc) if self.skills else None
            if match:
                existing_name, score = match
                if self.merge_mode == "auto":
                    existing_skill = self.skills[existing_name]
                    if force or self.merge_engine.are_signatures_compatible(existing_skill, skill):
                        merged_skill = self.merge_engine.merge(
                            existing_skill,
                            skill,
                            force=force,
                        )
                        self.skills.pop(skill_name, None)
                        stored_name = self._store_merged(merged_skill, existing_name)
                        self._log_merge(existing_name, skill_name, stored_name, score)
                        return merged_skill.func
                    skill.description += (
                        f" [AUTO-MERGE SKIPPED with '{existing_name}' "
                        f"(incompatible signatures, score={score:.2f})]"
                    )
                else:
                    # Suggest mode — still register but flag for later merge
                    skill.description += (
                        f" [SUGGESTED MERGE with '{existing_name}' (score={score:.2f})]"
                    )

            self.skills[skill_name] = skill
            return func

        return decorator

    def suggest_merges(self, threshold: Optional[float] = None, method: str = "auto") -> List[Dict]:
        """Return list of suggested merges without performing them.

        Args:
            threshold: Similarity threshold
            method: 'auto' (use semantic if available), 'semantic', 'hybrid', or 'fuzzy'
        """
        threshold = threshold or self.default_threshold
        suggestions = []
        names = list(self.skills.keys())

        use_semantic = (method == "auto" and is_semantic_available()) or method == "semantic"
        reported_method = "semantic" if use_semantic else (method if method != "auto" else "hybrid")

        for i, name1 in enumerate(names):
            for name2 in names[i + 1 :]:
                skill1 = self.skills[name1]
                skill2 = self.skills[name2]
                text1 = self._comparison_text(name1, skill1.description)
                text2 = self._comparison_text(name2, skill2.description)

                if use_semantic:
                    score = calculate_semantic_similarity(text1, text2)
                else:
                    score = calculate_similarity(
                        text1,
                        text2,
                        method=method if method != "auto" else "hybrid",
                    )

                if score >= threshold:
                    suggestions.append(
                        {
                            "skill1": name1,
                            "skill2": name2,
                            "similarity": round(score, 3),
                            "method": reported_method,
                            "suggested_name": self.merge_engine.suggest_merged_name(name1, name2),
                        }
                    )
        return suggestions

    def perform_merge(
        self,
        skill1: str,
        skill2: str,
        new_name: Optional[str] = None,
        force: bool = False,
    ) -> str:
        """Explicitly merge two skills. Returns the stored merged skill name.

        Pass ``force=True`` to merge skills whose signatures are incompatible.
        """
        if skill1 not in self.skills or skill2 not in self.skills:
            raise ValueError("Both skills must exist in registry")
        if skill1 == skill2:
            raise ValueError(f"Cannot merge skill '{skill1}' with itself")

        merged_skill = self.merge_engine.merge(
            self.skills[skill1],
            self.skills[skill2],
            new_name,
            force=force,
        )
        stored_name = self._store_merged(merged_skill, skill1, skill2)
        self._log_merge(skill1, skill2, stored_name, 1.0)
        return stored_name

    def add_metadata_skill(
        self,
        name: str,
        description: str = "",
        tags: Optional[List[str]] = None,
    ) -> str:
        """Register a skill from name and description only.

        The stored callable raises until a real function is re-registered.
        Used by the CLI and by registry files, which cannot persist function bodies.
        """
        self.register(name=name, description=description, tags=tags)(_metadata_placeholder(name))
        return name

    def get_status(self) -> Dict:
        """Return current governance status."""
        return {
            "total_skills": len(self.skills),
            "suggested_merges": len(self.suggest_merges()),
            "threshold": self.default_threshold,
            "mode": self.merge_mode,
            "skills": {
                name: {
                    "description": s.description[:80] + "..." if len(s.description) > 80 else s.description,
                    "tags": s.tags,
                    "created": s.created_at.isoformat(),
                }
                for name, s in self.skills.items()
            },
        }

    def _log_merge(self, old1: str, old2: str, new: str, score: float):
        self._history.append(
            {
                "timestamp": datetime.now().isoformat(),
                "merged": [old1, old2],
                "into": new,
                "similarity": score,
            }
        )

    def __len__(self):
        return len(self.skills)

    def __repr__(self):
        return f"<SkillRegistry skills={len(self)} threshold={self.default_threshold}>"

    def save(self, path: Union[str, Path] = "skills.json"):
        """Save skill metadata to JSON. Function bodies are not serialized."""
        from . import __version__

        data = {
            "version": __version__,
            "threshold": self.default_threshold,
            "merge_mode": self.merge_mode,
            "skills": {
                name: {
                    "description": s.description,
                    "tags": s.tags,
                    "created_at": s.created_at.isoformat(),
                    "merged_from": s.merged_from,
                    "parameters": _signature_parameters(s.func),
                }
                for name, s in self.skills.items()
            },
            "history": self._history,
        }
        Path(path).write_text(json.dumps(data, indent=2), encoding="utf-8")
        return path

    def load(self, path: Union[str, Path] = "skills.json") -> bool:
        """Load skill metadata from JSON.

        Callables are restored as placeholders that raise ``RuntimeError`` until
        the original function is re-registered under the same name. Live
        functions already in this registry are kept. Returns ``False`` when
        the file does not exist.
        """
        registry_path = Path(path)
        if not registry_path.exists():
            return False

        data = json.loads(registry_path.read_text(encoding="utf-8"))
        if not isinstance(data, dict):
            raise ValueError(f"Invalid registry file: {registry_path}")

        skills_data = data.get("skills", {})
        if not isinstance(skills_data, dict):
            raise ValueError(f"Invalid registry file: {registry_path}")

        self.default_threshold = data.get("threshold", self.default_threshold)
        self.merge_mode = data.get("merge_mode", self.merge_mode)
        self._history = list(data.get("history", []))

        loaded: Dict[str, Skill] = {}
        for name, meta in skills_data.items():
            if not isinstance(meta, dict):
                continue
            if name in self.skills and not getattr(self.skills[name].func, "_metadata_only", False):
                live = self.skills[name]
                live.tags = list(meta.get("tags", live.tags))
                live.merged_from = list(meta.get("merged_from", live.merged_from))
                if not live.description:
                    live.description = meta.get("description", "")
                loaded[name] = live
                continue

            created_raw = meta.get("created_at")
            try:
                created_at = datetime.fromisoformat(created_raw) if created_raw else datetime.now()
            except (TypeError, ValueError):
                created_at = datetime.now()

            loaded[name] = Skill(
                name=name,
                func=_metadata_placeholder(name, meta.get("parameters") or []),
                description=meta.get("description", ""),
                tags=list(meta.get("tags") or []),
                created_at=created_at,
                merged_from=list(meta.get("merged_from") or []),
            )
        self.skills = loaded

        logger.info(
            "Loaded %d skill records from %s (callables must be re-registered before use)",
            len(skills_data),
            registry_path,
        )
        return True

    def register_safe(
        self,
        name: Optional[str] = None,
        description: str = "",
        tags: Optional[List[str]] = None,
        force: bool = False,
    ):
        """Decorator that prevents duplicate registration.

        Pass ``force=True`` to replace a skill that is already registered.
        """

        def decorator(func: Callable) -> Callable:
            skill_name = name or func.__name__
            if skill_name in self.skills:
                if not force:
                    raise ValueError(
                        f"Skill '{skill_name}' already registered. Pass force=True to override."
                    )
                # Replace this name in place. Do not auto-merge the replacement away.
                current = self.skills[skill_name]
                current.func = func
                current.description = description or (func.__doc__ or "").strip()
                if tags is not None:
                    current.tags = list(tags)
                return func
            return self.register(name, description, tags)(func)

        return decorator

    def mark_safe_to_merge(self, func: Callable) -> Callable:
        """Decorator to explicitly mark a skill as safe for merging (future use)."""
        func._safe_to_merge = True  # type: ignore[attr-defined]
        return func
