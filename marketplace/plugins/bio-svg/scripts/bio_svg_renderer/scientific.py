from .semantic import *
from .scientific_layout import choose_scientific_layout_family


def figure_body(raw: Dict[str, Any]) -> Dict[str, Any]:
    body = raw.get("figure_spec")
    return body if isinstance(body, dict) else raw


def figure_items(value: object) -> List[Dict[str, Any]]:
    return semantic_items(value)


def figure_id(item: Dict[str, Any], fallback: str) -> str:
    return semantic_item_id(item, fallback)


def figure_label(item: Dict[str, Any], fallback: str = "") -> str:
    return module_item_label(item, fallback)


def figure_meta(item: Dict[str, Any]) -> str:
    methods = semantic_methods_text(item)
    meta = module_item_meta(item)
    if meta and methods:
        return f"{meta} - {methods}"
    return meta or methods


def figure_role(item: Dict[str, Any], fallback: str = "process") -> str:
    role = str(item.get("role") or item.get("kind") or item.get("type") or fallback).strip().lower()
    if role in {"report", "terminal"}:
        return "output"
    if role in {"object", "shared", "matrix", "hub"}:
        return "bundle"
    if role in {"mode", "branch"}:
        return "decision"
    return role if role in KIND_STYLE else fallback


def figure_region(raw: Dict[str, Any], *names: str) -> List[Dict[str, Any]]:
    for name in names:
        value = raw.get(name)
        if value:
            if isinstance(value, dict):
                nodes = value.get("nodes") or value.get("items")
                if nodes:
                    return figure_items(nodes)
                return [value]
            return figure_items(value)
    return []


def figure_region_node(raw: Dict[str, Any], name: str, fallback: Dict[str, Any]) -> Dict[str, Any]:
    value = raw.get(name)
    if isinstance(value, dict):
        return value
    return fallback


def figure_outputs(raw: Dict[str, Any]) -> List[Dict[str, Any]]:
    outputs = figure_items(raw.get("outputs") or raw.get("deliverables"))
    if not outputs:
        outputs = [
            {"id": "tables", "label": "Result Tables", "kind": "output"},
            {"id": "figures", "label": "Figures", "kind": "output"},
            {"id": "reports", "label": "Reports", "kind": "output"},
        ]
    return outputs[:5]


def figure_collect_nodes(raw: Dict[str, Any]) -> Dict[str, List[Dict[str, Any]]]:
    visible = figure_items(raw.get("visual_nodes") or raw.get("visible_nodes") or raw.get("nodes"))
    input_nodes = figure_region(raw, "input_qc", "inputs", "input_nodes")
    mode_nodes = figure_region(raw, "mode_panels", "modes", "alternative_modes")
    side_nodes = figure_region(raw, "side_branches", "sidecars", "side_nodes")
    core_nodes = figure_region(raw, "core_analysis", "core_nodes", "analysis_modules")
    shared = figure_region_node(
        raw,
        "shared_intermediate",
        {"id": "shared-object", "label": "Shared Analysis Object", "kind": "bundle"},
    )
    outputs = figure_outputs(raw)

    if not input_nodes:
        input_nodes = visible[:2] or [
            {"id": "input-data", "label": "Input Data", "kind": "input"},
            {"id": "input-qc", "label": "Input QC", "kind": "process"},
        ]
    if not mode_nodes:
        mode_nodes = visible[2:4]
    if not core_nodes:
        core_nodes = visible[4:8] or visible[2:6] or [{"id": "core-analysis", "label": "Core Analysis", "kind": "process"}]
    return {
        "inputs": input_nodes[:3],
        "modes": mode_nodes[:3],
        "side": side_nodes[:3],
        "shared": [shared],
        "core": core_nodes[:5],
        "outputs": outputs,
    }


