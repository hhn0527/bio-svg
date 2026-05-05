from .module_map import *

def semantic_body(raw: Dict[str, Any]) -> Dict[str, Any]:
    body = raw.get("schematic_spec")
    return body if isinstance(body, dict) else raw


def semantic_items(value: object) -> List[Dict[str, Any]]:
    items: List[Dict[str, Any]] = []
    for index, item in enumerate(module_list(value)):
        if isinstance(item, dict):
            items.append(item)
        elif str(item).strip():
            items.append({"id": f"item-{index + 1}", "label": str(item).strip()})
    return items


def semantic_item_id(item: Dict[str, Any], fallback: str) -> str:
    return str(item.get("id") or module_slug(module_item_label(item, fallback), fallback))


def semantic_methods_text(item: Dict[str, Any]) -> str:
    values = (
        item.get("methods")
        or item.get("hidden_details")
        or item.get("details")
        or item.get("tools")
        or []
    )
    labels = [module_item_label(value) for value in module_list(values)]
    labels = [label for label in labels if label]
    if not labels:
        return ""
    if len(labels) > 4:
        labels = labels[:4] + ["..."]
    return " / ".join(labels)


def semantic_node_meta(item: Dict[str, Any]) -> str:
    meta = module_item_meta(item)
    methods = semantic_methods_text(item)
    if meta and methods:
        return f"{meta} - {methods}"
    return meta or methods


def semantic_macro_regions(body: Dict[str, Any]) -> Dict[str, Any]:
    mapped: Dict[str, Any] = {}
    for region in semantic_items(body.get("macro_regions")):
        motif = str(region.get("motif") or region.get("type") or region.get("id") or "").strip().lower()
        if not motif:
            continue
        normalized = motif.replace("_", "-")
        if normalized in {"input-qc", "input", "qc", "input-data"} and "input_qc" not in mapped:
            mapped["input_qc"] = region
        elif normalized in {"alternative-mode", "mode-panel", "mode", "modes"}:
            mapped.setdefault("mode_panels", []).append(region)
        elif normalized in {"side-branch", "side", "sidecar"}:
            mapped.setdefault("side_branches", []).append(region)
        elif normalized in {"shared-intermediate", "shared-object", "shared"} and "shared_intermediate" not in mapped:
            mapped["shared_intermediate"] = region
        elif normalized in {"core-analysis", "core", "analysis"} and "core_analysis" not in mapped:
            mapped["core_analysis"] = region
        elif normalized in {"output-ribbon", "outputs", "deliverables"} and "outputs" not in mapped:
            mapped["outputs"] = region.get("outputs") or region.get("nodes") or region.get("items")
    return mapped


def semantic_region(body: Dict[str, Any], key: str, fallback: Optional[Dict[str, Any]] = None) -> Dict[str, Any]:
    value = body.get(key)
    if isinstance(value, dict):
        return value
    return fallback or {}


SEMANTIC_RELATION_TYPES = {
    "backbone",
    "mode_entry",
    "mode_merge",
    "shared_to_core",
    "core_to_outputs",
    "side_branch",
    "evidence_only",
}


SEMANTIC_RELATION_ALIASES = {
    "main": "backbone",
    "mainline": "backbone",
    "spine": "backbone",
    "mode-entry": "mode_entry",
    "entry": "mode_entry",
    "mode-merge": "mode_merge",
    "merge": "mode_merge",
    "shared-core": "shared_to_core",
    "shared-to-core": "shared_to_core",
    "core-output": "core_to_outputs",
    "core-outputs": "core_to_outputs",
    "core-to-output": "core_to_outputs",
    "core-to-outputs": "core_to_outputs",
    "outputs": "core_to_outputs",
    "side": "side_branch",
    "side-branch": "side_branch",
    "evidence": "evidence_only",
    "ledger": "evidence_only",
    "hidden": "evidence_only",
}


def semantic_relation_type(item: Dict[str, Any]) -> str:
    raw = str(item.get("type") or item.get("relation") or item.get("kind") or item.get("role") or "").strip().lower()
    normalized = raw.replace(" ", "_").replace("-", "_")
    alias = SEMANTIC_RELATION_ALIASES.get(raw) or SEMANTIC_RELATION_ALIASES.get(normalized.replace("_", "-"))
    value = alias or normalized
    return value if value in SEMANTIC_RELATION_TYPES else ""


