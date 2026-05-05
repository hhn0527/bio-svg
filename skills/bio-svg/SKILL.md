---
description: Generate detailed, documentation-quality SVG workflow diagrams for bioinformatics repositories. Use when Codex or Claude needs to inspect a local repository or GitHub repository, infer the real analysis workflow, and draw a polished multi-step flowchart with rich functional detail, clear branches, and presentation-ready layout.
---

# Bio SVG

Inspect the target bioinformatics or computational biology repository and generate a polished SVG workflow figure with minimal follow-up questions.

Interpret `$ARGUMENTS` as the user's requested scope, repository path, GitHub repository URL, or diagram brief. If `$ARGUMENTS` is empty, inspect the current working directory.

Use these plugin resources first:
- `${CLAUDE_PLUGIN_ROOT}/references/bioinfo-repo-analysis.md`
- `${CLAUDE_PLUGIN_ROOT}/references/llm-interpretation-guide.md`
- `${CLAUDE_PLUGIN_ROOT}/references/deep-project-understanding.md`
- `${CLAUDE_PLUGIN_ROOT}/references/domain-playbooks.md`
- `${CLAUDE_PLUGIN_ROOT}/references/workflow-engine-reading.md`
- `${CLAUDE_PLUGIN_ROOT}/references/evidence-ledger.md`
- `${CLAUDE_PLUGIN_ROOT}/references/bio-tool-semantics.json`
- `${CLAUDE_PLUGIN_ROOT}/references/diagram-style.md`
- `${CLAUDE_PLUGIN_ROOT}/references/workflow-spec.md`
- `${CLAUDE_PLUGIN_ROOT}/assets/spec-template.json`
- `${CLAUDE_PLUGIN_ROOT}/assets/module-map-template.json`
- `${CLAUDE_PLUGIN_ROOT}/assets/scientific-figure-template.json`
- `${CLAUDE_PLUGIN_ROOT}/assets/semantic-schematic-template.json`
- `${CLAUDE_PLUGIN_ROOT}/assets/dense-flowchart-template.json`
- `${CLAUDE_PLUGIN_ROOT}/assets/dense-flowchart-colorful-template.json`
- `${CLAUDE_PLUGIN_ROOT}/scripts/render_workflow_svg.py`
- `${CLAUDE_PLUGIN_ROOT}/scripts/auto_repo_to_svg.py`
- `bio-svg-render` from the plugin `bin/` directory
- `bio-svg-auto` from the installed user bin directory as a fallback only

Workflow:
1. Treat non-trivial bioinformatics repository diagrams as model-led by default.
   The automated tool may fetch, summarize, draft, and render, but it must not be treated as the final interpreter when the repository has real workflow structure.
   If the user asks for deeper understanding, complains that a previous figure was too simple, or the repo has packaged commands, workflow files, docs, examples, or multiple analysis modules, the LLM must perform the depth gate in steps 4-9 before accepting the final SVG.
   A direct `bio-svg-auto` result is acceptable as final only for tiny repositories, obvious single-script workflows, or when the user explicitly prioritizes speed over depth.
   The automatic depth gate is strict by default. Do not bypass it with `--allow-shallow` unless the user explicitly asks for a quick draft.
   If an older installed command succeeds without a strict depth gate, treat its SVG as a draft and still perform model-led deep inspection before finalizing any non-trivial repository.
