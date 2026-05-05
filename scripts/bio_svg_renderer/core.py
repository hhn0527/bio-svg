#!/usr/bin/env python3
from __future__ import annotations

import argparse
import json
import math
import re
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any, Dict, List, Optional, Set, Tuple
from xml.sax.saxutils import escape


THEMES: Dict[str, Dict[str, str]] = {
    "amber-lab": {
        "page_bg": "#f7f1e6",
        "panel": "#fffdf9",
        "panel_border": "#d7c6ae",
        "header_fill": "#efe2cc",
        "header_text": "#2f2417",
        "header_subtle": "#675845",
        "lane_fill": "#fbf6ee",
        "lane_border": "#e1d3c1",
        "column_fill": "#f4eadb",
        "column_border": "#ddcfbb",
        "group_fill": "#fdf0c8",
        "group_border": "#c89211",
        "note_fill": "#fff4d8",
        "note_border": "#b7791f",
        "ink": "#2b231b",
        "muted": "#6f6252",
        "line": "#6b4f2d",
        "input_fill": "#fff2e8",
        "input_stroke": "#d97706",
        "process_fill": "#ffffff",
        "process_stroke": "#0f766e",
        "bundle_fill": "#edf9f1",
        "bundle_stroke": "#2f855a",
        "output_fill": "#eef5ff",
        "output_stroke": "#2563eb",
        "decision_fill": "#f4efff",
        "decision_stroke": "#6d28d9",
    },
    "deep-ocean": {
        "page_bg": "#f2f6fb",
        "panel": "#ffffff",
        "panel_border": "#c9d7e7",
        "header_fill": "#dce9f7",
        "header_text": "#15324d",
        "header_subtle": "#546a80",
        "lane_fill": "#f6f9fc",
        "lane_border": "#d6e0eb",
        "column_fill": "#eaf1f8",
        "column_border": "#cfdceb",
        "group_fill": "#e8f5ff",
        "group_border": "#3182ce",
        "note_fill": "#fff4dc",
        "note_border": "#b7791f",
        "ink": "#1d2f40",
        "muted": "#5d7185",
        "line": "#335a80",
        "input_fill": "#fff1e9",
        "input_stroke": "#dd6b20",
        "process_fill": "#ffffff",
        "process_stroke": "#0f766e",
        "bundle_fill": "#edf8f2",
        "bundle_stroke": "#2f855a",
        "output_fill": "#ecf3ff",
        "output_stroke": "#2563eb",
        "decision_fill": "#f3eeff",
        "decision_stroke": "#6d28d9",
    },
    "forest-genome": {
        "page_bg": "#f3f7f0",
        "panel": "#ffffff",
        "panel_border": "#d5e0d0",
        "header_fill": "#e5efe0",
        "header_text": "#223128",
        "header_subtle": "#5d6f62",
        "lane_fill": "#f8fbf6",
        "lane_border": "#dce7d8",
        "column_fill": "#edf5e7",
        "column_border": "#d3e1cc",
        "group_fill": "#eef7dd",
        "group_border": "#6b8f2a",
        "note_fill": "#fff6de",
        "note_border": "#a16207",
        "ink": "#26342a",
        "muted": "#627066",
        "line": "#3e5b45",
        "input_fill": "#fff1e7",
        "input_stroke": "#c05621",
        "process_fill": "#ffffff",
        "process_stroke": "#2f855a",
        "bundle_fill": "#e9f7ee",
        "bundle_stroke": "#2f855a",
        "output_fill": "#eaf2ff",
        "output_stroke": "#2563eb",
        "decision_fill": "#f4efff",
        "decision_stroke": "#7c3aed",
    },
    "clean-biomed": {
        "page_bg": "#ffffff",
        "panel": "#f3f5ff",
        "panel_border": "#c7cbee",
        "header_fill": "#eef1ff",
        "header_text": "#14151a",
        "header_subtle": "#4e5666",
        "lane_fill": "#f5f7ff",
        "lane_border": "#c9ceef",
        "column_fill": "#efe6f6",
        "column_border": "#c8b5df",
        "group_fill": "#fff4d6",
        "group_border": "#d2af63",
        "note_fill": "#f6eadc",
        "note_border": "#c18f5b",
        "ink": "#15161b",
        "muted": "#4e5666",
        "line": "#202126",
        "input_fill": "#d79aa2",
        "input_stroke": "#9b6670",
        "process_fill": "#f8dfa7",
        "process_stroke": "#d0b066",
        "bundle_fill": "#75a8a0",
        "bundle_stroke": "#4e7f78",
        "output_fill": "#7064a9",
        "output_stroke": "#514886",
        "decision_fill": "#e8eafb",
        "decision_stroke": "#bfc4ea",
    },
    "paper-biomed": {
        "page_bg": "#ffffff",
        "panel": "#f7f8fa",
        "panel_border": "#d6dbe3",
        "header_fill": "#f1f4f7",
        "header_text": "#20242a",
        "header_subtle": "#5f6875",
        "lane_fill": "#f8fafb",
        "lane_border": "#dde3ea",
        "column_fill": "#eef3f6",
        "column_border": "#d5dde6",
        "group_fill": "#f7f4ea",
        "group_border": "#b9a767",
        "note_fill": "#fbf5e8",
        "note_border": "#b99058",
        "ink": "#20242a",
        "muted": "#5f6875",
        "line": "#3b424b",
        "input_fill": "#f5e8e6",
        "input_stroke": "#b57a78",
        "process_fill": "#fbf7e8",
        "process_stroke": "#c3ad62",
        "bundle_fill": "#e5f0ec",
        "bundle_stroke": "#6b988e",
        "output_fill": "#ebeaf4",
        "output_stroke": "#7b73a9",
        "decision_fill": "#eef2f8",
        "decision_stroke": "#9aa8bd",
    },
}


