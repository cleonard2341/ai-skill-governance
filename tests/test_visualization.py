import pytest
from ai_skill_governance import SkillRegistry, SkillGraph


def test_skill_graph_dot():
    reg = SkillRegistry()
    
    @reg.register(description="Greeting function")
    def greet(name): return f"Hello {name}"
    
    @reg.register(description="Welcome function")
    def welcome(name): return f"Welcome {name}"
    
    graph = SkillGraph(reg)
    dot = graph.to_dot()
    
    assert "digraph SkillGraph" in dot
    assert "greet" in dot
    assert "welcome" in dot


def test_skill_graph_json():
    reg = SkillRegistry()
    
    @reg.register(description="Test skill")
    def test_skill(): pass
    
    graph = SkillGraph(reg)
    data = graph.to_json()
    
    assert "nodes" in data
    assert "edges" in data
    assert data["total_skills"] == 1


def test_ascii_output():
    reg = SkillRegistry()
    
    @reg.register(description="Simple skill")
    def simple(): pass
    
    graph = SkillGraph(reg)
    ascii_art = graph.to_ascii()
    
    assert "Skill Governance Overview" in ascii_art
    assert "simple" in ascii_art