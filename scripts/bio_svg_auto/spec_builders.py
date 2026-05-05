from .evidence import *
from bio_svg_renderer.scientific_layout import (
    SCIENTIFIC_LAYOUT_FAMILIES,
    scientific_layout_candidates_from_counts,
)
from bio_svg_renderer.dense_layout import dense_layout_candidates
from bio_svg_renderer.dense_aesthetics import dense_aesthetic_candidates
from bio_svg_renderer.dense_dag import dense_dag_candidates
from bio_svg_renderer.dense_scene import dense_scene_plan, dense_scene_visible_edges

def auto_slug(value: object, fallback: str) -> str:
    text = str(value or "").strip().lower()
    text = re.sub(r"[^a-z0-9]+", "-", text).strip("-")
    return text or fallback


AUTO_MODULE_GROUP_RULES: List[Tuple[str, str, Tuple[str, ...]]] = [
    ("preprocess", "Preprocessing", ("preprocess", "normalization", "normalize", "qc", "clean", "matrix", "annotation", "format", "conversion", "tpm", "count")),
    ("deconvolution", "Deconvolution", ("deconvolution", "cibersort", "estimate", "epic", "quantiseq", "timer", "xcell", "mcp", "abundance", "cell fraction", "immune")),
    ("scoring", "Signature Scoring", ("signature", "scoring", "score", "ssgsea", "gene set", "pathway", "pca", "z-score", "enrichment")),
    ("modeling", "Subtype and Models", ("cluster", "subtype", "model", "risk", "survival", "lasso", "cox", "classification", "prediction")),
    ("interaction", "Interaction Analysis", ("interaction", "ligand", "receptor", "communication", "network")),
    ("reporting", "Reporting", ("report", "plot", "figure", "visual", "heatmap", "export", "table", "summary")),
    ("analysis", "Analysis Modules", ()),
]

STRICT_WORKFLOW_STYLES = {"snakemake", "nextflow", "wdl", "cwl", "galaxy"}


def auto_module_group_for_stage(label: str) -> Tuple[str, str]:
    lower = label.lower()
    for group_id, group_label, terms in AUTO_MODULE_GROUP_RULES:
        if terms and any(term in lower for term in terms):
            return group_id, group_label
    return "analysis", "Analysis Modules"


def stage_output_hint(label: str) -> str:
    lower = label.lower()
    if any(term in lower for term in ["matrix", "quantification", "counts", "tpm", "normalization"]):
        return "prepared matrix"
    if "deconvolution" in lower or "immune" in lower:
        return "cell fractions / immune scores"
    if "signature" in lower or "scoring" in lower or "score" in lower:
        return "signature score matrix"
    if any(term in lower for term in ["cluster", "subtype"]):
        return "cluster / subtype assignments"
    if any(term in lower for term in ["model", "risk", "survival", "cox", "lasso"]):
        return "model scores"
    if any(term in lower for term in ["ligand", "receptor", "interaction"]):
        return "interaction table"
    if any(term in lower for term in ["report", "plot", "figure", "visual"]):
        return "figures / report assets"
    return "stage result table"


def module_methods_for_stage(stage_label: str, matched_tools: Sequence[Dict[str, object]]) -> List[str]:
    meta = stage_tool_meta(stage_label, matched_tools)
    if not meta:
        return []
    parts = [part.strip() for part in re.split(r"[,;/]", meta) if part.strip()]
    return ordered_unique(parts)[:8]


def should_use_auto_module_map(
    context: Dict[str, object],
    repo_style: str,
    stages: Sequence[str],
    matched_tools: Sequence[Dict[str, object]],
    workflow_summary: Sequence[Dict[str, object]],
    side_plans: Sequence[Dict[str, str]],
) -> bool:
    if repo_style in STRICT_WORKFLOW_STYLES:
        return False
    if repo_style not in {"r-analysis", "cli-toolkit"}:
        return False
    downstream_count = sum(1 for label in stages if is_downstream_analysis_stage(label))
    source_count = len([item for item in context.get("source_files", []) if str(item).strip()])
    tool_count = len([item for item in matched_tools if str(item.get("id", "")).strip()])
    return (
        len(stages) >= 8
        or downstream_count >= 4
        or len(side_plans) >= 2
        or len(workflow_summary) >= 12
        or source_count >= 12
        or tool_count >= 4
    )


def selected_module_edges(stages: Sequence[str], module_ids: Sequence[str], shared_after_index: Optional[int]) -> List[Dict[str, str]]:
    edges: List[Dict[str, str]] = []
    max_edges = 15

    def add(src_index: int, dst_index: int, label: str, style: str = "solid") -> None:
        if src_index == dst_index or src_index < 0 or dst_index < 0:
            return
        if src_index >= len(module_ids) or dst_index >= len(module_ids) or len(edges) >= max_edges:
            return
        edge = {"from": module_ids[src_index], "to": module_ids[dst_index], "label": label, "style": style}
        key = (edge["from"], edge["to"], edge["style"])
        if key not in {(item["from"], item["to"], item.get("style", "solid")) for item in edges}:
            edges.append(edge)

    sequential_stop = shared_after_index if shared_after_index is not None else min(2, len(stages) - 1)
    for index in range(max(0, sequential_stop)):
        add(index, index + 1, stage_transition_label(stages[index], stages[index + 1]))

    def find_index(*terms: str) -> Optional[int]:
        for index, label in enumerate(stages):
            lower = label.lower()
            if any(term in lower for term in terms):
                return index
        return None

    deconv = find_index("deconvolution", "immune profiling", "cell fraction")
    scoring = find_index("signature", "scoring", "score")
    subtype = find_index("cluster", "subtype")
    modeling = find_index("model", "risk", "survival", "cox", "lasso")
    interaction = find_index("ligand", "receptor", "interaction")
    reporting = find_index("report", "plot", "figure", "visual")

    if deconv is not None and subtype is not None:
        add(deconv, subtype, "cell fractions")
    if scoring is not None and subtype is not None:
        add(scoring, subtype, "scores")
    if scoring is not None and modeling is not None:
        add(scoring, modeling, "signature scores")
    if deconv is not None and modeling is not None:
        add(deconv, modeling, "immune features")
    if subtype is not None and modeling is not None:
        add(subtype, modeling, "subtype labels")
    if interaction is not None and reporting is not None:
        add(interaction, reporting, "interaction results")

    report_sources = [index for index in [deconv, scoring, subtype, modeling] if index is not None]
    for index in report_sources:
        if reporting is not None:
            add(index, reporting, "summaries")

    return edges[:max_edges]


def module_map_stage_candidates(stages: Sequence[str], workflow_summary: Sequence[Dict[str, object]], limit: int = 12) -> List[str]:
    candidates: List[str] = list(stages)
    if len(candidates) < 8:
        for item in workflow_summary:
            name = compact_identifier_label(str(item.get("name") or item.get("source") or ""))
            stage = str(item.get("stage") or "").strip()
            label = name or stage
            if label and label.lower() not in GENERIC_STAGE_LABELS:
                candidates.append(label)
    return ordered_unique(candidates)[:limit]


def build_module_map_spec(
    source_desc: str,
    repo_name: str,
    repo_style: str,
    bio_domain: str,
    domain_rule: Optional[Dict[str, object]],
    entry_label: str,
    entry_meta: Optional[str],
    input_items: Sequence[str],
    output_items: Sequence[str],
    stages: Sequence[str],
    workflow_summary: Sequence[Dict[str, object]],
    matched_tools: Sequence[Dict[str, object]],
    side_plans: Sequence[Dict[str, str]],
    ledger: Dict[str, object],
    shared_after_index: Optional[int],
    title_override: Optional[str],
    theme_override: Optional[str],
) -> Dict[str, object]:
    shared_label = shared_intermediate_label(bio_domain, ledger)
    module_stages = module_map_stage_candidates(stages, workflow_summary)
    modules: List[Dict[str, object]] = []
    module_ids: List[str] = []
    group_modules: Dict[str, List[str]] = {}
    group_labels: Dict[str, str] = {}
    for index, stage in enumerate(module_stages):
        module_id = f"module-{index + 1}-{auto_slug(stage, 'stage')[:28]}"
        module_ids.append(module_id)
        group_id, group_label = auto_module_group_for_stage(stage)
        group_modules.setdefault(group_id, []).append(module_id)
        group_labels[group_id] = group_label
        if shared_after_index is not None and index > shared_after_index:
            input_text = shared_label
        elif index == 0:
            input_text = " / ".join(input_items[:2]) if input_items else "project inputs"
        else:
            input_text = stage_output_hint(module_stages[index - 1])
        module: Dict[str, object] = {
            "id": module_id,
            "label": stage,
            "group": group_id,
            "input": input_text,
            "outputs": [stage_output_hint(stage)],
        }
        methods = module_methods_for_stage(stage, matched_tools)
        if methods:
            module["methods"] = methods
        modules.append(module)

    module_groups = [
        {"id": group_id, "label": group_labels[group_id], "modules": module_ids}
        for group_id, module_ids in group_modules.items()
    ]
    module_edges = selected_module_edges(module_stages, module_ids, shared_after_index)
    sidecars = [
        {"id": f"side-{index + 1}", "label": plan["label"], "meta": plan.get("detail", "")}
        for index, plan in enumerate(side_plans[:6])
    ]

    title = title_override or f"{repo_name} module map"
    domain_hint = f" - {domain_rule['label']}" if domain_rule else ""
    subtitle = f"Auto-generated toolkit/module overview from {'GitHub URL' if is_github_url(source_desc) else 'local repository'} analysis{domain_hint}"
    ledger["diagram_type_preference"] = "module-map"
    ledger["module_map_reason"] = "complex toolkit/package style with shared objects and parallel analysis modules"
    return {
        "diagram_type": "module-map",
        "title": title,
        "subtitle": subtitle,
        "theme": theme_override or "forest-genome",
        "max_module_edges": 15,
        "spine": [
            {"id": "inputs", "label": "Input data", "meta": " / ".join(input_items[:2]), "kind": "input"},
            {"id": "entry", "label": entry_label, "meta": entry_meta or repo_style, "kind": "process"},
            {"id": "shared-object", "label": shared_label, "meta": "shared downstream object", "kind": "bundle"},
            {"id": "analysis-modules", "label": "Analysis modules", "meta": "grouped method families", "kind": "process"},
            {"id": "deliverables", "label": "Deliverables", "meta": "tables / plots / reports", "kind": "output"},
        ],
        "module_groups": module_groups,
        "modules": modules,
        "module_edges": module_edges,
        "deliverables": list(output_items[:8]),
        "sidecars": sidecars,
        "notes": [
            "Module-map draft: use key arrows for true module result/dependency flow, not shared-input fan-out."
        ],
        "_interpretation": ledger,
    }


