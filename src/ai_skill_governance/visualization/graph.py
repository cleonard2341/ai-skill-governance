"""
Skill Graph Visualization
"""

from typing import Dict, List, Optional
import json
from ..registry import SkillRegistry


class SkillGraph:
    """
    Generates visualizations of skill relationships and merges.
    """

    def __init__(self, registry: SkillRegistry):
        self.registry = registry

    def to_dot(self, filename: Optional[str] = None) -> str:
        """Export skill graph as Graphviz DOT format."""
        lines = ["digraph SkillGraph {"]
        lines.append('    rankdir=LR;')
        lines.append('    node [shape=box, style=filled, fillcolor="#E8F4FD"];')
        
        for name, skill in self.registry.skills.items():
            label = name.replace('"', '\\"')
            if skill.merged_from:
                lines.append(f'    "{name}" [fillcolor="#A8E6CF", label="{label}\\n(merged)"];')
            else:
                lines.append(f'    "{name}" [label="{label}"];')
        
        # Add merge relationships
        for name, skill in self.registry.skills.items():
            for origin in skill.merged_from:
                lines.append(f'    "{origin}" -> "{name}" [style=dashed, color="#666666"];')
        
        lines.append("}")
        dot_content = "\n".join(lines)
        
        if filename:
            with open(filename, "w") as f:
                f.write(dot_content)
        return dot_content

    def to_json(self, filename: Optional[str] = None) -> Dict:
        """Export skill graph as JSON (for web visualization)."""
        nodes = []
        edges = []
        
        for name, skill in self.registry.skills.items():
            nodes.append({
                "id": name,
                "label": name,
                "description": skill.description[:100],
                "is_merged": bool(skill.merged_from),
                "tags": skill.tags
            })
            
            for origin in skill.merged_from:
                edges.append({
                    "source": origin,
                    "target": name,
                    "type": "merge"
                })
        
        graph = {
            "nodes": nodes,
            "edges": edges,
            "total_skills": len(self.registry.skills),
            "suggested_merges": len(self.registry.suggest_merges())
        }
        
        if filename:
            with open(filename, "w") as f:
                json.dump(graph, f, indent=2)
        
        return graph

    def to_ascii(self) -> str:
        """Simple ASCII tree representation (fallback)."""
        lines = ["Skill Governance Overview"]
        lines.append("=" * 40)
        
        for name, skill in sorted(self.registry.skills.items()):
            prefix = "📦 " if not skill.merged_from else "🔗 "
            lines.append(f"{prefix}{name}")
            if skill.merged_from:
                lines.append(f"   ← merged from: {', '.join(skill.merged_from)}")
        
        return "\n".join(lines)