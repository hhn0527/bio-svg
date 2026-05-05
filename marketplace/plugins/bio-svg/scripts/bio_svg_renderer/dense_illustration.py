from __future__ import annotations

import html
from typing import Dict, List, Optional, Sequence, Tuple

from .core import limit_lines_with_ellipsis, wrap_text_block
from .edges import left_text, multiline_text


def _text(value: object, fallback: str = "") -> str:
    text = str(value or "").strip()
    return text or fallback


def _attr(item: object, name: str, fallback: object = "") -> object:
    if isinstance(item, dict):
        return item.get(name, fallback)
    return getattr(item, name, fallback)


def _nodes(group: object) -> List[object]:
    return list(_attr(group, "nodes", []) or [])


def _all_nodes(groups: Sequence[object]) -> List[object]:
    nodes: List[object] = []
    for group in groups:
        nodes.extend(_nodes(group))
    return nodes


def _node_id(node: object) -> str:
    return _text(_attr(node, "id"))


def _group_id(group: object) -> str:
    return _text(_attr(group, "id"))


def _bbox(groups: Sequence[object], pad: float = 0.0) -> Optional[Tuple[float, float, float, float]]:
    placed = [group for group in groups if float(_attr(group, "width", 0.0) or 0.0) > 0 and float(_attr(group, "height", 0.0) or 0.0) > 0]
    if not placed:
        return None
    x = min(float(_attr(group, "x")) for group in placed) - pad
    y = min(float(_attr(group, "y")) for group in placed) - pad
    right = max(float(_attr(group, "x")) + float(_attr(group, "width")) for group in placed) + pad
    bottom = max(float(_attr(group, "y")) + float(_attr(group, "height")) for group in placed) + pad
    return x, y, right, bottom


def _node_center(node: object) -> Tuple[float, float]:
    return (
        float(_attr(node, "x")) + float(_attr(node, "width")) / 2,
        float(_attr(node, "y")) + float(_attr(node, "height")) / 2,
    )


def _group_center(group: object) -> Tuple[float, float]:
    return (
        float(_attr(group, "x")) + float(_attr(group, "width")) / 2,
        float(_attr(group, "y")) + float(_attr(group, "height")) / 2,
    )


def _find_node(groups: Sequence[object], node_id: str) -> Optional[object]:
    for node in _all_nodes(groups):
        if _node_id(node) == node_id:
            return node
    return None


def _groups_by_role(groups: Sequence[object], scene_plan: Dict[str, object]) -> Dict[str, List[object]]:
    roles = scene_plan.get("group_roles", {})
    result: Dict[str, List[object]] = {}
    for group in groups:
        role = str(roles.get(_group_id(group), "prep-zone")) if isinstance(roles, dict) else "prep-zone"
        result.setdefault(role, []).append(group)
    return result


def render_scientific_illustration_defs(parts: List[str], intensity: str = "paper") -> None:
    panel_opacity = "0.72" if intensity == "paper" else "0.58" if intensity == "minimal" else "0.86"
    parts.append(
        f'''<defs>
  <linearGradient id="sciWarmPanel" x1="0" y1="0" x2="1" y2="1">
    <stop offset="0%" stop-color="#fff3da"/>
    <stop offset="100%" stop-color="#ffffff"/>
  </linearGradient>
  <linearGradient id="sciCoolPanel" x1="0" y1="0" x2="1" y2="1">
    <stop offset="0%" stop-color="#e7f3ff"/>
    <stop offset="100%" stop-color="#ffffff"/>
  </linearGradient>
  <linearGradient id="sciMethodPanel" x1="0" y1="0" x2="1" y2="1">
    <stop offset="0%" stop-color="#eee8ff"/>
    <stop offset="100%" stop-color="#ffffff"/>
  </linearGradient>
  <linearGradient id="sciResultPanel" x1="0" y1="0" x2="1" y2="1">
    <stop offset="0%" stop-color="#ffe8e5"/>
    <stop offset="100%" stop-color="#ffffff"/>
  </linearGradient>
  <radialGradient id="sciHeroGlow" cx="48%" cy="42%" r="70%">
    <stop offset="0%" stop-color="#ffffff" stop-opacity="0.96"/>
    <stop offset="54%" stop-color="#dff0ff" stop-opacity="{panel_opacity}"/>
    <stop offset="100%" stop-color="#f2edff" stop-opacity="0.24"/>
  </radialGradient>
  <pattern id="sciFineDots" width="18" height="18" patternUnits="userSpaceOnUse">
    <circle cx="3" cy="4" r="0.7" fill="#6f8fb1" opacity="0.20"/>
    <circle cx="12" cy="13" r="0.6" fill="#b77873" opacity="0.17"/>
  </pattern>
</defs>'''
    )