def schematic_stage_matches(label: str, terms: Sequence[str]) -> bool:
    lower = label.lower()
    return any(term in lower for term in terms)


def schematic_stage_is_preparation(label: str) -> bool:
    return schematic_stage_matches(
        label,
        (
            "qc",
            "preprocess",
            "trim",
            "alignment",
            "mapping",
            "quantification",
            "count",
            "matrix",
            "normalization",
            "normalisation",
            "annotation",
            "import",
            "format",
        ),
    )


def schematic_stage_is_reporting(label: str) -> bool:
    return schematic_stage_matches(label, ("report", "plot", "figure", "visual", "export", "dashboard", "summary"))


def schematic_node(
    node_id: str,
    label: str,
    meta: str = "",
    kind: str = "process",
    methods: Optional[Sequence[str]] = None,
    evidence: str = "",
) -> Dict[str, object]:
    item: Dict[str, object] = {"id": node_id, "label": label, "kind": kind}
    if meta:
        item["meta"] = meta
    method_list = [str(value).strip() for value in methods or [] if str(value).strip()]
    if method_list:
        item["methods"] = method_list[:8]
    if evidence:
        item["evidence"] = evidence
    return item


def schematic_stage_node(
    stage_label: str,
    index: int,
    prefix: str,
    matched_tools: Sequence[Dict[str, object]],
    workflow_summary: Sequence[Dict[str, object]],
    ledger: Dict[str, object],
    kind: str = "process",
) -> Dict[str, object]:
    evidence_files = [str(item) for item in ledger.get("evidence_files", []) if str(item).strip()]
    evidence = stage_evidence_source(stage_label, workflow_summary, evidence_files)
    return schematic_node(
        f"{prefix}-{index + 1}-{auto_slug(stage_label, 'stage')[:30]}",
        stage_label,
        stage_output_hint(stage_label),
        kind,
        module_methods_for_stage(stage_label, matched_tools),
        evidence,
    )


def schematic_select_stages(stages: Sequence[str], terms: Sequence[str], used: Optional[set] = None, limit: int = 2) -> List[str]:
    used = used or set()
    labels = [stage for stage in stages if stage not in used and schematic_stage_matches(stage, terms)]
    return ordered_unique(labels)[:limit]


def schematic_build_mode_panels(
    context: Dict[str, object],
    input_items: Sequence[str],
    stages: Sequence[str],
    shared_label: str,
    matched_tools: Sequence[Dict[str, object]],
    workflow_summary: Sequence[Dict[str, object]],
    ledger: Dict[str, object],
) -> Tuple[List[Dict[str, object]], List[str]]:
    signal = planning_signal_text(context, matched_tools, workflow_summary)
    input_blob = " ".join(input_items).lower()
    has_raw_reads = any(term in signal or term in input_blob for term in ["fastq", "fq.gz", "reads", "raw data"])
    has_direct_object = (
        any(
            term in input_blob
            for term in [
                "matrix",
                "abundance",
                "tpm",
                "counts",
                "bam",
                "cram",
                "vcf",
                "h5ad",
                "seurat",
                "object",
            ]
        )
        or any(
            term in signal
            for term in [
                "input matrix",
                "matrix input",
                "count matrix",
                "counts matrix",
                "abundance matrix",
                "--matrix",
                "--bam",
                "--cram",
                "--vcf",
                "--h5ad",
                "precomputed",
            ]
        )
    )
    mode_signal = any(term in signal for term in [" mode", "subcommand", "command", "profile", "method", "pipeline", "workflow", "runner"])
    evidence_files = [str(item) for item in ledger.get("evidence_files", []) if str(item).strip()]
    fallback_evidence = evidence_files[0] if evidence_files else "repository evidence"
    panels: List[Dict[str, object]] = []
    used_stages: List[str] = []

    def add_stage_nodes(prefix: str, selected: Sequence[str], fallback_label: str, fallback_meta: str) -> List[Dict[str, object]]:
        nodes: List[Dict[str, object]] = []
        for stage in selected[:1]:
            used_stages.append(stage)
            nodes.append(schematic_stage_node(stage, len(nodes), prefix, matched_tools, workflow_summary, ledger))
        if not nodes:
            nodes.append(schematic_node(f"{prefix}-1", fallback_label, fallback_meta, "process", evidence=fallback_evidence))
        return nodes

    if has_raw_reads and has_direct_object:
        raw_stages = schematic_select_stages(
            stages,
            ("qc", "preprocess", "trim", "alignment", "mapping", "quantification", "count", "abundance"),
            limit=2,
        )
        direct_stages = schematic_select_stages(
            stages,
            ("matrix", "normalization", "normalisation", "annotation", "import", "format"),
            set(raw_stages),
            limit=2,
        )
        panels.append(
            {
                "id": "raw-data-mode",
                "label": "Raw-data mode",
                "meta": f"builds {shared_label}",
                "nodes": add_stage_nodes("raw-mode", raw_stages, "Raw data processing", "QC, mapping, or quantification"),
            }
        )
        panels.append(
            {
                "id": "direct-object-mode",
                "label": "Precomputed-object mode",
                "meta": f"formats {shared_label}",
                "nodes": add_stage_nodes("object-mode", direct_stages, "Object import / formatting", "direct matrix, table, or object input"),
            }
        )
    elif has_direct_object:
        direct_stages = schematic_select_stages(
            stages,
            ("matrix", "normalization", "normalisation", "annotation", "import", "format", "filter", "variant", "vcf", "bam"),
            limit=1,
        )
        panels.append(
            {
                "id": "object-input-mode",
                "label": "Input-object mode",
                "meta": f"prepares {shared_label}",
                "nodes": add_stage_nodes("object-mode", direct_stages, "Input object preparation", "validation, filtering, or annotation"),
            }
        )
    else:
        prep_stages = [
            stage
            for stage in stages
            if schematic_stage_is_preparation(stage) and not schematic_stage_is_reporting(stage)
        ][:2]
        if prep_stages and (mode_signal or len(stages) >= 5):
            panels.append(
                {
                    "id": "preparation-path",
                    "label": "Preparation path",
                    "meta": f"creates {shared_label}",
                    "nodes": add_stage_nodes("prep", prep_stages, "Input preparation", "validation, import, or normalization"),
                }
            )

    return panels[:2], ordered_unique(used_stages)


def schematic_core_stage_labels(stages: Sequence[str], used_stages: Sequence[str], limit: int) -> List[str]:
    used = set(used_stages)
    downstream = [
        stage
        for stage in stages
        if stage not in used and is_downstream_analysis_stage(stage) and not schematic_stage_is_reporting(stage)
    ]
    analysis = [
        stage
        for stage in stages
        if stage not in used and not schematic_stage_is_preparation(stage) and not schematic_stage_is_reporting(stage)
    ]
    reporting = [stage for stage in stages if stage not in used and schematic_stage_is_reporting(stage)]
    labels = ordered_unique(downstream + analysis + reporting)
    if not labels:
        labels = ordered_unique([stage for stage in stages if stage not in used] or list(stages))
    return labels[:limit]


def dense_prompt_signal(request_text: Optional[str]) -> bool:
    text = str(request_text or "").lower()
    return any(
        term in text
        for term in [
            "dense",
            "detailed",
            "small box",
            "small boxes",
            "method flowchart",
            "logic",
            "reference figure",
            "paper flowchart",
            "gpt image",
            "gpt-image",
            "image 2",
            "image2",
            "scientific illustration",
            "密集",
            "详细",
            "小方框",
            "小框",
            "逻辑",
            "严谨",
            "参考图",
            "流程图",
            "科研图",
            "多样",
            "丰富",
            "漂亮",
            "像gpt",
        ]
    )


