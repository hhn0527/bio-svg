from .core import *

def multiline_text(
    lines: List[str],
    x: float,
    y: float,
    font_size: int,
    fill: str,
    weight: str,
    line_gap: int,
    anchor: str = "middle",
) -> str:
    start_y = y - ((len(lines) - 1) * line_gap / 2)
    spans = [
        f'<tspan x="{x:.1f}" y="{start_y + index * line_gap:.1f}">{escape(line)}</tspan>'
        for index, line in enumerate(lines)
    ]
    return (
        f'<text text-anchor="{anchor}" font-family="{FONT_FAMILY}" font-size="{font_size}" '
        f'font-weight="{weight}" fill="{fill}">'
        + "".join(spans)
        + "</text>"
    )


def multiline_text_top(
    lines: List[str],
    x: float,
    top_y: float,
    font_size: int,
    fill: str,
    weight: str,
    line_gap: int,
    anchor: str = "middle",
) -> str:
    if not lines:
        return ""
    baseline_y = top_y + font_size
    spans = [
        f'<tspan x="{x:.1f}" y="{baseline_y + index * line_gap:.1f}">{escape(line)}</tspan>'
        for index, line in enumerate(lines)
    ]
    return (
        f'<text text-anchor="{anchor}" font-family="{FONT_FAMILY}" font-size="{font_size}" '
        f'font-weight="{weight}" fill="{fill}">'
        + "".join(spans)
        + "</text>"
    )


def left_text(lines: List[str], x: float, y: float, font_size: int, fill: str, weight: str, line_gap: int) -> str:
    spans = [
        f'<tspan x="{x:.1f}" y="{y + index * line_gap:.1f}">{escape(line)}</tspan>'
        for index, line in enumerate(lines)
    ]
    return (
        f'<text font-family="{FONT_FAMILY}" font-size="{font_size}" font-weight="{weight}" fill="{fill}">'
        + "".join(spans)
        + "</text>"
    )


def node_colors(theme: Dict[str, str], kind: str) -> Tuple[str, str]:
    fill_key, stroke_key = KIND_STYLE.get(kind, KIND_STYLE["process"])
    return theme[fill_key], theme[stroke_key]


def node_corner_radius(node: Node) -> float:
    if node.kind == "anchor":
        return 0.0
    if node.kind in {"input", "output", "terminal"}:
        return max(18.0, min(node.height / 2.0, 28.0))
    if node.kind == "report":
        return 10.0
    if node.kind == "bundle":
        return 12.0
    return 14.0


def diamond_points(node: Node, inset: float = 0.0) -> str:
    left = node.x + inset
    top = node.y + inset
    width = node.width - inset * 2
    height = node.height - inset * 2
    cx = left + width / 2
    cy = top + height / 2
    points = [(cx, top), (left + width, cy), (cx, top + height), (left, cy)]
    return " ".join(f"{x:.1f},{y:.1f}" for x, y in points)


def node_anchor(node: Node, side: str) -> Tuple[float, float]:
    cx = node.x + node.width / 2
    cy = node.y + node.height / 2
    if side == "right":
        return node.x + node.width, cy
    if side == "left":
        return node.x, cy
    if side == "top":
        return cx, node.y
    return cx, node.y + node.height


def fan_offset(index: int, step: float = 14.0) -> float:
    if index <= 0:
        return 0.0
    band = (index + 1) // 2
    direction = -1.0 if index % 2 else 1.0
    return band * step * direction


def fanned_anchor(node: Node, side: str, offset: float) -> Tuple[float, float]:
    x, y = node_anchor(node, side)
    if side in {"left", "right"}:
        max_offset = max(0.0, node.height / 2 - 16.0)
        return x, y + max(-max_offset, min(max_offset, offset))
    max_offset = max(0.0, node.width / 2 - 22.0)
    return x + max(-max_offset, min(max_offset, offset)), y


def cubic_bezier_segments(
    start: Tuple[float, float],
    c1: Tuple[float, float],
    c2: Tuple[float, float],
    end: Tuple[float, float],
    steps: int = 14,
) -> List[Segment]:
    points: List[Tuple[float, float]] = []
    for index in range(steps + 1):
        t = index / steps
        one_minus = 1.0 - t
        x = (
            one_minus ** 3 * start[0]
            + 3 * one_minus ** 2 * t * c1[0]
            + 3 * one_minus * t ** 2 * c2[0]
            + t ** 3 * end[0]
        )
        y = (
            one_minus ** 3 * start[1]
            + 3 * one_minus ** 2 * t * c1[1]
            + 3 * one_minus * t ** 2 * c2[1]
            + t ** 3 * end[1]
        )
        points.append((x, y))
    return list(zip(points, points[1:]))


def polyline_segments(points: List[Tuple[float, float]]) -> List[Segment]:
    return list(zip(points, points[1:]))


def polyline_path(points: List[Tuple[float, float]]) -> Tuple[str, List[Segment]]:
    if len(points) < 2:
        return "", []
    commands = [f"M {points[0][0]:.1f} {points[0][1]:.1f}"]
    commands.extend(f"L {x:.1f} {y:.1f}" for x, y in points[1:])
    return " ".join(commands), polyline_segments(points)