def _role_paint(role: str) -> Tuple[str, str, str]:
    if role == "sample-rail":
        return "url(#sciCoolPanel)", "#77a9d7", "#2f78b7"
    if role == "method-cluster":
        return "url(#sciMethodPanel)", "#9b83d6", "#6b55ba"
    if role in {"result-panel", "validation-panel"}:
        return "url(#sciResultPanel)", "#d28c86", "#b65050"
    if role == "output-terminal":
        return "url(#sciWarmPanel)", "#d7a94f", "#a97418"
    return "url(#sciCoolPanel)", "#7dbb91", "#2c8a57"


def _append_soft_ribbon(parts: List[str], start: Tuple[float, float], end: Tuple[float, float], color: str, motif: str = "soft-ribbon") -> None:
    dx = end[0] - start[0]
    c1 = (start[0] + dx * 0.38, start[1] - 48.0)
    c2 = (end[0] - dx * 0.30, end[1] + 44.0)
    parts.append(
        f'<path data-motif="{motif}" d="M {start[0]:.1f},{start[1]:.1f} C {c1[0]:.1f},{c1[1]:.1f} {c2[0]:.1f},{c2[1]:.1f} {end[0]:.1f},{end[1]:.1f}" '
        f'fill="none" stroke="{color}" stroke-width="11" stroke-opacity="0.10" stroke-linecap="round"/>'
    )
    line_c1 = (c1[0], c1[1] - 0.4)
    line_c2 = (c2[0], c2[1] + 0.4)
    parts.append(
        f'<path data-motif="{motif}-line" d="M {start[0]:.1f},{start[1]:.1f} C {line_c1[0]:.1f},{line_c1[1]:.1f} {line_c2[0]:.1f},{line_c2[1]:.1f} {end[0]:.1f},{end[1]:.1f}" '
        f'fill="none" stroke="{color}" stroke-width="1.0" stroke-opacity="0.34" stroke-linecap="round" stroke-dasharray="7 6"/>'
    )


def _render_panel_halos(parts: List[str], groups: Sequence[object], scene_plan: Dict[str, object]) -> None:
    roles = scene_plan.get("group_roles", {})
    boldness = str(scene_plan.get("boldness") or "balanced")
    for group in groups:
        role = str(roles.get(_group_id(group), "prep-zone")) if isinstance(roles, dict) else "prep-zone"
        fill, stroke, accent = _role_paint(role)
        pad_x = 12.0 if boldness != "logic" else 8.0
        pad_y = 12.0 if boldness != "logic" else 9.0
        x = float(_attr(group, "x")) - pad_x
        y = float(_attr(group, "y")) - pad_y
        width = float(_attr(group, "width")) + pad_x * 2
        height = float(_attr(group, "height")) + pad_y * 2
        if boldness == "logic":
            fill_opacity = 0.30
            stroke_opacity = 0.34
        elif role in {"result-panel", "validation-panel", "output-terminal"}:
            fill_opacity = 0.30
            stroke_opacity = 0.30
        elif role == "method-cluster":
            fill_opacity = 0.24
            stroke_opacity = 0.26
        else:
            fill_opacity = 0.18
            stroke_opacity = 0.22
        parts.append(
            f'<rect data-motif="scene-panel-halo panel-island" data-scene-role="{html.escape(role)}" x="{x:.1f}" y="{y:.1f}" width="{width:.1f}" height="{height:.1f}" rx="16" '
            f'fill="{fill}" fill-opacity="{fill_opacity:.2f}" stroke="{stroke}" stroke-width="0.8" stroke-opacity="{stroke_opacity:.2f}" filter="url(#denseSoftShadow)"/>'
        )
        if role in {"result-panel", "validation-panel", "output-terminal"}:
            parts.append(
                f'<path data-motif="annotation-bracket" d="M {x + width + 5:.1f},{y + 16:.1f} L {x + width + 15:.1f},{y + 16:.1f} '
                f'L {x + width + 15:.1f},{y + height - 14:.1f} L {x + width + 5:.1f},{y + height - 14:.1f}" '
                f'fill="none" stroke="{accent}" stroke-width="1.0" stroke-opacity="0.45"/>'
            )