def semantic_relation_channel(item: Dict[str, Any]) -> str:
    return str(item.get("channel") or item.get("lane") or item.get("rail") or item.get("stage") or "").strip().lower().replace("-", "_")


def semantic_relation_visible(item: Dict[str, Any]) -> bool:
    rel_type = semantic_relation_type(item)
    if rel_type == "evidence_only":
        return False
    for key in ("visible", "draw", "render"):
        if key in item and item.get(key) is False:
            return False
    return bool(rel_type)


def semantic_relation_records(body: Dict[str, Any]) -> List[Dict[str, Any]]:
    value = body.get("semantic_relations")
    if value is None:
        model = body.get("relationship_model")
        if isinstance(model, dict):
            value = model.get("relations") or model.get("semantic_relations")
    if value is None:
        value = body.get("relations")
    records: List[Dict[str, Any]] = []
    for item in semantic_items(value):
        rel_type = semantic_relation_type(item)
        if rel_type:
            copy = dict(item)
            copy["type"] = rel_type
            records.append(copy)
    return records


def semantic_arrow(parts: List[str], points: List[Tuple[float, float]], theme: Dict[str, str], width: float = 2.6, dash: str = "") -> None:
    if len(points) < 2:
        return
    path, _segments = polyline_path(points)
    dash_attr = f' stroke-dasharray="{dash}"' if dash else ""
    parts.append(
        f'<path d="{path}" fill="none" stroke="{theme["line"]}" stroke-width="{width:.1f}" stroke-linecap="round" stroke-linejoin="round"{dash_attr}/>'
    )
    parts.append(f'<polygon points="{arrow_head(points[-2], points[-1], 9.0)}" fill="{theme["line"]}"/>')


def semantic_card(
    item: Dict[str, Any],
    x: float,
    y: float,
    width: float,
    height: float,
    theme: Dict[str, str],
    kind: str = "process",
    title_size: int = 17,
    compact: bool = False,
) -> str:
    fill_key, stroke_key = KIND_STYLE.get(kind, KIND_STYLE["process"])
    if kind == "mode":
        fill_key, stroke_key = "note_fill", "note_border"
    parts = [module_box(x, y, width, height, theme[fill_key], theme[stroke_key], radius=16.0 if not compact else 12.0, stroke_width=2.0)]
    label = module_item_label(item, "Step")
    meta = semantic_node_meta(item)
    title_lines = limit_lines_with_ellipsis(wrap_text_block(label, width - 32, title_size), 2, width - 32, title_size)
    meta_size = 13
    meta_lines = limit_lines_with_ellipsis(wrap_text_block(meta, width - 34, meta_size), 1, width - 34, meta_size) if meta else []
    title_h = len(title_lines) * (title_size + 3)
    meta_h = len(meta_lines) * 16 if meta_lines else 0
    total_h = title_h + (8 if meta_lines else 0) + meta_h
    top = y + max(14.0, (height - total_h) / 2)
    parts.append(multiline_text_top(title_lines, x + width / 2, top, title_size, theme["ink"], "700", title_size + 3))
    if meta_lines:
        parts.append(multiline_text_top(meta_lines, x + width / 2, top + title_h + 8, meta_size, theme["muted"], "400", 16))
    return "\n".join(parts)


def semantic_rect_center(rect: Tuple[float, float, float, float]) -> Tuple[float, float]:
    x, y, w, h = rect
    return x + w / 2, y + h / 2


def semantic_edge_points(src: Tuple[float, float, float, float], dst: Tuple[float, float, float, float]) -> List[Tuple[float, float]]:
    sx, sy, sw, sh = src
    dx, dy, dw, dh = dst
    scx, scy = semantic_rect_center(src)
    dcx, dcy = semantic_rect_center(dst)
    if abs(dcy - scy) > abs(dcx - scx) * 0.8:
        start = (scx, sy + sh) if dcy >= scy else (scx, sy)
        end = (dcx, dy) if dcy >= scy else (dcx, dy + dh)
        mid_y = (start[1] + end[1]) / 2
        return [start, (start[0], mid_y), (end[0], mid_y), end]
    start = (sx + sw, scy) if dcx >= scx else (sx, scy)
    end = (dx, dcy) if dcx >= scx else (dx + dw, dcy)
    mid_x = (start[0] + end[0]) / 2
    return [start, (mid_x, start[1]), (mid_x, end[1]), end]


