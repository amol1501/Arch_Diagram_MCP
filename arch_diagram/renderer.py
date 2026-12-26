import base64
import json
import os
import re
import shutil
import threading
from collections import defaultdict, deque
from pathlib import Path
from xml.etree import ElementTree as ET

import graphviz
from diagrams import Cluster, Diagram

from arch_diagram.icons import resolve_icon
from arch_diagram.models import DiagramSpec, RenderResult


DEFAULT_OUTPUT = Path(__file__).resolve().parents[1] / "output"
LOCK = threading.RLock()
MARGIN = 40


def _output_root() -> Path:
    return Path(os.environ.get("ARCH_DIAGRAM_OUTPUT_DIR", str(DEFAULT_OUTPUT))).resolve()


def _slug(name: str) -> str:
    slug = re.sub(r"[^A-Za-z0-9_-]+", "-", name.strip()).strip("-_").lower()
    if not slug:
        raise ValueError("Diagram name must contain letters or digits")
    return slug


def _destination(name: str, subdir: str) -> Path:
    relative = Path(subdir)
    if relative.is_absolute() or ".." in relative.parts:
        raise ValueError("output_subdir must be a relative path without '..'")
    root = _output_root()
    target = (root / relative / _slug(name)).resolve()
    if not target.is_relative_to(root):
        raise ValueError("Output directory escapes ARCH_DIAGRAM_OUTPUT_DIR")
    return target


def _cluster_tree(spec: DiagramSpec) -> dict[str | None, list]:
    tree: dict[str | None, list] = {None: []}
    for cluster in spec.clusters:
        tree.setdefault(cluster.parent, []).append(cluster)
    return tree


def _build_graph(spec: DiagramSpec, filename: Path):
    diagram = Diagram(
        spec.name,
        filename=str(filename),
        direction=spec.direction,
        curvestyle="curved" if spec.routing == "curved" else "ortho",
        outformat=["png", "svg"],
        show=False,
    )
    if spec.routing == "polyline":
        diagram.dot.graph_attr["splines"] = "polyline"
    nodes = {}
    cluster_tree = _cluster_tree(spec)

    def add_nodes(cluster_id: str | None):
        for node in spec.nodes:
            if node.cluster != cluster_id:
                continue
            attrs = {}
            if node.icon is None:
                attrs = {"shape": "box", "style": "rounded,filled", "fillcolor": node.color or "#FFFFFF",
                         "height": "0.8", "width": "1.8"}
            elif node.color:
                attrs = {"fontcolor": node.color}
            if node.icon:
                icon = resolve_icon(node.icon)
                nodes[node.id] = icon(node.label, nodeid=node.id, **attrs)
            else:
                from diagrams import Node
                nodes[node.id] = Node(node.label, nodeid=node.id, **attrs)

    def add_clusters(parent: str | None):
        for cluster in cluster_tree.get(parent, []):
            with Cluster(cluster.label, direction=spec.direction) as current:
                current.dot.name = f"cluster_{cluster.id}"
                if cluster.color:
                    current.dot.graph_attr["bgcolor"] = cluster.color
                add_nodes(cluster.id)
                add_clusters(cluster.id)

    with diagram:
        add_nodes(None)
        add_clusters(None)
        for edge in spec.edges:
            attrs = {"label": edge.label or "", "style": edge.style, "dir": edge.direction}
            if edge.color:
                attrs["color"] = edge.color
            diagram.dot.edge(edge.source, edge.target, **attrs)
        source = diagram.dot.source
    return source, nodes


def _image_path(node) -> Path | None:
    image = node._attrs.get("image")
    return Path(image) if image else None


def _data_uri(path: Path) -> str:
    mime = "image/png" if path.suffix.lower() == ".png" else "image/svg+xml"
    return f"data:{mime};base64,{base64.b64encode(path.read_bytes()).decode('ascii')}"


def _portable_svg(path: Path):
    data = path.read_text(encoding="utf-8")
    pattern = re.compile(r'(<image\b[^>]*?\b(?:xlink:href|href)=")([^"]+)(")')

    def replace(match):
        image = Path(match.group(2))
        if image.is_file():
            return match.group(1) + _data_uri(image) + match.group(3)
        return match.group(0)

    path.write_text(pattern.sub(replace, data), encoding="utf-8")


def _bbox(value: str) -> tuple[float, float, float, float]:
    return tuple(float(part) for part in value.split(","))