def _render_sample_strip(parts: List[str], groups: Sequence[object], scene_plan: Dict[str, object]) -> None:
    for group in _groups_by_role(groups, scene_plan).get("sample-rail", []):
        x = float(_attr(group, "x")) + 10.0
        y = float(_attr(group, "y")) + float(_attr(group, "height")) - 18.0
        width = min(float(_attr(group, "width")) - 20.0, 150.0)
        if width < 60:
            continue
        parts.append(
            f'<rect data-motif="sample-strip" x="{x:.1f}" y="{y:.1f}" width="{width:.1f}" height="7" rx="3.5" fill="#ffffff" fill-opacity="0.75" stroke="#75a9d6" stroke-width="0.5"/>'
        )
        for index in range(8):
            cx = x + 9.0 + index * max(8.0, (width - 18.0) / 7)
            color = ["#75a9d6", "#7dbb91", "#9b83d6", "#d8ae57"][index % 4]
            parts.append(f'<circle data-motif="sample-strip-dot" cx="{cx:.1f}" cy="{y + 3.5:.1f}" r="2.3" fill="{color}" fill-opacity="0.74"/>')


def _render_matrix_hero(parts: List[str], x: float, y: float, width: float, height: float) -> None:
    cell_w = width / 9.0
    cell_h = height / 7.0
    palette = ["#75a9d6", "#7dbb91", "#9b83d6", "#d8ae57", "#d28c86"]
    for row in range(7):
        for col in range(9):
            opacity = 0.22 + ((row * 3 + col * 5) % 7) * 0.075
            parts.append(
                f'<rect data-motif="micro-heatmap" x="{x + col * cell_w:.1f}" y="{y + row * cell_h:.1f}" width="{cell_w - 1.2:.1f}" height="{cell_h - 1.2:.1f}" '
                f'fill="{palette[(row + col) % len(palette)]}" fill-opacity="{opacity:.2f}" rx="1.2"/>'
            )


def _render_cell_hero(parts: List[str], x: float, y: float, width: float, height: float) -> None:
    centers = [(0.18, 0.30), (0.32, 0.58), (0.48, 0.36), (0.62, 0.64), (0.78, 0.42), (0.42, 0.78), (0.70, 0.22)]
    colors = ["#75a9d6", "#7dbb91", "#9b83d6", "#d8ae57", "#d28c86"]
    for index, (px, py) in enumerate(centers):
        r = 8.0 + (index % 3) * 3.0
        cx = x + px * width
        cy = y + py * height
        parts.append(f'<circle data-motif="dot-panel cell-dot" cx="{cx:.1f}" cy="{cy:.1f}" r="{r:.1f}" fill="{colors[index % len(colors)]}" fill-opacity="0.42" stroke="#ffffff" stroke-width="1.2"/>')
        parts.append(f'<circle data-motif="dot-panel cell-core" cx="{cx:.1f}" cy="{cy:.1f}" r="{max(2.6, r * 0.32):.1f}" fill="#ffffff" fill-opacity="0.72"/>')


def _render_network_hero(parts: List[str], x: float, y: float, width: float, height: float) -> None:
    points = [(0.16, 0.40), (0.34, 0.22), (0.42, 0.68), (0.60, 0.38), (0.78, 0.24), (0.84, 0.66)]
    coords = [(x + px * width, y + py * height) for px, py in points]
    for src, dst in [(0, 1), (0, 2), (1, 3), (2, 3), (3, 4), (3, 5), (4, 5)]:
        a = coords[src]
        b = coords[dst]
        parts.append(f'<path data-motif="network-hero-edge" d="M {a[0]:.1f},{a[1]:.1f} L {b[0]:.1f},{b[1]:.1f}" stroke="#60718a" stroke-width="1.1" stroke-opacity="0.38"/>')
    for index, (cx, cy) in enumerate(coords):
        color = ["#75a9d6", "#7dbb91", "#9b83d6", "#d8ae57", "#d28c86"][index % 5]
        parts.append(f'<circle data-motif="network-hero-node dot-panel" cx="{cx:.1f}" cy="{cy:.1f}" r="8.0" fill="{color}" fill-opacity="0.55" stroke="#ffffff" stroke-width="1.0"/>')