def curved_edge_path(
    start: Tuple[float, float],
    end: Tuple[float, float],
    horizontal: bool,
) -> Tuple[str, Tuple[float, float], Tuple[float, float], List[Segment]]:
    x1, y1 = start
    x2, y2 = end
    if horizontal:
        spread = max(36.0, min(160.0, abs(x2 - x1) * 0.42))
        if x2 >= x1:
            c1 = (x1 + spread, y1)
            c2 = (x2 - spread, y2)
        else:
            c1 = (x1 - spread, y1)
            c2 = (x2 + spread, y2)
        label_anchor = ((x1 + x2) / 2, (y1 + y2) / 2 - 18)
    else:
        spread = max(36.0, min(160.0, abs(y2 - y1) * 0.42))
        if y2 >= y1:
            c1 = (x1, y1 + spread)
            c2 = (x2, y2 - spread)
        else:
            c1 = (x1, y1 - spread)
            c2 = (x2, y2 + spread)
        label_anchor = ((x1 + x2) / 2 + 12, (y1 + y2) / 2 - 8)
    path = f"M {x1:.1f} {y1:.1f} C {c1[0]:.1f} {c1[1]:.1f}, {c2[0]:.1f} {c2[1]:.1f}, {x2:.1f} {y2:.1f}"
    return path, label_anchor, c2, cubic_bezier_segments(start, c1, c2, end)


def route_edge(
    src: Node,
    dst: Node,
    src_index: int,
    dst_index: int,
    layout_info: LayoutInfo,
    lane_positions: Dict[str, int],
    edge_style: str = "solid",
) -> Tuple[str, Tuple[float, float], Tuple[float, float], Tuple[float, float], Tuple[float, float], List[Segment]]:
    src_center_x = src.x + src.width / 2
    src_center_y = src.y + src.height / 2
    dst_center_x = dst.x + dst.width / 2
    dst_center_y = dst.y + dst.height / 2
    vertical_gap = abs(dst_center_y - src_center_y)
    horizontal_gap = abs(dst_center_x - src_center_x)
    lane_span = abs(lane_positions[src.lane] - lane_positions[dst.lane])
    explicit_curve = edge_style in {"curved", "dashed-curved"}
    dashed_curve = edge_style == "dashed" and vertical_gap > 56
    long_jump_curve = vertical_gap > 78 and horizontal_gap > 150
    wants_curve = explicit_curve or dashed_curve or long_jump_curve
    same_band = vertical_gap <= 18
    route_offset = src_index * 18 + dst_index * 14

    if same_band:
        if dst_center_x >= src_center_x:
            start = fanned_anchor(src, "right", fan_offset(src_index))
            end = fanned_anchor(dst, "left", fan_offset(dst_index))
        else:
            start = fanned_anchor(src, "left", fan_offset(src_index))
            end = fanned_anchor(dst, "right", fan_offset(dst_index))
        if wants_curve or horizontal_gap > 150:
            path, label_anchor, arrow_start, segments = curved_edge_path(start, end, horizontal=True)
            return path, label_anchor, arrow_start, end, (0.0, -1.0), segments
        path, segments = polyline_path([start, end])
        label_anchor = ((start[0] + end[0]) / 2, start[1] - 12)
        return path, label_anchor, start, end, (0.0, -1.0), segments

    # Prefer top/bottom routing when the edge crosses lanes. This keeps long
    # transitions readable and avoids the appearance of stray vertical lines.
    if vertical_gap > 56 and vertical_gap >= horizontal_gap * 0.42:
        if dst_center_y >= src_center_y:
            start = fanned_anchor(src, "bottom", fan_offset(src_index, 14.0))
            end = fanned_anchor(dst, "top", fan_offset(dst_index, 14.0))
            if wants_curve or lane_span >= 2:
                path, label_anchor, arrow_start, segments = curved_edge_path(start, end, horizontal=False)
                return path, label_anchor, arrow_start, end, (1.0, 0.0), segments
            bus_y = start[1] + 34 + route_offset
            path, segments = polyline_path([start, (start[0], bus_y), (end[0], bus_y), end])
            label_anchor = ((start[0] + end[0]) / 2, bus_y - 12)
            return path, label_anchor, (end[0], bus_y), end, (0.0, -1.0), segments

        start = fanned_anchor(src, "top", fan_offset(src_index, 14.0))
        end = fanned_anchor(dst, "bottom", fan_offset(dst_index, 14.0))
        if wants_curve or lane_span >= 2:
            path, label_anchor, arrow_start, segments = curved_edge_path(start, end, horizontal=False)
            return path, label_anchor, arrow_start, end, (1.0, 0.0), segments
        bus_y = start[1] - 34 - route_offset
        path, segments = polyline_path([start, (start[0], bus_y), (end[0], bus_y), end])
        label_anchor = ((start[0] + end[0]) / 2, bus_y - 12)
        return path, label_anchor, (end[0], bus_y), end, (0.0, 1.0), segments

    if dst_center_x >= src_center_x:
        start = fanned_anchor(src, "right", fan_offset(src_index))
        end = fanned_anchor(dst, "left", fan_offset(dst_index))
        if wants_curve:
            path, label_anchor, arrow_start, segments = curved_edge_path(start, end, horizontal=True)
            return path, label_anchor, arrow_start, end, (0.0, -1.0), segments
        bus_x = start[0] + 44 + route_offset
        path, segments = polyline_path([start, (bus_x, start[1]), (bus_x, end[1]), end])
        label_anchor = ((bus_x + end[0]) / 2, end[1] - 12)
        return path, label_anchor, (bus_x, end[1]), end, (0.0, -1.0), segments

    if lane_span >= 2 and horizontal_gap >= 110:
        if dst_center_x >= src_center_x:
            start = fanned_anchor(src, "right", fan_offset(src_index))
            end = fanned_anchor(dst, "left", fan_offset(dst_index))
            corridor_x = min(
                max(layout_info.lane_rights[src.lane], layout_info.lane_rights[dst.lane]) + 30 + route_offset,
                layout_info.panel_x + layout_info.panel_width - 24,
            )
        else:
            start = fanned_anchor(src, "left", fan_offset(src_index))
            end = fanned_anchor(dst, "right", fan_offset(dst_index))
            corridor_x = max(
                min(layout_info.lane_lefts[src.lane], layout_info.lane_lefts[dst.lane]) - 30 - route_offset,
                layout_info.content_left - 16,
            )
        path, segments = polyline_path([start, (corridor_x, start[1]), (corridor_x, end[1]), end])
        label_offset = -14 if corridor_x > max(src_center_x, dst_center_x) else 14
        label_anchor = (corridor_x + label_offset, (start[1] + end[1]) / 2)
        label_direction = (1.0, 0.0) if label_offset > 0 else (-1.0, 0.0)
        return path, label_anchor, (corridor_x, end[1]), end, label_direction, segments

    start = fanned_anchor(src, "left", fan_offset(src_index))
    end = fanned_anchor(dst, "right", fan_offset(dst_index))
    if wants_curve:
        path, label_anchor, arrow_start, segments = curved_edge_path(start, end, horizontal=True)
        return path, label_anchor, arrow_start, end, (0.0, -1.0), segments
    bus_x = start[0] - 44 - route_offset
    path, segments = polyline_path([start, (bus_x, start[1]), (bus_x, end[1]), end])
    label_anchor = ((bus_x + end[0]) / 2, end[1] - 12)
    return path, label_anchor, (bus_x, end[1]), end, (0.0, -1.0), segments


