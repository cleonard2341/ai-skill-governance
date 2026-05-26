"""Data models for AI Skill Governance."""

from __future__ import annotations
from dataclasses import dataclass, field
from datetime import datetime
from typing import Callable, List


@dataclass
class Skill:
    name: str
    func: Callable
    description: str = ""
    tags: List[str] = field(default_factory=list)
    created_at: datetime = field(default_factory=datetime.now)
    merged_from: List[str] = field(default_factory=list)