def _render_assay_board_hero(parts: List[str], x: float, y: float, width: float, height: float) -> None:
    card_w = width * 0.42
    card_h = height * 0.34
    cards = [(0.04, 0.08, "#e7f3ff"), (0.52, 0.20, "#eee8ff"), (0.25, 0.58, "#ffe8e5")]
    for index, (px, py, fill) in enumerate(cards):
        cx = x + px * width
        cy = y + py * height
        parts.append(f'<rect data-motif="assay-board-hero layered-card document-stack" x="{cx:.1f}" y="{cy:.1f}" width="{card_w:.1f}" height="{card_h:.1f}" rx="8" fill="{fill}" fill-opacity="0.76" stroke="#91a3bb" stroke-width="0.8"/>')
        for row in range(3):
            parts.append(f'<path data-motif="mini-curve" d="M {cx + 12:.1f},{cy + 12 + row * 9:.1f} C {cx + 30:.1f},{cy + 4 + row * 11:.1f} {cx + 48:.1f},{cy + 22 + row * 5:.1f} {cx + card_w - 12:.1f},{cy + 12 + row * 8:.1f}" fill="none" stroke="#60718a" stroke-width="0.8" stroke-opacity="0.45"/>')


def _render_hero_object(parts: List[str], groups: Sequence[object], scene_plan: Dict[str, object]) -> None:
    hero = _find_node(groups, str(scene_plan.get("hero_node_id") or ""))
    bbox = _bbox(groups, 0)
    if hero is None:
        if not bbox:
            return
        cx = (bbox[0] + bbox[2]) / 2
        cy = (bbox[1] + bbox[3]) / 2
    else:
        cx, cy = _node_center(hero)
    glyph = str(scene_plan.get("hero_glyph") or "assay-board-hero")
    boldness = str(scene_plan.get("boldness") or "balanced")
    if bbox:
        composition_width = max(640.0, bbox[2] - bbox[0])
        composition_height = max(360.0, bbox[3] - bbox[1])
    else:
        composition_width = 980.0
        composition_height = 560.0
    if boldness == "logic":
        width = min(260.0, max(190.0, composition_width * 0.22))
    elif boldness == "illustrative":
        width = min(520.0, max(380.0, composition_width * 0.34))
    else:
        width = min(440.0, max(320.0, composition_width * 0.29))
    height = min(280.0 if boldness != "logic" else 170.0, max(150.0, composition_height * (0.26 if boldness == "logic" else 0.42)))
    x = cx - width / 2
    y = cy - height / 2 - 4.0
    parts.append(
        f'<g data-motif="hero-object {html.escape(glyph)}" filter="url(#denseSoftShadow)">'
        f'<ellipse data-motif="hero-object-glow" cx="{cx:.1f}" cy="{cy:.1f}" rx="{width * 0.62:.1f}" ry="{height * 0.55:.1f}" fill="url(#sciHeroGlow)" stroke="#91a3bb" stroke-width="0.8" stroke-opacity="0.30"/>'
    )
    if glyph == "matrix-hero":
        _render_matrix_hero(parts, x + 28, y + 24, width - 56, height - 48)
    elif glyph == "cell-cluster-hero":
        _render_cell_hero(parts, x + 18, y + 16, width - 36, height - 32)
    elif glyph == "network-hero":
        _render_network_hero(parts, x + 20, y + 18, width - 40, height - 36)
    else:
        _render_assay_board_hero(parts, x + 12, y + 10, width - 24, height - 20)
    parts.append("</g>")


def _render_role_ribbons(parts: List[str], groups: Sequence[object], scene_plan: Dict[str, object]) -> None:
    roles = _groups_by_role(groups, scene_plan)
    hero = _find_node(groups, str(scene_plan.get("hero_node_id") or ""))
    if hero is not None:
        hero_center = _node_center(hero)
    else:
        bbox = _bbox(groups, 0)
        if not bbox:
            return
        hero_center = ((bbox[0] + bbox[2]) / 2, (bbox[1] + bbox[3]) / 2)
    for group in roles.get("sample-rail", [])[:2]:
        _append_soft_ribbon(parts, _group_center(group), hero_center, "#3c7fb1")
    for group in (roles.get("result-panel", []) + roles.get("output-terminal", []))[:3]:
        _append_soft_ribbon(parts, hero_center, _group_center(group), "#b65050")
    for group in roles.get("method-cluster", [])[:2]:
        _append_soft_ribbon(parts, hero_center, _group_center(group), "#6b55ba", "method-soft-ribbon")