def render_semantic_schematic(raw: Dict[str, Any], theme_override: Optional[str]) -> str:
    body = semantic_body(raw)
    theme_name = theme_override or str(raw.get("theme") or body.get("theme") or "amber-lab")
    if theme_name not in THEMES:
        raise ValueError(f"Unknown theme: {theme_name}")
    theme = THEMES[theme_name]
    macro = semantic_macro_regions(body)
    schematic_style = str(raw.get("schematic_style") or body.get("schematic_style") or "publication")

    title = str(raw.get("title") or body.get("title") or "Publication Schematic")
    subtitle = str(raw.get("subtitle") or body.get("subtitle") or body.get("main_story") or "")
    main_story = str(body.get("main_story") or "")
    visible_nodes = semantic_items(body.get("visible_nodes") or body.get("nodes"))

    input_qc = semantic_region(body, "input_qc", macro.get("input_qc"))
    input_nodes = semantic_items(input_qc.get("nodes") or input_qc.get("items"))
    if not input_nodes:
        input_nodes = visible_nodes[:2] or [{"id": "input-data", "label": "Input data"}, {"id": "quality-control", "label": "Quality control"}]

    mode_panels = semantic_items(body.get("mode_panels") or body.get("alternative_modes") or macro.get("mode_panels"))
    side_branches = semantic_items(body.get("side_branches") or macro.get("side_branches"))
    shared = semantic_region(body, "shared_intermediate", macro.get("shared_intermediate")) or {
        "id": "shared-intermediate",
        "label": "Shared analysis object",
    }
    core = semantic_region(body, "core_analysis", macro.get("core_analysis"))
    core_nodes = semantic_items(core.get("nodes") or core.get("items"))
    if not core_nodes:
        core_nodes = visible_nodes[2:8] or [{"id": "core-analysis", "label": "Core analysis"}]
    outputs = semantic_items(body.get("outputs") or body.get("deliverables") or macro.get("outputs"))
    if not outputs:
        outputs = [{"id": "output-1", "label": "Tables"}, {"id": "output-2", "label": "Figures"}, {"id": "output-3", "label": "Reports"}]
    explicit_edges = [item for item in semantic_items(body.get("edges") or body.get("flows")) if item.get("from") and item.get("to")]
    provided_relation_records = semantic_relation_records(body)

    width = int(raw.get("width") or body.get("width") or 2600)
    try:
        max_arrows = int(raw.get("max_arrows") or body.get("max_arrows") or raw.get("max_edges") or body.get("max_edges") or 12)
    except (TypeError, ValueError):
        max_arrows = 12
    max_arrows = max(6, min(12, max_arrows))
    try:
        max_visible_nodes = int(raw.get("max_visible_nodes") or body.get("max_visible_nodes") or 14)
    except (TypeError, ValueError):
        max_visible_nodes = 14
    max_visible_nodes = max(8, min(14, max_visible_nodes))
    publication_mode = schematic_style.lower() in {"publication", "paper", "semantic", "motif-skeleton", "semantic-grammar"}
    input_nodes = input_nodes[:2 if publication_mode else 3]
    mode_panels = mode_panels[:2 if publication_mode else 3]
    side_branches = side_branches[:2]
    mode_node_limit = 1 if publication_mode else 4
    core_node_limit = 3 if publication_mode else 6
    output_limit = 4 if publication_mode else 6
    core_nodes = core_nodes[:core_node_limit]
    outputs = outputs[:output_limit]

    margin = 42.0
    input_y = 92.0
    input_w = min(930.0, width * 0.46)
    input_h = 134.0
    input_x = (width - input_w) / 2
    bus_y = input_y + input_h + 36.0

    side_count = min(2, len(side_branches))
    mode_count = min(2 if publication_mode else 3, len(mode_panels))
    side_area_w = 650.0 if side_count else 120.0
    mode_area_x = margin + side_area_w + 40.0
    mode_area_w = width - mode_area_x - margin
    mode_gap = 78.0 if mode_count <= 2 else 42.0
    mode_w = 0.0
    if mode_count:
        mode_w = min(560.0, (mode_area_w - mode_gap * max(0, mode_count - 1)) / mode_count)
    mode_y = 292.0
    mode_h = 180.0 if publication_mode else 220.0
    shared_w = 390.0
    shared_h = 82.0
    shared_x = mode_area_x + mode_area_w / 2 - shared_w / 2 if mode_count else (width - shared_w) / 2
    shared_y = mode_y + mode_h + 64.0 if mode_count else bus_y + 76.0

    core_x = mode_area_x - 40.0 if side_count else margin + 160.0
    core_w = width - core_x - margin
    core_y = shared_y + shared_h + 66.0
    core_cols = min(3, max(1, len(core_nodes)))
    core_rows = math.ceil(len(core_nodes) / core_cols)
    core_h = max(210.0, 82.0 + core_rows * 104.0)
    output_y = core_y + core_h + 40.0
    output_h = 124.0
    height = max(int(output_y + output_h + 42.0), int(width / 2.45))

    panel_fill = "#eef0ff"
    panel_stroke = "#c5c8e8"
    node_fill = "#f8dfaa"
    node_stroke = "#d4b76d"
    output_fill = "#6f63a8"
    output_stroke = "#514883"

    node_rects: Dict[str, Tuple[float, float, float, float]] = {}
    output_rects: Dict[str, Tuple[float, float, float, float]] = {}
    rect_lookup: Dict[str, Tuple[float, float, float, float]] = {}

    def remember_rect(rects: Dict[str, Tuple[float, float, float, float]], item_id: str, rect: Tuple[float, float, float, float]) -> None:
        rects[item_id] = rect
        rect_lookup[item_id] = rect
        rect_lookup[module_key(item_id)] = rect

    panel_rects: Dict[str, Tuple[float, float, float, float]] = {}
    panel_parts: List[str] = []
    content_parts: List[str] = []
    arrow_specs: List[Tuple[List[Tuple[float, float]], float, str]] = []

    def remember_panel(item_id: str, rect: Tuple[float, float, float, float]) -> None:
        panel_rects[item_id] = rect
        rect_lookup[item_id] = rect
        rect_lookup[module_key(item_id)] = rect

    def top_center(rect: Tuple[float, float, float, float]) -> Tuple[float, float]:
        return rect[0] + rect[2] / 2, rect[1]

    def bottom_center(rect: Tuple[float, float, float, float]) -> Tuple[float, float]:
        return rect[0] + rect[2] / 2, rect[1] + rect[3]

    def add_arrow(points: List[Tuple[float, float]], width_value: float = 2.6, dash: str = "") -> None:
        if len(arrow_specs) >= max_arrows:
            return
        arrow_specs.append((points, width_value, dash))

    root_parts: List[str] = [
        f'<svg xmlns="http://www.w3.org/2000/svg" version="1.1" width="{width}" height="{height}" viewBox="0 0 {width} {height}">',
        f'<rect x="0" y="0" width="{width}" height="{height}" fill="#ffffff"/>',
    ]
    header_parts: List[str] = [
        multiline_text(wrap_text_block(title, width * 0.72, 30), width / 2, 40, 30, "#111111", "700", 34),
    ]
    subtitle_text = subtitle or main_story
    if subtitle_text:
        header_parts.append(multiline_text(limit_lines_with_ellipsis(wrap_text_block(subtitle_text, width * 0.68, 13), 2, width * 0.68, 13), width / 2, 74, 13, theme["muted"], "400", 16))

    input_panel_rect = (input_x, input_y, input_w, input_h)
    remember_panel(semantic_item_id(input_qc, "input-qc-region"), input_panel_rect)
    panel_parts.append(module_box(input_x, input_y, input_w, input_h, panel_fill, panel_stroke, radius=18.0, stroke_width=2.0))
    content_parts.append(multiline_text([module_item_label(input_qc, "Input Data and QC")], input_x + input_w / 2, input_y + 31, 20, "#111111", "700", 23))
    card_gap = 48.0
    input_card_w = (input_w - 110.0 - card_gap * max(0, len(input_nodes[:3]) - 1)) / max(1, len(input_nodes[:3]))
    input_card_w = max(230.0, min(360.0, input_card_w))
    input_total = len(input_nodes[:3]) * input_card_w + max(0, len(input_nodes[:3]) - 1) * card_gap
    input_card_x = input_x + (input_w - input_total) / 2
    input_rects: List[Tuple[float, float, float, float]] = []
    last_input_rect: Optional[Tuple[float, float, float, float]] = None
    for index, item in enumerate(input_nodes[:3]):
        x = input_card_x + index * (input_card_w + card_gap)
        y = input_y + 58.0
        rect = (x, y, input_card_w, 60.0)
        item_id = semantic_item_id(item, f"input-{index + 1}")
        remember_rect(node_rects, item_id, rect)
        content_parts.append(semantic_card(item, x, y, input_card_w, 60.0, {**theme, "input_fill": node_fill, "input_stroke": node_stroke}, "input", title_size=16, compact=True))
        input_rects.append(rect)
        last_input_rect = rect

    bus_path = f'<path d="M {margin + 250:.1f} {bus_y:.1f} H {width - margin - 250:.1f}" fill="none" stroke="{theme["line"]}" stroke-width="2.4" stroke-linecap="round" opacity="0.75"/>'

    side_rects: List[Tuple[float, float, float, float]] = []
    for index, branch in enumerate(side_branches[:2]):
        x = margin + 135.0 + index * 420.0
        y = mode_y + 278.0
        rect = (x, y, 310.0, 92.0)
        item = dict(branch.get("node") if isinstance(branch.get("node"), dict) else branch)
        item.setdefault("label", module_item_label(branch, f"Side branch {index + 1}"))
        item_id = semantic_item_id(item, f"side-{index + 1}")
        remember_rect(node_rects, item_id, rect)
        content_parts.append(left_text([module_item_label(branch, "Side branch")], x, mode_y + 40, 15, "#111111", "700", 18))
        content_parts.append(semantic_card(item, *rect, {**theme, "process_fill": node_fill, "process_stroke": node_stroke}, "process", title_size=17))
        side_rects.append(rect)

    mode_bottom_rects: List[Tuple[float, float, float, float]] = []
    mode_panel_rects: List[Tuple[float, float, float, float]] = []
    for index, panel in enumerate(mode_panels[:3]):
        x = mode_area_x + (mode_area_w - (mode_count * mode_w + max(0, mode_count - 1) * mode_gap)) / 2 + index * (mode_w + mode_gap)
        y = mode_y
        panel_nodes = semantic_items(panel.get("nodes") or panel.get("items"))
        if not panel_nodes:
            panel_nodes = [panel]
        visible_panel_nodes = panel_nodes[:mode_node_limit]
        panel_h = max(mode_h, 72.0 + len(visible_panel_nodes) * 72.0)
        panel_rect = (x, y, mode_w, panel_h)
        remember_panel(semantic_item_id(panel, f"mode-panel-{index + 1}"), panel_rect)
        mode_panel_rects.append(panel_rect)
        panel_parts.append(module_box(x, y, mode_w, panel_h, panel_fill, panel_stroke, radius=18.0, stroke_width=2.0))
        content_parts.append(multiline_text([module_item_label(panel, f"Mode {index + 1}")], x + mode_w / 2, y + 31, 17, "#111111", "700", 20))
        previous_rect: Optional[Tuple[float, float, float, float]] = None
        for node_index, node in enumerate(visible_panel_nodes):
            node_rect = (x + 48.0, y + 64.0 + node_index * 72.0, mode_w - 96.0, 56.0)
            node_id = semantic_item_id(node, f"mode-{index + 1}-{node_index + 1}")
            remember_rect(node_rects, node_id, node_rect)
            content_parts.append(semantic_card(node, *node_rect, {**theme, "process_fill": node_fill, "process_stroke": node_stroke}, "process", title_size=15, compact=True))
            previous_rect = node_rect
        if previous_rect is not None:
            mode_bottom_rects.append(previous_rect)

    shared_rect = (shared_x, shared_y, shared_w, shared_h)
    shared_id = semantic_item_id(shared, "shared-intermediate")
    remember_rect(node_rects, shared_id, shared_rect)
    content_parts.append(semantic_card(shared, *shared_rect, {**theme, "bundle_fill": node_fill, "bundle_stroke": node_stroke}, "bundle", title_size=18))

    core_panel_rect = (core_x, core_y, core_w, core_h)
    remember_panel(semantic_item_id(core, "core-analysis-region"), core_panel_rect)
    panel_parts.append(module_box(core_x, core_y, core_w, core_h, panel_fill, panel_stroke, radius=20.0, stroke_width=2.0))
    core_label = module_item_label(core, "Core Analysis")
    content_parts.append(multiline_text([core_label], core_x + core_w / 2, core_y + 33, 18, "#111111", "700", 21))
    core_gap = 38.0
    core_node_w = (core_w - 110.0 - core_gap * (core_cols - 1)) / core_cols
    core_node_w = max(300.0, min(460.0, core_node_w))
    core_total = core_cols * core_node_w + max(0, core_cols - 1) * core_gap
    core_start_x = core_x + (core_w - core_total) / 2
    for index, node in enumerate(core_nodes):
        col = index % core_cols
        row = index // core_cols
        x = core_start_x + col * (core_node_w + core_gap)
        y = core_y + 74.0 + row * 100.0
        rect = (x, y, core_node_w, 76.0)
        node_id = semantic_item_id(node, f"core-{index + 1}")
        remember_rect(node_rects, node_id, rect)
        content_parts.append(semantic_card(node, *rect, {**theme, "process_fill": node_fill, "process_stroke": node_stroke}, str(node.get("kind") or "process"), title_size=16))

    output_x = margin
    output_w = width - margin * 2
    output_panel_rect = (output_x, output_y, output_w, output_h)
    remember_panel("output-ribbon", output_panel_rect)
    panel_parts.append(module_box(output_x, output_y, output_w, output_h, panel_fill, panel_stroke, radius=14.0, stroke_width=2.0))
    content_parts.append(left_text(["Outputs", "and Reports"], output_x + 18, output_y + 39, 15, "#111111", "700", 20))
    visible_outputs = outputs
    output_gap = 34.0
    output_pill_w = (output_w - 210.0 - output_gap * max(0, len(visible_outputs) - 1)) / max(1, len(visible_outputs))
    output_pill_w = max(230.0, output_pill_w)
    for index, item in enumerate(visible_outputs):
        x = output_x + 150.0 + index * (output_pill_w + output_gap)
        y = output_y + 32.0
        rect = (x, y, output_pill_w, 66.0)
        output_id = semantic_item_id(item, f"output-{index + 1}")
        remember_rect(output_rects, output_id, rect)
        content_parts.append(module_box(x, y, output_pill_w, 66.0, output_fill, output_stroke, radius=16.0, stroke_width=2.0))
        label_lines = limit_lines_with_ellipsis(wrap_text_block(module_item_label(item, f"Output {index + 1}"), output_pill_w - 30, 16), 2, output_pill_w - 30, 16)
        content_parts.append(multiline_text(label_lines, x + output_pill_w / 2, y + 36, 16, "#ffffff", "700", 19))

    def relation_item(rel_type: str, channel: str, source: str, target: str, label: str = "") -> Dict[str, Any]:
        item: Dict[str, Any] = {"type": rel_type, "channel": channel, "from": source, "to": target}
        if label:
            item["label"] = label
        return item

    def inferred_semantic_relations() -> List[Dict[str, Any]]:
        inferred: List[Dict[str, Any]] = []
        if len(input_rects) > 1:
            inferred.append(relation_item("backbone", "input_sequence", "input-data", "input-qc", "accepted input -> QC"))
        inferred.append(relation_item("backbone", "top_bus", "input-qc-region", "top-bus", "validated inputs"))
        if mode_panel_rects:
            for index, _rect in enumerate(mode_panel_rects):
                inferred.append(relation_item("mode_entry", "top_bus", "top-bus", f"mode-panel-{index + 1}", "mode entry"))
                inferred.append(relation_item("mode_merge", "merge_rail", f"mode-panel-{index + 1}", "shared-intermediate", "mode output"))
        else:
            inferred.append(relation_item("backbone", "shared_direct", "input-qc-region", "shared-intermediate", "shared object"))
        for index, _rect in enumerate(side_rects):
            inferred.append(relation_item("side_branch", "bus", "top-bus", f"side-{index + 1}", "optional branch"))
            inferred.append(relation_item("side_branch", "output", f"side-{index + 1}", "output-ribbon", "side output"))
        inferred.append(relation_item("shared_to_core", "trunk", "shared-intermediate", "core-analysis-region", "analysis object"))
        inferred.append(relation_item("core_to_outputs", "trunk", "core-analysis-region", "output-ribbon", "results"))
        return inferred

    relation_records = [dict(item) for item in provided_relation_records]
    inferred_records = inferred_semantic_relations()
    if relation_records:
        present = {
            (semantic_relation_type(item), semantic_relation_channel(item))
            for item in relation_records
            if semantic_relation_visible(item)
        }
        for item in inferred_records:
            key = (semantic_relation_type(item), semantic_relation_channel(item))
            if key not in present:
                relation_records.append(item)
                present.add(key)
    else:
        relation_records = inferred_records

    visible_relations = [item for item in relation_records if semantic_relation_visible(item)]

    def relation_active(rel_type: str, channel: str = "") -> bool:
        for item in visible_relations:
            if semantic_relation_type(item) != rel_type:
                continue
            item_channel = semantic_relation_channel(item)
            if not channel or item_channel == channel:
                return True
        return False

    # Compile semantic relation classes into stable visual channels. This keeps
    # arrows on motif boundaries/rails instead of falling back to node centers.
    if relation_active("backbone", "input_sequence"):
        for left, right in zip(input_rects, input_rects[1:]):
            add_arrow(semantic_edge_points(left, right), 2.2)
    if relation_active("backbone", "top_bus"):
        add_arrow([bottom_center(input_panel_rect), (input_x + input_w / 2, bus_y)], 2.4)
    if relation_active("side_branch", "bus") or (relation_active("side_branch") and not any(semantic_relation_channel(item) for item in visible_relations if semantic_relation_type(item) == "side_branch")):
        for rect in side_rects:
            scx, _scy = semantic_rect_center(rect)
            add_arrow([(scx, bus_y), (scx, rect[1])], 2.3, "7 6")
    if relation_active("mode_entry", "top_bus") or relation_active("mode_entry"):
        for rect in mode_panel_rects:
            scx, _scy = semantic_rect_center(rect)
            add_arrow([(scx, bus_y), (scx, rect[1])], 2.5)
    if relation_active("mode_merge", "merge_rail") or relation_active("mode_merge"):
        merge_y = shared_y - 28.0
        for rect in mode_panel_rects:
            scx, _scy = semantic_rect_center(rect)
            add_arrow([(scx, rect[1] + rect[3]), (scx, merge_y), (shared_x + shared_w / 2, merge_y), (shared_x + shared_w / 2, shared_y)], 2.6)
    elif relation_active("backbone", "shared_direct") and last_input_rect is not None:
        add_arrow(semantic_edge_points(input_panel_rect, shared_rect), 2.6)
    if relation_active("shared_to_core"):
        add_arrow([bottom_center(shared_rect), (shared_x + shared_w / 2, core_y - 26.0), (core_x + core_w / 2, core_y - 26.0), top_center(core_panel_rect)], 2.8)
    if relation_active("side_branch", "output") or (relation_active("side_branch") and not any(semantic_relation_channel(item) for item in visible_relations if semantic_relation_type(item) == "side_branch")):
        for rect in side_rects:
            scx, _scy = semantic_rect_center(rect)
            add_arrow([(scx, rect[1] + rect[3]), (scx, output_y - 22.0), (output_x + output_w * 0.25, output_y - 22.0), (output_x + output_w * 0.25, output_y)], 2.3, "7 6")
    if relation_active("core_to_outputs"):
        add_arrow([bottom_center(core_panel_rect), (core_x + core_w / 2, output_y - 24.0), (output_x + output_w / 2, output_y - 24.0), top_center(output_panel_rect)], 2.8)

    all_rects = dict(rect_lookup)
    for edge in explicit_edges:
        src = all_rects.get(module_key(edge.get("from")))
        dst = all_rects.get(module_key(edge.get("to")))
        if src and dst:
            add_arrow(semantic_edge_points(src, dst), 2.1, "7 5" if edge.get("style") == "dashed" else "")

    arrow_parts: List[str] = [bus_path]
    for points, width_value, dash in arrow_specs:
        semantic_arrow(arrow_parts, points, theme, width=width_value, dash=dash)

    parts = root_parts + panel_parts + arrow_parts + header_parts + content_parts
    parts.append("</svg>")
    return "\n".join(parts)
