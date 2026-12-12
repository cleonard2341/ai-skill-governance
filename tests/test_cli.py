"""skill-gov loads, updates, and saves a real registry file."""

import json
import subprocess
import sys

from click.testing import CliRunner

from ai_skill_governance.cli import main

DEMO_DESCRIPTION = "Welcomes someone in a friendly way"


def test_status_and_merge_require_a_registry(tmp_path):
    runner = CliRunner()
    missing = str(tmp_path / "missing.json")

    status = runner.invoke(main, ["status", "--registry", missing])
    merge = runner.invoke(main, ["merge", "--registry", missing])

    assert status.exit_code != 0
    assert merge.exit_code != 0
    assert "No registry found" in status.output
    assert "No registry found" in merge.output
    assert DEMO_DESCRIPTION not in status.output
    assert DEMO_DESCRIPTION not in merge.output


def test_register_status_and_auto_merge_round_trip(tmp_path):
    runner = CliRunner()
    path = tmp_path / "skills.json"
    registry = str(path)

    created = runner.invoke(
        main,
        [
            "register",
            "greet",
            "--description",
            "Sends a warm greeting to the user",
            "--tag",
            "talk",
            "--registry",
            registry,
        ],
    )
    assert created.exit_code == 0, created.output
    assert "Registered 'greet'" in created.output

    second = runner.invoke(
        main,
        [
            "register",
            "welcome",
            "--description",
            "Sends a warm greeting to the user",
            "--registry",
            registry,
        ],
    )
    assert second.exit_code == 0, second.output

    payload = json.loads(path.read_text(encoding="utf-8"))
    assert set(payload["skills"]) == {"greet", "welcome"}

    status = runner.invoke(main, ["status", "--registry", registry, "--threshold", "0.7"])
    assert status.exit_code == 0, status.output
    assert "Total skills: 2" in status.output
    assert "greet" in status.output
    assert "welcome" in status.output
    assert "Suggested merges:" in status.output
    assert DEMO_DESCRIPTION not in status.output

    suggested = runner.invoke(main, ["merge", "--registry", registry, "--threshold", "0.7"])
    assert suggested.exit_code == 0, suggested.output
    assert "Suggested name:" in suggested.output
    assert "Run with --auto" in suggested.output
    assert set(json.loads(path.read_text(encoding="utf-8"))["skills"]) == {"greet", "welcome"}

    merged = runner.invoke(
        main,
        ["merge", "--registry", registry, "--threshold", "0.7", "--auto"],
    )
    assert merged.exit_code == 0, merged.output
    assert "Created merged skill:" in merged.output
    assert "Saved registry" in merged.output

    saved = json.loads(path.read_text(encoding="utf-8"))
    assert list(saved["skills"]) == ["greet_welcome_merged"]
    assert saved["skills"]["greet_welcome_merged"]["merged_from"] == ["greet", "welcome"]
    assert "SUGGESTED MERGE" not in saved["skills"]["greet_welcome_merged"]["description"]

    after = runner.invoke(main, ["status", "--registry", registry])
    assert after.exit_code == 0, after.output
    assert "Total skills: 1" in after.output
    assert "greet_welcome_merged" in after.output
    assert "merged from greet, welcome" in after.output
    assert DEMO_DESCRIPTION not in after.output


def test_status_high_threshold_suggests_nothing(tmp_path):
    runner = CliRunner()
    registry = str(tmp_path / "skills.json")
    for name in ("greet", "welcome"):
        result = runner.invoke(
            main,
            [
                "register",
                name,
                "--description",
                "Sends a warm greeting to the user",
                "--registry",
                registry,
            ],
        )
        assert result.exit_code == 0, result.output

    status = runner.invoke(main, ["status", "--registry", registry, "--threshold", "0.99"])
    assert status.exit_code == 0, status.output
    assert "No merges suggested at current threshold." in status.output


def test_merge_without_matches(tmp_path):
    runner = CliRunner()
    registry = str(tmp_path / "skills.json")
    result = runner.invoke(
        main,
        ["register", "refund_payment", "--description", "Issue a payment refund", "--registry", registry],
    )
    assert result.exit_code == 0, result.output

    merge = runner.invoke(main, ["merge", "--registry", registry, "--auto"])
    assert merge.exit_code == 0, merge.output
    assert "No similar skills found to merge." in merge.output
    assert "refund_payment" in json.loads((tmp_path / "skills.json").read_text(encoding="utf-8"))["skills"]


def test_help_lists_registry_commands():
    runner = CliRunner()
    result = runner.invoke(main, ["--help"])
    assert result.exit_code == 0
    assert "register" in result.output
    assert "status" in result.output
    assert "merge" in result.output


def test_module_entrypoint_help():
    result = subprocess.run(
        [sys.executable, "-m", "ai_skill_governance", "--help"],
        capture_output=True,
        text=True,
        check=False,
    )
    assert result.returncode == 0
    assert "skill-gov" in result.stdout or "AI Skill Governance" in result.stdout
