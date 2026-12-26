---
name: arch-diagram
description: >
  Create or update editable architecture diagrams (draw.io, PNG, SVG) with the
  arch-diagram MCP server, for AWS, Azure, GCP, OCI, hybrid/on-prem, Kubernetes
  and observability pipelines. Use when asked for a cloud, multi-cloud, network
  topology, system design, infrastructure or draw.io diagram.
---

# Arch Diagram

Always generate diagrams with the `arch-diagram` MCP tools. Do not hand-write
draw.io XML or separate drawing scripts. If the tools are unavailable, ask the
user to start the server (**MCP: List Servers** > `arch-diagram`). Use another
format, such as Mermaid, only if the user asks for it.

## Workflow

1. **Scope.** Identify providers, subscriptions/accounts/projects, regions,
   networks, subnets, security boundaries, services, external systems and data
   flows. When documenting a repository, take these from its code (Terraform,
   manifests, config) and do not invent resources. Ask only if a missing answer
   would materially change the diagram; otherwise state your assumptions.
2. **Icons.** Call `list_cloud_icons(provider, query)` for each icon you have not
   verified. Never guess a path. Use `list_providers` to see providers.
3. **Validate.** Call `validate_diagram(spec)` and fix every error.
4. **Render.** Call `render_diagram(spec)`.
5. **Review.** Open `diagram.png`. Fix crossed or overlapping lines, unreadable
   labels and misplaced nodes, then render again with `overwrite=true`.
6. **Report.** Link the `.drawio` and `.png` files and list your assumptions.

## Updating a diagram

- Start from the saved `spec.json` in the diagram's output folder, change only
  what was asked and keep existing IDs.
- Keep the same `name` and `output_subdir`, and set `overwrite=true`.
- Rendering replaces the `.drawio` file. If it may contain manual edits, ask
  before overwriting, or render under a new name.
- Never set `overwrite=true` to replace an unrelated diagram.

## Specification

| Object | Required | Optional |
| --- | --- | --- |
| diagram | `name`, `nodes` | `direction` (`LR`, `RL`, `TB`, `BT`), `routing` (`polyline`, `ortho`, `curved`), `clusters`, `edges` |
| cluster | `id`, `label` | `parent`, `color` |
| node | `id`, `label` | `icon`, `cluster`, `color` |
| edge | `source`, `target` | `label`, `style` (`solid`, `dashed`, `dotted`), `direction` (`forward`, `both`, `none`), `color` |

- IDs start with a letter or `_`, contain only letters, digits, `_` or `-`, and
  are unique across nodes and clusters.
- Colors are hex values. On a node with an icon, `color` changes only the label.
- Edges connect nodes, not clusters.
- Limits: 50 clusters, 200 nodes, 400 edges.

```json
{
  "name": "Azure Web App",
  "direction": "LR",
  "clusters": [
    {"id": "azure", "label": "Azure subscription"},
    {"id": "app", "label": "App subnet", "parent": "azure", "color": "#ECFDF5"},
    {"id": "data", "label": "Data subnet", "parent": "azure", "color": "#F5F3FF"}
  ],
  "nodes": [
    {"id": "users", "label": "Users", "icon": "onprem.client.Users"},
    {"id": "gateway", "label": "App Gateway", "icon": "azure.network.ApplicationGateway", "cluster": "azure"},
    {"id": "api", "label": "API", "icon": "azure.compute.VMScaleSet", "cluster": "app"},
    {"id": "db", "label": "PostgreSQL", "icon": "azure.database.DatabaseForPostgresqlServers", "cluster": "data"}
  ],
  "edges": [
    {"source": "users", "target": "gateway", "label": "HTTPS"},
    {"source": "gateway", "target": "api", "label": "HTTP 8080"},
    {"source": "api", "target": "db", "label": "TLS 5432"}
  ]
}
```

The protocols and ports above are illustrative. Label only what you know.

## Layout

- Use `LR` for request flows: clients, edge/security, compute, data, then
  observability. Use `TB` for hierarchies.
- Keep `polyline` routing. `ortho` can misplace edge labels.
- Nest clusters to match real boundaries: cloud, region, network, subnet.
- Route cross-cloud links through the gateway or private link nodes.
- Above about 25 nodes, offer an overview plus separate detail diagrams.
- Draw each resource once, unless separate instances exist (zones, regions).
- Solid edges are requests and data, dashed are identity, control or async,
  dotted are telemetry.

## Naming

- `name` describes the system and view, such as `OneSub Azure Network`. It sets
  the output folder (`onesub-azure-network`) and the title.
- Node labels are short. Put SKUs, sizing and retention in the reply.
- Label edges with the protocol, port or auth mode.

## Colors

The server draws no legend, so use color sparingly and explain it in the reply.
Use the light value for clusters and the strong value for edges.

| Category | Cluster | Edge |
| --- | --- | --- |
| Edge / ingress | `#F0F9FF` | `#0284C7` |
| Compute / apps | `#ECFDF5` | `#059669` |
| Data / storage | `#F5F3FF` | `#7C3AED` |
| Messaging | `#FFF7ED` | `#EA580C` |
| Identity / security | `#FFF1F2` | `#E11D48` |
| Observability | `#FEFCE8` | `#A16207` |

## Final check

- Every requested service appears, with correct edge directions.
- No unintended orphan nodes or missing trust boundaries.
- No secrets, keys or connection strings in labels.
- No clipped or overlapping text in the preview.