2. For a direct repository-to-SVG request, use the automated path as the first operational attempt.
   If the request contains a GitHub URL or local repository path plus an output location, run exactly one foreground command:
   `AUTO="${CLAUDE_PLUGIN_ROOT}/bin/bio-svg-auto"; if [ -x "$AUTO" ]; then "$AUTO" --source <repo-or-url> --output <output-dir-or-svg> --fail-on-shallow; elif [ -x "$HOME/.local/bin/bio-svg-auto" ]; then "$HOME/.local/bin/bio-svg-auto" --source <repo-or-url> --output <output-dir-or-svg> --fail-on-shallow; else python3 "${CLAUDE_PLUGIN_ROOT}/scripts/auto_repo_to_svg.py" --source <repo-or-url> --output <output-dir-or-svg> --fail-on-shallow; fi`
   If the user explicitly asks for a rich colorful, GPT-image-like, `image 2`-like, diverse, polished scientific figure, or uses Chinese cues such as `科研图`, `多样`, `丰富`, or `漂亮`, append `--dense-style-profile scientific-illustration --dense-visual-intensity paper --dense-scene-boldness balanced` inside each branch of that same foreground command; do not infer this from a repository name or path.
   Do not first run a bare `bio-svg-auto` command unless `command -v bio-svg-auto` has already proven it exists in PATH.
   Do not pre-clone, pre-download, call `gh`, call `curl` for individual files, write a custom spec, or ask for confirmation before this attempt.
   Do not start background fetch/clone/render tasks. Let `bio-svg-auto` handle deep remote fetching, inspection, rendering, and cleanup.
   The default remote strategy is depth-first: try a full GitHub archive snapshot first, then a deep GitHub API source snapshot of up to 500 selected files, then a short shallow-clone fallback. Use `--fetch-strategy deep-api` when archive/clone is flaky but deep source coverage is still needed. Use `--fetch-strategy api` only when the user explicitly prioritizes speed over repository understanding.
   A successful automatic command is only a final answer when the repository is genuinely tiny or the user requested speed; otherwise continue through the model-led depth gate and replace the draft spec if it is generic.
   If the automated command exits because the draft is shallow, treat the message as a blocker for the automated path, not as a user-facing failure. The command writes an `Inspection bundle:` and `Draft spec:` path; read the inspection bundle first and use the draft spec as a starting point. Do not immediately clone the repo or read many individual files. Only inspect extra source files if the bundle is visibly insufficient for a specific missing edge, artifact, or stage.
   Do not rerun the automatic tool without the depth gate merely to obtain an SVG.
3. Resolve the source silently.
   If `$ARGUMENTS` contains a local directory, inspect that directory directly.
   If `$ARGUMENTS` contains a GitHub URL, fetch a temporary local snapshot silently and prefer a full source archive when available.
   If `$ARGUMENTS` is empty, inspect the current working directory.
   Do not narrate each fetch, retry, or fallback step to the user unless it becomes a blocker.
   Treat the initial `/bio-svg ...` request as approval to perform those operational steps without extra confirmation.
4. If model-led inspection is needed after an automated failure or shallow draft, minimize operational tool calls.
   First read the generated inspection bundle from the automated command. It contains README/docs excerpts, workflow/source summaries, key source excerpts, evidence ledger, and the draft spec path.
   Prefer one inspection-bundle read plus the draft-spec read over many individual source-file reads.
   Fetch or clone the repository only when the inspection bundle is missing or insufficient for a concrete unresolved question. If that happens, fetch or clone once into a temporary local snapshot, then read local files in small batches.
   Do not use `gh` as a required step, do not repeatedly `curl` individual GitHub files when a local snapshot or inspection bundle is available, and do not start background fetch or clone tasks.
   Do not ask for confirmation between clone/fetch, inspection, spec creation, rendering, cleanup, or directory creation when the target and output path are already clear.
   If the automated command fails because GitHub clone/archive/download timed out, do not launch manual `git clone`, tarball downloads, `pgrep`, or broad local-source searches. Report the remote fetch blocker concisely and suggest rerunning with `--fetch-strategy deep-api` or with a local checkout path.
5. Load interpretation references selectively before writing the spec.
   Always use `bioinfo-repo-analysis.md` as the base guide.
   Use `llm-interpretation-guide.md` whenever the repository is non-trivial, the first automated result looks too shallow, or the workflow family is ambiguous.
   Use `deep-project-understanding.md` whenever the user asks for deeper project understanding, the previous diagram was too generic, or the repository has several plausible biological stories.
   Use `workflow-engine-reading.md` when the repo contains Nextflow, Snakemake, Galaxy, WDL, CWL, CLI, R, or notebook workflow evidence.
   Use `domain-playbooks.md` when inferring the assay or analysis family, especially for RNA-seq, single-cell, spatial, variant, chromatin, microbiome, proteomics, assembly, phylogenetics, immune/TME, long-read, methylation, GWAS/QTL, CRISPR screen, Hi-C, or multi-omics workflows.
   Use `evidence-ledger.md` for any non-trivial repository before committing to the main spine.
   Use `bio-tool-semantics.json` when common tool names need to be translated into biological operations, inputs, outputs, or stage labels.
