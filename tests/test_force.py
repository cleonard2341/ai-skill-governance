"""force=True is a real parameter on the APIs that mention it."""

import inspect

import pytest

from ai_skill_governance import SkillRegistry
from ai_skill_governance.merger import MergeEngine
from ai_skill_governance.models import Skill


def _incompatible_pair():
    def left(alpha, beta):
        return "left"

    def right(one, two, three):
        return "right"

    return (
        Skill("left", left, "Sends a warm greeting to the user"),
        Skill("right", right, "Sends a warm greeting to the user"),
    )


def test_merge_and_register_safe_accept_force():
    assert "force" in inspect.signature(MergeEngine.merge).parameters
    assert "force" in inspect.signature(SkillRegistry.perform_merge).parameters
    assert "force" in inspect.signature(SkillRegistry.register_safe).parameters


def test_merge_error_mentions_force_and_force_overrides():
    engine = MergeEngine()
    left, right = _incompatible_pair()

    with pytest.raises(ValueError, match=r"force=True"):
        engine.merge(left, right)

    merged = engine.merge(left, right, force=True)
    assert isinstance(merged, Skill)
    assert merged.func(1, 2) == "left"


def test_perform_merge_force_overrides_incompatible_signatures():
    registry = SkillRegistry()

    @registry.register(description="Sends a warm greeting to the user")
    def left(alpha, beta):
        return "left"

    @registry.register(description="Calculate a quarterly tax payment")
    def right(one, two, three):
        return "right"

    with pytest.raises(ValueError, match=r"force=True"):
        registry.perform_merge("left", "right")

    merged_name = registry.perform_merge("left", "right", force=True)
    assert merged_name in registry.skills
    assert registry.skills[merged_name].func(1, 2) == "left"
    assert "left" not in registry.skills
    assert "right" not in registry.skills


def test_register_safe_duplicate_and_force_override():
    registry = SkillRegistry()

    @registry.register_safe(description="first")
    def greet():
        return "hi"

    with pytest.raises(ValueError, match=r"force=True"):
        @registry.register_safe(description="second")
        def greet():
            return "yo"

    @registry.register_safe(description="replacement", force=True)
    def greet():
        return "hello"

    assert registry.skills["greet"].func() == "hello"
    assert registry.skills["greet"].description == "replacement"
    assert len(registry) == 1


def test_perform_merge_rejects_missing_and_self_merge():
    registry = SkillRegistry()

    @registry.register(description="only skill")
    def greet(name):
        return name

    with pytest.raises(ValueError, match="Both skills must exist"):
        registry.perform_merge("greet", "missing")

    with pytest.raises(ValueError, match="itself"):
        registry.perform_merge("greet", "greet")
