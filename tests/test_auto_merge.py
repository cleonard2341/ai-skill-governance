"""Auto-merge stores one callable skill and records a string name."""

import json

from ai_skill_governance import SkillGraph, SkillRegistry
from ai_skill_governance.merger import MergeEngine
from ai_skill_governance.models import Skill


def test_merge_returns_skill_object():
    engine = MergeEngine()

    def greet(name):
        return f"Hello {name}"

    def welcome(name):
        return f"Welcome {name}"

    merged = engine.merge(
        Skill("greet", greet, "Sends a warm greeting to the user"),
        Skill("welcome", welcome, "Sends a warm greeting to the user"),
    )
    assert isinstance(merged, Skill)
    assert merged.name == "greet_welcome_merged"
    assert merged.func("Ada") == "Hello Ada | Welcome Ada"


def test_auto_merge_stores_and_calls_merged_skill(tmp_path):
    registry = SkillRegistry(default_threshold=0.75, merge_mode="auto")

    @registry.register(description="Sends a warm greeting to the user", tags=["talk"])
    def greet(name):
        return f"Hello {name}"

    @registry.register(description="Sends a warm greeting to the user", tags=["hello"])
    def welcome(name):
        return f"Welcome {name}"

    assert len(registry) == 1
    assert "greet" not in registry.skills
    assert "welcome" not in registry.skills

    merged_name, skill = next(iter(registry.skills.items()))
    assert merged_name == "greet_welcome_merged"
    assert skill.merged_from == ["greet", "welcome"]
    assert set(skill.tags) == {"talk", "hello"}
    assert skill.func("Ada") == "Hello Ada | Welcome Ada"
    assert welcome("Ada") == "Hello Ada | Welcome Ada"

    assert registry._history[-1]["into"] == merged_name
    assert isinstance(registry._history[-1]["into"], str)

    path = tmp_path / "skills.json"
    registry.save(path)
    payload = json.loads(path.read_text(encoding="utf-8"))
    assert payload["history"][0]["into"] == merged_name
    assert "greet_welcome_merged" in payload["skills"]

    overview = SkillGraph(registry).to_ascii()
    assert "greet_welcome_merged" in overview
    assert "merged from: greet, welcome" in overview


def test_auto_merge_does_not_trigger_below_threshold():
    registry = SkillRegistry(default_threshold=0.95, merge_mode="auto")

    @registry.register(description="Sends a warm greeting to the user")
    def greet(name):
        return f"Hello {name}"

    @registry.register(description="Sends a warm greeting to the user")
    def welcome(name):
        return f"Welcome {name}"

    assert set(registry.skills) == {"greet", "welcome"}
    assert registry._history == []


def test_auto_merge_skips_incompatible_signatures():
    registry = SkillRegistry(default_threshold=0.75, merge_mode="auto")

    @registry.register(description="Sends a warm greeting to the user")
    def greet(person):
        return f"Hello {person}"

    @registry.register(description="Sends a warm greeting to the user")
    def welcome(user_id, locale, channel):
        return f"Welcome {user_id}"

    assert set(registry.skills) == {"greet", "welcome"}
    assert "AUTO-MERGE SKIPPED" in registry.skills["welcome"].description
    assert registry._history == []


def test_auto_merge_force_overrides_incompatible_signatures():
    registry = SkillRegistry(default_threshold=0.75, merge_mode="auto")

    @registry.register(description="Sends a warm greeting to the user")
    def greet(person):
        return f"Hello {person}"

    @registry.register(description="Sends a warm greeting to the user", force=True)
    def welcome(user_id, locale, channel):
        return f"Welcome {user_id}"

    assert len(registry) == 1
    skill = next(iter(registry.skills.values()))
    assert skill.merged_from == ["greet", "welcome"]
    assert skill.func("Ada") == "Hello Ada"