6. Inspect README files, docs, workflow definitions, entrypoints, config files, examples, tests, and canonical output folders before writing the diagram spec.
7. Build a mandatory private deep interpretation dossier before drawing:
   `user_journey_graph`, `execution_graph`, `artifact_graph`, `same_domain_differentiators`, `domain_signal_rank`, `accuracy_checks`, `stage_evidence_table`, `negative_evidence`, and `shallow_diagram_risk`.
   For every main-spine node, record implementation evidence, input artifact, output artifact, and the object or dependency carried by its outgoing arrow.
   `same_domain_differentiators` must contain repo-specific commands, functions, workflow rules/processes, outputs, vignettes, or modes. If those differentiators are sparse, do not use a same-domain template to fill the diagram.
   Build a private edge ledger for meaningful relationships before writing the spec: execution, object handoff, shared input, merge/integration, optional mode, or report/export. Do not let important object handoffs disappear because the first layout is cramped; redesign with hubs, anchors, lanes, or nearby outputs.
   Before writing edges, run a relationship-compression pass: main spine -> shared object hub -> method-family hub -> merge/report hub -> deliverables. Use group labels and representative connectors instead of drawing every shared-input-to-method or every-method-to-output edge.
   If the dossier is incomplete, keep reading or draw a conservative overview plus a focused detail panel; do not render a confident simple pipeline.
8. Build a private evidence ledger before drawing:
   `repo_style`, `assay_or_analysis_family`, `canonical_entrypoint`, `evidence_files`, `primary_inputs`, `reference_inputs`, `shared_intermediates`, `final_deliverables`, `detected_tools`, `tool_stage_hints`, `confirmed_main_path`, `optional_branches`, `shared_downstream_regions`, `side_tools_or_helpers`, `setup_or_reference_tasks`, `test_or_demo_only`, and `uncertainties`.
   Use the ledger to decide what belongs on the main path versus a dashed optional branch, sidecar group, setup note, or omission.
9. Use a two-pass interpretation for complex repositories.
   First identify the dominant user journeys, main inputs, outputs, branch points, and reusable downstream regions.
   For depth-sensitive requests, use the three-graph reading from `deep-project-understanding.md`: user journey graph, execution graph, and artifact graph. The diagram should reflect the intersection of those three, not whichever one is easiest to parse.
   Run the bioinformatics accuracy checks from that reference before drawing: resolve assay ambiguity, imported-only tools, parallel method families, negative evidence, and deliverable consistency.
   Start by inferring the honest assay or analysis family from repository evidence rather than from a fixed catalog.
   Use input artifact types, shared intermediate matrices or objects, deliverables, examples, and dispatcher logic to decide what kind of bioinformatics workflow it is.
   Do not rely on an exhaustive static domain checklist; there are too many valid analysis patterns for that to be safe.
   Apply artifact-first reasoning: identify raw inputs, references, shared intermediates, and final deliverables before interpreting tool names.
   Treat code-based detection as an evidence-gathering draft. The LLM must still decide which stages are main path, optional branch, setup/reference task, benchmark/demo, or side utility.
   Then read the main dispatcher or orchestration file and follow representative calls into the stage implementations that define the real workflow semantics.
   For CLI/library repositories, inspect selected source modules as well as README/docs; command dispatchers, run-all style scripts, workflow modules, and method-specific source files should shape the main path.
   Prefer describing what each stage actually does, not just the module name.
   Do not stop as soon as one plausible pipeline appears if the repository has mode switches, optional branches, or several entrypoints that converge.
   Before writing the spec, privately classify each major component as one of: main path, optional branch proven from the main path, shared downstream region, or independent side tool.
   Also identify the primary biological input, the shared intermediate artifact, and the final deliverables of the default run before deciding which boxes belong on the main spine.
   If a stage or arrow is not supported by the dispatcher, workflow definition, or a documented end-to-end example, do not place it on the main execution spine.
   Apply the depth gate before rendering: every main-spine node should have entry/call evidence, implementation evidence, an input artifact, an output artifact, and a named object or dependency carried by its outgoing main arrow.
   If the evidence ledger contains competing `domain_signal_rank` entries or non-passing `accuracy_checks`, keep the diagram conservative until the artifact flow and user journey resolve the conflict.
   Domain classification may choose vocabulary, but it must never choose the diagram topology. The topology must come from repository-specific execution and artifact evidence.