def render_scientific_scene_backdrop(
    parts: List[str],
    groups: Sequence[object],
    palette: Dict[str, str],
    scene_plan: Dict[str, object],
    intensity: str,
    width: int,
    height: int,
) -> None:
    parts.append(f'<rect data-motif="scientific-fine-dots" x="0" y="0" width="{width}" height="{height}" fill="url(#sciFineDots)" opacity="0.36"/>')
    bbox = _bbox(groups, 18.0)
    if bbox:
        x, y, right, bottom = bbox
        parts.append(
            f'<path data-motif="scene-composition-field" d="M {x + 36:.1f},{y:.1f} L {right - 28:.1f},{y + 10:.1f} '
            f'Q {right + 10:.1f},{y + 18:.1f} {right:.1f},{y + 54:.1f} L {right - 14:.1f},{bottom - 28:.1f} '
            f'Q {right - 24:.1f},{bottom + 10:.1f} {right - 70:.1f},{bottom:.1f} L {x + 44:.1f},{bottom - 6:.1f} '
            f'Q {x - 14:.1f},{bottom - 14:.1f} {x:.1f},{bottom - 62:.1f} L {x + 8:.1f},{y + 36:.1f} '
            f'Q {x + 12:.1f},{y + 4:.1f} {x + 36:.1f},{y:.1f} Z" fill="#f4f8ff" fill-opacity="0.44" '
            f'stroke="#cbd8eb" stroke-width="0.8" stroke-dasharray="10 8"/>'
        )
    _render_panel_halos(parts, groups, scene_plan)
    _render_role_ribbons(parts, groups, scene_plan)
    _render_hero_object(parts, groups, scene_plan)
    _render_sample_strip(parts, groups, scene_plan)


def _render_micro_result_panel(parts: List[str], group: object, role: str, index: int) -> None:
    _fill, stroke, accent = _role_paint(role)
    if role in {"result-panel", "validation-panel"}:
        panel_w = min(128.0, max(88.0, float(_attr(group, "width")) * 0.42))
        panel_h = 56.0
    else:
        panel_w = min(112.0, max(78.0, float(_attr(group, "width")) * 0.36))
        panel_h = 44.0
    x = float(_attr(group, "x")) + float(_attr(group, "width")) - panel_w - 12.0
    y = float(_attr(group, "y")) + 28.0 + index * 8.0
    if float(_attr(group, "width")) < panel_w + 32 or float(_attr(group, "height")) < panel_h + 34:
        return
    parts.append(
        f'<rect data-motif="result-panel graphical-result-card callout-inset" x="{x:.1f}" y="{y:.1f}" width="{panel_w:.1f}" height="{panel_h:.1f}" rx="8" '
        f'fill="#ffffff" fill-opacity="0.82" stroke="{stroke}" stroke-width="0.7" filter="url(#denseNodeShadow)"/>'
    )
    if role == "output-terminal":
        for bar, h in enumerate([7.0, 15.0, 11.0, 20.0, 13.0]):
            parts.append(f'<rect data-motif="tiny-barplot" x="{x + 10 + bar * 10:.1f}" y="{y + 29 - h:.1f}" width="5.2" height="{h:.1f}" rx="1.4" fill="{accent}" fill-opacity="0.56"/>')
    elif role == "result-panel":
        parts.append(f'<path data-motif="mini-curve" d="M {x + 10:.1f},{y + 31:.1f} C {x + 24:.1f},{y + 12:.1f} {x + 39:.1f},{y + 37:.1f} {x + 54:.1f},{y + 19:.1f} S {x + 72:.1f},{y + 22:.1f} {x + 77:.1f},{y + 12:.1f}" fill="none" stroke="{accent}" stroke-width="1.4" stroke-opacity="0.62"/>')
        for dot, yy in enumerate([28, 18, 25, 14]):
            parts.append(f'<circle data-motif="dot-panel" cx="{x + 18 + dot * 16:.1f}" cy="{y + yy:.1f}" r="2.5" fill="{accent}" fill-opacity="0.62"/>')
    else:
        for row in range(4):
            for col in range(6):
                opacity = 0.20 + ((row + col) % 4) * 0.11
                parts.append(f'<rect data-motif="micro-heatmap" x="{x + 10 + col * 10:.1f}" y="{y + 9 + row * 7:.1f}" width="7" height="4.8" rx="1" fill="{accent}" fill-opacity="{opacity:.2f}"/>')


