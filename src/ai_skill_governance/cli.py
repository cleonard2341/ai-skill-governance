"""
CLI for AI Skill Governance (skill-gov).

``status`` and ``merge`` read a registry file produced by ``skill-gov register``
or ``SkillRegistry.save``. They do not invent a demo skill set.
"""

from pathlib import Path
from typing import Optional

try:
    import click
except ImportError as exc:  # pragma: no cover - click is a core dependency
    raise ImportError(
        "skill-gov requires click. Install it with `pip install ai-skill-governance`."
    ) from exc

from . import __version__
from .registry import SkillRegistry


def _load_registry(
    path: str,
    threshold: Optional[float] = None,
    merge_mode: Optional[str] = None,
    create: bool = False,
) -> SkillRegistry:
    """Open a registry file, optionally creating an empty one."""
    registry_path = Path(path)
    registry = SkillRegistry(
        default_threshold=threshold if threshold is not None else 0.75,
        merge_mode=merge_mode or "suggest",
    )
    if registry_path.exists():
        registry.load(registry_path)
        if threshold is not None:
            registry.default_threshold = threshold
        if merge_mode is not None:
            registry.merge_mode = merge_mode
        return registry
    if create:
        return registry
    raise click.ClickException(
        f"No registry found at {path}. "
        "Create one with `skill-gov register` or SkillRegistry.save()."
    )


@click.group()
@click.version_option(__version__, prog_name="skill-gov")
def main():
    """AI Skill Governance CLI — manage and merge AI skills intelligently."""


@main.command("register")
@click.argument("name")
@click.option("--description", "-d", default="", help="What this skill does")
@click.option("--tag", "tags", multiple=True, help="Tag (repeatable)")
@click.option(
    "--registry",
    "-r",
    "registry_path",
    default="skills.json",
    show_default=True,
    type=click.Path(dir_okay=False),
    help="Registry JSON file to create or update",
)
@click.option("--threshold", "-t", default=None, type=float, help="Similarity threshold to store")
def register_command(name, description, tags, registry_path, threshold):
    """Add a skill's name and description to a registry file."""
    registry = _load_registry(registry_path, threshold=threshold, create=True)
    # Adding a record should not silently merge; `merge --auto` does that.
    previous_mode = registry.merge_mode
    registry.merge_mode = "suggest"
    try:
        registry.add_metadata_skill(name, description=description, tags=list(tags))
    finally:
        registry.merge_mode = previous_mode
    if threshold is not None:
        registry.default_threshold = threshold
    registry.save(registry_path)
    click.echo(f"Registered '{name}' ({len(registry)} skills). Saved to {registry_path}.")


@main.command()
@click.option("--threshold", "-t", default=None, type=float, help="Override similarity threshold")
@click.option(
    "--registry",
    "-r",
    "registry_path",
    default="skills.json",
    show_default=True,
    type=click.Path(dir_okay=False),
    help="Registry JSON file to read",
)
def status(threshold, registry_path):
    """Show skill governance status for a saved registry."""
    registry = _load_registry(registry_path, threshold=threshold)

    click.echo(click.style("AI Skill Governance Status", fg="cyan", bold=True))
    click.echo(f"Registry: {registry_path}")
    click.echo(f"Total skills: {len(registry)}")
    click.echo(f"Threshold: {registry.default_threshold}")
    click.echo(f"Mode: {registry.merge_mode}")

    if registry.skills:
        click.echo(click.style("\nSkills:", fg="cyan"))
        for name, skill in registry.skills.items():
            desc = " ".join(skill.description.split())
            origin = ""
            if skill.merged_from:
                origin = f" (merged from {', '.join(skill.merged_from)})"
            click.echo(f"  • {name}{origin}: {desc}")
    else:
        click.echo("\nNo skills in registry.")

    suggestions = registry.suggest_merges()
    if suggestions:
        click.echo(click.style("\nSuggested merges:", fg="yellow"))
        for suggestion in suggestions:
            click.echo(
                f"  • {suggestion['skill1']} + {suggestion['skill2']} "
                f"(similarity: {suggestion['similarity']}) → {suggestion['suggested_name']}"
            )
    else:
        click.echo(click.style("\nNo merges suggested at current threshold.", fg="green"))


@main.command()
@click.option("--threshold", "-t", default=None, type=float, help="Override similarity threshold")
@click.option("--auto", "auto", is_flag=True, help="Perform merges and save the registry")
@click.option("--force", is_flag=True, help="Merge even when signatures are incompatible")
@click.option(
    "--registry",
    "-r",
    "registry_path",
    default="skills.json",
    show_default=True,
    type=click.Path(dir_okay=False),
    help="Registry JSON file to read and, with --auto, update",
)
def merge(threshold, auto, force, registry_path):
    """Suggest or perform merges for skills in a saved registry."""
    registry = _load_registry(registry_path, threshold=threshold)

    if not auto:
        suggestions = registry.suggest_merges()
        if not suggestions:
            click.echo("No similar skills found to merge.")
            return
        for suggestion in suggestions:
            click.echo(
                f"Merging {suggestion['skill1']} + {suggestion['skill2']} "
                f"(score: {suggestion['similarity']})"
            )
            click.echo(f"  Suggested name: {suggestion['suggested_name']}")
            click.echo("  Run with --auto to execute merge.")
        return

    performed = 0
    skipped = set()
    while True:
        suggestions = registry.suggest_merges()
        pending = [
            suggestion
            for suggestion in suggestions
            if (suggestion["skill1"], suggestion["skill2"]) not in skipped
            and suggestion["skill1"] in registry.skills
            and suggestion["skill2"] in registry.skills
        ]
        if not pending:
            break
        suggestion = pending[0]
        pair = (suggestion["skill1"], suggestion["skill2"])
        click.echo(
            f"Merging {suggestion['skill1']} + {suggestion['skill2']} "
            f"(score: {suggestion['similarity']})"
        )
        try:
            new_name = registry.perform_merge(suggestion["skill1"], suggestion["skill2"], force=force)
        except ValueError as exc:
            skipped.add(pair)
            click.echo(click.style(f"  Skipped: {exc}", fg="yellow"))
            continue
        performed += 1
        click.echo(click.style(f"  → Created merged skill: {new_name}", fg="green"))

    if performed == 0:
        if skipped:
            click.echo("No merges were performed.")
        else:
            click.echo("No similar skills found to merge.")
        return

    registry.save(registry_path)
    click.echo(f"Saved registry to {registry_path}")


if __name__ == "__main__":
    main()