def _cell(root, cell_id, value="", style="", parent="1", vertex=False, edge=False, source=None, target=None):
    attrs = {"id": cell_id, "value": value, "style": style, "parent": parent}
    if vertex:
        attrs["vertex"] = "1"
    if edge:
        attrs["edge"] = "1"
    if source:
        attrs["source"] = source
    if target:
        attrs["target"] = target
    return ET.SubElement(root, "mxCell", attrs)


def _geometry(cell, x, y, width, height, relative=False):
    attrs = {"x": str(x), "y": str(y), "width": str(width), "height": str(height), "as": "geometry"}
    if relative:
        attrs["relative"] = "1"
    return ET.SubElement(cell, "mxGeometry", attrs)


def _edge_points(pos: str):
    if not pos:
        return []
    tokens = pos.split()
    if tokens and tokens[0].startswith("e,"):
        tokens = tokens[1:]
    points = []
    for token in tokens:
        parts = token.split(",")
        if len(parts) == 2:
            try:
                points.append((float(parts[0]), float(parts[1])))
            except ValueError:
                continue
    return points


def _drawio(spec: DiagramSpec, layout: dict, nodes: dict, destination: Path):
    objects = layout.get("objects", [])
    graph_objects = {obj["name"]: obj for obj in objects}
    by_gvid = {obj["_gvid"]: obj for obj in objects}
    _, _, width, height = _bbox(layout["bb"])
    mxfile = ET.Element("mxfile", {"host": "app.diagrams.net", "type": "device"})
    diagram = ET.SubElement(mxfile, "diagram", {"id": "architecture", "name": spec.name})
    model = ET.SubElement(diagram, "mxGraphModel", {
        "dx": str(width + MARGIN * 2), "dy": str(height + MARGIN * 2),
        "grid": "1", "gridSize": "10", "guides": "1", "tooltips": "1",
        "connect": "1", "arrows": "1", "fold": "1", "page": "1", "pageScale": "1",
        "pageWidth": str(width + MARGIN * 2), "pageHeight": str(height + MARGIN * 2),
    })
    root = ET.SubElement(model, "root")
    ET.SubElement(root, "mxCell", {"id": "0"})
    ET.SubElement(root, "mxCell", {"id": "1", "parent": "0"})
    title = _cell(root, "title", spec.name, "text;html=0;align=center;verticalAlign=middle;fontSize=18;fontStyle=1;", vertex=True)
    _geometry(title, MARGIN, 8, width, 28)

    boxes = {}
    for cluster in spec.clusters:
        obj = graph_objects.get(f"cluster_{cluster.id}")
        if not obj or "bb" not in obj:
            raise ValueError(f"Graphviz did not produce layout for cluster {cluster.id}")
        x1, y1, x2, y2 = _bbox(obj["bb"])
        boxes[cluster.id] = (x1 + MARGIN, height - y2 + MARGIN, x2 - x1, y2 - y1)

    def add_cluster(cluster):
        x, y, w, h = boxes[cluster.id]
        parent = f"c_{cluster.parent}" if cluster.parent else "1"
        if cluster.parent:
            px, py, _, _ = boxes[cluster.parent]
            x, y = x - px, y - py
        style = "rounded=1;whiteSpace=wrap;html=0;container=1;collapsible=0;recursiveResize=0;fillColor=#E5F5FD;strokeColor=#AEB6BE;verticalAlign=top;align=left;spacingLeft=10;spacingTop=6;fontSize=13;"
        if cluster.color:
            style = style.replace("fillColor=#E5F5FD", f"fillColor={cluster.color}")
        cell = _cell(root, f"c_{cluster.id}", cluster.label, style, parent, vertex=True)
        _geometry(cell, x, y, w, h)
        for child in spec.clusters:
            if child.parent == cluster.id:
                add_cluster(child)

    for cluster in spec.clusters:
        if cluster.parent is None:
            add_cluster(cluster)

    for node in spec.nodes:
        obj = graph_objects.get(node.id)
        if not obj or "pos" not in obj:
            raise ValueError(f"Graphviz did not produce layout for node {node.id}")
        x, y = (float(value) for value in obj["pos"].split(","))
        w = float(obj["width"]) * 72
        h = float(obj["height"]) * 72
        image = _image_path(nodes[node.id])
        if image:
            icon_size = w
            x, y = x - icon_size / 2 + MARGIN, height - y - icon_size / 2 + MARGIN
            w, h = icon_size, icon_size
            style = f"shape=image;imageAspect=1;aspect=fixed;verticalLabelPosition=bottom;verticalAlign=top;labelPosition=center;align=center;spacingTop=8;fontSize=13;html=0;image={_data_uri(image).replace(';base64,', ',', 1)};"  # ";" separates draw.io style keys
        else:
            x, y = x - w / 2 + MARGIN, height - y - h / 2 + MARGIN
            style = f"rounded=1;whiteSpace=wrap;html=0;fillColor={node.color or '#FFFFFF'};strokeColor=#7B8894;fontSize=13;"
        parent = f"c_{node.cluster}" if node.cluster else "1"
        if node.cluster:
            px, py, _, _ = boxes[node.cluster]
            x, y = x - px, y - py
        cell = _cell(root, f"n_{node.id}", node.label, style, parent, vertex=True)
        _geometry(cell, x, y, w, h)

    edge_specs = defaultdict(deque)
    for index, item in enumerate(spec.edges):
        edge_specs[(item.source, item.target, item.label or "")].append((index, item))
    for edge in layout.get("edges", []):
        tail = by_gvid[edge["tail"]]["name"]
        head = by_gvid[edge["head"]]["name"]
        key = (tail, head, edge.get("label", ""))
        if not edge_specs[key]:
            raise ValueError(f"Graphviz returned an unexpected edge: {tail} -> {head}")
        index, item = edge_specs[key].popleft()
        style = "edgeStyle=none;rounded=0;html=0;endArrow=block;endFill=1;fontSize=12;"
        if item.direction == "none":
            style = style.replace("endArrow=block", "endArrow=none")
        elif item.direction == "both":
            style += "startArrow=block;startFill=1;"
        if item.style == "dashed":
            style += "dashed=1;dashPattern=6 4;"
        elif item.style == "dotted":
            style += "dashed=1;dashPattern=1 3;"
        if item.color:
            style += f"strokeColor={item.color};"
        if spec.routing == "curved":
            style += "curved=1;"
        cell = _cell(root, f"e_{index}", item.label or "", style, edge=True, source=f"n_{tail}", target=f"n_{head}")
        geometry = ET.SubElement(cell, "mxGeometry", {"relative": "1", "as": "geometry"})
        points = _edge_points(edge.get("pos", ""))
        if len(points) > 2:
            array = ET.SubElement(geometry, "Array", {"as": "points"})
            for x, y in points[1:-1]:
                ET.SubElement(array, "mxPoint", {"x": str(x + MARGIN), "y": str(height - y + MARGIN)})
    ET.indent(mxfile)
    ET.ElementTree(mxfile).write(destination, encoding="utf-8", xml_declaration=True)


