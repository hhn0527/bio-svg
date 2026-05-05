from __future__ import annotations

import hashlib
from typing import Any, Dict, Iterable, List, Optional, Sequence, Set, Tuple


SCENE_STYLE_PROFILES = {"scientific-illustration", "colorful-bio-figure"}
SCENE_BOLDNESS_LEVELS = {"logic", "balanced", "illustrative"}
SCENE_FAMILIES = [
    "graphical-abstract-core",
    "storyboard-panels",
    "results-gallery",
    "central-hub-orbit",
    "diagonal-assay-cascade",
    "multi-panel-method-board",
    "results-led-composition",
    "split-experiment-map",
]

SCENE_VARIANTS: Dict[str, List[str]] = {
    "graphical-abstract-core": ["central-object-panels", "hero-left-results", "orbit-card-board"],
    "storyboard-panels": ["three-panel-story", "diagonal-storyboard", "cascade-with-zoom"],
    "results-gallery": ["result-wall", "bottom-result-gallery", "crescent-gallery"],
    "central-hub-orbit": ["orbit-panels", "left-rail-orbit", "nested-hub"],
    "diagonal-assay-cascade": ["stepped-cascade", "s-curve-panels", "top-left-to-bottom-right"],
    "multi-panel-method-board": ["board-quadrants", "staggered-panels", "layered-methods"],
    "results-led-composition": ["right-results-wall", "bottom-gallery", "results-crescent"],
    "split-experiment-map": ["dual-source-map", "two-island-merge", "parallel-assays"],
}

SCENE_ROLES = {
    "sample-rail",
    "prep-zone",
    "method-cluster",
    "validation-panel",
    "result-panel",
    "output-terminal",
}

NODE_VISUAL_ROLES = SCENE_ROLES | {"hero-object"}

SCENE_BALANCE_ROLE_ANCHORS: Dict[str, Dict[str, Tuple[float, float]]] = {
    "graphical-abstract-core": {
        "sample-rail": (0.13, 0.54),
        "prep-zone": (0.36, 0.30),
        "method-cluster": (0.40, 0.72),
        "validation-panel": (0.64, 0.64),
        "result-panel": (0.82, 0.34),
        "output-terminal": (0.76, 0.78),
    },
    "storyboard-panels": {
        "sample-rail": (0.13, 0.40),
        "prep-zone": (0.30, 0.25),
        "method-cluster": (0.52, 0.58),
        "validation-panel": (0.70, 0.72),
        "result-panel": (0.86, 0.32),
        "output-terminal": (0.84, 0.72),
    },
    "results-gallery": {
        "sample-rail": (0.14, 0.55),
        "prep-zone": (0.36, 0.34),
        "method-cluster": (0.42, 0.74),
        "validation-panel": (0.62, 0.72),
        "result-panel": (0.78, 0.23),
        "output-terminal": (0.79, 0.75),
    },
    "central-hub-orbit": {
        "sample-rail": (0.13, 0.52),
        "prep-zone": (0.38, 0.25),
        "method-cluster": (0.43, 0.70),
        "validation-panel": (0.67, 0.56),
        "result-panel": (0.82, 0.32),
        "output-terminal": (0.66, 0.82),
    },
    "diagonal-assay-cascade": {
        "sample-rail": (0.12, 0.20),
        "prep-zone": (0.30, 0.36),
        "method-cluster": (0.50, 0.55),
        "validation-panel": (0.69, 0.72),
        "result-panel": (0.84, 0.45),
        "output-terminal": (0.70, 0.84),
    },
    "multi-panel-method-board": {
        "sample-rail": (0.12, 0.44),
        "prep-zone": (0.36, 0.22),
        "method-cluster": (0.50, 0.62),
        "validation-panel": (0.67, 0.58),
        "result-panel": (0.84, 0.30),
        "output-terminal": (0.54, 0.84),
    },
    "results-led-composition": {
        "sample-rail": (0.13, 0.50),
        "prep-zone": (0.34, 0.30),
        "method-cluster": (0.43, 0.68),
        "validation-panel": (0.62, 0.64),
        "result-panel": (0.80, 0.22),
        "output-terminal": (0.78, 0.72),
    },
    "split-experiment-map": {
        "sample-rail": (0.13, 0.31),
        "prep-zone": (0.22, 0.68),
        "method-cluster": (0.52, 0.36),
        "validation-panel": (0.65, 0.70),
        "result-panel": (0.84, 0.40),
        "output-terminal": (0.58, 0.84),
    },
}

SCENE_BALANCE_VARIANT_NUDGES: Dict[str, Dict[str, Tuple[float, float]]] = {
    "central-object-panels": {"result-panel": (0.04, -0.04), "output-terminal": (0.02, 0.04)},
    "hero-left-results": {"method-cluster": (0.06, 0.03), "result-panel": (0.08, 0.00), "output-terminal": (0.06, 0.04)},
    "orbit-card-board": {"sample-rail": (-0.03, 0.04), "method-cluster": (-0.04, 0.03), "result-panel": (0.04, -0.03)},
    "three-panel-story": {"prep-zone": (0.02, -0.03), "validation-panel": (0.02, 0.04)},
    "diagonal-storyboard": {"method-cluster": (0.04, 0.05), "validation-panel": (0.04, 0.06), "output-terminal": (-0.04, 0.04)},
    "cascade-with-zoom": {"validation-panel": (-0.05, 0.07), "result-panel": (0.04, -0.04)},
    "result-wall": {"result-panel": (0.06, -0.07), "sample-rail": (-0.02, 0.04)},
    "bottom-result-gallery": {"result-panel": (-0.02, 0.16), "output-terminal": (0.00, 0.13)},
    "crescent-gallery": {"prep-zone": (0.00, -0.08), "result-panel": (0.07, -0.01), "output-terminal": (-0.03, 0.10)},
    "orbit-panels": {"method-cluster": (-0.05, 0.06), "result-panel": (0.04, -0.04)},
    "left-rail-orbit": {"sample-rail": (-0.06, -0.02), "validation-panel": (0.05, -0.02), "result-panel": (0.06, 0.02)},
    "nested-hub": {"method-cluster": (-0.08, 0.00), "result-panel": (0.04, -0.06), "output-terminal": (-0.05, 0.08)},
    "stepped-cascade": {"method-cluster": (0.03, 0.04), "validation-panel": (0.04, 0.06), "output-terminal": (-0.03, 0.08)},
    "s-curve-panels": {"prep-zone": (0.04, -0.06), "method-cluster": (-0.05, 0.06), "result-panel": (0.04, -0.05)},
    "top-left-to-bottom-right": {"sample-rail": (-0.03, -0.04), "validation-panel": (0.05, 0.07), "output-terminal": (0.02, 0.08)},
    "board-quadrants": {"prep-zone": (0.02, -0.07), "method-cluster": (-0.04, 0.06), "result-panel": (0.05, -0.04)},
    "staggered-panels": {"sample-rail": (-0.03, 0.04), "validation-panel": (0.03, 0.05), "output-terminal": (0.02, 0.08)},
    "layered-methods": {"method-cluster": (0.00, 0.08), "result-panel": (0.05, -0.05), "output-terminal": (-0.02, 0.08)},
    "right-results-wall": {"result-panel": (0.08, -0.06), "output-terminal": (0.06, 0.05), "sample-rail": (-0.03, 0.02)},
    "bottom-gallery": {"result-panel": (-0.03, 0.16), "output-terminal": (0.02, 0.15)},
    "results-crescent": {"prep-zone": (0.00, -0.07), "result-panel": (0.08, 0.00), "output-terminal": (-0.02, 0.11)},
    "dual-source-map": {"sample-rail": (-0.07, -0.02), "prep-zone": (-0.04, 0.08), "output-terminal": (-0.02, 0.08)},
    "two-island-merge": {"sample-rail": (-0.05, -0.05), "prep-zone": (-0.02, 0.07), "validation-panel": (0.04, 0.07)},
    "parallel-assays": {"sample-rail": (-0.06, -0.04), "prep-zone": (-0.02, 0.07), "method-cluster": (0.04, -0.03)},
}

