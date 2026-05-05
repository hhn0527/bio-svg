---
name: bio-svg
description: Generate detailed, documentation-quality SVG workflow diagrams for bioinformatics repositories. Use when Claude needs to inspect a local repository or GitHub repository, infer the real analysis workflow, and draw a polished multi-step flowchart with rich functional detail, clear branches, and presentation-ready layout.
---

# Bio SVG

Inspect the target repository and generate a polished SVG workflow figure with minimal follow-up questions.

If the user passes arguments after `/bio-svg`, treat them as the repository path, GitHub repository URL, or diagram scope. If no arguments are given, inspect the current working directory.

Use these installed resources first:
- `~/.claude/skills/bio-svg/references/bioinfo-repo-analysis.md`
- `~/.claude/skills/bio-svg/references/llm-interpretation-guide.md`
- `~/.claude/skills/bio-svg/references/deep-project-understanding.md`
- `~/.claude/skills/bio-svg/references/domain-playbooks.md`
- `~/.claude/skills/bio-svg/references/workflow-engine-reading.md`
- `~/.claude/skills/bio-svg/references/evidence-ledger.md`
- `~/.claude/skills/bio-svg/references/bio-tool-semantics.json`
- `~/.claude/skills/bio-svg/references/diagram-style.md`
- `~/.claude/skills/bio-svg/references/workflow-spec.md`
- `~/.claude/skills/bio-svg/assets/spec-template.json`
- `~/.claude/skills/bio-svg/assets/module-map-template.json`
- `~/.claude/skills/bio-svg/assets/scientific-figure-template.json`
- `~/.claude/skills/bio-svg/assets/dense-flowchart-colorful-template.json`
- `~/.claude/skills/bio-svg/assets/semantic-schematic-template.json`
- `~/.claude/skills/bio-svg/scripts/render_workflow_svg.py`
- `~/.claude/skills/bio-svg/scripts/auto_repo_to_svg.py`
- `~/.local/bin/bio-svg-render`
- `~/.local/bin/bio-svg-auto` as a fallback only

Workflow:
1. Treat non-trivial bioinformatics repository diagrams as model-led by default.
   The automated tool may fetch, summarize, draft, and render, but it must not be treated as the final interpreter when the repository has real workflow structure.
   If the user asks for deeper understanding, complains that a previous figure was too simple, or the repo has packaged commands, workflow files, docs, examples, or multiple analysis modules, the LLM must perform the depth gate in steps 4-9 before accepting the final SVG.
   A direct `bio-svg-auto` result is acceptable as final only for tiny repositories, obvious single-script workflows, or when the user explicitly prioritizes speed over depth.
   The automatic depth gate is strict by default. Do not bypass it with `--allow-shallow` unless the user explicitly asks for a quick draft.
   If an older installed command succeeds without a strict depth gate, treat its SVG as a draft and still perform model-led deep inspection before finalizing any non-trivial repository.
2. For a direct repository-to-SVG request, use the automated path as the first operational attempt.
   If the request contains a GitHub URL or local repository path plus an output location, run exactly one foreground command:
   `if [ -x "$HOME/.local/bin/bio-svg-auto" ]; then "$HOME/.local/bin/bio-svg-auto" --source <repo-or-url> --output <output-dir-or-svg> --fail-on-shallow; else python3 "$HOME/.claude/skills/bio-svg/scripts/auto_repo_to_svg.py" --source <repo-or-url> --output <output-dir-or-svg> --fail-on-shallow; fi`
   If the user explicitly asks for a rich colorful, GPT-image-like, `image 2`-like, diverse, polished scientific figure, or uses Chinese cues such as `科研图`, `多样`, `丰富`, or `漂亮`, append `--dense-style-profile scientific-illustration --dense-visual-intensity paper --dense-scene-boldness balanced` inside each branch of that same foreground command; do not infer this from a repository name or path.
   Do not first run a bare `bio-svg-auto` command unless `command -v bio-svg-auto` has already proven it exists in PATH.
   Do not pre-clone, pre-download, call `gh`, call `curl` for individual files, write a custom spec, or ask for confirmation before this attempt.
   Do not start background fetch/clone/render tasks. Let `bio-svg-auto` handle deep remote fetching, inspection, rendering, and cleanup.
   The default remote strategy is depth-first: try a full GitHub archive snapshot first, then a deep GitHub API source snapshot of up to 500 selected files, then a short shallow-clone fallback. Use `--fetch-strategy deep-api` when archive/clone is flaky but deep source coverage is still needed. Use `--fetch-strategy api` only when the user explicitly prioritizes speed over repository understanding.
   A successful automatic command is only a final answer when the repository is genuinely tiny or the user requested speed; otherwise continue through the model-led depth gate and replace the draft spec if it is generic.
   If the automated command exits because the draft is shallow, treat the message as a blocker for the automated path, not as a user-facing failure. The command writes an `Inspection bundle:` and `Draft spec:` path; read the inspection bundle first and use the draft spec as a starting point. Do not immediately clone the repo or read many individual files. Only inspect extra source files if the bundle is visibly insufficient for a specific missing edge, artifact, or stage.
   Do not rerun the automatic tool without the depth gate merely to obtain an SVG.
