from __future__ import annotations

import math
from typing import Dict, List, Sequence, Tuple


Point = Tuple[float, float]


def node_anchor(node: object, side: str) -> Point:
    x = float(getattr(node, "x", 0.0))
    y = float(getattr(node, "y", 0.0))
    width = float(getattr(node, "width", 0.0))
    height = float(getattr(node, "height", 0.0))
    cx = float(getattr(node, "cx", x + width / 2))
    cy = float(getattr(node, "cy", y + height / 2))
    if side == "left":
        return x, cy
    if side == "right":
        return x + width, cy
    if side == "top":
        return cx, y
    return cx, y + height


def clean_points(points: Sequence[Point]) -> List[Point]:
    cleaned: List[Point] = []
    for point in points:
        if cleaned and abs(cleaned[-1][0] - point[0]) < 0.5 and abs(cleaned[-1][1] - point[1]) < 0.5:
            continue
        cleaned.append(point)
    index = 1
    while index < len(cleaned) - 1:
        prev = cleaned[index - 1]
        cur = cleaned[index]
        nxt = cleaned[index + 1]
        if (abs(prev[0] - cur[0]) < 0.5 and abs(cur[0] - nxt[0]) < 0.5) or (
            abs(prev[1] - cur[1]) < 0.5 and abs(cur[1] - nxt[1]) < 0.5
        ):
            cleaned.pop(index)
        else:
            index += 1
    return cleaned


def path_length(points: Sequence[Point]) -> float:
    return sum(math.hypot(points[index + 1][0] - points[index][0], points[index + 1][1] - points[index][1]) for index in range(len(points) - 1))


def direct_points(src: object, dst: object) -> List[Point]:
    src_x = float(getattr(src, "x", 0.0))
    dst_x = float(getattr(dst, "x", 0.0))
    src_width = float(getattr(src, "width", 0.0))
    dst_width = float(getattr(dst, "width", 0.0))
    src_cx = float(getattr(src, "cx", src_x + src_width / 2))
    dst_cx = float(getattr(dst, "cx", dst_x + dst_width / 2))
    src_cy = float(getattr(src, "cy", 0.0))
    dst_cy = float(getattr(dst, "cy", 0.0))
    if abs(src_cx - dst_cx) <= min(src_width, dst_width) * 0.38:
        if dst_cy >= src_cy:
            start = node_anchor(src, "bottom")
            end = node_anchor(dst, "top")
        else:
            start = node_anchor(src, "top")
            end = node_anchor(dst, "bottom")
        return [start, end]
    if dst_cx >= src_cx:
        start = node_anchor(src, "right")
        end = node_anchor(dst, "left")
    else:
        start = node_anchor(src, "left")
        end = node_anchor(dst, "right")
    if abs(start[1] - end[1]) <= 3:
        return [start, end]
    mid_x = (start[0] + end[0]) / 2
    if abs(start[0] - end[0]) < 34:
        mid_x = start[0] + (28 if end[0] >= start[0] else -28)
    return [start, (mid_x, start[1]), (mid_x, end[1]), end]


def fanout_bus(source: object, targets: Sequence[object]) -> Dict[str, object]:
    sorted_targets = sorted(targets, key=lambda node: (float(getattr(node, "cy", 0.0)), float(getattr(node, "cx", 0.0))))
    if not sorted_targets:
        return {"trunks": [], "branches": [], "orientation": "none"}
    source_cx = float(getattr(source, "cx", 0.0))
    if sum(1 for target in sorted_targets if float(getattr(target, "cx", 0.0)) >= source_cx) >= len(sorted_targets) / 2:
        start = node_anchor(source, "right")
        bus_x = min(float(getattr(target, "x", 0.0)) for target in sorted_targets) - 16.0
        min_y = min(float(getattr(target, "cy", 0.0)) for target in sorted_targets)
        max_y = max(float(getattr(target, "cy", 0.0)) for target in sorted_targets)
        branches = [[(bus_x, float(getattr(target, "cy", 0.0))), node_anchor(target, "left")] for target in sorted_targets]
        return {"trunks": [[start, (bus_x, start[1])], [(bus_x, min_y), (bus_x, max_y)]], "branches": branches, "orientation": "vertical"}
    start = node_anchor(source, "bottom")
    bus_y = min(float(getattr(target, "y", 0.0)) for target in sorted_targets) - 14.0
    min_x = min(float(getattr(target, "cx", 0.0)) for target in sorted_targets)
    max_x = max(float(getattr(target, "cx", 0.0)) for target in sorted_targets)
    branches = [[(float(getattr(target, "cx", 0.0)), bus_y), node_anchor(target, "top")] for target in sorted_targets]
    return {"trunks": [[start, (start[0], bus_y)], [(min_x, bus_y), (max_x, bus_y)]], "branches": branches, "orientation": "horizontal"}


