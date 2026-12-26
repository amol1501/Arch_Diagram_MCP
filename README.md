# Arch Diagram MCP

An MCP server and CLI for generating editable cloud architecture diagrams.
It uses Python's [`diagrams`](https://diagrams.mingrammer.com/) icon catalog
and Graphviz for layout and rendering. It exports:

- `diagram.png` — raster preview
- `diagram.svg` — portable vector preview with embedded icons
- `diagram.drawio` — editable Draw.io XML with embedded icons, nested groups,
  labels, and connections
- `diagram.dot` — Graphviz source
- `spec.json` — the original specification

The editable export is generated directly from Graphviz's layout; it is not
an image pasted into a Draw.io canvas. Open the `.drawio` file in
[diagrams.net](https://app.diagrams.net/).

New here? Follow the [Quickstart](QUICKSTART.md).

## Install

Python 3.10+ and Graphviz's `dot` executable are required.

```sh
git clone https://github.com/amol1501/Arch_Diagram_MCP.git
cd Arch_Diagram_MCP
python3 -m venv .venv
.venv/bin/python -m pip install -e .
```

Install Graphviz separately if `dot -V` is not available:

```sh
# macOS
brew install graphviz

# Debian / Ubuntu
sudo apt-get install graphviz
```

## MCP configuration

Example VS Code MCP configuration; replace the path with your checkout:

```json
{
  "servers": {
    "arch-diagram": {
      "command": "/absolute/path/to/Arch_Diagram/.venv/bin/python",
      "args": ["-m", "arch_diagram"],
      "env": {
        "ARCH_DIAGRAM_OUTPUT_DIR": "/absolute/path/to/Arch_Diagram/output"
      }
    }
  }
}
```

The server uses stdio. It exposes:

| Tool | Purpose |
| --- | --- |
| `list_providers` | List available icon providers |
| `list_cloud_icons(provider, query, limit)` | Find exact icon paths |
| `validate_diagram(spec)` | Validate IDs, relationships, and icon paths without rendering |
| `render_diagram(spec, output_subdir, overwrite)` | Generate the editable diagram and previews |

The default output directory is `Arch_Diagram/output`. `output_subdir` is
optional and must stay within that directory. Existing output is not replaced
unless `overwrite=true`.

## CLI

```sh
.venv/bin/arch-diagram providers
.venv/bin/arch-diagram icons azure --query 'VMScale'
.venv/bin/arch-diagram icons aws --query 'EC2'
.venv/bin/arch-diagram icons gcp --query 'ComputeEngine'
.venv/bin/arch-diagram render examples/azure-three-tier.json
```

## Diagram specification

```json
{
  "name": "Multi-cloud example",
  "direction": "LR",
  "routing": "polyline",
  "clusters": [
    {"id": "aws", "label": "AWS"},
    {"id": "azure", "label": "Azure"}
  ],
  "nodes": [
    {"id": "api", "label": "API", "icon": "aws.compute.EC2", "cluster": "aws"},
    {"id": "db", "label": "PostgreSQL", "icon": "azure.database.DatabaseForPostgresqlServers", "cluster": "azure"}
  ],
  "edges": [
    {"source": "api", "target": "db", "label": "TLS"}
  ]
}
```

- `direction`: `LR`, `RL`, `TB`, `BT`
- `routing`: `polyline`, `ortho`, `curved`
- `edge.style`: `solid`, `dashed`, `dotted`
- `edge.direction`: `forward`, `both`, `none`
- `cluster.parent`: another cluster ID for nesting
- `icon`: optional; omit for a plain editable box
- `color`: optional hex color for a cluster, node, or edge

The catalog includes AWS, Azure, GCP, OCI, Alibaba Cloud, DigitalOcean, IBM,
OpenStack, Kubernetes, and other providers bundled with `diagrams`. Icon
availability depends on the installed `diagrams` version; use `list_cloud_icons`
to find exact paths. Cloud product logos remain subject to their respective
provider trademark and usage rules.

## Tests

```sh
.venv/bin/python -m unittest discover -s tests -v
```