def corridor_edge_path(
    src: Node,
    dst: Node,
    src_index: int,
    dst_index: int,
    layout_info: LayoutInfo,
    lane_positions: Dict[str, int],
    side_override: Optional[str] = None,
    offset_multiplier: float = 1.0,
) -> Tuple[str, Tuple[float, float], Tuple[float, float], Tuple[float, float], Tuple[float, float], List[Segment]]:
    src_center_x = src.x + src.width / 2
    src_center_y = src.y + src.height / 2
    dst_center_x = dst.x + dst.width / 2
    dst_center_y = dst.y + dst.height / 2
    lane_span = abs(lane_positions[src.lane] - lane_positions[dst.lane])
    route_offset = (src_index * 18 + dst_index * 14) * max(0.25, offset_multiplier)

    right_limit = layout_info.panel_x + layout_info.panel_width - 24
    left_limit = layout_info.content_left - 16
    right_edge = max(layout_info.lane_rights.get(src.lane, src.x + src.width), layout_info.lane_rights.get(dst.lane, dst.x + dst.width))
    left_edge = min(layout_info.lane_lefts.get(src.lane, src.x), layout_info.lane_lefts.get(dst.lane, dst.x))
    right_space = right_limit - right_edge
    left_space = left_edge - left_limit
    prefer_right = dst_center_x >= src_center_x or right_space >= left_space

    if side_override in {"left", "right"}:
        side = side_override
        if side == "right":
            corridor_x = min(right_limit, right_edge + 24 + route_offset)
            label_direction = (1.0, 0.0)
            label_x_offset = -12.0
        else:
            corridor_x = max(left_limit, left_edge - 24 - route_offset)
            label_direction = (-1.0, 0.0)
            label_x_offset = 12.0
    elif prefer_right and right_space >= 22:
        side = "right"
        corridor_x = min(right_limit, right_edge + 24 + route_offset)
        label_direction = (1.0, 0.0)
        label_x_offset = -12.0
    elif left_space >= 22:
        side = "left"
        corridor_x = max(left_limit, left_edge - 24 - route_offset)
        label_direction = (-1.0, 0.0)
        label_x_offset = 12.0
    else:
        side = "right" if prefer_right else "left"
        if side == "right":
            corridor_x = min(right_limit, max(src.x + src.width, dst.x + dst.width) + 18 + route_offset)
            label_direction = (1.0, 0.0)
            label_x_offset = -12.0
        else:
            corridor_x = max(left_limit, min(src.x, dst.x) - 18 - route_offset)
            label_direction = (-1.0, 0.0)
            label_x_offset = 12.0

    start = fanned_anchor(src, side, fan_offset(src_index, 12.0))
    end = fanned_anchor(dst, side, fan_offset(dst_index, 12.0))
    points = [start]
    if abs(corridor_x - start[0]) > 1.0:
        points.append((corridor_x, start[1]))
    if abs(dst_center_y - src_center_y) > 1.0:
        points.append((corridor_x, end[1]))
    if abs(corridor_x - end[0]) > 1.0:
        points.append(end)
    if len(points) < 2:
        points = [start, end]
    path, segments = polyline_path(points)
    label_anchor = (corridor_x + label_x_offset, (src_center_y + dst_center_y) / 2 - (8.0 if lane_span <= 1 else 0.0))
    arrow_start = points[-2]
    return path, label_anchor, arrow_start, end, label_direction, segments


def vertical_bus_edge_path(
    src: Node,
    dst: Node,
    src_index: int,
    dst_index: int,
    layout_info: LayoutInfo,
    side: str = "below",
    offset_multiplier: float = 1.0,
) -> Tuple[str, Tuple[float, float], Tuple[float, float], Tuple[float, float], Tuple[float, float], List[Segment]]:
    offset = (26.0 + src_index * 12.0 + dst_index * 10.0) * max(0.35, offset_multiplier)
    if side == "above":
        start = fanned_anchor(src, "top", fan_offset(src_index, 16.0))
        end = fanned_anchor(dst, "top", fan_offset(dst_index, 16.0))
        natural_y = min(src.y, dst.y) - offset
        min_y = layout_info.panel_y + layout_info.header_height + 14
        bus_y = max(min_y, natural_y)
        label_direction = (0.0, -1.0)
        label_anchor = ((start[0] + end[0]) / 2, bus_y - 12)
        arrow_start = (end[0], bus_y)
    else:
        start = fanned_anchor(src, "bottom", fan_offset(src_index, 16.0))
        end = fanned_anchor(dst, "bottom", fan_offset(dst_index, 16.0))
        natural_y = max(src.y + src.height, dst.y + dst.height) + offset
        max_y = layout_info.panel_y + layout_info.panel_height - 18
        bus_y = min(max_y, natural_y)
        label_direction = (0.0, 1.0)
        label_anchor = ((start[0] + end[0]) / 2, bus_y + 12)
        arrow_start = (end[0], bus_y)
    points = [start]
    if abs(start[1] - bus_y) > 1.0:
        points.append((start[0], bus_y))
    if abs(start[0] - end[0]) > 1.0:
        points.append((end[0], bus_y))
    if abs(end[1] - bus_y) > 1.0:
        points.append(end)
    if len(points) < 2:
        points = [start, end]
        arrow_start = start
    path, segments = polyline_path(points)
    return path, label_anchor, arrow_start, end, label_direction, segments