def rich_scientific_figure_prompt_signal(request_text: Optional[str]) -> bool:
    text = str(request_text or "").lower()
    return any(
        term in text
        for term in [
            "gpt image",
            "gpt-image",
            "image 2",
            "image2",
            "scientific illustration",
            "scientific figure",
            "科研图",
            "多样",
            "丰富",
            "漂亮",
            "像gpt",
        ]
    )


def should_use_auto_dense_flowchart(
    context: Dict[str, object],
    repo_style: str,
    stages: Sequence[str],
    matched_tools: Sequence[Dict[str, object]],
    workflow_summary: Sequence[Dict[str, object]],
    side_plans: Sequence[Dict[str, str]],
    request_text: Optional[str] = None,
) -> bool:
    if repo_style in STRICT_WORKFLOW_STYLES:
        return False
    source_count = len([item for item in context.get("source_files", []) if str(item).strip()])
    docs_present = bool(str(context.get("readme_text", "")).strip() or str(context.get("docs_text", "")).strip())
    package_like = repo_style in {"r-analysis", "cli-toolkit"} or (repo_style == "mixed-repo" and docs_present)
    if not package_like:
        return dense_prompt_signal(request_text) and (len(stages) >= 8 or len(workflow_summary) >= 10)
    tool_count = len([item for item in matched_tools if str(item.get("id", "")).strip()])
    downstream_count = sum(1 for label in stages if is_downstream_analysis_stage(label))
    method_families = len(
        {
            str(item.get("stage") or item.get("operation") or item.get("category") or "").strip().lower()
            for item in matched_tools
            if str(item.get("stage") or item.get("operation") or item.get("category") or "").strip()
        }
    )
    complexity_score = 0
    complexity_score += 3 if len(workflow_summary) >= 18 else 2 if len(workflow_summary) >= 12 else 1 if len(workflow_summary) >= 8 else 0
    complexity_score += 2 if len(stages) >= 10 else 1 if len(stages) >= 7 else 0
    complexity_score += 2 if tool_count >= 8 else 1 if tool_count >= 5 else 0
    complexity_score += 1 if downstream_count >= 3 else 0
    complexity_score += 1 if len(side_plans) >= 2 else 0
    complexity_score += 1 if source_count >= 24 else 0
    complexity_score += 1 if method_families >= 4 else 0
    if dense_prompt_signal(request_text):
        complexity_score += 3
    return complexity_score >= 5


def dense_stage_section(label: str) -> str:
    if schematic_stage_is_reporting(label):
        return "outputs"
    if schematic_stage_is_preparation(label):
        return "preparation"
    if is_downstream_analysis_stage(label):
        return "downstream"
    return "core-methods"


def dense_summary_label(item: Dict[str, object]) -> str:
    name = str(item.get("name") or "").strip()
    source = str(item.get("source") or "").strip()
    stage = str(item.get("stage") or "").strip()
    if name:
        return compact_identifier_label(name)
    if source:
        return compact_identifier_label(Path(source).name)
    return stage or "Workflow step"


def dense_summary_meta(item: Dict[str, object]) -> str:
    stage = str(item.get("stage") or "").strip()
    source = str(item.get("source") or "").strip()
    if stage and source:
        return f"{stage}; {Path(source).name}"
    return stage or Path(source).name if source else ""


def dense_method_labels_from_summary(item: Dict[str, object], limit: int = 4) -> List[str]:
    values: List[str] = []
    for key in ["functions", "commands", "tools", "rules", "processes"]:
        raw_values = item.get(key)
        if isinstance(raw_values, list):
            values.extend(compact_identifier_label(str(value)) for value in raw_values if str(value).strip())
    return ordered_unique([value for value in values if value])[:limit]


def dense_tool_label(tool: Dict[str, object]) -> str:
    return compact_identifier_label(str(tool.get("id") or tool.get("name") or tool.get("operation") or "method"))


def dense_shape_for_section(section: str, label: str, kind: str = "process") -> str:
    lower = label.lower()
    if kind == "output" or section == "outputs" or "output" in section:
        return "round"
    if any(term in lower for term in ["merge", "integrat", "combine", "filter", "select", "decision", "choose", "threshold"]):
        return "diamond"
    if any(term in lower for term in ["matrix", "object", "table", "reference", "collection", "database", "index"]):
        return "stack"
    if section == "core-methods" or section.startswith("methods-"):
        return "worker"
    if section in {"downstream", "validation", "reports"} and any(term in lower for term in ["report", "plot", "figure", "visual", "statistic", "qc"]):
        return "tag"
    return "rect"


def dense_layout_candidates_for_spec(
    groups: Sequence[Dict[str, object]],
    nodes: Sequence[Dict[str, object]],
    edges: Sequence[Dict[str, object]],
    requested_family: str = "",
) -> List[Dict[str, object]]:
    grouped_nodes: Dict[str, List[Dict[str, object]]] = {}
    for node in nodes:
        grouped_nodes.setdefault(str(node.get("group") or "workflow"), []).append(dict(node))
    candidate_groups: List[Dict[str, object]] = []
    for group in groups:
        copy = dict(group)
        copy["nodes"] = grouped_nodes.get(str(group.get("id") or ""), [])
        candidate_groups.append(copy)
    return dense_layout_candidates(candidate_groups, list(edges), requested_family)


def dense_aesthetic_candidates_for_spec(
    groups: Sequence[Dict[str, object]],
    nodes: Sequence[Dict[str, object]],
    edges: Sequence[Dict[str, object]],
    layout_candidates: Sequence[Dict[str, object]],
    requested_family: str = "",
    requested_variant: str = "",
) -> List[Dict[str, object]]:
    grouped_nodes: Dict[str, List[Dict[str, object]]] = {}
    for node in nodes:
        grouped_nodes.setdefault(str(node.get("group") or "workflow"), []).append(dict(node))
    candidate_groups: List[Dict[str, object]] = []
    for group in groups:
        copy = dict(group)
        copy["nodes"] = grouped_nodes.get(str(group.get("id") or ""), [])
        candidate_groups.append(copy)
    return dense_aesthetic_candidates(candidate_groups, list(edges), layout_candidates, requested_family, requested_variant)


def dense_dag_candidates_for_spec(
    groups: Sequence[Dict[str, object]],
    nodes: Sequence[Dict[str, object]],
    edges: Sequence[Dict[str, object]],
    requested_variant: str = "",
) -> List[Dict[str, object]]:
    grouped_nodes: Dict[str, List[Dict[str, object]]] = {}
    for node in nodes:
        grouped_nodes.setdefault(str(node.get("group") or "workflow"), []).append(dict(node))
    candidate_groups: List[Dict[str, object]] = []
    for group in groups:
        copy = dict(group)
        copy["nodes"] = grouped_nodes.get(str(group.get("id") or ""), [])
        candidate_groups.append(copy)
    return dense_dag_candidates(candidate_groups, list(edges), requested_variant)


def dense_visual_candidates_for_spec(
    nodes: Sequence[Dict[str, object]],
    edges: Sequence[Dict[str, object]],
    variant: str,
    intensity: str,
) -> List[Dict[str, object]]:
    outgoing: Dict[str, int] = {}
    incoming: Dict[str, int] = {}
    for edge in edges:
        src = str(edge.get("from") or "")
        dst = str(edge.get("to") or "")
        if src:
            outgoing[src] = outgoing.get(src, 0) + 1
        if dst:
            incoming[dst] = incoming.get(dst, 0) + 1
    best: Optional[Dict[str, object]] = None
    best_score = -999.0
    best_reasons: List[str] = []
    for node in nodes:
        node_id = str(node.get("id") or "")
        signal = f"{node_id} {node.get('label') or ''} {node.get('kind') or ''} {node.get('shape') or ''} {node.get('group') or ''}".lower()
        fanout = outgoing.get(node_id, 0)
        fanin = incoming.get(node_id, 0)
        score = fanout * 2.2 + fanin * 1.1
        reasons: List[str] = []
        if fanout >= 3:
            reasons.append(f"high fan-out ({fanout})")
        if fanin >= 3:
            reasons.append(f"high merge degree ({fanin})")
        if str(node.get("kind") or "") == "bundle" or str(node.get("shape") or "") == "stack":
            score += 4.0
            reasons.append("shared object / bundle")
        if any(term in signal for term in ["shared", "matrix", "object", "feature", "profile", "table", "model"]):
            score += 2.2
            reasons.append("shared analytical object label")
        if str(node.get("kind") or "") in {"output", "terminal", "report"} or str(node.get("group") or "").lower() in {"outputs", "reports"}:
            score -= 5.0
        if str(node.get("kind") or "") == "input":
            score -= 1.5
        if score > best_score:
            best = node
            best_score = score
            best_reasons = reasons or ["highest graph centrality among visible nodes"]
    return [
        {
            "family": "colorful-bio-figure",
            "variant": variant or "graphical-map",
            "intensity": intensity,
            "score": round(9.1 + min(0.7, max(0.0, best_score) / 30.0), 2),
            "rank": 1,
            "selected": True,
            "focal_anchor": str(best.get("id") or "") if best else "",
            "focal_label": str(best.get("label") or "") if best else "",
            "focal_score": round(best_score, 2),
            "composition": "focal-hub-map",
            "motif_score": 9.4 if len(nodes) >= 28 else 8.4,
            "reasons": [
                "explicit rich-color SVG profile",
                "paper-intensity illustration layer keeps graph nodes and edges editable",
                *best_reasons,
            ],
            "penalties": [],
        }
    ]


