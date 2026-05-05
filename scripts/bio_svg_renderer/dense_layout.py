from __future__ import annotations

import hashlib
from typing import Any, Dict, Iterable, List, Sequence


DENSE_LAYOUT_FAMILIES = [
    "threaded-report",
    "split-core",
    "swimlane-return",
    "hub-and-workers",
    "stacked-protocol",
]


def _item_text(item: object, attr: str, fallback: str = "") -> str:
    if isinstance(item, dict):
        return str(item.get(attr) or fallback).strip()
    return str(getattr(item, attr, fallback) or fallback).strip()


def _item_bool(item: object, attr: str) -> bool:
    if isinstance(item, dict):
        return bool(item.get(attr))
    return bool(getattr(item, attr, False))


def _iter_nodes(groups: Sequence[object]) -> Iterable[object]:
    for group in groups:
        nodes = group.get("nodes", []) if isinstance(group, dict) else getattr(group, "nodes", [])
        for node in nodes or []:
            yield node


def _group_node_count(group: object) -> int:
    nodes = group.get("nodes", []) if isinstance(group, dict) else getattr(group, "nodes", [])
    return len(nodes or [])


def dense_layout_counts(groups: Sequence[object], edges: Sequence[object]) -> Dict[str, int]:
    node_count = sum(1 for _node in _iter_nodes(groups))
    group_count = len(groups)
    input_groups = sum(1 for group in groups if _item_text(group, "layout") == "paired-inputs")
    method_groups = sum(1 for group in groups if _item_text(group, "layout") == "method-grid")
    process_groups = sum(1 for group in groups if _item_text(group, "layout") == "process-region")
    report_groups = sum(1 for group in groups if _item_text(group, "layout") == "report-sidebar")
    output_groups = sum(1 for group in groups if _item_text(group, "layout") == "output-stream")
    method_nodes = sum(_group_node_count(group) for group in groups if _item_text(group, "layout") == "method-grid")
    report_nodes = sum(_group_node_count(group) for group in groups if _item_text(group, "layout") == "report-sidebar")
    output_nodes = sum(_group_node_count(group) for group in groups if _item_text(group, "layout") == "output-stream")
    decision_nodes = sum(
        1
        for node in _iter_nodes(groups)
        if _item_text(node, "kind").lower() == "decision" or _item_text(node, "shape").lower() == "diamond"
    )
    bundle_nodes = sum(
        1
        for node in _iter_nodes(groups)
        if _item_text(node, "kind").lower() == "bundle" or _item_text(node, "shape").lower() == "stack"
    )
    ellipsis_groups = sum(1 for group in groups if _item_bool(group, "ellipsis"))
    out_degree: Dict[str, int] = {}
    in_degree: Dict[str, int] = {}
    fanout_edges = 0
    merge_edges = 0
    report_edges = 0
    optional_edges = 0
    for edge in edges:
        src = _item_text(edge, "src") or _item_text(edge, "from")
        dst = _item_text(edge, "dst") or _item_text(edge, "to")
        role = _item_text(edge, "role").lower()
        if src:
            out_degree[src] = out_degree.get(src, 0) + 1
        if dst:
            in_degree[dst] = in_degree.get(dst, 0) + 1
        if role in {"fanout", "optional"}:
            fanout_edges += 1
        if role == "merge":
            merge_edges += 1
        if role == "report":
            report_edges += 1
        if role in {"optional", "example", "feedback"}:
            optional_edges += 1
    max_out_degree = max(out_degree.values(), default=0)
    max_in_degree = max(in_degree.values(), default=0)
    return {
        "node_count": node_count,
        "group_count": group_count,
        "input_groups": input_groups,
        "method_groups": method_groups,
        "process_groups": process_groups,
        "report_groups": report_groups,
        "output_groups": output_groups,
        "method_nodes": method_nodes,
        "report_nodes": report_nodes,
        "output_nodes": output_nodes,
        "decision_nodes": decision_nodes,
        "bundle_nodes": bundle_nodes,
        "ellipsis_groups": ellipsis_groups,
        "edge_count": len(edges),
        "fanout_edges": fanout_edges,
        "merge_edges": merge_edges,
        "report_edges": report_edges,
        "optional_edges": optional_edges,
        "max_out_degree": max_out_degree,
        "max_in_degree": max_in_degree,
    }


def dense_layout_signature(counts: Dict[str, int]) -> str:
    keys = [
        "node_count",
        "group_count",
        "input_groups",
        "method_groups",
        "process_groups",
        "report_groups",
        "output_groups",
        "method_nodes",
        "report_nodes",
        "output_nodes",
        "decision_nodes",
        "bundle_nodes",
        "edge_count",
        "fanout_edges",
        "merge_edges",
        "report_edges",
        "max_out_degree",
        "max_in_degree",
    ]
    return "|".join(f"{key}:{counts.get(key, 0)}" for key in keys)


def dense_layout_tiebreak(family: str, signature: str) -> float:
    digest = hashlib.sha1(f"{signature}|{family}".encode("utf-8")).hexdigest()
    return (int(digest[:8], 16) % 1000) / 1000.0


