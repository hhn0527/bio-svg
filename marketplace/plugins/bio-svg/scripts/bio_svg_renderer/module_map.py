from .edges import *

def module_item_label(item: object, fallback: str = "") -> str:
    if isinstance(item, dict):
        value = item.get("label") or item.get("name") or item.get("title") or fallback
        return str(value).strip()
    return str(item or fallback).strip()


def module_item_meta(item: object) -> str:
    if isinstance(item, dict):
        return str(item.get("meta") or item.get("description") or item.get("detail") or "").strip()
    return ""


def module_list(value: object) -> List[object]:
    if isinstance(value, list):
        return value
    if value is None:
        return []
    return [value]


def module_key(value: object) -> str:
    return re.sub(r"\s+", " ", str(value or "").strip().lower())


def module_slug(value: object, fallback: str) -> str:
    text = str(value or "").strip().lower()
    text = re.sub(r"[^a-z0-9]+", "-", text).strip("-")
    return text or fallback


def module_edge_endpoint(item: Dict[str, Any], *names: str) -> str:
    for name in names:
        value = item.get(name)
        if value is not None and str(value).strip():
            return str(value).strip()
    return ""


def module_identifier(module: Dict[str, Any], fallback: str) -> str:
    return module_edge_endpoint(module, "id", "label", "name", "title") or fallback


def module_aliases(module: Dict[str, Any], fallback: str) -> Set[str]:
    aliases = {module_key(fallback)}
    for name in ["id", "label", "name", "title"]:
        key = module_key(module.get(name))
        if key:
            aliases.add(key)
    return aliases


MODULE_GROUP_RULES: List[Tuple[str, str, Tuple[str, ...]]] = [
    ("preprocess", "Preprocessing", ("preprocess", "normalization", "normalize", "qc", "clean", "matrix", "annotation", "format", "conversion", "tpm", "count")),
    ("deconvolution", "Deconvolution", ("deconvolution", "cibersort", "estimate", "epic", "quantiseq", "timer", "xcell", "mcp", "abundance", "cell fraction")),
    ("scoring", "Signature Scoring", ("signature", "scoring", "score", "ssgsea", "gene set", "pathway", "pca", "z-score", "enrichment")),
    ("modeling", "Subtype and Models", ("cluster", "subtype", "model", "risk", "survival", "lasso", "cox", "classification", "prediction")),
    ("interaction", "Interaction Analysis", ("interaction", "ligand", "receptor", "communication", "network")),
    ("reporting", "Reporting", ("report", "plot", "figure", "visual", "heatmap", "export", "table", "summary")),
    ("resources", "Reference and Setup", ("reference", "setup", "resource", "database", "signature collection", "annotation asset")),
]


def infer_module_group(module: Dict[str, Any], fallback_index: int) -> Tuple[str, str]:
    explicit = module.get("group") or module.get("module_group") or module.get("category") or module.get("section")
    if explicit is not None and str(explicit).strip():
        label = str(explicit).strip()
        return module_slug(label, f"group-{fallback_index + 1}"), label
    text = " ".join(
        str(module.get(name) or "")
        for name in ["id", "label", "name", "title", "description", "summary", "input", "consumes"]
    ).lower()
    methods = " ".join(module_item_label(item) for item in module_list(module.get("methods"))).lower()
    outputs = " ".join(module_item_label(item) for item in module_list(module.get("outputs"))).lower()
    combined = f"{text} {methods} {outputs}"
    for group_id, label, terms in MODULE_GROUP_RULES:
        if any(term in combined for term in terms):
            return group_id, label
    return "analysis", "Analysis Modules"