10. Reject shallow diagrams before rendering or accepting an automated draft.
   A non-trivial repository diagram is too shallow if it has fewer than 10 meaningful nodes, only 3-5 generic stages, no implementation evidence beyond README/file names, no shared intermediate, no explicit outputs, no optional/side/setup classification, or a main path that could describe almost any repo in the same assay family.
   When a shallow risk is detected, split broad labels into concrete stage nodes, add repo-specific mode/entrypoint/output vocabulary, add shared data hubs, and demote unproven side tools instead of leaving a generic overview.
11. Choose the most useful default diagram without asking.
   If one main pipeline dominates the repository, generate one detailed primary workflow diagram.
   If the repo has several equally important pipelines, generate one overview plus one detailed primary workflow only when both clearly add value.
   If the user asks for a detailed, logic-heavy, reference-figure-style workflow made of many small boxes, or the repo has many concrete stages/method families that should remain visible, prefer `diagram_type: "dense-flowchart"`.
   Dense-flowchart is the bioinformatics DAG route by default: compact rectangles, rank/lane alignment, thin orthogonal arrows, outline-only hulls, edge bundles for high fan-out, merge gates for high fan-in, compact report/output sinks, and very few curves.
   If the user explicitly asks for a rich, colorful, GPT-image-like scientific figure but still needs deterministic editable SVG, keep `diagram_type: "dense-flowchart"` and set `dense_style_profile: "scientific-illustration"`, `dense_visual_intensity: "paper"`, and the default `dense_scene_boldness: "balanced"`; `colorful-bio-figure` remains a compatibility alias. This is pure SVG scene grammar, not bitmap generation: it uses evidence-driven `scene_role` groups, `visual_role` nodes, scene candidates, scene-diversity signatures, content-balance scoring, distribution metrics, visual-role compression, pure-SVG hero objects, result insets, sample strips, soft connectors, and 16-24 visible key nodes in a graphical-abstract composition, not just a colored DAG skin, and must not switch to fake decorative content or bitmap-style invention.
   Dense-flowchart is not one fixed template. Let the renderer score `threaded-report`, `split-core`, `swimlane-return`, `hub-and-workers`, and `stacked-protocol` from generic graph structure unless the user explicitly asks for a family; then let the DAG aesthetic scorer choose a variant from crossing, rank alignment, edge bundle, label density, and sink balance scores.
   Choose dense-flowchart only from generic signals such as node/stage count, parallel method families, downstream branches, or explicit user wording; never from repository names, output paths, or package banner text.
   If the repo is a package, SDK, R/Python analysis toolkit, or method ecosystem with a clear overview story and the user did not request dense detail, prefer `diagram_type: "scientific-figure"`.
   Scientific-figure is the polished paper-methods route: 8-16 visible nodes, compact readable labels, low-saturation `paper-biomed` styling, automatic layout-family selection, subtle vector decoration, and details preserved in `detail_ledger`.
   Use semantic-schematic only for legacy specs or when the user explicitly asks for that older schematic shape.
   If the repo is a package/module ecosystem without a clear visual mainline, but many modules consume the same shared matrix/object/reference set, prefer `diagram_type: "module-map"` instead of a dense workflow graph.
   Module-map is especially useful for multi-method analysis packages, deconvolution toolkits, signature scoring libraries, annotation toolkits, model-evaluation utilities, and similar repositories whose honest structure is parallel modules around shared objects.
   The purpose of module-map is to lower arrow complexity, not to lower project understanding depth.
   Do not use module-map to avoid understanding the repository. Use it only after identifying the shared object, module families, methods, deliverables, sidecars, and any truly sequential preprocessing spine.
   Apply the same depth gate, evidence ledger, artifact reasoning, and repo-specific vocabulary requirements as a normal workflow diagram.
   A module-map with generic cards such as `Analysis modules`, `Visualization`, and `Outputs` is shallow unless the cards preserve concrete repo-specific methods, inputs, outputs, and evidence-backed distinctions.
   Do not use scientific-figure, semantic-schematic, or module-map by default for strict workflow-engine repositories where exact rule/process dependencies are the main story.
