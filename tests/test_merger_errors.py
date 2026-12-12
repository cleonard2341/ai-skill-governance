"""Merged wrappers surface primary failures and log secondary ones."""

import logging

import pytest

from ai_skill_governance.merger import MergeEngine
from ai_skill_governance.models import Skill


def test_primary_exception_propagates_and_is_logged(caplog):
    engine = MergeEngine()
    calls = []

    def primary(name):
        raise RuntimeError("primary failed")

    def secondary(name):
        calls.append(name)
        return "secondary-ok"

    merged = engine.merge(
        Skill("primary", primary, "Sends a warm greeting to the user"),
        Skill("secondary", secondary, "Sends a warm greeting to the user"),
    )

    with caplog.at_level(logging.ERROR, logger="ai_skill_governance.merger"):
        with pytest.raises(RuntimeError, match="primary failed"):
            merged.func("Ada")

    assert calls == []
    assert "primary failed" in caplog.text
    assert "primary" in caplog.text


def test_secondary_exception_is_logged_and_primary_result_returned(caplog):
    engine = MergeEngine()

    def primary(name):
        return f"Hello {name}"

    def secondary(name):
        raise RuntimeError("secondary failed")

    merged = engine.merge(
        Skill("primary", primary, "Sends a warm greeting to the user"),
        Skill("secondary", secondary, "Sends a warm greeting to the user"),
    )

    with caplog.at_level(logging.ERROR, logger="ai_skill_governance.merger"):
        assert merged.func("Ada") == "Hello Ada"

    assert "secondary failed" in caplog.text
    assert "Returning the primary result" in caplog.text


def test_create_combined_wrapper_logs_secondary_error(caplog):
    engine = MergeEngine()

    def primary():
        return "ok"

    def secondary():
        raise RuntimeError("wrapper boom")

    wrapped = engine.create_combined_wrapper(primary, secondary)
    with caplog.at_level(logging.ERROR, logger="ai_skill_governance.merger"):
        assert wrapped() == "ok"

    assert "wrapper boom" in caplog.text


def test_create_combined_wrapper_propagates_primary_error():
    engine = MergeEngine()

    def primary():
        raise RuntimeError("wrapper primary")

    def secondary():
        return "nope"

    wrapped = engine.create_combined_wrapper(primary, secondary)
    with pytest.raises(RuntimeError, match="wrapper primary"):
        wrapped()


def test_successful_merge_combines_dicts():
    engine = MergeEngine()

    def primary():
        return {"a": 1}

    def secondary():
        return {"b": 2}

    merged = engine.merge(
        Skill("primary", primary, "Build a customer profile record"),
        Skill("secondary", secondary, "Build a customer profile record"),
    )
    assert merged.func() == {"a": 1, "b": 2}
