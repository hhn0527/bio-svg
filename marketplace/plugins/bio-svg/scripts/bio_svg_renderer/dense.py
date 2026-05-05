from __future__ import annotations

from dataclasses import dataclass, field
import html
import json
import math
from typing import Any, Dict, List, Optional, Sequence, Set, Tuple

from .edges import *
from .dense_layout import (
    DENSE_LAYOUT_FAMILIES,
    choose_dense_layout_family,
    dense_layout_candidates,
)
from .dense_aesthetics import (
    choose_dense_aesthetic_candidate,
    dense_aesthetic_candidates,
    dense_variant_options,
    normalize_dense_layout_backend,
    normalize_dense_style_profile,
)
from . import dense_router
from .dense_dag import dense_dag_assignments, dense_dag_candidates
from .dense_scene import (
    apply_dense_scene_visibility,
    dense_scene_legacy_colorful,
    dense_scene_plan,
    dense_scene_style_enabled,
    dense_scene_visible_edges,
)
from .dense_illustration import (
    render_scientific_illustration_defs,
    render_scientific_scene_backdrop,
    render_scientific_scene_overlays,
)


@dataclass
class DenseNode:
    id: str
    label: str
    kind: str = "process"
    group: str = "workflow"
    meta: str = ""
    shape: str = "rect"
    compact_label: str = ""
    visual_role: str = ""
    order: int = 0
    width: float = 148.0
    height: float = 36.0
    x: float = 0.0
    y: float = 0.0
    label_lines: List[str] = field(default_factory=list)
    meta_lines: List[str] = field(default_factory=list)

    @property
    def cx(self) -> float:
        return self.x + self.width / 2

    @property
    def cy(self) -> float:
        return self.y + self.height / 2


@dataclass
class DenseGroup:
    id: str
    label: str
    nodes: List[DenseNode] = field(default_factory=list)
    style: str = "dashed"
    layout: str = "grid"
    columns: Optional[int] = None
    scene_role: str = ""
    accent: str = ""
    ellipsis: bool = False
    x: float = 0.0
    y: float = 0.0
    width: float = 0.0
    height: float = 0.0


@dataclass
class DenseEdge:
    src: str
    dst: str
    label: str = ""
    style: str = "solid"
    role: str = "main"


DENSE_KIND_COLORS: Dict[str, Tuple[str, str]] = {
    "input": ("#f7f7f7", "#4f4f4f"),
    "process": ("#ffffff", "#444444"),
    "bundle": ("#eeeeee", "#3f3f3f"),
    "decision": ("#ffffff", "#444444"),
    "output": ("#f8f8f8", "#4f4f4f"),
    "report": ("#f8f8f8", "#4f4f4f"),
    "terminal": ("#f8f8f8", "#4f4f4f"),
    "note": ("#ffffff", "#707070"),
}

GENERIC_EDGE_LABELS = {
    "data",
    "export",
    "input",
    "object",
    "result",
    "results",
    "runs",
    "shared input",
    "uses",
}

DENSE_LAYOUTS = {
    "paired-inputs",
    "process-region",
    "method-grid",
    "report-sidebar",
    "output-stream",
}

DENSE_VISUAL_INTENSITIES = {"minimal", "paper", "vivid"}

DENSE_LAYOUT_ALIASES = {
    "mainline": "process-region",
    "grid": "method-grid",
    "sidebar": "report-sidebar",
    "outputs": "output-stream",
}

DENSE_NODE_SHAPES = {"rect", "round", "capsule", "diamond", "worker", "stack", "tag"}
DENSE_EDGE_ROLES = {"main", "fanout", "merge", "optional", "example", "feedback", "report"}


def dense_body(raw: Dict[str, Any]) -> Dict[str, Any]:
    body = raw.get("dense_spec")
    return body if isinstance(body, dict) else raw


def dense_text(value: object, fallback: str = "") -> str:
    text = str(value or "").strip()
    return text or fallback


def dense_items(value: object) -> List[Dict[str, Any]]:
    if isinstance(value, list):
        items: List[Dict[str, Any]] = []
        for item in value:
            if isinstance(item, dict):
                items.append(item)
            elif str(item).strip():
                items.append({"label": str(item).strip()})
        return items
    if isinstance(value, dict):
        return [value]
    if str(value or "").strip():
        return [{"label": str(value).strip()}]
    return []


def dense_item_id(item: Dict[str, Any], fallback: str) -> str:
    return dense_text(item.get("id") or item.get("key") or item.get("name"), fallback)


def dense_group_id_for_node(item: Dict[str, Any], fallback: str) -> str:
    return dense_text(
        item.get("group")
        or item.get("section")
        or item.get("lane")
        or item.get("family")
        or item.get("cluster"),
        fallback,
    )


def dense_kind(item: Dict[str, Any]) -> str:
    kind = dense_text(item.get("kind") or item.get("type") or item.get("role"), "process").lower()
    if kind in {"report", "terminal"}:
        return "output"
    if kind in {"object", "shared", "matrix", "hub"}:
        return "bundle"
    if kind in {"mode", "branch"}:
        return "decision"
    return kind if kind in DENSE_KIND_COLORS else "process"


def dense_shape(item: Dict[str, Any], kind: str) -> str:
    shape = dense_text(item.get("shape"), "").lower()
    if shape in DENSE_NODE_SHAPES:
        return shape
    if kind in {"input", "output"}:
        return "round"
    if kind == "decision":
        return "diamond"
    return "rect"


def dense_group_style(value: object) -> str:
    if isinstance(value, dict):
        style = dense_text(value.get("style") or value.get("border"), "dashed").lower()
    else:
        style = dense_text(value, "dashed").lower()
    return style if style in {"dashed", "solid", "none"} else "dashed"


def dense_group_layout(group_id: str, label: str, spec: Optional[Dict[str, Any]] = None) -> str:
    if spec:
        requested = dense_text(spec.get("layout"), "").lower()
        requested = DENSE_LAYOUT_ALIASES.get(requested, requested)
        if requested in DENSE_LAYOUTS:
            return requested
    signal = f"{group_id} {label}".lower()
    if any(term in signal for term in ["input", "entry", "source", "sample"]):
        return "paired-inputs"
    if any(term in signal for term in ["output", "deliverable", "report", "export"]):
        return "output-stream"
    if any(term in signal for term in ["downstream", "side", "optional", "validation", "benchmark", "statistic", "quality", "sidebar"]):
        return "report-sidebar"
    if any(term in signal for term in ["input", "entry", "prep", "qc", "matrix", "shared", "normalize", "normalise", "annotat"]):
        return "process-region"
    return "method-grid"


def dense_group_accent(value: object) -> str:
    if isinstance(value, dict):
        return dense_text(value.get("accent") or value.get("stroke") or value.get("color"), "")
    return ""


def dense_edge_role(spec: Dict[str, Any], style: str, label: str) -> str:
    role = dense_text(spec.get("role"), "").lower()
    if role in DENSE_EDGE_ROLES:
        return role
    lower_label = label.lower()
    if any(term in lower_label for term in ["report", "figure", "plot", "table", "export"]):
        return "report"
    if any(term in lower_label for term in ["example", "sample", "illustrat"]):
        return "example"
    if any(term in lower_label for term in ["feedback", "return", "refine", "loop"]):
        return "feedback"
    if style in {"dashed", "optional", "inferred"}:
        return "optional" if "optional" in lower_label else "fanout"
    if any(term in lower_label for term in ["merge", "integrat", "combine", "result"]):
        return "merge"
    return "main"


def dense_normalize(raw: Dict[str, Any]) -> Tuple[List[DenseGroup], List[DenseEdge]]:
    body = dense_body(raw)
    group_specs = dense_items(body.get("groups") or raw.get("groups"))
    node_specs = dense_items(body.get("nodes") or raw.get("nodes"))
    edges_specs = dense_items(body.get("edges") or raw.get("edges"))

    groups_by_id: Dict[str, DenseGroup] = {}
    group_order: List[str] = []

    def ensure_group(group_id: str, label: str = "", spec: Optional[Dict[str, Any]] = None) -> DenseGroup:
        if group_id not in groups_by_id:
            group_label = label or group_id.replace("-", " ").replace("_", " ").title()
            groups_by_id[group_id] = DenseGroup(
                id=group_id,
                label=group_label,
                style=dense_group_style(spec.get("style") if spec else "dashed"),
                layout=dense_group_layout(group_id, group_label, spec),
                columns=int(spec["columns"]) if spec and str(spec.get("columns", "")).isdigit() else None,
                scene_role=dense_text(spec.get("scene_role") or spec.get("visual_role"), "") if spec else "",
                accent=dense_group_accent(spec or {}),
                ellipsis=bool(spec.get("ellipsis")) if spec else False,
            )
            group_order.append(group_id)
        else:
            group = groups_by_id[group_id]
            if label and group.label == group.id.replace("-", " ").replace("_", " ").title():
                group.label = label
            if spec:
                group.style = dense_group_style(spec.get("style", group.style))
                group.accent = dense_group_accent(spec) or group.accent
                group.scene_role = dense_text(spec.get("scene_role") or spec.get("visual_role"), group.scene_role)
                group.layout = dense_group_layout(group_id, group.label, spec)
                if str(spec.get("columns", "")).isdigit():
                    group.columns = int(spec["columns"])
                if "ellipsis" in spec:
                    group.ellipsis = bool(spec.get("ellipsis"))
        return groups_by_id[group_id]

    for index, spec in enumerate(group_specs):
        group_id = dense_item_id(spec, f"group-{index + 1}")
        ensure_group(group_id, dense_text(spec.get("label") or spec.get("name"), ""), spec)
        for child_index, child in enumerate(dense_items(spec.get("nodes") or spec.get("items"))):
            child.setdefault("group", group_id)
            child.setdefault("id", f"{group_id}-node-{child_index + 1}")
            node_specs.append(child)

    nodes_by_id: Dict[str, DenseNode] = {}
    for index, spec in enumerate(node_specs):
        node_id = dense_item_id(spec, f"node-{index + 1}")
        group_id = dense_group_id_for_node(spec, "workflow")
        group_label = ""
        if group_id not in groups_by_id:
            group_label = dense_text(spec.get("group_label") or spec.get("section_label"), "")
        ensure_group(group_id, group_label)
        kind = dense_kind(spec)
        label = dense_text(spec.get("label") or spec.get("name") or spec.get("title"), node_id)
        order_raw = spec.get("order", spec.get("slot", index))
        try:
            order = int(order_raw)
        except Exception:
            order = index
        nodes_by_id[node_id] = DenseNode(
            id=node_id,
            label=label,
            kind=kind,
            group=group_id,
            meta=dense_text(spec.get("meta") or spec.get("subtitle") or spec.get("detail"), ""),
            shape=dense_shape(spec, kind),
            compact_label=dense_text(spec.get("compact_label"), ""),
            visual_role=dense_text(spec.get("visual_role") or spec.get("scene_role"), ""),
            order=order,
        )

    for group_id in group_order:
        group = groups_by_id[group_id]
        group.nodes = sorted(
            [node for node in nodes_by_id.values() if node.group == group_id],
            key=lambda item: (item.order, item.id),
        )

    edges: List[DenseEdge] = []
    for spec in edges_specs:
        src = dense_text(spec.get("from") or spec.get("source") or spec.get("src"), "")
        dst = dense_text(spec.get("to") or spec.get("target") or spec.get("dst"), "")
        if not src or not dst:
            continue
        label = dense_text(spec.get("label") or spec.get("carries"), "")
        style = dense_text(spec.get("style"), "solid").lower()
        edges.append(
            DenseEdge(
                src=src,
                dst=dst,
                label=label,
                style=style,
                role=dense_edge_role(spec, style, label),
            )
        )

    groups = [groups_by_id[group_id] for group_id in group_order if groups_by_id[group_id].nodes]
    return groups, edges


def dense_group_columns(group: DenseGroup) -> int:
    layout = group.layout
    if group.columns:
        if layout in {"paired-inputs", "report-sidebar"}:
            return 1
        return max(1, min(5, group.columns))
    count = len(group.nodes)
    if layout in {"paired-inputs", "process-region"}:
        return 1
    if layout == "report-sidebar":
        return 1 if count <= 6 else 2
    if layout == "output-stream":
        return max(1, min(6, count))
    if count >= 14:
        return 3
    if count >= 4:
        return 2
    return 1


def dense_prepare_node(node: DenseNode, base_width: float) -> None:
    label = node.compact_label or node.label
    node.width = base_width
    if node.shape == "diamond":
        node.width = max(base_width, 132.0)
        node.height = 44.0
    elif node.shape == "tag":
        node.width = max(124.0, base_width - 12.0)
        node.height = 34.0 if not node.meta else 40.0
    elif node.shape == "worker":
        node.width = max(126.0, base_width - 10.0)
        node.height = 38.0 if not node.meta else 42.0
    elif node.shape == "stack":
        node.width = max(136.0, base_width)
        node.height = 40.0 if not node.meta else 44.0
    else:
        node.height = 42.0 if node.meta else 36.0
    label_width = node.width - (34 if node.shape == "diamond" else 18)
    label_lines = wrap_text_block(label, label_width, 11)
    node.label_lines = limit_lines_with_ellipsis(label_lines, 2, label_width, 11)
    meta_lines = wrap_text_block(node.meta, label_width, 8) if node.meta else []
    node.meta_lines = limit_lines_with_ellipsis(meta_lines, 1, label_width, 8) if meta_lines else []


def dense_prepare_group(group: DenseGroup, raw: Dict[str, Any]) -> None:
    body = dense_body(raw)
    base_width = float(body.get("node_width") or raw.get("node_width") or 148)
    node_gap_x = float(body.get("node_gap_x") or raw.get("node_gap_x") or 16)
    node_gap_y = float(body.get("node_gap_y") or raw.get("node_gap_y") or 18)
    group_pad_x = 14.0
    group_label_h = 28.0
    group_bottom_pad = 14.0

    for node in group.nodes:
        dense_prepare_node(node, base_width)

    cols = dense_group_columns(group)
    rows = int(math.ceil(max(1, len(group.nodes)) / cols))
    max_node_w = max((node.width for node in group.nodes), default=base_width)
    max_node_h = max((node.height for node in group.nodes), default=36.0)
    label_need = max(estimate_text_width(group.label, 11) + 34, 0)
    group.width = max(label_need, group_pad_x * 2 + cols * max_node_w + (cols - 1) * node_gap_x)
    group.height = group_label_h + rows * max_node_h + max(0, rows - 1) * node_gap_y + group_bottom_pad


def dense_place_group(group: DenseGroup, raw: Dict[str, Any], x: float, y: float) -> None:
    body = dense_body(raw)
    node_gap_x = float(body.get("node_gap_x") or raw.get("node_gap_x") or 16)
    node_gap_y = float(body.get("node_gap_y") or raw.get("node_gap_y") or 18)
    group_pad_x = 14.0
    group_label_h = 28.0
    group.x = x
    group.y = y
    cols = dense_group_columns(group)
    max_node_w = max((node.width for node in group.nodes), default=148.0)
    max_node_h = max((node.height for node in group.nodes), default=36.0)
    grid_width = cols * max_node_w + max(0, cols - 1) * node_gap_x
    start_x = group.x + max(group_pad_x, (group.width - grid_width) / 2)
    for index, node in enumerate(group.nodes):
        col = index % cols
        row_index = index // cols
        node.x = start_x + col * (max_node_w + node_gap_x) + (max_node_w - node.width) / 2
        node.y = group.y + group_label_h + row_index * (max_node_h + node_gap_y)


def dense_group_sets(groups: Sequence[DenseGroup]) -> Dict[str, List[DenseGroup]]:
    return {
        "paired": [group for group in groups if group.layout == "paired-inputs"],
        "process": [group for group in groups if group.layout == "process-region"],
        "method": [group for group in groups if group.layout == "method-grid"],
        "sidebar": [group for group in groups if group.layout == "report-sidebar"],
        "output": [group for group in groups if group.layout == "output-stream"],
    }


def dense_row_width(row_groups: Sequence[DenseGroup], gap: float = 18.0) -> float:
    if not row_groups:
        return 0.0
    return sum(group.width for group in row_groups) + gap * max(0, len(row_groups) - 1)


def dense_place_rows(
    row_groups: Sequence[DenseGroup],
    raw: Dict[str, Any],
    start_x: float,
    start_y: float,
    right_limit: float,
    group_gap_x: float = 18.0,
    group_gap_y: float = 28.0,
) -> Tuple[float, float]:
    cursor_x = start_x
    cursor_y = start_y
    row_height = 0.0
    local_right = start_x
    local_bottom = start_y
    for group in row_groups:
        if cursor_x > start_x and cursor_x + group.width > right_limit:
            cursor_y += row_height + group_gap_y
            cursor_x = start_x
            row_height = 0.0
        dense_place_group(group, raw, cursor_x, cursor_y)
        local_right = max(local_right, group.x + group.width)
        local_bottom = max(local_bottom, group.y + group.height)
        row_height = max(row_height, group.height)
        cursor_x += group.width + group_gap_x
    return local_right, local_bottom


def dense_layout_bounds(groups: Sequence[DenseGroup], margin_x: float = 34.0, margin_bottom: float = 24.0) -> Tuple[int, int]:
    max_right = max((group.x + group.width for group in groups), default=820.0)
    max_bottom = max((group.y + group.height for group in groups), default=420.0)
    return int(max(820.0, max_right + margin_x)), int(max_bottom + margin_bottom)