12. Write a temporary JSON spec yourself using the renderer schema.
   For normal workflow diagrams, use the standard `nodes` and `edges` schema.
   For dense method flowcharts, set `"diagram_type": "dense-flowchart"` and write generic `groups`, `nodes`, and `edges`: small `rect`/`round`/`diamond`/`worker`/`stack`/`tag` nodes, optional `compact_label`, optional `dense_style_profile` (`bioinformatics-dag` by default; `scientific-illustration` for explicit GPT-image-like editable SVG; `colorful-bio-figure` as a compatibility alias; `paper-linework` for legacy), optional `dense_visual_intensity` (`paper` by default for illustration SVG), optional `dense_scene_boldness` (`balanced` by default for illustration SVG; `logic` and `illustrative` are accepted compatibility levels), optional `dense_scene_family` / `dense_scene_variant` for explicit debugging overrides, optional `dense_layout_backend` (`internal` by default), optional `group.layout` (`paired-inputs`, `process-region`, `method-grid`, `report-sidebar`, `output-stream`; legacy `mainline`/`grid`/`sidebar`/`outputs` still work), optional `group.scene_role`, optional `node.visual_role`, optional `edge.role` (`main`, `fanout`, `merge`, `optional`, `example`, `feedback`, `report`), outline-only dashed group hulls, and thin confirmed or optional arrows.
   When the user wants something like a reference figure without copying it, use generic DAG structure first: real ranks, method lanes, shared-object hubs, merge nodes, compact report/output sinks, and only structure-triggered bus/merge motifs. Avoid adding visual flourishes that are not backed by graph structure.
   When the user wants a GPT-image-like colorful result, use the same evidence-backed graph and ledger, then set `dense_style_profile: "scientific-illustration"`, `dense_visual_intensity: "paper"`, and usually leave `dense_scene_boldness: "balanced"` so the renderer chooses among `graphical-abstract-core`, `storyboard-panels`, `results-gallery`, and other scene families, keeps 16-24 key nodes visible, and records suppressed details in `scene_diversity_signature`, `content_balance_score`, `dense-scene-distribution-metrics`, `visual_compression_map`, `visual_storyboard`, and `suppressed_edges`. This enables focal analytical objects, sample rails, method clusters, result panels, output terminals, gradients, soft shadows, light texture patterns, matrix/cell/network/assay hero glyphs, semantic colors, callout insets, micro heatmaps, tiny barplots, dot panels, and soft ribbons. The renderer may rebalance group positions inside the selected variant so content is distributed across the canvas instead of piling into one corner. Never add repository-name, path, banner, or test-fixture conditions to trigger this profile.
   Preserve the dense layout and aesthetic decisions in metadata: `dense_spec.detail_ledger.layout_candidates`, `dense_spec.detail_ledger.aesthetic_candidates`, `_interpretation.dense_layout_candidates`, and `_interpretation.dense_aesthetic_candidates`. Bioinformatics DAG aesthetic candidates should include crossing, rank alignment, edge bundle, label density, and sink balance scores. Do not display scores on the SVG.
   Use 20-40 meaningful nodes when the evidence supports that density. Split broad method bundles into sibling method nodes instead of producing a few large cards.
   Do not copy the target repository's console banner, startup banner, or status splash into the spec unless it is itself a workflow artifact. Do not add project-specific renderer logic for the repository being tested.
   For scientific-figure diagrams, set `"diagram_type": "scientific-figure"` and write a `figure_spec` with `main_story`, `story_signature`, `story_graph`, `input_qc`, `mode_panels`, `side_branches`, `shared_intermediate`, `core_analysis`, `outputs`, `visual_nodes`, `detail_ledger`, and `evidence_map`.
   Let the renderer or auto generator choose one of `comparison-merge`, `convergent-upstream`, `hub-core`, `layered-bands`, or `fold-back`; do not force a reference-image layout by habit. Keep ranked candidate scores in `detail_ledger.layout_candidates` or `_interpretation.scientific_layout_candidates` for review, not as visible SVG text.
   Keep function calls, long method lists, and shared-input relationships in `detail_ledger`; the SVG should show the readable scientific story.
   For semantic-schematic diagrams, set `"diagram_type": "semantic-schematic"` and write a `schematic_spec` with `main_story`, `macro_regions`, `input_qc`, `mode_panels`, `side_branches`, `shared_intermediate`, `core_analysis`, `outputs`, `visible_nodes`, `hidden_details`, `evidence_map`, `semantic_relations`, and `relationship_ledger`.
   Write the relationship ledger before finalizing visible nodes: classify relationships as `backbone`, `mode_entry`, `mode_merge`, `shared_to_core`, `core_to_outputs`, `side_branch`, or `evidence_only`.
   Draw arrows only for real object/result/report flow. Function calls, parallel methods, and shared-input consumption belong in `evidence_only` unless a new result object flows between modules.
   Set `schematic_style: "publication"`, `max_visible_nodes: 14`, `max_arrows: 12`, and `edge_policy: "semantic-grammar"` unless the user asks for a denser schematic.
   Put same-kind methods inside node `methods` or `hidden_details`; put setup/reference/benchmark/validation work into `side_branches`; put final artifacts into the output ribbon.
   For module-map diagrams, set `"diagram_type": "module-map"` and write `spine`, `module_groups`, `modules`, `module_edges`, `deliverables`, `sidecars`, and `notes` instead of trying to draw every method relationship as edges.
   Keep the module-map spine to roughly 4-6 items and put method detail inside module cards.
   Use `module_groups` to create ordered regions such as preprocessing, deconvolution/profiling, signature scoring, subtype/modeling, interaction analysis, reporting, or better repository-specific equivalents.
   Add a selective set of `module_edges` when the middle would otherwise become an unstructured card block. Use real module-to-module dependency or result flow, such as score tables feeding clustering/modeling or analysis results feeding report modules; usually 3-10 arrows, never more than 15.
   Do not add module arrows only because modules share the same input object; use module `input` fields and grouping for shared-input relationships.
   Preserve dependency meaning through module `input`, `description`, `methods`, `outputs`, `sidecars`, `notes`, or `_interpretation`; do not erase a real relationship merely because the renderer will draw fewer arrows.
   Choose the number of columns from the workflow structure itself.
   Use fewer columns for compact workflows and more only when the repo genuinely needs them.
   Prefer 12-30 nodes when the workflow genuinely has that much detail.
   Split long explanations across multiple nodes instead of stuffing one box with too much text.
   Do not preserve a fixed six-column skeleton by habit.
   Treat columns as ordering hints, not as a requirement for full-height global alignment.
   If one lane-column position would hold more than about 4 nodes, redesign that family into extra columns, a dedicated lane, or a local method region before rendering.
   Do not assume every later stage must sit farther right or lower than the previous one.
   Use fold-back lanes, return clusters, and nearby outputs to reclaim underused space when a strict right/down expansion would create a triangular composition.
   If one lane starts reading like a very wide horizontal strip, regroup it so the renderer can fold it into tighter horizontal bands.