def parse_module_groups(raw: Dict[str, Any], modules: List[Dict[str, Any]]) -> List[ModuleMapGroup]:
    module_indices_by_key: Dict[str, int] = {}
    for index, module in enumerate(modules):
        fallback = f"module-{index + 1}"
        for alias in module_aliases(module, fallback):
            module_indices_by_key[alias] = index

    assigned: Set[int] = set()
    groups: List[ModuleMapGroup] = []
    raw_groups = [item for item in module_list(raw.get("module_groups")) if isinstance(item, dict)]
    for group_index, item in enumerate(raw_groups):
        label = module_item_label(item, f"Module group {group_index + 1}")
        group_id = str(item.get("id") or module_slug(label, f"group-{group_index + 1}"))
        group = ModuleMapGroup(
            id=group_id,
            label=label,
            description=module_item_meta(item),
            accent=str(item.get("accent")) if item.get("accent") else None,
        )
        requested = module_list(item.get("modules") or item.get("module_ids") or item.get("items"))
        for ref in requested:
            ref_key = module_key(module_edge_endpoint(ref, "id", "label", "name", "title") if isinstance(ref, dict) else ref)
            module_index = module_indices_by_key.get(ref_key)
            if module_index is not None and module_index not in assigned:
                group.modules.append(modules[module_index])
                assigned.add(module_index)
        for module_index, module in enumerate(modules):
            if module_index in assigned:
                continue
            explicit = module.get("group") or module.get("module_group") or module.get("category") or module.get("section")
            if explicit and module_key(explicit) in {module_key(group_id), module_key(label)}:
                group.modules.append(module)
                assigned.add(module_index)
        if group.modules or group.description:
            groups.append(group)

    inferred_by_id: Dict[str, ModuleMapGroup] = {}
    for module_index, module in enumerate(modules):
        if module_index in assigned:
            continue
        group_id, label = infer_module_group(module, module_index)
        group = inferred_by_id.get(group_id)
        if group is None:
            group = ModuleMapGroup(id=group_id, label=label)
            inferred_by_id[group_id] = group
        group.modules.append(module)
        assigned.add(module_index)
    groups.extend(inferred_by_id.values())

    if not groups:
        return [ModuleMapGroup(id="analysis", label="Analysis Modules", modules=modules)]
    return groups


def parse_module_edges(raw: Dict[str, Any], modules: List[Dict[str, Any]]) -> List[Edge]:
    edges: List[Edge] = []
    raw_edges = (
        raw.get("module_edges")
        or raw.get("module_relations")
        or raw.get("logic_edges")
        or raw.get("relations")
        or []
    )
    for item in module_list(raw_edges):
        if not isinstance(item, dict):
            continue
        src = module_edge_endpoint(item, "from", "source", "src")
        dst = module_edge_endpoint(item, "to", "target", "dst")
        if not src or not dst:
            continue
        edges.append(Edge(src=src, dst=dst, label=str(item.get("label") or ""), style=str(item.get("style") or "solid")))

    for module in modules:
        module_id = module_edge_endpoint(module, "id", "label", "name", "title")
        if not module_id:
            continue
        for dependency in module_list(module.get("depends_on") or module.get("after") or module.get("upstream")):
            dependency_id = module_edge_endpoint(dependency, "id", "label", "name", "title") if isinstance(dependency, dict) else str(dependency).strip()
            if dependency_id:
                label = str(dependency.get("label", "")) if isinstance(dependency, dict) else ""
                edges.append(Edge(src=dependency_id, dst=module_id, label=label, style="solid"))
        for downstream in module_list(module.get("feeds_to") or module.get("downstream")):
            downstream_id = module_edge_endpoint(downstream, "id", "label", "name", "title") if isinstance(downstream, dict) else str(downstream).strip()
            if downstream_id:
                label = str(downstream.get("label", "")) if isinstance(downstream, dict) else ""
                edges.append(Edge(src=module_id, dst=downstream_id, label=label, style="solid"))

    deduped: Dict[Tuple[str, str, str], Edge] = {}
    for edge in edges:
        key = (module_key(edge.src), module_key(edge.dst), edge.style)
        current = deduped.get(key)
        if current is None or len(edge.label) > len(current.label):
            deduped[key] = edge
    return list(deduped.values())