def dense_reverse_group_nodes(group: DenseGroup) -> None:
    if len(group.nodes) < 2:
        return
    left = min(node.x for node in group.nodes)
    right = max(node.x + node.width for node in group.nodes)
    for node in group.nodes:
        node.x = right - (node.x + node.width - left)


def dense_prepare_groups(groups: Sequence[DenseGroup], raw: Dict[str, Any]) -> None:
    for group in groups:
        dense_prepare_group(group, raw)


def dense_layout_requested_family(raw: Dict[str, Any]) -> str:
    body = dense_body(raw)
    return dense_text(raw.get("dense_layout_family") or body.get("dense_layout_family"), "").lower()


def dense_requested_variant(raw: Dict[str, Any]) -> str:
    body = dense_body(raw)
    return dense_text(raw.get("dense_layout_variant") or body.get("dense_layout_variant"), "").lower()


def dense_style_profile(raw: Dict[str, Any]) -> str:
    body = dense_body(raw)
    return normalize_dense_style_profile(raw.get("dense_style_profile") or body.get("dense_style_profile"))


def dense_is_illustration_style(style_profile: str) -> bool:
    return dense_scene_style_enabled(style_profile)


def dense_is_dag_style(style_profile: str) -> bool:
    return style_profile == "bioinformatics-dag"


def dense_layout_backend(raw: Dict[str, Any]) -> str:
    body = dense_body(raw)
    return normalize_dense_layout_backend(raw.get("dense_layout_backend") or body.get("dense_layout_backend"))


def dense_visual_intensity(raw: Dict[str, Any]) -> str:
    body = dense_body(raw)
    value = dense_text(raw.get("dense_visual_intensity") or body.get("dense_visual_intensity"), "paper").lower()
    return value if value in DENSE_VISUAL_INTENSITIES else "paper"


def dense_nodes_by_id(groups: Sequence[DenseGroup]) -> Dict[str, DenseNode]:
    return {node.id: node for group in groups for node in group.nodes}


def dense_colorful_focal_anchor(groups: Sequence[DenseGroup], edges: Sequence[DenseEdge]) -> Tuple[Optional[DenseNode], float, List[str]]:
    nodes = dense_nodes_by_id(groups)
    outgoing: Dict[str, int] = {}
    incoming: Dict[str, int] = {}
    for edge in edges:
        outgoing[edge.src] = outgoing.get(edge.src, 0) + 1
        incoming[edge.dst] = incoming.get(edge.dst, 0) + 1

    best_node: Optional[DenseNode] = None
    best_score = -999.0
    best_reasons: List[str] = []
    for node in nodes.values():
        signal = f"{node.id} {node.label} {node.kind} {node.shape} {node.group}".lower()
        fanout = outgoing.get(node.id, 0)
        fanin = incoming.get(node.id, 0)
        score = fanout * 2.2 + fanin * 1.1
        reasons: List[str] = []
        if fanout >= 3:
            reasons.append(f"high fan-out ({fanout})")
        if fanin >= 3:
            reasons.append(f"high merge degree ({fanin})")
        if node.kind == "bundle" or node.shape == "stack":
            score += 4.0
            reasons.append("shared object / bundle")
        if any(term in signal for term in ["shared", "matrix", "object", "feature", "profile", "table", "model"]):
            score += 2.2
            reasons.append("shared analytical object label")
        if node.kind in {"output", "terminal", "report"} or node.group.lower() in {"outputs", "reports"}:
            score -= 5.0
        if node.kind == "input":
            score -= 1.5
        if node.shape == "worker":
            score -= 0.8
        if score > best_score:
            best_score = score
            best_node = node
            best_reasons = reasons or ["highest graph centrality among visible nodes"]
    return best_node, best_score, best_reasons


def dense_colorful_visual_candidates(
    groups: Sequence[DenseGroup],
    edges: Sequence[DenseEdge],
    variant: str,
    intensity: str,
) -> List[Dict[str, object]]:
    focal_node, focal_score, reasons = dense_colorful_focal_anchor(groups, edges)
    node_count = sum(len(group.nodes) for group in groups)
    motif_score = 9.4 if node_count >= 28 else 8.4
    return [
        {
            "family": "colorful-bio-figure",
            "variant": variant or "graphical-map",
            "intensity": intensity,
            "score": round(9.1 + min(0.7, max(0.0, focal_score) / 30.0), 2),
            "rank": 1,
            "selected": True,
            "focal_anchor": focal_node.id if focal_node else "",
            "focal_label": focal_node.label if focal_node else "",
            "focal_score": round(focal_score, 2),
            "composition": "focal-hub-map",
            "motif_score": motif_score,
            "reasons": [
                "explicit rich-color SVG profile",
                "paper-intensity illustration layer keeps graph nodes and edges editable",
                *reasons,
            ],
            "penalties": [],
        }
    ]


def dense_apply_variant(groups: Sequence[DenseGroup], family: str, variant: str) -> Dict[str, object]:
    options = dense_variant_options(family, variant)
    for group in groups:
        if group.layout == "process-region" and options.get("process_columns"):
            group.columns = int(options["process_columns"])
        elif group.layout == "method-grid" and options.get("method_columns"):
            group.columns = int(options["method_columns"])
        elif group.layout == "report-sidebar" and options.get("report_columns"):
            group.columns = int(options["report_columns"])
        elif group.layout == "output-stream" and options.get("output_columns"):
            group.columns = int(options["output_columns"])
    return options


def _dense_layout_threaded_report(groups: Sequence[DenseGroup], raw: Dict[str, Any], variant: str = "compact-rail") -> Tuple[int, int]:
    body = dense_body(raw)
    max_width = float(body.get("max_width") or raw.get("max_width") or 1880)
    margin_x = 34.0
    options = dense_variant_options("threaded-report", variant)
    top_y = float(options.get("top_y") or 58.0)
    group_gap_x = float(options.get("gap_x") or 18.0)
    group_gap_y = float(options.get("gap_y") or 28.0)

    for group in groups:
        dense_prepare_group(group, raw)

    paired_groups = [group for group in groups if group.layout == "paired-inputs"]
    process_groups = [group for group in groups if group.layout == "process-region"]
    method_groups = [group for group in groups if group.layout == "method-grid"]
    sidebar_groups = [group for group in groups if group.layout == "report-sidebar"]
    output_groups = [group for group in groups if group.layout == "output-stream"]
    placed_ids: Set[str] = set()

    def row_width(row_groups: Sequence[DenseGroup]) -> float:
        if not row_groups:
            return 0.0
        return sum(group.width for group in row_groups) + group_gap_x * max(0, len(row_groups) - 1)

    input_col_width = max((group.width for group in paired_groups), default=0.0)
    sidebar_width = max((group.width for group in sidebar_groups), default=0.0)
    sidebar_extra = sidebar_width + group_gap_x if sidebar_groups else 0.0
    main_cap = max(520.0, max_width - margin_x * 2 - sidebar_extra)
    top_width = input_col_width + (group_gap_x if paired_groups and process_groups else 0.0) + row_width(process_groups)
    main_natural = max(620.0, min(main_cap, top_width), min(main_cap, row_width(method_groups)), min(main_cap, row_width(output_groups)))
    main_right = margin_x + min(main_cap, main_natural)
    max_right = margin_x
    max_bottom = top_y

    def place_rows(row_groups: Sequence[DenseGroup], start_x: float, start_y: float, right_limit: float) -> Tuple[float, float]:
        nonlocal max_right, max_bottom
        cursor_x = start_x
        cursor_y = start_y
        row_height = 0.0
        local_right = start_x
        for group in row_groups:
            if cursor_x > start_x and cursor_x + group.width > right_limit:
                cursor_y += row_height + group_gap_y
                cursor_x = start_x
                row_height = 0.0
            dense_place_group(group, raw, cursor_x, cursor_y)
            placed_ids.add(group.id)
            local_right = max(local_right, group.x + group.width)
            max_right = max(max_right, group.x + group.width)
            max_bottom = max(max_bottom, group.y + group.height)
            row_height = max(row_height, group.height)
            cursor_x += group.width + group_gap_x
        return local_right, cursor_y + row_height if row_groups else start_y

    input_bottom = top_y
    if paired_groups:
        _right, input_bottom = place_rows(paired_groups, margin_x, top_y, margin_x + input_col_width)

    process_x = margin_x + input_col_width + group_gap_x if paired_groups else margin_x
    process_right, process_bottom = place_rows(process_groups, process_x, top_y, main_right)
    main_right = max(main_right, process_right)

    method_y = max(input_bottom, process_bottom, top_y) + (group_gap_y if method_groups and (paired_groups or process_groups) else 0.0)
    method_right, method_bottom = place_rows(method_groups, margin_x, method_y, main_right)
    main_right = max(main_right, method_right)

    if sidebar_groups:
        sidebar_x = max(main_right + group_gap_x, max_right + group_gap_x)
        sidebar_y = top_y + 4.0 + float(options.get("sidebar_nudge_y") or 0.0)
        _sidebar_right, _sidebar_bottom = place_rows(sidebar_groups, sidebar_x, sidebar_y, sidebar_x + sidebar_width)

    output_y = max(max_bottom, method_bottom, process_bottom, input_bottom) + (group_gap_y if output_groups else 0.0)
    output_x = margin_x
    output_limit = max(main_right, margin_x + row_width(output_groups))
    if options.get("output_mode") == "side-tail" and sidebar_groups:
        output_x = max(main_right + group_gap_x, max_right + group_gap_x)
        output_limit = output_x + max(300.0, row_width(output_groups))
    output_right, _output_bottom = place_rows(output_groups, output_x, output_y, output_limit)
    main_right = max(main_right, output_right)

    remaining_groups = [group for group in groups if group.id not in placed_ids]
    if remaining_groups:
        place_rows(remaining_groups, margin_x, max_bottom + group_gap_y, max(main_right, margin_x + row_width(remaining_groups)))

    width = int(max(820.0, max_right + margin_x))
    height = int(max_bottom + 24.0)
    return width, height


def _dense_layout_split_core(groups: Sequence[DenseGroup], raw: Dict[str, Any], variant: str = "paired-blocks") -> Tuple[int, int]:
    dense_prepare_groups(groups, raw)
    options = dense_variant_options("split-core", variant)
    sets = dense_group_sets(groups)
    margin_x = 34.0
    top_y = 58.0
    gap_x = float(options.get("gap_x") or 18.0)
    gap_y = float(options.get("gap_y") or 28.0)
    input_width = max((group.width for group in sets["paired"]), default=0.0)
    process_x = margin_x + input_width + (gap_x if input_width else 0.0)
    top_right = process_x + max(520.0, dense_row_width(sets["process"], gap_x))
    used: Set[str] = set()
    if sets["paired"]:
        dense_place_rows(sets["paired"], raw, margin_x, top_y, margin_x + input_width, gap_x, gap_y)
        used.update(group.id for group in sets["paired"])
    process_right, process_bottom = dense_place_rows(sets["process"], raw, process_x, top_y, top_right, gap_x, gap_y)
    used.update(group.id for group in sets["process"])
    method_y = max(process_bottom, max((group.y + group.height for group in sets["paired"]), default=top_y)) + gap_y
    method_right, method_bottom = dense_place_rows(sets["method"], raw, margin_x, method_y, max(process_right, margin_x + dense_row_width(sets["method"], gap_x)), gap_x, gap_y)
    if options.get("method_stagger"):
        stagger = float(options["method_stagger"])
        for index, group in enumerate(sets["method"]):
            if index % 2 == 1:
                group.y += stagger
                for node in group.nodes:
                    node.y += stagger
    used.update(group.id for group in sets["method"])
    if sets["sidebar"]:
        sidebar_x = method_right + gap_x
        dense_place_rows(sets["sidebar"], raw, sidebar_x, method_y + 10.0, sidebar_x + max(group.width for group in sets["sidebar"]), gap_x, gap_y)
        used.update(group.id for group in sets["sidebar"])
    output_y = max((group.y + group.height for group in groups if group.id in used), default=method_bottom) + gap_y
    dense_place_rows(sets["output"], raw, margin_x, output_y, max(method_right, margin_x + dense_row_width(sets["output"], gap_x)), gap_x, gap_y)
    used.update(group.id for group in sets["output"])
    remaining = [group for group in groups if group.id not in used]
    if remaining:
        dense_place_rows(remaining, raw, margin_x, max(group.y + group.height for group in groups if group.id in used) + gap_y, margin_x + dense_row_width(remaining, gap_x), gap_x, gap_y)
    return dense_layout_bounds(groups)


def _dense_layout_swimlane_return(groups: Sequence[DenseGroup], raw: Dict[str, Any], variant: str = "long-return") -> Tuple[int, int]:
    dense_prepare_groups(groups, raw)
    options = dense_variant_options("swimlane-return", variant)
    sets = dense_group_sets(groups)
    margin_x = 34.0
    top_y = 58.0
    gap_x = float(options.get("gap_x") or 18.0)
    gap_y = float(options.get("gap_y") or 34.0)
    upper = sets["paired"] + sets["process"] + sets["method"][:1]
    upper_right, upper_bottom = dense_place_rows(upper, raw, margin_x, top_y, margin_x + max(820.0, dense_row_width(upper, gap_x)), gap_x, gap_y)
    used = {group.id for group in upper}
    extra_methods = sets["method"][1:]
    if extra_methods:
        extra_right, extra_bottom = dense_place_rows(extra_methods, raw, margin_x, upper_bottom + gap_y, max(upper_right, margin_x + dense_row_width(extra_methods, gap_x)), gap_x, gap_y)
        upper_right = max(upper_right, extra_right)
        upper_bottom = max(upper_bottom, extra_bottom)
        used.update(group.id for group in extra_methods)
    if sets["sidebar"]:
        sidebar_x = upper_right + gap_x
        dense_place_rows(sets["sidebar"], raw, sidebar_x, top_y + 4.0, sidebar_x + max(group.width for group in sets["sidebar"]), gap_x, gap_y)
        used.update(group.id for group in sets["sidebar"])
    output_y = upper_bottom + gap_y
    output_right, _output_bottom = dense_place_rows(sets["output"], raw, margin_x, output_y, max(upper_right, margin_x + dense_row_width(sets["output"], gap_x)), gap_x, gap_y)
    if options.get("return_lane", True):
        for group in sets["output"]:
            dense_reverse_group_nodes(group)
    used.update(group.id for group in sets["output"])
    remaining = [group for group in groups if group.id not in used]
    if remaining:
        dense_place_rows(remaining, raw, margin_x, output_y + max((group.height for group in sets["output"]), default=0.0) + gap_y, max(output_right, margin_x + dense_row_width(remaining, gap_x)), gap_x, gap_y)
    return dense_layout_bounds(groups)


def _dense_layout_hub_and_workers(groups: Sequence[DenseGroup], raw: Dict[str, Any], variant: str = "radial-workers") -> Tuple[int, int]:
    dense_prepare_groups(groups, raw)
    options = dense_variant_options("hub-and-workers", variant)
    sets = dense_group_sets(groups)
    margin_x = 34.0
    top_y = 58.0
    gap_x = float(options.get("gap_x") or 24.0)
    gap_y = float(options.get("gap_y") or 26.0)
    input_width = max((group.width for group in sets["paired"]), default=0.0)
    hub_x = margin_x + input_width + (float(options.get("hub_gap") or gap_x) if input_width else 0.0)
    if sets["paired"]:
        dense_place_rows(sets["paired"], raw, margin_x, top_y + 32.0, margin_x + input_width, gap_x, gap_y)
    process_right, process_bottom = dense_place_rows(sets["process"], raw, hub_x, top_y, hub_x + max(360.0, dense_row_width(sets["process"], gap_x)), gap_x, gap_y)
    first_method_y = process_bottom + gap_y
    left_methods = sets["method"][0::2]
    right_methods = sets["method"][1::2]
    left_right, left_bottom = dense_place_rows(left_methods, raw, margin_x, first_method_y, margin_x + max(340.0, dense_row_width(left_methods[:1], gap_x)), gap_x, gap_y)
    right_x = max(process_right + gap_x, left_right + gap_x)
    right_right, right_bottom = dense_place_rows(right_methods, raw, right_x, first_method_y, right_x + max(340.0, dense_row_width(right_methods[:1], gap_x)), gap_x, gap_y)
    core_right = max(process_right, left_right, right_right)
    core_bottom = max(process_bottom, left_bottom, right_bottom)
    if sets["sidebar"]:
        sidebar_x = core_right + gap_x
        dense_place_rows(sets["sidebar"], raw, sidebar_x, top_y + 18.0, sidebar_x + max(group.width for group in sets["sidebar"]), gap_x, gap_y)
    dense_place_rows(sets["output"], raw, hub_x, core_bottom + gap_y, max(core_right, hub_x + dense_row_width(sets["output"], gap_x)), gap_x, gap_y)
    placed = {group.id for group in sets["paired"] + sets["process"] + sets["method"] + sets["sidebar"] + sets["output"]}
    remaining = [group for group in groups if group.id not in placed]
    if remaining:
        dense_place_rows(remaining, raw, margin_x, core_bottom + gap_y * 2, margin_x + dense_row_width(remaining, gap_x), gap_x, gap_y)
    return dense_layout_bounds(groups)