def _render_compression_inset(parts: List[str], group: object, compressed: Dict[str, object], role: str) -> None:
    labels = [str(item) for item in compressed.get("compressed_labels", [])[:4]]
    count = int(compressed.get("compressed_count") or len(labels))
    if not labels:
        return
    _fill, stroke, accent = _role_paint(role)
    panel_w = min(188.0, max(112.0, float(_attr(group, "width")) * 0.54))
    panel_h = 32.0 + min(4, len(labels)) * 12.0
    x = float(_attr(group, "x")) + 12.0
    y = float(_attr(group, "y")) + float(_attr(group, "height")) + 6.0
    if role in {"result-panel", "output-terminal"}:
        x = float(_attr(group, "x")) + float(_attr(group, "width")) - panel_w - 12.0
        y = float(_attr(group, "y")) + float(_attr(group, "height")) - panel_h - 10.0
    elif role == "validation-panel":
        x = float(_attr(group, "x")) + float(_attr(group, "width")) + 8.0
        y = float(_attr(group, "y")) + 28.0
    elif role == "prep-zone" and float(_attr(group, "height")) > panel_h + 130:
        x = float(_attr(group, "x")) + float(_attr(group, "width")) - panel_w - 12.0
        y = float(_attr(group, "y")) + float(_attr(group, "height")) - panel_h - 12.0
    parts.append(
        f'<g data-motif="callout-inset compressed-cluster" data-compressed-count="{count}">'
        f'<rect x="{x:.1f}" y="{y:.1f}" width="{panel_w:.1f}" height="{panel_h:.1f}" rx="8" fill="#ffffff" fill-opacity="0.88" stroke="{stroke}" stroke-width="0.7" filter="url(#denseNodeShadow)"/>'
        f'<path data-motif="annotation-bracket" d="M {x + 10:.1f},{y + 20:.1f} L {x + panel_w - 10:.1f},{y + 20:.1f}" stroke="{accent}" stroke-width="1.1" stroke-opacity="0.52"/>'
    )
    title = f"+{count} compressed steps"
    parts.append(left_text([title], x + 10, y + 15, 8, accent, "600", 9))
    lines = limit_lines_with_ellipsis(wrap_text_block("; ".join(labels), panel_w - 20, 7), 3, panel_w - 20, 7)
    parts.append(left_text(lines, x + 10, y + 33, 7, "#657085", "400", 10))
    parts.append("</g>")


def render_scientific_scene_overlays(
    parts: List[str],
    groups: Sequence[object],
    palette: Dict[str, str],
    scene_plan: Dict[str, object],
    intensity: str,
) -> None:
    roles = scene_plan.get("group_roles", {})
    compression_by_group = {
        str(item.get("group")): item
        for item in scene_plan.get("visual_compression_map", [])
        if isinstance(item, dict)
    }
    for index, group in enumerate(groups):
        gid = _group_id(group)
        role = str(roles.get(gid, "prep-zone")) if isinstance(roles, dict) else "prep-zone"
        if role in {"result-panel", "validation-panel", "output-terminal"}:
            _render_micro_result_panel(parts, group, role, index % 2)
        if gid in compression_by_group:
            _render_compression_inset(parts, group, compression_by_group[gid], role)
    family = str(scene_plan.get("family") or "")
    label = family.replace("-", " ")
    if label:
        bbox = _bbox(groups, 0)
        if bbox:
            x, y, _right, _bottom = bbox
            parts.append(multiline_text([label], x + 86, max(54.0, y - 15), 8, "#69768a", "500", 9))
            legend_x = max(x + 18.0, _right - 178.0)
            legend_y = max(58.0, y - 18.0)
            parts.append(
                f'<g data-motif="mini-legend graphical-abstract-legend">'
                f'<rect x="{legend_x:.1f}" y="{legend_y:.1f}" width="160" height="28" rx="8" fill="#ffffff" fill-opacity="0.72" stroke="#cbd8eb" stroke-width="0.6"/>'
            )
            for index, (name, color) in enumerate([("samples", "#3c7fb1"), ("methods", "#6b55ba"), ("results", "#b65050")]):
                cx = legend_x + 12 + index * 51
                parts.append(f'<circle cx="{cx:.1f}" cy="{legend_y + 14:.1f}" r="3.0" fill="{color}" fill-opacity="0.68"/>')
                parts.append(left_text([name], cx + 6, legend_y + 16, 6.5, "#69768a", "500", 7))
            parts.append("</g>")
