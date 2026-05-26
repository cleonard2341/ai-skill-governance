import pytest
from ai_skill_governance import SkillRegistry


def test_basic_registration():
    registry = SkillRegistry()
    
    @registry.register(description="Test greeting")
    def greet(name):
        return f"Hi {name}"
    
    assert len(registry) == 1
    assert "greet" in registry.skills


def test_suggest_merge():
    registry = SkillRegistry(default_threshold=0.6)
    
    @registry.register(description="Sends a warm greeting to the user")
    def greet(name): return f"Hello {name}"
    
    @registry.register(description="Sends a warm welcome to the user")
    def welcome(name): return f"Welcome {name}"
    
    suggestions = registry.suggest_merges()
    assert len(suggestions) >= 1
    assert suggestions[0]["similarity"] > 0.6


def test_perform_merge():
    registry = SkillRegistry(default_threshold=0.6)
    
    @registry.register(description="Greeting function for users")
    def greet(name): return f"Hello {name}"
    
    @registry.register(description="Welcome function for users")
    def welcome(name): return f"Welcome {name}"
    
    merged_name = registry.perform_merge("greet", "welcome")
    assert merged_name in registry.skills
    assert len(registry) == 1  # originals removed