def dense_grouped_scene_items(
    groups: Sequence[Dict[str, object]],
    nodes: Sequence[Dict[str, object]],
) -> List[Dict[str, object]]:
    grouped_nodes: Dict[str, List[Dict[str, object]]] = {}
    for node in nodes:
        grouped_nodes.setdefault(str(node.get("group") or "workflow"), []).append(dict(node))
    scene_groups: List[Dict[str, object]] = []
    for group in groups:
        copy = dict(group)
        copy["nodes"] = grouped_nodes.get(str(group.get("id") or ""), [])
        scene_groups.append(copy)
    return scene_groups


def dense_scene_candidates_for_spec(
    groups: Sequence[Dict[str, object]],
    nodes: Sequence[Dict[str, object]],
    edges: Sequence[Dict[str, object]],
    style_profile: str,
    visual_intensity: str,
    scene_boldness: str,
    scene_family: Optional[str] = None,
    scene_variant: Optional[str] = None,
    ledger: Optional[Dict[str, object]] = None,
) -> Tuple[List[Dict[str, object]], List[Dict[str, object]], List[Dict[str, object]], List[Dict[str, object]], str]:
    scene_groups = dense_grouped_scene_items(groups, nodes)
    raw = {
        "dense_style_profile": style_profile,
        "dense_visual_intensity": visual_intensity,
        "dense_scene_boldness": scene_boldness,
    }
    if scene_family:
        raw["dense_scene_family"] = scene_family
    if scene_variant:
        raw["dense_scene_variant"] = scene_variant
    if ledger:
        raw["_interpretation"] = ledger
    plan = dense_scene_plan(scene_groups, edges, raw, style_profile, visual_intensity)
    dense_scene_visible_edges(edges, plan)
    return (
        list(plan.get("scene_candidates") or []),
        list(plan.get("visual_compression_map") or []),
        list(plan.get("visual_storyboard") or []),
        list(plan.get("suppressed_edges") or []),
        str(plan.get("scene_diversity_signature") or ""),
    )


def dense_group_role(group: str, groups: Sequence[Dict[str, object]]) -> str:
    for item in groups:
        if str(item.get("id")) == group:
            return str(item.get("scene_role") or "")
    return ""


def dense_primary_group(groups: Sequence[Dict[str, object]], role: str, fallback: str) -> str:
    for item in groups:
        if str(item.get("scene_role") or "") == role:
            return str(item.get("id") or fallback)
    return fallback


def dense_scene_group_for_stage(label: str, groups: Sequence[Dict[str, object]]) -> str:
    section = dense_stage_section(label)
    if section == "preparation":
        return dense_primary_group(groups, "prep-zone", "preparation")
    if section == "downstream":
        return dense_primary_group(groups, "validation-panel", "validation")
    if section == "outputs":
        return dense_primary_group(groups, "output-terminal", "outputs")
    family_id, _family_label = auto_module_group_for_stage(label)
    preferred = {
        "deconvolution": "methods-deconvolution",
        "scoring": "methods-scoring",
        "modeling": "methods-modeling",
        "interaction": "methods-interaction",
        "reporting": "reports",
    }.get(family_id, "core-methods")
    group_ids = {str(item.get("id")) for item in groups}
    if preferred in group_ids:
        return preferred
    if family_id == "reporting":
        return dense_primary_group(groups, "result-panel", "reports")
    return dense_primary_group(groups, "method-cluster", "core-methods")


def dense_visual_role_for_node(group: str, kind: str, shape: str) -> str:
    if kind == "input":
        return "sample-rail"
    if kind in {"output", "terminal"}:
        return "output-terminal"
    if kind == "bundle" or shape == "stack":
        return "hero-object"
    if kind == "decision" or shape == "diamond":
        return "validation-panel"
    if "method" in group or shape == "worker":
        return "method-cluster"
    if group in {"reports", "validation"}:
        return "result-panel"
    return "prep-zone" if group in {"preparation", "shared-object"} else "method-cluster"


def dense_scene_groups_for_spec(
    stages: Sequence[str],
    workflow_summary: Sequence[Dict[str, object]],
    matched_tools: Sequence[Dict[str, object]],
    side_plans: Sequence[Dict[str, str]],
    output_items: Sequence[str],
    ledger: Dict[str, object],
    style_profile: str,
) -> List[Dict[str, object]]:
    groups: List[Dict[str, object]] = [
        {
            "id": "inputs",
            "label": "Inputs and entry",
            "style": "dashed",
            "layout": "paired-inputs",
            "columns": 1,
            "scene_role": "sample-rail",
        }
    ]
    stage_text = " ".join(str(item) for item in stages).lower()
    summary_text = " ".join(
        " ".join(str(value) for value in item.values())
        for item in workflow_summary[:24]
        if isinstance(item, dict)
    ).lower()
    tool_text = " ".join(
        " ".join(str(value) for value in item.values())
        for item in matched_tools[:30]
        if isinstance(item, dict)
    ).lower()
    signal = " ".join([stage_text, summary_text, tool_text])
    prep_present = any(dense_stage_section(stage) == "preparation" for stage in stages) or any(
        term in signal for term in ["qc", "normal", "filter", "format", "import", "annotation", "matrix"]
    )
    if prep_present:
        groups.append(
            {
                "id": "preparation",
                "label": "Preparation / QC",
                "style": "dashed",
                "layout": "process-region",
                "columns": 2,
                "scene_role": "prep-zone",
            }
        )
    shared_terms = ["shared", "matrix", "object", "feature", "profile", "table", "vcf", "bam", "h5ad"]
    if any(term in signal for term in shared_terms) or ledger.get("shared_downstream_regions"):
        groups.append(
            {
                "id": "shared-object",
                "label": "Shared analytical object",
                "style": "dashed",
                "layout": "process-region",
                "columns": 2,
                "scene_role": "prep-zone",
            }
        )

    family_candidates: List[Tuple[str, str, int]] = []
    family_meta = {
        "deconvolution": ("methods-deconvolution", "Deconvolution / profiling"),
        "scoring": ("methods-scoring", "Signature / scoring methods"),
        "modeling": ("methods-modeling", "Modeling / subtype analysis"),
        "interaction": ("methods-interaction", "Interaction / network analysis"),
    }
    family_counts: Dict[str, int] = {}
    for label in stages:
        family_id, _label = auto_module_group_for_stage(label)
        if family_id in family_meta:
            family_counts[family_id] = family_counts.get(family_id, 0) + 2
    for item in matched_tools:
        family_id, _label = auto_module_group_for_stage(
            " ".join(str(item.get(key) or "") for key in ["stage", "operation", "category", "name"])
        )
        if family_id in family_meta:
            family_counts[family_id] = family_counts.get(family_id, 0) + 1
    for family_id, count in sorted(family_counts.items(), key=lambda pair: (-pair[1], pair[0]))[:3]:
        group_id, label = family_meta[family_id]
        family_candidates.append((group_id, label, count))
    if not family_candidates:
        family_candidates.append(("core-methods", "Core method families", 1))
    for group_id, label, _count in family_candidates:
        groups.append(
            {
                "id": group_id,
                "label": label,
                "style": "dashed",
                "layout": "method-grid",
                "columns": 3,
                "ellipsis": True,
                "scene_role": "method-cluster",
            }
        )
    if "core-methods" not in {str(group.get("id")) for group in groups} and len(groups) < 8:
        groups.append(
            {
                "id": "core-methods",
                "label": "Core method families",
                "style": "dashed",
                "layout": "method-grid",
                "columns": 3,
                "ellipsis": True,
                "scene_role": "method-cluster",
            }
        )

    validation_present = bool(side_plans) or any(
        term in signal for term in ["merge", "integrat", "consensus", "cluster", "classif", "model", "review"]
    )
    if validation_present:
        groups.append(
            {
                "id": "validation",
                "label": "Synthesis / validation",
                "style": "dashed",
                "layout": "process-region",
                "columns": 2,
                "scene_role": "validation-panel",
            }
        )
    report_present = any(term in signal for term in ["report", "plot", "figure", "visual", "diagnostic", "qc"])
    if report_present:
        groups.append(
            {
                "id": "reports",
                "label": "Result panels / reports",
                "style": "dashed",
                "layout": "report-sidebar",
                "columns": 1,
                "scene_role": "result-panel",
            }
        )
    if output_items:
        groups.append(
            {
                "id": "outputs",
                "label": "Output family",
                "style": "dashed",
                "layout": "output-stream",
                "columns": min(6, max(2, len(output_items))),
                "scene_role": "output-terminal",
            }
        )

    if len(groups) < 4:
        groups.append(
            {
                "id": "validation",
                "label": "Synthesis / validation",
                "style": "dashed",
                "layout": "process-region",
                "columns": 2,
                "scene_role": "validation-panel",
            }
        )
    if len(groups) < 4:
        groups.append(
            {
                "id": "outputs",
                "label": "Output family",
                "style": "dashed",
                "layout": "output-stream",
                "columns": 3,
                "scene_role": "output-terminal",
            }
        )

    if len(groups) > 8:
        protected = {"inputs", "preparation", "shared-object", "validation", "reports", "outputs"}
        kept: List[Dict[str, object]] = []
        for group in groups:
            gid = str(group.get("id"))
            if gid in protected or len(kept) < 8:
                kept.append(group)
        groups = kept[:8]
    ledger["dense_story_shape"] = {
        "group_ids": [str(group.get("id")) for group in groups],
        "scene_roles": {str(group.get("id")): str(group.get("scene_role")) for group in groups},
        "group_builder": "repo-evidence-driven" if style_profile in {"scientific-illustration", "colorful-bio-figure"} else "dense-dag-compatible",
    }
    return groups