def _dense_layout_stacked_protocol(groups: Sequence[DenseGroup], raw: Dict[str, Any], variant: str = "narrow-spine") -> Tuple[int, int]:
    dense_prepare_groups(groups, raw)
    options = dense_variant_options("stacked-protocol", variant)
    sets = dense_group_sets(groups)
    margin_x = 34.0
    top_y = 58.0
    gap_x = float(options.get("gap_x") or 22.0)
    gap_y = float(options.get("gap_y") or 22.0)
    protocol_groups = sets["paired"] + sets["process"] + sets["method"] + sets["output"]
    max_protocol_width = max((group.width for group in protocol_groups), default=360.0)
    cursor_y = top_y
    for index, group in enumerate(protocol_groups):
        zig = 12.0 if options.get("zigzag") and index % 2 == 1 else 0.0
        dense_place_group(group, raw, margin_x + (max_protocol_width - group.width) / 2 + zig, cursor_y)
        cursor_y += group.height + gap_y
    if sets["sidebar"]:
        sidebar_x = margin_x + max_protocol_width + gap_x
        sidebar_y = top_y + 28.0 + float(options.get("sidebar_nudge_y") or 0.0)
        dense_place_rows(sets["sidebar"], raw, sidebar_x, sidebar_y, sidebar_x + max(group.width for group in sets["sidebar"]), gap_x, gap_y)
    placed = {group.id for group in protocol_groups + sets["sidebar"]}
    remaining = [group for group in groups if group.id not in placed]
    if remaining:
        dense_place_rows(remaining, raw, margin_x + max_protocol_width + gap_x, cursor_y, margin_x + max_protocol_width + gap_x + dense_row_width(remaining, gap_x), gap_x, gap_y)
    return dense_layout_bounds(groups)


def dense_layout(groups: Sequence[DenseGroup], raw: Dict[str, Any], family: str = "threaded-report", variant: str = "") -> Tuple[int, int]:
    selected = family if family in DENSE_LAYOUT_FAMILIES else "threaded-report"
    selected_variant = variant or ""
    if selected == "split-core":
        return _dense_layout_split_core(groups, raw, selected_variant or "paired-blocks")
    if selected == "swimlane-return":
        return _dense_layout_swimlane_return(groups, raw, selected_variant or "long-return")
    if selected == "hub-and-workers":
        return _dense_layout_hub_and_workers(groups, raw, selected_variant or "radial-workers")
    if selected == "stacked-protocol":
        return _dense_layout_stacked_protocol(groups, raw, selected_variant or "narrow-spine")
    return _dense_layout_threaded_report(groups, raw, selected_variant or "compact-rail")


def dense_prepare_node_dag(node: DenseNode, base_width: float = 124.0) -> None:
    label = node.compact_label or node.label
    node.width = base_width
    if node.shape == "diamond":
        node.width = max(108.0, base_width - 4.0)
        node.height = 38.0
    elif node.shape == "tag":
        node.width = max(106.0, base_width - 10.0)
        node.height = 30.0 if not node.meta else 34.0
    elif node.shape == "worker":
        node.width = max(108.0, base_width - 8.0)
        node.height = 31.0 if not node.meta else 35.0
    elif node.shape == "stack":
        node.width = max(112.0, base_width - 2.0)
        node.height = 32.0 if not node.meta else 36.0
    else:
        node.width = max(112.0, base_width - 4.0)
        node.height = 31.0 if not node.meta else 35.0
    label_width = node.width - (28 if node.shape == "diamond" else 14)
    label_lines = wrap_text_block(label, label_width, 9)
    node.label_lines = limit_lines_with_ellipsis(label_lines, 2, label_width, 9)
    meta_lines = wrap_text_block(node.meta, label_width, 7) if node.meta else []
    node.meta_lines = limit_lines_with_ellipsis(meta_lines, 1, label_width, 7) if meta_lines else []


def dense_layout_bioinformatics_dag(
    groups: Sequence[DenseGroup],
    edges: Sequence[DenseEdge],
    raw: Dict[str, Any],
    variant: str = "ranked-lanes",
) -> Tuple[int, int]:
    body = dense_body(raw)
    base_width = float(body.get("node_width") or raw.get("node_width") or 124.0)
    for group in groups:
        for node in group.nodes:
            dense_prepare_node_dag(node, base_width)

    assignments = dense_dag_assignments(groups, edges)
    rank_ids = sorted({int(value["rank"]) for value in assignments.values()})
    rank_map = {rank: index for index, rank in enumerate(rank_ids)}
    max_node_width = max((node.width for group in groups for node in group.nodes), default=124.0)
    rank_gap = 54.0 if variant != "narrow-protocol" else 34.0
    lane_gap = 10.0
    margin_x = 30.0
    top_y = 72.0 if dense_style_profile(raw) == "colorful-bio-figure" else 58.0

    rank_to_nodes: Dict[int, List[DenseNode]] = {}
    for group in groups:
        for node in group.nodes:
            info = assignments.get(node.id, {"rank": 0.0, "lane": 0.0})
            rank = rank_map.get(int(info["rank"]), 0)
            rank_to_nodes.setdefault(rank, []).append(node)

    for rank, nodes in rank_to_nodes.items():
        nodes.sort(key=lambda item: (assignments.get(item.id, {}).get("lane", 0.0), item.group, item.order, item.id))

    if variant == "narrow-protocol":
        cursor_y = top_y
        max_rank_width = 0.0
        for rank in sorted(rank_to_nodes):
            nodes = rank_to_nodes[rank]
            row_width = sum(node.width for node in nodes) + max(0, len(nodes) - 1) * 8.0
            start_x = margin_x + max(0.0, (max_node_width * 2.2 - row_width) / 2)
            row_h = max((node.height for node in nodes), default=32.0)
            for index, node in enumerate(nodes):
                node.x = start_x + sum(nodes[i].width + 8.0 for i in range(index))
                node.y = cursor_y + (row_h - node.height) / 2
            max_rank_width = max(max_rank_width, row_width)
            cursor_y += row_h + 18.0
    else:
        max_col_height = 0.0
        max_rank_index = max(rank_to_nodes, default=0)
        sink_ranks = {max_rank_index}
        rank_columns: Dict[int, int] = {}
        rank_widths: Dict[int, float] = {}
        for rank in sorted(rank_to_nodes):
            nodes = rank_to_nodes[rank]
            cols = 2 if variant == "compact-sinks" and rank in sink_ranks and len(nodes) >= 4 else 3 if len(nodes) >= 9 else 2 if len(nodes) >= 5 else 1
            rank_columns[rank] = cols
            rank_widths[rank] = cols * max_node_width + max(0, cols - 1) * 8.0
            rows = int(math.ceil(len(nodes) / cols))
            row_heights = [
                max((nodes[index].height for index in range(row * cols, min(len(nodes), (row + 1) * cols))), default=32.0)
                for row in range(rows)
            ]
            col_height = sum(row_heights) + max(0, rows - 1) * lane_gap
            max_col_height = max(max_col_height, col_height)
        rank_x: Dict[int, float] = {}
        cursor_x = margin_x
        for rank in sorted(rank_to_nodes):
            rank_x[rank] = cursor_x
            cursor_x += rank_widths.get(rank, max_node_width) + rank_gap
        for rank in sorted(rank_to_nodes):
            nodes = rank_to_nodes[rank]
            cols = rank_columns.get(rank, 1)
            rows = int(math.ceil(len(nodes) / cols))
            row_heights = [
                max((nodes[index].height for index in range(row * cols, min(len(nodes), (row + 1) * cols))), default=32.0)
                for row in range(rows)
            ]
            col_height = sum(row_heights) + max(0, rows - 1) * lane_gap
            x = rank_x[rank]
            y = top_y + max(0.0, (max_col_height - col_height) / 2)
            if variant == "compact-sinks" and rank == max(rank_to_nodes):
                y = top_y + 6.0
            for index, node in enumerate(nodes):
                row = index // cols
                col = index % cols
                row_y = y + sum(row_heights[:row]) + row * lane_gap
                node.x = x + col * (max_node_width + 8.0) + (max_node_width - node.width) / 2
                node.y = row_y + (row_heights[row] - node.height) / 2

    for group in groups:
        if not group.nodes:
            continue
        pad_x = 8.0
        pad_top = 22.0
        pad_bottom = 8.0
        left = min(node.x for node in group.nodes) - pad_x
        top = min(node.y for node in group.nodes) - pad_top
        right = max(node.x + node.width for node in group.nodes) + pad_x
        bottom = max(node.y + node.height for node in group.nodes) + pad_bottom
        group.x = left
        group.y = top
        group.width = max(right - left, estimate_text_width(group.label, 9) + 18)
        group.height = bottom - top

    max_right = max((group.x + group.width for group in groups), default=820.0)
    max_bottom = max((group.y + group.height for group in groups), default=420.0)
    return int(max(760.0, max_right + 30.0)), int(max_bottom + 22.0)


def dense_visual_layout_raw(raw: Dict[str, Any]) -> Dict[str, Any]:
    visual_raw = dict(raw)
    body = dense_body(raw)
    if "node_width" not in visual_raw and "node_width" not in body:
        visual_raw["node_width"] = 126
    if "node_gap_x" not in visual_raw and "node_gap_x" not in body:
        visual_raw["node_gap_x"] = 10
    if "node_gap_y" not in visual_raw and "node_gap_y" not in body:
        visual_raw["node_gap_y"] = 10
    return visual_raw


def dense_group_signal(group: DenseGroup) -> str:
    node_text = " ".join(f"{node.label} {node.kind} {node.shape}" for node in group.nodes[:6])
    return f"{group.id} {group.label} {group.layout} {node_text}".lower()


def dense_split_visual_process_groups(process_groups: Sequence[DenseGroup]) -> Tuple[List[DenseGroup], List[DenseGroup]]:
    upstream: List[DenseGroup] = []
    synthesis: List[DenseGroup] = []
    synthesis_terms = [
        "integrat",
        "merge",
        "consensus",
        "downstream",
        "decision",
        "review",
        "model",
        "result",
        "final",
        "classif",
        "cluster",
    ]
    for group in process_groups:
        signal = dense_group_signal(group)
        if any(term in signal for term in synthesis_terms) and upstream:
            synthesis.append(group)
        else:
            upstream.append(group)
    if not synthesis and len(upstream) >= 3:
        synthesis.append(upstream.pop())
    return upstream, synthesis


def dense_layout_colorful_bio_figure(
    groups: Sequence[DenseGroup],
    edges: Sequence[DenseEdge],
    raw: Dict[str, Any],
    variant: str = "graphical-map",
    visual_candidate: Optional[Dict[str, object]] = None,
) -> Tuple[int, int]:
    visual_raw = dense_visual_layout_raw(raw)
    for group in groups:
        if group.layout == "method-grid" and len(group.nodes) >= 18:
            group.columns = max(group.columns or 0, 7)
        elif group.layout == "method-grid" and len(group.nodes) >= 10:
            group.columns = max(group.columns or 0, 4)
        elif group.layout == "process-region" and len(group.nodes) >= 18:
            group.columns = max(group.columns or 0, 6)
        elif group.layout == "process-region" and len(group.nodes) >= 7:
            group.columns = max(group.columns or 0, 4)
        elif group.layout == "report-sidebar" and len(group.nodes) >= 6:
            group.columns = max(group.columns or 0, 3)
        elif group.layout == "output-stream" and len(group.nodes) >= 5:
            group.columns = max(group.columns or 0, 8)
    dense_prepare_groups(groups, visual_raw)
    sets = dense_group_sets(groups)
    upstream_process, synthesis_process = dense_split_visual_process_groups(sets["process"])
    focal_anchor = str((visual_candidate or {}).get("focal_anchor") or "")
    if focal_anchor:
        focal_group_id = next((node.group for group in groups for node in group.nodes if node.id == focal_anchor), "")
        if focal_group_id:
            upstream_process = [group for group in upstream_process if group.id != focal_group_id] + [group for group in upstream_process if group.id == focal_group_id]
            synthesis_process = [group for group in synthesis_process if group.id != focal_group_id] + [group for group in synthesis_process if group.id == focal_group_id]

    margin_x = 36.0
    top_y = 76.0
    gap_x = 22.0
    gap_y = 20.0
    input_width = max((group.width for group in sets["paired"]), default=0.0)
    input_x = margin_x
    core_x = margin_x + input_width + (gap_x if input_width else 0.0)
    placed: Set[str] = set()

    paired_bottom = top_y
    if sets["paired"]:
        _paired_right, paired_bottom = dense_place_rows(
            sets["paired"],
            visual_raw,
            input_x,
            top_y + 82.0,
            input_x + input_width,
            gap_x,
            gap_y,
        )
        placed.update(group.id for group in sets["paired"])

    upstream_right, upstream_bottom = dense_place_rows(
        upstream_process,
        visual_raw,
        core_x,
        top_y,
        core_x + max(660.0, dense_row_width(upstream_process, gap_x)),
        gap_x,
        16.0,
    )
    placed.update(group.id for group in upstream_process)

    method_y = max(upstream_bottom + gap_y, top_y + 176.0)
    method_right, method_bottom = dense_place_rows(
        sets["method"],
        visual_raw,
        core_x + 32.0,
        method_y,
        core_x + 32.0 + max(700.0, dense_row_width(sets["method"], gap_x)),
        gap_x,
        18.0,
    )
    placed.update(group.id for group in sets["method"])

    synthesis_x = max(method_right + gap_x, upstream_right - 20.0)
    synthesis_y = method_y + 18.0
    synthesis_right, synthesis_bottom = dense_place_rows(
        synthesis_process,
        visual_raw,
        synthesis_x,
        synthesis_y,
        synthesis_x + max(360.0, dense_row_width(synthesis_process, gap_x)),
        gap_x,
        16.0,
    )
    placed.update(group.id for group in synthesis_process)

    core_right = max(upstream_right, method_right, synthesis_right, core_x + 680.0)
    core_bottom = max(upstream_bottom, method_bottom, synthesis_bottom, paired_bottom)

    if sets["sidebar"]:
        sidebar_x = core_right + gap_x
        dense_place_rows(
            sets["sidebar"],
            visual_raw,
            sidebar_x,
            top_y + 22.0,
            sidebar_x + max(group.width for group in sets["sidebar"]),
            gap_x,
            gap_y,
        )
        placed.update(group.id for group in sets["sidebar"])

    output_y = core_bottom + 34.0
    output_x = core_x + 12.0 if core_x > margin_x else margin_x
    output_right, output_bottom = dense_place_rows(
        sets["output"],
        visual_raw,
        output_x,
        output_y,
        output_x + max(920.0, dense_row_width(sets["output"], gap_x)),
        gap_x,
        16.0,
    )
    placed.update(group.id for group in sets["output"])

    remaining = [group for group in groups if group.id not in placed]
    if remaining:
        dense_place_rows(
            remaining,
            visual_raw,
            margin_x,
            max(output_bottom, core_bottom) + gap_y,
            margin_x + max(820.0, dense_row_width(remaining, gap_x)),
            gap_x,
            gap_y,
        )

    return dense_layout_bounds(groups, margin_x=36.0, margin_bottom=34.0)