SCENE_BALANCE_ROLE_WEIGHTS = {
    "sample-rail": 1.0,
    "prep-zone": 1.05,
    "method-cluster": 1.22,
    "validation-panel": 1.08,
    "result-panel": 1.18,
    "output-terminal": 1.10,
}


def dense_scene_style_enabled(style_profile: str) -> bool:
    return style_profile in SCENE_STYLE_PROFILES


def dense_scene_legacy_colorful(raw: Dict[str, Any]) -> bool:
    body = raw.get("dense_spec") if isinstance(raw.get("dense_spec"), dict) else {}
    return bool(raw.get("dense_legacy_colorful") or body.get("dense_legacy_colorful"))


def dense_scene_boldness(raw: Dict[str, Any]) -> str:
    body = raw.get("dense_spec") if isinstance(raw.get("dense_spec"), dict) else {}
    value = _text(raw.get("dense_scene_boldness") or body.get("dense_scene_boldness"), "balanced").lower()
    return value if value in SCENE_BOLDNESS_LEVELS else "balanced"


def _body(raw: Dict[str, Any]) -> Dict[str, Any]:
    body = raw.get("dense_spec")
    return body if isinstance(body, dict) else raw


def _text(value: object, fallback: str = "") -> str:
    text = str(value or "").strip()
    return text or fallback