3. Resolve the source silently.
   If the user gave a local directory, inspect it directly.
   If the user gave a GitHub URL, fetch a temporary local snapshot silently and prefer a full source archive when available.
   If the user gave no source, inspect the current working directory.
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
6. Read the repository evidence first, then choose the diagram type and write a temporary JSON spec yourself.
   Use the normal workflow `nodes` and `edges` schema when one execution path or rule/process DAG is the main story.
   Use `diagram_type: "dense-flowchart"` when the user asks for a detailed, logic-heavy, reference-figure-style workflow made of many small boxes, or when generic evidence shows many stages, method families, and downstream branches that should remain visible.
   Dense-flowchart uses generic `groups`, `nodes`, and `edges` with compact rectangles, rank/lane DAG alignment, thin orthogonal arrows, outline-only dashed hulls, black-and-white bioinformatics-method styling, and motif layouts such as paired inputs, process regions, method grids, report sidebars, and output streams.
   Dense-flowchart must not become one house template. Let the renderer score `threaded-report`, `split-core`, `swimlane-return`, `hub-and-workers`, and `stacked-protocol` from generic graph structure unless the user explicitly requests a family; then let the DAG aesthetic scorer choose the variant from crossing, rank alignment, edge bundle, label density, and sink balance scores. Keep the ranked candidates in metadata, not on the SVG.
   When the user wants the energy of a reference figure without copying it, prefer generic DAG structure: `worker` method nodes, `stack` shared objects, `tag` report entries, decision/merge diamonds, compact report/output sinks, bus bars only for high fan-out, merge gates only for high fan-in, and very few curved `example`/`feedback` links. Default to `dense_style_profile: "bioinformatics-dag"` and `dense_layout_backend: "internal"`.
   When the user explicitly asks for a rich, colorful, GPT-image-like scientific figure while still needing editable SVG, keep the same evidence-backed graph and set `dense_style_profile: "scientific-illustration"` plus `dense_visual_intensity: "paper"` and the default `dense_scene_boldness: "balanced"`; `colorful-bio-figure` remains a compatibility alias. This is pure SVG scene grammar, not bitmap generation: it uses evidence-driven `scene_role` groups, `visual_role` nodes, scene candidates, visual-role compression, 16-24 visible key nodes, focal analytical objects, sample rails, method clusters, result panels, output terminals, pure-SVG gradients, soft shadows, light texture patterns, matrix/cell/network/assay hero glyphs, low-saturation semantic color, callout insets, micro plots, soft ribbons, and metadata-backed `scene_diversity_signature`, `content_balance_score`, `dense-scene-distribution-metrics`, `visual_storyboard`, and `suppressed_edges` without inventing extra scientific content. Treat the balance gate as part of the visual quality bar: no scientific-illustration SVG should pack most content into one corner while leaving another same-height region empty.
   Choose dense-flowchart from generic signals only: node/stage count, parallel method families, downstream branches, or explicit user wording. Do not choose it from repository names, output paths, or package banner text.
   Use `diagram_type: "scientific-figure"` when the repo is a package, SDK, R/Python analysis toolkit, or method ecosystem with a clear visual overview story and dense detail was not requested.
   Scientific-figure is the polished paper-methods route: 8-16 visible nodes, compact readable labels, low-saturation `paper-biomed` styling, automatic layout-family selection, subtle vector decoration, and details preserved in `detail_ledger`.
   Use semantic-schematic only for legacy specs or when the user explicitly asks for that older schematic shape.
   In scientific-figure specs, write `figure_spec` with `main_story`, `story_signature`, `story_graph`, `input_qc`, `mode_panels`, `side_branches`, `shared_intermediate`, `core_analysis`, `outputs`, `visual_nodes`, `detail_ledger`, and `evidence_map`.
   Let the renderer or auto generator choose one of `comparison-merge`, `convergent-upstream`, `hub-core`, `layered-bands`, or `fold-back`; do not force a reference-image layout by habit. Keep ranked candidate scores in `detail_ledger.layout_candidates` or `_interpretation.scientific_layout_candidates` for review, not as visible SVG text.
   Keep function calls, long method lists, and shared-input relationships in `detail_ledger`; the SVG should show the readable scientific story.
   In semantic-schematic specs, write `schematic_spec` with `main_story`, `macro_regions`, `input_qc`, `mode_panels`, `side_branches`, `shared_intermediate`, `core_analysis`, `outputs`, `visible_nodes`, `hidden_details`, `evidence_map`, `semantic_relations`, and `relationship_ledger`.
   Write the relationship ledger before finalizing visible nodes: classify relationships as `backbone`, `mode_entry`, `mode_merge`, `shared_to_core`, `core_to_outputs`, `side_branch`, or `evidence_only`.
   Draw arrows only for real object/result/report flow. Function calls, parallel methods, and shared-input consumption belong in `evidence_only` unless a new result object flows between modules.
   Set `schematic_style: "publication"`, `max_visible_nodes: 14`, `max_arrows: 12`, and `edge_policy: "semantic-grammar"` unless the user asks for a denser schematic.
   Use `diagram_type: "module-map"` when the repo is a package/module ecosystem without a clear visual mainline but many modules consume the same shared matrix/object/reference set.
   Do not copy target repository console banners or startup splash text into generated specs unless they are real workflow artifacts, and do not add test-project-specific logic to the renderer or auto builder.
   Module-map is especially useful for multi-method analysis packages, deconvolution toolkits, signature scoring libraries, annotation toolkits, model-evaluation utilities, and similar repositories whose honest structure is parallel modules around shared objects.
   The purpose of module-map is to lower arrow complexity, not to lower project understanding depth.
   Do not use module-map to avoid understanding the repository. Use it only after identifying the shared object, module families, methods, deliverables, sidecars, and any truly sequential preprocessing spine.
   Apply the same depth gate, evidence ledger, artifact reasoning, and repo-specific vocabulary requirements as a normal workflow diagram.
   A module-map with generic cards such as `Analysis modules`, `Visualization`, and `Outputs` is shallow unless the cards preserve concrete repo-specific methods, inputs, outputs, and evidence-backed distinctions.
   Keep the module-map spine to roughly 4-6 items and put method detail inside module cards instead of trying to draw every method relationship as edges.
   Use `module_groups` to create ordered regions such as preprocessing, deconvolution/profiling, signature scoring, subtype/modeling, interaction analysis, reporting, or better repository-specific equivalents.
   Add a selective set of `module_edges` when the middle would otherwise become an unstructured card block. Use real module-to-module dependency or result flow, such as score tables feeding clustering/modeling or analysis results feeding report modules; usually 3-10 arrows, never more than 15.
   Do not add module arrows only because modules share the same input object; use module `input` fields and grouping for shared-input relationships.
   Preserve dependency meaning through module `input`, `description`, `methods`, `outputs`, `sidecars`, `notes`, or `_interpretation`; do not erase a real relationship merely because the renderer will draw fewer arrows.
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
   First identify the dominant user journeys, branch points, reusable downstream regions, and deliverables.
   For depth-sensitive requests, use the three-graph reading from `deep-project-understanding.md`: user journey graph, execution graph, and artifact graph. The diagram should reflect the intersection of those three, not whichever one is easiest to parse.
   Run the bioinformatics accuracy checks from that reference before drawing: resolve assay ambiguity, imported-only tools, parallel method families, negative evidence, and deliverable consistency.
   Start by inferring the honest assay or analysis family from repository evidence rather than from a fixed catalog.
   Use input artifact types, shared intermediate matrices or objects, deliverables, examples, and dispatcher logic to decide what kind of bioinformatics workflow it is.
   Do not rely on an exhaustive static domain checklist; there are too many valid analysis patterns for that to be safe.
   Apply artifact-first reasoning: identify raw inputs, references, shared intermediates, and final deliverables before interpreting tool names.
   Treat code-based detection as an evidence-gathering draft. The LLM must still decide which stages are main path, optional branch, setup/reference task, benchmark/demo, or side utility.
   Then read the main dispatcher or orchestration file.
   For CLI/library repositories, inspect selected source modules as well as README/docs; command dispatchers, run-all style scripts, workflow modules, and method-specific source files should shape the main path.
   Follow representative calls into concrete stage implementations so the boxes describe real stage behavior rather than just module names.
   Do not stop as soon as one plausible path appears if the repo contains mode switches or convergent entrypoints.
   Before writing the spec, privately classify each major component as one of: main path, optional branch proven from the main path, shared downstream region, or independent side tool.
   Also identify the primary biological input, the shared intermediate artifact, and the final deliverables of the default run before deciding which boxes belong on the main spine.
   If a stage or arrow is not supported by the dispatcher, workflow definition, or a documented end-to-end example, do not place it on the main execution spine.
   Apply the depth gate before rendering: every main-spine node should have entry/call evidence, implementation evidence, an input artifact, an output artifact, and a named object or dependency carried by its outgoing main arrow.
   If the evidence ledger contains competing `domain_signal_rank` entries or non-passing `accuracy_checks`, keep the diagram conservative until the artifact flow and user journey resolve the conflict.
   Domain classification may choose vocabulary, but it must never choose the diagram topology. The topology must come from repository-specific execution and artifact evidence.
