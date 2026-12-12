"""Similarity scoring, including the semantic path and its string fallback."""

from ai_skill_governance import (
    SkillRegistry,
    calculate_semantic_similarity,
    is_semantic_available,
)
from ai_skill_governance.semantic_similarity import get_semantic_best_match
from ai_skill_governance.similarity import calculate_similarity, get_best_match


def test_hybrid_similarity_ranks_and_handles_empty_text():
    similar = calculate_similarity(
        "send a warm greeting to the user",
        "send a warm welcome to the user",
    )
    different = calculate_similarity(
        "send a warm greeting to the user",
        "calculate quarterly tax",
    )
    assert calculate_similarity("", "hello") == 0.0
    assert calculate_similarity("Hello", "hello") > 0.9
    assert 0.0 <= different < similar <= 1.0


def test_fuzzy_method_returns_a_score_without_requiring_rapidfuzz():
    score = calculate_similarity("hello world", "hello there", method="fuzzy")
    assert 0.0 <= score <= 1.0


def test_get_best_match_respects_threshold():
    assert get_best_match("greeting", ["refund", "invoice"], threshold=0.8) is None
    match = get_best_match("send a warm greeting", ["calculate tax", "send a warm greeting"], threshold=0.8)
    assert match is not None
    assert match[0] == "send a warm greeting"
    assert match[1] >= 0.8


def test_semantic_similarity_is_bounded_and_ranks():
    assert isinstance(is_semantic_available(), bool)
    similar = calculate_semantic_similarity("send a warm greeting", "send a warm welcome")
    different = calculate_semantic_similarity("send a warm greeting", "calculate quarterly tax")
    assert 0.0 <= similar <= 1.0
    assert 0.0 <= different <= 1.0
    assert similar > different


def test_semantic_best_match_and_suggest_merges_method():
    match = get_semantic_best_match(
        "send a warm greeting to the user",
        ["calculate quarterly tax", "send a warm greeting to someone"],
        threshold=0.5,
    )
    assert match is not None
    assert "greeting" in match[0]

    registry = SkillRegistry(default_threshold=0.6)
    @registry.register(description="Sends a warm greeting to the user")
    def greet(name):
        return f"Hello {name}"

    @registry.register(description="Sends a warm greeting to the user")
    def welcome(name):
        return f"Welcome {name}"

    semantic = registry.suggest_merges(method="semantic")
    assert len(semantic) == 1
    assert semantic[0]["method"] == "semantic"
    assert semantic[0]["similarity"] >= 0.6

    if not is_semantic_available():
        automatic = registry.suggest_merges(method="auto")
        assert automatic[0]["method"] == "hybrid"