SCENE_VARIANT_ROLE_OFFSETS: Dict[str, Dict[str, Tuple[float, float]]] = {
    "central-object-panels": {
        "sample-rail": (-18.0, 28.0),
        "prep-zone": (24.0, -14.0),
        "method-cluster": (-6.0, 38.0),
        "validation-panel": (28.0, -4.0),
        "result-panel": (70.0, -30.0),
        "output-terminal": (34.0, 44.0),
    },
    "hero-left-results": {
        "sample-rail": (-24.0, -8.0),
        "prep-zone": (-12.0, 10.0),
        "method-cluster": (76.0, 34.0),
        "validation-panel": (126.0, 8.0),
        "result-panel": (178.0, -18.0),
        "output-terminal": (150.0, 64.0),
    },
    "orbit-card-board": {
        "sample-rail": (-26.0, 74.0),
        "prep-zone": (22.0, -38.0),
        "method-cluster": (-54.0, 30.0),
        "validation-panel": (86.0, 52.0),
        "result-panel": (142.0, -56.0),
        "output-terminal": (50.0, 92.0),
    },
    "three-panel-story": {
        "sample-rail": (-36.0, -10.0),
        "prep-zone": (24.0, -8.0),
        "method-cluster": (42.0, 20.0),
        "validation-panel": (62.0, 36.0),
        "result-panel": (92.0, -12.0),
        "output-terminal": (118.0, 26.0),
    },
    "diagonal-storyboard": {
        "sample-rail": (-26.0, -22.0),
        "prep-zone": (12.0, 20.0),
        "method-cluster": (70.0, 60.0),
        "validation-panel": (122.0, 92.0),
        "result-panel": (168.0, 50.0),
        "output-terminal": (116.0, 126.0),
    },
    "cascade-with-zoom": {
        "sample-rail": (-20.0, -6.0),
        "prep-zone": (32.0, 14.0),
        "method-cluster": (82.0, 44.0),
        "validation-panel": (38.0, 104.0),
        "result-panel": (160.0, -10.0),
        "output-terminal": (104.0, 94.0),
    },
    "result-wall": {
        "sample-rail": (-10.0, 44.0),
        "prep-zone": (6.0, -20.0),
        "method-cluster": (-18.0, 34.0),
        "validation-panel": (74.0, 74.0),
        "result-panel": (160.0, -62.0),
        "output-terminal": (120.0, 70.0),
    },
    "bottom-result-gallery": {
        "sample-rail": (-18.0, -22.0),
        "prep-zone": (4.0, -16.0),
        "method-cluster": (22.0, -4.0),
        "validation-panel": (64.0, 32.0),
        "result-panel": (56.0, 118.0),
        "output-terminal": (86.0, 154.0),
    },
    "crescent-gallery": {
        "sample-rail": (-30.0, 34.0),
        "prep-zone": (16.0, -44.0),
        "method-cluster": (52.0, 12.0),
        "validation-panel": (116.0, 46.0),
        "result-panel": (166.0, -2.0),
        "output-terminal": (92.0, 122.0),
    },
    "orbit-panels": {
        "sample-rail": (-20.0, 16.0),
        "prep-zone": (20.0, -18.0),
        "method-cluster": (-28.0, 46.0),
        "validation-panel": (84.0, 24.0),
        "result-panel": (130.0, -24.0),
        "output-terminal": (64.0, 78.0),
    },
    "left-rail-orbit": {
        "sample-rail": (-52.0, -8.0),
        "prep-zone": (-8.0, 12.0),
        "method-cluster": (74.0, 38.0),
        "validation-panel": (116.0, 0.0),
        "result-panel": (162.0, 20.0),
        "output-terminal": (92.0, 96.0),
    },
    "nested-hub": {
        "sample-rail": (-16.0, 64.0),
        "prep-zone": (28.0, -42.0),
        "method-cluster": (-74.0, 8.0),
        "validation-panel": (48.0, 62.0),
        "result-panel": (138.0, -54.0),
        "output-terminal": (32.0, 112.0),
    },
    "stepped-cascade": {
        "sample-rail": (-22.0, -22.0),
        "prep-zone": (28.0, 6.0),
        "method-cluster": (76.0, 44.0),
        "validation-panel": (118.0, 86.0),
        "result-panel": (156.0, 40.0),
        "output-terminal": (98.0, 132.0),
    },
    "s-curve-panels": {
        "sample-rail": (-24.0, 18.0),
        "prep-zone": (42.0, -30.0),
        "method-cluster": (4.0, 66.0),
        "validation-panel": (118.0, 16.0),
        "result-panel": (154.0, -38.0),
        "output-terminal": (74.0, 120.0),
    },
    "top-left-to-bottom-right": {
        "sample-rail": (-28.0, -30.0),
        "prep-zone": (18.0, 8.0),
        "method-cluster": (72.0, 54.0),
        "validation-panel": (122.0, 98.0),
        "result-panel": (172.0, 48.0),
        "output-terminal": (128.0, 140.0),
    },
    "board-quadrants": {
        "sample-rail": (-18.0, -28.0),
        "prep-zone": (20.0, -34.0),
        "method-cluster": (-18.0, 56.0),
        "validation-panel": (124.0, 52.0),
        "result-panel": (150.0, -36.0),
        "output-terminal": (78.0, 116.0),
    },
    "staggered-panels": {
        "sample-rail": (-28.0, 32.0),
        "prep-zone": (32.0, -28.0),
        "method-cluster": (18.0, 28.0),
        "validation-panel": (88.0, 72.0),
        "result-panel": (160.0, -10.0),
        "output-terminal": (104.0, 112.0),
    },
    "layered-methods": {
        "sample-rail": (-16.0, 48.0),
        "prep-zone": (8.0, -30.0),
        "method-cluster": (36.0, 70.0),
        "validation-panel": (112.0, 18.0),
        "result-panel": (164.0, -34.0),
        "output-terminal": (96.0, 126.0),
    },
    "right-results-wall": {
        "sample-rail": (-30.0, 20.0),
        "prep-zone": (-4.0, -12.0),
        "method-cluster": (36.0, 46.0),
        "validation-panel": (92.0, 68.0),
        "result-panel": (184.0, -46.0),
        "output-terminal": (166.0, 84.0),
    },
    "bottom-gallery": {
        "sample-rail": (-20.0, -24.0),
        "prep-zone": (10.0, -10.0),
        "method-cluster": (46.0, 20.0),
        "validation-panel": (96.0, 70.0),
        "result-panel": (52.0, 140.0),
        "output-terminal": (100.0, 176.0),
    },
    "results-crescent": {
        "sample-rail": (-36.0, 28.0),
        "prep-zone": (10.0, -34.0),
        "method-cluster": (62.0, 18.0),
        "validation-panel": (136.0, 50.0),
        "result-panel": (184.0, -4.0),
        "output-terminal": (92.0, 136.0),
    },
    "dual-source-map": {
        "sample-rail": (-58.0, -4.0),
        "prep-zone": (-20.0, 66.0),
        "method-cluster": (72.0, 22.0),
        "validation-panel": (118.0, 72.0),
        "result-panel": (164.0, 4.0),
        "output-terminal": (96.0, 126.0),
    },
    "two-island-merge": {
        "sample-rail": (-44.0, -30.0),
        "prep-zone": (-6.0, 54.0),
        "method-cluster": (90.0, -8.0),
        "validation-panel": (128.0, 88.0),
        "result-panel": (172.0, 34.0),
        "output-terminal": (104.0, 142.0),
    },
    "parallel-assays": {
        "sample-rail": (-52.0, -24.0),
        "prep-zone": (8.0, 54.0),
        "method-cluster": (68.0, -22.0),
        "validation-panel": (124.0, 58.0),
        "result-panel": (178.0, 2.0),
        "output-terminal": (110.0, 118.0),
    },
}

SCENE_VARIANT_ROLE_STAGGER: Dict[str, Tuple[float, float]] = {
    "diagonal-storyboard": (34.0, 24.0),
    "cascade-with-zoom": (18.0, 28.0),
    "crescent-gallery": (-20.0, 22.0),
    "s-curve-panels": (24.0, -26.0),
    "staggered-panels": (28.0, 18.0),
    "results-crescent": (-18.0, 24.0),
    "dual-source-map": (22.0, 32.0),
    "parallel-assays": (30.0, -18.0),
}

SCENE_VARIANT_REVERSE_ROLES: Dict[str, Set[str]] = {
    "hero-left-results": {"method-cluster"},
    "orbit-card-board": {"result-panel"},
    "s-curve-panels": {"prep-zone", "output-terminal"},
    "staggered-panels": {"method-cluster"},
    "two-island-merge": {"sample-rail"},
    "parallel-assays": {"prep-zone"},
}


def dense_shift_group(group: DenseGroup, dx: float, dy: float) -> None:
    if not dx and not dy:
        return
    group.x += dx
    group.y += dy
    for node in group.nodes:
        node.x += dx
        node.y += dy


def dense_clamp_scene_min(groups: Sequence[DenseGroup], min_x: float = 32.0, min_y: float = 58.0) -> None:
    min_group_x = min((group.x for group in groups), default=min_x)
    min_group_y = min((group.y for group in groups), default=min_y)
    if min_group_x < min_x or min_group_y < min_y:
        dense_shift_x = max(0.0, min_x - min_group_x)
        dense_shift_y = max(0.0, min_y - min_group_y)
        for group in groups:
            dense_shift_group(group, dense_shift_x, dense_shift_y)


def dense_apply_scene_variant_offsets(groups: Sequence[DenseGroup], scene_plan: Dict[str, object]) -> None:
    variant = str(scene_plan.get("variant") or "")
    if variant not in SCENE_VARIANT_ROLE_OFFSETS:
        return
    roles = scene_plan.get("group_roles", {})
    roles = roles if isinstance(roles, dict) else {}
    offsets = SCENE_VARIANT_ROLE_OFFSETS[variant]
    stagger = SCENE_VARIANT_ROLE_STAGGER.get(variant, (12.0, 10.0))
    seen_by_role: Dict[str, int] = {}
    reverse_roles = SCENE_VARIANT_REVERSE_ROLES.get(variant, set())
    for group in groups:
        role = str(roles.get(group.id, "prep-zone"))
        seen = seen_by_role.get(role, 0)
        seen_by_role[role] = seen + 1
        dx, dy = offsets.get(role, (0.0, 0.0))
        local_stagger_x = stagger[0] * seen if seen else 0.0
        local_stagger_y = stagger[1] * seen if seen else 0.0
        dense_shift_group(group, dx + local_stagger_x, dy + local_stagger_y)
        if role in reverse_roles:
            dense_reverse_group_nodes(group)

    dense_clamp_scene_min(groups)


def dense_scene_role_for_group(group: DenseGroup, scene_plan: Dict[str, object]) -> str:
    roles = scene_plan.get("group_roles", {})
    if isinstance(roles, dict):
        return str(roles.get(group.id, group.scene_role or "prep-zone"))
    return group.scene_role or "prep-zone"


def dense_scene_group_bbox(group: DenseGroup, pad: float = 0.0) -> Tuple[float, float, float, float]:
    return (group.x - pad, group.y - pad, group.x + group.width + pad, group.y + group.height + pad)


def dense_scene_quadrant(x: float, y: float, center_x: float, center_y: float) -> str:
    if x < center_x and y < center_y:
        return "nw"
    if x >= center_x and y < center_y:
        return "ne"
    if x < center_x and y >= center_y:
        return "sw"
    return "se"


def dense_scene_quadrant_sign(quadrant: str) -> Tuple[float, float]:
    if quadrant == "nw":
        return (-1.0, -1.0)
    if quadrant == "ne":
        return (1.0, -1.0)
    if quadrant == "sw":
        return (-1.0, 1.0)
    return (1.0, 1.0)


def dense_scene_distribution_metrics(
    groups: Sequence[DenseGroup],
    scene_plan: Optional[Dict[str, object]] = None,
    width: Optional[float] = None,
    height: Optional[float] = None,
) -> Dict[str, object]:
    placed = [group for group in groups if group.width > 0 and group.height > 0]
    if not placed:
        return {
            "status": "empty",
            "score": 0.0,
            "group_count": 0,
            "quadrant_shares": {"nw": 0.0, "ne": 0.0, "sw": 0.0, "se": 0.0},
            "max_quadrant": "",
            "max_quadrant_share": 0.0,
        }

    scene_plan = scene_plan or {}
    min_x = min(group.x for group in placed)
    min_y = min(group.y for group in placed)
    max_right = max(group.x + group.width for group in placed)
    max_bottom = max(group.y + group.height for group in placed)
    content_width = max(1.0, max_right - min_x)
    content_height = max(1.0, max_bottom - min_y)
    viewport_width = float(width or max(820.0, max_right + 46.0))
    viewport_height = float(height or max_bottom + 76.0)
    content_center_x = min_x + content_width / 2.0
    content_center_y = min_y + content_height / 2.0
    quadrant_weights = {"nw": 0.0, "ne": 0.0, "sw": 0.0, "se": 0.0}
    group_records: List[Dict[str, object]] = []
    weighted_x = 0.0
    weighted_y = 0.0
    total_weight = 0.0

    for group in placed:
        role = dense_scene_role_for_group(group, scene_plan)
        center_x = group.x + group.width / 2.0
        center_y = group.y + group.height / 2.0
        area = max(1.0, group.width * group.height)
        role_weight = 1.15 if role in {"method-cluster", "result-panel"} else 1.05 if role in {"validation-panel", "output-terminal"} else 1.0
        weight = math.sqrt(area) * role_weight * (1.0 + min(1.8, len(group.nodes) / 10.0))
        quadrant = dense_scene_quadrant(center_x, center_y, content_center_x, content_center_y)
        quadrant_weights[quadrant] += weight
        weighted_x += center_x * weight
        weighted_y += center_y * weight
        total_weight += weight
        group_records.append(
            {
                "id": group.id,
                "role": role,
                "quadrant": quadrant,
                "center": {"x": round(center_x, 1), "y": round(center_y, 1)},
                "bbox": [round(group.x, 1), round(group.y, 1), round(group.x + group.width, 1), round(group.y + group.height, 1)],
                "weight": round(weight, 2),
            }
        )

    shares = {key: (value / total_weight if total_weight else 0.0) for key, value in quadrant_weights.items()}
    max_quadrant = max(shares, key=lambda key: shares[key])
    min_quadrant = min(shares, key=lambda key: shares[key])
    max_share = shares[max_quadrant]
    empty_quadrants = sum(1 for value in shares.values() if value < 0.055)
    mass_x = weighted_x / total_weight if total_weight else content_center_x
    mass_y = weighted_y / total_weight if total_weight else content_center_y
    center_offset_x = abs(mass_x - content_center_x) / content_width
    center_offset_y = abs(mass_y - content_center_y) / content_height
    margin_left = min_x
    margin_top = min_y
    margin_right = max(0.0, viewport_width - max_right)
    margin_bottom = max(0.0, viewport_height - max_bottom)
    edge_margin_imbalance = (
        abs(margin_left - margin_right) / max(1.0, viewport_width)
        + abs(margin_top - margin_bottom) / max(1.0, viewport_height)
    )
    overlap_count = 0
    near_collision_count = 0
    collision_pairs: List[Dict[str, object]] = []
    for index, first in enumerate(placed):
        a = dense_scene_group_bbox(first, 0.0)
        for second in placed[index + 1:]:
            b = dense_scene_group_bbox(second, 0.0)
            overlap_x = min(a[2], b[2]) - max(a[0], b[0])
            overlap_y = min(a[3], b[3]) - max(a[1], b[1])
            if overlap_x > 0 and overlap_y > 0:
                overlap_count += 1
                collision_pairs.append(
                    {
                        "type": "overlap",
                        "a": first.id,
                        "b": second.id,
                        "overlap_x": round(overlap_x, 1),
                        "overlap_y": round(overlap_y, 1),
                    }
                )
                continue
            gap_x = max(0.0, max(a[0], b[0]) - min(a[2], b[2]))
            gap_y = max(0.0, max(a[1], b[1]) - min(a[3], b[3]))
            if math.hypot(gap_x, gap_y) < 12.0:
                near_collision_count += 1
                collision_pairs.append(
                    {
                        "type": "near",
                        "a": first.id,
                        "b": second.id,
                        "gap_x": round(gap_x, 1),
                        "gap_y": round(gap_y, 1),
                    }
                )

    bbox_area = content_width * content_height
    viewport_area = max(1.0, viewport_width * viewport_height)
    dead_space_ratio = max(0.0, min(1.0, 1.0 - bbox_area / viewport_area))
    score = 10.0
    score -= max(0.0, max_share - 0.62) * 14.0
    score -= max(0.0, center_offset_x - 0.22) * 8.0
    score -= max(0.0, center_offset_y - 0.22) * 8.0
    if len(placed) >= 6:
        score -= max(0, empty_quadrants - 1) * 0.45
    score -= min(2.5, overlap_count * 0.75 + near_collision_count * 0.18)
    score -= min(1.2, max(0.0, edge_margin_imbalance - 0.28) * 2.2)
    score = max(0.0, min(10.0, score))
    status = "good" if score >= 7.2 and max_share <= 0.68 and overlap_count == 0 and near_collision_count == 0 else "warn"

    return {
        "status": status,
        "score": round(score, 2),
        "group_count": len(placed),
        "content_bbox": [round(min_x, 1), round(min_y, 1), round(max_right, 1), round(max_bottom, 1)],
        "viewport": {"width": round(viewport_width, 1), "height": round(viewport_height, 1)},
        "quadrant_shares": {key: round(value, 3) for key, value in shares.items()},
        "max_quadrant": max_quadrant,
        "min_quadrant": min_quadrant,
        "max_quadrant_share": round(max_share, 3),
        "empty_quadrants": empty_quadrants,
        "center_of_mass": {"x": round(mass_x, 1), "y": round(mass_y, 1)},
        "center_offset": {"x": round(center_offset_x, 3), "y": round(center_offset_y, 3)},
        "dead_space_ratio": round(dead_space_ratio, 3),
        "edge_margin_imbalance": round(edge_margin_imbalance, 3),
        "overlap_count": overlap_count,
        "near_collision_count": near_collision_count,
        "collision_pairs": collision_pairs[:12],
        "groups": group_records,
    }


DENSE_SCENE_REBALANCE_FLEX = {
    "prep-zone": 1.0,
    "validation-panel": 0.95,
    "output-terminal": 0.86,
    "sample-rail": 0.78,
    "result-panel": 0.72,
    "method-cluster": 0.58,
}


def dense_scene_snapshot(groups: Sequence[DenseGroup]) -> List[Tuple[DenseGroup, float, float, List[Tuple[DenseNode, float, float]]]]:
    return [(group, group.x, group.y, [(node, node.x, node.y) for node in group.nodes]) for group in groups]


def dense_scene_restore(snapshot: Sequence[Tuple[DenseGroup, float, float, List[Tuple[DenseNode, float, float]]]]) -> None:
    for group, group_x, group_y, nodes in snapshot:
        group.x = group_x
        group.y = group_y
        for node, node_x, node_y in nodes:
            node.x = node_x
            node.y = node_y