def merge_bus(sources: Sequence[object], target: object) -> Dict[str, object]:
    sorted_sources = sorted(sources, key=lambda node: (float(getattr(node, "cy", 0.0)), float(getattr(node, "cx", 0.0))))
    if not sorted_sources:
        return {"stems": [], "gate": [], "orientation": "none"}
    target_group = getattr(target, "group", "")
    same_group = all(getattr(source, "group", "") == target_group for source in sorted_sources)
    target_cx = float(getattr(target, "cx", 0.0))
    target_cy = float(getattr(target, "cy", 0.0))
    target_y = float(getattr(target, "y", 0.0))
    target_width = float(getattr(target, "width", 0.0))
    x_spread = max(float(getattr(source, "cx", 0.0)) for source in sorted_sources) - min(float(getattr(source, "cx", 0.0)) for source in sorted_sources)
    source_cy_mean = sum(float(getattr(source, "cy", 0.0)) for source in sorted_sources) / len(sorted_sources)
    if same_group or (target_cy > source_cy_mean and x_spread > target_width * 0.75):
        bus_y = target_y - 14.0
        min_x = min(float(getattr(source, "cx", 0.0)) for source in sorted_sources)
        max_x = max(float(getattr(source, "cx", 0.0)) for source in sorted_sources)
        stems = [[node_anchor(source, "bottom"), (float(getattr(source, "cx", 0.0)), bus_y)] for source in sorted_sources]
        return {"stems": stems, "gate": [(min_x, bus_y), (max_x, bus_y), (target_cx, bus_y), node_anchor(target, "top")], "orientation": "horizontal"}
    if sum(1 for source in sorted_sources if float(getattr(source, "cx", 0.0)) <= target_cx) >= len(sorted_sources) / 2:
        bus_x = float(getattr(target, "x", 0.0)) - 16.0
        min_y = min(float(getattr(source, "cy", 0.0)) for source in sorted_sources)
        max_y = max(float(getattr(source, "cy", 0.0)) for source in sorted_sources)
        stems = [[node_anchor(source, "right"), (bus_x, float(getattr(source, "cy", 0.0)))] for source in sorted_sources]
        return {"stems": stems, "gate": [(bus_x, min_y), (bus_x, max_y), (bus_x, target_cy), node_anchor(target, "left")], "orientation": "vertical"}
    bus_y = target_y - 14.0
    min_x = min(float(getattr(source, "cx", 0.0)) for source in sorted_sources)
    max_x = max(float(getattr(source, "cx", 0.0)) for source in sorted_sources)
    stems = [[node_anchor(source, "bottom"), (float(getattr(source, "cx", 0.0)), bus_y)] for source in sorted_sources]
    return {"stems": stems, "gate": [(min_x, bus_y), (max_x, bus_y), (target_cx, bus_y), node_anchor(target, "top")], "orientation": "horizontal"}


def rounded_path_key(points: Sequence[Point]) -> Tuple[Tuple[int, int], ...]:
    return tuple((round(point[0]), round(point[1])) for point in points)


def curve_role(edge: object, src: object, dst: object) -> bool:
    role = str(getattr(edge, "role", "") or "").lower()
    style = str(getattr(edge, "style", "") or "").lower()
    return role in {"example", "feedback", "report"} or (
        role == "optional"
        and getattr(src, "group", "") != getattr(dst, "group", "")
        and style in {"dashed", "optional", "inferred"}
    )