def figure_palette(theme: Dict[str, str]) -> Dict[str, str]:
    return {
        "ink": theme["ink"],
        "muted": theme["muted"],
        "line": theme["line"],
        "page": "#ffffff",
        "backplate": theme["lane_fill"],
        "backplate_stroke": theme["lane_border"],
        "section_fill": theme["lane_fill"],
        "section_stroke": theme["lane_border"],
        "card_fill": theme["panel"],
        "input_fill": theme["input_fill"],
        "input_stroke": theme["input_stroke"],
        "process_fill": theme["process_fill"],
        "process_stroke": theme["process_stroke"],
        "bundle_fill": theme["bundle_fill"],
        "bundle_stroke": theme["bundle_stroke"],
        "output_fill": theme["output_fill"],
        "output_stroke": theme["output_stroke"],
        "decision_fill": theme["decision_fill"],
        "decision_stroke": theme["decision_stroke"],
        "gold_fill": theme["process_fill"],
        "gold_stroke": theme["process_stroke"],
        "soft_panel": theme["lane_fill"],
        "soft_stroke": theme["lane_border"],
    }


def figure_role_colors(role: str, palette: Dict[str, str]) -> Tuple[str, str]:
    if role == "input":
        return palette["input_fill"], palette["input_stroke"]
    if role == "bundle":
        return palette["bundle_fill"], palette["bundle_stroke"]
    if role == "output":
        return palette["output_fill"], palette["output_stroke"]
    if role == "decision":
        return palette["decision_fill"], palette["decision_stroke"]
    return palette["gold_fill"], palette["gold_stroke"]


def figure_icon(parts: List[str], x: float, y: float, role: str, color: str) -> None:
    if role == "input":
        parts.append(f'<path d="M{x:.1f} {y + 18:.1f} C{x + 14:.1f} {y:.1f} {x + 28:.1f} {y + 36:.1f} {x + 42:.1f} {y + 18:.1f}" fill="none" stroke="{color}" stroke-width="2.2" stroke-linecap="round"/>')
        parts.append(f'<path d="M{x:.1f} {y:.1f} C{x + 14:.1f} {y + 18:.1f} {x + 28:.1f} {y + 18:.1f} {x + 42:.1f} {y + 36:.1f}" fill="none" stroke="{color}" stroke-width="2.2" stroke-linecap="round"/>')
        for dy in [7, 18, 29]:
            parts.append(f'<path d="M{x + 10:.1f} {y + dy:.1f} H{x + 32:.1f}" fill="none" stroke="{color}" stroke-width="1.7" stroke-linecap="round"/>')
    elif role == "bundle":
        cell = 10
        for row in range(3):
            for col in range(3):
                parts.append(f'<rect x="{x + col * cell:.1f}" y="{y + row * cell:.1f}" width="7.5" height="7.5" rx="1.2" fill="none" stroke="{color}" stroke-width="1.5"/>')
    elif role == "output":
        parts.append(f'<path d="M{x:.1f} {y + 34:.1f} V{y + 6:.1f} H{x + 34:.1f} V{y + 34:.1f} Z" fill="none" stroke="{color}" stroke-width="1.9" stroke-linejoin="round"/>')
        for dy in [15, 23, 31]:
            parts.append(f'<path d="M{x + 8:.1f} {y + dy:.1f} H{x + 27:.1f}" fill="none" stroke="{color}" stroke-width="1.4" stroke-linecap="round"/>')
    else:
        parts.append(f'<circle cx="{x + 13:.1f}" cy="{y + 13:.1f}" r="11" fill="none" stroke="{color}" stroke-width="2.0"/>')
        parts.append(f'<circle cx="{x + 31:.1f}" cy="{y + 27:.1f}" r="10" fill="none" stroke="{color}" stroke-width="2.0"/>')
        parts.append(f'<path d="M{x + 21:.1f} {y + 20:.1f} L{x + 26:.1f} {y + 24:.1f}" stroke="{color}" stroke-width="2.0" stroke-linecap="round"/>')


