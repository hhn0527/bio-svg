from .edges import *

def render(spec: Spec) -> str:
    if spec.theme not in THEMES:
        raise ValueError(f"Unknown theme: {spec.theme}")
    theme = THEMES[spec.theme]
    layout_info = layout(spec)
    cols = column_lookup(spec)
    lanes = lane_lookup(spec)
    node_map = {node.id: node for node in spec.nodes}

    title_lines = wrap_text_block(spec.title, layout_info.panel_width * 0.7, 24)
    subtitle_lines = wrap_text_block(spec.subtitle, layout_info.panel_width * 0.72, 13)

    outgoing_order: Dict[str, int] = {}
    incoming_order: Dict[str, int] = {}
    edge_paths: List[str] = []
    edge_labels: List[str] = []
    edge_arrows: List[str] = []
    group_overlays: List[str] = []
    occupied_rects: List[Tuple[float, float, float, float]] = []
    occupied_segments: List[Segment] = []

    parts = [
        f'<svg xmlns="http://www.w3.org/2000/svg" version="1.1" width="{layout_info.width}" height="{layout_info.height}" viewBox="0 0 {layout_info.width} {layout_info.height}">',
        f'<rect x="0" y="0" width="{layout_info.width}" height="{layout_info.height}" fill="{theme["page_bg"]}"/>',
        f'<rect x="{layout_info.panel_x}" y="{layout_info.panel_y}" width="{layout_info.panel_width}" height="{layout_info.panel_height}" rx="18" fill="{theme["panel"]}" stroke="{theme["panel_border"]}" stroke-width="1.5"/>',
        f'<rect x="{layout_info.panel_x}" y="{layout_info.panel_y}" width="{layout_info.panel_width}" height="{layout_info.header_height}" rx="18" fill="{theme["header_fill"]}" stroke="{theme["panel_border"]}" stroke-width="1.5"/>',
        f'<rect x="{layout_info.panel_x}" y="{layout_info.panel_y + layout_info.header_height - 18}" width="{layout_info.panel_width}" height="18" fill="{theme["panel"]}"/>',
        multiline_text(title_lines, layout_info.width / 2, layout_info.panel_y + 28, 24, theme["header_text"], "700", 28),
        multiline_text(subtitle_lines, layout_info.width / 2, layout_info.panel_y + 58, 13, theme["header_subtle"], "400", 16),
    ]

    for lane in spec.lanes:
        top = layout_info.lane_tops[lane.id]
        height = layout_info.lane_heights[lane.id]
        lane_left = layout_info.lane_lefts[lane.id]
        lane_width = layout_info.lane_rights[lane.id] - lane_left
        label_left = layout_info.panel_x + 26
        label_top = top + 12
        parts.append(
            f'<rect x="{lane_left:.1f}" y="{top:.1f}" width="{lane_width:.1f}" height="{height:.1f}" rx="16" fill="{theme["lane_fill"]}" stroke="{theme["lane_border"]}" stroke-width="1.2"/>'
        )
        parts.append(
            f'<rect x="{label_left:.1f}" y="{label_top:.1f}" width="{layout_info.lane_label_width - 18:.1f}" height="26" rx="8" fill="{theme["column_fill"]}" stroke="{theme["column_border"]}" stroke-width="1"/>'
        )
        parts.append(
            multiline_text([lane.label], label_left + (layout_info.lane_label_width - 18) / 2, top + 28, 12, theme["ink"], "700", 14)
        )
        occupied_rects.append((label_left - 4, label_top - 4, label_left + layout_info.lane_label_width - 14, label_top + 30))

    if spec.show_columns:
        for column in spec.columns:
            x = layout_info.column_lefts[column.id]
            width = layout_info.column_widths[column.id]
            parts.append(
                f'<rect x="{x:.1f}" y="{layout_info.panel_y + layout_info.header_height - 2:.1f}" width="{width:.1f}" height="28" rx="8" fill="{theme["column_fill"]}" stroke="{theme["column_border"]}" stroke-width="1"/>'
            )
            parts.append(
                multiline_text([column.label], x + width / 2, layout_info.panel_y + layout_info.header_height + 12, 12, theme["ink"], "700", 14)
            )

    for node in spec.nodes:
        if node.kind == "anchor":
            continue
        occupied_rects.append((node.x - 6, node.y - 6, node.x + node.width + 6, node.y + node.height + 6))
    for note in spec.notes:
        occupied_rects.append((note.x - 6, note.y - 6, note.x + note.width + 6, note.y + note.height + 6))

    seen_group_bounds: Dict[Tuple[int, int, int, int], int] = {}
    for group in spec.groups:
        x1, y1, x2, y2 = group_bounds(group, spec, layout_info, cols, lanes)
        rounded_key = (round(x1 / 8), round(y1 / 8), round(x2 / 8), round(y2 / 8))
        duplicate_index = seen_group_bounds.get(rounded_key, 0)
        seen_group_bounds[rounded_key] = duplicate_index + 1
        if duplicate_index:
            inset = min(duplicate_index * 9.0, max(0.0, (x2 - x1 - 120.0) / 2), max(0.0, (y2 - y1 - 84.0) / 2))
            x1 += inset
            y1 += inset
            x2 -= inset
            y2 -= inset
        accent = group.accent or theme["group_border"]
        parts.append(
            f'<rect x="{x1:.1f}" y="{y1:.1f}" width="{x2 - x1:.1f}" height="{y2 - y1:.1f}" rx="16" fill="{theme["group_fill"]}" fill-opacity="0.32" stroke="{accent}" stroke-width="1.6" stroke-dasharray="8 6"/>'
        )
        label_lines = wrap_text_block(group.label, 220, 11)
        badge_width = max(86.0, min(244.0, max(estimate_text_width(line, 11) for line in label_lines) + 18))
        badge_height = 10 + len(label_lines) * 13
        badge_x = x1 + 12
        badge_y = y1 - badge_height / 2 + 2 + duplicate_index * (badge_height + 4)
        group_overlays.append(
            f'<rect x="{badge_x:.1f}" y="{badge_y:.1f}" width="{badge_width:.1f}" height="{badge_height:.1f}" rx="8" fill="{theme["panel"]}" stroke="{accent}" stroke-width="1.2"/>'
        )
        group_overlays.append(
            left_text(label_lines, badge_x + 10, badge_y + 14, 11, accent, "700", 13)
        )
        occupied_rects.append((badge_x - 4, badge_y - 4, badge_x + badge_width + 4, badge_y + badge_height + 4))

    render_edges = simplify_edges(spec.edges, node_map, cols, lanes)
    source_degree: Dict[str, int] = {}
    target_degree: Dict[str, int] = {}
    for edge in render_edges:
        source_degree[edge.src] = source_degree.get(edge.src, 0) + 1
        target_degree[edge.dst] = target_degree.get(edge.dst, 0) + 1
    render_edges = sorted(render_edges, key=lambda item: edge_render_order(item, node_map, cols, lanes))

    for edge in render_edges:
        if edge.src not in node_map or edge.dst not in node_map:
            raise ValueError(f"Unknown edge endpoint: {edge.src} -> {edge.dst}")
        src = node_map[edge.src]
        dst = node_map[edge.dst]
        src_index = outgoing_order.get(edge.src, 0)
        dst_index = incoming_order.get(edge.dst, 0)
        outgoing_order[edge.src] = src_index + 1
        incoming_order[edge.dst] = dst_index + 1
        candidate_routes = [
            route_edge(
                src,
                dst,
                src_index,
                dst_index,
                layout_info,
                lanes,
                edge.style,
            )
        ]
        curved_style = "dashed-curved" if edge.style in {"dashed", "dashed-curved"} else "curved"
        if edge.style != curved_style:
            candidate_routes.append(
                route_edge(
                    src,
                    dst,
                    src_index,
                    dst_index,
                    layout_info,
                    lanes,
                    curved_style,
                )
            )
        candidate_routes.append(corridor_edge_path(src, dst, src_index, dst_index, layout_info, lanes))
        for corridor_side in ("right", "left"):
            for offset_multiplier in (0.55, 1.25, 1.85):
                candidate_routes.append(
                    corridor_edge_path(
                        src,
                        dst,
                        src_index,
                        dst_index,
                        layout_info,
                        lanes,
                        side_override=corridor_side,
                        offset_multiplier=offset_multiplier,
                    )
                )
        for bus_side in ("above", "below"):
            for offset_multiplier in (0.75, 1.35, 2.05):
                candidate_routes.append(
                    vertical_bus_edge_path(
                        src,
                        dst,
                        src_index,
                        dst_index,
                        layout_info,
                        side=bus_side,
                        offset_multiplier=offset_multiplier,
                    )
                )

        unique_routes = []
        seen_route_paths: Set[str] = set()
        for route in candidate_routes:
            route_key = route[0]
            if route_key in seen_route_paths:
                continue
            seen_route_paths.add(route_key)
            unique_routes.append(route)
        candidate_routes = unique_routes

        def route_score(route) -> Tuple[int, int, float, float, int, float]:
            _path_data, _label_anchor, _arrow_start, _arrow_end, _label_direction, _segments = route
            rect_hits = path_rect_collision_count(_segments, occupied_rects, _arrow_start, _arrow_end)
            edge_hits = segment_intersection_count(_segments, occupied_segments)
            proximity = segment_proximity_score(_segments, occupied_segments)
            backtrack = route_backtrack_penalty(src, dst, cols, lanes, _segments, _arrow_start, _arrow_end)
            bend_count = max(0, len(_segments) - 1)
            total_len = sum(math.hypot(end[0] - start[0], end[1] - start[1]) for start, end in _segments)
            return rect_hits, edge_hits, proximity, backtrack, bend_count, total_len

        path_data, label_anchor, arrow_start, arrow_end, label_direction, edge_segments = min(candidate_routes, key=route_score)
        visible_label = visible_edge_label(edge.label)
        collisions = path_rect_collision_count(edge_segments, occupied_rects, arrow_start, arrow_end)
        if edge.style in {"dashed", "dashed-curved"} and len(render_edges) >= 12 and collisions >= 2:
            continue
        proximity = segment_proximity_score(edge_segments, occupied_segments)
        if (
            not visible_label
            and edge.style in {"dashed", "dashed-curved"}
            and len(render_edges) >= 16
            and proximity > 90.0
            and (source_degree.get(edge.src, 0) >= 3 or target_degree.get(edge.dst, 0) >= 3)
        ):
            continue
        if (
            not visible_label
            and edge.style in {"dashed", "dashed-curved"}
            and len(render_edges) >= 24
            and (source_degree.get(edge.src, 0) >= 3 or target_degree.get(edge.dst, 0) >= 3)
            and collisions >= 3
        ):
            continue
        dash = ' stroke-dasharray="8 5"' if edge.style in {"dashed", "dashed-curved"} else ""
        edge_paths.append(
            f'<path d="{path_data}" fill="none" stroke="{theme["line"]}" stroke-width="2.0" stroke-linecap="round" stroke-linejoin="round"{dash}/>'
        )
        edge_arrows.append(
            f'<polygon points="{arrow_head(arrow_start, arrow_end)}" fill="{theme["line"]}"/>'
        )
        if should_render_edge_label(
            edge,
            visible_label,
            len(render_edges),
            source_degree.get(edge.src, 0),
            target_degree.get(edge.dst, 0),
        ):
            label_lines = wrap_text_block(visible_label, 112, 10)
            label_width = max(54.0, min(150.0, max(estimate_text_width(line, 10) for line in label_lines) + 14))
            label_height = 8 + len(label_lines) * 13
            label_position = place_edge_label(
                label_anchor,
                label_direction,
                label_width,
                label_height,
                occupied_rects,
                occupied_segments + edge_segments,
                layout_info,
            )
            if label_position is not None:
                label_x, label_y = label_position
                edge_labels.append(
                    f'<rect x="{label_x:.1f}" y="{label_y:.1f}" width="{label_width:.1f}" height="{label_height:.1f}" rx="7" fill="{theme["panel"]}" stroke="{theme["panel_border"]}" stroke-width="1"/>'
                )
                edge_labels.append(
                    multiline_text(label_lines, label_x + label_width / 2, label_y + label_height / 2 + 1, 10, theme["muted"], "600", 13)
                )
                occupied_rects.append((label_x - 2, label_y - 2, label_x + label_width + 2, label_y + label_height + 2))
        occupied_segments.extend(edge_segments)
        occupied_rects.append((arrow_end[0] - 10, arrow_end[1] - 10, arrow_end[0] + 10, arrow_end[1] + 10))

    parts.extend(edge_paths)

    for node in spec.nodes:
        if node.kind == "anchor":
            continue
        fill, stroke = node_colors(theme, node.kind)
        if node.kind == "decision":
            parts.append(
                f'<polygon points="{diamond_points(node)}" fill="{fill}" stroke="{stroke}" stroke-width="2"/>'
            )
            parts.append(
                f'<polygon points="{diamond_points(node, 8)}" fill="none" stroke="{stroke}" stroke-width="1" opacity="0.25"/>'
            )
        else:
            radius = node_corner_radius(node)
            inner_radius = max(8.0, radius - 4.0)
            parts.append(
                f'<rect x="{node.x:.1f}" y="{node.y:.1f}" width="{node.width:.1f}" height="{node.height:.1f}" rx="{radius:.1f}" fill="{fill}" stroke="{stroke}" stroke-width="2"/>'
            )
            parts.append(
                f'<rect x="{node.x + 7:.1f}" y="{node.y + 7:.1f}" width="{node.width - 14:.1f}" height="{node.height - 14:.1f}" rx="{inner_radius:.1f}" fill="none" stroke="{stroke}" stroke-width="1" opacity="0.18"/>'
            )
        label_height = 15 + max(0, len(node.label_lines) - 1) * 18
        meta_height = (12 + max(0, len(node.meta_lines) - 1) * 14) if node.meta_lines else 0
        gap = 8 if node.meta_lines else 0
        content_height = label_height + gap + meta_height
        content_top = node.y + max(12.0, (node.height - content_height) / 2)
        parts.append(
            multiline_text_top(node.label_lines, node.x + node.width / 2, content_top, 15, theme["ink"], "700", 18)
        )
        if node.meta_lines:
            meta_top = content_top + label_height + gap
            parts.append(
                multiline_text_top(node.meta_lines, node.x + node.width / 2, meta_top, 12, theme["muted"], "400", 14)
            )

    for note in spec.notes:
        parts.append(
            f'<rect x="{note.x:.1f}" y="{note.y:.1f}" width="{note.width:.1f}" height="{note.height:.1f}" rx="12" fill="{theme["note_fill"]}" stroke="{theme["note_border"]}" stroke-width="1.5"/>'
        )
        parts.append(
            left_text(note.lines, note.x + 12, note.y + 18, 12, theme["ink"], "400", 16)
        )

    parts.extend(group_overlays)
    parts.extend(edge_labels)
    parts.extend(edge_arrows)

    parts.append("</svg>")
    return "\n".join(parts)