def dense_rebalance_scene_distribution(
    groups: Sequence[DenseGroup],
    scene_plan: Dict[str, object],
    width: float,
    height: float,
) -> Dict[str, object]:
    before = dense_scene_distribution_metrics(groups, scene_plan, width, height)
    if len(groups) < 3:
        scene_plan["scene_distribution_metrics"] = before
        scene_plan["content_balance"] = str(before.get("status") or "empty")
        return before

    applied: List[Dict[str, object]] = []
    current = before
    id_to_group = {group.id: group for group in groups}
    for _iteration in range(6):
        max_share = float(current.get("max_quadrant_share") or 0.0)
        center_offset = current.get("center_offset", {})
        center_x_offset = float(center_offset.get("x", 0.0)) if isinstance(center_offset, dict) else 0.0
        center_y_offset = float(center_offset.get("y", 0.0)) if isinstance(center_offset, dict) else 0.0
        if (
            max_share <= 0.62
            and center_x_offset <= 0.22
            and center_y_offset <= 0.22
            and int(current.get("overlap_count") or 0) == 0
            and int(current.get("near_collision_count") or 0) == 0
        ):
            break

        collision_pairs = current.get("collision_pairs", [])
        if isinstance(collision_pairs, list) and collision_pairs:
            pair = next((item for item in collision_pairs if isinstance(item, dict) and item.get("type") == "overlap"), collision_pairs[0])
            if isinstance(pair, dict):
                first = id_to_group.get(str(pair.get("a") or ""))
                second = id_to_group.get(str(pair.get("b") or ""))
                if first is not None and second is not None:
                    first_role = dense_scene_role_for_group(first, scene_plan)
                    second_role = dense_scene_role_for_group(second, scene_plan)
                    first_flex = DENSE_SCENE_REBALANCE_FLEX.get(first_role, 0.65)
                    second_flex = DENSE_SCENE_REBALANCE_FLEX.get(second_role, 0.65)
                    attempts = (
                        [(first, second, first_role), (second, first, second_role)]
                        if first_flex >= second_flex
                        else [(second, first, second_role), (first, second, first_role)]
                    )
                    accepted_collision_move = False
                    for movable, anchor, movable_role in attempts:
                        movable_cx = movable.x + movable.width / 2.0
                        movable_cy = movable.y + movable.height / 2.0
                        anchor_cx = anchor.x + anchor.width / 2.0
                        anchor_cy = anchor.y + anchor.height / 2.0
                        dx_dir = 1.0 if movable_cx >= anchor_cx else -1.0
                        dy_dir = 1.0 if movable_cy >= anchor_cy else -1.0
                        overlap_x = float(pair.get("overlap_x") or 0.0)
                        overlap_y = float(pair.get("overlap_y") or 0.0)
                        if overlap_x and overlap_y and overlap_x <= overlap_y:
                            move_options = [
                                (dx_dir * min(114.0, overlap_x + 18.0), dy_dir * 8.0),
                                (dx_dir * 8.0, dy_dir * min(96.0, overlap_y + 18.0)),
                            ]
                        elif overlap_x and overlap_y:
                            move_options = [
                                (dx_dir * 8.0, dy_dir * min(96.0, overlap_y + 18.0)),
                                (dx_dir * min(114.0, overlap_x + 18.0), dy_dir * 8.0),
                            ]
                        else:
                            move_options = [(dx_dir * 22.0, dy_dir * 18.0), (dx_dir * 34.0, 0.0), (0.0, dy_dir * 28.0)]
                        for dx, dy in move_options:
                            snapshot = dense_scene_snapshot(groups)
                            dense_shift_group(movable, dx, dy)
                            dense_clamp_scene_min(groups)
                            candidate_width, candidate_height = dense_layout_bounds(groups, margin_x=46.0, margin_bottom=76.0)
                            candidate_metrics = dense_scene_distribution_metrics(groups, scene_plan, candidate_width, candidate_height)
                            overlap_reduced = int(candidate_metrics.get("overlap_count") or 0) < int(current.get("overlap_count") or 0)
                            collision_reduced = len(candidate_metrics.get("collision_pairs", []) or []) < len(current.get("collision_pairs", []) or [])
                            score_ok = float(candidate_metrics.get("score") or 0.0) + 0.30 >= float(current.get("score") or 0.0)
                            if overlap_reduced or (collision_reduced and score_ok):
                                applied.append(
                                    {
                                        "group": movable.id,
                                        "role": movable_role,
                                        "dx": round(dx, 1),
                                        "dy": round(dy, 1),
                                        "reason": "resolve panel collision",
                                    }
                                )
                                current = candidate_metrics
                                accepted_collision_move = True
                                break
                            dense_scene_restore(snapshot)
                        if accepted_collision_move:
                            break
                    if accepted_collision_move:
                        continue

        source_quadrant = str(current.get("max_quadrant") or "")
        target_quadrant = str(current.get("min_quadrant") or "")
        if not source_quadrant or not target_quadrant or source_quadrant == target_quadrant:
            break
        source_sign = dense_scene_quadrant_sign(source_quadrant)
        target_sign = dense_scene_quadrant_sign(target_quadrant)
        dx_dir = 0.0 if target_sign[0] == source_sign[0] else target_sign[0]
        dy_dir = 0.0 if target_sign[1] == source_sign[1] else target_sign[1]
        if dx_dir == 0.0 and center_x_offset > 0.22:
            dx_dir = -source_sign[0]
        if dy_dir == 0.0 and center_y_offset > 0.22:
            dy_dir = -source_sign[1]
        if dx_dir == 0.0 and dy_dir == 0.0:
            break

        content_bbox = current.get("content_bbox", [32.0, 58.0, width, height])
        content_width = max(1.0, float(content_bbox[2]) - float(content_bbox[0])) if isinstance(content_bbox, list) and len(content_bbox) >= 4 else width
        content_height = max(1.0, float(content_bbox[3]) - float(content_bbox[1])) if isinstance(content_bbox, list) and len(content_bbox) >= 4 else height
        magnitude_x = min(124.0, max(42.0, content_width * 0.085))
        magnitude_y = min(96.0, max(34.0, content_height * 0.085))
        group_records = current.get("groups", [])
        candidates: List[Tuple[DenseGroup, str, float]] = []
        if isinstance(group_records, list):
            for record in group_records:
                if not isinstance(record, dict) or str(record.get("quadrant")) != source_quadrant:
                    continue
                group = id_to_group.get(str(record.get("id") or ""))
                if group is None:
                    continue
                role = dense_scene_role_for_group(group, scene_plan)
                flex = DENSE_SCENE_REBALANCE_FLEX.get(role, 0.65)
                candidates.append((group, role, flex * float(record.get("weight") or 1.0)))
        if not candidates:
            break
        candidates.sort(key=lambda item: item[2], reverse=True)
        move_count = max(1, min(3, math.ceil(len(candidates) * 0.48)))
        snapshot = dense_scene_snapshot(groups)
        moves: List[Dict[str, object]] = []
        for index, (group, role, weighted_flex) in enumerate(candidates[:move_count]):
            flex = DENSE_SCENE_REBALANCE_FLEX.get(role, 0.65)
            taper = max(0.52, 1.0 - index * 0.18)
            dx = dx_dir * magnitude_x * flex * taper
            dy = dy_dir * magnitude_y * flex * taper
            dense_shift_group(group, dx, dy)
            moves.append(
                {
                    "group": group.id,
                    "role": role,
                    "dx": round(dx, 1),
                    "dy": round(dy, 1),
                    "from": source_quadrant,
                    "toward": target_quadrant,
                    "weight": round(weighted_flex, 2),
                }
            )
        dense_clamp_scene_min(groups)
        candidate_width, candidate_height = dense_layout_bounds(groups, margin_x=46.0, margin_bottom=76.0)
        candidate_metrics = dense_scene_distribution_metrics(groups, scene_plan, candidate_width, candidate_height)
        if float(candidate_metrics.get("score") or 0.0) + 0.05 < float(current.get("score") or 0.0):
            dense_scene_restore(snapshot)
            break
        applied.extend(moves)
        current = candidate_metrics

    final_width, final_height = dense_layout_bounds(groups, margin_x=46.0, margin_bottom=76.0)
    final_metrics = dense_scene_distribution_metrics(groups, scene_plan, final_width, final_height)
    final_metrics["before"] = before
    final_metrics["rebalance_moves"] = applied
    scene_plan["scene_distribution_metrics"] = final_metrics
    scene_plan["content_balance"] = str(final_metrics.get("status") or "warn")
    return final_metrics


def dense_scene_layout_raw(raw: Dict[str, Any]) -> Dict[str, Any]:
    scene_raw = dense_visual_layout_raw(raw)
    body = dense_body(raw)
    if "node_width" not in scene_raw and "node_width" not in body:
        scene_raw["node_width"] = 122
    if "node_gap_x" not in scene_raw and "node_gap_x" not in body:
        scene_raw["node_gap_x"] = 9
    if "node_gap_y" not in scene_raw and "node_gap_y" not in body:
        scene_raw["node_gap_y"] = 9
    return scene_raw


def dense_scene_group_roles(groups: Sequence[DenseGroup], scene_plan: Dict[str, object]) -> Dict[str, List[DenseGroup]]:
    raw_roles = scene_plan.get("group_roles", {})
    roles = raw_roles if isinstance(raw_roles, dict) else {}
    grouped: Dict[str, List[DenseGroup]] = {
        "sample-rail": [],
        "prep-zone": [],
        "method-cluster": [],
        "validation-panel": [],
        "result-panel": [],
        "output-terminal": [],
    }
    for group in groups:
        role = str(roles.get(group.id, "prep-zone"))
        grouped.setdefault(role, []).append(group)
    return grouped


def dense_place_scene_roles(
    groups: Sequence[DenseGroup],
    raw: Dict[str, Any],
    placed_ids: Set[str],
    x: float,
    y: float,
    right_limit: float,
    gap_x: float = 18.0,
    gap_y: float = 20.0,
) -> Tuple[float, float]:
    row = [group for group in groups if group.id not in placed_ids]
    if not row:
        return x, y
    right, bottom = dense_place_rows(row, raw, x, y, right_limit, gap_x, gap_y)
    placed_ids.update(group.id for group in row)
    return right, bottom


def dense_layout_scientific_illustration(
    groups: Sequence[DenseGroup],
    edges: Sequence[DenseEdge],
    raw: Dict[str, Any],
    scene_plan: Dict[str, object],
) -> Tuple[int, int]:
    scene_raw = dense_scene_layout_raw(raw)
    roles = scene_plan.get("group_roles", {})
    roles = roles if isinstance(roles, dict) else {}
    boldness = str(scene_plan.get("boldness") or "balanced")
    for group in groups:
        role = str(roles.get(group.id, "prep-zone"))
        node_count = len(group.nodes)
        if role == "sample-rail":
            group.columns = 1
        elif role == "method-cluster":
            group.columns = 4 if boldness == "logic" and node_count >= 8 else 3 if node_count >= 5 else 2 if node_count >= 2 else 1
        elif role in {"result-panel", "validation-panel"}:
            group.columns = 2 if node_count >= 3 else 1
        elif role == "output-terminal":
            group.columns = 3 if boldness == "logic" and node_count >= 4 else 2 if node_count >= 2 else 1
        elif node_count >= 7:
            group.columns = 3
        elif node_count >= 4:
            group.columns = 2

    dense_prepare_groups(groups, scene_raw)
    by_role = dense_scene_group_roles(groups, scene_plan)
    sample_groups = by_role.get("sample-rail", [])
    prep_groups = by_role.get("prep-zone", [])
    method_groups = by_role.get("method-cluster", [])
    validation_groups = by_role.get("validation-panel", [])
    result_groups = by_role.get("result-panel", [])
    output_groups = by_role.get("output-terminal", [])
    family = str(scene_plan.get("family") or "central-hub-orbit")
    variant = str(scene_plan.get("variant") or "")
    margin_x = 42.0
    top_y = 76.0
    placed: Set[str] = set()

    if family == "graphical-abstract-core":
        dense_place_scene_roles(sample_groups, scene_raw, placed, margin_x, top_y + 160.0, margin_x + 220.0, 16.0, 16.0)
        dense_place_scene_roles(prep_groups, scene_raw, placed, margin_x + 320.0, top_y + 70.0, margin_x + 690.0, 18.0, 18.0)
        dense_place_scene_roles(method_groups, scene_raw, placed, margin_x + 250.0, top_y + 330.0, margin_x + 760.0, 16.0, 16.0)
        dense_place_scene_roles(validation_groups, scene_raw, placed, margin_x + 680.0, top_y + 265.0, margin_x + 940.0, 14.0, 16.0)
        dense_place_scene_roles(result_groups, scene_raw, placed, margin_x + 900.0, top_y + 72.0, margin_x + 1240.0, 14.0, 16.0)
        dense_place_scene_roles(output_groups, scene_raw, placed, margin_x + 760.0, top_y + 455.0, margin_x + 1280.0, 14.0, 16.0)
    elif family == "storyboard-panels":
        dense_place_scene_roles(sample_groups, scene_raw, placed, margin_x, top_y + 78.0, margin_x + 230.0, 14.0, 16.0)
        dense_place_scene_roles(prep_groups[:1], scene_raw, placed, margin_x + 230.0, top_y + 32.0, margin_x + 520.0, 14.0, 16.0)
        dense_place_scene_roles(prep_groups[1:] + method_groups[:1], scene_raw, placed, margin_x + 500.0, top_y + 150.0, margin_x + 820.0, 14.0, 16.0)
        dense_place_scene_roles(method_groups[1:] + validation_groups, scene_raw, placed, margin_x + 740.0, top_y + 262.0, margin_x + 1060.0, 14.0, 16.0)
        dense_place_scene_roles(result_groups + output_groups, scene_raw, placed, margin_x + 960.0, top_y + 70.0, margin_x + 1300.0, 14.0, 16.0)
    elif family == "results-gallery":
        dense_place_scene_roles(result_groups, scene_raw, placed, margin_x + 760.0, top_y + 34.0, margin_x + 1280.0, 14.0, 16.0)
        dense_place_scene_roles(output_groups, scene_raw, placed, margin_x + 700.0, top_y + 330.0, margin_x + 1300.0, 14.0, 16.0)
        dense_place_scene_roles(sample_groups, scene_raw, placed, margin_x, top_y + 156.0, margin_x + 220.0, 14.0, 16.0)
        dense_place_scene_roles(prep_groups, scene_raw, placed, margin_x + 260.0, top_y + 76.0, margin_x + 660.0, 16.0, 16.0)
        dense_place_scene_roles(method_groups + validation_groups, scene_raw, placed, margin_x + 280.0, top_y + 310.0, margin_x + 720.0, 14.0, 16.0)
    elif family == "diagonal-assay-cascade":
        cursor_x = margin_x
        cursor_y = top_y + 12.0
        for role_groups, dx, dy, limit in [
            (sample_groups, 0.0, 0.0, 310.0),
            (prep_groups[:1], 250.0, 78.0, 520.0),
            (prep_groups[1:] + method_groups[:1], 520.0, 150.0, 820.0),
            (method_groups[1:] + validation_groups, 760.0, 238.0, 1100.0),
            (result_groups, 980.0, 120.0, 1260.0),
            (output_groups, 620.0, 405.0, 1340.0),
        ]:
            dense_place_scene_roles(role_groups, scene_raw, placed, cursor_x + dx, cursor_y + dy, cursor_x + limit, 18.0, 18.0)
    elif family == "multi-panel-method-board":
        dense_place_scene_roles(sample_groups, scene_raw, placed, margin_x, top_y + 92.0, margin_x + 220.0, 16.0, 18.0)
        dense_place_scene_roles(prep_groups, scene_raw, placed, margin_x + 250.0, top_y, margin_x + 760.0, 18.0, 18.0)
        dense_place_scene_roles(method_groups[:1], scene_raw, placed, margin_x + 250.0, top_y + 190.0, margin_x + 640.0, 16.0, 18.0)
        dense_place_scene_roles(method_groups[1:] + validation_groups, scene_raw, placed, margin_x + 650.0, top_y + 172.0, margin_x + 1030.0, 16.0, 18.0)
        dense_place_scene_roles(result_groups, scene_raw, placed, margin_x + 1038.0, top_y + 38.0, margin_x + 1300.0, 14.0, 18.0)
        dense_place_scene_roles(output_groups, scene_raw, placed, margin_x + 280.0, top_y + 430.0, margin_x + 1280.0, 16.0, 18.0)
    elif family == "results-led-composition":
        dense_place_scene_roles(result_groups, scene_raw, placed, margin_x + 760.0, top_y, margin_x + 1260.0, 16.0, 18.0)
        dense_place_scene_roles(output_groups, scene_raw, placed, margin_x + 720.0, top_y + 250.0, margin_x + 1310.0, 16.0, 18.0)
        dense_place_scene_roles(sample_groups, scene_raw, placed, margin_x, top_y + 116.0, margin_x + 210.0, 16.0, 18.0)
        dense_place_scene_roles(prep_groups, scene_raw, placed, margin_x + 230.0, top_y + 32.0, margin_x + 640.0, 16.0, 18.0)
        dense_place_scene_roles(method_groups + validation_groups, scene_raw, placed, margin_x + 250.0, top_y + 235.0, margin_x + 720.0, 16.0, 18.0)
    elif family == "split-experiment-map":
        dense_place_scene_roles(sample_groups[:1], scene_raw, placed, margin_x, top_y + 42.0, margin_x + 230.0, 16.0, 18.0)
        dense_place_scene_roles(sample_groups[1:] + prep_groups[:1], scene_raw, placed, margin_x, top_y + 270.0, margin_x + 360.0, 16.0, 18.0)
        dense_place_scene_roles(prep_groups[1:] + method_groups[:1], scene_raw, placed, margin_x + 380.0, top_y + 44.0, margin_x + 780.0, 18.0, 18.0)
        dense_place_scene_roles(method_groups[1:] + validation_groups, scene_raw, placed, margin_x + 620.0, top_y + 254.0, margin_x + 1040.0, 18.0, 18.0)
        dense_place_scene_roles(result_groups, scene_raw, placed, margin_x + 980.0, top_y + 86.0, margin_x + 1270.0, 16.0, 18.0)
        dense_place_scene_roles(output_groups, scene_raw, placed, margin_x + 340.0, top_y + 485.0, margin_x + 1260.0, 16.0, 18.0)
    else:
        input_width = max((group.width for group in sample_groups), default=0.0)
        core_x = margin_x + input_width + (24.0 if input_width else 0.0)
        dense_place_scene_roles(sample_groups, scene_raw, placed, margin_x, top_y + 126.0, margin_x + max(210.0, input_width), 16.0, 18.0)
        dense_place_scene_roles(prep_groups, scene_raw, placed, core_x, top_y, core_x + 590.0, 18.0, 18.0)
        dense_place_scene_roles(method_groups, scene_raw, placed, core_x + 78.0, top_y + 210.0, core_x + 720.0, 18.0, 18.0)
        dense_place_scene_roles(validation_groups, scene_raw, placed, core_x + 600.0, top_y + 176.0, core_x + 930.0, 16.0, 18.0)
        dense_place_scene_roles(result_groups, scene_raw, placed, core_x + 850.0, top_y + 42.0, core_x + 1160.0, 14.0, 18.0)
        dense_place_scene_roles(output_groups, scene_raw, placed, core_x + 260.0, top_y + 445.0, core_x + 1180.0, 16.0, 18.0)

    remaining = [group for group in groups if group.id not in placed]
    if remaining:
        bottom = max((group.y + group.height for group in groups if group.id in placed), default=top_y)
        dense_place_scene_roles(remaining, scene_raw, placed, margin_x, bottom + 24.0, margin_x + 1180.0, 18.0, 18.0)

    dense_apply_scene_variant_offsets(groups, scene_plan)
    pre_balance_width, pre_balance_height = dense_layout_bounds(groups, margin_x=46.0, margin_bottom=76.0)
    dense_rebalance_scene_distribution(groups, scene_plan, pre_balance_width, pre_balance_height)
    return dense_layout_bounds(groups, margin_x=46.0, margin_bottom=76.0)


