"""Registry save/load restores metadata and keeps live callables."""

import inspect
import json

import pytest

from ai_skill_governance import SkillRegistry


def test_save_load_round_trip(tmp_path):
    registry = SkillRegistry(default_threshold=0.7, merge_mode="suggest")

    @registry.register(description="Sends a warm greeting to the user", tags=["talk"])
    def greet(name, punctuation="!"):
        return f"Hello {name}{punctuation}"

    @registry.register(description="Sends a warm greeting to the user", tags=["talk"])
    def welcome(name, punctuation="!"):
        return f"Welcome {name}{punctuation}"

    merged_name = registry.perform_merge("greet", "welcome")
    path = tmp_path / "skills.json"
    assert registry.save(path) == path

    payload = json.loads(path.read_text(encoding="utf-8"))
    assert payload["version"]
    assert payload["threshold"] == 0.7
    assert payload["merge_mode"] == "suggest"
    assert payload["skills"][merged_name]["merged_from"] == ["greet", "welcome"]
    assert payload["history"][0]["into"] == merged_name

    restored = SkillRegistry()
    assert restored.load(path) is True
    assert restored.default_threshold == 0.7
    assert restored.merge_mode == "suggest"
    assert list(restored.skills) == [merged_name]
    assert restored.skills[merged_name].tags == ["talk"]
    assert restored.skills[merged_name].merged_from == ["greet", "welcome"]
    assert restored._history[0]["into"] == merged_name
    assert [param["name"] for param in payload["skills"][merged_name]["parameters"]] == [
        "args",
        "kwargs",
    ]

    with pytest.raises(RuntimeError, match="Re-register"):
        restored.skills[merged_name].func("Ada")


def test_load_missing_file_leaves_registry_unchanged(tmp_path):
    registry = SkillRegistry()

    @registry.register(description="Sends a warm greeting")
    def greet(name):
        return f"Hi {name}"

    assert registry.load(tmp_path / "missing.json") is False
    assert registry.skills["greet"].func("Ada") == "Hi Ada"


def test_load_preserves_live_function_and_reregister_replaces_placeholder(tmp_path):
    registry = SkillRegistry(default_threshold=0.99)

    @registry.register(description="Sends a warm greeting to the user", tags=["talk"])
    def greet(name):
        return f"live {name}"

    path = tmp_path / "skills.json"
    registry.save(path)
    payload = json.loads(path.read_text(encoding="utf-8"))
    payload["skills"]["greet"]["tags"] = ["edited"]
    payload["skills"]["other"] = {
        "description": "Calculate a quarterly tax payment",
        "tags": ["money"],
        "created_at": payload["skills"]["greet"]["created_at"],
        "merged_from": [],
        "parameters": [{"name": "amount", "kind": "POSITIONAL_OR_KEYWORD"}],
    }
    path.write_text(json.dumps(payload), encoding="utf-8")

    assert registry.load(path) is True
    assert registry.skills["greet"].func("Ada") == "live Ada"
    assert registry.skills["greet"].tags == ["edited"]

    signature = inspect.signature(registry.skills["other"].func)
    assert list(signature.parameters) == ["amount"]
    with pytest.raises(RuntimeError, match="Re-register"):
        registry.skills["other"].func(10)

    @registry.register(description="Calculate a quarterly tax payment")
    def other(amount):
        return amount * 2

    assert other(10) == 20
    assert registry.skills["other"].func(10) == 20
    assert registry.skills["other"].tags == ["money"]
    assert "greet" in registry.skills


def test_invalid_registry_file_raises(tmp_path):
    path = tmp_path / "bad.json"
    path.write_text("[]", encoding="utf-8")
    registry = SkillRegistry()
    with pytest.raises(ValueError, match="Invalid registry"):
        registry.load(path)