def figure_fill_luminance(fill: str) -> float:
    value = fill.strip().lstrip("#")
    if len(value) != 6:
        return 1.0
    try:
        red = int(value[0:2], 16) / 255.0
        green = int(value[2:4], 16) / 255.0
        blue = int(value[4:6], 16) / 255.0
    except ValueError:
        return 1.0
    return 0.2126 * red + 0.7152 * green + 0.0722 * blue


def figure_prefers_dark_text(fill: str) -> bool:
    return figure_fill_luminance(fill) >= 0.58


def figure_card(
    item: Dict[str, Any],
    rect: Tuple[float, float, float, float],
    palette: Dict[str, str],
    role: str = "",
    title_size: int = 21,
    dark_text: Optional[bool] = None,
) -> str:
    x, y, width, height = rect
    item_role = role or figure_role(item)
    fill, stroke = figure_role_colors(item_role, palette)
    use_dark_text = figure_prefers_dark_text(fill) if dark_text is None else dark_text
    title_size = min(title_size, 19)
    text_color = palette["ink"] if use_dark_text else "#ffffff"
    muted_color = palette["muted"] if use_dark_text else "#f6f6fb"
    glyph_color = stroke if use_dark_text else "#f6f6fb"
    parts: List[str] = [module_box(x, y, width, height, fill, stroke, radius=9.0, stroke_width=1.25)]
    icon_x = x + 18
    icon_y = y + max(18.0, (height - 40.0) / 2)
    figure_icon(parts, icon_x, icon_y, item_role, glyph_color)
    text_left = x + 72
    label_width = width - 94
    label_lines = limit_lines_with_ellipsis(wrap_text_block(figure_label(item, "Node"), label_width, title_size), 2, label_width, title_size)
    meta = figure_meta(item)
    meta_lines = limit_lines_with_ellipsis(wrap_text_block(meta, label_width, 13), 1, label_width, 13) if meta else []
    title_block = len(label_lines) * (title_size + 3) + (19 if meta_lines else 0)
    title_top = y + max(16.0, (height - title_block) / 2)
    parts.append(left_text(label_lines, text_left, title_top + 18, title_size, text_color, "700", title_size + 4))
    if meta_lines:
        parts.append(left_text(meta_lines, text_left, title_top + 18 + len(label_lines) * (title_size + 4) + 6, 13, muted_color, "400", 16))
    return "\n".join(parts)


def figure_method_labels(item: Dict[str, Any], limit: int = 8) -> List[str]:
    values = item.get("methods") or item.get("hidden_details") or item.get("details") or item.get("tools") or []
    labels = [module_item_label(value) for value in module_list(values)]
    labels = [label for label in labels if label]
    if len(labels) > limit:
        labels = labels[: max(0, limit - 1)] + [f"+{len(labels) - limit + 1} more"]
    return labels


def figure_method_pills(
    parts: List[str],
    item: Dict[str, Any],
    rect: Tuple[float, float, float, float],
    palette: Dict[str, str],
    max_items: int = 8,
    columns: int = 4,
) -> None:
    labels = figure_method_labels(item, max_items)
    if not labels:
        return
    x, y, width, height = rect
    columns = max(1, min(columns, len(labels)))
    gap_x = 8.0
    gap_y = 7.0
    pill_h = 24.0
    pill_w = (width - gap_x * (columns - 1)) / columns
    for index, label in enumerate(labels):
        row = index // columns
        col = index % columns
        pill_x = x + col * (pill_w + gap_x)
        pill_y = y + row * (pill_h + gap_y)
        lines = limit_lines_with_ellipsis(wrap_text_block(label, pill_w - 14, 10), 1, pill_w - 14, 10)
        parts.append(
            f'<rect x="{pill_x:.1f}" y="{pill_y:.1f}" width="{pill_w:.1f}" height="{pill_h:.1f}" rx="6.0" '
            f'fill="{palette["card_fill"]}" stroke="{palette["section_stroke"]}" stroke-width="0.8"/>'
        )
        parts.append(multiline_text(lines, pill_x + pill_w / 2, pill_y + 15.5, 10, palette["muted"], "600", 12))