def _score_family(family: str, counts: Dict[str, int]) -> Dict[str, object]:
    score = 0.0
    reasons: List[str] = []
    penalties: List[str] = []

    def reward(points: float, message: str) -> None:
        nonlocal score
        score += points
        reasons.append(message)

    def penalize(points: float, message: str) -> None:
        nonlocal score
        score -= points
        penalties.append(message)

    methods = counts["method_groups"]
    method_nodes = counts["method_nodes"]
    outputs = counts["output_nodes"]
    reports = counts["report_nodes"] + counts["report_groups"]
    decisions = counts["decision_nodes"]
    max_out = counts["max_out_degree"]
    max_in = counts["max_in_degree"]
    nodes = counts["node_count"]

    if family == "threaded-report":
        if counts["input_groups"]:
            reward(1.2, "paired or grouped inputs support a threaded entry rail")
        if counts["process_groups"] and methods:
            reward(1.4, "preparation and method groups can form a clear upper-to-core thread")
        if reports:
            reward(1.2, "report/sidebar content benefits from a right-side statistics column")
        if outputs >= 3:
            reward(0.8, "multiple outputs can sit in a bottom output stream")
        if outputs >= 7:
            penalize(0.8, "very output-heavy workflows read better as a return/export swimlane")
        if nodes <= 18 and methods <= 1:
            penalize(0.7, "compact stepwise protocols do not need a threaded report composition")
        if methods >= 3:
            penalize(0.8, "many method families may need a split-core rather than one threaded core")
        if nodes > 46:
            penalize(0.7, "very dense specs can outgrow the threaded format")
    elif family == "split-core":
        if methods >= 2:
            reward(2.4, "two or more method families can be compared side by side")
        if counts["merge_edges"] >= 2 or max_in >= 3:
            reward(1.1, "several branches converge into a shared merge/downstream object")
        if method_nodes >= 10:
            reward(0.9, "large method families need local grids instead of one long row")
        if reports:
            reward(0.4, "downstream/report nodes can anchor the right edge")
        if methods < 2:
            penalize(1.8, "split-core needs at least two meaningful core families")
        if outputs >= 7:
            penalize(0.5, "many outputs may read better as a swimlane return")
    elif family == "swimlane-return":
        if outputs >= 4:
            reward(1.5, "many outputs can become a lower return/output lane")
        if outputs >= 7:
            reward(1.4, "output-heavy workflows benefit from a distinct return/export stream")
        if counts["edge_count"] >= nodes:
            reward(0.7, "edge-rich workflows benefit from separated forward and return lanes")
        if counts["process_groups"] and methods:
            reward(0.8, "upstream and method groups can occupy the upper swimlane")
        if counts["report_edges"] >= 2:
            reward(0.7, "report/export relationships can arc down to the return lane")
        if outputs <= 2:
            penalize(1.0, "few outputs do not need a return lane")
        if methods >= 4:
            penalize(0.5, "too many method families can make a single swimlane crowded")
    elif family == "hub-and-workers":
        if max_out >= 5:
            reward(1.7, "one shared object fans out to many worker nodes")
        if max_in >= 5:
            reward(1.3, "many workers merge into a hub")
        if method_nodes >= 8:
            reward(1.0, "worker-heavy method families suit a hub-and-workers grammar")
        if counts["bundle_nodes"]:
            reward(0.6, "bundle/shared nodes can act as visual hubs")
        if max_out < 4 and max_in < 4:
            penalize(1.4, "hub-and-workers needs a clear fan-out or merge hub")
        if reports and outputs >= 5:
            penalize(0.4, "report/output content may compete with the central hub")
    elif family == "stacked-protocol":
        if nodes <= 24:
            reward(1.3, "moderate node count can read as a compact protocol stack")
        if nodes <= 18:
            reward(1.2, "short protocols can use a narrow vertical spine")
        if methods <= 1:
            reward(1.1, "one or zero method families keeps a vertical protocol readable")
        if outputs <= 3:
            reward(0.4, "few terminals can sit under a compact protocol")
        if decisions:
            reward(0.7, "decision nodes fit a stepwise protocol chain")
        if reports:
            reward(0.4, "small report lists can sit beside a vertical protocol")
        if methods >= 3:
            penalize(1.4, "many method families should not be forced into one stack")
        if nodes > 36:
            penalize(1.2, "large specs become too tall as a protocol stack")
    else:
        penalize(10.0, "unknown dense layout family")

    return {
        "family": family,
        "score": round(score, 2),
        "reasons": reasons,
        "penalties": penalties,
    }


def dense_layout_candidates_from_counts(
    counts: Dict[str, int],
    requested_family: str = "",
) -> List[Dict[str, object]]:
    requested = requested_family.strip().lower()
    signature = dense_layout_signature(counts)
    scored = [_score_family(family, counts) for family in DENSE_LAYOUT_FAMILIES]
    order = {family: index for index, family in enumerate(DENSE_LAYOUT_FAMILIES)}
    scored.sort(
        key=lambda item: (
            -(float(item["score"]) + dense_layout_tiebreak(str(item["family"]), signature) * 0.05),
            order[str(item["family"])],
        )
    )
    selected = requested if requested in DENSE_LAYOUT_FAMILIES else str(scored[0]["family"])
    candidates: List[Dict[str, object]] = []
    for rank, item in enumerate(scored, start=1):
        copy = dict(item)
        copy["rank"] = rank
        copy["selected"] = copy["family"] == selected
        candidates.append(copy)
    return candidates


def dense_layout_candidates(
    groups: Sequence[object],
    edges: Sequence[object],
    requested_family: str = "",
) -> List[Dict[str, object]]:
    return dense_layout_candidates_from_counts(dense_layout_counts(groups, edges), requested_family)


def choose_dense_layout_family(
    groups: Sequence[object],
    edges: Sequence[object],
    requested_family: str = "",
) -> str:
    candidates = dense_layout_candidates(groups, edges, requested_family)
    for item in candidates:
        if item.get("selected"):
            return str(item["family"])
    return "threaded-report"
