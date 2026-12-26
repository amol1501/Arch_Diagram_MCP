import re
from typing import Literal

from pydantic import BaseModel, Field, field_validator, model_validator


IDENTIFIER = re.compile(r"^[A-Za-z_][A-Za-z0-9_-]{0,63}$")
COLOR = re.compile(r"^#(?:[0-9a-fA-F]{3}|[0-9a-fA-F]{6})$")


def identifier(value: str) -> str:
    if not IDENTIFIER.fullmatch(value):
        raise ValueError("IDs must start with a letter or underscore and use letters, digits, _ or -")
    return value


def color(value: str | None) -> str | None:
    if value is not None and not COLOR.fullmatch(value):
        raise ValueError("Colors must be hex values such as #0078D4")
    return value


class ClusterSpec(BaseModel):
    id: str
    label: str = Field(min_length=1, max_length=200)
    parent: str | None = None
    color: str | None = None

    @field_validator("id", "parent")
    @classmethod
    def valid_id(cls, value: str | None) -> str | None:
        return identifier(value) if value is not None else None

    @field_validator("color")
    @classmethod
    def valid_color(cls, value: str | None) -> str | None:
        return color(value)


class NodeSpec(BaseModel):
    id: str
    label: str = Field(min_length=1, max_length=200)
    icon: str | None = Field(default=None, description="diagrams icon path, e.g. azure.compute.VM")
    cluster: str | None = None
    color: str | None = None

    @field_validator("id", "cluster")
    @classmethod
    def valid_id(cls, value: str | None) -> str | None:
        return identifier(value) if value is not None else None

    @field_validator("color")
    @classmethod
    def valid_color(cls, value: str | None) -> str | None:
        return color(value)


class EdgeSpec(BaseModel):
    source: str
    target: str
    label: str | None = Field(default=None, max_length=200)
    style: Literal["solid", "dashed", "dotted"] = "solid"
    direction: Literal["forward", "both", "none"] = "forward"
    color: str | None = None

    @field_validator("source", "target")
    @classmethod
    def valid_id(cls, value: str) -> str:
        return identifier(value)

    @field_validator("color")
    @classmethod
    def valid_color(cls, value: str | None) -> str | None:
        return color(value)


class DiagramSpec(BaseModel):
    name: str = Field(min_length=1, max_length=120)
    direction: Literal["LR", "RL", "TB", "BT"] = "LR"
    routing: Literal["polyline", "ortho", "curved"] = "polyline"
    clusters: list[ClusterSpec] = Field(default_factory=list, max_length=50)
    nodes: list[NodeSpec] = Field(min_length=1, max_length=200)
    edges: list[EdgeSpec] = Field(default_factory=list, max_length=400)

    @model_validator(mode="after")
    def validate_relationships(self) -> "DiagramSpec":
        node_ids = [node.id for node in self.nodes]
        cluster_ids = [cluster.id for cluster in self.clusters]
        if len(set(node_ids)) != len(node_ids):
            raise ValueError("Node IDs must be unique")
        if len(set(cluster_ids)) != len(cluster_ids):
            raise ValueError("Cluster IDs must be unique")
        if set(node_ids) & set(cluster_ids):
            raise ValueError("Node and cluster IDs must not overlap")
        cluster_map = {cluster.id: cluster for cluster in self.clusters}
        for cluster in self.clusters:
            seen = {cluster.id}
            parent = cluster.parent
            while parent is not None:
                if parent not in cluster_map:
                    raise ValueError(f"Unknown parent cluster: {parent}")
                if parent in seen:
                    raise ValueError(f"Cluster cycle detected at: {parent}")
                seen.add(parent)
                parent = cluster_map[parent].parent
        for node in self.nodes:
            if node.cluster is not None and node.cluster not in cluster_map:
                raise ValueError(f"Unknown cluster for node {node.id}: {node.cluster}")
        for edge in self.edges:
            if edge.source not in node_ids or edge.target not in node_ids:
                raise ValueError(f"Unknown edge endpoint: {edge.source} -> {edge.target}")
        return self


class IconInfo(BaseModel):
    path: str
    provider: str
    category: str
    name: str


class RenderResult(BaseModel):
    name: str
    files: dict[str, str]
    node_count: int
    edge_count: int
    cluster_count: int