def arrow_head(start: Tuple[float, float], end: Tuple[float, float], size: float = 8.0) -> str:
    x1, y1 = start
    x2, y2 = end
    if abs(x2 - x1) >= abs(y2 - y1):
        if x2 >= x1:
            points = [(x2, y2), (x2 - size, y2 - size / 2), (x2 - size, y2 + size / 2)]
        else:
            points = [(x2, y2), (x2 + size, y2 - size / 2), (x2 + size, y2 + size / 2)]
    else:
        if y2 >= y1:
            points = [(x2, y2), (x2 - size / 2, y2 - size), (x2 + size / 2, y2 - size)]
        else:
            points = [(x2, y2), (x2 - size / 2, y2 + size), (x2 + size / 2, y2 + size)]
    return " ".join(f"{x:.1f},{y:.1f}" for x, y in points)


def normalize_direction(dx: float, dy: float) -> Tuple[float, float]:
    length = math.hypot(dx, dy)
    if length <= 0.001:
        return 0.0, -1.0
    return dx / length, dy / length


def rect_overlap_area(a: Tuple[float, float, float, float], b: Tuple[float, float, float, float], padding: float = 0.0) -> float:
    left = max(a[0] - padding, b[0] - padding)
    top = max(a[1] - padding, b[1] - padding)
    right = min(a[2] + padding, b[2] + padding)
    bottom = min(a[3] + padding, b[3] + padding)
    if right <= left or bottom <= top:
        return 0.0
    return (right - left) * (bottom - top)


def rect_contains_point(rect: Tuple[float, float, float, float], x: float, y: float, padding: float = 0.0) -> bool:
    return rect[0] - padding <= x <= rect[2] + padding and rect[1] - padding <= y <= rect[3] + padding


def segment_rect_overlap(
    rect: Tuple[float, float, float, float],
    segments: List[Segment],
    padding: float = 0.0,
) -> Tuple[int, float]:
    hit_count = 0
    overlap_length = 0.0
    for start, end in segments:
        dx = end[0] - start[0]
        dy = end[1] - start[1]
        length = math.hypot(dx, dy)
        if length <= 0.01:
            continue
        steps = max(6, min(40, int(length / 8.0)))
        hits = 0
        for step in range(steps + 1):
            t = step / steps
            x = start[0] + dx * t
            y = start[1] + dy * t
            if rect_contains_point(rect, x, y, padding):
                hits += 1
        if hits:
            hit_count += 1
            overlap_length += length * (hits / (steps + 1))
    return hit_count, overlap_length


def path_rect_collision_count(
    segments: List[Segment],
    rects: List[Tuple[float, float, float, float]],
    start: Tuple[float, float],
    end: Tuple[float, float],
) -> int:
    collisions = 0
    for rect in rects:
        if rect_contains_point(rect, start[0], start[1], padding=8.0) or rect_contains_point(rect, end[0], end[1], padding=8.0):
            continue
        hit_count, overlap_length = segment_rect_overlap(rect, segments, padding=2.0)
        if hit_count > 0 and overlap_length > 10.0:
            collisions += 1
    return collisions


def segment_intersection_count(segments: List[Segment], blocked_segments: List[Segment]) -> int:
    def orientation(a: Tuple[float, float], b: Tuple[float, float], c: Tuple[float, float]) -> float:
        return (b[0] - a[0]) * (c[1] - a[1]) - (b[1] - a[1]) * (c[0] - a[0])

    def bbox_overlaps(a: Segment, b: Segment) -> bool:
        return not (
            max(a[0][0], a[1][0]) + 1.0 < min(b[0][0], b[1][0])
            or max(b[0][0], b[1][0]) + 1.0 < min(a[0][0], a[1][0])
            or max(a[0][1], a[1][1]) + 1.0 < min(b[0][1], b[1][1])
            or max(b[0][1], b[1][1]) + 1.0 < min(a[0][1], a[1][1])
        )

    intersections = 0
    for segment in segments:
        for blocked in blocked_segments:
            if not bbox_overlaps(segment, blocked):
                continue
            a, b = segment
            c, d = blocked
            if (
                math.hypot(a[0] - c[0], a[1] - c[1]) < 4.0
                or math.hypot(a[0] - d[0], a[1] - d[1]) < 4.0
                or math.hypot(b[0] - c[0], b[1] - c[1]) < 4.0
                or math.hypot(b[0] - d[0], b[1] - d[1]) < 4.0
            ):
                continue
            o1 = orientation(a, b, c)
            o2 = orientation(a, b, d)
            o3 = orientation(c, d, a)
            o4 = orientation(c, d, b)
            if (o1 == 0 and o2 == 0) or (o3 == 0 and o4 == 0):
                continue
            if (o1 > 0) != (o2 > 0) and (o3 > 0) != (o4 > 0):
                intersections += 1
    return intersections


def interval_overlap(a1: float, a2: float, b1: float, b2: float) -> float:
    left = max(min(a1, a2), min(b1, b2))
    right = min(max(a1, a2), max(b1, b2))
    return max(0.0, right - left)