def figure_section(parts: List[str], rect: Tuple[float, float, float, float], label: str, palette: Dict[str, str], label_align: str = "center") -> None:
    x, y, width, height = rect
    parts.append(
        f'<rect x="{x:.1f}" y="{y:.1f}" width="{width:.1f}" height="{height:.1f}" rx="10.0" '
        f'fill="{palette["section_fill"]}" fill-opacity="0.74" stroke="{palette["section_stroke"]}" stroke-width="1.1"/>'
    )
    if label:
        tx = x + width / 2 if label_align == "center" else x + 28
        if label_align == "center":
            parts.append(multiline_text([label], tx, y + 29, 18, palette["ink"], "700", 22))
        else:
            parts.append(left_text([label], tx, y + 31, 18, palette["ink"], "700", 22))


def figure_arrow(parts: List[str], points: List[Tuple[float, float]], palette: Dict[str, str], width: float = 2.4, dash: str = "") -> None:
    if len(points) < 2:
        return
    path, _segments = polyline_path(points)
    dash_attr = f' stroke-dasharray="{dash}"' if dash else ""
    parts.append(f'<path d="{path}" fill="none" stroke="{palette["line"]}" stroke-width="{width:.1f}" stroke-linecap="round" stroke-linejoin="round"{dash_attr}/>')
    parts.append(f'<polygon points="{arrow_head(points[-2], points[-1], 9.0)}" fill="{palette["line"]}"/>')


def rect_top(rect: Tuple[float, float, float, float]) -> Tuple[float, float]:
    return rect[0] + rect[2] / 2, rect[1]


def rect_bottom(rect: Tuple[float, float, float, float]) -> Tuple[float, float]:
    return rect[0] + rect[2] / 2, rect[1] + rect[3]


def rect_left(rect: Tuple[float, float, float, float]) -> Tuple[float, float]:
    return rect[0], rect[1] + rect[3] / 2


def rect_right(rect: Tuple[float, float, float, float]) -> Tuple[float, float]:
    return rect[0] + rect[2], rect[1] + rect[3] / 2


def figure_output_band(parts: List[str], outputs: List[Dict[str, Any]], y: float, width: float, palette: Dict[str, str]) -> Tuple[float, float, float, float]:
    x = 48.0
    band_w = width - 96.0
    band_h = 108.0
    rect = (x, y, band_w, band_h)
    parts.append(
        f'<rect x="{x:.1f}" y="{y:.1f}" width="{band_w:.1f}" height="{band_h:.1f}" rx="10.0" '
        f'fill="{palette["section_fill"]}" fill-opacity="0.78" stroke="{palette["section_stroke"]}" stroke-width="1.1"/>'
    )
    parts.append(left_text(["Outputs", "and reports"], x + 24, y + 40, 16, palette["ink"], "700", 20))
    count = max(1, len(outputs))
    gap = 24.0
    card_w = (band_w - 214.0 - gap * (count - 1)) / count
    card_w = max(220.0, card_w)
    for index, item in enumerate(outputs):
        card_x = x + 174.0 + index * (card_w + gap)
        card = (card_x, y + 25.0, card_w, 58.0)
        parts.append(figure_card({**item, "kind": "output"}, card, palette, "output", 17, dark_text=None))
    return rect


def choose_figure_family(raw: Dict[str, Any], nodes: Dict[str, List[Dict[str, Any]]]) -> str:
    requested = str(raw.get("layout_family") or raw.get("figure_layout") or "").strip().lower()
    return choose_scientific_layout_family(nodes, requested)


def figure_header(parts: List[str], title: str, subtitle: str, width: float, palette: Dict[str, str]) -> None:
    parts.append(multiline_text(limit_lines_with_ellipsis(wrap_text_block(title, width * 0.72, 32), 2, width * 0.72, 32), width / 2, 44, 32, palette["ink"], "700", 37))
    if subtitle:
        parts.append(multiline_text(limit_lines_with_ellipsis(wrap_text_block(subtitle, width * 0.70, 14), 2, width * 0.70, 14), width / 2, 84, 14, palette["muted"], "400", 18))


