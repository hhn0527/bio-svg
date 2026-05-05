from __future__ import annotations

import hashlib
from typing import Dict, Iterable, List, Optional, Sequence

from .dense_layout import DENSE_LAYOUT_FAMILIES, dense_layout_counts, dense_layout_signature


DENSE_STYLE_PROFILES = {"bioinformatics-dag", "colorful-bio-figure", "paper-linework", "scientific-illustration"}
DENSE_LAYOUT_BACKENDS = {"internal", "dot"}


DENSE_FAMILY_VARIANTS: Dict[str, List[str]] = {
    "threaded-report": ["compact-rail", "report-spine", "offset-output"],
    "split-core": ["paired-blocks", "asymmetric-core", "merge-gate"],
    "swimlane-return": ["long-return", "two-tier-export", "compact-return"],
    "hub-and-workers": ["radial-workers", "left-right-workers", "nested-hub"],
    "stacked-protocol": ["narrow-spine", "side-report-stack", "zigzag-stack"],
}


DENSE_VARIANT_OPTIONS: Dict[str, Dict[str, Dict[str, object]]] = {
    "threaded-report": {
        "compact-rail": {
            "gap_x": 14,
            "gap_y": 22,
            "process_columns": 2,
            "method_columns": 3,
            "output_columns": 6,
            "frame_pad": 7,
            "frame_rx": 10,
        },
        "report-spine": {
            "gap_x": 16,
            "gap_y": 24,
            "process_columns": 2,
            "method_columns": 3,
            "output_columns": 4,
            "sidebar_nudge_y": -4,
            "frame_pad": 9,
            "frame_rx": 12,
        },
        "offset-output": {
            "gap_x": 15,
            "gap_y": 22,
            "process_columns": 3,
            "method_columns": 4,
            "output_columns": 3,
            "output_mode": "side-tail",
            "frame_pad": 8,
            "frame_rx": 8,
        },
    },
    "split-core": {
        "paired-blocks": {
            "gap_x": 17,
            "gap_y": 23,
            "process_columns": 2,
            "method_columns": 3,
            "output_columns": 5,
            "frame_pad": 8,
            "frame_rx": 8,
        },
        "asymmetric-core": {
            "gap_x": 15,
            "gap_y": 22,
            "process_columns": 2,
            "method_columns": 2,
            "output_columns": 4,
            "method_stagger": 10,
            "frame_pad": 7,
            "frame_rx": 6,
        },
        "merge-gate": {
            "gap_x": 16,
            "gap_y": 21,
            "process_columns": 3,
            "method_columns": 4,
            "output_columns": 5,
            "frame_pad": 9,
            "frame_rx": 6,
        },
    },
    "swimlane-return": {
        "long-return": {
            "gap_x": 14,
            "gap_y": 24,
            "process_columns": 2,
            "method_columns": 4,
            "output_columns": 7,
            "return_lane": True,
            "frame_pad": 8,
            "frame_rx": 7,
        },
        "two-tier-export": {
            "gap_x": 15,
            "gap_y": 22,
            "process_columns": 3,
            "method_columns": 3,
            "output_columns": 4,
            "return_lane": True,
            "frame_pad": 8,
            "frame_rx": 7,
        },
        "compact-return": {
            "gap_x": 13,
            "gap_y": 20,
            "process_columns": 2,
            "method_columns": 3,
            "output_columns": 5,
            "return_lane": True,
            "frame_pad": 6,
            "frame_rx": 6,
        },
    },
    "hub-and-workers": {
        "radial-workers": {
            "gap_x": 22,
            "gap_y": 22,
            "process_columns": 1,
            "method_columns": 2,
            "output_columns": 4,
            "hub_gap": 26,
            "frame_pad": 8,
            "frame_rx": 12,
        },
        "left-right-workers": {
            "gap_x": 20,
            "gap_y": 23,
            "process_columns": 2,
            "method_columns": 2,
            "output_columns": 4,
            "hub_gap": 22,
            "frame_pad": 8,
            "frame_rx": 10,
        },
        "nested-hub": {
            "gap_x": 18,
            "gap_y": 21,
            "process_columns": 1,
            "method_columns": 3,
            "output_columns": 5,
            "hub_gap": 18,
            "frame_pad": 7,
            "frame_rx": 9,
        },
    },
    "stacked-protocol": {
        "narrow-spine": {
            "gap_x": 19,
            "gap_y": 17,
            "process_columns": 1,
            "method_columns": 2,
            "output_columns": 2,
            "frame_pad": 6,
            "frame_rx": 6,
        },
        "side-report-stack": {
            "gap_x": 20,
            "gap_y": 18,
            "process_columns": 1,
            "method_columns": 2,
            "output_columns": 3,
            "sidebar_nudge_y": 8,
            "frame_pad": 7,
            "frame_rx": 7,
        },
        "zigzag-stack": {
            "gap_x": 20,
            "gap_y": 17,
            "process_columns": 2,
            "method_columns": 2,
            "output_columns": 2,
            "zigzag": True,
            "frame_pad": 6,
            "frame_rx": 5,
        },
    },
}


