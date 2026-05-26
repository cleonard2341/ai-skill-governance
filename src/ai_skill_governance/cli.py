"""
CLI for AI Skill Governance (skill-gov)
"""

import click
from .registry import SkillRegistry


@click.group()
@click.version_option()
def main():
    """AI Skill Governance CLI — manage and merge AI skills intelligently."""
    pass


@main.command()
@click.option("--threshold", "-t", default=0.75, type=float, help="Similarity threshold")
def status(threshold):
    """Show current skill governance status."""
    # Demo registry for CLI (in real use, load from persistent store)
    registry = SkillRegistry(default_threshold=threshold)
    
    # Add some demo skills for illustration
    @registry.register(description="Sends a warm greeting to the user")
    def greet(name):
        return f"Hello, {name}!"
    
    @registry.register(description="Welcomes someone in a friendly way")
    def welcome(name):
        return f"Welcome, {name}!"
    
    click.echo(click.style("AI Skill Governance Status", fg="cyan", bold=True))
    click.echo(f"Total skills: {len(registry)}")
    click.echo(f"Threshold: {threshold}")
    
    suggestions = registry.suggest_merges()
    if suggestions:
        click.echo(click.style("\nSuggested merges:", fg="yellow"))
        for s in suggestions:
            click.echo(f"  • {s['skill1']} + {s['skill2']} (similarity: {s['similarity']}) → {s['suggested_name']}")
    else:
        click.echo(click.style("\nNo merges suggested at current threshold.", fg="green"))


@main.command()
@click.option("--threshold", "-t", default=0.75, type=float)
@click.option("--auto", is_flag=True, help="Automatically perform merges")
def merge(threshold, auto):
    """Analyze and optionally merge similar skills."""
    registry = SkillRegistry(default_threshold=threshold, merge_mode="auto" if auto else "suggest")
    
    # Demo skills
    @registry.register(description="Sends a warm greeting to the user")
    def greet(name): return f"Hello, {name}!"
    
    @registry.register(description="Welcomes someone in a friendly way")
    def welcome(name): return f"Welcome, {name}!"
    
    suggestions = registry.suggest_merges()
    
    if not suggestions:
        click.echo("No similar skills found to merge.")
        return
    
    for s in suggestions:
        click.echo(f"Merging {s['skill1']} + {s['skill2']} (score: {s['similarity']})")
        if auto:
            new_name = registry.perform_merge(s['skill1'], s['skill2'])
            click.echo(click.style(f"  → Created merged skill: {new_name}", fg="green"))
        else:
            click.echo(f"  Suggested name: {s['suggested_name']}")
            click.echo("  Run with --auto to execute merge.")


if __name__ == "__main__":
    main()