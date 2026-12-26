from mcp.server.fastmcp import FastMCP

from arch_diagram.icons import list_icons, providers
from arch_diagram.models import DiagramSpec, IconInfo, RenderResult
from arch_diagram.renderer import render


mcp = FastMCP("Arch Diagram", instructions="Generate editable cloud architecture diagrams from structured specifications.")


@mcp.tool()
def list_providers() -> list[str]:
    """List supported diagrams providers, including AWS, Azure, GCP, Kubernetes, and on-premises."""
    return providers()


@mcp.tool()
def list_cloud_icons(provider: str, query: str = "", limit: int = 100) -> list[IconInfo]:
    """Find official diagrams icon paths by provider and optional name/category search."""
    return list_icons(provider, query, limit)


@mcp.tool()
def validate_diagram(spec: DiagramSpec) -> dict[str, int]:
    """Validate diagram relationships and icon paths without rendering."""
    from arch_diagram.icons import resolve_icon

    for node in spec.nodes:
        if node.icon:
            resolve_icon(node.icon)
    return {"nodes": len(spec.nodes), "edges": len(spec.edges), "clusters": len(spec.clusters)}


@mcp.tool()
def render_diagram(spec: DiagramSpec, output_subdir: str = "", overwrite: bool = False) -> RenderResult:
    """Render a cloud diagram to PNG, SVG, editable Draw.io XML, and Graphviz DOT."""
    return render(spec, output_subdir, overwrite)


def main():
    mcp.run(transport="stdio")


if __name__ == "__main__":
    main()
