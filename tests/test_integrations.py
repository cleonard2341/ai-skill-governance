"""Framework wrappers reflect merges in the tools they expose."""

from ai_skill_governance.integrations.crewai import CrewAISkillGovernor
from ai_skill_governance.integrations.langchain import LangChainSkillGovernor


def test_langchain_get_tools_returns_merged_tool():
    governor = LangChainSkillGovernor(threshold=0.75)

    @governor.register_tool
    def greet(name: str):
        """Sends a warm greeting to the user"""
        return f"Hello {name}"

    @governor.register_tool
    def welcome(name: str):
        """Sends a warm greeting to the user"""
        return f"Welcome {name}"

    assert len(governor.get_tools()) == 2
    assert {tool.__name__ for tool in governor.get_tools()} == {"greet", "welcome"}

    merged_name = governor.perform_merge("greet", "welcome")
    tools = governor.get_tools()

    assert merged_name == "greet_welcome_merged"
    assert len(tools) == 1
    assert tools[0] not in {greet, welcome}
    assert tools[0]("Ada") == "Hello Ada | Welcome Ada"
    assert len(governor.registry.skills) == 1


def test_langchain_auto_mode_get_tools_is_already_merged():
    governor = LangChainSkillGovernor(threshold=0.75, merge_mode="auto")

    @governor.register_tool
    def greet(name: str):
        """Sends a warm greeting to the user"""
        return f"Hello {name}"

    @governor.register_tool
    def welcome(name: str):
        """Sends a warm greeting to the user"""
        return f"Welcome {name}"

    tools = governor.get_tools()
    assert len(tools) == 1
    assert tools[0]("Ada") == "Hello Ada | Welcome Ada"


def test_crewai_governed_skills_follow_registry_merges():
    governor = CrewAISkillGovernor(threshold=0.75)

    def greet(name):
        return f"Hello {name}"

    def welcome(name):
        return f"Welcome {name}"

    governor.register_skill("greet", greet, "Sends a warm greeting to the user")
    governor.register_skill("welcome", welcome, "Sends a warm greeting to the user")

    suggestions = governor.suggest_merges()
    assert len(suggestions) == 1
    assert {suggestions[0]["skill1"], suggestions[0]["skill2"]} == {"greet", "welcome"}

    governor.registry.perform_merge("greet", "welcome")
    skills = governor.get_governed_skills()
    assert len(skills) == 1
    assert skills[0].merged_from == ["greet", "welcome"]
    assert skills[0].func("Ada") == "Hello Ada | Welcome Ada"
    assert governor.get_status()["total_skills"] == 1


def test_crewai_auto_mode_merges_on_register():
    governor = CrewAISkillGovernor(threshold=0.75, merge_mode="auto")

    def greet(name):
        return f"Hello {name}"

    def welcome(name):
        return f"Welcome {name}"

    governor.register_skill("greet", greet, "Sends a warm greeting to the user")
    governor.register_skill("welcome", welcome, "Sends a warm greeting to the user")

    skills = governor.get_governed_skills()
    assert len(skills) == 1
    assert skills[0].func("Ada") == "Hello Ada | Welcome Ada"