def dense_palette(theme: Dict[str, str], style_profile: str = "paper-linework") -> Dict[str, str]:
    if dense_is_illustration_style(style_profile):
        return {
            "page": "#fbfcff",
            "ink": "#1f2a3d",
            "muted": "#657085",
            "line": "#536a87",
            "report_line": "#8a6d3b",
            "group_fill": "#ffffff",
            "group_stroke": "#91a3bb",
            "title": "#1b2638",
            "subtitle": "#69768a",
            "accent": "#3c7fb1",
        }
    if style_profile == "bioinformatics-dag":
        return {
            "page": "#ffffff",
            "ink": "#242424",
            "muted": "#707070",
            "line": "#4b4b4b",
            "group_fill": "#ffffff",
            "group_stroke": "#777777",
            "title": "#242424",
            "subtitle": "#777777",
        }
    return {
        "page": "#ffffff",
        "ink": "#2b2b2b",
        "muted": "#666666",
        "line": "#505050",
        "group_fill": "#ffffff",
        "group_stroke": "#4c4c4c",
        "title": "#202020",
        "subtitle": "#666666",
    }


COLORFUL_GROUP_STYLES: Dict[str, Tuple[str, str, str]] = {
    "paired-inputs": ("#e9f5ff", "#75a9d6", "#2f78b7"),
    "process-region": ("#edf7f1", "#7dbb91", "#2c8a57"),
    "method-grid": ("#f2effb", "#9a86d6", "#6b55ba"),
    "report-sidebar": ("#fff7df", "#d8ae57", "#a97418"),
    "output-stream": ("#fceeee", "#d78a8a", "#b65050"),
}


def dense_colorful_group_style(group: DenseGroup) -> Tuple[str, str, str]:
    if group.layout in COLORFUL_GROUP_STYLES:
        return COLORFUL_GROUP_STYLES[group.layout]
    signal = f"{group.id} {group.label}".lower()
    if any(term in signal for term in ["input", "source", "sample"]):
        return COLORFUL_GROUP_STYLES["paired-inputs"]
    if any(term in signal for term in ["output", "export", "report", "figure"]):
        return COLORFUL_GROUP_STYLES["output-stream"]
    return ("#f4f6fb", "#9aa9bf", "#60718a")


def dense_node_colors(node: DenseNode, style_profile: str = "paper-linework") -> Tuple[str, str]:
    if dense_is_illustration_style(style_profile):
        signal = f"{node.group} {node.kind} {node.shape}".lower()
        if node.kind == "input" or "input" in signal:
            return "#dff0ff", "#2f78b7"
        if node.kind == "bundle" or node.shape == "stack":
            return "#e7f3eb", "#2c8a57"
        if node.shape == "worker" or "method" in signal or "core" in signal:
            return "#eee9fb", "#6b55ba"
        if node.kind == "decision" or node.shape == "diamond":
            return "#fff3cf", "#a97418"
        if node.kind in {"output", "terminal"} or "output" in signal:
            return "#fae5e5", "#b65050"
        if "report" in signal or node.shape == "tag":
            return "#fff7df", "#a97418"
        return "#ffffff", "#60718a"
    if style_profile == "bioinformatics-dag":
        if node.kind == "input":
            return "#fbfbfb", "#4b4b4b"
        if node.kind == "bundle":
            return "#f1f1f1", "#3e3e3e"
        if node.kind in {"output", "terminal"}:
            return "#fbfbfb", "#4b4b4b"
        if node.kind == "decision":
            return "#ffffff", "#3f3f3f"
        return "#ffffff", "#464646"
    return DENSE_KIND_COLORS.get(node.kind, DENSE_KIND_COLORS["process"])


def dense_group_needs_ellipsis(group: DenseGroup) -> bool:
    if group.ellipsis:
        return True
    if group.layout == "method-grid" and len(group.nodes) >= 8:
        return True
    if group.layout == "output-stream" and len(group.nodes) >= 6:
        return True
    return False


def dense_render_process_frame(parts: List[str], groups: Sequence[DenseGroup], palette: Dict[str, str], options: Optional[Dict[str, object]] = None) -> None:
    framed = [group for group in groups if group.layout in {"process-region", "method-grid"}]
    if len(framed) < 2:
        return
    options = options or {}
    pad = float(options.get("frame_pad") or 10.0)
    rx = float(options.get("frame_rx") or 16.0)
    x = min(group.x for group in framed) - pad
    y = min(group.y for group in framed) - pad
    right = max(group.x + group.width for group in framed) + pad
    bottom = max(group.y + group.height for group in framed) + pad
    parts.append(
        f'<rect data-motif="process-region-frame" x="{x:.1f}" y="{y:.1f}" width="{right - x:.1f}" height="{bottom - y:.1f}" rx="{rx:.1f}" '
        f'fill="none" stroke="{palette["group_stroke"]}" stroke-width="1.0" stroke-dasharray="12 8"/>'
    )


def dense_render_colorful_defs(parts: List[str], intensity: str = "paper") -> None:
    shadow_opacity = "0.16" if intensity == "paper" else "0.10" if intensity == "minimal" else "0.24"
    grid_opacity = "0.24" if intensity == "paper" else "0.16" if intensity == "minimal" else "0.30"
    parts.append(
        f'''<defs>
  <linearGradient id="densePageGradient" x1="0" y1="0" x2="1" y2="1">
    <stop offset="0%" stop-color="#f9fcff"/>
    <stop offset="55%" stop-color="#ffffff"/>
    <stop offset="100%" stop-color="#fffaf7"/>
  </linearGradient>
  <linearGradient id="densePanelInput" x1="0" y1="0" x2="1" y2="1">
    <stop offset="0%" stop-color="#eaf6ff"/>
    <stop offset="100%" stop-color="#ffffff"/>
  </linearGradient>
  <linearGradient id="densePanelProcess" x1="0" y1="0" x2="1" y2="1">
    <stop offset="0%" stop-color="#edf8f1"/>
    <stop offset="100%" stop-color="#ffffff"/>
  </linearGradient>
  <linearGradient id="densePanelMethod" x1="0" y1="0" x2="1" y2="1">
    <stop offset="0%" stop-color="#f2edff"/>
    <stop offset="100%" stop-color="#ffffff"/>
  </linearGradient>
  <linearGradient id="densePanelReport" x1="0" y1="0" x2="1" y2="1">
    <stop offset="0%" stop-color="#fff6db"/>
    <stop offset="100%" stop-color="#ffffff"/>
  </linearGradient>
  <linearGradient id="densePanelOutput" x1="0" y1="0" x2="1" y2="1">
    <stop offset="0%" stop-color="#fdeceb"/>
    <stop offset="100%" stop-color="#ffffff"/>
  </linearGradient>
  <radialGradient id="denseFocalHubGradient" cx="48%" cy="42%" r="66%">
    <stop offset="0%" stop-color="#ffffff"/>
    <stop offset="48%" stop-color="#dff0ff"/>
    <stop offset="100%" stop-color="#eef0ff"/>
  </radialGradient>
  <radialGradient id="denseFocalGlow" cx="50%" cy="50%" r="50%">
    <stop offset="0%" stop-color="#7fb7df" stop-opacity="0.30"/>
    <stop offset="100%" stop-color="#7fb7df" stop-opacity="0"/>
  </radialGradient>
  <filter id="denseSoftShadow" x="-20%" y="-20%" width="140%" height="150%">
    <feDropShadow dx="0" dy="4" stdDeviation="5" flood-color="#526b8d" flood-opacity="{shadow_opacity}"/>
  </filter>
  <filter id="denseNodeShadow" x="-16%" y="-20%" width="132%" height="150%">
    <feDropShadow dx="0" dy="1.2" stdDeviation="1.6" flood-color="#596a7c" flood-opacity="0.13"/>
  </filter>
  <pattern id="denseGridPattern" width="18" height="18" patternUnits="userSpaceOnUse">
    <path d="M 18 0 L 0 0 0 18" fill="none" stroke="#d8e3f1" stroke-width="0.55" opacity="{grid_opacity}"/>
  </pattern>
  <pattern id="denseMatrixPattern" width="9" height="9" patternUnits="userSpaceOnUse">
    <rect x="1" y="1" width="3.2" height="3.2" rx="0.8" fill="#3c7fb1" opacity="0.18"/>
    <rect x="5" y="5" width="2.6" height="2.6" rx="0.7" fill="#6b55ba" opacity="0.15"/>
  </pattern>
</defs>'''
    )


def dense_colorful_group_paint(group: DenseGroup) -> str:
    if group.layout == "paired-inputs":
        return "url(#densePanelInput)"
    if group.layout == "method-grid":
        return "url(#densePanelMethod)"
    if group.layout == "report-sidebar":
        return "url(#densePanelReport)"
    if group.layout == "output-stream":
        return "url(#densePanelOutput)"
    return "url(#densePanelProcess)"


def dense_colorful_focal_position(groups: Sequence[DenseGroup], visual_candidate: Optional[Dict[str, object]]) -> Tuple[float, float]:
    nodes = dense_nodes_by_id(groups)
    focal = nodes.get(str((visual_candidate or {}).get("focal_anchor") or ""))
    method_groups = [group for group in groups if group.layout == "method-grid" and group.nodes]
    if method_groups:
        left = min(group.x for group in method_groups)
        top = min(group.y for group in method_groups)
        right = max(group.x + group.width for group in method_groups)
        bottom = max(group.y + group.height for group in method_groups)
        cx = (left + right) / 2
        cy = top + (bottom - top) * 0.42
        if focal:
            cx = (cx * 0.74) + (focal.cx * 0.26)
            cy = (cy * 0.74) + (focal.cy * 0.26)
        return cx, cy
    if focal:
        return focal.cx, focal.cy
    placed = [group for group in groups if group.nodes]
    if not placed:
        return 420.0, 240.0
    return (
        (min(group.x for group in placed) + max(group.x + group.width for group in placed)) / 2,
        (min(group.y for group in placed) + max(group.y + group.height for group in placed)) / 2,
    )


def dense_render_colorful_focal_hub(parts: List[str], groups: Sequence[DenseGroup], visual_candidate: Optional[Dict[str, object]], palette: Dict[str, str], intensity: str) -> None:
    cx, cy = dense_colorful_focal_position(groups, visual_candidate)
    label = dense_text((visual_candidate or {}).get("focal_label"), "shared object")
    opacity = 0.72 if intensity == "paper" else 0.58 if intensity == "minimal" else 0.82
    parts.append(f'<g data-motif="focal-hub" filter="url(#denseSoftShadow)" opacity="{opacity:.2f}">')
    parts.append(f'<ellipse data-motif="focal-glow" cx="{cx:.1f}" cy="{cy:.1f}" rx="118" ry="82" fill="url(#denseFocalGlow)"/>')
    parts.append(f'<ellipse cx="{cx:.1f}" cy="{cy:.1f}" rx="76" ry="48" fill="url(#denseFocalHubGradient)" stroke="#7ca7d4" stroke-width="1.1"/>')
    parts.append(f'<ellipse cx="{cx:.1f}" cy="{cy:.1f}" rx="58" ry="34" fill="url(#denseMatrixPattern)" stroke="#ffffff" stroke-width="0.8" opacity="0.92"/>')
    for index, angle in enumerate([0.0, 0.8, 1.55, 2.3, 3.08, 3.86, 4.65, 5.45]):
        x = cx + math.cos(angle) * 84.0
        y = cy + math.sin(angle) * 55.0
        color = ["#2f78b7", "#2c8a57", "#6b55ba", "#a97418"][index % 4]
        parts.append(f'<circle data-motif="focal-node-dot" cx="{x:.1f}" cy="{y:.1f}" r="4.2" fill="{color}" fill-opacity="0.68"/>')
        parts.append(f'<path d="M {cx:.1f},{cy:.1f} Q {(cx + x) / 2:.1f},{(cy + y) / 2 - 18:.1f} {x:.1f},{y:.1f}" fill="none" stroke="{color}" stroke-opacity="0.16" stroke-width="1.2"/>')
    short = limit_lines_with_ellipsis(wrap_text_block(label, 120, 8), 1, 120, 8)
    parts.append(multiline_text(short, cx, cy + 64, 8, palette["muted"], "500", 9))
    parts.append("</g>")


def dense_render_colorful_result_insets(parts: List[str], groups: Sequence[DenseGroup]) -> None:
    for group in groups:
        if group.layout not in {"report-sidebar", "output-stream"} or group.width < 160 or group.height < 72:
            continue
        fill, stroke, accent = dense_colorful_group_style(group)
        panel_w = 72.0 if group.layout == "report-sidebar" else 92.0
        panel_h = 34.0
        x = group.x + group.width - panel_w - 14.0
        y = group.y + group.height - panel_h - 10.0
        parts.append(
            f'<rect data-motif="inset-panel result-inset-panel" x="{x:.1f}" y="{y:.1f}" width="{panel_w:.1f}" height="{panel_h:.1f}" rx="7" '
            f'fill="#ffffff" fill-opacity="0.76" stroke="{stroke}" stroke-width="0.7" filter="url(#denseNodeShadow)"/>'
        )
        if group.layout == "report-sidebar":
            for index, height in enumerate([8, 15, 22, 12, 18]):
                parts.append(
                    f'<rect data-motif="micro-chart" x="{x + 10 + index * 10:.1f}" y="{y + 27 - height:.1f}" width="5.5" height="{height:.1f}" '
                    f'rx="1.5" fill="{accent}" fill-opacity="{0.36 + index * 0.06:.2f}"/>'
                )
        else:
            parts.append(
                f'<path data-motif="micro-chart" d="M {x + 9:.1f},{y + 24:.1f} C {x + 24:.1f},{y + 8:.1f} {x + 38:.1f},{y + 30:.1f} '
                f'{x + 52:.1f},{y + 15:.1f} S {x + 74:.1f},{y + 12:.1f} {x + 84:.1f},{y + 21:.1f}" fill="none" '
                f'stroke="{accent}" stroke-width="1.4" stroke-opacity="0.72"/>'
            )
            for index, yy in enumerate([20, 13, 24, 16]):
                parts.append(f'<circle data-motif="micro-chart" cx="{x + 18 + index * 18:.1f}" cy="{y + yy:.1f}" r="2.4" fill="{accent}" fill-opacity="0.54"/>')