KIND_STYLE = {
    "anchor": ("process_fill", "process_stroke"),
    "input": ("input_fill", "input_stroke"),
    "process": ("process_fill", "process_stroke"),
    "bundle": ("bundle_fill", "bundle_stroke"),
    "output": ("output_fill", "output_stroke"),
    "report": ("output_fill", "output_stroke"),
    "terminal": ("output_fill", "output_stroke"),
    "decision": ("decision_fill", "decision_stroke"),
}


SUPPRESSED_EDGE_LABELS = {
    "accepts",
    "aggregates",
    "branch a",
    "branch b",
    "cleaned data",
    "defines",
    "documents",
    "extra outputs",
    "executes",
    "feeds",
    "inputs",
    "invokes",
    "main path",
    "mode",
    "optional",
    "prepared inputs",
    "processes",
    "raw input",
    "reference",
    "result",
    "runs",
    "shared downstream",
    "summarizes",
    "tables",
    "plots",
    "report",
    "writes",
}


FONT_FAMILY = "Arial"
NODE_GAP = 32
NOTE_GAP = 20
TRACK_GAP = 38
TOP_PAD = 24
BOTTOM_PAD = 30
LANE_GAP = 34
LANE_BAND_GAP = 44
LANE_WRAP_WIDTH_MIN = 980.0
LANE_WRAP_WIDTH_MAX = 1680.0
ROUTING_GUTTER_MIN = 72.0
ROUTING_GUTTER_MAX = 300.0


@dataclass
class Column:
    id: str
    label: str


@dataclass
class Lane:
    id: str
    label: str


@dataclass
class Node:
    id: str
    label: str
    lane: str
    column: str
    kind: str = "process"
    badge: Optional[str] = None
    meta: Optional[str] = None
    slot: Optional[int] = None
    requested_width: Optional[int] = None
    dx: float = 0.0
    width: float = 220.0
    height: float = 96.0
    x: float = 0.0
    y: float = 0.0
    label_lines: List[str] = field(default_factory=list)
    meta_lines: List[str] = field(default_factory=list)


@dataclass
class Edge:
    src: str
    dst: str
    label: str = ""
    style: str = "solid"


@dataclass
class Group:
    label: str
    from_column: str
    to_column: str
    from_lane: str
    to_lane: str
    accent: Optional[str] = None


@dataclass
class Note:
    text: str
    lane: str
    column: str
    slot: int = 0
    requested_width: Optional[int] = None
    dx: float = 0.0
    width: float = 248.0
    height: float = 104.0
    x: float = 0.0
    y: float = 0.0
    lines: List[str] = field(default_factory=list)


@dataclass
class ModuleMapGroup:
    id: str
    label: str
    modules: List[Dict[str, Any]] = field(default_factory=list)
    description: str = ""
    accent: Optional[str] = None


@dataclass
class ModuleCardRect:
    x: float
    y: float
    width: float
    height: float
    group_index: int
    stack_index: int
    group_left: float
    group_right: float

    @property
    def cx(self) -> float:
        return self.x + self.width / 2

    @property
    def cy(self) -> float:
        return self.y + self.height / 2


@dataclass
class Spec:
    title: str
    subtitle: str
    theme: str
    columns: List[Column]
    lanes: List[Lane]
    nodes: List[Node]
    show_columns: bool = False
    edges: List[Edge] = field(default_factory=list)
    groups: List[Group] = field(default_factory=list)
    notes: List[Note] = field(default_factory=list)


@dataclass
class LayoutInfo:
    width: int
    height: int
    panel_x: int
    panel_y: int
    panel_width: int
    panel_height: int
    header_height: int
    lane_label_width: int
    content_left: float
    column_gap: int
    column_lefts: Dict[str, float]
    column_widths: Dict[str, float]
    lane_column_lefts: Dict[Tuple[str, str], float]
    lane_column_widths: Dict[Tuple[str, str], float]
    lane_lefts: Dict[str, float]
    lane_tops: Dict[str, float]
    lane_heights: Dict[str, float]
    lane_rights: Dict[str, float]


@dataclass
class CellPlan:
    ordered_nodes: List[Node]
    node_tracks: List[List[Node]]
    track_widths: List[float]
    track_heights: List[float]
    track_count: int
    node_block_height: float
    width_need: float


Segment = Tuple[Tuple[float, float], Tuple[float, float]]


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description="Render a polished workflow SVG from a JSON spec.")
    parser.add_argument("--spec", required=True, help="Path to the workflow JSON spec.")
    parser.add_argument("--output", required=True, help="Output SVG path.")
    parser.add_argument("--theme", choices=sorted(THEMES.keys()), default=None, help="Optional theme override.")
    return parser.parse_args()


def require(value: Optional[str], message: str) -> str:
    if not value:
        raise ValueError(message)
    return value