def build_dense_flowchart_spec(
    source_desc: str,
    repo_name: str,
    repo_style: str,
    bio_domain: str,
    domain_rule: Optional[Dict[str, object]],
    entry_label: str,
    entry_meta: Optional[str],
    input_items: Sequence[str],
    output_items: Sequence[str],
    stages: Sequence[str],
    workflow_summary: Sequence[Dict[str, object]],
    matched_tools: Sequence[Dict[str, object]],
    side_plans: Sequence[Dict[str, str]],
    ledger: Dict[str, object],
    title_override: Optional[str],
    theme_override: Optional[str],
    dense_style_profile_override: Optional[str] = None,
    dense_visual_intensity_override: Optional[str] = None,
    dense_scene_boldness_override: Optional[str] = None,
    dense_scene_family_override: Optional[str] = None,
    dense_scene_variant_override: Optional[str] = None,
) -> Dict[str, object]:
    style_profile = dense_style_profile_override or "bioinformatics-dag"
    visual_intensity = dense_visual_intensity_override or "paper"
    scene_boldness = dense_scene_boldness_override or ("balanced" if style_profile in {"colorful-bio-figure", "scientific-illustration"} else "logic")
    shared_label = shared_intermediate_label(bio_domain, ledger)
    groups = dense_scene_groups_for_spec(
        stages=stages,
        workflow_summary=workflow_summary,
        matched_tools=matched_tools,
        side_plans=side_plans,
        output_items=output_items,
        ledger=ledger,
        style_profile=style_profile,
    )
    if not any(str(group.get("scene_role")) == "prep-zone" for group in groups):
        groups.append(
            {
                "id": "shared-object",
                "label": "Shared analytical object",
                "style": "dashed",
                "layout": "process-region",
                "columns": 2,
                "scene_role": "prep-zone",
            }
        )
    if not any(str(group.get("scene_role")) == "validation-panel" for group in groups):
        groups.append(
            {
                "id": "validation",
                "label": "Synthesis / validation",
                "style": "dashed",
                "layout": "process-region",
                "columns": 2,
                "scene_role": "validation-panel",
            }
        )
    if not any(str(group.get("scene_role")) == "output-terminal" for group in groups):
        groups.append(
            {
                "id": "outputs",
                "label": "Output family",
                "style": "dashed",
                "layout": "output-stream",
                "columns": 3,
                "scene_role": "output-terminal",
            }
        )
    group_ids = {str(group.get("id")) for group in groups}
    input_group_id = "inputs"
    shared_group_id = "shared-object" if "shared-object" in group_ids else dense_primary_group(groups, "prep-zone", "preparation")
    validation_group_id = dense_primary_group(groups, "validation-panel", "validation")
    report_group_id = dense_primary_group(groups, "result-panel", validation_group_id)
    output_group_id = dense_primary_group(groups, "output-terminal", "outputs")
    nodes: List[Dict[str, object]] = []
    edges: List[Dict[str, object]] = []
    used_labels: set = set()
    serial_by_group: Dict[str, List[str]] = {str(group["id"]): [] for group in groups}

    def add_node(
        group: str,
        label: str,
        kind: str = "process",
        meta: str = "",
        shape: str = "rect",
        compact_label: str = "",
    ) -> str:
        cleaned_label = re.sub(r"\s+", " ", str(label or "").strip())
        if not cleaned_label:
            cleaned_label = "Workflow step"
        key = (group, cleaned_label.lower())
        if key in used_labels:
            suffix = len([node for node in nodes if node.get("group") == group]) + 1
            cleaned_label = f"{cleaned_label} {suffix}"
            key = (group, cleaned_label.lower())
        used_labels.add(key)
        node_id = f"{group}-{len([node for node in nodes if node.get('group') == group]) + 1}-{auto_slug(cleaned_label, 'node')[:30]}"
        item: Dict[str, object] = {
            "id": node_id,
            "label": cleaned_label,
            "group": group,
            "kind": kind,
            "shape": shape,
        }
        item["visual_role"] = dense_visual_role_for_node(group, kind, shape)
        if group == input_group_id and kind == "input":
            item["dag_role"] = "source"
        elif kind == "bundle" or shape == "stack":
            item["dag_role"] = "shared-object"
        elif shape == "worker":
            item["dag_role"] = "method"
        elif kind == "decision" or shape == "diamond":
            item["dag_role"] = "merge"
        elif group == validation_group_id or group == report_group_id:
            item["dag_role"] = "qc/report"
        elif kind == "output" or group == output_group_id:
            item["dag_role"] = "terminal"
        else:
            item["dag_role"] = "transform"
        if meta:
            item["meta"] = meta
        if compact_label:
            item["compact_label"] = compact_label
        nodes.append(item)
        serial_by_group.setdefault(group, []).append(node_id)
        return node_id

    input_ids = [
        add_node(input_group_id, item, "input", "accepted input", "round")
        for item in input_items[:3]
    ] or [add_node(input_group_id, "Project inputs", "input", "accepted input", "round")]
    entry_id = add_node(input_group_id, entry_label, "process", entry_meta or repo_style, "tag")
    for input_id in input_ids:
        edges.append({"from": input_id, "to": entry_id, "label": "input", "style": "solid", "role": "main"})

    prep_stage_ids: List[str] = []
    core_stage_ids: List[str] = []
    downstream_stage_ids: List[str] = []
    output_stage_ids: List[str] = []
    for stage in stages[:14]:
        section = dense_scene_group_for_stage(stage, groups)
        kind = "output" if section == output_group_id else "process"
        node_id = add_node(section, stage, kind, stage_output_hint(stage), dense_shape_for_section(section, stage, kind))
        role = dense_group_role(section, groups)
        if role == "prep-zone":
            prep_stage_ids.append(node_id)
        elif role in {"validation-panel", "result-panel"}:
            downstream_stage_ids.append(node_id)
        elif role == "output-terminal":
            output_stage_ids.append(node_id)
        else:
            core_stage_ids.append(node_id)

    summary_child_budget = 18
    for summary_index, item in enumerate(workflow_summary[:24]):
        label = dense_summary_label(item)
        section = dense_scene_group_for_stage(str(item.get("stage") or label), groups)
        parent_id = add_node(section, label, "process", dense_summary_meta(item), dense_shape_for_section(section, label))
        role = dense_group_role(section, groups)
        if role == "prep-zone":
            prep_stage_ids.append(parent_id)
        elif role in {"validation-panel", "result-panel"}:
            downstream_stage_ids.append(parent_id)
        elif role == "output-terminal":
            output_stage_ids.append(parent_id)
        else:
            core_stage_ids.append(parent_id)
        if summary_child_budget <= 0:
            continue
        for method in dense_method_labels_from_summary(item, limit=3):
            if summary_child_budget <= 0:
                break
            method_id = add_node(section, method, "process", "function / method", dense_shape_for_section(section, method))
            edges.append({"from": parent_id, "to": method_id, "label": "uses", "style": "dashed", "role": "fanout"})
            if role == "prep-zone":
                prep_stage_ids.append(method_id)
            elif role in {"validation-panel", "result-panel"}:
                downstream_stage_ids.append(method_id)
            elif role == "output-terminal":
                output_stage_ids.append(method_id)
            else:
                core_stage_ids.append(method_id)
            summary_child_budget -= 1

    tool_budget = max(0, 18 - len([node for node in nodes if node.get("group") == "core-methods"]))
    for tool in matched_tools[: max(0, tool_budget)]:
        label = dense_tool_label(tool)
        if not label:
            continue
        stage = str(tool.get("stage") or tool.get("operation") or "").strip()
        group_id = dense_scene_group_for_stage(stage or label, groups)
        if dense_group_role(group_id, groups) != "method-cluster":
            group_id = dense_primary_group(groups, "method-cluster", "core-methods")
        node_id = add_node(group_id, label, "process", stage, "worker")
        core_stage_ids.append(node_id)

    shared_id = add_node(shared_group_id, shared_label, "bundle", "shared intermediate", "stack")
    merge_id = add_node(validation_group_id, "Merge / integrate results", "decision", "combined analysis object", "diamond")
    for plan in side_plans[:5]:
        label = str(plan.get("label") or "").strip()
        if label:
            downstream_stage_ids.append(add_node(validation_group_id, label, "process", str(plan.get("detail") or ""), dense_shape_for_section(validation_group_id, label)))
    output_ids = [
        add_node(output_group_id, item, "output", "deliverable", "round")
        for item in output_items[:8]
    ] or [add_node(output_group_id, "Reports and figures", "output", "deliverable", "round")]
    output_ids = output_stage_ids + output_ids

    first_prep = prep_stage_ids[0] if prep_stage_ids else shared_id
    edges.append({"from": entry_id, "to": first_prep, "label": "runs", "style": "solid", "role": "main"})
    prep_chain = prep_stage_ids[:6]
    for src, dst in zip(prep_chain, prep_chain[1:]):
        edges.append({"from": src, "to": dst, "label": "data", "style": "solid", "role": "main"})
    if prep_chain:
        edges.append({"from": prep_chain[-1], "to": shared_id, "label": "object", "style": "solid", "role": "main"})
    for node_id in core_stage_ids[:12]:
        edges.append({"from": shared_id, "to": node_id, "label": "shared input", "style": "dashed", "role": "fanout"})
    for node_id in (downstream_stage_ids[:8] or core_stage_ids[:2]):
        edges.append({"from": node_id if node_id in downstream_stage_ids else shared_id, "to": merge_id, "label": "results", "style": "solid", "role": "merge"})
    for node_id in core_stage_ids[:6]:
        edges.append({"from": node_id, "to": merge_id, "label": "results", "style": "solid", "role": "merge"})
    for output_id in output_ids[:8]:
        edges.append({"from": merge_id, "to": output_id, "label": "export", "style": "solid", "role": "report" if len(output_ids) <= 2 else "fanout"})

    rendered_edges = edges[:80]
    layout_candidates = dense_layout_candidates_for_spec(groups, nodes, rendered_edges)
    initial_family = next(
        (str(item["family"]) for item in layout_candidates if item.get("selected")),
        "threaded-report",
    )
    aesthetic_candidates = dense_dag_candidates_for_spec(groups, nodes, rendered_edges)
    selected_aesthetic = next(
        (item for item in aesthetic_candidates if item.get("selected")),
        {"family": initial_family, "variant": ""},
    )
    family = initial_family
    variant = str(selected_aesthetic.get("variant") or "")
    illustration_profile = style_profile in {"colorful-bio-figure", "scientific-illustration"}
    if style_profile == "colorful-bio-figure" and not variant:
        variant = "graphical-map"
    layout_candidates = dense_layout_candidates_for_spec(groups, nodes, rendered_edges, family)
    visual_candidates = dense_visual_candidates_for_spec(nodes, rendered_edges, variant, visual_intensity) if style_profile == "colorful-bio-figure" else []
    if illustration_profile:
        scene_candidates, visual_compression_map, visual_storyboard, suppressed_edges, scene_diversity_signature = dense_scene_candidates_for_spec(
            groups,
            nodes,
            rendered_edges,
            style_profile,
            visual_intensity,
            scene_boldness,
            dense_scene_family_override,
            dense_scene_variant_override,
            ledger,
        )
    else:
        scene_candidates, visual_compression_map, visual_storyboard, suppressed_edges, scene_diversity_signature = ([], [], [], [], "")
    title = title_override or f"{repo_name} dense method flowchart"
    domain_hint = f" - {domain_rule['label']}" if domain_rule else ""
    subtitle = f"Compact method-style flowchart from {'GitHub URL' if is_github_url(source_desc) else 'local repository'} analysis{domain_hint}"
    ledger["diagram_type_preference"] = "dense-flowchart"
    ledger["dense_flowchart_reason"] = "complex package/toolkit evidence with many stages, source modules, method families, or side branches"
    ledger["dense_flowchart_node_count"] = len(nodes)
    ledger["dense_layout_family"] = family
    ledger["dense_layout_variant"] = variant
    ledger["dense_style_profile"] = style_profile
    if illustration_profile:
        ledger["dense_visual_intensity"] = visual_intensity
        ledger["dense_scene_boldness"] = scene_boldness
        ledger["scene_diversity_signature"] = scene_diversity_signature
        if visual_candidates:
            ledger["dense_visual_candidates"] = visual_candidates
        ledger["dense_scene_candidates"] = scene_candidates
        ledger["visual_compression_map"] = visual_compression_map
        ledger["dense_visual_storyboard"] = visual_storyboard
        ledger["suppressed_edges"] = suppressed_edges
    ledger["dense_layout_candidates"] = layout_candidates
    ledger["dense_aesthetic_candidates"] = aesthetic_candidates
    ledger["dense_flowchart_policy"] = "generic dense route: no repository-name or output-path based conditions"
    detail_ledger = {
        "layout_candidates": layout_candidates,
        "aesthetic_candidates": aesthetic_candidates,
        "layout_family_reason": "selected from generic dense graph structure: inputs, method families, fanout/merge degree, decisions, reports, and outputs",
    }
    if visual_candidates:
        detail_ledger["visual_candidates"] = visual_candidates
    if scene_candidates:
        detail_ledger["scene_candidates"] = scene_candidates
        detail_ledger["scene_diversity_signature"] = scene_diversity_signature
        detail_ledger["visual_compression_map"] = visual_compression_map
        detail_ledger["visual_storyboard"] = visual_storyboard
        detail_ledger["suppressed_edges"] = suppressed_edges
    spec = {
        "diagram_type": "dense-flowchart",
        "dense_layout_family": family,
        "dense_style_profile": style_profile,
        "dense_layout_backend": "internal",
        "title": title,
        "subtitle": subtitle,
        "theme": theme_override or "paper-biomed",
        "groups": groups,
        "nodes": nodes,
        "edges": rendered_edges,
        "dense_spec": {
            "dense_layout_family": family,
            "dense_layout_variant": variant,
            "dense_style_profile": style_profile,
            "dense_layout_backend": "internal",
            "detail_ledger": detail_ledger,
        },
        "_interpretation": ledger,
    }
    if illustration_profile:
        spec["dense_visual_intensity"] = visual_intensity
        spec["dense_scene_boldness"] = scene_boldness
        spec["dense_spec"]["dense_visual_intensity"] = visual_intensity
        spec["dense_spec"]["dense_scene_boldness"] = scene_boldness
        if dense_scene_family_override:
            spec["dense_scene_family"] = dense_scene_family_override
            spec["dense_spec"]["dense_scene_family"] = dense_scene_family_override
        if dense_scene_variant_override:
            spec["dense_scene_variant"] = dense_scene_variant_override
            spec["dense_spec"]["dense_scene_variant"] = dense_scene_variant_override
        selected_scene = next((item for item in scene_candidates if item.get("selected")), scene_candidates[0] if scene_candidates else {})
        if selected_scene:
            spec["dense_scene_family"] = str(selected_scene.get("family") or "")
            spec["dense_scene_variant"] = str(selected_scene.get("variant") or "")
            spec["dense_spec"]["dense_scene_family"] = str(selected_scene.get("family") or "")
            spec["dense_spec"]["dense_scene_variant"] = str(selected_scene.get("variant") or "")
    return spec