def dense_render_colorful_visual_backdrop(
    parts: List[str],
    groups: Sequence[DenseGroup],
    palette: Dict[str, str],
    visual_candidate: Optional[Dict[str, object]],
    intensity: str,
) -> None:
    core = [group for group in groups if group.layout in {"process-region", "method-grid"} and group.nodes]
    if core:
        pad = 14.0
        x = min(group.x for group in core) - pad
        y = min(group.y for group in core) - pad
        right = max(group.x + group.width for group in core) + pad
        bottom = max(group.y + group.height for group in core) + pad
        parts.append(
            f'<path data-motif="graphical-composition-field" d="M {x + 18:.1f},{y:.1f} L {right - 10:.1f},{y:.1f} '
            f'Q {right + 10:.1f},{y:.1f} {right + 10:.1f},{y + 22:.1f} L {right:.1f},{bottom - 10:.1f} '
            f'Q {right - 2:.1f},{bottom + 8:.1f} {right - 26:.1f},{bottom + 6:.1f} L {x + 12:.1f},{bottom:.1f} '
            f'Q {x - 10:.1f},{bottom - 2:.1f} {x:.1f},{bottom - 26:.1f} L {x:.1f},{y + 18:.1f} '
            f'Q {x:.1f},{y:.1f} {x + 18:.1f},{y:.1f} Z" fill="#f4f8ff" fill-opacity="0.56" '
            f'stroke="#cbd8eb" stroke-width="0.8" stroke-dasharray="9 7" filter="url(#denseSoftShadow)"/>'
        )

    paired = [group for group in groups if group.layout == "paired-inputs" and group.nodes]
    outputs = [group for group in groups if group.layout == "output-stream" and group.nodes]
    methods = [group for group in groups if group.layout == "method-grid" and group.nodes]
    if paired and (methods or outputs):
        source = paired[0]
        target = methods[0] if methods else outputs[0]
        sink = outputs[0] if outputs else target
        sx = source.x + source.width + 4.0
        sy = source.y + source.height * 0.52
        tx = target.x + target.width * 0.18
        ty = target.y + target.height * 0.36
        ox = sink.x + sink.width * 0.78
        oy = sink.y + sink.height * 0.42
        parts.append(
            f'<path data-motif="visual-flow-ribbon" d="M {sx:.1f},{sy:.1f} C {sx + 70:.1f},{sy - 62:.1f} '
            f'{tx - 92:.1f},{ty - 56:.1f} {tx:.1f},{ty:.1f} S {ox - 130:.1f},{oy + 58:.1f} {ox:.1f},{oy:.1f}" '
            f'fill="none" stroke="{palette["accent"]}" stroke-width="7.0" stroke-opacity="0.13" stroke-linecap="round"/>'
        )

    for group in groups:
        for node in group.nodes:
            if node.kind == "bundle" or node.shape == "stack":
                rx = node.width * 0.62
                ry = node.height * 0.78
                parts.append(
                    f'<ellipse data-motif="shared-object-halo" cx="{node.cx:.1f}" cy="{node.cy:.1f}" rx="{rx:.1f}" ry="{ry:.1f}" '
                    f'fill="#ffffff" fill-opacity="0.42" stroke="{palette["accent"]}" stroke-opacity="0.18" stroke-width="1.2"/>'
                )
    dense_render_colorful_focal_hub(parts, groups, visual_candidate, palette, intensity)
    dense_render_colorful_result_insets(parts, groups)


def dense_render_colorful_group_micro_panel(parts: List[str], group: DenseGroup, fill: str, stroke: str, accent: str) -> None:
    icon_x = group.x + group.width - 42.0
    icon_y = group.y + 7.0
    if group.width < 116.0 or group.height < 54.0:
        return
    parts.append(
        f'<rect data-motif="inset-panel mini-panel" x="{icon_x:.1f}" y="{icon_y:.1f}" width="28" height="18" rx="3" '
        f'fill="#ffffff" fill-opacity="0.74" stroke="{stroke}" stroke-width="0.6" filter="url(#denseNodeShadow)"/>'
    )
    if group.layout == "paired-inputs":
        for index, cy in enumerate([icon_y + 6.0, icon_y + 12.0]):
            parts.append(f'<circle data-motif="micro-chart" cx="{icon_x + 7:.1f}" cy="{cy:.1f}" r="2.3" fill="{accent}" fill-opacity="0.72"/>')
            parts.append(f'<path data-motif="micro-chart" d="M {icon_x + 10:.1f},{cy:.1f} L {icon_x + 22:.1f},{cy:.1f}" stroke="{accent}" stroke-width="0.7" fill="none"/>')
    elif group.layout == "process-region":
        for row in range(3):
            for col in range(4):
                opacity = 0.28 + 0.11 * ((row + col) % 3)
                parts.append(
                    f'<rect data-motif="micro-chart" x="{icon_x + 5 + col * 5:.1f}" y="{icon_y + 4 + row * 4:.1f}" width="3.2" height="2.4" '
                    f'fill="{accent}" fill-opacity="{opacity:.2f}"/>'
                )
    elif group.layout == "method-grid":
        for col in range(3):
            parts.append(
                f'<path data-motif="micro-chart" d="M {icon_x + 6 + col * 7:.1f},{icon_y + 5:.1f} L {icon_x + 10 + col * 7:.1f},{icon_y + 5:.1f} '
                f'L {icon_x + 12 + col * 7:.1f},{icon_y + 9:.1f} L {icon_x + 10 + col * 7:.1f},{icon_y + 13:.1f} '
                f'L {icon_x + 6 + col * 7:.1f},{icon_y + 13:.1f} L {icon_x + 4 + col * 7:.1f},{icon_y + 9:.1f} Z" '
                f'fill="{accent}" fill-opacity="0.45"/>'
            )
    elif group.layout == "report-sidebar":
        for index, height in enumerate([5.0, 9.0, 12.0, 7.0]):
            parts.append(
                f'<rect data-motif="micro-chart" x="{icon_x + 5 + index * 5:.1f}" y="{icon_y + 15 - height:.1f}" width="3.2" height="{height:.1f}" '
                f'fill="{accent}" fill-opacity="0.55"/>'
            )
    else:
        parts.append(f'<path data-motif="micro-chart" d="M {icon_x + 5:.1f},{icon_y + 13:.1f} C {icon_x + 10:.1f},{icon_y + 5:.1f} {icon_x + 14:.1f},{icon_y + 16:.1f} {icon_x + 23:.1f},{icon_y + 7:.1f}" fill="none" stroke="{accent}" stroke-width="1.0"/>')
        parts.append(f'<circle data-motif="micro-chart" cx="{icon_x + 23:.1f}" cy="{icon_y + 7:.1f}" r="2.0" fill="{accent}" fill-opacity="0.65"/>')


def dense_render_group(parts: List[str], group: DenseGroup, palette: Dict[str, str], style_profile: str = "paper-linework") -> None:
    if group.style == "none":
        return
    colorful = dense_is_illustration_style(style_profile)
    scene_illustration = style_profile == "scientific-illustration"
    if colorful:
        group_fill, group_stroke, accent = dense_colorful_group_style(group)
        dash = ' stroke-dasharray="5 4"' if group.style != "solid" else ""
        stroke = group.accent or group_stroke
        group_fill = dense_colorful_group_paint(group)
        rx = 13.0 if scene_illustration else 8.0
        opacity = 0.18 if scene_illustration else 0.76
        label_size = 9 if scene_illustration else 10
        label_y = group.y + (14 if scene_illustration else 16)
        filter_attr = '' if scene_illustration else ' filter="url(#denseSoftShadow)"'
        stroke_opacity_attr = ' stroke-opacity="0.34"' if scene_illustration else ''
    else:
        dash = ' stroke-dasharray="4 5"' if style_profile == "bioinformatics-dag" and group.style != "solid" else ' stroke-dasharray="6 6"' if group.style != "solid" else ""
        stroke = group.accent or palette["group_stroke"]
        group_fill = palette["group_fill"]
        accent = stroke
        rx = 2.0 if style_profile == "bioinformatics-dag" else 4.0
        opacity = 0.0 if style_profile == "bioinformatics-dag" else 0.02
        label_size = 9 if style_profile == "bioinformatics-dag" else 11
        label_y = group.y + (14 if style_profile == "bioinformatics-dag" else 18)
        filter_attr = ""
        stroke_opacity_attr = ""
    parts.append(
        f'<rect data-layout="{group.layout}" x="{group.x:.1f}" y="{group.y:.1f}" width="{group.width:.1f}" height="{group.height:.1f}" rx="{rx:.1f}" '
        f'fill="{group_fill}" fill-opacity="{opacity:.2f}" stroke="{stroke}" stroke-width="0.8"{stroke_opacity_attr}{dash}{filter_attr}/>'
    )
    if colorful and not scene_illustration:
        parts.append(
            f'<path data-motif="color-band" d="M {group.x + 8:.1f},{group.y + 24:.1f} L {group.x + group.width - 8:.1f},{group.y + 24:.1f}" '
            f'fill="none" stroke="{accent}" stroke-width="2.2" stroke-linecap="round" stroke-opacity="0.72"/>'
        )
        dense_render_colorful_group_micro_panel(parts, group, group_fill, stroke, accent)
    elif scene_illustration:
        parts.append(
            f'<path data-motif="panel-island-accent" d="M {group.x + 10:.1f},{group.y + 21:.1f} L {min(group.x + group.width - 10, group.x + 118):.1f},{group.y + 21:.1f}" '
            f'fill="none" stroke="{accent}" stroke-width="1.2" stroke-linecap="round" stroke-opacity="0.42"/>'
        )
    label_lines = limit_lines_with_ellipsis(wrap_text_block(group.label, group.width - 18, label_size), 1, group.width - 18, label_size)
    parts.append(left_text(label_lines, group.x + 8, label_y, label_size, accent if colorful else palette["ink"], "600" if colorful else "500", label_size + 1))
    if not dense_is_dag_style(style_profile) and dense_group_needs_ellipsis(group):
        parts.append(multiline_text(["..."], group.x + group.width - 18, group.y + group.height - 8, 12, palette["muted"], "400", 12))
    if not dense_is_dag_style(style_profile) and group.layout == "report-sidebar" and group.nodes:
        bx = group.x - 7.0
        y1 = group.y + 27.0
        y2 = group.y + group.height - 9.0
        parts.append(
            f'<path data-motif="bracket-connector" d="M {bx + 7:.1f},{y1:.1f} L {bx:.1f},{y1:.1f} L {bx:.1f},{y2:.1f} L {bx + 7:.1f},{y2:.1f}" '
            f'fill="none" stroke="{palette["line"]}" stroke-width="0.9" stroke-linecap="square"/>'
        )
    if not dense_is_dag_style(style_profile) and group.layout == "output-stream" and len(group.nodes) >= 3:
        y = group.y + group.height - 7.0
        x1 = min(node.x for node in group.nodes) + 4.0
        x2 = max(node.x + node.width for node in group.nodes) - 4.0
        parts.append(
            f'<path data-motif="return-lane" d="M {x1:.1f},{y:.1f} L {x2:.1f},{y:.1f}" fill="none" '
            f'stroke="{palette["line"]}" stroke-width="0.8" stroke-dasharray="7 5"/>'
        )


def dense_diamond_points(node: DenseNode) -> str:
    cx = node.cx
    cy = node.cy
    inset = 3.0
    points = [
        (cx, node.y + inset),
        (node.x + node.width - inset, cy),
        (cx, node.y + node.height - inset),
        (node.x + inset, cy),
    ]
    return " ".join(f"{x:.1f},{y:.1f}" for x, y in points)


def dense_worker_points(node: DenseNode) -> str:
    notch = min(18.0, node.width * 0.16)
    foot = 8.0
    points = [
        (node.x, node.y),
        (node.x + node.width, node.y),
        (node.x + node.width, node.y + node.height - foot),
        (node.cx + notch, node.y + node.height),
        (node.cx, node.y + node.height - foot * 0.35),
        (node.cx - notch, node.y + node.height),
        (node.x, node.y + node.height - foot),
    ]
    return " ".join(f"{x:.1f},{y:.1f}" for x, y in points)


def dense_tag_points(node: DenseNode) -> str:
    cut = min(11.0, node.height * 0.32)
    points = [
        (node.x, node.y),
        (node.x + node.width - cut, node.y),
        (node.x + node.width, node.y + cut),
        (node.x + node.width, node.y + node.height),
        (node.x, node.y + node.height),
    ]
    return " ".join(f"{x:.1f},{y:.1f}" for x, y in points)


def dense_render_node(parts: List[str], node: DenseNode, palette: Dict[str, str], style_profile: str = "paper-linework") -> None:
    fill, stroke = dense_node_colors(node, style_profile)
    colorful = dense_is_illustration_style(style_profile)
    stroke_width = 1.05 if colorful else 0.85 if style_profile == "bioinformatics-dag" else 1.0
    node_filter = ' filter="url(#denseNodeShadow)"' if colorful else ""
    if node.shape == "diamond":
        parts.append(
            f'<polygon data-node-id="{node.id}" data-shape="diamond" points="{dense_diamond_points(node)}" fill="{fill}" stroke="{stroke}" stroke-width="{stroke_width:.2f}" stroke-linejoin="round"{node_filter}/>'
        )
    elif node.shape == "worker":
        parts.append(
            f'<polygon data-node-id="{node.id}" data-shape="worker" data-motif="worker-tab" points="{dense_worker_points(node)}" fill="{fill}" stroke="{stroke}" stroke-width="{stroke_width:.2f}" stroke-linejoin="round"{node_filter}/>'
        )
    elif node.shape == "tag":
        parts.append(
            f'<polygon data-node-id="{node.id}" data-shape="tag" data-motif="tag-callout" points="{dense_tag_points(node)}" fill="{fill}" stroke="{stroke}" stroke-width="{stroke_width:.2f}" stroke-linejoin="round"{node_filter}/>'
        )
    elif node.shape == "stack":
        parts.append(
            f'<rect x="{node.x + 5:.1f}" y="{node.y - 4:.1f}" width="{node.width:.1f}" height="{node.height:.1f}" rx="1.5" '
            f'fill="#ffffff" stroke="{stroke}" stroke-width="0.7" opacity="0.72"/>'
        )
        parts.append(
            f'<rect x="{node.x + 2.5:.1f}" y="{node.y - 2:.1f}" width="{node.width:.1f}" height="{node.height:.1f}" rx="1.5" '
            f'fill="#ffffff" stroke="{stroke}" stroke-width="0.7" opacity="0.82"/>'
        )
        parts.append(
            f'<rect data-node-id="{node.id}" data-shape="stack" data-motif="stacked-document document-stack" x="{node.x:.1f}" y="{node.y:.1f}" width="{node.width:.1f}" height="{node.height:.1f}" rx="1.5" '
            f'fill="{fill}" stroke="{stroke}" stroke-width="{stroke_width:.2f}"{node_filter}/>'
        )
    else:
        rx = 14.0 if colorful and node.shape in {"capsule", "round"} else 3.5 if colorful else 13.0 if style_profile == "bioinformatics-dag" and node.shape in {"capsule", "round"} else 17.0 if node.shape == "capsule" else 7.0 if node.shape == "round" else 1.0 if style_profile == "bioinformatics-dag" else 1.5
        motif = ' data-motif="terminal-pill"' if node.kind in {"output", "terminal"} or node.shape == "capsule" else ""
        parts.append(
            f'<rect data-node-id="{node.id}" data-shape="{node.shape}"{motif} x="{node.x:.1f}" y="{node.y:.1f}" width="{node.width:.1f}" height="{node.height:.1f}" rx="{rx:.1f}" '
            f'fill="{fill}" stroke="{stroke}" stroke-width="{stroke_width:.2f}"{node_filter}/>'
        )
        if colorful and node.shape not in {"round", "capsule"}:
            parts.append(
                f'<rect data-motif="node-accent" x="{node.x + 3:.1f}" y="{node.y + 3:.1f}" width="4.0" height="{max(10.0, node.height - 6):.1f}" '
                f'rx="2" fill="{stroke}" fill-opacity="0.72"/>'
            )
    label_size = 10 if colorful else 9 if style_profile == "bioinformatics-dag" else 11
    label_leading = 11 if colorful else 10 if style_profile == "bioinformatics-dag" else 12
    meta_size = 7 if dense_is_dag_style(style_profile) else 8
    meta_leading = 8 if dense_is_dag_style(style_profile) else 9
    if node.meta_lines:
        title_y = node.y + (14.0 if colorful else 13.0 if style_profile == "bioinformatics-dag" else 16.0)
        parts.append(multiline_text(node.label_lines, node.cx, title_y, label_size, palette["ink"], "400", label_leading))
        parts.append(multiline_text(node.meta_lines, node.cx, node.y + node.height - 6.0, meta_size, palette["muted"], "400", meta_leading))
    else:
        title_y = node.cy + 3.2 - (len(node.label_lines) - 1) * (label_leading / 2)
        parts.append(multiline_text(node.label_lines, node.cx, title_y, label_size, palette["ink"], "400", label_leading))


def dense_anchor(node: DenseNode, side: str) -> Tuple[float, float]:
    return dense_router.node_anchor(node, side)


def dense_clean_points(points: Sequence[Tuple[float, float]]) -> List[Tuple[float, float]]:
    return dense_router.clean_points(points)


def dense_path_length(points: Sequence[Tuple[float, float]]) -> float:
    return dense_router.path_length(points)


def dense_append_path(
    parts: List[str],
    points: Sequence[Tuple[float, float]],
    palette: Dict[str, str],
    style: str = "solid",
    arrow: bool = True,
    width: float = 1.0,
    role: str = "",
    motif: str = "",
) -> bool:
    cleaned = dense_clean_points(points)
    if len(cleaned) < 2 or dense_path_length(cleaned) < 12.0:
        return False
    path, _segments = polyline_path(cleaned)
    dash = ' stroke-dasharray="5 4"' if style in {"dashed", "optional", "inferred"} else ""
    data_attrs = ""
    if role:
        data_attrs += f' data-role="{html.escape(role)}"'
    if motif:
        data_attrs += f' data-motif="{html.escape(motif)}"'
    parts.append(
        f'<path{data_attrs} d="{path}" fill="none" stroke="{palette["line"]}" stroke-width="{width:.1f}" '
        f'stroke-linecap="square" stroke-linejoin="miter"{dash}/>'
    )
    if arrow:
        parts.append(f'<polygon points="{arrow_head(cleaned[-2], cleaned[-1], 5.2)}" fill="{palette["line"]}"/>')
    return True