def compose_comparison_merge(parts: List[str], nodes: Dict[str, List[Dict[str, Any]]], width: float, palette: Dict[str, str]) -> None:
    input_rect = (width / 2 - 390, 132, 780, 118)
    figure_section(parts, (width / 2 - 470, 118, 940, 154), "Input Data and QC", palette)
    input_label = " / ".join(figure_label(item, "") for item in nodes["inputs"][:2]) or "Input Data"
    parts.append(figure_card({"label": input_label, "meta": "validated inputs", "kind": "input"}, input_rect, palette, "input", 23))
    mode_y = 360
    mode_count = max(2, min(3, len(nodes["modes"]) or 2))
    area_x = 1050.0
    mode_w = 440.0
    gap = 92.0
    mode_rects: List[Tuple[float, float, float, float]] = []
    figure_section(parts, (area_x - 70, mode_y - 56, mode_count * mode_w + (mode_count - 1) * gap + 140, 280), "Alternative Processing Modes", palette)
    for index in range(mode_count):
        item = nodes["modes"][index] if index < len(nodes["modes"]) else {"label": f"Mode {index + 1}", "meta": "preparation path"}
        rect = (area_x + index * (mode_w + gap), mode_y + 34, mode_w, 96)
        mode_rects.append(rect)
        parts.append(figure_card({**item, "kind": "decision"}, rect, palette, "process", 20))
        sx = input_rect[0] + input_rect[2] / 2
        ex = rect[0] + rect[2] / 2
        rail_y = 312.0
        figure_arrow(parts, [(sx, input_rect[1] + input_rect[3]), (sx, rail_y), (ex, rail_y), (ex, rect[1])], palette, 2.0)
    shared_rect = (width / 2 - 220, 704, 440, 96)
    parts.append(figure_card(nodes["shared"][0], shared_rect, palette, "bundle", 23))
    merge_y = 620.0
    for rect in mode_rects:
        ex = rect[0] + rect[2] / 2
        figure_arrow(parts, [(ex, rect[1] + rect[3]), (ex, merge_y), (shared_rect[0] + shared_rect[2] / 2, merge_y), rect_top(shared_rect)], palette, 2.1)
    core_y = 916.0
    core_rect = (220, core_y - 72, width - 440, 260)
    figure_section(parts, core_rect, "Core Analysis", palette)
    core_count = min(3, len(nodes["core"]))
    card_w = (core_rect[2] - 170 - 48 * (core_count - 1)) / max(1, core_count)
    for index, item in enumerate(nodes["core"][:core_count]):
        rect = (core_rect[0] + 85 + index * (card_w + 48), core_y + 28, card_w, 104)
        parts.append(figure_card(item, rect, palette, "process", 21))
    figure_arrow(parts, [rect_bottom(shared_rect), (width / 2, core_rect[1] - 26), rect_top(core_rect)], palette, 2.4)
    output_rect = figure_output_band(parts, nodes["outputs"], 1210, width, palette)
    figure_arrow(parts, [rect_bottom(core_rect), (width / 2, output_rect[1] - 26), rect_top(output_rect)], palette, 2.4)