def estimate_text_width(text: str, font_size: int) -> float:
    total = 0.0
    for ch in text:
        if ch in "ilI|.,'`":
            total += 0.27
        elif ch in "mwMW@#%&Q":
            total += 0.88
        elif ch == " ":
            total += 0.33
        elif ch in "[](){}<>/\\-+":
            total += 0.44
        elif ord(ch) > 127:
            total += 0.92
        else:
            total += 0.56
    return total * font_size * 1.06


def hard_wrap(token: str, max_width: float, font_size: int) -> List[str]:
    if not token:
        return [""]
    lines: List[str] = []
    current = ""
    for char in token:
        proposal = current + char
        if current and estimate_text_width(proposal, font_size) > max_width:
            lines.append(current)
            current = char
        else:
            current = proposal
    if current:
        lines.append(current)
    return lines


def wrap_line(text: str, max_width: float, font_size: int) -> List[str]:
    stripped = text.strip()
    if not stripped:
        return [""]
    words = stripped.split()
    lines: List[str] = []
    current = ""
    for word in words:
        proposal = word if not current else f"{current} {word}"
        if estimate_text_width(proposal, font_size) <= max_width:
            current = proposal
            continue
        if current:
            lines.append(current)
            current = ""
        if estimate_text_width(word, font_size) <= max_width:
            current = word
        else:
            chunks = hard_wrap(word, max_width, font_size)
            lines.extend(chunks[:-1])
            current = chunks[-1]
    if current:
        lines.append(current)
    return lines or [""]


def wrap_text_block(text: str, max_width: float, font_size: int) -> List[str]:
    wrapped: List[str] = []
    for raw_line in text.splitlines():
        wrapped.extend(wrap_line(raw_line, max_width, font_size))
    return wrapped or [""]


def limit_lines_with_ellipsis(lines: List[str], limit: int, max_width: float, font_size: int) -> List[str]:
    if len(lines) <= limit:
        return lines
    kept = lines[:limit]
    suffix = "..."
    last = kept[-1].rstrip()
    while last and estimate_text_width(last + suffix, font_size) > max_width:
        last = last[:-1].rstrip()
    kept[-1] = (last + suffix) if last else suffix
    return kept


def auto_node_width(kind: str, label: str, meta: Optional[str], requested_width: Optional[int]) -> int:
    if requested_width is not None:
        return max(180, min(460, int(requested_width)))
    base = {
        "anchor": 12,
        "input": 206,
        "process": 220,
        "bundle": 238,
        "output": 224,
        "report": 224,
        "terminal": 208,
        "decision": 252,
    }.get(kind, 216)
    explicit_label_lines = [line for line in label.splitlines() if line.strip()] or [label]
    explicit_meta_lines = [line for line in (meta or "").splitlines() if line.strip()]
    longest_label = max(estimate_text_width(line, 15) for line in explicit_label_lines)
    longest_meta = max((estimate_text_width(line, 12) for line in explicit_meta_lines), default=0.0)
    longest_line = max(longest_label, longest_meta + 22)
    return int(max(178, min(460, max(base, longest_line + 46))))


def prepare_node(node: Node) -> None:
    if node.kind == "anchor":
        node.width = 12
        node.height = 12
        node.label_lines = []
        node.meta_lines = []
        return
    width = auto_node_width(node.kind, node.label, node.meta, node.requested_width)
    max_width = 520
    while True:
        label_width = width - (78 if node.kind == "decision" else 40)
        meta_width = width - (98 if node.kind == "decision" else 40)
        label_lines = wrap_text_block(node.label, label_width, 15)
        meta_lines = wrap_text_block(node.meta, meta_width, 12) if node.meta else []
        label_lines = limit_lines_with_ellipsis(label_lines, 3, label_width, 15)
        meta_lines = limit_lines_with_ellipsis(meta_lines, 2, meta_width, 12) if meta_lines else []
        label_height = len(label_lines) * 18
        meta_height = len(meta_lines) * 14 if meta_lines else 0
        gap = 8 if meta_lines else 0
        top_pad = 22 if node.kind == "decision" else 18
        bottom_pad = 22 if node.kind == "decision" else 18
        total_height = max(82, top_pad + label_height + gap + meta_height + bottom_pad)
        label_limit = 3
        meta_limit = 2
        if (
            (len(label_lines) <= label_limit and len(meta_lines) <= meta_limit and total_height <= 150)
            or width >= max_width
        ):
            node.width = width
            node.label_lines = label_lines
            node.meta_lines = meta_lines
            node.height = total_height
            break
        width = min(max_width, width + 18)


def prepare_note(note: Note) -> None:
    width = max(192, min(420, int(note.requested_width or 252)))
    while True:
        lines = wrap_text_block(note.text, width - 32, 12)
        lines = limit_lines_with_ellipsis(lines, 4, width - 32, 12)
        if len(lines) <= 4 or width >= 420:
            note.width = width
            note.lines = lines
            note.height = max(58, 14 + len(lines) * 16 + 14)
            break
        width = min(420, width + 18)