def should_use_auto_scientific_figure(
    context: Dict[str, object],
    repo_style: str,
    stages: Sequence[str],
    matched_tools: Sequence[Dict[str, object]],
    workflow_summary: Sequence[Dict[str, object]],
    side_plans: Sequence[Dict[str, str]],
) -> bool:
    if repo_style in STRICT_WORKFLOW_STYLES:
        return False
    source_count = len([item for item in context.get("source_files", []) if str(item).strip()])
    docs_present = bool(str(context.get("readme_text", "")).strip() or str(context.get("docs_text", "")).strip())
    package_like = repo_style in {"r-analysis", "cli-toolkit"} or (repo_style == "mixed-repo" and docs_present and source_count >= 1)
    if not package_like:
        return False
    signal = planning_signal_text(context, matched_tools, workflow_summary)
    story_signal = any(
        term in signal
        for term in [
            "pipeline",
            "workflow",
            "analysis",
            "profile",
            "score",
            "annotat",
            "classif",
            "cluster",
            "model",
            "report",
        ]
    )
    object_signal = any(
        term in signal
        for term in [
            "matrix",
            "object",
            "table",
            "abundance",
            "vcf",
            "bam",
            "h5ad",
            "result",
            "output",
            "report",
            "figure",
            "model",
        ]
    )
    downstream_count = sum(1 for label in stages if is_downstream_analysis_stage(label))
    enough_evidence = docs_present and (source_count >= 1 or len(workflow_summary) >= 3 or len(matched_tools) >= 1)
    enough_story = story_signal or downstream_count >= 2 or len(stages) >= 4 or len(side_plans) >= 1
    return enough_evidence and enough_story and object_signal