def normalize_dense_style_profile(value: object) -> str:
    profile = str(value or "").strip().lower()
    return profile if profile in DENSE_STYLE_PROFILES else "bioinformatics-dag"


def normalize_dense_layout_backend(value: object) -> str:
    backend = str(value or "").strip().lower()
    return backend if backend in DENSE_LAYOUT_BACKENDS else "internal"


def dense_variant_options(family: str, variant: str) -> Dict[str, object]:
    family_options = DENSE_VARIANT_OPTIONS.get(family, {})
    if variant in family_options:
        return dict(family_options[variant])
    first = DENSE_FAMILY_VARIANTS.get(family, ["compact-rail"])[0]
    return dict(family_options.get(first, {}))


def dense_aesthetic_signature(counts: Dict[str, int], family: str, variant: str) -> str:
    base = dense_layout_signature(counts)
    return f"{base}|family:{family}|variant:{variant}"


def dense_aesthetic_tiebreak(counts: Dict[str, int], family: str, variant: str) -> float:
    digest = hashlib.sha1(dense_aesthetic_signature(counts, family, variant).encode("utf-8")).hexdigest()
    return (int(digest[:8], 16) % 1000) / 1000.0


def _layout_score_map(layout_candidates: Optional[Sequence[Dict[str, object]]]) -> Dict[str, float]:
    scores: Dict[str, float] = {}
    for item in layout_candidates or []:
        family = str(item.get("family") or "").strip()
        if not family:
            continue
        try:
            scores[family] = float(item.get("score") or 0.0)
        except Exception:
            scores[family] = 0.0
    return scores


def _motif_count(counts: Dict[str, int]) -> int:
    keys = [
        "input_groups",
        "method_groups",
        "report_groups",
        "output_groups",
        "decision_nodes",
        "bundle_nodes",
        "fanout_edges",
        "merge_edges",
        "report_edges",
        "optional_edges",
        "ellipsis_groups",
    ]
    return sum(1 for key in keys if counts.get(key, 0) > 0)


def _bounded(value: float, low: float = 0.0, high: float = 10.0) -> float:
    return max(low, min(high, value))


