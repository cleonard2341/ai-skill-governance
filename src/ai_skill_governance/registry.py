"""
Skill Registry — Central store with intelligent merging support.
"""

from __future__ import annotations
import functools
import inspect
import json
from dataclasses import dataclass, field
from datetime import datetime
from pathlib import Path
from typing import Any, Callable, Dict, List, Optional, Union

from .similarity import calculate_similarity, get_best_match
from .merger import MergeEngine
from .models import Skill
from .semantic_similarity import is_semantic_available, calculate_semantic_similarity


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

    def register(
        self,
        name: Optional[str] = None,
        description: str = "",
        tags: Optional[List[str]] = None,
    ):
        """Decorator to register a skill."""
        def decorator(func: Callable) -> Callable:
            skill_name = name or func.__name__
            desc = description or (func.__doc__ or "").strip()
            
            skill = Skill(
                name=skill_name,
                func=func,
                description=desc,
                tags=tags or []
            )
            
            # Check for similar existing skills
            if self.skills:
                existing_names = [s.name for s in self.skills.values()]
                match = get_best_match(
                    f"{skill_name} {desc}",
                    existing_names,
                    threshold=self.default_threshold
                )
                
                if match:
                    existing_name, score = match
                    if self.merge_mode == "auto":
                        merged_name = self.merge_engine.merge(
                            self.skills[existing_name], skill
                        )
                        self._log_merge(existing_name, skill_name, merged_name, score)
                        return self.skills[merged_name].func
                    else:
                        # Suggest mode — still register but flag for later merge
                        skill.description += f" [SUGGESTED MERGE with '{existing_name}' (score={score:.2f})]"
            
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
        
        for i, name1 in enumerate(names):
            for name2 in names[i+1:]:
                skill1 = self.skills[name1]
                skill2 = self.skills[name2]
                
                if use_semantic:
                    score = calculate_semantic_similarity(
                        f"{name1} {skill1.description}",
                        f"{name2} {skill2.description}"
                    )
                else:
                    score = calculate_similarity(
                        f"{name1} {skill1.description}",
                        f"{name2} {skill2.description}",
                        method=method if method != "auto" else "hybrid"
                    )
                
                if score >= threshold:
                    suggestions.append({
                        "skill1": name1,
                        "skill2": name2,
                        "similarity": round(score, 3),
                        "method": "semantic" if use_semantic else "hybrid",
                        "suggested_name": self.merge_engine.suggest_merged_name(name1, name2)
                    })
        return suggestions

    def perform_merge(self, skill1: str, skill2: str, new_name: Optional[str] = None) -> str:
        """Explicitly merge two skills."""
        if skill1 not in self.skills or skill2 not in self.skills:
            raise ValueError("Both skills must exist in registry")
        
        merged_skill = self.merge_engine.merge(
            self.skills[skill1], self.skills[skill2], new_name
        )
        
        # Remove old skills and add merged one
        del self.skills[skill1]
        del self.skills[skill2]
        self.skills[merged_skill.name] = merged_skill
        
        self._log_merge(skill1, skill2, merged_skill.name, 1.0)
        return merged_skill.name

    def get_status(self) -> Dict:
        """Return current governance status."""
        return {
            "total_skills": len(self.skills),
            "suggested_merges": len(self.suggest_merges()),
            "threshold": self.default_threshold,
            "mode": self.merge_mode,
            "skills": {name: {
                "description": s.description[:80] + "..." if len(s.description) > 80 else s.description,
                "tags": s.tags,
                "created": s.created_at.isoformat()
            } for name, s in self.skills.items()}
        }

    def _log_merge(self, old1: str, old2: str, new: str, score: float):
        self._history.append({
            "timestamp": datetime.now().isoformat(),
            "merged": [old1, old2],
            "into": new,
            "similarity": score
        })

    def __len__(self):
        return len(self.skills)

    def __repr__(self):
        return f"<SkillRegistry skills={len(self)} threshold={self.default_threshold}>"

    # === Persistence (v0.1.1 feature) ===
    def save(self, path: Union[str, Path] = "skills.json"):
        """Save current skills metadata to JSON (functions cannot be serialized)."""
        data = {
            "version": "0.1.1",
            "threshold": self.default_threshold,
            "merge_mode": self.merge_mode,
            "skills": {
                name: {
                    "description": s.description,
                    "tags": s.tags,
                    "created_at": s.created_at.isoformat(),
                    "merged_from": s.merged_from
                }
                for name, s in self.skills.items()
            },
            "history": self._history
        }
        Path(path).write_text(json.dumps(data, indent=2))
        return path

    def load(self, path: Union[str, Path] = "skills.json"):
        """Load skill metadata from JSON. Note: actual functions must be re-registered."""
        if not Path(path).exists():
            return False
        data = json.loads(Path(path).read_text())
        self.default_threshold = data.get("threshold", 0.75)
        self.merge_mode = data.get("merge_mode", "suggest")
        self._history = data.get("history", [])
        # Note: functions are not restored — this is metadata only
        print(f"Loaded {len(data.get('skills', {}))} skill records (functions must be re-registered)")
        return True

    # === Safety & Duplicate Prevention ===
    def register_safe(self, name: Optional[str] = None, description: str = "", tags: Optional[List[str]] = None):
        """Decorator that prevents duplicate registration."""
        def decorator(func: Callable) -> Callable:
            skill_name = name or func.__name__
            if skill_name in self.skills:
                raise ValueError(f"Skill '{skill_name}' already registered. Use force=True to override.")
            return self.register(name, description, tags)(func)
        return decorator

    def mark_safe_to_merge(self, func: Callable) -> Callable:
        """Decorator to explicitly mark a skill as safe for merging (future use)."""
        func._safe_to_merge = True
        return func