def scientific_layout_family(mode_count: int, side_count: int, core_count: int, output_count: int) -> str:
    candidates = scientific_layout_candidates_from_counts(mode_count, side_count, core_count, output_count)
    for item in candidates:
        if item.get("selected"):
            return str(item["family"])
    return "layered-bands"


def build_scientific_figure_spec(
    source_desc: str,
    context: Dict[str, object],
    repo_name: str,
    repo_style: str,
    bio_domain: str,
    domain_rule: Optional[Dict[str, object]],
    entry_label: str,
    input_items: Sequence[str],
    output_items: Sequence[str],
    stages: Sequence[str],
    workflow_summary: Sequence[Dict[str, object]],
    matched_tools: Sequence[Dict[str, object]],
    side_plans: Sequence[Dict[str, str]],
    ledger: Dict[str, object],
    title_override: Optional[str],
    theme_override: Optional[str],
) -> Dict[str, object]:
    shared_label = shared_intermediate_label(bio_domain, ledger)
    evidence_files = [str(item) for item in ledger.get("evidence_files", []) if str(item).strip()]
    fallback_evidence = evidence_files[0] if evidence_files else "repository evidence"
    input_text = " / ".join(input_items[:2]) if input_items else "project inputs"
    output_text = " / ".join(output_items[:2]) if output_items else "figures and reports"
    main_story = f"{repo_name} turns {input_text} into {shared_label}, then summarizes selected analysis families as {output_text}."

    input_nodes = [
        schematic_node("input-data", input_text, "accepted inputs", "input", evidence=fallback_evidence),
        schematic_node("input-qc", "Input validation / QC", "format and sample checks", "process", evidence=fallback_evidence),
    ]
    mode_panels, used_stage_labels = schematic_build_mode_panels(
        context=context,
        input_items=input_items,
        stages=stages,
        shared_label=shared_label,
        matched_tools=matched_tools,
        workflow_summary=workflow_summary,
        ledger=ledger,
    )
    core_labels = schematic_core_stage_labels(stages, used_stage_labels, 5)
    core_nodes = [
        schematic_stage_node(stage, index, "core", matched_tools, workflow_summary, ledger)
        for index, stage in enumerate(core_labels)
    ]
    if not core_nodes:
        core_nodes = [schematic_node("core-analysis", "Core analysis", "domain-specific modules", "process", evidence=fallback_evidence)]
    side_nodes = [
        {
            "id": f"side-{index + 1}-{auto_slug(plan.get('label', ''), 'branch')[:24]}",
            "label": plan["label"],
            "meta": plan.get("detail", ""),
            "kind": "process",
            "evidence": fallback_evidence,
        }
        for index, plan in enumerate(side_plans[:3])
    ]
    output_nodes = [
        schematic_node(f"output-{index + 1}-{auto_slug(item, 'deliverable')[:24]}", item, "deliverable", "output", evidence=fallback_evidence)
        for index, item in enumerate(output_items[:5])
    ] or [schematic_node("output-1", "Reports and figures", "deliverables", "output", evidence=fallback_evidence)]
    shared_node = schematic_node("shared-intermediate", shared_label, "shared object", "bundle", evidence=fallback_evidence)

    visual_nodes: List[Dict[str, object]] = []
    visual_nodes.extend(input_nodes)
    for panel in mode_panels:
        visual_nodes.append(
            {
                "id": str(panel.get("id") or auto_slug(panel.get("label"), "mode")),
                "label": str(panel.get("label") or "Processing mode"),
                "meta": str(panel.get("meta") or ""),
                "kind": "process",
                "evidence": fallback_evidence,
            }
        )
    visual_nodes.extend(side_nodes)
    visual_nodes.append(shared_node)
    visual_nodes.extend(core_nodes)
    visual_nodes.extend(output_nodes)
    visual_nodes = visual_nodes[:16]

    evidence_map = {
        str(node.get("id")): node.get("evidence") or fallback_evidence
        for node in visual_nodes
        if str(node.get("id", "")).strip()
    }
    hidden_details = {
        str(node.get("id")): node.get("methods")
        for node in visual_nodes
        if isinstance(node.get("methods"), list) and node.get("methods")
    }
    story_signature = {
        "has_alternative_modes": len(mode_panels) >= 2,
        "has_shared_object": True,
        "has_parallel_core_modules": len(core_nodes) >= 3,
        "has_side_branches": bool(side_nodes),
        "output_family_count": len(output_nodes),
    }
    layout_candidates = scientific_layout_candidates_from_counts(
        len(mode_panels),
        len(side_nodes),
        len(core_nodes),
        len(output_nodes),
    )
    family = next(
        (str(item["family"]) for item in layout_candidates if item.get("selected")),
        scientific_layout_family(len(mode_panels), len(side_nodes), len(core_nodes), len(output_nodes)),
    )
    detail_ledger = {
        "compressed_methods": hidden_details,
        "evidence_map": evidence_map,
        "relationship_policy": "show object/result flow; keep function calls and shared-input consumption in the ledger",
        "layout_candidates": layout_candidates,
        "layout_family_reason": {
            "mode_count": len(mode_panels),
            "side_count": len(side_nodes),
            "core_count": len(core_nodes),
            "output_count": len(output_nodes),
        },
    }
    story_graph = {
        "inputs": [str(item.get("id")) for item in input_nodes],
        "modes": [str(item.get("id")) for item in mode_panels],
        "shared_object": str(shared_node.get("id")),
        "core_modules": [str(item.get("id")) for item in core_nodes],
        "side_branches": [str(item.get("id")) for item in side_nodes],
        "outputs": [str(item.get("id")) for item in output_nodes],
    }

    title = title_override or f"{repo_name} scientific figure"
    domain_hint = f" - {domain_rule['label']}" if domain_rule else ""
    subtitle = f"Auto-selected scientific layout from {'GitHub URL' if is_github_url(source_desc) else 'local repository'} analysis{domain_hint}"
    ledger["diagram_type_preference"] = "scientific-figure"
    ledger["scientific_figure_reason"] = "package/toolkit story with enough evidence for a publication-style scientific schematic"
    ledger["scientific_layout_family"] = family
    ledger["scientific_layout_candidates"] = layout_candidates
    return {
        "diagram_type": "scientific-figure",
        "figure_style": "paper-biomed",
        "layout_family": family,
        "title": title,
        "subtitle": subtitle,
        "theme": theme_override or "paper-biomed",
        "figure_spec": {
            "figure_style": "paper-biomed",
            "layout_family": family,
            "main_story": main_story,
            "story_signature": story_signature,
            "story_graph": story_graph,
            "input_qc": {"id": "input-qc-region", "label": "Input / QC", "nodes": input_nodes},
            "mode_panels": mode_panels,
            "side_branches": side_nodes,
            "shared_intermediate": shared_node,
            "core_analysis": {"id": "core-analysis-region", "label": "Core analysis", "nodes": core_nodes},
            "outputs": output_nodes,
            "visual_nodes": visual_nodes,
            "detail_ledger": detail_ledger,
            "evidence_map": evidence_map,
            "hidden_details": hidden_details,
        },
        "_interpretation": ledger,
    }


def should_use_auto_semantic_schematic(
    context: Dict[str, object],
    repo_style: str,
    stages: Sequence[str],
    matched_tools: Sequence[Dict[str, object]],
    workflow_summary: Sequence[Dict[str, object]],
    side_plans: Sequence[Dict[str, str]],
) -> bool:
    if repo_style in STRICT_WORKFLOW_STYLES:
        return False
    source_count = len([item for item in context.get("source_files", []) if str(item).strip()])
    docs_present = bool(str(context.get("readme_text", "")).strip() or str(context.get("docs_text", "")).strip())
    package_like_style = repo_style in {"r-analysis", "cli-toolkit"} or (repo_style == "mixed-repo" and docs_present and source_count >= 1)
    if not package_like_style:
        return False
    tool_count = len([item for item in matched_tools if str(item.get("id", "")).strip()])
    downstream_count = sum(1 for label in stages if is_downstream_analysis_stage(label))
    signal = planning_signal_text(context, matched_tools, workflow_summary)
    shared_or_output_signal = any(
        term in signal
        for term in [
            "matrix",
            "object",
            "table",
            "abundance",
            "vcf",
            "bam",
            "h5ad",
            "result",
            "output",
            "report",
            "figure",
            "model",
        ]
    )
    story_signal = any(
        term in signal
        for term in [
            "pipeline",
            "workflow",
            "analysis",
            "profile",
            "score",
            "annotat",
            "classif",
            "cluster",
            "model",
            "report",
        ]
    )
    package_story_evidence = docs_present and source_count >= 1 and story_signal
    enough_evidence = package_story_evidence or source_count >= 4 or len(workflow_summary) >= 6 or tool_count >= 3 or len(stages) >= 5
    enough_story = downstream_count >= 2 or len(side_plans) >= 1 or story_signal
    return enough_evidence and enough_story and shared_or_output_signal