def _score_variant(family: str, variant: str, counts: Dict[str, int], layout_score: float) -> Dict[str, object]:
    reasons: List[str] = []
    penalties: List[str] = []
    nodes = counts["node_count"]
    methods = counts["method_groups"]
    method_nodes = counts["method_nodes"]
    outputs = counts["output_nodes"]
    reports = counts["report_nodes"] + counts["report_groups"]
    decisions = counts["decision_nodes"]
    fanout = counts["fanout_edges"] + counts["max_out_degree"]
    merge = counts["merge_edges"] + counts["max_in_degree"]
    motifs = _motif_count(counts)

    density_score = _bounded(10.0 - abs(nodes - 36) * 0.22)
    routing_score = _bounded(4.5 + min(3.0, fanout * 0.22) + min(2.5, merge * 0.2) - max(0, counts["edge_count"] - nodes * 2) * 0.08)
    alignment_score = _bounded(5.0 + counts["group_count"] * 0.35 + methods * 0.45 - max(0, methods - 4) * 0.35)
    motif_score = _bounded(2.8 + motifs * 0.75)

    if variant in {"report-spine", "side-report-stack", "two-tier-export"}:
        if reports:
            motif_score += 0.7
            reasons.append("report/statistic nodes support a dedicated side stack")
        else:
            penalties.append("report-oriented variant has little report content")
            alignment_score -= 0.9
    if variant in {"offset-output", "long-return", "two-tier-export", "compact-return"}:
        if outputs >= 4:
            density_score += 0.6
            reasons.append("multiple outputs can form a compact return/export lane")
        else:
            penalties.append("few outputs reduce the value of a return/export lane")
            alignment_score -= 0.8
    if variant in {"paired-blocks", "asymmetric-core", "merge-gate"}:
        if methods >= 2 or method_nodes >= 8:
            reasons.append("method families benefit from local blocks instead of one row")
            alignment_score += 0.8
        else:
            penalties.append("method-block variant has limited method-family evidence")
            alignment_score -= 1.0
    if variant in {"radial-workers", "left-right-workers", "nested-hub"}:
        if fanout >= 6 or merge >= 6 or counts["bundle_nodes"]:
            reasons.append("fan-out/merge and shared objects can read as hub-and-worker structure")
            routing_score += 0.8
        else:
            penalties.append("hub variant lacks a strong shared object or high-degree fan-out")
            routing_score -= 1.2
    if variant in {"narrow-spine", "zigzag-stack"}:
        if nodes <= 28:
            reasons.append("moderate node count can stay readable as a narrow protocol")
            density_score += 0.4
        else:
            penalties.append("large dense specs become too tall as a narrow protocol")
            density_score -= 1.0
    if variant == "merge-gate" and merge >= 5:
        reasons.append("many converging edges justify a merge-gate visual")
        routing_score += 0.9
    if variant == "zigzag-stack" and decisions:
        reasons.append("decision nodes support a zig-zag protocol rhythm")
        motif_score += 0.7

    density_score = _bounded(density_score)
    routing_score = _bounded(routing_score)
    alignment_score = _bounded(alignment_score)
    motif_score = _bounded(motif_score)
    score = layout_score * 1.35 + density_score * 0.24 + routing_score * 0.24 + alignment_score * 0.2 + motif_score * 0.18
    score += dense_aesthetic_tiebreak(counts, family, variant) * 0.05
    if not reasons:
        reasons.append("balanced dense-flowchart structure with no special override")

    return {
        "family": family,
        "variant": variant,
        "score": round(score, 2),
        "density_score": round(density_score, 2),
        "routing_score": round(routing_score, 2),
        "alignment_score": round(alignment_score, 2),
        "motif_score": round(motif_score, 2),
        "reasons": reasons,
        "penalties": penalties,
    }


def dense_aesthetic_candidates(
    groups: Sequence[object],
    edges: Sequence[object],
    layout_candidates: Optional[Sequence[Dict[str, object]]] = None,
    requested_family: str = "",
    requested_variant: str = "",
) -> List[Dict[str, object]]:
    counts = dense_layout_counts(groups, edges)
    layout_scores = _layout_score_map(layout_candidates)
    requested_family = requested_family.strip().lower()
    requested_variant = requested_variant.strip().lower()
    items: List[Dict[str, object]] = []
    families: Iterable[str] = DENSE_LAYOUT_FAMILIES
    for family in families:
        for variant in DENSE_FAMILY_VARIANTS.get(family, []):
            item = _score_variant(family, variant, counts, layout_scores.get(family, 0.0))
            if requested_family and family != requested_family:
                item["score"] = round(float(item["score"]) - 50.0, 2)
                item.setdefault("penalties", []).append("another family was explicitly requested")
            items.append(item)
    order = {
        (family, variant): index
        for index, (family, variant) in enumerate(
            (family, variant)
            for family in DENSE_LAYOUT_FAMILIES
            for variant in DENSE_FAMILY_VARIANTS.get(family, [])
        )
    }
    items.sort(key=lambda item: (-float(item["score"]), order.get((str(item["family"]), str(item["variant"])), 999)))

    selected_key = (str(items[0]["family"]), str(items[0]["variant"])) if items else ("threaded-report", "compact-rail")
    if requested_variant:
        requested_matches = [
            item
            for item in items
            if str(item.get("variant")) == requested_variant
            and (not requested_family or str(item.get("family")) == requested_family)
        ]
        if requested_matches:
            selected_key = (str(requested_matches[0]["family"]), str(requested_matches[0]["variant"]))

    candidates: List[Dict[str, object]] = []
    for rank, item in enumerate(items, start=1):
        copy = dict(item)
        copy["rank"] = rank
        copy["selected"] = (copy["family"], copy["variant"]) == selected_key
        candidates.append(copy)
    return candidates


def choose_dense_aesthetic_candidate(
    groups: Sequence[object],
    edges: Sequence[object],
    layout_candidates: Optional[Sequence[Dict[str, object]]] = None,
    requested_family: str = "",
    requested_variant: str = "",
) -> Dict[str, object]:
    candidates = dense_aesthetic_candidates(groups, edges, layout_candidates, requested_family, requested_variant)
    for item in candidates:
        if item.get("selected"):
            return item
    return {"family": "threaded-report", "variant": "compact-rail", "score": 0.0, "rank": 1, "selected": True}