def module_box(
    x: float,
    y: float,
    width: float,
    height: float,
    fill: str,
    stroke: str,
    radius: float = 16.0,
    stroke_width: float = 1.7,
    dash: str = "",
) -> str:
    dash_attr = f' stroke-dasharray="{dash}"' if dash else ""
    return (
        f'<rect x="{x:.1f}" y="{y:.1f}" width="{width:.1f}" height="{height:.1f}" '
        f'rx="{radius:.1f}" fill="{fill}" stroke="{stroke}" stroke-width="{stroke_width:.1f}"{dash_attr}/>'
    )


def module_pill(
    label: str,
    x: float,
    y: float,
    width: float,
    theme: Dict[str, str],
    fill_key: str = "panel",
    stroke_key: str = "column_border",
) -> str:
    lines = limit_lines_with_ellipsis(wrap_text_block(label, width - 18, 11), 2, width - 18, 11)
    height = 24 + max(0, len(lines) - 1) * 13
    return "\n".join(
        [
            module_box(x, y, width, height, theme[fill_key], theme[stroke_key], radius=10.0, stroke_width=1.0),
            multiline_text(lines, x + width / 2, y + height / 2 + 1, 11, theme["ink"], "600", 13),
        ]
    )


def module_card_height(module: Dict[str, Any], width: float) -> float:
    title = module_item_label(module, "Module")
    desc = str(module.get("description") or module.get("summary") or "").strip()
    input_text = str(module.get("input") or module.get("consumes") or "").strip()
    methods = module_list(module.get("methods"))
    outputs = module_list(module.get("outputs"))

    height = 24
    height += len(limit_lines_with_ellipsis(wrap_text_block(title, width - 32, 16), 2, width - 32, 16)) * 19
    if desc:
        height += 8 + len(limit_lines_with_ellipsis(wrap_text_block(desc, width - 32, 12), 2, width - 32, 12)) * 15
    if input_text:
        height += 26
    if methods:
        visible_methods = min(len(methods), 12)
        columns = 2 if visible_methods >= 5 else 1
        rows = math.ceil(visible_methods / columns)
        height += 24 + rows * 34
        if len(methods) > visible_methods:
            height += 28
    if outputs:
        height += 26 + min(2, len(outputs)) * 15
    return max(178.0, height + 22)


def render_module_card(module: Dict[str, Any], x: float, y: float, width: float, height: float, theme: Dict[str, str]) -> str:
    parts: List[str] = []
    accent = str(module.get("accent") or theme["process_stroke"])
    title = module_item_label(module, "Module")
    desc = str(module.get("description") or module.get("summary") or "").strip()
    input_text = str(module.get("input") or module.get("consumes") or "").strip()
    methods = module_list(module.get("methods"))
    outputs = module_list(module.get("outputs"))

    parts.append(module_box(x, y, width, height, theme["panel"], theme["lane_border"], radius=16.0, stroke_width=1.4))
    parts.append(f'<rect x="{x:.1f}" y="{y:.1f}" width="{width:.1f}" height="42" rx="16" fill="{theme["column_fill"]}" stroke="{theme["lane_border"]}" stroke-width="1.0"/>')
    parts.append(f'<rect x="{x:.1f}" y="{y + 27:.1f}" width="{width:.1f}" height="15" fill="{theme["panel"]}"/>')
    parts.append(f'<rect x="{x + 14:.1f}" y="{y + 13:.1f}" width="5" height="16" rx="2" fill="{accent}"/>')
    title_lines = limit_lines_with_ellipsis(wrap_text_block(title, width - 50, 16), 2, width - 50, 16)
    parts.append(left_text(title_lines, x + 28, y + 27, 16, theme["ink"], "700", 18))

    cursor_y = y + 54
    if desc:
        desc_lines = limit_lines_with_ellipsis(wrap_text_block(desc, width - 32, 12), 2, width - 32, 12)
        parts.append(left_text(desc_lines, x + 16, cursor_y + 12, 12, theme["muted"], "400", 15))
        cursor_y += len(desc_lines) * 15 + 12
    if input_text:
        lines = limit_lines_with_ellipsis(wrap_text_block(f"Consumes: {input_text}", width - 32, 11), 1, width - 32, 11)
        parts.append(left_text(lines, x + 16, cursor_y + 14, 11, theme["muted"], "700", 13))
        cursor_y += 26

    if methods:
        parts.append(left_text(["Methods"], x + 16, cursor_y + 14, 11, accent, "700", 13))
        cursor_y += 22
        visible_methods = methods[:12]
        columns = 2 if len(visible_methods) >= 5 else 1
        gap = 10.0
        pill_width = (width - 32 - gap * (columns - 1)) / columns
        for index, method in enumerate(visible_methods):
            col = index % columns
            row = index // columns
            label = module_item_label(method, f"Method {index + 1}")
            parts.append(module_pill(label, x + 16 + col * (pill_width + gap), cursor_y + row * 34, pill_width, theme))
        cursor_y += math.ceil(len(visible_methods) / columns) * 34
        if len(methods) > len(visible_methods):
            parts.append(left_text([f"+ {len(methods) - len(visible_methods)} more"], x + 18, cursor_y + 12, 11, theme["muted"], "600", 13))
            cursor_y += 28

    if outputs:
        cursor_y += 4
        output_labels = [module_item_label(item) for item in outputs[:3] if module_item_label(item)]
        output_text = "Outputs: " + "; ".join(output_labels)
        output_lines = limit_lines_with_ellipsis(wrap_text_block(output_text, width - 32, 11), 2, width - 32, 11)
        parts.append(left_text(output_lines, x + 16, cursor_y + 14, 11, theme["output_stroke"], "700", 13))

    return "\n".join(parts)