def _signature_text(value: object, limit: int = 900) -> str:
    if isinstance(value, dict):
        parts = [
            f"{str(key)}:{_signature_text(item, max(40, limit // 4))}"
            for key, item in sorted(value.items(), key=lambda pair: str(pair[0]))[:12]
        ]
        return ";".join(parts)[:limit]
    if isinstance(value, (list, tuple, set)):
        parts = [_signature_text(item, max(40, limit // 6)) for item in list(value)[:16]]
        return ";".join(part for part in parts if part)[:limit]
    return re_compact(str(value or ""))[:limit]


def re_compact(value: str) -> str:
    return " ".join(value.strip().lower().split())


def _attr(item: object, name: str, fallback: object = "") -> object:
    if isinstance(item, dict):
        return item.get(name, fallback)
    return getattr(item, name, fallback)


def _set_attr(item: object, name: str, value: object) -> None:
    if isinstance(item, dict):
        item[name] = value
    else:
        setattr(item, name, value)


def _nodes_of(group: object) -> List[object]:
    if isinstance(group, dict):
        nodes = group.get("nodes", [])
    else:
        nodes = getattr(group, "nodes", [])
    return list(nodes or [])


def _group_id(group: object) -> str:
    return _text(_attr(group, "id"))


def _node_id(node: object) -> str:
    return _text(_attr(node, "id"))


def _edge_src(edge: object) -> str:
    return _text(_attr(edge, "src") or _attr(edge, "from") or _attr(edge, "source"))


def _edge_dst(edge: object) -> str:
    return _text(_attr(edge, "dst") or _attr(edge, "to") or _attr(edge, "target"))


def _edge_role(edge: object) -> str:
    return _text(_attr(edge, "role"), "main").lower()


def _node_signal(node: object) -> str:
    return " ".join(
        [
            _text(_attr(node, "id")),
            _text(_attr(node, "label")),
            _text(_attr(node, "kind")),
            _text(_attr(node, "shape")),
            _text(_attr(node, "group")),
            _text(_attr(node, "dag_role")),
        ]
    ).lower()


def _group_signal(group: object) -> str:
    return " ".join(
        [
            _text(_attr(group, "id")),
            _text(_attr(group, "label")),
            _text(_attr(group, "layout")),
            " ".join(_node_signal(node) for node in _nodes_of(group)[:5]),
        ]
    ).lower()


def _all_nodes(groups: Sequence[object]) -> List[object]:
    nodes: List[object] = []
    for group in groups:
        nodes.extend(_nodes_of(group))
    return nodes


def _degree_maps(edges: Sequence[object]) -> Tuple[Dict[str, int], Dict[str, int]]:
    outgoing: Dict[str, int] = {}
    incoming: Dict[str, int] = {}
    for edge in edges:
        src = _edge_src(edge)
        dst = _edge_dst(edge)
        if src:
            outgoing[src] = outgoing.get(src, 0) + 1
        if dst:
            incoming[dst] = incoming.get(dst, 0) + 1
    return outgoing, incoming


def dense_scene_group_role(group: object) -> str:
    explicit = _text(_attr(group, "scene_role")).lower()
    if explicit in SCENE_ROLES:
        return explicit
    layout = _text(_attr(group, "layout")).lower()
    signal = _group_signal(group)
    label_signal = " ".join([_text(_attr(group, "id")), _text(_attr(group, "label"))]).lower()
    if layout == "paired-inputs":
        return "sample-rail"
    if layout == "method-grid":
        return "method-cluster"
    if layout == "output-stream":
        return "output-terminal"
    if layout == "report-sidebar":
        return "result-panel"
    if layout == "process-region" and any(term in signal for term in ["merge", "integrat", "consensus", "downstream", "review", "classif", "cluster"]):
        return "validation-panel"
    if layout == "process-region" and any(term in signal for term in ["prep", "qc", "matrix", "shared", "normalize", "normalise", "annotat", "feature", "filter"]):
        return "prep-zone"
    if any(term in label_signal for term in ["input", "source", "sample", "cohort"]):
        return "sample-rail"
    if any(term in signal for term in ["output", "export", "deliverable", "archive"]):
        return "output-terminal"
    if any(term in signal for term in ["report", "qc", "quality", "statistic", "diagnostic", "validation"]):
        return "result-panel"
    if any(term in signal for term in ["merge", "integrat", "consensus", "downstream", "review", "classif", "cluster"]):
        return "validation-panel"
    if any(term in signal for term in ["method", "algorithm", "worker", "score"]):
        return "method-cluster"
    return "prep-zone"


def _node_visual_role(node: object, group_role: str, outgoing: Dict[str, int], incoming: Dict[str, int]) -> str:
    explicit = _text(_attr(node, "visual_role")).lower()
    if explicit in NODE_VISUAL_ROLES:
        return explicit
    kind = _text(_attr(node, "kind")).lower()
    shape = _text(_attr(node, "shape")).lower()
    signal = _node_signal(node)
    if kind == "input" or group_role == "sample-rail":
        return "sample-rail"
    if kind in {"output", "terminal"} or group_role == "output-terminal":
        return "output-terminal"
    if kind == "decision" or shape == "diamond":
        return "validation-panel"
    if kind == "bundle" or shape == "stack" or outgoing.get(_node_id(node), 0) >= 4 or incoming.get(_node_id(node), 0) >= 4:
        return "hero-object"
    if group_role == "method-cluster" or shape == "worker" or "method" in signal:
        return "method-cluster"
    if group_role == "result-panel" or "report" in signal or "plot" in signal:
        return "result-panel"
    return group_role


def dense_scene_hero_glyph(node: Optional[object]) -> str:
    signal = _node_signal(node) if node is not None else ""
    if any(term in signal for term in ["matrix", "table", "feature", "profile", "expression", "score"]):
        return "matrix-hero"
    if any(term in signal for term in ["cell", "sample", "cohort", "tumor", "immune"]):
        return "cell-cluster-hero"
    if any(term in signal for term in ["network", "pathway", "graph", "interaction", "receptor", "ligand"]):
        return "network-hero"
    return "assay-board-hero"


def dense_scene_hero_node(groups: Sequence[object], edges: Sequence[object]) -> Tuple[Optional[object], float, List[str]]:
    outgoing, incoming = _degree_maps(edges)
    best: Optional[object] = None
    best_score = -999.0
    best_reasons: List[str] = []
    for node in _all_nodes(groups):
        node_id = _node_id(node)
        kind = _text(_attr(node, "kind")).lower()
        shape = _text(_attr(node, "shape")).lower()
        signal = _node_signal(node)
        fanout = outgoing.get(node_id, 0)
        fanin = incoming.get(node_id, 0)
        score = fanout * 2.35 + fanin * 1.45
        reasons: List[str] = []
        if fanout >= 3:
            reasons.append(f"high fan-out ({fanout})")
        if fanin >= 3:
            reasons.append(f"high merge degree ({fanin})")
        if kind == "bundle" or shape == "stack":
            score += 5.0
            reasons.append("shared object / bundle")
        if any(term in signal for term in ["shared", "matrix", "object", "feature", "profile", "table", "model", "network"]):
            score += 2.4
            reasons.append("strong visual anchor label")
        if kind in {"output", "terminal", "report"} or any(term in signal for term in ["report", "output", "archive"]):
            score -= 5.5
        if kind == "input":
            score -= 1.2
        if score > best_score:
            best = node
            best_score = score
            best_reasons = reasons or ["highest visible graph centrality"]
    return best, best_score, best_reasons


def _scene_counts(groups: Sequence[object], edges: Sequence[object]) -> Dict[str, int]:
    group_roles = { _group_id(group): dense_scene_group_role(group) for group in groups }
    nodes = _all_nodes(groups)
    outgoing, incoming = _degree_maps(edges)
    counts: Dict[str, int] = {
        "node_count": len(nodes),
        "edge_count": len(edges),
        "group_count": len(groups),
        "input_nodes": 0,
        "method_nodes": 0,
        "output_nodes": 0,
        "report_nodes": 0,
        "decision_nodes": 0,
        "bundle_nodes": 0,
        "sample_groups": sum(1 for role in group_roles.values() if role == "sample-rail"),
        "method_groups": sum(1 for role in group_roles.values() if role == "method-cluster"),
        "result_groups": sum(1 for role in group_roles.values() if role in {"result-panel", "validation-panel"}),
        "output_groups": sum(1 for role in group_roles.values() if role == "output-terminal"),
        "fanout_edges": sum(1 for edge in edges if _edge_role(edge) == "fanout"),
        "merge_edges": sum(1 for edge in edges if _edge_role(edge) == "merge"),
        "report_edges": sum(1 for edge in edges if _edge_role(edge) == "report"),
        "optional_edges": sum(1 for edge in edges if _edge_role(edge) in {"optional", "example", "feedback"}),
        "max_out_degree": max(outgoing.values(), default=0),
        "max_in_degree": max(incoming.values(), default=0),
    }
    for node in nodes:
        kind = _text(_attr(node, "kind")).lower()
        shape = _text(_attr(node, "shape")).lower()
        group_role = group_roles.get(_text(_attr(node, "group")), "")
        signal = _node_signal(node)
        if kind == "input" or group_role == "sample-rail":
            counts["input_nodes"] += 1
        if shape == "worker" or group_role == "method-cluster":
            counts["method_nodes"] += 1
        if kind in {"output", "terminal"} or group_role == "output-terminal":
            counts["output_nodes"] += 1
        if group_role == "result-panel" or "report" in signal or "plot" in signal:
            counts["report_nodes"] += 1
        if kind == "decision" or shape == "diamond":
            counts["decision_nodes"] += 1
        if kind == "bundle" or shape == "stack":
            counts["bundle_nodes"] += 1
    return counts


def _bounded(value: float, low: float = 0.0, high: float = 10.0) -> float:
    return max(low, min(high, value))


def _scene_balance_quadrant(x: float, y: float) -> str:
    if x < 0.5 and y < 0.5:
        return "nw"
    if x >= 0.5 and y < 0.5:
        return "ne"
    if x < 0.5 and y >= 0.5:
        return "sw"
    return "se"


def dense_scene_content_balance_estimate(
    groups: Sequence[object],
    family: str,
    variant: str,
) -> Tuple[float, Dict[str, object], List[str], List[str]]:
    anchors = SCENE_BALANCE_ROLE_ANCHORS.get(family, SCENE_BALANCE_ROLE_ANCHORS["central-hub-orbit"])
    nudges = SCENE_BALANCE_VARIANT_NUDGES.get(variant, {})
    role_seen: Dict[str, int] = {}
    quadrant_weights = {"nw": 0.0, "ne": 0.0, "sw": 0.0, "se": 0.0}
    weighted_x = 0.0
    weighted_y = 0.0
    total_weight = 0.0
    occupied_role_quadrants: Set[str] = set()

    for group in groups:
        role = dense_scene_group_role(group)
        seen = role_seen.get(role, 0)
        role_seen[role] = seen + 1
        x, y = anchors.get(role, anchors["prep-zone"])
        dx, dy = nudges.get(role, (0.0, 0.0))
        repeat_x = ((seen % 2) * 2 - 1) * min(0.11, 0.035 * (seen + 1))
        repeat_y = min(0.16, 0.045 * (seen // 2 + seen))
        if role in {"result-panel", "output-terminal"}:
            repeat_y *= 0.75
        x = max(0.06, min(0.94, x + dx + repeat_x))
        y = max(0.08, min(0.92, y + dy + repeat_y))
        nodes = _nodes_of(group)
        weight = SCENE_BALANCE_ROLE_WEIGHTS.get(role, 1.0) * (1.0 + min(2.8, len(nodes) / 5.0))
        quadrant = _scene_balance_quadrant(x, y)
        quadrant_weights[quadrant] += weight
        total_weight += weight
        weighted_x += x * weight
        weighted_y += y * weight
        occupied_role_quadrants.add(f"{role}:{quadrant}")

    if not total_weight:
        return 8.0, {"max_quadrant_share": 0.0, "center_offset": 0.0, "empty_quadrants": 0}, ["no scene content to balance"], []

    shares = {key: value / total_weight for key, value in quadrant_weights.items()}
    max_quadrant = max(shares, key=lambda key: shares[key])
    max_share = shares[max_quadrant]
    empty_quadrants = sum(1 for value in shares.values() if value < 0.055)
    center_x = weighted_x / total_weight
    center_y = weighted_y / total_weight
    center_offset = abs(center_x - 0.5) + abs(center_y - 0.5)
    role_quadrant_count = len({item.split(":", 1)[1] for item in occupied_role_quadrants})

    score = 9.4
    score -= max(0.0, max_share - 0.58) * 12.0
    score -= max(0.0, center_offset - 0.18) * 5.0
    if len(groups) >= 5:
        score -= max(0, empty_quadrants - 1) * 0.55
    if len(groups) >= 4 and role_quadrant_count <= 2:
        score -= 0.8
    score = _bounded(score)

    reasons: List[str] = []
    penalties: List[str] = []
    if score >= 7.7:
        reasons.append("scene roles occupy multiple canvas regions")
    if max_share > 0.62:
        penalties.append(f"estimated content load is concentrated in {max_quadrant}")
    if center_offset > 0.26:
        penalties.append("estimated center of mass drifts away from the composition center")
    if empty_quadrants >= 2 and len(groups) >= 5:
        penalties.append("estimated scene leaves multiple quadrants underused")

    metrics = {
        "quadrant_shares": {key: round(value, 3) for key, value in shares.items()},
        "max_quadrant": max_quadrant,
        "max_quadrant_share": round(max_share, 3),
        "center": {"x": round(center_x, 3), "y": round(center_y, 3)},
        "center_offset": round(center_offset, 3),
        "empty_quadrants": empty_quadrants,
    }
    return score, metrics, reasons, penalties


def dense_scene_diversity_signature(
    groups: Sequence[object],
    edges: Sequence[object],
    raw: Optional[Dict[str, Any]] = None,
    hero: Optional[object] = None,
) -> str:
    raw = raw or {}
    counts = _scene_counts(groups, edges)
    outgoing, incoming = _degree_maps(edges)
    group_parts = []
    node_role_counts: Dict[str, int] = {}
    edge_role_counts: Dict[str, int] = {}
    for group in groups:
        role = dense_scene_group_role(group)
        nodes = _nodes_of(group)
        group_parts.append(
            ":".join(
                [
                    _group_id(group),
                    role,
                    re_compact(_text(_attr(group, "label")))[:42],
                    str(len(nodes)),
                    _text(_attr(group, "layout")),
                ]
            )
        )
        for node in nodes:
            visual_role = _node_visual_role(node, role, outgoing, incoming)
            node_role_counts[visual_role] = node_role_counts.get(visual_role, 0) + 1
    for edge in edges:
        role = _edge_role(edge)
        edge_role_counts[role] = edge_role_counts.get(role, 0) + 1

    body = _body(raw)
    raw_sources = [
        raw,
        body,
        raw.get("_interpretation") if isinstance(raw, dict) else {},
        body.get("_interpretation") if isinstance(body, dict) else {},
        raw.get("detail_ledger") if isinstance(raw, dict) else {},
        body.get("detail_ledger") if isinstance(body, dict) else {},
    ]
    evidence_parts: List[str] = []
    for source in raw_sources:
        if not isinstance(source, dict):
            continue
        for key in [
            "same_domain_differentiators",
            "story_graph",
            "story_signature",
            "stage_evidence_table",
            "artifact_graph",
            "dense_story_shape",
            "primary_inputs",
            "shared_intermediates",
            "final_deliverables",
        ]:
            if key in source:
                evidence_parts.append(f"{key}={_signature_text(source.get(key), 500)}")

    signature = {
        "counts": counts,
        "groups": group_parts,
        "node_roles": node_role_counts,
        "edge_roles": edge_role_counts,
        "hero": _node_id(hero) if hero is not None else "",
        "hero_label": _text(_attr(hero, "label")) if hero is not None else "",
        "evidence": evidence_parts[:8],
    }
    return _signature_text(signature, 2200)


def _scene_hash(signature: str, family: str, variant: str) -> float:
    digest = hashlib.sha1(f"{signature}|{family}|{variant}".encode("utf-8")).hexdigest()
    return (int(digest[:8], 16) % 1000) / 1000.0


def _requested_scene(raw: Dict[str, Any]) -> Tuple[str, str]:
    body = _body(raw)
    family = _text(raw.get("dense_scene_family") or body.get("dense_scene_family"), "").lower()
    if not family:
        layout_family = _text(raw.get("dense_layout_family") or body.get("dense_layout_family"), "").lower()
        family = layout_family if layout_family in SCENE_FAMILIES else ""
    variant = _text(raw.get("dense_scene_variant") or body.get("dense_scene_variant") or raw.get("dense_layout_variant") or body.get("dense_layout_variant"), "").lower()
    return family if family in SCENE_FAMILIES else "", variant


def _visible_target(node_count: int, boldness: str) -> int:
    if node_count <= 0:
        return 0
    if boldness == "logic":
        return node_count if node_count <= 24 else max(20, min(34, int(node_count * 0.66)))
    if boldness == "illustrative":
        return node_count if node_count <= 12 else max(8, min(16, int(node_count * 0.36)))
    if node_count <= 18:
        return node_count
    return max(16, min(24, int(node_count * 0.52)))


def dense_scene_candidates(
    groups: Sequence[object],
    edges: Sequence[object],
    raw: Optional[Dict[str, Any]] = None,
    intensity: str = "paper",
    style_profile: str = "scientific-illustration",
) -> List[Dict[str, object]]:
    raw = raw or {}
    requested_family, requested_variant = _requested_scene(raw)
    boldness = dense_scene_boldness(raw)
    counts = _scene_counts(groups, edges)
    hero, hero_score, hero_reasons = dense_scene_hero_node(groups, edges)
    diversity_signature = dense_scene_diversity_signature(groups, edges, raw, hero)
    node_count = counts["node_count"]
    visible_target = _visible_target(node_count, boldness)
    compressed_count = max(0, node_count - visible_target)
    edge_suppression_potential = counts["fanout_edges"] + counts["report_edges"] + counts["optional_edges"] + max(0, counts["merge_edges"] - 3)
    items: List[Dict[str, object]] = []

    for family in SCENE_FAMILIES:
        for variant in SCENE_VARIANTS[family]:
            reasons: List[str] = []
            penalties: List[str] = []
            density_score = _bounded(9.4 - abs(visible_target - (19 if boldness == "balanced" else 26)) * 0.16 + min(1.0, compressed_count * 0.045))
            hierarchy_score = _bounded(5.2 + min(2.2, max(0.0, hero_score) * 0.12) + min(1.8, compressed_count * 0.09))
            panel_rhythm_score = _bounded(4.4 + counts["group_count"] * 0.38 + counts["result_groups"] * 0.55 + counts["output_groups"] * 0.35)
            routing_score = _bounded(5.2 + min(2.0, counts["max_out_degree"] * 0.28) + min(1.7, counts["max_in_degree"] * 0.24) - max(0, counts["edge_count"] - node_count * 2) * 0.05)
            hero_area_score = _bounded(5.0 + min(2.4, max(0.0, hero_score) * 0.10) + (1.1 if boldness in {"balanced", "illustrative"} else 0.0))
            node_reduction_score = _bounded(4.5 + min(4.5, compressed_count * 0.24))
            panel_asymmetry_score = _bounded(5.0 + min(2.2, counts["group_count"] * 0.32) + min(1.4, counts["result_groups"] * 0.45))
            edge_suppression_score = _bounded(4.8 + min(4.2, edge_suppression_potential * 0.18))
            content_balance_score, content_balance_metrics, balance_reasons, balance_penalties = dense_scene_content_balance_estimate(groups, family, variant)
            reasons.extend(balance_reasons)
            penalties.extend(balance_penalties)

            if family == "graphical-abstract-core":
                if counts["bundle_nodes"] or counts["method_groups"] >= 2 or counts["max_out_degree"] >= 4:
                    reasons.append("shared object and method fan-out support a graphical abstract core")
                    hero_area_score += 1.2
                    hierarchy_score += 1.0
                    panel_rhythm_score += 0.8
                else:
                    penalties.append("weak focal object for graphical abstract core")
                    hero_area_score -= 1.2
                    hierarchy_score -= 0.8
                if counts["output_nodes"] + counts["report_nodes"] >= 10:
                    reasons.append("result panels can orbit the focal object")
                    panel_asymmetry_score += 0.6
            elif family == "storyboard-panels":
                if counts["edge_count"] >= max(8, counts["node_count"] // 2) and counts["method_nodes"] <= 10:
                    reasons.append("long chain can be compressed into storyboard panels")
                    panel_rhythm_score += 1.8
                    edge_suppression_score += 1.0
                    routing_score += 0.8
                    hierarchy_score += 0.6
                    if counts["output_nodes"] + counts["report_nodes"] >= 10:
                        penalties.append("many result sinks should be led by a result gallery")
                        panel_rhythm_score -= 1.2
                        hierarchy_score -= 0.5
                else:
                    penalties.append("storyboard has limited advantage without a long process chain")
                    panel_rhythm_score -= 0.6
            elif family == "results-gallery":
                if counts["output_nodes"] + counts["report_nodes"] >= 10:
                    reasons.append("many result sinks justify a graphical result gallery")
                    panel_asymmetry_score += 1.7
                    panel_rhythm_score += 1.0
                    edge_suppression_score += 1.2
                    hierarchy_score += 0.9
                    density_score += 0.6
                else:
                    penalties.append("few result sinks reduce result-gallery payoff")
                    panel_asymmetry_score -= 0.8

            if family == "central-hub-orbit":
                hierarchy_score += 1.1
                if counts["method_nodes"] >= 6 or counts["max_out_degree"] >= 4 or counts["bundle_nodes"]:
                    reasons.append("shared/fan-out structure supports a central illustrated object")
                    panel_rhythm_score += 0.5
                else:
                    penalties.append("weak central hub evidence")
                    hierarchy_score -= 0.8
                if counts["report_nodes"] + counts["output_nodes"] >= 16:
                    penalties.append("many result sinks should lead the composition instead of orbiting a hub")
                    hierarchy_score -= 1.0
                    panel_rhythm_score -= 0.8
                if counts["sample_groups"] >= 2:
                    penalties.append("multiple sample rails favor split experimental islands")
                    routing_score -= 0.9
            elif family == "diagonal-assay-cascade":
                if counts["edge_count"] >= max(8, counts["node_count"] // 2):
                    reasons.append("long process chain supports diagonal assay progression")
                    routing_score += 1.2
                    density_score += 0.7
                if counts["method_nodes"] <= 8 and counts["report_nodes"] + counts["output_nodes"] <= 12:
                    reasons.append("moderate method/result load keeps a cascade readable")
                    hierarchy_score += 0.9
                if counts["method_nodes"] >= 14:
                    penalties.append("very large method set weakens a single cascade")
                    routing_score -= 1.0
            elif family == "multi-panel-method-board":
                if counts["method_nodes"] >= 8 or counts["method_groups"] >= 2:
                    reasons.append("method-rich graph benefits from a multi-panel board")
                    panel_rhythm_score += 1.1
                    density_score += 0.4
                if counts["method_nodes"] >= 16 or counts["method_groups"] >= 2:
                    reasons.append("large method inventory needs board-style local panels")
                    panel_rhythm_score += 1.2
                    hierarchy_score += 0.8
                else:
                    penalties.append("limited method evidence for method-board family")
                    panel_rhythm_score -= 0.7
            elif family == "results-led-composition":
                if counts["output_nodes"] + counts["report_nodes"] >= 7:
                    reasons.append("many report/output nodes justify a results-led visual wall")
                    panel_rhythm_score += 1.0
                if counts["output_nodes"] + counts["report_nodes"] >= 16:
                    reasons.append("result sinks dominate the narrative")
                    panel_rhythm_score += 1.4
                    hierarchy_score += 0.7
                    density_score += 0.5
                    if boldness in {"balanced", "illustrative"}:
                        penalties.append("balanced illustration prefers the newer results-gallery scene")
                        panel_rhythm_score -= 0.7
                else:
                    penalties.append("few result sinks reduce results-led payoff")
                    panel_rhythm_score -= 0.7
            elif family == "split-experiment-map":
                if counts["input_nodes"] >= 3 or counts["sample_groups"] >= 1 and counts["method_nodes"] >= 6:
                    reasons.append("multiple inputs or branches support split experimental islands")
                    hierarchy_score += 0.6
                    routing_score += 0.4
                if counts["sample_groups"] >= 2 or counts["input_nodes"] >= 5:
                    reasons.append("multiple input rails need split-map composition")
                    hierarchy_score += 1.3
                    routing_score += 1.1
                    panel_rhythm_score += 0.6
                else:
                    penalties.append("limited branch evidence for split-map composition")
                    routing_score -= 0.7

            if variant in {"nested-hub", "layered-methods", "results-crescent", "two-island-merge", "central-object-panels", "three-panel-story", "result-wall"}:
                panel_rhythm_score += 0.25
            if variant in {"left-rail-orbit", "right-results-wall", "dual-source-map"} and counts["input_nodes"] >= 2:
                reasons.append("input rail can become a visible sample strip")
                density_score += 0.25
            if requested_family and family != requested_family:
                penalties.append("another scene family was explicitly requested")
                hierarchy_score -= 8.0
            if requested_variant and variant != requested_variant and family == requested_family:
                penalties.append("another scene variant was explicitly requested")
                routing_score -= 4.0

            density_score = _bounded(density_score)
            hierarchy_score = _bounded(hierarchy_score)
            panel_rhythm_score = _bounded(panel_rhythm_score)
            routing_score = _bounded(routing_score)
            hero_area_score = _bounded(hero_area_score)
            node_reduction_score = _bounded(node_reduction_score)
            panel_asymmetry_score = _bounded(panel_asymmetry_score)
            edge_suppression_score = _bounded(edge_suppression_score)
            content_balance_score = _bounded(content_balance_score)
            score = (
                density_score * 0.14
                + hierarchy_score * 0.20
                + panel_rhythm_score * 0.20
                + routing_score * 0.10
                + hero_area_score * 0.16
                + node_reduction_score * 0.09
                + panel_asymmetry_score * 0.07
                + edge_suppression_score * 0.04
                + content_balance_score * 0.08
                + _scene_hash(diversity_signature, family, variant) * 0.05
            )
            if not reasons:
                reasons.append("balanced generic graph structure")
            items.append(
                {
                    "family": family,
                    "variant": variant,
                    "intensity": intensity,
                    "boldness": boldness,
                    "score": round(score, 2),
                    "hero_role": "hero-object",
                    "hero_node": _node_id(hero) if hero is not None else "",
                    "hero_label": _text(_attr(hero, "label")) if hero is not None else "",
                    "hero_glyph": dense_scene_hero_glyph(hero),
                    "visible_node_count": visible_target,
                    "compressed_node_count": compressed_count,
                    "density_score": round(density_score, 2),
                    "hierarchy_score": round(hierarchy_score, 2),
                    "panel_rhythm_score": round(panel_rhythm_score, 2),
                    "routing_score": round(routing_score, 2),
                    "hero_area_score": round(hero_area_score, 2),
                    "node_reduction_score": round(node_reduction_score, 2),
                    "panel_asymmetry_score": round(panel_asymmetry_score, 2),
                    "edge_suppression_score": round(edge_suppression_score, 2),
                    "content_balance_score": round(content_balance_score, 2),
                    "content_balance_metrics": content_balance_metrics,
                    "reasons": [*reasons, *hero_reasons],
                    "penalties": penalties,
                    "style_profile": style_profile,
                    "scene_diversity_signature": diversity_signature,
                }
            )

    order = {
        (family, variant): index
        for index, (family, variant) in enumerate((family, variant) for family in SCENE_FAMILIES for variant in SCENE_VARIANTS[family])
    }
    items.sort(key=lambda item: (-float(item["score"]), order.get((str(item["family"]), str(item["variant"])), 999)))
    selected = (str(items[0]["family"]), str(items[0]["variant"])) if items else ("central-hub-orbit", "orbit-panels")
    if requested_family:
        matches = [
            item for item in items
            if str(item.get("family")) == requested_family and (not requested_variant or str(item.get("variant")) == requested_variant)
        ]
        if matches:
            selected = (str(matches[0]["family"]), str(matches[0]["variant"]))

    candidates: List[Dict[str, object]] = []
    for rank, item in enumerate(items, start=1):
        copy = dict(item)
        copy["rank"] = rank
        copy["selected"] = (copy["family"], copy["variant"]) == selected
        candidates.append(copy)
    return candidates


def _node_importance(
    node: object,
    group_role: str,
    hero_id: str,
    outgoing: Dict[str, int],
    incoming: Dict[str, int],
) -> float:
    node_id = _node_id(node)
    kind = _text(_attr(node, "kind")).lower()
    shape = _text(_attr(node, "shape")).lower()
    signal = _node_signal(node)
    score = outgoing.get(node_id, 0) * 1.8 + incoming.get(node_id, 0) * 1.3
    if node_id == hero_id:
        score += 30.0
    if kind == "bundle" or shape == "stack":
        score += 8.0
    if kind == "decision" or shape == "diamond":
        score += 7.0
    if kind == "input":
        score += 5.0
    if kind in {"output", "terminal"} or group_role == "output-terminal":
        score += 5.5
    if shape == "worker" or group_role == "method-cluster":
        score += 3.1
    if group_role in {"result-panel", "validation-panel"}:
        score += 2.6
    if any(term in signal for term in ["merge", "integrat", "consensus", "final", "shared", "matrix", "object"]):
        score += 3.5
    return score


def dense_scene_visibility(
    groups: Sequence[object],
    edges: Sequence[object],
    selected_candidate: Dict[str, object],
) -> Tuple[Set[str], Set[str], List[Dict[str, object]], Dict[str, str], Dict[str, str]]:
    outgoing, incoming = _degree_maps(edges)
    group_roles = {_group_id(group): dense_scene_group_role(group) for group in groups}
    hero_id = _text(selected_candidate.get("hero_node"))
    boldness = _text(selected_candidate.get("boldness"), "balanced").lower()
    nodes = _all_nodes(groups)
    node_count = len(nodes)
    target = int(selected_candidate.get("visible_node_count") or node_count)
    if boldness == "logic":
        target = node_count if node_count <= 24 else max(20, min(34, target))
    elif boldness == "illustrative":
        target = node_count if node_count <= 12 else max(8, min(16, target))
    else:
        target = node_count if node_count <= 18 else max(16, min(24, target))

    visible: Set[str] = set()
    protected: Set[str] = set()
    node_roles: Dict[str, str] = {}
    scored: List[Tuple[float, int, str, object]] = []
    index_by_node = {_node_id(node): index for index, node in enumerate(nodes)}

    for group in groups:
        role = group_roles.get(_group_id(group), "prep-zone")
        group_nodes = _nodes_of(group)
        for index, node in enumerate(group_nodes):
            node_id = _node_id(node)
            node_roles[node_id] = _node_visual_role(node, role, outgoing, incoming)
            score = _node_importance(node, role, hero_id, outgoing, incoming)
            scored.append((score, index_by_node.get(node_id, index), node_id, node))
        if group_nodes:
            first_id = _node_id(group_nodes[0])
            visible.add(first_id)
            protected.add(first_id)
        if role in {"sample-rail", "output-terminal"} and len(group_nodes) > 1:
            visible.add(_node_id(group_nodes[1]))

    for node in nodes:
        node_id = _node_id(node)
        kind = _text(_attr(node, "kind")).lower()
        shape = _text(_attr(node, "shape")).lower()
        if (
            node_id == hero_id
            or kind == "bundle"
            or shape == "stack"
            or kind == "decision"
            or shape == "diamond"
            or outgoing.get(node_id, 0) >= 4
            or incoming.get(node_id, 0) >= 4
        ):
            visible.add(node_id)
            if node_id == hero_id or kind == "bundle" or shape == "stack" or kind == "decision" or shape == "diamond":
                protected.add(node_id)

    scored.sort(key=lambda item: (-item[0], item[1], item[2]))
    for _score, _index, node_id, _node in scored:
        if len(visible) >= target:
            break
        visible.add(node_id)
    if len(visible) > target:
        keep_scores = {node_id: score for score, _index, node_id, _node in scored}
        removable = sorted(
            [node_id for node_id in visible if node_id not in protected],
            key=lambda node_id: (keep_scores.get(node_id, 0.0), node_id),
        )
        while len(visible) > target and removable:
            visible.remove(removable.pop(0))

    all_ids = {_node_id(node) for node in nodes}
    compressed = all_ids - visible
    compression_map: List[Dict[str, object]] = []
    for group in groups:
        gid = _group_id(group)
        group_nodes = _nodes_of(group)
        visible_ids = [_node_id(node) for node in group_nodes if _node_id(node) in visible]
        compressed_nodes = [node for node in group_nodes if _node_id(node) in compressed]
        if not compressed_nodes:
            continue
        compression_map.append(
            {
                "group": gid,
                "label": _text(_attr(group, "label"), gid),
                "role": group_roles.get(gid, "prep-zone"),
                "mode": "cluster-inset" if len(compressed_nodes) >= 3 else "mini-list",
                "visible_ids": visible_ids,
                "compressed_ids": [_node_id(node) for node in compressed_nodes],
                "compressed_labels": [_text(_attr(node, "label"), _node_id(node)) for node in compressed_nodes[:6]],
                "compressed_count": len(compressed_nodes),
            }
        )
    return visible, compressed, compression_map, group_roles, node_roles


def dense_scene_storyboard(
    groups: Sequence[object],
    scene_plan: Dict[str, object],
    group_roles: Dict[str, str],
    compression_map: Sequence[Dict[str, object]],
) -> List[Dict[str, object]]:
    compressed_by_group = {str(item.get("group")): item for item in compression_map}
    storyboard: List[Dict[str, object]] = []
    for group in groups:
        gid = _group_id(group)
        nodes = _nodes_of(group)
        role = group_roles.get(gid, "prep-zone")
        compressed = compressed_by_group.get(gid, {})
        storyboard.append(
            {
                "group": gid,
                "label": _text(_attr(group, "label"), gid),
                "role": role,
                "panel": {
                    "sample-rail": "source panel",
                    "prep-zone": "preparation panel",
                    "method-cluster": "method panel",
                    "validation-panel": "synthesis panel",
                    "result-panel": "result panel",
                    "output-terminal": "terminal panel",
                }.get(role, "story panel"),
                "visible_ids": [_node_id(node) for node in nodes if _node_id(node) in set(scene_plan.get("visible_node_ids", []))],
                "compressed_count": int(compressed.get("compressed_count") or 0),
            }
        )
    return storyboard


def _edge_label(edge: object) -> str:
    return _text(_attr(edge, "label") or _attr(edge, "carries"))


def _edge_record(edge: object, reason: str) -> Dict[str, object]:
    return {
        "from": _edge_src(edge),
        "to": _edge_dst(edge),
        "role": _edge_role(edge),
        "label": _edge_label(edge),
        "reason": reason,
    }


def dense_scene_select_edges(edges: Sequence[object], scene_plan: Dict[str, object]) -> Tuple[List[object], List[Dict[str, object]]]:
    visible_ids = set(str(item) for item in scene_plan.get("visible_node_ids", []))
    node_roles = scene_plan.get("node_roles", {})
    node_roles = node_roles if isinstance(node_roles, dict) else {}
    boldness = str(scene_plan.get("boldness") or "balanced")
    if boldness == "logic":
        kept = [edge for edge in edges if _edge_src(edge) in visible_ids and _edge_dst(edge) in visible_ids]
        suppressed = [_edge_record(edge, "compressed endpoint") for edge in edges if _edge_src(edge) not in visible_ids or _edge_dst(edge) not in visible_ids]
        return kept, suppressed

    kept: List[object] = []
    suppressed: List[Dict[str, object]] = []
    incoming_kept: Dict[str, int] = {}
    outgoing_kept: Dict[str, int] = {}
    candidate_suppressed: List[object] = []

    def keep(edge: object) -> None:
        kept.append(edge)
        incoming_kept[_edge_dst(edge)] = incoming_kept.get(_edge_dst(edge), 0) + 1
        outgoing_kept[_edge_src(edge)] = outgoing_kept.get(_edge_src(edge), 0) + 1

    for edge in edges:
        src = _edge_src(edge)
        dst = _edge_dst(edge)
        role = _edge_role(edge)
        if src not in visible_ids or dst not in visible_ids:
            suppressed.append(_edge_record(edge, "compressed endpoint"))
            continue
        dst_role = str(node_roles.get(dst, ""))
        if role == "main":
            if outgoing_kept.get(src, 0) <= 2:
                keep(edge)
            else:
                suppressed.append(_edge_record(edge, "main relation summarized by storyboard connector"))
        elif role == "merge":
            if incoming_kept.get(dst, 0) < 2:
                keep(edge)
            else:
                suppressed.append(_edge_record(edge, "merge relation bundled into synthesis connector"))
        elif role == "report":
            if dst_role == "output-terminal" and incoming_kept.get(dst, 0) == 0 and len([item for item in kept if _edge_role(item) == "report"]) < 4:
                keep(edge)
            else:
                candidate_suppressed.append(edge)
        elif role == "fanout":
            if len([item for item in kept if _edge_role(item) == "fanout"]) < 2:
                keep(edge)
            else:
                candidate_suppressed.append(edge)
        else:
            candidate_suppressed.append(edge)

    for edge in candidate_suppressed:
        suppressed.append(_edge_record(edge, f"{_edge_role(edge)} relation rendered as soft connector or inset"))

    return kept, suppressed


def dense_scene_plan(
    groups: Sequence[object],
    edges: Sequence[object],
    raw: Dict[str, Any],
    style_profile: str,
    intensity: str,
) -> Dict[str, object]:
    candidates = dense_scene_candidates(groups, edges, raw, intensity, style_profile)
    selected = next((item for item in candidates if item.get("selected")), candidates[0])
    visible, compressed, compression_map, group_roles, node_roles = dense_scene_visibility(groups, edges, selected)
    plan = {
        "family": str(selected.get("family") or "central-hub-orbit"),
        "variant": str(selected.get("variant") or "orbit-panels"),
        "intensity": intensity,
        "style_profile": style_profile,
        "boldness": str(selected.get("boldness") or dense_scene_boldness(raw)),
        "hero_role": "hero-object",
        "hero_node_id": str(selected.get("hero_node") or ""),
        "hero_label": str(selected.get("hero_label") or ""),
        "hero_glyph": str(selected.get("hero_glyph") or "assay-board-hero"),
        "visible_node_ids": sorted(visible),
        "compressed_node_ids": sorted(compressed),
        "visible_node_count": len(visible),
        "compressed_node_count": len(compressed),
        "visual_compression_map": compression_map,
        "group_roles": group_roles,
        "node_roles": node_roles,
        "scene_candidates": candidates,
        "scene_diversity_signature": str(selected.get("scene_diversity_signature") or dense_scene_diversity_signature(groups, edges, raw)),
    }
    plan["visual_storyboard"] = dense_scene_storyboard(groups, plan, group_roles, compression_map)
    return plan


def apply_dense_scene_visibility(groups: Sequence[object], scene_plan: Dict[str, object]) -> None:
    visible_ids = set(str(item) for item in scene_plan.get("visible_node_ids", []))
    compressed_ids = set(str(item) for item in scene_plan.get("compressed_node_ids", []))
    compression_by_group = {
        str(item.get("group")): item
        for item in scene_plan.get("visual_compression_map", [])
        if isinstance(item, dict)
    }
    for group in groups:
        original_nodes = _nodes_of(group)
        visible_nodes = [node for node in original_nodes if _node_id(node) in visible_ids]
        if not visible_nodes and original_nodes:
            visible_nodes = [original_nodes[0]]
            visible_ids.add(_node_id(original_nodes[0]))
        _set_attr(group, "nodes", visible_nodes)
        _set_attr(group, "ellipsis", bool(compression_by_group.get(_group_id(group)) or any(_node_id(node) in compressed_ids for node in original_nodes)))
        _set_attr(group, "scene_compressed", compression_by_group.get(_group_id(group), {}))


def dense_scene_visible_edges(edges: Sequence[object], scene_plan: Dict[str, object]) -> List[object]:
    kept, suppressed = dense_scene_select_edges(edges, scene_plan)
    scene_plan["suppressed_edges"] = suppressed
    return kept
