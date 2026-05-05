from .spec_builders import *

def build_spec(
    source_desc: str,
    context: Dict[str, object],
    repo_style: str,
    title_override: Optional[str],
    theme_override: Optional[str],
    dense_style_profile_override: Optional[str] = None,
    dense_visual_intensity_override: Optional[str] = None,
    dense_scene_boldness_override: Optional[str] = None,
    dense_scene_family_override: Optional[str] = None,
    dense_scene_variant_override: Optional[str] = None,
) -> Dict[str, object]:
    repo_name = repo_name_from_source(source_desc)
    entry_label, entry_meta, entry_badge = detect_entrypoints(context, repo_style)
    bio_domain, domain_score, domain_matches = infer_bio_domain_details(context)
    domain_rule = bio_domain_rule(bio_domain)
    input_label, input_meta = detect_inputs(context, bio_domain)
    output_label, output_meta = detect_outputs(context, bio_domain)
    evidence_label, evidence_meta = detect_repo_evidence_label(context, repo_style)
    matched_tools = detect_tool_semantics(context)
    workflow_summary = summarize_workflow(context, repo_style, matched_tools)
    stages = choose_stage_labels(context, repo_style, bio_domain, matched_tools, workflow_summary)
    ledger = build_evidence_ledger(
        context=context,
        repo_style=repo_style,
        bio_domain=bio_domain,
        domain_score=domain_score,
        domain_matches=domain_matches,
        entry_label=entry_label,
        input_label=input_label,
        output_label=output_label,
        stages=stages,
        matched_tools=matched_tools,
        workflow_summary=workflow_summary,
    )
    side_plans = detect_side_branch_plans(context, bio_domain, matched_tools, workflow_summary)
    if side_plans:
        ledger["side_tools_or_helpers"] = [plan["label"] for plan in side_plans]
    if rich_scientific_figure_prompt_signal(title_override):
        dense_style_profile_override = dense_style_profile_override or "scientific-illustration"
        dense_visual_intensity_override = dense_visual_intensity_override or "paper"
        dense_scene_boldness_override = dense_scene_boldness_override or "balanced"

    core_count = max(3, min(6, (len(stages) + 1) // 2 if stages else 3))
    core_columns = [f"core-{chr(ord('a') + index)}" for index in range(core_count)]
    columns = [
        {"id": "repo", "label": "Repository"},
        {"id": "inputs", "label": "Inputs"},
        {"id": "entry", "label": "Entrypoint"},
    ] + [
        {"id": column_id, "label": f"Core {index + 1}"}
        for index, column_id in enumerate(core_columns)
    ]
    column_rank = {str(column["id"]): index for index, column in enumerate(columns)}
    stage_positions = [
        *[("workflow-main", column_id) for column_id in core_columns],
        *[("workflow-return", column_id) for column_id in reversed(core_columns)],
    ]
    stage_lane_ids: List[str] = []
    stage_column_ids: List[str] = []
    for index, _ in enumerate(stages):
        lane_id, col_id = stage_positions[min(index, len(stage_positions) - 1)]
        stage_lane_ids.append(lane_id)
        stage_column_ids.append(col_id)

    downstream_indices = [index for index, label in enumerate(stages) if is_downstream_analysis_stage(label)]
    shared_after_index: Optional[int] = None
    if len(downstream_indices) >= 2:
        first_downstream = min(downstream_indices)
        matrix_candidates = [index for index in range(first_downstream) if is_matrix_stage(stages[index])]
        if matrix_candidates:
            shared_after_index = matrix_candidates[-1]
        elif first_downstream > 0:
            shared_after_index = first_downstream - 1
    shared_node_id = "shared-intermediate" if shared_after_index is not None else None
    if shared_node_id:
        ledger["shared_downstream_regions"] = [shared_intermediate_label(bio_domain, ledger)]

    input_items = [item.strip() for item in input_label.splitlines() if item.strip()] or [input_label]
    output_items = [item.strip() for item in output_label.splitlines() if item.strip()] or [output_label]

    if (
        dense_style_profile_override
        or dense_visual_intensity_override
        or dense_scene_boldness_override
        or dense_scene_family_override
        or dense_scene_variant_override
        or should_use_auto_dense_flowchart(context, repo_style, stages, matched_tools, workflow_summary, side_plans, title_override)
    ):
        return build_dense_flowchart_spec(
            source_desc=source_desc,
            repo_name=repo_name,
            repo_style=repo_style,
            bio_domain=bio_domain,
            domain_rule=domain_rule,
            entry_label=entry_label,
            entry_meta=entry_meta if entry_meta and len(entry_meta) <= 36 else None,
            input_items=input_items,
            output_items=output_items,
            stages=stages,
            workflow_summary=workflow_summary,
            matched_tools=matched_tools,
            side_plans=side_plans,
            ledger=ledger,
            title_override=title_override,
            theme_override=theme_override,
            dense_style_profile_override=dense_style_profile_override,
            dense_visual_intensity_override=dense_visual_intensity_override,
            dense_scene_boldness_override=dense_scene_boldness_override,
            dense_scene_family_override=dense_scene_family_override,
            dense_scene_variant_override=dense_scene_variant_override,
        )

    if should_use_auto_scientific_figure(context, repo_style, stages, matched_tools, workflow_summary, side_plans):
        return build_scientific_figure_spec(
            source_desc=source_desc,
            context=context,
            repo_name=repo_name,
            repo_style=repo_style,
            bio_domain=bio_domain,
            domain_rule=domain_rule,
            entry_label=entry_label,
            input_items=input_items,
            output_items=output_items,
            stages=stages,
            workflow_summary=workflow_summary,
            matched_tools=matched_tools,
            side_plans=side_plans,
            ledger=ledger,
            title_override=title_override,
            theme_override=theme_override,
        )

    if should_use_auto_semantic_schematic(context, repo_style, stages, matched_tools, workflow_summary, side_plans):
        return build_semantic_schematic_spec(
            source_desc=source_desc,
            context=context,
            repo_name=repo_name,
            repo_style=repo_style,
            bio_domain=bio_domain,
            domain_rule=domain_rule,
            entry_label=entry_label,
            entry_meta=entry_meta if entry_meta and len(entry_meta) <= 36 else None,
            input_items=input_items,
            output_items=output_items,
            stages=stages,
            workflow_summary=workflow_summary,
            matched_tools=matched_tools,
            side_plans=side_plans,
            ledger=ledger,
            title_override=title_override,
            theme_override=theme_override,
        )

    if should_use_auto_module_map(context, repo_style, stages, matched_tools, workflow_summary, side_plans):
        return build_module_map_spec(
            source_desc=source_desc,
            repo_name=repo_name,
            repo_style=repo_style,
            bio_domain=bio_domain,
            domain_rule=domain_rule,
            entry_label=entry_label,
            entry_meta=entry_meta if entry_meta and len(entry_meta) <= 36 else None,
            input_items=input_items,
            output_items=output_items,
            stages=stages,
            workflow_summary=workflow_summary,
            matched_tools=matched_tools,
            side_plans=side_plans,
            ledger=ledger,
            shared_after_index=shared_after_index,
            title_override=title_override,
            theme_override=theme_override,
        )

    nodes: List[Dict[str, object]] = [
        {
            "id": "entry-node",
            "label": entry_label,
            "lane": "workflow-main",
            "column": "entry",
            "kind": "decision" if repo_style in {"snakemake", "nextflow", "wdl", "cwl", "galaxy"} else "process",
            "meta": entry_meta if entry_meta and len(entry_meta) <= 36 else None,
        },
    ]

    input_node_ids: List[str] = []
    nodes.append(
        {
            "id": "input-node-1",
            "label": "\n".join(input_items[:3]),
            "lane": "workflow-main",
            "column": "inputs",
            "kind": "input",
        }
    )
    input_node_ids.append("input-node-1")

    edges: List[Dict[str, str]] = []

    for node_id in input_node_ids:
        edges.append({"from": node_id, "to": "entry-node", "label": "inputs", "style": "solid"})

    stage_ids_by_label: Dict[str, str] = {}
    stage_labels_by_id: Dict[str, str] = {}
    for index, stage_label in enumerate(stages):
        stage_id = f"stage-node-{index + 1}"
        stage_ids_by_label[stage_label] = stage_id
        stage_labels_by_id[stage_id] = stage_label
        nodes.append(
            {
                "id": stage_id,
                "label": stage_label,
                "lane": stage_lane_ids[index],
                "column": stage_column_ids[index],
                "kind": "process",
                "meta": stage_tool_meta(stage_label, matched_tools),
            }
        )

    if stage_ids_by_label:
        first_stage_id = "stage-node-1"
        edges.append({"from": "entry-node", "to": first_stage_id, "label": "invokes", "style": "solid"})
        if shared_after_index is not None and shared_node_id:
            for index in range(shared_after_index):
                src_id = f"stage-node-{index + 1}"
                dst_id = f"stage-node-{index + 2}"
                edges.append(
                    {
                        "from": src_id,
                        "to": dst_id,
                        "label": stage_transition_label(stages[index], stages[index + 1]),
                        "style": "solid",
                    }
                )
            shared_column = stage_column_ids[shared_after_index]
            nodes.append(
                {
                    "id": shared_node_id,
                    "label": shared_intermediate_label(bio_domain, ledger),
                    "lane": "shared-data",
                    "column": shared_column,
                    "kind": "bundle",
                }
            )
            edges.append({"from": f"stage-node-{shared_after_index + 1}", "to": shared_node_id, "label": "matrix", "style": "solid"})
            downstream_stage_indices = list(range(shared_after_index + 1, len(stages)))
            compressed_shared_fanout = len(downstream_stage_indices) >= 4
            if compressed_shared_fanout:
                hub_column = stage_column_ids[downstream_stage_indices[0]]
                nodes.append(
                    {
                        "id": "downstream-method-family",
                        "label": "Shared-object\nanalysis methods",
                        "lane": "shared-data",
                        "column": hub_column,
                        "kind": "bundle",
                    }
                )
                edges.append({"from": shared_node_id, "to": "downstream-method-family", "label": "shared object", "style": "solid"})
                for sparse_index in sparse_indices(len(downstream_stage_indices), max_items=3):
                    index = downstream_stage_indices[sparse_index]
                    edges.append({"from": "downstream-method-family", "to": f"stage-node-{index + 1}", "label": "shared downstream", "style": "solid"})
                ledger["shared_downstream_regions"] = [
                    shared_intermediate_label(bio_domain, ledger),
                    "downstream method family summarized by shared-object hub",
                ]
            else:
                for index in downstream_stage_indices:
                    edges.append({"from": shared_node_id, "to": f"stage-node-{index + 1}", "label": "expression matrix", "style": "solid"})
            subtype_id = next((stage_ids_by_label[label] for label in stages if any(term in label.lower() for term in ["subtype", "cluster"])), None)
            signature_id = next((stage_ids_by_label[label] for label in stages if "signature" in label.lower()), None)
            deconv_id = next((stage_ids_by_label[label] for label in stages if "deconvolution" in label.lower()), None)
            if not compressed_shared_fanout and subtype_id and signature_id and signature_id != subtype_id:
                edges.append({"from": signature_id, "to": subtype_id, "label": "scores", "style": "solid"})
            if not compressed_shared_fanout and subtype_id and deconv_id and deconv_id != subtype_id:
                edges.append({"from": deconv_id, "to": subtype_id, "label": "cell fractions", "style": "solid"})
            previous_id = subtype_id or deconv_id or signature_id or f"stage-node-{len(stages)}"
        else:
            previous_id = first_stage_id
            for index in range(len(stages) - 1):
                src_id = f"stage-node-{index + 1}"
                dst_id = f"stage-node-{index + 2}"
                edges.append(
                    {
                        "from": src_id,
                        "to": dst_id,
                        "label": stage_transition_label(stages[index], stages[index + 1]),
                        "style": "solid",
                    }
                )
                previous_id = dst_id
    else:
        previous_id = "entry-node"

    if side_plans:
        nodes.append(
            {
                "id": "side-hub",
                "label": "Optional independent\nanalyses",
                "lane": "side-analyses",
                "column": "entry",
                "kind": "bundle",
            }
        )
        side_columns = core_columns + ["inputs"]
        for index, plan in enumerate(side_plans):
            label = plan["label"]
            if plan.get("detail"):
                label = f"{label}\n{plan['detail']}"
            side_id = f"side-node-{index + 1}"
            nodes.append(
                {
                    "id": side_id,
                    "label": label,
                    "lane": "side-analyses",
                    "column": side_columns[min(index, len(side_columns) - 1)],
                    "kind": "process",
                    "slot": index,
                }
            )
            edges.append({"from": "side-hub", "to": side_id, "label": "mode", "style": "dashed"})

    output_columns = list(reversed(core_columns)) + ["entry"]
    if stage_column_ids:
        output_columns = [stage_column_ids[-1]] + [column for column in output_columns if column != stage_column_ids[-1]]

    for index, item in enumerate(output_items[:4]):
        node_id = f"output-node-{index + 1}"
        output_source = choose_output_source(item, previous_id, stage_ids_by_label)
        output_column = output_columns[min(index, len(output_columns) - 1)]
        for candidate in nodes:
            if candidate.get("id") == output_source and isinstance(candidate.get("column"), str):
                output_column = str(candidate["column"])
                break
        nodes.append(
            {
                "id": node_id,
                "label": item,
                "lane": "deliverables",
                "column": output_column,
                "kind": "output",
                "meta": output_meta if index == 0 and len(output_meta) <= 28 else None,
                "slot": index,
            }
        )
        edges.append({"from": output_source, "to": node_id, "label": "result", "style": "solid"})

    groups = []
    if stage_column_ids:
        active_stage_columns = [column_id for column_id in stage_column_ids if column_id in column_rank]
        group_to_column = max(active_stage_columns, key=lambda item: column_rank[item]) if active_stage_columns else stage_column_ids[-1]
        to_lane = "workflow-return" if any(lane_id == "workflow-return" for lane_id in stage_lane_ids) else "workflow-main"
        if shared_node_id and to_lane == "workflow-main":
            to_lane = "shared-data"
        groups.append(
            {
                "label": "Core pipeline",
                "from_column": stage_column_ids[0],
                "to_column": group_to_column,
                "from_lane": "workflow-main",
                "to_lane": to_lane,
            }
        )
    if any(node.get("id") == "downstream-method-family" for node in nodes):
        downstream_columns = [
            stage_column_ids[index]
            for index in range((shared_after_index or 0) + 1, len(stages))
            if index < len(stage_column_ids) and stage_column_ids[index] in column_rank
        ]
        groups.append(
            {
                "label": "Shared-object method family",
                "from_column": min(downstream_columns, key=lambda item: column_rank[item]) if downstream_columns else core_columns[0],
                "to_column": max(downstream_columns, key=lambda item: column_rank[item]) if downstream_columns else core_columns[-1],
                "from_lane": "shared-data",
                "to_lane": "workflow-return",
            }
        )
    if side_plans:
        groups.append(
            {
                "label": "Side analyses",
                "from_column": "entry",
                "to_column": core_columns[-1],
                "from_lane": "side-analyses",
                "to_lane": "side-analyses",
            }
        )

    title = title_override or f"{repo_name} workflow overview"
    domain_hint = f" - {domain_rule['label']}" if domain_rule else ""
    subtitle = f"Auto-generated from {'GitHub URL' if is_github_url(source_desc) else 'local repository'} analysis{domain_hint}"
    notes = []
    if ledger["confidence"] == "low":
        notes.append(
            {
                "text": "Low-confidence overview: verify the canonical entrypoint and main path before publication.",
                "lane": "signals",
                "column": "core-c",
                "slot": 0,
                "width": 260,
            }
        )
    lanes = [
        {"id": "signals", "label": "Repository Evidence"},
        {"id": "inputs", "label": "Inputs"},
        {"id": "workflow-main", "label": "Primary Flow"},
    ]
    if shared_node_id:
        lanes.append({"id": "shared-data", "label": "Shared Data"})
    lanes.append({"id": "workflow-return", "label": "Downstream Analyses"})
    lanes.append({"id": "deliverables", "label": "Deliverables"})
    if side_plans:
        lanes.append({"id": "side-analyses", "label": "Independent Options"})

    return {
        "title": title,
        "subtitle": subtitle,
        "theme": theme_override or ("deep-ocean" if repo_style in {"snakemake", "nextflow", "wdl", "cwl", "galaxy"} else "forest-genome"),
        "columns": columns,
        "lanes": lanes,
        "nodes": nodes,
        "edges": edges,
        "groups": groups,
        "notes": notes,
        "_interpretation": ledger,
    }


def render_svg(spec_path: Path, output_path: Path, theme: Optional[str], script_dir: Path) -> None:
    renderer = script_dir / "render_workflow_svg.py"
    python_executable = sys.executable
    if not python_executable:
        raise RuntimeError("A Python interpreter is required to render the SVG.")
    cmd = [python_executable, str(renderer), "--spec", str(spec_path), "--output", str(output_path)]
    if theme:
        cmd.extend(["--theme", theme])
    result = subprocess.run(cmd, capture_output=True, text=True)
    if result.returncode != 0:
        message = result.stderr.strip() or result.stdout.strip() or "render_workflow_svg failed"
        raise RuntimeError(message)


def main() -> None:
    args = parse_args()
    root: Optional[Path] = None
    cleanup_path: Optional[Path] = None
    temp_spec_path: Optional[Path] = None
    try:
        root, cleanup_path, source_desc = resolve_source(args.source, fetch_strategy=args.fetch_strategy)
        context = gather_repo_context(root, args.max_files)
        repo_style = infer_repo_style(context)
        spec = build_spec(
            source_desc,
            context,
            repo_style,
            args.title,
            args.theme,
            args.dense_style_profile,
            args.dense_visual_intensity,
            args.dense_scene_boldness,
            args.dense_scene_family,
            args.dense_scene_variant,
        )
        interpretation = spec.get("_interpretation", {})
        if args.fail_on_shallow and isinstance(interpretation, dict):
            shallow_risk = interpretation.get("shallow_diagram_risk", [])
            model_led_reasons = interpretation.get("model_led_depth_required", [])
            shallow_items = shallow_risk if isinstance(shallow_risk, list) else []
            model_led_items = model_led_reasons if isinstance(model_led_reasons, list) else []
            if shallow_items or model_led_items:
                reasons = shallow_items[:5] if shallow_items else [
                    "non-trivial repository requires model-led depth gate: "
                    + "; ".join(str(item) for item in model_led_items[:4])
                ]
                inspection_path, draft_spec_path = write_depth_gate_artifacts(
                    args=args,
                    source_desc=source_desc,
                    root=root,
                    repo_style=repo_style,
                    context=context,
                    spec=spec,
                    reasons=[str(item) for item in reasons],
                )
                print(
                    "Automatic draft is not acceptable as the final SVG: "
                    + "; ".join(str(item) for item in reasons)
                    + "\nDepth gate is strict by default. The calling LLM must inspect the repository's docs, "
                    + "entrypoints, source modules, artifacts, and optional branches, then write a "
                    + "repository-specific spec. Re-run with --allow-shallow only for an intentional quick draft."
                    + f"\nInspection bundle: {inspection_path}"
                    + f"\nDraft spec: {draft_spec_path}"
                    + "\nRead the inspection bundle first; avoid cloning or reading many individual files unless the bundle is insufficient.",
                    file=sys.stderr,
                )
                raise SystemExit(2)

        repo_name = repo_name_from_source(source_desc)
        output_target, output_path = output_paths(args, source_desc)
        output_path.parent.mkdir(parents=True, exist_ok=True)
        if args.spec_out:
            spec_path = Path(args.spec_out).expanduser().resolve()
            spec_path.parent.mkdir(parents=True, exist_ok=True)
        elif args.keep_spec:
            spec_path = output_path.with_suffix(".json")
            spec_path.parent.mkdir(parents=True, exist_ok=True)
        else:
            temp_spec_path = Path(tempfile.mkdtemp(prefix="bio_svg_spec_")) / f"{repo_name}.json"
            spec_path = temp_spec_path
        spec_path.write_text(json.dumps(spec, indent=2, ensure_ascii=False), encoding="utf-8")

        render_svg(spec_path, output_path, args.theme, Path(__file__).resolve().parents[1])

        print(f"Source: {source_desc}")
        print(f"Repository root: {root}")
        print(f"Workflow style: {repo_style}")
        interpretation = spec.get("_interpretation", {})
        if isinstance(interpretation, dict):
            print(f"Assay/domain: {interpretation.get('assay_or_analysis_family', 'Generic bioinformatics')}")
            print(f"Interpretation confidence: {interpretation.get('confidence', 'unknown')}")
            evidence_files = interpretation.get("evidence_files", [])
            if isinstance(evidence_files, list) and evidence_files:
                print(f"Evidence files: {', '.join(str(item) for item in evidence_files[:6])}")
            detected_tools = interpretation.get("detected_tools", [])
            if isinstance(detected_tools, list) and detected_tools:
                print(f"Detected tools: {', '.join(str(item) for item in detected_tools[:8])}")
            main_path = interpretation.get("confirmed_main_path", [])
            if isinstance(main_path, list) and main_path:
                print(f"Main path: {' -> '.join(str(item) for item in main_path[:8])}")
            depth_status = interpretation.get("depth_stop_status")
            if depth_status:
                print(f"Depth status: {depth_status}")
            model_led_reasons = interpretation.get("model_led_depth_required", [])
            if isinstance(model_led_reasons, list) and model_led_reasons:
                print(f"Model-led depth required: {'; '.join(str(item) for item in model_led_reasons[:3])}")
            accuracy_checks = interpretation.get("accuracy_checks", [])
            if isinstance(accuracy_checks, list) and accuracy_checks:
                print(f"Accuracy checks: {'; '.join(str(item) for item in accuracy_checks[:3])}")
            shallow_risk = interpretation.get("shallow_diagram_risk", [])
            if isinstance(shallow_risk, list) and shallow_risk:
                print(f"Shallow diagram risk: {'; '.join(str(item) for item in shallow_risk[:3])}")
        if args.spec_out or args.keep_spec:
            print(f"Spec: {spec_path}")
        print(f"SVG: {output_path}")
        if cleanup_path is not None and args.keep_clone:
            print(f"Kept clone: {cleanup_path}")
    finally:
        if temp_spec_path is not None and temp_spec_path.parent.exists():
            remove_tree(temp_spec_path.parent)
        if cleanup_path is not None and not args.keep_clone and cleanup_path.exists():
            remove_tree(cleanup_path)