def point_segment_distance(point: Tuple[float, float], segment: Segment) -> float:
    px, py = point
    (x1, y1), (x2, y2) = segment
    dx = x2 - x1
    dy = y2 - y1
    length_sq = dx * dx + dy * dy
    if length_sq <= 0.0001:
        return math.hypot(px - x1, py - y1)
    t = ((px - x1) * dx + (py - y1) * dy) / length_sq
    t = max(0.0, min(1.0, t))
    nearest_x = x1 + t * dx
    nearest_y = y1 + t * dy
    return math.hypot(px - nearest_x, py - nearest_y)


def segment_distance(a: Segment, b: Segment) -> float:
    return min(
        point_segment_distance(a[0], b),
        point_segment_distance(a[1], b),
        point_segment_distance(b[0], a),
        point_segment_distance(b[1], a),
    )


def segment_proximity_score(segments: List[Segment], blocked_segments: List[Segment], clearance: float = 14.0) -> float:
    score = 0.0
    for segment in segments:
        (x1, y1), (x2, y2) = segment
        seg_len = math.hypot(x2 - x1, y2 - y1)
        if seg_len <= 5.0:
            continue
        for blocked in blocked_segments:
            (bx1, by1), (bx2, by2) = blocked
            blocked_len = math.hypot(bx2 - bx1, by2 - by1)
            if blocked_len <= 5.0:
                continue
            if (
                max(x1, x2) + clearance < min(bx1, bx2)
                or max(bx1, bx2) + clearance < min(x1, x2)
                or max(y1, y2) + clearance < min(by1, by2)
                or max(by1, by2) + clearance < min(y1, y2)
            ):
                continue

            horizontal = abs(y2 - y1) <= 1.5
            blocked_horizontal = abs(by2 - by1) <= 1.5
            vertical = abs(x2 - x1) <= 1.5
            blocked_vertical = abs(bx2 - bx1) <= 1.5

            if horizontal and blocked_horizontal:
                separation = abs(y1 - by1)
                overlap = interval_overlap(x1, x2, bx1, bx2)
                if separation < clearance and overlap > 8.0:
                    score += (clearance - separation) * min(overlap, 220.0) / 8.0
                continue

            if vertical and blocked_vertical:
                separation = abs(x1 - bx1)
                overlap = interval_overlap(y1, y2, by1, by2)
                if separation < clearance and overlap > 8.0:
                    score += (clearance - separation) * min(overlap, 220.0) / 8.0
                continue

            distance = segment_distance(segment, blocked)
            if 0.1 < distance < clearance:
                score += (clearance - distance) * min(seg_len, blocked_len, 160.0) / 24.0
    return score


def route_backtrack_penalty(
    src: Node,
    dst: Node,
    cols: Dict[str, int],
    lanes: Dict[str, int],
    segments: List[Segment],
    arrow_start: Tuple[float, float],
    arrow_end: Tuple[float, float],
) -> float:
    if not segments:
        return 0.0
    src_col = cols.get(src.column, 0)
    dst_col = cols.get(dst.column, 0)
    src_lane = lanes.get(src.lane, 0)
    dst_lane = lanes.get(dst.lane, 0)
    src_cx = src.x + src.width / 2
    dst_cx = dst.x + dst.width / 2
    src_cy = src.y + src.height / 2
    dst_cy = dst.y + dst.height / 2
    final_dx = arrow_end[0] - arrow_start[0]
    final_dy = arrow_end[1] - arrow_start[1]
    penalty = 0.0

    if src_lane == dst_lane and dst_col > src_col and dst_cx > src_cx + 12:
        if final_dx < -2.0:
            penalty += 80.0
        for start, end in segments:
            if end[0] < start[0] - 2.0:
                penalty += min(abs(end[0] - start[0]), 180.0) / 9.0
    elif src_lane == dst_lane and dst_col < src_col and dst_cx < src_cx - 12:
        if final_dx > 2.0:
            penalty += 80.0
        for start, end in segments:
            if end[0] > start[0] + 2.0:
                penalty += min(abs(end[0] - start[0]), 180.0) / 9.0

    if src_lane != dst_lane and abs(dst_cy - src_cy) > 40:
        expected_down = dst_cy > src_cy
        if expected_down and final_dy < -2.0:
            penalty += 42.0
        if not expected_down and final_dy > 2.0:
            penalty += 42.0
    return penalty


def label_directions(preferred: Tuple[float, float]) -> List[Tuple[float, float]]:
    px, py = normalize_direction(*preferred)
    perp_a = normalize_direction(-py, px)
    perp_b = normalize_direction(py, -px)
    diagonals = [
        normalize_direction(px + perp_a[0] * 0.72, py + perp_a[1] * 0.72),
        normalize_direction(px + perp_b[0] * 0.72, py + perp_b[1] * 0.72),
        normalize_direction(-px + perp_a[0] * 0.72, -py + perp_a[1] * 0.72),
        normalize_direction(-px + perp_b[0] * 0.72, -py + perp_b[1] * 0.72),
    ]
    candidates = [
        (px, py),
        diagonals[0],
        diagonals[1],
        perp_a,
        perp_b,
        (0.0, -1.0),
        (1.0, 0.0),
        (0.0, 1.0),
        (-1.0, 0.0),
        diagonals[2],
        diagonals[3],
        (-px, -py),
    ]
    seen = set()
    deduped: List[Tuple[float, float]] = []
    for dx, dy in candidates:
        key = (round(dx, 2), round(dy, 2))
        if key in seen:
            continue
        seen.add(key)
        deduped.append((dx, dy))
    return deduped