13. Render with:
   `bio-svg-render --spec <temp-spec.json> --output ./bio-svg-output/<repo>-workflow.svg`
14. Delete the temporary spec, any temporary fetched repository, and any other transient files created during inspection or validation unless the user explicitly asked to keep them.
   This includes temporary clones, downloaded archives, extracted snapshots, HTML previews, screenshots, and copied scratch work.
15. Use `bio-svg-auto` as the default operational path for routine repository-to-SVG requests, but not as a substitute for LLM interpretation when the repo is non-trivial.
16. Once the source and output path are known, complete inspection, spec writing, rendering, and cleanup in one continuous pass.
   Do not ask for extra confirmation between those substeps.
   Keep user-visible progress updates sparse and high-signal.
   If a remote fetch fails, rely on the automated command's built-in archive/API/clone fallbacks before surfacing a blocker; do not add another manual fallback chain outside it.

Default autonomy:
- Do not ask the user to choose between overview versus detailed unless the repository genuinely has several unrelated pipelines of equal importance. Default to the most useful detailed primary workflow.
- Do not ask the user to choose an output path unless they explicitly requested a custom location. Use `./bio-svg-output/<repo>-workflow.svg`.
- Do not ask the user whether to keep intermediate JSON or temporary clones unless they explicitly asked for them.
- Do not ask the user whether the source should be interpreted by heuristics or by the model. Use model-led inspection by default.
- Once the repository target and output path are known, do not pause for confirmation before fetch, inspect, retry, render, self-check, or cleanup.
- Default to deleting all temporary specs, clones, archives, extracted snapshots, HTML previews, screenshots, and other scratch artifacts after the final SVG is produced.
- Only ask a follow-up question when the source path or repository target is genuinely ambiguous or missing.