def compact_spec(spec: Spec) -> Spec:
    active_lane_ids = {
        node.lane for node in spec.nodes if node.kind != "anchor"
    } | {
        note.lane for note in spec.notes if note.text.strip()
    }
    if not active_lane_ids:
        return spec

    original_lanes = lane_lookup(spec)
    active_lanes = [lane for lane in spec.lanes if lane.id in active_lane_ids]
    if len(active_lanes) == len(spec.lanes):
        return spec

    visible_nodes = [node for node in spec.nodes if node.kind != "anchor"]
    compacted_groups: List[Group] = []
    for group in spec.groups:
        if (
            group.from_column not in {column.id for column in spec.columns}
            or group.to_column not in {column.id for column in spec.columns}
            or group.from_lane not in original_lanes
            or group.to_lane not in original_lanes
        ):
            continue
        col_lookup = column_lookup(spec)
        col_min = min(col_lookup[group.from_column], col_lookup[group.to_column])
        col_max = max(col_lookup[group.from_column], col_lookup[group.to_column])
        lane_min = min(original_lanes[group.from_lane], original_lanes[group.to_lane])
        lane_max = max(original_lanes[group.from_lane], original_lanes[group.to_lane])
        group_lane_ids = {
            node.lane
            for node in visible_nodes
            if node.lane in active_lane_ids
            and col_min <= col_lookup[node.column] <= col_max
            and lane_min <= original_lanes[node.lane] <= lane_max
        }
        group_lane_ids.update(
            note.lane
            for note in spec.notes
            if note.lane in active_lane_ids
            and col_min <= col_lookup[note.column] <= col_max
            and lane_min <= original_lanes[note.lane] <= lane_max
        )
        if not group_lane_ids:
            continue
        ordered_group_lanes = sorted(group_lane_ids, key=lambda lane_id: original_lanes[lane_id])
        compacted_groups.append(
            Group(
                label=group.label,
                from_column=group.from_column,
                to_column=group.to_column,
                from_lane=ordered_group_lanes[0],
                to_lane=ordered_group_lanes[-1],
                accent=group.accent,
            )
        )

    return Spec(
        title=spec.title,
        subtitle=spec.subtitle,
        theme=spec.theme,
        columns=spec.columns,
        lanes=active_lanes,
        nodes=spec.nodes,
        show_columns=spec.show_columns,
        edges=spec.edges,
        groups=compacted_groups,
        notes=spec.notes,
    )


def load_spec(path: Path, theme_override: Optional[str]) -> Spec:
    raw = json.loads(path.read_text(encoding="utf-8-sig"))
    columns = [
        Column(id=require(item.get("id"), "column.id is required"), label=require(item.get("label"), "column.label is required"))
        for item in raw.get("columns", [])
    ]
    lanes = [
        Lane(id=require(item.get("id"), "lane.id is required"), label=require(item.get("label"), "lane.label is required"))
        for item in raw.get("lanes", [])
    ]
    if not columns or not lanes:
        raise ValueError("Spec must define at least one column and one lane.")

    nodes: List[Node] = []
    for item in raw.get("nodes", []):
        node = Node(
            id=require(item.get("id"), "node.id is required"),
            label=require(item.get("label"), f"node {item.get('id')} label is required"),
            lane=require(item.get("lane"), f"node {item.get('id')} lane is required"),
            column=require(item.get("column"), f"node {item.get('id')} column is required"),
            kind=item.get("kind", "process"),
            badge=item.get("badge"),
            meta=item.get("meta"),
            slot=item.get("slot"),
            requested_width=item.get("width"),
            dx=float(item.get("dx", 0.0)),
        )
        prepare_node(node)
        nodes.append(node)

    edges = [
        Edge(
            src=require(item.get("from"), "edge.from is required"),
            dst=require(item.get("to"), "edge.to is required"),
            label=item.get("label", ""),
            style=item.get("style", "solid"),
        )
        for item in raw.get("edges", [])
    ]

    groups = [
        Group(
            label=require(item.get("label"), "group.label is required"),
            from_column=require(item.get("from_column"), "group.from_column is required"),
            to_column=require(item.get("to_column"), "group.to_column is required"),
            from_lane=require(item.get("from_lane"), "group.from_lane is required"),
            to_lane=require(item.get("to_lane"), "group.to_lane is required"),
            accent=item.get("accent"),
        )
        for item in raw.get("groups", [])
    ]

    notes: List[Note] = []
    for item in raw.get("notes", []):
        note = Note(
            text=require(item.get("text"), "note.text is required"),
            lane=require(item.get("lane"), "note.lane is required"),
            column=require(item.get("column"), "note.column is required"),
            slot=int(item.get("slot", 0)),
            requested_width=item.get("width"),
            dx=float(item.get("dx", 0.0)),
        )
        prepare_note(note)
        notes.append(note)

    spec = Spec(
        title=require(raw.get("title"), "title is required"),
        subtitle=require(raw.get("subtitle"), "subtitle is required"),
        theme=theme_override or raw.get("theme", "amber-lab"),
        columns=columns,
        lanes=lanes,
        nodes=nodes,
        show_columns=bool(raw.get("show_columns", False)),
        edges=edges,
        groups=groups,
        notes=notes,
    )
    return compact_spec(spec)


def column_lookup(spec: Spec) -> Dict[str, int]:
    return {column.id: index for index, column in enumerate(spec.columns)}


def lane_lookup(spec: Spec) -> Dict[str, int]:
    return {lane.id: index for index, lane in enumerate(spec.lanes)}


def slot_index(value: Optional[int], default_index: int) -> int:
    return value if value is not None else default_index