def place_edge_label(
    anchor: Tuple[float, float],
    preferred: Tuple[float, float],
    width: float,
    height: float,
    occupied: List[Tuple[float, float, float, float]],
    blocked_segments: List[Segment],
    layout_info: LayoutInfo,
) -> Optional[Tuple[float, float]]:
    min_left = layout_info.panel_x + 18
    max_left = layout_info.panel_x + layout_info.panel_width - width - 18
    min_top = layout_info.panel_y + layout_info.header_height + 8
    max_top = layout_info.panel_y + layout_info.panel_height - height - 14
    best_rect = (anchor[0] - width / 2, anchor[1] - height / 2, anchor[0] + width / 2, anchor[1] + height / 2)
    best_score = float("inf")
    best_overlap_count = 0
    best_segment_hits = 0

    for ring, extra_gap in enumerate((8.0, 18.0, 30.0, 44.0, 62.0, 84.0, 110.0)):
        for dx, dy in label_directions(preferred):
            clearance = extra_gap + (width / 2 + 8.0) * abs(dx) + (height / 2 + 8.0) * abs(dy)
            center_x = anchor[0] + dx * clearance
            center_y = anchor[1] + dy * clearance
            left = center_x - width / 2
            top = center_y - height / 2
            clipped_left = min(max(left, min_left), max_left)
            clipped_top = min(max(top, min_top), max_top)
            rect = (clipped_left, clipped_top, clipped_left + width, clipped_top + height)
            overflow = abs(clipped_left - left) + abs(clipped_top - top)
            overlap_area = 0.0
            overlap_count = 0
            for item in occupied:
                area = rect_overlap_area(rect, item, padding=6.0)
                if area <= 0:
                    continue
                overlap_area += area
                overlap_count += 1
            segment_hits, segment_overlap = segment_rect_overlap(rect, blocked_segments, padding=4.0)
            score = (
                overlap_count * 2400.0
                + overlap_area * 1.2
                + segment_hits * 1800.0
                + segment_overlap * 38.0
                + overflow * 320.0
                + ring * 8.0
            )
            if score < best_score:
                best_score = score
                best_rect = rect
                best_overlap_count = overlap_count
                best_segment_hits = segment_hits
            if overlap_count == 0 and segment_hits == 0 and overflow == 0:
                return rect[0], rect[1]

    if best_overlap_count > 0 or best_segment_hits > 0 or best_score > 1650.0:
        return None
    return best_rect[0], best_rect[1]


def group_bounds(group: Group, spec: Spec, layout_info: LayoutInfo, cols: Dict[str, int], lanes: Dict[str, int]) -> Tuple[float, float, float, float]:
    col_min = min(cols[group.from_column], cols[group.to_column])
    col_max = max(cols[group.from_column], cols[group.to_column])
    lane_min = min(lanes[group.from_lane], lanes[group.to_lane])
    lane_max = max(lanes[group.from_lane], lanes[group.to_lane])

    items: List[Tuple[float, float, float, float]] = []
    for node in spec.nodes:
        if node.kind == "anchor":
            continue
        if col_min <= cols[node.column] <= col_max and lane_min <= lanes[node.lane] <= lane_max:
            items.append((node.x, node.y, node.x + node.width, node.y + node.height))
    for note in spec.notes:
        if col_min <= cols[note.column] <= col_max and lane_min <= lanes[note.lane] <= lane_max:
            items.append((note.x, note.y, note.x + note.width, note.y + note.height))

    if items:
        x1 = min(item[0] for item in items) - 16
        y1 = min(item[1] for item in items) - 28
        x2 = max(item[2] for item in items) + 16
        y2 = max(item[3] for item in items) + 18
        return x1, y1, x2, y2

    start_col = spec.columns[col_min].id
    end_col = spec.columns[col_max].id
    x1 = layout_info.column_lefts[start_col] - 10
    x2 = layout_info.column_lefts[end_col] + layout_info.column_widths[end_col] + 10
    y1 = layout_info.lane_tops[group.from_lane] + 10
    y2 = layout_info.lane_tops[group.to_lane] + layout_info.lane_heights[group.to_lane] - 10
    return x1, y1, x2, y2


def visible_edge_label(label: str) -> str:
    normalized = re.sub(r"\s+", " ", label.strip().lower())
    if not normalized or normalized in SUPPRESSED_EDGE_LABELS:
        return ""
    if normalized in {
        "optional",
        "optional tpm",
        "cleaned reads",
        "log2(x+1)",
        "per-sample quant.sf",
        "bam dir",
        "bam or fastq dir",
        "cibersort or merged",
        "outer-join merge",
    }:
        return ""
    return label