def compose_convergent_upstream(parts: List[str], nodes: Dict[str, List[Dict[str, Any]]], width: float, palette: Dict[str, str]) -> None:
    upstream = (nodes["modes"] + nodes["side"] + nodes["inputs"])[:4]
    left_x = 110.0
    top_y = 190.0
    shared_rect = (width - 610, 440, 430, 112)
    figure_section(parts, (72, 142, width - 144, 510), "Convergent Inputs and Preparation", palette, label_align="left")
    for index, item in enumerate(upstream):
        row = index // 2
        col = index % 2
        rect = (left_x + col * 480, top_y + row * 158, 400, 104)
        role = "input" if index >= len(nodes["modes"] + nodes["side"]) else "process"
        parts.append(figure_card(item, rect, palette, role, 21))
        figure_arrow(parts, [rect_right(rect), (shared_rect[0] - 52, rect[1] + rect[3] / 2), rect_left(shared_rect)], palette, 2.1)
    parts.append(figure_card(nodes["shared"][0], shared_rect, palette, "bundle", 23))
    core_x = 260.0
    core_y = 780.0
    core_count = min(4, len(nodes["core"]))
    core_w = (width - core_x * 2 - 44 * (core_count - 1)) / max(1, core_count)
    figure_section(parts, (190, core_y - 70, width - 380, 250), "Analysis Families", palette)
    for index, item in enumerate(nodes["core"][:core_count]):
        rect = (core_x + index * (core_w + 44), core_y + 20, core_w, 104)
        parts.append(figure_card(item, rect, palette, "process", 20))
        figure_arrow(parts, [rect_bottom(shared_rect), (shared_rect[0] + shared_rect[2] / 2, core_y - 18), (rect[0] + rect[2] / 2, core_y - 18), rect_top(rect)], palette, 1.9)
    output_rect = figure_output_band(parts, nodes["outputs"], 1110, width, palette)
    figure_arrow(parts, [(width / 2, core_y + 168), (width / 2, output_rect[1] - 22), rect_top(output_rect)], palette, 2.3)


def compose_hub_core(parts: List[str], nodes: Dict[str, List[Dict[str, Any]]], width: float, palette: Dict[str, str]) -> None:
    center = (width / 2 - 230, 492, 460, 122)
    input_rect = (width / 2 - 360, 148, 720, 110)
    parts.append(figure_card({"label": " / ".join(figure_label(item, "") for item in nodes["inputs"][:2]) or "Input Data", "meta": "validated project inputs", "kind": "input"}, input_rect, palette, "input", 22))
    parts.append(figure_card(nodes["shared"][0], center, palette, "bundle", 24))
    figure_arrow(parts, [rect_bottom(input_rect), (width / 2, center[1] - 34), rect_top(center)], palette, 2.3)
    core = nodes["core"][:5]
    positions = [
        (210, 360, 420, 108),
        (width - 630, 360, 420, 108),
        (210, 674, 420, 108),
        (width - 630, 674, 420, 108),
        (width / 2 - 250, 770, 500, 108),
    ]
    for item, rect in zip(core, positions):
        parts.append(figure_card(item, rect, palette, "process", 20))
        anchor = rect_left(rect) if rect[0] > center[0] else rect_right(rect)
        hub_anchor = rect_right(center) if rect[0] > center[0] else rect_left(center)
        figure_arrow(parts, [hub_anchor, anchor], palette, 2.0)
    output_rect = figure_output_band(parts, nodes["outputs"], 1050, width, palette)
    figure_arrow(parts, [rect_bottom(center), (width / 2, output_rect[1] - 30), rect_top(output_rect)], palette, 2.3)


def compose_layered_bands(parts: List[str], nodes: Dict[str, List[Dict[str, Any]]], width: float, palette: Dict[str, str]) -> None:
    bands = [
        ("Input and QC", nodes["inputs"][:3], "input"),
        ("Preparation and Shared Object", (nodes["modes"][:2] or nodes["shared"]) + nodes["shared"][:1], "process"),
        ("Core Analysis", nodes["core"][:4], "process"),
    ]
    y = 145.0
    previous_center = None
    for title, items, role in bands:
        band_h = 208.0
        figure_section(parts, (76, y, width - 152, band_h), title, palette, label_align="left")
        count = max(1, len(items))
        gap = 42.0
        card_w = (width - 320 - gap * (count - 1)) / count
        for index, item in enumerate(items):
            rect = (220 + index * (card_w + gap), y + 72, card_w, 96)
            item_role = "bundle" if figure_id(item, "") == figure_id(nodes["shared"][0], "shared") else role
            parts.append(figure_card(item, rect, palette, item_role, 20))
        current_center = (width / 2, y + band_h)
        if previous_center:
            figure_arrow(parts, [previous_center, (width / 2, y - 24), (width / 2, y)], palette, 2.3)
        previous_center = current_center
        y += band_h + 58
    output_rect = figure_output_band(parts, nodes["outputs"], y + 8, width, palette)
    if previous_center:
        figure_arrow(parts, [previous_center, (width / 2, output_rect[1] - 28), rect_top(output_rect)], palette, 2.3)