10. Reject shallow diagrams before rendering or accepting an automated draft.
   A non-trivial repository diagram is too shallow if it has fewer than 10 meaningful nodes, only 3-5 generic stages, no implementation evidence beyond README/file names, no shared intermediate, no explicit outputs, no optional/side/setup classification, or a main path that could describe almost any repo in the same assay family.
   When a shallow risk is detected, split broad labels into concrete stage nodes, add repo-specific mode/entrypoint/output vocabulary, add shared data hubs, and demote unproven side tools instead of leaving a generic overview.
11. The default output location is `./bio-svg-output/<repo>-workflow.svg`; reuse it silently unless the user explicitly asks for another path.
12. Generate a detailed primary workflow by default when the repository has one dominant pipeline. If several pipelines are equally important, generate a concise overview plus one detailed main workflow when useful.
13. Prefer 12-30 nodes when that level of detail is justified. Split functions into multiple small boxes rather than putting too many ideas into one node.
   Choose the number of columns from the workflow itself.
   Use fewer columns for compact workflows and add more only when the repository structure clearly needs them.
   Do not preserve a fixed six-column skeleton by habit.
   Treat columns as ordering hints, not as a requirement for full-height global alignment.
   If one lane-column position would hold more than about 4 nodes, redesign that family into extra columns, a dedicated lane, or a local method region before rendering.
   Do not assume every later stage must sit farther right or lower than the previous one.
   Use fold-back lanes, return clusters, and nearby outputs to reclaim underused space when a strict right/down expansion would create a triangular composition.
   If one lane starts reading like a very wide horizontal strip, regroup it so the renderer can fold it into tighter horizontal bands.