Design rules:
- Preserve the repository's vocabulary.
- Use solid edges for confirmed transitions.
- Use dashed edges for optional or inferred branches.
- Make the figure feel closer to a paper or architecture diagram than a toy block chart.
- Prefer more small, purposeful boxes over one oversized box with dense text.
- Keep each node to one idea, typically 1-3 short lines plus optional short meta text.
- Never use tiny meta text as a dumping ground for methods, parameters, outputs, or caveats. If a node needs more than three title lines or two short meta lines, split it into sibling nodes, a nearby bundle node, or a note outside the main box.
- Use multiple lanes, branch containers, and report/output sidebars when that clarifies the workflow.
- Split large method bundles into several method nodes when the repository documents those methods separately.
- Do not stop at file names such as `workflow.py`, `run.py`, or `quant.py`; read enough code to explain the stage responsibilities in biologically meaningful language.
- Prefer shared dispatch hubs and shared downstream analysis regions over repeated duplicated method stacks.
- In complex repositories, add lanes or local regions before letting one area become overcrowded.
- When a late-stage family becomes dense, it is often better to place it in a lower return lane that reuses earlier columns than to keep pushing the figure farther to the right.
- Treat arrows as a limited budget. Do not draw a connector just because a logical relationship exists.
- Treat arrows as an evidence budget too. Do not connect two stages just because they live in the same repository or accept similar inputs.
- Arrows should carry a real data object, execution dependency, or shared intermediate. If several downstream analyses consume the same matrix/object, add a bundle node for that shared data and fan out from it instead of forcing a false serial chain.
- Before adding a long arrow, ask whether the same meaning is clearer as proximity, grouping, a shared hub, or a short representative connector.
- Avoid many near-parallel arrows leaving the same source or entering the same target. If more than two long connectors share a source, target, lane, or corridor, redesign the spec around a hub or group.
- Use `anchor` nodes or nearby merge nodes when several arrows would otherwise leave the same box and crisscross the figure.
- If several siblings in one local stack all feed the same downstream node or output family, use a merge/bundle node or only a few representative connectors instead of a full comb of arrows.
- If a tool is auxiliary, benchmarking-only, or independently runnable, prefer a sidecar group or note over forcing it into the main path.
- If a detected bioinformatics tool belongs to a different assay family than the main workflow, classify it as an independent option unless repository evidence proves it is part of the default run.
- Do not draw long cross-lane arrows to side tools unless they represent a real execution dependency. Use nearby placement, group labels, or notes instead.
- Keep dashed optional edges sparse. In complex diagrams, a few representative dashed connectors are better than a full data-sharing mesh.
- Avoid parking notes or deliverables in distant empty columns when a closer placement would keep the figure tighter.
- Do not leave a named output lane mostly empty; collapse it or move the real outputs closer to the active stages.
- Use a few curved or dashed-curved arrows when they clarify optional or long cross-region transitions.
- Allow slight horizontal staggering when a rigid grid would look mechanical.
- Keep top column headers off unless they clearly help; they often make detailed figures feel too grid-bound.
- Do not draw redundant output arrows from every method into one crowded result box when grouping and placement already make the relationship clear.
- Before finalizing, self-review the SVG visually and ask:
  would this plausibly appear in a paper figure or polished repository documentation?
  is there obvious dead space that should be collapsed?
  would the same diagram still look correct if only the repository name changed to a related project?
  did the composition fall into a simple right/down triangle when a fold-back layout would be tighter?
  did any single lane become an overwide strip that should be regrouped into multiple horizontal bands?
  is one corner still noticeably denser than the rest of the figure, and could nearby stages or outputs be redistributed?
  for `scientific-illustration`, does `dense-scene-distribution-metrics` show acceptable quadrant shares, center-of-mass drift, and group spacing?
  did any label or meta line overflow or feel cramped?
  do the arrows still communicate direction cleanly at a glance?
  does any edge label sit on top of an arrow, node, or group title badge?
  are there any arrows that restate an already obvious grouped relationship and could simply be removed?
  did I connect any auxiliary tool to the main pipeline without explicit execution evidence?
  does any single lane-column stack still look taller than the rest of the figure, or should it become a 2-column local grid?
- Keep the main path readable in a few seconds even when the diagram is detailed.
- Support both remote GitHub repositories and local directories with the same command path.