def compose_fold_back(parts: List[str], nodes: Dict[str, List[Dict[str, Any]]], width: float, palette: Dict[str, str]) -> None:
    prep_panel = (76.0, 126.0, width - 152.0, 270.0)
    figure_section(parts, prep_panel, "Input, QC, and Matrix Preparation", palette, label_align="left")

    input_items = nodes["inputs"][:2]
    input_rects: List[Tuple[float, float, float, float]] = []
    input_x = prep_panel[0] + 58.0
    input_y = prep_panel[1] + 76.0
    if len(input_items) >= 2:
        for index, item in enumerate(input_items[:2]):
            rect = (input_x, input_y + index * 74.0, 390.0, 62.0)
            input_rects.append(rect)
            parts.append(figure_card(item, rect, palette, figure_role(item, "input"), 16))
    else:
        rect = (input_x, input_y + 22.0, 390.0, 84.0)
        input_rects.append(rect)
        parts.append(figure_card({"label": " / ".join(figure_label(item, "") for item in input_items) or "Inputs", "meta": "accepted data", "kind": "input"}, rect, palette, "input", 17))

    mode_items = nodes["modes"][:3]
    mode_rects: List[Tuple[float, float, float, float]] = []
    mode_x = prep_panel[0] + 520.0
    mode_w = 360.0
    mode_gap = 24.0
    mode_y = prep_panel[1] + 88.0
    for index, item in enumerate(mode_items):
        rect = (mode_x + index * (mode_w + mode_gap), mode_y, mode_w, 92.0)
        mode_rects.append(rect)
        parts.append(figure_card({**item, "kind": "process"}, rect, palette, "process", 17))

    shared_rect = (prep_panel[0] + prep_panel[2] - 455.0, prep_panel[1] + 88.0, 395.0, 92.0)
    parts.append(figure_card(nodes["shared"][0], shared_rect, palette, "bundle", 18))

    rail_y = prep_panel[1] + 212.0
    if mode_rects:
        source_point = rect_right(input_rects[-1])
        figure_arrow(parts, [source_point, (mode_x - 34.0, source_point[1]), (mode_x - 34.0, rail_y), (mode_rects[0][0], rail_y)], palette, 1.8)
        for rect in mode_rects:
            figure_arrow(parts, [(rect[0] + rect[2] / 2, rect[1] + rect[3]), (rect[0] + rect[2] / 2, rail_y), (shared_rect[0] - 30.0, rail_y), rect_left(shared_rect)], palette, 1.7)
    else:
        figure_arrow(parts, [rect_right(input_rects[-1]), (width / 2, input_rects[-1][1] + input_rects[-1][3] / 2), rect_left(shared_rect)], palette, 2.0)

    core_panel = (76.0, 438.0, width - 848.0, 560.0)
    side_panel = (width - 720.0, 438.0, 644.0, 560.0)
    figure_section(parts, core_panel, "Core Analysis Modules", palette, label_align="left")
    if nodes["side"]:
        figure_section(parts, side_panel, "Downstream and Optional Analyses", palette, label_align="left")

    core = nodes["core"][:6]
    core_cols = 3 if len(core) >= 5 else max(1, min(2, len(core)))
    core_gap = 32.0
    card_w = (core_panel[2] - 116.0 - core_gap * (core_cols - 1)) / core_cols
    card_h = 74.0
    core_positions = [
        (
            core_panel[0] + 58.0 + (index % core_cols) * (card_w + core_gap),
            core_panel[1] + 86.0 + (index // core_cols) * 216.0,
            card_w,
            card_h,
        )
        for index in range(len(core))
    ]
    rendered_core_rects: List[Tuple[float, float, float, float]] = []
    for item, rect in zip(core, core_positions):
        rendered_core_rects.append(rect)
        role = "bundle" if any(term in figure_label(item).lower() for term in ["cluster", "integrat", "matrix"]) else "process"
        parts.append(figure_card(item, rect, palette, role, 16))
        figure_method_pills(parts, item, (rect[0], rect[1] + rect[3] + 10.0, rect[2], 62.0), palette, max_items=8, columns=4)

    side_rects: List[Tuple[float, float, float, float]] = []
    for index, item in enumerate(nodes["side"][:4]):
        rect = (side_panel[0] + 48.0, side_panel[1] + 86.0 + index * 112.0, side_panel[2] - 96.0, 76.0)
        side_rects.append(rect)
        parts.append(figure_card(item, rect, palette, "process", 16))
        figure_method_pills(parts, item, (rect[0], rect[1] + rect[3] + 7.0, rect[2], 28.0), palette, max_items=3, columns=3)

    core_bus_y = core_panel[1] + 48.0
    figure_arrow(
        parts,
        [rect_bottom(shared_rect), (shared_rect[0] + shared_rect[2] / 2, core_bus_y), (core_panel[0] + core_panel[2] / 2, core_bus_y), rect_top(core_panel)],
        palette,
        2.1,
    )
    if side_rects:
        side_bus_y = side_panel[1] + 48.0
        figure_arrow(
            parts,
            [(core_panel[0] + core_panel[2], side_bus_y), (side_panel[0] - 28.0, side_bus_y), rect_left(side_rects[0])],
            palette,
            1.7,
            "6 5",
        )

    output_rect = figure_output_band(parts, nodes["outputs"], 1148.0, width, palette)
    for x in [core_panel[0] + core_panel[2] * 0.25, core_panel[0] + core_panel[2] * 0.55, side_panel[0] + side_panel[2] * 0.5]:
        figure_arrow(parts, [(x, core_panel[1] + core_panel[3]), (x, output_rect[1] - 24.0), (width / 2, output_rect[1] - 24.0), rect_top(output_rect)], palette, 1.8)


FIGURE_COMPOSERS = {
    "comparison-merge": compose_comparison_merge,
    "convergent-upstream": compose_convergent_upstream,
    "hub-core": compose_hub_core,
    "layered-bands": compose_layered_bands,
    "fold-back": compose_fold_back,
}


def render_scientific_figure(raw: Dict[str, Any], theme_override: Optional[str]) -> str:
    body = figure_body(raw)
    theme_name = theme_override or str(raw.get("theme") or body.get("theme") or "paper-biomed")
    if theme_name not in THEMES:
        raise ValueError(f"Unknown theme: {theme_name}")
    theme = THEMES[theme_name]
    palette = figure_palette(theme)
    width = int(raw.get("width") or body.get("width") or 2400)
    height = int(raw.get("height") or body.get("height") or 1320)
    nodes = figure_collect_nodes(body)
    family = choose_figure_family(body, nodes)
    title = str(raw.get("title") or body.get("title") or "Scientific Workflow Figure")
    subtitle = str(raw.get("subtitle") or body.get("subtitle") or body.get("main_story") or "")
    parts: List[str] = [
        f'<svg xmlns="http://www.w3.org/2000/svg" version="1.1" width="{width}" height="{height}" viewBox="0 0 {width} {height}">',
        f'<rect x="0" y="0" width="{width}" height="{height}" fill="{palette["page"]}"/>',
    ]
    figure_header(parts, title, subtitle, width, palette)
    composer = FIGURE_COMPOSERS.get(family, compose_layered_bands)
    composer(parts, nodes, float(width), palette)
    if raw.get("show_layout_label") or body.get("show_layout_label"):
        parts.append(f'<text x="{width - 46}" y="{height - 24}" text-anchor="end" font-family="{FONT_FAMILY}" font-size="12" fill="{palette["muted"]}">{escape(family)}</text>')
    parts.append("</svg>")
    return "\n".join(parts)
