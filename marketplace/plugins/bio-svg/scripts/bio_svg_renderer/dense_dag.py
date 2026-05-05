from __future__ import annotations

import hashlib
from statistics import median
from typing import Dict, Iterable, List, Sequence, Tuple


DENSE_DAG_VARIANTS = ["ranked-lanes", "compact-sinks", "narrow-protocol"]


def _text(item: object, attr: str, fallback: str = "") -> str:
    if isinstance(item, dict):
        return str(item.get(attr) or fallback).strip()
    return str(getattr(item, attr, fallback) or fallback).strip()


def _nodes(group: object) -> Sequence[object]:
    return group.get("nodes", []) if isinstance(group, dict) else getattr(group, "nodes", [])


def iter_nodes(groups: Sequence[object]) -> Iterable[object]:
    for group in groups:
        for node in _nodes(group) or []:
            yield node


def node_id(node: object) -> str:
    return _text(node, "id")


def edge_src(edge: object) -> str:
    return _text(edge, "src") or _text(edge, "from")


def edge_dst(edge: object) -> str:
    return _text(edge, "dst") or _text(edge, "to")


def edge_role(edge: object) -> str:
    return _text(edge, "role").lower()


def node_rank_hint(node: object, group_layout: str) -> int:
    kind = _text(node, "kind").lower()
    shape = _text(node, "shape").lower()
    if kind == "input" or group_layout == "paired-inputs":
        return 0
    if group_layout == "process-region":
        return 1 if kind != "bundle" and shape != "stack" else 2
    if kind == "bundle" or shape == "stack":
        return 2
    if group_layout == "method-grid" or shape == "worker":
        return 3
    if kind == "decision" or shape == "diamond":
        return 4
    if group_layout == "report-sidebar":
        return 5
    if group_layout == "output-stream" or kind == "output":
        return 6
    return 3


def group_lane_order(groups: Sequence[object]) -> Dict[str, int]:
    layout_bias = {
        "paired-inputs": 0,
        "process-region": 10,
        "method-grid": 20,
        "report-sidebar": 70,
        "output-stream": 80,
    }
    ordered = sorted(
        groups,
        key=lambda group: (
            layout_bias.get(_text(group, "layout"), 40),
            _text(group, "id"),
        ),
    )
    return {_text(group, "id"): index for index, group in enumerate(ordered)}


def dense_dag_assignments(groups: Sequence[object], edges: Sequence[object]) -> Dict[str, Dict[str, float]]:
    group_layout: Dict[str, str] = {}
    group_order = group_lane_order(groups)
    nodes_by_id: Dict[str, object] = {}
    ranks: Dict[str, int] = {}
    lanes: Dict[str, float] = {}
    for group in groups:
        gid = _text(group, "id")
        layout = _text(group, "layout")
        group_layout[gid] = layout
        base_lane = float(group_order.get(gid, 0))
        for index, node in enumerate(_nodes(group) or []):
            nid = node_id(node)
            nodes_by_id[nid] = node
            ranks[nid] = node_rank_hint(node, layout)
            lanes[nid] = base_lane + index * 0.02

    forward_edges = [
        edge for edge in edges
        if edge_src(edge) in nodes_by_id
        and edge_dst(edge) in nodes_by_id
        and edge_role(edge) not in {"feedback", "example"}
    ]
    for _pass in range(max(2, len(nodes_by_id))):
        changed = False
        for edge in forward_edges:
            src = edge_src(edge)
            dst = edge_dst(edge)
            role = edge_role(edge)
            step = 0 if role == "optional" else 1
            target_rank = ranks[src] + step
            if role in {"report"}:
                target_rank = max(target_rank, 5)
            if role in {"merge"}:
                target_rank = max(target_rank, 4)
            if target_rank > ranks[dst]:
                ranks[dst] = target_rank
                changed = True
        if not changed:
            break

    # Keep very long chains readable but not poster-wide: preserve order while
    # compressing ranks into a bounded set of visual columns.
    unique_ranks = sorted(set(ranks.values()))
    max_visual_ranks = 10 if len(nodes_by_id) >= 32 else 8
    if len(unique_ranks) > max_visual_ranks:
        rank_to_index = {rank: index for index, rank in enumerate(unique_ranks)}
        last = max(1, len(unique_ranks) - 1)
        ranks = {
            nid: int(round(rank_to_index[rank] * (max_visual_ranks - 1) / last))
            for nid, rank in ranks.items()
        }
        for edge in forward_edges:
            src = edge_src(edge)
            dst = edge_dst(edge)
            if ranks[dst] <= ranks[src] and edge_role(edge) not in {"optional", "report"}:
                ranks[dst] = min(max_visual_ranks - 1, ranks[src] + 1)

    sink_nodes: List[str] = []
    output_nodes: List[str] = []
    for group in groups:
        layout = _text(group, "layout")
        for node in _nodes(group) or []:
            nid = node_id(node)
            kind = _text(node, "kind").lower()
            if layout == "output-stream" or kind == "output":
                output_nodes.append(nid)
            elif layout == "report-sidebar" or kind == "report":
                sink_nodes.append(nid)
    non_sink_ranks = [
        rank for nid, rank in ranks.items()
        if nid not in set(sink_nodes) and nid not in set(output_nodes)
    ]
    if sink_nodes or output_nodes:
        base_sink_rank = max(non_sink_ranks, default=3) + 1
        for nid in sink_nodes:
            ranks[nid] = base_sink_rank
        for nid in output_nodes:
            ranks[nid] = base_sink_rank + (1 if output_nodes else 0)

    incoming: Dict[str, List[str]] = {}
    outgoing: Dict[str, List[str]] = {}
    for edge in forward_edges:
        incoming.setdefault(edge_dst(edge), []).append(edge_src(edge))
        outgoing.setdefault(edge_src(edge), []).append(edge_dst(edge))

    for _pass in range(4):
        for rank in sorted(set(ranks.values())):
            rank_nodes = [nid for nid, value in ranks.items() if value == rank]
            for nid in rank_nodes:
                neighbors = incoming.get(nid, []) + outgoing.get(nid, [])
                neighbor_lanes = [lanes[item] for item in neighbors if item in lanes and item != nid]
                if neighbor_lanes:
                    lanes[nid] = (lanes[nid] * 0.35) + (float(median(neighbor_lanes)) * 0.65)

    return {
        nid: {"rank": float(ranks[nid]), "lane": lanes[nid]}
        for nid in nodes_by_id
    }