def render(spec: DiagramSpec, output_subdir: str = "", overwrite: bool = False) -> RenderResult:
    if not shutil.which("dot"):
        raise RuntimeError("Graphviz 'dot' was not found. Install Graphviz and ensure dot is on PATH.")
    for node in spec.nodes:
        if node.icon:
            resolve_icon(node.icon)
    target = _destination(spec.name, output_subdir)
    if target.exists() and not overwrite:
        raise FileExistsError(f"Output already exists: {target}. Set overwrite=true to replace generated files.")
    target.mkdir(parents=True, exist_ok=True)
    filename = target / "diagram"
    with LOCK:
        source, nodes = _build_graph(spec, filename)
    images = {_image_path(node) for node in nodes.values()}
    paths = {str(path): f"icons/{index}{path.suffix}" for index, path in enumerate(
        sorted(path for path in images if path is not None), 1
    )}
    for absolute, relative in paths.items():
        copied = target / relative
        copied.parent.mkdir(parents=True, exist_ok=True)
        shutil.copyfile(absolute, copied)
    for absolute, relative in paths.items():
        source = source.replace(absolute, relative)
    (target / "diagram.dot").write_text(source, encoding="utf-8")
    (target / "spec.json").write_text(spec.model_dump_json(indent=2) + "\n", encoding="utf-8")
    layout_source = re.sub(r'\bimage="[^"]*"', 'image=""', source)
    layout = json.loads(graphviz.Source(layout_source).pipe(format="json", quiet=True))
    _portable_svg(target / "diagram.svg")
    _drawio(spec, layout, nodes, target / "diagram.drawio")
    return RenderResult(
        name=spec.name,
        files={extension: str(target / f"diagram.{extension}") for extension in ["png", "svg", "drawio", "dot"]},
        node_count=len(spec.nodes), edge_count=len(spec.edges), cluster_count=len(spec.clusters),
    )