def plan_cell(cell_nodes: List[Node]) -> CellPlan:
    ordered_nodes = sorted(cell_nodes, key=lambda node: slot_index(node.slot, cell_nodes.index(node)))
    if not ordered_nodes:
        return CellPlan([], [], [], [], 0, 0.0, 0.0)

    stacked_height = sum(node.height for node in ordered_nodes) + NODE_GAP * (len(ordered_nodes) - 1)
    if len(ordered_nodes) >= 6 or stacked_height >= 560:
        track_count = 3
    elif len(ordered_nodes) >= 3 or stacked_height >= 300:
        track_count = 2
    else:
        track_count = 1

    node_tracks: List[List[Node]] = [[] for _ in range(track_count)]
    track_loads = [0.0 for _ in range(track_count)]
    for node in ordered_nodes:
        track_index = min(range(track_count), key=lambda index: (track_loads[index], len(node_tracks[index])))
        node_tracks[track_index].append(node)
        if track_loads[track_index] > 0:
            track_loads[track_index] += NODE_GAP
        track_loads[track_index] += node.height

    track_widths: List[float] = []
    track_heights: List[float] = []
    for track_nodes in node_tracks:
        if not track_nodes:
            track_widths.append(0.0)
            track_heights.append(0.0)
            continue
        track_widths.append(max(node.width for node in track_nodes))
        track_heights.append(sum(node.height for node in track_nodes) + NODE_GAP * (len(track_nodes) - 1))

    width_need = sum(track_widths) + TRACK_GAP * max(0, track_count - 1)
    node_block_height = max(track_heights, default=0.0)
    return CellPlan(
        ordered_nodes=ordered_nodes,
        node_tracks=node_tracks,
        track_widths=track_widths,
        track_heights=track_heights,
        track_count=track_count,
        node_block_height=node_block_height,
        width_need=width_need,
    )


def item_rect(item) -> Tuple[float, float, float, float]:
    return item.x, item.y, item.x + item.width, item.y + item.height


def vertically_overlaps(a, b, padding: float = 8.0) -> bool:
    _a_left, a_top, _a_right, a_bottom = item_rect(a)
    _b_left, b_top, _b_right, b_bottom = item_rect(b)
    return not (a_bottom + padding <= b_top or b_bottom + padding <= a_top)


def shift_lane_items(items: List[object], dx: float) -> None:
    for item in items:
        item.x += dx


def resolve_lane_item_collisions(spec: Spec, left_limit: float, gap: float = 18.0) -> None:
    """Final pass that keeps boxes in the same lane from overlapping.

    Earlier lane centering/stretching is intentionally aesthetic and can pull
    wide boxes from different columns too close together. This pass preserves
    vertical placement and opens horizontal room only where rectangles collide.
    """
    for lane in spec.lanes:
        items: List[object] = [
            node for node in spec.nodes
            if node.lane == lane.id and node.kind != "anchor"
        ] + [
            note for note in spec.notes
            if note.lane == lane.id
        ]
        if len(items) < 2:
            continue

        for _pass in range(8):
            changed = False
            ordered = sorted(items, key=lambda item: (item.x, item.y, item.width))
            for index, current in enumerate(ordered):
                current_right = current.x + current.width
                for other in ordered[index + 1:]:
                    if other.x >= current_right + gap:
                        break
                    if not vertically_overlaps(current, other):
                        continue
                    needed_shift = current_right + gap - other.x
                    if needed_shift <= 0:
                        continue
                    other.x += needed_shift
                    changed = True
                if changed:
                    break
            if not changed:
                break

        left_edge = min(item.x for item in items)
        if left_edge < left_limit:
            shift_lane_items(items, left_limit - left_edge)