def build_semantic_schematic_spec(
    source_desc: str,
    context: Dict[str, object],
    repo_name: str,
    repo_style: str,
    bio_domain: str,
    domain_rule: Optional[Dict[str, object]],
    entry_label: str,
    entry_meta: Optional[str],
    input_items: Sequence[str],
    output_items: Sequence[str],
    stages: Sequence[str],
    workflow_summary: Sequence[Dict[str, object]],
    matched_tools: Sequence[Dict[str, object]],
    side_plans: Sequence[Dict[str, str]],
    ledger: Dict[str, object],
    title_override: Optional[str],
    theme_override: Optional[str],
) -> Dict[str, object]:
    shared_label = shared_intermediate_label(bio_domain, ledger)
    evidence_files = [str(item) for item in ledger.get("evidence_files", []) if str(item).strip()]
    fallback_evidence = evidence_files[0] if evidence_files else "repository evidence"
    input_text = " / ".join(input_items[:2]) if input_items else "project inputs"
    output_text = " / ".join(output_items[:2]) if output_items else "deliverables"
    main_story = f"{repo_name} uses {entry_label} to turn {input_text} into {shared_label}, then runs selected analysis modules and exports {output_text}."

    input_nodes: List[Dict[str, object]] = [
        schematic_node("input-data", input_text, "accepted inputs", "input", evidence=fallback_evidence),
        schematic_node("input-qc", "Input validation / QC", "sample, feature, or format checks", "process", evidence=fallback_evidence),
    ]
    mode_panels, used_stage_labels = schematic_build_mode_panels(
        context=context,
        input_items=input_items,
        stages=stages,
        shared_label=shared_label,
        matched_tools=matched_tools,
        workflow_summary=workflow_summary,
        ledger=ledger,
    )
    core_limit = 3
    core_labels = schematic_core_stage_labels(stages, used_stage_labels, core_limit)
    core_nodes = [
        schematic_stage_node(stage, index, "core", matched_tools, workflow_summary, ledger)
        for index, stage in enumerate(core_labels)
    ]
    if not core_nodes:
        core_nodes = [schematic_node("core-analysis", "Core analysis", "domain-specific modules", evidence=fallback_evidence)]

    side_branches = [
        {
            "id": f"side-{index + 1}-{auto_slug(plan.get('label', ''), 'branch')[:24]}",
            "label": plan["label"],
            "meta": plan.get("detail", ""),
            "output_index": min(index, max(0, min(5, len(output_items)) - 1)),
            "evidence": fallback_evidence,
        }
        for index, plan in enumerate(side_plans[:2])
    ]
    output_nodes = [
        schematic_node(f"output-{index + 1}-{auto_slug(item, 'deliverable')[:24]}", item, "deliverable", "output", evidence=fallback_evidence)
        for index, item in enumerate(output_items[:4])
    ] or [schematic_node("output-1", "workflow deliverables", "tables, figures, or reports", "output", evidence=fallback_evidence)]

    shared_node = schematic_node("shared-intermediate", shared_label, "shared data object", "bundle", evidence=fallback_evidence)
    visible_nodes: List[Dict[str, object]] = []
    visible_nodes.extend(input_nodes)
    for panel in mode_panels:
        panel_nodes = panel.get("nodes", [])
        if isinstance(panel_nodes, list):
            visible_nodes.extend([node for node in panel_nodes if isinstance(node, dict)])
    visible_nodes.extend([node for node in side_branches if isinstance(node, dict)])
    visible_nodes.append(shared_node)
    visible_nodes.extend(core_nodes)
    visible_nodes.extend(output_nodes)
    visible_nodes = visible_nodes[:14]

    hidden_details = {
        str(node.get("id")): node.get("methods")
        for node in visible_nodes
        if isinstance(node.get("methods"), list) and node.get("methods")
    }
    evidence_map = {
        str(node.get("id")): node.get("evidence") or fallback_evidence
        for node in visible_nodes
        if str(node.get("id", "")).strip()
    }

    def relation(rel_id: str, rel_type: str, source: str, target: str, carries: str, channel: str = "", visible: bool = True) -> Dict[str, object]:
        item: Dict[str, object] = {
            "id": rel_id,
            "type": rel_type,
            "from": source,
            "to": target,
            "carries": carries,
            "evidence": fallback_evidence,
        }
        if channel:
            item["channel"] = channel
        if not visible:
            item["visible"] = False
        return item

    semantic_relations: List[Dict[str, object]] = [
        relation("input-sequence", "backbone", "input-data", "input-qc", "accepted inputs become validated inputs", "input_sequence"),
        relation("input-to-top-bus", "backbone", "input-qc-region", "top-bus", "validated project inputs", "top_bus"),
    ]
    if mode_panels:
        for index, panel in enumerate(mode_panels[:2]):
            panel_id = str(panel.get("id") or f"mode-panel-{index + 1}")
            semantic_relations.append(relation(f"mode-entry-{index + 1}", "mode_entry", "top-bus", panel_id, "inputs enter an alternative preparation mode", "top_bus"))
            semantic_relations.append(relation(f"mode-merge-{index + 1}", "mode_merge", panel_id, "shared-intermediate", "mode output becomes the shared object", "merge_rail"))
    else:
        semantic_relations.append(relation("input-to-shared", "backbone", "input-qc-region", "shared-intermediate", "validated inputs become the shared object", "shared_direct"))
    for index, branch in enumerate(side_branches[:2]):
        branch_id = str(branch.get("id") or f"side-{index + 1}")
        semantic_relations.append(relation(f"side-entry-{index + 1}", "side_branch", "top-bus", branch_id, "optional side analysis uses accepted inputs", "bus"))
        semantic_relations.append(relation(f"side-output-{index + 1}", "side_branch", branch_id, "output-ribbon", "side analysis contributes deliverables", "output"))
    semantic_relations.append(relation("shared-to-core", "shared_to_core", "shared-intermediate", "core-analysis-region", "shared object enters the core analysis panel", "trunk"))
    semantic_relations.append(relation("core-to-outputs", "core_to_outputs", "core-analysis-region", "output-ribbon", "core results are summarized as deliverables", "trunk"))
    for node in core_nodes:
        node_id = str(node.get("id") or "").strip()
        if node_id:
            semantic_relations.append(
                relation(
                    f"shared-consumed-by-{node_id[:32]}",
                    "evidence_only",
                    "shared-intermediate",
                    node_id,
                    "shared input consumption is represented by the shared-to-core trunk, not a visible fan-out edge",
                    visible=False,
                )
            )
    for node in output_nodes:
        node_id = str(node.get("id") or "").strip()
        if node_id:
            semantic_relations.append(
                relation(
                    f"core-summarizes-{node_id[:32]}",
                    "evidence_only",
                    "core-analysis-region",
                    node_id,
                    "individual output membership is represented inside the output ribbon",
                    visible=False,
                )
            )

    relationship_ledger = {
        "policy": "semantic-grammar",
        "visible_relations": [item for item in semantic_relations if item.get("type") != "evidence_only"],
        "evidence_only": [item for item in semantic_relations if item.get("type") == "evidence_only"],
        "shared_input_rule": "parallel consumers of the same matrix/object stay in evidence_only unless a real result object flows between modules",
    }

    title = title_override or f"{repo_name} semantic schematic"
    domain_hint = f" - {domain_rule['label']}" if domain_rule else ""
    subtitle = f"Publication-style overview from {'GitHub URL' if is_github_url(source_desc) else 'local repository'} analysis{domain_hint}"
    ledger["diagram_type_preference"] = "semantic-schematic"
    ledger["semantic_schematic_reason"] = "toolkit/package style with a compressible input-to-shared-object-to-analysis-to-output story"
    ledger["semantic_node_budget"] = "8-14 visible nodes; method families compressed into subtitles and hidden_details"
    return {
        "diagram_type": "semantic-schematic",
        "schematic_style": "publication",
        "edge_policy": "semantic-grammar",
        "title": title,
        "subtitle": subtitle,
        "theme": theme_override or "amber-lab",
        "schematic_spec": {
            "schematic_style": "publication",
            "max_visible_nodes": 14,
            "max_arrows": 12,
            "edge_policy": "semantic-grammar",
            "main_story": main_story,
            "macro_regions": [
                {"id": "input-qc-region", "motif": "input-qc", "label": "Input / QC"},
                {"id": "mode-region", "motif": "alternative-mode", "label": "Alternative modes"},
                {"id": "shared-region", "motif": "shared-intermediate", "label": "Shared object"},
                {"id": "core-region", "motif": "core-analysis", "label": "Core analysis"},
                {"id": "output-region", "motif": "output-ribbon", "label": "Outputs"},
            ],
            "input_qc": {"id": "input-qc-region", "label": "Input / QC", "nodes": input_nodes},
            "mode_panels": mode_panels,
            "side_branches": side_branches,
            "shared_intermediate": shared_node,
            "core_analysis": {"id": "core-analysis-region", "label": "Core analysis modules", "nodes": core_nodes},
            "outputs": output_nodes,
            "visible_nodes": visible_nodes,
            "hidden_details": hidden_details,
            "evidence_map": evidence_map,
            "semantic_relations": semantic_relations,
            "relationship_ledger": relationship_ledger,
            "edges": [],
            "max_edges": 12,
        },
        "_interpretation": ledger,
    }