def module_relation_points(
    src_rect: ModuleCardRect,
    dst_rect: ModuleCardRect,
    region_top: float,
    region_height: float,
    edge_index: int,
) -> List[Tuple[float, float]]:
    offset = (edge_index % 5) * 7.0
    if src_rect.group_index == dst_rect.group_index:
        use_right = src_rect.group_index % 2 == 0
        start = (src_rect.x + src_rect.width, src_rect.cy) if use_right else (src_rect.x, src_rect.cy)
        end = (dst_rect.x + dst_rect.width, dst_rect.cy) if use_right else (dst_rect.x, dst_rect.cy)
        bus_x = src_rect.group_right + 15.0 + offset if use_right else src_rect.group_left - 15.0 - offset
        return [start, (bus_x, start[1]), (bus_x, end[1]), end]

    forward = dst_rect.group_index > src_rect.group_index
    if forward:
        start = (src_rect.x + src_rect.width, src_rect.cy)
        end = (dst_rect.x, dst_rect.cy)
    else:
        start = (src_rect.x, src_rect.cy)
        end = (dst_rect.x + dst_rect.width, dst_rect.cy)

    if abs(dst_rect.group_index - src_rect.group_index) == 1:
        # The vertical leg stays inside the fixed gutter between neighboring groups.
        bus_x = (start[0] + end[0]) / 2
        return [start, (bus_x, start[1]), (bus_x, end[1]), end]

    direction = 1.0 if forward else -1.0
    rail_y = region_top + region_height - 24.0 - offset if forward else region_top + 38.0 + offset
    start_bus_x = start[0] + direction * (18.0 + offset * 0.25)
    end_bus_x = end[0] - direction * (18.0 + offset * 0.25)
    return [start, (start_bus_x, start[1]), (start_bus_x, rail_y), (end_bus_x, rail_y), (end_bus_x, end[1]), end]