def layout(spec: Spec) -> LayoutInfo:
    cols = column_lookup(spec)
    lanes = lane_lookup(spec)

    panel_x = 24
    panel_y = 24
    header_height = 80 if spec.show_columns else 68
    lane_gap = LANE_GAP
    column_gap = 18 if len(spec.columns) >= 9 else 20 if len(spec.columns) >= 7 else 24 if len(spec.columns) >= 5 else 26
    lane_label_need = max([estimate_text_width(lane.label, 12) + 34 for lane in spec.lanes] + [92])
    lane_label_width = int(max(92, min(220, lane_label_need)))
    content_left = panel_x + 24 + lane_label_width + 18
    content_right_padding = 24
    lane_top_base = panel_y + header_height + 18

    column_widths: Dict[str, float] = {}
    for column in spec.columns:
        node_widths = [node.width + abs(node.dx) * 2 for node in spec.nodes if node.column == column.id]
        note_widths = [note.width + abs(note.dx) * 2 for note in spec.notes if note.column == column.id]
        header_need = estimate_text_width(column.label, 12) + 26
        column_widths[column.id] = max(176.0, min(360.0, max(node_widths + note_widths + [header_need]) + 24))

    column_lefts: Dict[str, float] = {}
    cursor_x = content_left
    for column in spec.columns:
        column_lefts[column.id] = cursor_x
        cursor_x += column_widths[column.id] + column_gap
    global_content_width = cursor_x - content_left - column_gap

    cells: Dict[Tuple[str, str], List[Node]] = {}
    for node in spec.nodes:
        if node.column not in cols:
            raise ValueError(f"Unknown column id for node {node.id}: {node.column}")
        if node.lane not in lanes:
            raise ValueError(f"Unknown lane id for node {node.id}: {node.lane}")
        cells.setdefault((node.lane, node.column), []).append(node)
    cell_plans: Dict[Tuple[str, str], CellPlan] = {
        key: plan_cell(cell_nodes) for key, cell_nodes in cells.items()
    }

    note_cells: Dict[Tuple[str, str], List[Note]] = {}
    for note in spec.notes:
        if note.column not in cols:
            raise ValueError(f"Unknown column id for note: {note.column}")
        if note.lane not in lanes:
            raise ValueError(f"Unknown lane id for note: {note.lane}")
        note_cells.setdefault((note.lane, note.column), []).append(note)

    cell_width_needs: Dict[Tuple[str, str], float] = {}
    cell_height_needs: Dict[Tuple[str, str], float] = {}
    for lane in spec.lanes:
        for column in spec.columns:
            key = (lane.id, column.id)
            cell_nodes = cells.get(key, [])
            cell_notes = note_cells.get(key, [])
            if not cell_nodes and not cell_notes:
                continue
            plan = cell_plans.get(key)
            node_widths = [plan.width_need + max(abs(node.dx) * 2 for node in cell_nodes)] if plan and plan.width_need and cell_nodes else ([plan.width_need] if plan and plan.width_need else [])
            note_widths = [note.width + abs(note.dx) * 2 for note in cell_notes]
            header_need = estimate_text_width(column.label, 12) + 24
            width_cap = 760.0 if plan and plan.track_count >= 3 else 580.0 if plan and plan.track_count > 1 else 340.0
            cell_width_needs[key] = max(168.0, min(width_cap, max(node_widths + note_widths + [header_need]) + 26))

            node_block = plan.node_block_height if plan else 0.0
            ordered_notes = sorted(cell_notes, key=lambda note: note.slot)
            note_block = sum(note.height for note in ordered_notes)
            if ordered_notes:
                note_block += NOTE_GAP * (len(ordered_notes) - 1)
            cell_height = node_block
            if note_block:
                cell_height += NOTE_GAP if cell_height else 0.0
                cell_height += note_block
            cell_height_needs[key] = cell_height

    lane_column_lefts: Dict[Tuple[str, str], float] = {}
    lane_column_widths: Dict[Tuple[str, str], float] = {}
    lane_column_band_offsets: Dict[Tuple[str, str], float] = {}
    lane_extent_by_id: Dict[str, float] = {}
    lane_band_counts: Dict[str, int] = {}
    lane_content_heights: Dict[str, float] = {}
    active_gap = 42.0 if len(spec.columns) <= 5 else 38.0 if len(spec.columns) <= 7 else 34.0
    for lane in spec.lanes:
        active_columns = [
            column.id
            for column in spec.columns
            if cell_width_needs.get((lane.id, column.id), 0.0) > 0.0
        ]
        for column in spec.columns:
            key = (lane.id, column.id)
            lane_column_lefts[key] = content_left
            lane_column_widths[key] = 0.0
            lane_column_band_offsets[key] = 0.0
        if not active_columns:
            lane_extent_by_id[lane.id] = 280.0
            lane_band_counts[lane.id] = 1
            lane_content_heights[lane.id] = 0.0
            continue

        approx_total_width = sum(cell_width_needs[(lane.id, column_id)] for column_id in active_columns) + active_gap * max(0, len(active_columns) - 1)
        wrap_width = max(LANE_WRAP_WIDTH_MIN, min(LANE_WRAP_WIDTH_MAX, 1180.0 + max(0, len(active_columns) - 4) * 82.0))
        if lane.id == "workflow-main" and len(active_columns) <= 6:
            wrap_width = max(wrap_width, approx_total_width * 1.08)
        max_columns_per_band = 4 if len(active_columns) >= 10 else 5 if len(active_columns) >= 7 else 6
        bands: List[List[str]] = []
        if spec.show_columns or len(active_columns) <= 4 or approx_total_width <= wrap_width * 1.05:
            bands = [active_columns]
        else:
            current_band: List[str] = []
            current_width = 0.0
            for column_id in active_columns:
                cell_width = cell_width_needs[(lane.id, column_id)]
                proposed_width = cell_width if not current_band else current_width + active_gap + cell_width
                if current_band and (proposed_width > wrap_width or len(current_band) >= max_columns_per_band):
                    bands.append(current_band)
                    current_band = [column_id]
                    current_width = cell_width
                else:
                    current_band.append(column_id)
                    current_width = proposed_width
            if current_band:
                bands.append(current_band)
            if len(bands) >= 2 and len(bands[-1]) == 1 and len(bands[-2]) >= 3:
                bands[-1].insert(0, bands[-2].pop())

        band_offset = 0.0
        lane_width = 0.0
        for band_index, band in enumerate(bands):
            band_height = max(cell_height_needs[(lane.id, column_id)] for column_id in band)
            band_width = sum(cell_width_needs[(lane.id, column_id)] for column_id in band) + active_gap * max(0, len(band) - 1)
            display_band = band if band_index % 2 == 0 else list(reversed(band))
            band_left = content_left if band_index % 2 == 0 else content_left + max(0.0, wrap_width - band_width)
            cursor_x = band_left
            for column_id in display_band:
                key = (lane.id, column_id)
                lane_column_lefts[key] = cursor_x
                lane_column_widths[key] = cell_width_needs[key]
                lane_column_band_offsets[key] = band_offset
                cursor_x += cell_width_needs[key] + active_gap
            lane_width = max(lane_width, band_left - content_left + band_width)
            band_offset += band_height
            if band_index < len(bands) - 1:
                band_offset += LANE_BAND_GAP

        lane_extent_by_id[lane.id] = max(280.0, lane_width)
        lane_band_counts[lane.id] = len(bands)
        lane_content_heights[lane.id] = band_offset

    lane_heights: Dict[str, float] = {}
    top_pad = TOP_PAD
    bottom_pad = BOTTOM_PAD
    default_lane_height = 102

    for lane in spec.lanes:
        lane_body_height = lane_content_heights.get(lane.id, 0.0)
        lane_heights[lane.id] = max(default_lane_height, top_pad + lane_body_height + bottom_pad)

    lane_tops: Dict[str, float] = {}
    cursor_y = lane_top_base
    for lane in spec.lanes:
        lane_tops[lane.id] = cursor_y
        cursor_y += lane_heights[lane.id] + lane_gap

    node_gap = NODE_GAP
    note_gap = NOTE_GAP
    cell_node_bottoms: Dict[Tuple[str, str], float] = {}
    for (lane_id, column_id), cell_nodes in cells.items():
        plan = cell_plans[(lane_id, column_id)]
        col_left = lane_column_lefts[(lane_id, column_id)]
        col_width = lane_column_widths[(lane_id, column_id)]
        band_top = lane_tops[lane_id] + top_pad + lane_column_band_offsets[(lane_id, column_id)]
        if plan.track_count <= 1:
            y = band_top
            for node in plan.ordered_nodes:
                node.x = col_left + (col_width - node.width) / 2 + node.dx
                node.y = y
                y += node.height + node_gap
            cell_node_bottoms[(lane_id, column_id)] = y - node_gap if plan.ordered_nodes else band_top
            continue

        track_left = col_left + (col_width - plan.width_need) / 2
        track_lefts: List[float] = []
        for track_width in plan.track_widths:
            track_lefts.append(track_left)
            track_left += track_width + TRACK_GAP

        max_bottom = band_top
        for track_index, track_nodes in enumerate(plan.node_tracks):
            y = band_top
            track_width = plan.track_widths[track_index]
            for node in track_nodes:
                node.x = track_lefts[track_index] + (track_width - node.width) / 2 + node.dx
                node.y = y
                y += node.height + node_gap
            if track_nodes:
                max_bottom = max(max_bottom, y - node_gap)
        cell_node_bottoms[(lane_id, column_id)] = max_bottom

    for (lane_id, column_id), cell_notes in note_cells.items():
        ordered_notes = sorted(cell_notes, key=lambda note: note.slot)
        y = lane_tops[lane_id] + top_pad + lane_column_band_offsets[(lane_id, column_id)]
        node_bottom = cell_node_bottoms.get((lane_id, column_id))
        if node_bottom is not None:
            y = node_bottom + note_gap
        col_left = lane_column_lefts[(lane_id, column_id)]
        col_width = lane_column_widths[(lane_id, column_id)]
        for note in ordered_notes:
            note.width = min(note.width, col_width - 14)
            prepare_note(note)
            note.x = col_left + (col_width - note.width) / 2 + note.dx
            note.y = y
            y += note.height + note_gap

    for lane in spec.lanes:
        active_columns = [
            column.id
            for column in spec.columns
            if cells.get((lane.id, column.id)) or note_cells.get((lane.id, column.id))
        ]
        if not active_columns or lane_band_counts.get(lane.id, 1) > 1:
            continue
        global_centers = [
            column_lefts[column_id] + column_widths[column_id] / 2 for column_id in active_columns
        ]
        local_centers = [
            lane_column_lefts[(lane.id, column_id)] + lane_column_widths[(lane.id, column_id)] / 2
            for column_id in active_columns
            if lane_column_widths[(lane.id, column_id)] > 0
        ]
        if not local_centers:
            continue
        lane_nodes = [node for node in spec.nodes if node.lane == lane.id]
        lane_notes = [note for note in spec.notes if note.lane == lane.id]
        lane_items_left = [node.x for node in lane_nodes] + [note.x for note in lane_notes]
        lane_items_right = [node.x + node.width for node in lane_nodes] + [note.x + note.width for note in lane_notes]
        if not lane_items_left or not lane_items_right:
            continue
        local_center = sum(local_centers) / len(local_centers)
        global_center = sum(global_centers) / len(global_centers)
        local_span = max(local_centers) - min(local_centers)
        global_span = max(global_centers) - min(global_centers)
        lane_content_width = max(lane_items_right) - min(lane_items_left)
        lane_item_count = len(lane_nodes) + len(lane_notes)
        stretch_strength = min(0.68, 0.22 + max(0.0, lane_item_count - 4) * 0.045 + max(0.0, len(active_columns) - 2) * 0.05)
        center_strength = max(0.46, 0.82 - max(0.0, lane_item_count - 3) * 0.045 - max(0.0, len(active_columns) - 2) * 0.05)
        target_center = local_center + (global_center - local_center) * center_strength
        scale = 1.0
        if local_span > 64.0 and global_span > local_span + 28.0:
            scale = 1.0 + (global_span / local_span - 1.0) * stretch_strength
        if lane_content_width > 0:
            max_scale = max(1.0, (global_content_width - 20.0) / lane_content_width)
            scale = min(scale, max_scale)
        if abs(target_center - local_center) < 8.0 and abs(scale - 1.0) < 0.05:
            continue
        for node in lane_nodes:
            node.x = target_center + (node.x - local_center) * scale
        for note in lane_notes:
            note.x = target_center + (note.x - local_center) * scale
        shifted_left = [node.x for node in lane_nodes] + [note.x for note in lane_notes]
        shifted_right = [node.x + node.width for node in lane_nodes] + [note.x + note.width for note in lane_notes]
        min_shift = content_left - min(shifted_left)
        max_shift = content_left + global_content_width - max(shifted_right)
        shift = 0.0
        if min_shift > 0:
            shift = min_shift
        elif max_shift < 0:
            shift = max_shift
        if abs(shift) >= 0.5:
            for node in lane_nodes:
                node.x += shift
            for note in lane_notes:
                note.x += shift

        balanced_left = [node.x for node in lane_nodes] + [note.x for note in lane_notes]
        balanced_right = [node.x + node.width for node in lane_nodes] + [note.x + note.width for note in lane_notes]
        if balanced_left and balanced_right:
            left_gap = min(balanced_left) - content_left
            right_gap = content_left + global_content_width - max(balanced_right)
            gap_delta = right_gap - left_gap
            if abs(gap_delta) > 120.0:
                rebalance = gap_delta * 0.42
                rebalance = max(content_left - min(balanced_left), min(rebalance, content_left + global_content_width - max(balanced_right)))
                if abs(rebalance) >= 10.0:
                    for node in lane_nodes:
                        node.x += rebalance
                    for note in lane_notes:
                        note.x += rebalance

    resolve_lane_item_collisions(spec, content_left)

    edge_count = len(spec.edges)
    degree: Dict[str, int] = {}
    long_edge_count = 0
    for edge in spec.edges:
        degree[edge.src] = degree.get(edge.src, 0) + 1
        degree[edge.dst] = degree.get(edge.dst, 0) + 1
        src = next((node for node in spec.nodes if node.id == edge.src), None)
        dst = next((node for node in spec.nodes if node.id == edge.dst), None)
        if src is not None and dst is not None:
            if abs(lanes[src.lane] - lanes[dst.lane]) >= 2 or abs(cols[src.column] - cols[dst.column]) >= 3:
                long_edge_count += 1
    max_degree = max(degree.values(), default=0)
    routing_gutter = 0.0
    if edge_count:
        routing_gutter = min(
            ROUTING_GUTTER_MAX,
            ROUTING_GUTTER_MIN + max(0, edge_count - 8) * 5.0 + max(0, max_degree - 3) * 26.0 + long_edge_count * 8.0,
        )

    baseline_content_width = global_content_width if spec.show_columns else max(lane_extent_by_id.values(), default=280.0)
    lane_left_limit = content_left - 18
    lane_right_limit = panel_x + 24 + lane_label_width + 18 + baseline_content_width + routing_gutter + content_right_padding - 14
    lane_lefts: Dict[str, float] = {}
    lane_rights: Dict[str, float] = {}
    default_lane_left = lane_left_limit
    default_lane_right = content_left + 280
    for lane in spec.lanes:
        left_edges: List[float] = []
        right_edges: List[float] = []
        for node in spec.nodes:
            if node.lane == lane.id:
                left_edges.append(node.x)
                right_edges.append(node.x + node.width)
        for note in spec.notes:
            if note.lane == lane.id:
                left_edges.append(note.x)
                right_edges.append(note.x + note.width)
        lane_left = min(left_edges) - 20 if left_edges else default_lane_left
        lane_right = max(right_edges) + 26 if right_edges else default_lane_right
        lane_lefts[lane.id] = max(lane_left, lane_left_limit)
        lane_rights[lane.id] = max(lane_right, default_lane_right)

    actual_right_candidates = [content_left + 280.0 + routing_gutter] + [node.x + node.width for node in spec.nodes] + [note.x + note.width for note in spec.notes]
    if spec.show_columns:
        actual_right_candidates += [column_lefts[column.id] + column_widths[column.id] for column in spec.columns]
    actual_content_right = max(actual_right_candidates)
    title_needed = estimate_text_width(spec.title, 24) + 180
    subtitle_needed = estimate_text_width(spec.subtitle, 13) + 180
    content_width = max(actual_content_right - content_left + routing_gutter, title_needed, subtitle_needed, baseline_content_width * 0.72)
    width = int(content_left + content_width + content_right_padding + panel_x)
    panel_height = int(cursor_y - lane_gap - panel_y + 44)
    height = panel_y + panel_height + 28
    return LayoutInfo(
        width=width,
        height=height,
        panel_x=panel_x,
        panel_y=panel_y,
        panel_width=width - panel_x * 2,
        panel_height=panel_height,
        header_height=header_height,
        lane_label_width=lane_label_width,
        content_left=content_left,
        column_gap=column_gap,
        column_lefts=column_lefts,
        column_widths=column_widths,
        lane_column_lefts=lane_column_lefts,
        lane_column_widths=lane_column_widths,
        lane_lefts=lane_lefts,
        lane_tops=lane_tops,
        lane_heights=lane_heights,
        lane_rights=lane_rights,
    )