14. Render with `bio-svg-render`, then delete the temporary spec, any temporary fetched repository, and any other transient files created during inspection or validation unless the user asked to keep them.
   This includes temporary clones, downloaded archives, extracted snapshots, HTML previews, screenshots, and copied scratch work.
15. Use `bio-svg-auto` as the default operational path for routine repository-to-SVG requests, but not as a substitute for LLM interpretation when the repo is non-trivial.
16. Once the source and output path are known, complete inspection, spec writing, rendering, and cleanup in one continuous pass.
   Do not ask for extra confirmation between those substeps.
   Keep user-visible progress updates sparse and high-signal.
   If a remote fetch fails, rely on the automated command's built-in archive/API/clone fallbacks before surfacing a blocker; do not add another manual fallback chain outside it.

Default autonomy:
- Do not ask the user to choose between overview versus detailed unless the repository truly has several unrelated pipelines of equal importance. Default to the most useful detailed primary workflow.
- Do not ask the user to choose the output path unless they explicitly requested a custom path. Use `./bio-svg-output/<repo>-workflow.svg`.
- Do not ask whether to keep intermediate JSON or temporary clones unless the user explicitly asked for them.
- Do not ask whether to rely on heuristics or the model. Prefer model-led inspection.
- Once the repository target and output path are known, do not pause for confirmation before fetch, inspect, retry, render, self-check, or cleanup.
- Default to deleting all temporary specs, clones, archives, extracted snapshots, HTML previews, screenshots, and other scratch artifacts after the final SVG is produced.
- Only ask a follow-up question when the repository target itself is ambiguous or missing.

Design rules:
- Preserve the repository's own terminology.
- Use solid edges for confirmed transitions and dashed edges for inferred or optional branches.
- Make the diagram documentation-ready and visually structured.
- Prefer more small, clear nodes over oversized text-heavy blocks.
- Never use tiny meta text as a dumping ground for methods, parameters, outputs, or caveats. If a node needs more than three title lines or two short meta lines, split it into sibling nodes, a nearby bundle node, or a note outside the main box.
- Use multiple lanes, explicit branches, report/output sidebars, and grouped containers when they help clarity.
- Split large method bundles into several method nodes when the repository documents those methods separately.
- Do not stop at file names or command names alone; read enough implementation code to explain the stage responsibilities in meaningful domain language.
- Prefer shared dispatch hubs and shared downstream analysis regions over duplicated repeated method stacks.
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
- Avoid placing notes or outputs in distant empty columns when a closer placement would keep the figure tighter.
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
- Keep the diagram presentation-ready.
- Support both remote GitHub repositories and local directories in the same workflow.