def choose_sparse_edge_indices(count: int) -> Set[int]:
    if count <= 2:
        return set(range(count))
    if count <= 4:
        return {0, count - 1}
    if count <= 7:
        return {0, count // 2, count - 1}
    return {0, count // 2, count - 1}


def edge_node_order_key(node: Node, lanes: Dict[str, int], cols: Dict[str, int]) -> Tuple[float, float, float, float]:
    return (
        float(lanes[node.lane]),
        float(cols[node.column]),
        node.y + node.height / 2,
        node.x + node.width / 2,
    )


def dedupe_edges(edges: List[Edge]) -> List[Edge]:
    chosen: Dict[Tuple[str, str, str], Edge] = {}
    for edge in edges:
        key = (edge.src, edge.dst, edge.style)
        current = chosen.get(key)
        if current is None:
            chosen[key] = edge
            continue
        if len(visible_edge_label(edge.label)) > len(visible_edge_label(current.label)):
            chosen[key] = edge
    return list(chosen.values())


def simplify_edges(
    edges: List[Edge],
    node_map: Dict[str, Node],
    cols: Dict[str, int],
    lanes: Dict[str, int],
) -> List[Edge]:
    deduped = dedupe_edges(edges)
    kept: List[Edge] = []
    skipped: Set[int] = set()

    fanout_groups: Dict[Tuple[str, str, str, str], List[Tuple[int, Edge]]] = {}
    for index, edge in enumerate(deduped):
        src = node_map.get(edge.src)
        dst = node_map.get(edge.dst)
        if src is None or dst is None or src.kind == "anchor" or dst.kind == "anchor":
            continue
        if edge.style in {"solid", "curved"}:
            continue
        if visible_edge_label(edge.label):
            continue
        key = (edge.src, dst.lane, dst.column, edge.style)
        fanout_groups.setdefault(key, []).append((index, edge))

    for items in fanout_groups.values():
        if len(items) < 3:
            continue
        ordered = sorted(items, key=lambda item: edge_node_order_key(node_map[item[1].dst], lanes, cols))
        keep_indices = choose_sparse_edge_indices(len(ordered))
        for order_index, (edge_index, _edge) in enumerate(ordered):
            if order_index not in keep_indices:
                skipped.add(edge_index)

    broad_fanout_groups: Dict[Tuple[str, str, str], List[Tuple[int, Edge]]] = {}
    for index, edge in enumerate(deduped):
        if index in skipped:
            continue
        src = node_map.get(edge.src)
        dst = node_map.get(edge.dst)
        if src is None or dst is None or src.kind == "anchor" or dst.kind == "anchor":
            continue
        if edge.style in {"solid", "curved"}:
            continue
        if visible_edge_label(edge.label):
            continue
        key = (edge.src, dst.lane, edge.style)
        broad_fanout_groups.setdefault(key, []).append((index, edge))

    for items in broad_fanout_groups.values():
        if len(items) < 5:
            continue
        ordered = sorted(items, key=lambda item: edge_node_order_key(node_map[item[1].dst], lanes, cols))
        keep_indices = choose_sparse_edge_indices(len(ordered))
        for order_index, (edge_index, _edge) in enumerate(ordered):
            if order_index not in keep_indices:
                skipped.add(edge_index)

    fanin_groups: Dict[Tuple[str, str, str, str], List[Tuple[int, Edge]]] = {}
    for index, edge in enumerate(deduped):
        if index in skipped:
            continue
        src = node_map.get(edge.src)
        dst = node_map.get(edge.dst)
        if src is None or dst is None or src.kind == "anchor" or dst.kind == "anchor":
            continue
        if edge.style in {"solid", "curved"}:
            continue
        if visible_edge_label(edge.label):
            continue
        key = (edge.dst, src.lane, src.column, edge.style)
        fanin_groups.setdefault(key, []).append((index, edge))

    for items in fanin_groups.values():
        if len(items) < 3:
            continue
        ordered = sorted(items, key=lambda item: edge_node_order_key(node_map[item[1].src], lanes, cols))
        keep_indices = choose_sparse_edge_indices(len(ordered))
        for order_index, (edge_index, _edge) in enumerate(ordered):
            if order_index not in keep_indices:
                skipped.add(edge_index)

    broad_fanin_groups: Dict[Tuple[str, str, str], List[Tuple[int, Edge]]] = {}
    for index, edge in enumerate(deduped):
        if index in skipped:
            continue
        src = node_map.get(edge.src)
        dst = node_map.get(edge.dst)
        if src is None or dst is None or src.kind == "anchor" or dst.kind == "anchor":
            continue
        if edge.style in {"solid", "curved"}:
            continue
        if visible_edge_label(edge.label):
            continue
        key = (edge.dst, src.lane, edge.style)
        broad_fanin_groups.setdefault(key, []).append((index, edge))

    for items in broad_fanin_groups.values():
        if len(items) < 5:
            continue
        ordered = sorted(items, key=lambda item: edge_node_order_key(node_map[item[1].src], lanes, cols))
        keep_indices = choose_sparse_edge_indices(len(ordered))
        for order_index, (edge_index, _edge) in enumerate(ordered):
            if order_index not in keep_indices:
                skipped.add(edge_index)

    if len(deduped) >= 18:
        long_edge_groups: Dict[Tuple[str, str], List[Tuple[int, Edge, int, int]]] = {}
        for index, edge in enumerate(deduped):
            if index in skipped:
                continue
            src = node_map.get(edge.src)
            dst = node_map.get(edge.dst)
            if src is None or dst is None or src.kind == "anchor" or dst.kind == "anchor":
                continue
            lane_span = abs(lanes[src.lane] - lanes[dst.lane])
            col_span = abs(cols[src.column] - cols[dst.column])
            if lane_span < 2 and col_span < 4:
                continue
            if edge.style in {"solid", "curved"}:
                continue
            if visible_edge_label(edge.label) and edge.style == "solid":
                continue
            long_edge_groups.setdefault(("src", edge.src), []).append((index, edge, lane_span, col_span))
            long_edge_groups.setdefault(("dst", edge.dst), []).append((index, edge, lane_span, col_span))
        for items in long_edge_groups.values():
            if len(items) < 3:
                continue
            ordered = sorted(
                items,
                key=lambda item: (
                    0 if item[1].style in {"solid", "curved"} else 1,
                    0 if visible_edge_label(item[1].label) else 1,
                    -(item[2] + item[3]),
                    edge_node_order_key(node_map[item[1].dst], lanes, cols),
                ),
            )
            keep_count = 2 if len(items) <= 5 else 3
            keep = set(range(min(keep_count, len(ordered))))
            for order_index, (edge_index, _edge, _lane_span, _col_span) in enumerate(ordered):
                if order_index not in keep:
                    skipped.add(edge_index)

    long_optional_groups: Dict[str, List[Tuple[int, Edge, int, int]]] = {}
    total_long_optional = 0
    for index, edge in enumerate(deduped):
        if index in skipped or edge.style not in {"dashed", "dashed-curved"}:
            continue
        src = node_map.get(edge.src)
        dst = node_map.get(edge.dst)
        if src is None or dst is None or src.kind == "anchor" or dst.kind == "anchor":
            continue
        lane_span = abs(lanes[src.lane] - lanes[dst.lane])
        col_span = abs(cols[src.column] - cols[dst.column])
        if lane_span < 2 and col_span < 4:
            continue
        total_long_optional += 1
        long_optional_groups.setdefault(f"src:{edge.src}", []).append((index, edge, lane_span, col_span))
        long_optional_groups.setdefault(f"dst:{edge.dst}", []).append((index, edge, lane_span, col_span))

    if total_long_optional >= 4 or len(deduped) >= 24:
        for items in long_optional_groups.values():
            if len(items) < 3:
                continue
            ordered = sorted(
                items,
                key=lambda item: (
                    0 if visible_edge_label(item[1].label) else 1,
                    -(item[2] + item[3]),
                    edge_node_order_key(node_map[item[1].dst], lanes, cols),
                ),
            )
            keep_indices = choose_sparse_edge_indices(min(4, len(ordered)))
            for order_index, (edge_index, _edge, _lane_span, _col_span) in enumerate(ordered):
                if order_index not in keep_indices:
                    skipped.add(edge_index)

    if len(deduped) >= 16:
        dashed_fan_groups: Dict[Tuple[str, str], List[Tuple[int, Edge]]] = {}
        for index, edge in enumerate(deduped):
            if index in skipped or edge.style not in {"dashed", "dashed-curved"}:
                continue
            src = node_map.get(edge.src)
            dst = node_map.get(edge.dst)
            if src is None or dst is None or src.kind == "anchor" or dst.kind == "anchor":
                continue
            dashed_fan_groups.setdefault(("src", edge.src), []).append((index, edge))
            dashed_fan_groups.setdefault(("dst", edge.dst), []).append((index, edge))
        for items in dashed_fan_groups.values():
            if len(items) < 4:
                continue
            ordered = sorted(
                items,
                key=lambda item: (
                    edge_node_order_key(node_map[item[1].src], lanes, cols),
                    edge_node_order_key(node_map[item[1].dst], lanes, cols),
                ),
            )
            keep = choose_sparse_edge_indices(len(ordered))
            if len(keep) > 3:
                keep = {0, len(ordered) // 2, len(ordered) - 1}
            for order_index, (edge_index, _edge) in enumerate(ordered):
                if order_index not in keep:
                    skipped.add(edge_index)

    for index, edge in enumerate(deduped):
        if index not in skipped:
            kept.append(edge)
    visible_node_count = sum(1 for node in node_map.values() if node.kind != "anchor")
    edge_budget = max(14, int(visible_node_count * 1.65) + 8)
    if len(kept) > edge_budget:
        source_degree: Dict[str, int] = {}
        target_degree: Dict[str, int] = {}
        for edge in kept:
            source_degree[edge.src] = source_degree.get(edge.src, 0) + 1
            target_degree[edge.dst] = target_degree.get(edge.dst, 0) + 1
        protected = [
            edge for edge in kept
            if edge.style in {"solid", "curved"}
            and (
                visible_edge_label(edge.label)
                or source_degree.get(edge.src, 0) <= 3
                or target_degree.get(edge.dst, 0) <= 3
            )
        ]

        def keep_score(edge: Edge) -> Tuple[float, float, float]:
            src = node_map[edge.src]
            dst = node_map[edge.dst]
            lane_span = abs(lanes[src.lane] - lanes[dst.lane])
            col_span = abs(cols[src.column] - cols[dst.column])
            score = 0.0
            if edge.style in {"solid", "curved"}:
                score += 80.0
            else:
                score -= 26.0
            if visible_edge_label(edge.label):
                score += 18.0
            if lane_span <= 1:
                score += 18.0
            if col_span <= 2:
                score += 14.0
            if source_degree.get(edge.src, 0) >= 4 and (lane_span >= 2 or col_span >= 3):
                score -= 28.0
            if target_degree.get(edge.dst, 0) >= 4 and (lane_span >= 2 or col_span >= 3):
                score -= 28.0
            score -= lane_span * 12.0 + col_span * 5.0
            return score, -float(lane_span + col_span), -float(source_degree.get(edge.src, 0) + target_degree.get(edge.dst, 0))

        protected_keys = {(edge.src, edge.dst, edge.style) for edge in protected}
        ranked = sorted(enumerate(kept), key=lambda item: keep_score(item[1]), reverse=True)
        keep_indices = {
            index for index, edge in enumerate(kept)
            if (edge.src, edge.dst, edge.style) in protected_keys
        }
        for index, _edge in ranked:
            if len(keep_indices) >= edge_budget:
                break
            keep_indices.add(index)
        kept = [edge for index, edge in enumerate(kept) if index in keep_indices]
    return kept


def edge_render_order(edge: Edge, node_map: Dict[str, Node], cols: Dict[str, int], lanes: Dict[str, int]) -> Tuple[int, int, int, int, float]:
    src = node_map.get(edge.src)
    dst = node_map.get(edge.dst)
    if src is None or dst is None:
        return 9, 9, 9, 9, 0.0
    lane_span = abs(lanes[src.lane] - lanes[dst.lane])
    col_span = abs(cols[src.column] - cols[dst.column])
    style_rank = 0 if edge.style in {"solid", "curved"} else 1
    label_rank = 0 if visible_edge_label(edge.label) else 1
    direction_rank = 0 if cols[dst.column] >= cols[src.column] or lanes[dst.lane] >= lanes[src.lane] else 1
    visual_span = lane_span * 3 + col_span
    y = (src.y + src.height / 2 + dst.y + dst.height / 2) / 2
    return style_rank, visual_span, direction_rank, label_rank, y


def should_render_edge_label(
    edge: Edge,
    visible_label: str,
    total_edges: int,
    source_degree: int,
    target_degree: int,
) -> bool:
    if not visible_label:
        return False
    normalized = re.sub(r"\s+", " ", visible_label.strip().lower())
    words = [word for word in normalized.split(" ") if word]
    if edge.style == "solid" and source_degree >= 4:
        return False
    if edge.style == "solid" and target_degree >= 4:
        return False
    if edge.style == "solid" and total_edges >= 14 and len(words) <= 2 and len(normalized) <= 18:
        return False
    return True