def render_module_relation_edges(
    edges: List[Edge],
    module_rects: Dict[str, ModuleCardRect],
    region_top: float,
    region_height: float,
    theme: Dict[str, str],
) -> Tuple[List[str], List[str]]:
    if not edges:
        return [], []

    paths: List[str] = []
    labels: List[str] = []
    rendered = 0
    for index, edge in enumerate(edges):
        src_rect = module_rects.get(module_key(edge.src))
        dst_rect = module_rects.get(module_key(edge.dst))
        if src_rect is None or dst_rect is None or src_rect == dst_rect:
            continue
        points = module_relation_points(src_rect, dst_rect, region_top, region_height, rendered)
        path, _segments = polyline_path(points)
        dash = ' stroke-dasharray="7 5"' if edge.style in {"dashed", "dashed-curved"} else ""
        paths.append(
            f'<path d="{path}" fill="none" stroke="{theme["line"]}" stroke-width="1.8" stroke-linecap="round" stroke-linejoin="round"{dash}/>'
        )
        paths.append(f'<polygon points="{arrow_head(points[-2], points[-1], 7.0)}" fill="{theme["line"]}"/>')

        label = visible_edge_label(edge.label)
        if label and rendered < 15:
            mid = points[len(points) // 2]
            label_lines = limit_lines_with_ellipsis(wrap_text_block(label, 108, 10), 2, 108, 10)
            label_width = max(58.0, min(126.0, max(estimate_text_width(line, 10) for line in label_lines) + 18))
            label_height = 18.0 + max(0, len(label_lines) - 1) * 12.0
            label_x = mid[0] - label_width / 2
            label_y = mid[1] - label_height - 5.0
            labels.append(
                f'<rect x="{label_x:.1f}" y="{label_y:.1f}" width="{label_width:.1f}" height="{label_height:.1f}" rx="7" fill="{theme["panel"]}" stroke="{theme["panel_border"]}" stroke-width="1"/>'
            )
            labels.append(multiline_text(label_lines, label_x + label_width / 2, label_y + label_height / 2 + 1, 10, theme["muted"], "600", 12))
        rendered += 1
    return paths, labels


def render_module_map(raw: Dict[str, Any], theme_override: Optional[str]) -> str:
    theme_name = theme_override or str(raw.get("theme") or "forest-genome")
    if theme_name not in THEMES:
        raise ValueError(f"Unknown theme: {theme_name}")
    theme = THEMES[theme_name]

    title = str(raw.get("title") or "Repository Module Map")
    subtitle = str(raw.get("subtitle") or "Module-oriented bioinformatics workflow")
    spine = [item for item in module_list(raw.get("spine")) if isinstance(item, dict)]
    modules = [item for item in module_list(raw.get("modules")) if isinstance(item, dict)]
    module_groups = parse_module_groups(raw, modules)
    module_edges = parse_module_edges(raw, modules)
    deliverables = module_list(raw.get("deliverables") or raw.get("outputs"))
    sidecars = [item for item in module_list(raw.get("sidecars") or raw.get("side_modules")) if isinstance(item, dict)]
    notes = [str(item).strip() for item in module_list(raw.get("notes")) if str(item).strip()]
    try:
        max_module_edges = int(raw.get("max_module_edges", 15))
    except (TypeError, ValueError):
        max_module_edges = 15
    max_module_edges = max(0, min(15, max_module_edges))
    module_edges = module_edges[:max_module_edges]

    if not spine:
        spine = [
            {"id": "inputs", "label": "Inputs", "kind": "input"},
            {"id": "shared-object", "label": "Shared analysis object", "kind": "bundle"},
            {"id": "modules", "label": "Analysis modules", "kind": "process"},
            {"id": "deliverables", "label": "Deliverables", "kind": "output"},
        ]

    module_group_count = max(1, len(module_groups))
    card_width = 370.0 if module_group_count == 1 else 330.0 if module_group_count <= 3 else 306.0
    group_col_width = card_width + 32.0
    group_gap_x = 64.0 if module_edges else 42.0
    card_gap_y = 20.0
    module_grid_width = module_group_count * group_col_width + max(0, module_group_count - 1) * group_gap_x
    spine_count = len(spine)
    spine_gap = 36.0
    spine_node_width = max(174.0, min(236.0, (max(980.0, module_grid_width) - spine_gap * max(0, spine_count - 1)) / max(1, spine_count)))
    content_width = max(1040.0, module_grid_width, spine_count * spine_node_width + max(0, spine_count - 1) * spine_gap)
    if module_edges:
        content_width = max(content_width, module_grid_width + 150.0)

    panel_x = 24
    panel_y = 24
    content_x = panel_x + 34
    header_height = 74
    spine_y = panel_y + header_height + 28
    spine_h = 86.0
    module_y = spine_y + spine_h + 86
    card_heights_by_key: Dict[str, float] = {}
    group_heights: List[float] = []
    for group in module_groups:
        body_height = 0.0
        for index, module in enumerate(group.modules):
            fallback = f"{group.id}-module-{index + 1}"
            height = module_card_height(module, card_width)
            card_heights_by_key[module_identifier(module, fallback)] = height
            body_height += height
            if index:
                body_height += card_gap_y
        header_space = 58.0 if group.description else 48.0
        group_heights.append(max(150.0, header_space + body_height + 18.0))
    module_group_h = max(240.0, max(group_heights, default=190.0) + 16.0)
    deliverable_y = module_y + module_group_h + 42
    deliverable_h = 0.0
    if deliverables:
        deliverable_h = 112.0
    sidecar_y = deliverable_y + deliverable_h + (34 if sidecars else 0)
    sidecar_h = 0.0
    if sidecars:
        sidecar_h = 118.0 + 42.0 * max(0, math.ceil(len(sidecars) / 3) - 1)
    note_h = 0.0
    if notes:
        note_h = 28.0 + min(3, len(notes)) * 18.0
    content_height = sidecar_y + sidecar_h + note_h + 46
    width = int(content_x + content_width + 34 + panel_x)
    height = int(content_height + panel_y)
    panel_width = width - panel_x * 2
    panel_height = height - panel_y * 2

    title_lines = wrap_text_block(title, panel_width * 0.72, 24)
    subtitle_lines = wrap_text_block(subtitle, panel_width * 0.72, 13)
    parts: List[str] = [
        f'<svg xmlns="http://www.w3.org/2000/svg" version="1.1" width="{width}" height="{height}" viewBox="0 0 {width} {height}">',
        f'<rect x="0" y="0" width="{width}" height="{height}" fill="{theme["page_bg"]}"/>',
        module_box(panel_x, panel_y, panel_width, panel_height, theme["panel"], theme["panel_border"], radius=18.0, stroke_width=1.5),
        f'<rect x="{panel_x}" y="{panel_y}" width="{panel_width}" height="{header_height}" rx="18" fill="{theme["header_fill"]}" stroke="{theme["panel_border"]}" stroke-width="1.5"/>',
        f'<rect x="{panel_x}" y="{panel_y + header_height - 18}" width="{panel_width}" height="18" fill="{theme["panel"]}"/>',
        multiline_text(title_lines, width / 2, panel_y + 29, 24, theme["header_text"], "700", 28),
        multiline_text(subtitle_lines, width / 2, panel_y + 60, 13, theme["header_subtle"], "400", 16),
    ]

    spine_total_w = spine_count * spine_node_width + max(0, spine_count - 1) * spine_gap
    spine_x = content_x + (content_width - spine_total_w) / 2
    spine_centers: List[Tuple[float, float]] = []
    for index, node in enumerate(spine):
        x = spine_x + index * (spine_node_width + spine_gap)
        kind = str(node.get("kind") or "process")
        fill_key, stroke_key = KIND_STYLE.get(kind, KIND_STYLE["process"])
        parts.append(module_box(x, spine_y, spine_node_width, spine_h, theme[fill_key], theme[stroke_key], radius=16.0, stroke_width=2.0))
        label = module_item_label(node, f"Step {index + 1}")
        meta = module_item_meta(node)
        label_lines = limit_lines_with_ellipsis(wrap_text_block(label, spine_node_width - 28, 15), 2, spine_node_width - 28, 15)
        parts.append(multiline_text(label_lines, x + spine_node_width / 2, spine_y + (38 if not meta else 31), 15, theme["ink"], "700", 17))
        if meta:
            meta_lines = limit_lines_with_ellipsis(wrap_text_block(meta, spine_node_width - 28, 11), 1, spine_node_width - 28, 11)
            parts.append(multiline_text(meta_lines, x + spine_node_width / 2, spine_y + 61, 11, theme["muted"], "400", 13))
        spine_centers.append((x + spine_node_width / 2, spine_y + spine_h / 2))

    for index in range(len(spine_centers) - 1):
        start = (spine_centers[index][0] + spine_node_width / 2, spine_centers[index][1])
        end = (spine_centers[index + 1][0] - spine_node_width / 2, spine_centers[index + 1][1])
        path, _segments = polyline_path([start, end])
        parts.append(f'<path d="{path}" fill="none" stroke="{theme["line"]}" stroke-width="2.2" stroke-linecap="round"/>')
        parts.append(f'<polygon points="{arrow_head(start, end)}" fill="{theme["line"]}"/>')

    group_x = content_x + (content_width - module_grid_width) / 2 - 22
    group_w = module_grid_width + 44
    parts.append(module_box(group_x, module_y - 38, group_w, module_group_h + 38, theme["lane_fill"], theme["lane_border"], radius=18.0, stroke_width=1.3))
    parts.append(left_text(["Analysis Modules"], group_x + 18, module_y - 13, 13, theme["ink"], "700", 15))

    module_anchor_index = next((i for i, node in enumerate(spine) if any(term in str(node.get("id", "")).lower() + " " + module_item_label(node).lower() for term in ["module", "analysis", "method"])), max(0, min(len(spine_centers) - 1, len(spine_centers) // 2)))
    start = (spine_centers[module_anchor_index][0], spine_y + spine_h)
    end = (content_x + content_width / 2, module_y - 38)
    path, _segments = polyline_path([start, (start[0], start[1] + 24), (end[0], start[1] + 24), end])
    parts.append(f'<path d="{path}" fill="none" stroke="{theme["line"]}" stroke-width="2.0" stroke-linecap="round"/>')
    parts.append(f'<polygon points="{arrow_head((end[0], start[1] + 24), end)}" fill="{theme["line"]}"/>')

    module_grid_x = content_x + (content_width - module_grid_width) / 2
    module_rects: Dict[str, ModuleCardRect] = {}
    group_renders: List[str] = []
    card_renders: List[str] = []
    for group_index, group in enumerate(module_groups):
        group_col_x = module_grid_x + group_index * (group_col_width + group_gap_x)
        group_col_y = module_y
        group_col_h = module_group_h - 18.0
        accent = group.accent or theme["process_stroke"]
        group_renders.append(
            module_box(group_col_x, group_col_y, group_col_width, group_col_h, theme["panel"], theme["lane_border"], radius=16.0, stroke_width=1.2)
        )
        group_renders.append(f'<rect x="{group_col_x:.1f}" y="{group_col_y:.1f}" width="{group_col_width:.1f}" height="42" rx="16" fill="{theme["column_fill"]}" stroke="{theme["lane_border"]}" stroke-width="1.0"/>')
        group_renders.append(f'<rect x="{group_col_x:.1f}" y="{group_col_y + 28:.1f}" width="{group_col_width:.1f}" height="14" fill="{theme["panel"]}"/>')
        group_renders.append(f'<rect x="{group_col_x + 13:.1f}" y="{group_col_y + 13:.1f}" width="5" height="16" rx="2" fill="{accent}"/>')
        title_lines = limit_lines_with_ellipsis(wrap_text_block(group.label, group_col_width - 42, 13), 2, group_col_width - 42, 13)
        group_renders.append(left_text(title_lines, group_col_x + 26, group_col_y + 25, 13, theme["ink"], "700", 15))
        cursor_y = group_col_y + (58.0 if group.description else 50.0)
        if group.description:
            desc_lines = limit_lines_with_ellipsis(wrap_text_block(group.description, group_col_width - 32, 10), 1, group_col_width - 32, 10)
            group_renders.append(left_text(desc_lines, group_col_x + 16, group_col_y + 48, 10, theme["muted"], "400", 12))
        for stack_index, module in enumerate(group.modules):
            fallback = f"{group.id}-module-{stack_index + 1}"
            card_height = card_heights_by_key.get(module_identifier(module, fallback), module_card_height(module, card_width))
            card_x = group_col_x + 16.0
            rect = ModuleCardRect(
                x=card_x,
                y=cursor_y,
                width=card_width,
                height=card_height,
                group_index=group_index,
                stack_index=stack_index,
                group_left=group_col_x,
                group_right=group_col_x + group_col_width,
            )
            for key_value in [
                module.get("id"),
                module.get("label"),
                module.get("name"),
                module.get("title"),
            ]:
                key = module_key(key_value)
                if key:
                    module_rects[key] = rect
            card_renders.append(render_module_card(module, card_x, cursor_y, card_width, card_height, theme))
            cursor_y += card_height + card_gap_y
    parts.extend(group_renders)
    if module_edges:
        edge_paths, edge_labels = render_module_relation_edges(module_edges, module_rects, module_y, module_group_h, theme)
        parts.extend(edge_paths)
    else:
        edge_labels = []
    parts.extend(card_renders)
    parts.extend(edge_labels)

    if deliverables:
        deliverable_x = content_x + 12
        deliverable_w = content_width - 24
        parts.append(module_box(deliverable_x, deliverable_y, deliverable_w, deliverable_h, theme["output_fill"], theme["output_stroke"], radius=18.0, stroke_width=1.6))
        parts.append(left_text(["Deliverables"], deliverable_x + 18, deliverable_y + 25, 13, theme["output_stroke"], "700", 15))
        start = (content_x + content_width / 2, module_y + module_group_h)
        end = (content_x + content_width / 2, deliverable_y)
        path, _segments = polyline_path([start, end])
        parts.append(f'<path d="{path}" fill="none" stroke="{theme["line"]}" stroke-width="2.0" stroke-linecap="round"/>')
        parts.append(f'<polygon points="{arrow_head(start, end)}" fill="{theme["line"]}"/>')

        visible_deliverables = deliverables[:8]
        cols = min(4, max(1, len(visible_deliverables)))
        gap = 12.0
        pill_w = (deliverable_w - 36 - gap * (cols - 1)) / cols
        for index, item in enumerate(visible_deliverables):
            col = index % cols
            row = index // cols
            label = module_item_label(item, f"Output {index + 1}")
            parts.append(module_pill(label, deliverable_x + 18 + col * (pill_w + gap), deliverable_y + 42 + row * 34, pill_w, theme, fill_key="panel", stroke_key="output_stroke"))

    if sidecars:
        side_x = content_x + 12
        side_w = content_width - 24
        parts.append(module_box(side_x, sidecar_y, side_w, sidecar_h, theme["note_fill"], theme["note_border"], radius=16.0, stroke_width=1.3, dash="7 5"))
        parts.append(left_text(["Side / Optional Modules"], side_x + 18, sidecar_y + 24, 13, theme["note_border"], "700", 15))
        cols = min(3, max(1, len(sidecars)))
        gap = 12.0
        pill_w = (side_w - 36 - gap * (cols - 1)) / cols
        for index, item in enumerate(sidecars[:9]):
            col = index % cols
            row = index // cols
            label = module_item_label(item, f"Side module {index + 1}")
            parts.append(module_pill(label, side_x + 18 + col * (pill_w + gap), sidecar_y + 42 + row * 34, pill_w, theme, fill_key="panel", stroke_key="note_border"))

    if notes:
        note_y = sidecar_y + sidecar_h + 18 if sidecars else deliverable_y + deliverable_h + 18
        note_lines = []
        for note in notes[:3]:
            note_lines.extend(wrap_text_block(note, content_width - 36, 11)[:1])
        parts.append(left_text(note_lines, content_x + 18, note_y + 14, 11, theme["muted"], "400", 15))

    parts.append("</svg>")
    return "\n".join(parts)