def dense_dag_counts(groups: Sequence[object], edges: Sequence[object]) -> Dict[str, int]:
    node_total = sum(1 for _node in iter_nodes(groups))
    group_total = len(groups)
    report_nodes = sum(
        1 for node in iter_nodes(groups)
        if _text(node, "kind").lower() in {"report", "output"} or _text(node, "group").lower().find("report") >= 0
    )
    output_nodes = sum(1 for node in iter_nodes(groups) if _text(node, "kind").lower() == "output")
    method_nodes = sum(1 for node in iter_nodes(groups) if _text(node, "shape").lower() == "worker")
    main_edges = sum(1 for edge in edges if edge_role(edge) in {"main", "fanout", "merge", "report", ""})
    fanout_edges = sum(1 for edge in edges if edge_role(edge) in {"fanout", "optional"})
    merge_edges = sum(1 for edge in edges if edge_role(edge) == "merge")
    return {
        "node_total": node_total,
        "group_total": group_total,
        "report_nodes": report_nodes,
        "output_nodes": output_nodes,
        "method_nodes": method_nodes,
        "main_edges": main_edges,
        "fanout_edges": fanout_edges,
        "merge_edges": merge_edges,
    }


def _bounded(value: float) -> float:
    return max(0.0, min(10.0, value))


def _tie(counts: Dict[str, int], variant: str) -> float:
    signature = "|".join(f"{key}:{counts[key]}" for key in sorted(counts))
    digest = hashlib.sha1(f"{signature}|{variant}".encode("utf-8")).hexdigest()
    return (int(digest[:6], 16) % 1000) / 1000.0


def dense_dag_candidates(groups: Sequence[object], edges: Sequence[object], requested_variant: str = "") -> List[Dict[str, object]]:
    counts = dense_dag_counts(groups, edges)
    requested = requested_variant.strip().lower()
    candidates: List[Dict[str, object]] = []
    for variant in DENSE_DAG_VARIANTS:
        reasons: List[str] = []
        penalties: List[str] = []
        crossing_score = _bounded(8.2 - max(0, counts["main_edges"] - counts["node_total"] * 1.6) * 0.16 + min(1.0, counts["merge_edges"] * 0.12))
        rank_alignment_score = _bounded(7.0 + min(2.0, counts["group_total"] * 0.28))
        edge_bundle_score = _bounded(5.8 + min(3.2, (counts["fanout_edges"] + counts["merge_edges"]) * 0.22))
        label_density_score = _bounded(9.0 - abs(counts["node_total"] - 34) * 0.12)
        sink_balance_score = _bounded(7.0 + min(2.4, (counts["report_nodes"] + counts["output_nodes"]) * 0.16))

        if variant == "compact-sinks":
            if counts["output_nodes"] + counts["report_nodes"] >= 7:
                sink_balance_score += 0.8
                reasons.append("many report/output sinks benefit from compact terminal columns")
            else:
                penalties.append("few sinks reduce the value of a sink-balanced DAG")
                sink_balance_score -= 0.8
        elif variant == "narrow-protocol":
            if counts["node_total"] <= 18:
                rank_alignment_score += 1.1
                label_density_score += 0.6
                reasons.append("short protocol can use a narrow top-to-bottom DAG")
            else:
                penalties.append("large graphs become too tall as a narrow protocol")
                label_density_score -= 1.3
        else:
            reasons.append("balanced rank/lane DAG for general bioinformatics methods")

        crossing_score = _bounded(crossing_score)
        rank_alignment_score = _bounded(rank_alignment_score)
        edge_bundle_score = _bounded(edge_bundle_score)
        label_density_score = _bounded(label_density_score)
        sink_balance_score = _bounded(sink_balance_score)
        score = (
            crossing_score * 0.24
            + rank_alignment_score * 0.23
            + edge_bundle_score * 0.2
            + label_density_score * 0.17
            + sink_balance_score * 0.16
            + _tie(counts, variant) * 0.04
        )
        candidates.append(
            {
                "family": "bioinformatics-dag",
                "variant": variant,
                "score": round(score, 2),
                "crossing_score": round(crossing_score, 2),
                "rank_alignment_score": round(rank_alignment_score, 2),
                "edge_bundle_score": round(edge_bundle_score, 2),
                "label_density_score": round(label_density_score, 2),
                "sink_balance_score": round(sink_balance_score, 2),
                "reasons": reasons,
                "penalties": penalties,
            }
        )

    candidates.sort(key=lambda item: -float(item["score"]))
    selected_variant = requested if requested in DENSE_DAG_VARIANTS else str(candidates[0]["variant"])
    for rank, item in enumerate(candidates, start=1):
        item["rank"] = rank
        item["selected"] = item["variant"] == selected_variant
    return candidates