def dense_append_curve(
    parts: List[str],
    start: Tuple[float, float],
    end: Tuple[float, float],
    palette: Dict[str, str],
    style: str = "dashed",
    arrow: bool = True,
    width: float = 0.9,
    role: str = "optional",
) -> bool:
    if math.hypot(end[0] - start[0], end[1] - start[1]) < 18.0:
        return False
    dx = end[0] - start[0]
    dy = end[1] - start[1]
    if abs(dx) >= abs(dy):
        direction = 1 if dx >= 0 else -1
        bend = max(36.0, min(120.0, abs(dx) * 0.42))
        c1 = (start[0] + direction * bend, start[1])
        c2 = (end[0] - direction * bend, end[1])
    else:
        direction = 1 if dy >= 0 else -1
        bend = max(32.0, min(96.0, abs(dy) * 0.38))
        c1 = (start[0], start[1] + direction * bend)
        c2 = (end[0], end[1] - direction * bend)
    dash = ' stroke-dasharray="5 4"' if style in {"dashed", "optional", "inferred"} or role in {"optional", "example", "feedback"} else ""
    path = (
        f'M {start[0]:.1f},{start[1]:.1f} '
        f'C {c1[0]:.1f},{c1[1]:.1f} {c2[0]:.1f},{c2[1]:.1f} {end[0]:.1f},{end[1]:.1f}'
    )
    parts.append(
        f'<path data-role="{role}" d="{path}" fill="none" stroke="{palette["line"]}" stroke-width="{width:.1f}" '
        f'stroke-linecap="round" stroke-linejoin="round"{dash}/>'
    )
    if arrow:
        parts.append(f'<polygon points="{arrow_head(c2, end, 5.0)}" fill="{palette["line"]}"/>')
    return True


def dense_direct_points(src: DenseNode, dst: DenseNode) -> List[Tuple[float, float]]:
    return dense_router.direct_points(src, dst)


def dense_render_fanout(
    parts: List[str],
    source: DenseNode,
    targets: Sequence[DenseNode],
    palette: Dict[str, str],
    style: str,
    style_profile: str = "paper-linework",
) -> None:
    if not targets:
        return
    routes = dense_router.fanout_bus(source, targets)
    width = 1.0 if dense_is_illustration_style(style_profile) else 0.75 if style_profile == "bioinformatics-dag" else 0.9
    for trunk in routes.get("trunks", []):
        dense_append_path(parts, trunk, palette, style, arrow=False, width=width, role="fanout", motif="bus-bar")
    for branch in routes.get("branches", []):
        dense_append_path(parts, branch, palette, style, arrow=True, width=width, role="fanout", motif="bus-branch")


def dense_render_merge(
    parts: List[str],
    sources: Sequence[DenseNode],
    target: DenseNode,
    palette: Dict[str, str],
    style: str,
    style_profile: str = "paper-linework",
) -> None:
    if not sources:
        return
    routes = dense_router.merge_bus(sources, target)
    width = 1.0 if dense_is_illustration_style(style_profile) else 0.75 if style_profile == "bioinformatics-dag" else 0.9
    for stem in routes.get("stems", []):
        dense_append_path(parts, stem, palette, style, arrow=False, width=width, role="merge", motif="merge-stem")
    gate = routes.get("gate", [])
    if gate:
        dense_append_path(parts, gate, palette, style, arrow=True, width=width, role="merge", motif="merge-gate")


def dense_render_edges(parts: List[str], edges: Sequence[DenseEdge], node_map: Dict[str, DenseNode], palette: Dict[str, str], style_profile: str = "paper-linework") -> None:
    valid_edges = [edge for edge in edges if edge.src in node_map and edge.dst in node_map]
    handled: Set[int] = set()

    by_source: Dict[str, List[Tuple[int, DenseEdge]]] = {}
    by_target: Dict[str, List[Tuple[int, DenseEdge]]] = {}
    for index, edge in enumerate(valid_edges):
        by_source.setdefault(edge.src, []).append((index, edge))
        by_target.setdefault(edge.dst, []).append((index, edge))

    for src_id, indexed_edges in by_source.items():
        candidates = [
            (index, edge)
            for index, edge in indexed_edges
            if edge.role in {"fanout", "optional", "report"} or edge.style in {"dashed", "optional", "inferred"}
        ]
        if len(candidates) < 3 and len(indexed_edges) >= 4:
            target_groups = {
                node_map[edge.dst].group
                for _index, edge in indexed_edges
                if edge.dst in node_map
            }
            if len(target_groups) == 1:
                candidates = list(indexed_edges)
        if len(candidates) < 3:
            continue
        source = node_map[src_id]
        targets = [node_map[edge.dst] for _index, edge in candidates if edge.dst in node_map]
        if len(targets) < 3:
            continue
        style = "dashed" if any(edge.style in {"dashed", "optional", "inferred"} for _index, edge in candidates) else "solid"
        dense_render_fanout(parts, source, targets, palette, style, style_profile)
        handled.update(index for index, _edge in candidates)

    for dst_id, indexed_edges in by_target.items():
        candidates = [
            (index, edge)
            for index, edge in indexed_edges
            if index not in handled and (edge.role == "merge" or len(indexed_edges) >= 4)
        ]
        if len(candidates) < 3:
            continue
        target = node_map[dst_id]
        sources = [node_map[edge.src] for _index, edge in candidates if edge.src in node_map]
        if len(sources) < 3:
            continue
        style = "dashed" if any(edge.style in {"dashed", "optional", "inferred"} for _index, edge in candidates) else "solid"
        dense_render_merge(parts, sources, target, palette, style, style_profile)
        handled.update(index for index, _edge in candidates)

    rendered_paths: Set[Tuple[Tuple[int, int], ...]] = set()
    for index, edge in enumerate(valid_edges):
        if index in handled:
            continue
        src = node_map[edge.src]
        dst = node_map[edge.dst]
        points = dense_clean_points(dense_direct_points(src, dst))
        path_key = dense_router.rounded_path_key(points)
        if path_key in rendered_paths:
            continue
        rendered_paths.add(path_key)
        curve_role = dense_router.curve_role(edge, src, dst) and not (dense_is_dag_style(style_profile) and edge.role == "report")
        if curve_role:
            curve_style = "dashed" if edge.role in {"example", "feedback", "optional"} else edge.style
            dense_append_curve(parts, points[0], points[-1], palette, curve_style, arrow=True, role=edge.role)
        else:
            motif = "return-lane" if edge.role == "feedback" else ""
            width = 1.0 if dense_is_illustration_style(style_profile) else 0.75 if style_profile == "bioinformatics-dag" else 1.0
            edge_palette = dict(palette)
            if dense_is_illustration_style(style_profile) and edge.role == "report":
                edge_palette["line"] = palette.get("report_line", palette["line"])
            dense_append_path(parts, points, edge_palette, edge.style, arrow=True, width=width, role=edge.role, motif=motif)
        label = edge.label.strip()
        if label and label.lower() not in GENERIC_EDGE_LABELS and len(label) <= 20:
            midpoint = points[len(points) // 2]
            lines = limit_lines_with_ellipsis(wrap_text_block(label, 96, 8), 1, 96, 8)
            parts.append(multiline_text(lines, midpoint[0], midpoint[1] - 5, 8, palette["muted"], "400", 9))


def render_dense_flowchart(raw: Dict[str, Any], theme_override: Optional[str]) -> str:
    body = dense_body(raw)
    theme_name = theme_override or str(raw.get("theme") or body.get("theme") or "paper-biomed")
    if theme_name not in THEMES:
        raise ValueError(f"Unknown theme: {theme_name}")
    theme = THEMES[theme_name]
    style_profile = dense_style_profile(raw)
    visual_intensity = dense_visual_intensity(raw)
    backend = dense_layout_backend(raw)
    if backend == "dot":
        backend = "internal"
    palette = dense_palette(theme, style_profile)
    groups, edges = dense_normalize(raw)
    if not groups:
        groups = [
            DenseGroup(
                id="workflow",
                label="Workflow",
                nodes=[DenseNode(id="node-1", label="No workflow nodes provided")],
            )
        ]
    requested_family = dense_layout_requested_family(raw)
    requested_variant = dense_requested_variant(raw)
    initial_layout_candidates = dense_layout_candidates(groups, edges, requested_family)
    visual_candidates: List[Dict[str, object]] = []
    selected_visual: Optional[Dict[str, object]] = None
    scene_plan_data: Optional[Dict[str, object]] = None
    render_edges: Sequence[DenseEdge] = edges
    use_scene_engine = dense_is_illustration_style(style_profile) and not dense_scene_legacy_colorful(raw)
    if use_scene_engine:
        scene_plan_data = dense_scene_plan(groups, edges, raw, style_profile, visual_intensity)
        apply_dense_scene_visibility(groups, scene_plan_data)
        render_edges = dense_scene_visible_edges(edges, scene_plan_data)
        layout_family = str(scene_plan_data.get("family") or "central-hub-orbit")
        layout_variant = str(scene_plan_data.get("variant") or "orbit-panels")
        layout_candidates = dense_layout_candidates(groups, render_edges, requested_family)
        scene_candidates = list(scene_plan_data.get("scene_candidates") or [])
        aesthetic_candidates = scene_candidates
        visual_candidates = scene_candidates
        variant_options = {"frame_pad": 0, "frame_rx": 0}
        width, height = dense_layout_scientific_illustration(groups, render_edges, raw, scene_plan_data)
    elif style_profile == "colorful-bio-figure":
        layout_family = choose_dense_layout_family(groups, edges, requested_family)
        layout_candidates = dense_layout_candidates(groups, edges, requested_family)
        layout_variant = requested_variant or "graphical-map"
        visual_candidates = dense_colorful_visual_candidates(groups, edges, layout_variant, visual_intensity)
        selected_visual = next((item for item in visual_candidates if item.get("selected")), visual_candidates[0])
        aesthetic_candidates = [
            {
                "family": layout_family,
                "variant": layout_variant,
                "intensity": visual_intensity,
                "score": 9.8,
                "rank": 1,
                "selected": True,
                "density_score": 9.4,
                "routing_score": 8.6,
                "alignment_score": 8.2,
                "motif_score": 9.8,
                "reasons": [
                    "explicit rich-color SVG profile uses central hub, method cluster, report panel, and output stream composition",
                    "keeps generic nodes, edges, and group roles while changing spatial grammar",
                ],
                "penalties": [],
            }
        ]
        variant_options = {"frame_pad": 0, "frame_rx": 0}
        width, height = dense_layout_colorful_bio_figure(groups, edges, raw, layout_variant, selected_visual)
    elif dense_is_dag_style(style_profile):
        layout_family = choose_dense_layout_family(groups, edges, requested_family)
        layout_candidates = dense_layout_candidates(groups, edges, requested_family)
        aesthetic_candidates = dense_dag_candidates(groups, edges, requested_variant)
        selected_aesthetic = next((item for item in aesthetic_candidates if item.get("selected")), aesthetic_candidates[0])
        layout_variant = str(selected_aesthetic.get("variant") or "ranked-lanes")
        variant_options = {"frame_pad": 0, "frame_rx": 0}
        width, height = dense_layout_bioinformatics_dag(groups, edges, raw, layout_variant)
    else:
        aesthetic_candidates = dense_aesthetic_candidates(groups, edges, initial_layout_candidates, requested_family, requested_variant)
        selected_aesthetic = next(
            (item for item in aesthetic_candidates if item.get("selected")),
            choose_dense_aesthetic_candidate(groups, edges, initial_layout_candidates, requested_family, requested_variant),
        )
        layout_family = str(selected_aesthetic.get("family") or choose_dense_layout_family(groups, edges, requested_family))
        layout_variant = str(selected_aesthetic.get("variant") or "")
        layout_candidates = dense_layout_candidates(groups, edges, layout_family)
        variant_options = dense_apply_variant(groups, layout_family, layout_variant)
        width, height = dense_layout(groups, raw, layout_family, layout_variant)
    node_map = {node.id: node for group in groups for node in group.nodes}
    title = dense_text(raw.get("title") or body.get("title"), "Dense Flowchart")
    subtitle = dense_text(raw.get("subtitle") or body.get("subtitle"), "")

    scene_boldness_attr = str(scene_plan_data.get("boldness") or "") if scene_plan_data else ""
    scene_signature_attr = str(scene_plan_data.get("scene_diversity_signature") or "")[:160] if scene_plan_data else ""
    scene_distribution_metrics = scene_plan_data.get("scene_distribution_metrics", {}) if scene_plan_data else {}
    scene_balance_attr = str(scene_plan_data.get("content_balance") or "") if scene_plan_data else ""
    scene_balance_score_attr = ""
    if isinstance(scene_distribution_metrics, dict) and "score" in scene_distribution_metrics:
        scene_balance_score_attr = str(scene_distribution_metrics.get("score") or "")
    scene_boldness_data = f' data-dense-scene-boldness="{html.escape(scene_boldness_attr)}"' if scene_boldness_attr else ""
    scene_signature_data = f' data-dense-scene-diversity-signature="{html.escape(scene_signature_attr)}"' if scene_signature_attr else ""
    scene_balance_data = f' data-dense-content-balance="{html.escape(scene_balance_attr)}"' if scene_balance_attr else ""
    scene_balance_score_data = f' data-dense-content-balance-score="{html.escape(scene_balance_score_attr)}"' if scene_balance_score_attr else ""
    parts: List[str] = [
        f'<svg xmlns="http://www.w3.org/2000/svg" version="1.1" data-dense-layout-family="{layout_family}" data-dense-layout-variant="{layout_variant}" '
        f'data-dense-style-profile="{style_profile}" data-dense-visual-intensity="{visual_intensity}" data-dense-layout-backend="{backend}"{scene_boldness_data}{scene_signature_data}{scene_balance_data}{scene_balance_score_data} width="{width}" height="{height}" viewBox="0 0 {width} {height}">',
    ]
    if dense_is_illustration_style(style_profile):
        dense_render_colorful_defs(parts, visual_intensity)
        if use_scene_engine:
            render_scientific_illustration_defs(parts, visual_intensity)
        parts.append(f'<rect x="0" y="0" width="{width}" height="{height}" fill="url(#densePageGradient)"/>')
        parts.append(f'<rect data-motif="paper-texture" x="0" y="0" width="{width}" height="{height}" fill="url(#denseGridPattern)" opacity="0.42"/>')
    else:
        parts.append(f'<rect x="0" y="0" width="{width}" height="{height}" fill="{palette["page"]}"/>')
    parts.append(f'<metadata id="dense-layout-candidates">{html.escape(json.dumps(layout_candidates, ensure_ascii=True))}</metadata>')
    parts.append(f'<metadata id="dense-aesthetic-candidates">{html.escape(json.dumps(aesthetic_candidates, ensure_ascii=True))}</metadata>')
    if visual_candidates:
        parts.append(f'<metadata id="dense-visual-candidates">{html.escape(json.dumps(visual_candidates, ensure_ascii=True))}</metadata>')
    if scene_plan_data:
        parts.append(f'<metadata id="dense-scene-candidates">{html.escape(json.dumps(scene_plan_data.get("scene_candidates", []), ensure_ascii=True))}</metadata>')
        parts.append(f'<metadata id="dense-scene-diversity-signature">{html.escape(str(scene_plan_data.get("scene_diversity_signature") or ""))}</metadata>')
        parts.append(f'<metadata id="dense-scene-distribution-metrics">{html.escape(json.dumps(scene_plan_data.get("scene_distribution_metrics", {}), ensure_ascii=True))}</metadata>')
        parts.append(f'<metadata id="dense-visual-compression-map">{html.escape(json.dumps(scene_plan_data.get("visual_compression_map", []), ensure_ascii=True))}</metadata>')
        parts.append(f'<metadata id="dense-visual-storyboard">{html.escape(json.dumps(scene_plan_data.get("visual_storyboard", []), ensure_ascii=True))}</metadata>')
        parts.append(f'<metadata id="dense-suppressed-edges">{html.escape(json.dumps(scene_plan_data.get("suppressed_edges", []), ensure_ascii=True))}</metadata>')
    title_size = 15 if dense_is_illustration_style(style_profile) else 12 if style_profile == "bioinformatics-dag" else 15
    title_y = 24 if dense_is_illustration_style(style_profile) else 20 if style_profile == "bioinformatics-dag" else 24
    title_lines = limit_lines_with_ellipsis(wrap_text_block(title, width * 0.72, title_size), 1, width * 0.72, title_size)
    parts.append(multiline_text(title_lines, width / 2, title_y, title_size, palette["title"], "600", title_size + 2))
    if subtitle:
        subtitle_size = 9 if dense_is_illustration_style(style_profile) else 8 if style_profile == "bioinformatics-dag" else 9
        subtitle_y = 41 if dense_is_illustration_style(style_profile) else 35 if style_profile == "bioinformatics-dag" else 42
        subtitle_lines = limit_lines_with_ellipsis(wrap_text_block(subtitle, width * 0.72, subtitle_size), 1, width * 0.72, subtitle_size)
        parts.append(multiline_text(subtitle_lines, width / 2, subtitle_y, subtitle_size, palette["subtitle"], "400", subtitle_size + 1))

    if scene_plan_data:
        render_scientific_scene_backdrop(parts, groups, palette, scene_plan_data, visual_intensity, width, height)
    elif style_profile == "colorful-bio-figure":
        dense_render_colorful_visual_backdrop(parts, groups, palette, selected_visual, visual_intensity)
    elif not dense_is_dag_style(style_profile):
        dense_render_process_frame(parts, groups, palette, variant_options)
    for group in groups:
        dense_render_group(parts, group, palette, style_profile)
    dense_render_edges(parts, render_edges, node_map, palette, style_profile)
    for group in groups:
        for node in group.nodes:
            dense_render_node(parts, node, palette, style_profile)
    if scene_plan_data:
        render_scientific_scene_overlays(parts, groups, palette, scene_plan_data, visual_intensity)
    parts.append("</svg>")
    return "\n".join(parts) + "\n"
