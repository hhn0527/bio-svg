# Workflow Spec for `render_workflow_svg.py`

The renderer expects a JSON file. Keep specs readable, but do not underspecify a complex workflow.

Columns are ordering hints, not a promise of strict full-height global alignment.
The renderer compacts each lane independently so sparse lanes do not inherit large empty gaps from dense lanes.
A later stage may reuse an earlier column when lane separation, grouping, and routing keep the chronology obvious.
Very wide lanes may also fold into multiple horizontal bands, so specs should favor readable local grouping over one uninterrupted row.

## Top-level fields

```json
{
  "title": "Repository workflow title",
  "subtitle": "Short subtitle",
  "theme": "amber-lab",
  "show_columns": false,
  "columns": [
    {"id": "inputs", "label": "Inputs"},
    {"id": "core-a", "label": "Core A"},
    {"id": "core-b", "label": "Core B"},
    {"id": "core-c", "label": "Core C"}
  ],
  "lanes": [
    {"id": "repo", "label": "Repo Signals"},
    {"id": "pipeline", "label": "Primary Flow"},
    {"id": "return", "label": "Return Flow"},
    {"id": "results", "label": "Results"}
  ],
  "nodes": [],
  "edges": [],
  "groups": [],
  "notes": []
}
```

Specs may also include an optional `_interpretation` object for internal evidence
ledger metadata. The renderer ignores unknown top-level fields, so this is useful
when saving a spec for review without changing the SVG layout.

## Dense-flowchart specs

Use `diagram_type: "dense-flowchart"` when the user asks for a detailed,
logic-heavy methods flowchart or when repository evidence has many stages,
parallel method families, and downstream branches that should remain visible as
small boxes. This route is intentionally different from `scientific-figure`:
`scientific-figure` is an overview schematic, while `dense-flowchart` is a
paper-methods flowchart with compact rectangles, thin orthogonal arrows, dashed
regions, and a structure-first style profile. The default profile is
`bioinformatics-dag`; use `scientific-illustration` when the user explicitly
asks for a richer, GPT-image-like scientific figure while still requiring
editable SVG and evidence-backed nodes. `colorful-bio-figure` remains accepted
as a compatibility alias for that scene engine.

Dense specs reuse the general schema:

```json
{
  "diagram_type": "dense-flowchart",
  "title": "Repository Dense Method Flowchart",
  "subtitle": "Small-box method logic",
  "theme": "paper-biomed",
  "dense_layout_family": "split-core",
  "dense_style_profile": "bioinformatics-dag",
  "dense_layout_backend": "internal",
  "groups": [
    {"id": "inputs", "label": "Paired inputs", "style": "dashed", "layout": "paired-inputs", "columns": 1},
    {"id": "preparation", "label": "Processing region", "style": "dashed", "layout": "process-region", "columns": 2},
    {"id": "methods", "label": "Parallel methods", "style": "dashed", "layout": "method-grid", "columns": 3},
    {"id": "reports", "label": "Report sidebar", "style": "dashed", "layout": "report-sidebar", "columns": 1},
    {"id": "outputs", "label": "Output stream", "style": "dashed", "layout": "output-stream", "columns": 5}
  ],
  "nodes": [
    {"id": "input", "label": "Input data", "group": "inputs", "kind": "input", "shape": "round"},
    {"id": "qc", "label": "Validate inputs", "group": "preparation", "kind": "process"},
    {"id": "shared", "label": "Shared object", "group": "preparation", "kind": "bundle", "shape": "stack"},
    {"id": "method-a", "label": "Method A", "group": "methods", "kind": "process", "shape": "worker"},
    {"id": "qc-report", "label": "QC report", "group": "reports", "kind": "report", "shape": "tag"},
    {"id": "report", "label": "Report", "group": "outputs", "kind": "output", "shape": "round"}
  ],
  "edges": [
    {"from": "input", "to": "qc"},
    {"from": "qc", "to": "shared"},
    {"from": "shared", "to": "method-a", "style": "dashed", "role": "fanout"},
    {"from": "method-a", "to": "qc-report", "role": "report"},
    {"from": "qc-report", "to": "report", "role": "report"}
  ]
}
```

Each node supports the usual `id`, `label`, `kind`, and optional `meta`, plus
generic dense-flowchart hints: `group`/`section`, `shape` (`rect`, `round`,
`capsule`, `diamond`, `worker`, `stack`, or `tag`), and `compact_label` for a
shorter visible label.
Each group supports `id`, `label`, optional `nodes`, optional `columns`,
`layout` (`paired-inputs`, `process-region`, `method-grid`, `report-sidebar`,
or `output-stream`; legacy `mainline`, `grid`, `sidebar`, and `outputs` remain
accepted aliases), optional `ellipsis`, and `style` (`dashed`, `solid`, or
`none`). Each edge supports optional `role` (`main`, `fanout`, `merge`,
`optional`, `example`, `feedback`, or `report`) to help the renderer use
bus-style fan-out, merge routing, and restrained curved cross-region links.
Group, node, and edge fields are generic; do not add repository-name,
path-name, banner-text, or output-path conditions to the renderer or auto
builder.

Dense flowcharts use layout families rather than one fixed template. Supported
families are `threaded-report`, `split-core`, `swimlane-return`,
`hub-and-workers`, and `stacked-protocol`. Specs may set top-level
`dense_layout_family` or `dense_spec.dense_layout_family`; otherwise the
renderer chooses deterministically from graph structure. Automatic specs should
record ranked candidates in `dense_spec.detail_ledger.layout_candidates` and
`_interpretation.dense_layout_candidates`. Candidate records include `family`,
`score`, `rank`, `selected`, `reasons`, and `penalties`, and are metadata only,
not visible SVG labels.

After the layout family is chosen, dense-flowchart also scores deterministic
aesthetic variants. Specs may set `dense_style_profile` (default
`bioinformatics-dag`; `scientific-illustration`, `colorful-bio-figure`, and
`paper-linework` remain supported), `dense_visual_intensity` (default `paper`; `minimal` and `vivid`
are reserved optional values), and `dense_layout_backend` (default `internal`;
`dot` is reserved as an optional backend). The renderer records ranked variant candidates in
`dense_spec.detail_ledger.aesthetic_candidates` and
`_interpretation.dense_aesthetic_candidates`. Each record contains `family`,
`variant`, `score`, `rank`, `selected`, `density_score`, `routing_score`,
`alignment_score`, `motif_score`, `reasons`, and `penalties`. Variants affect
method-grid columns, output-lane placement, report sidebars, process-frame
tightness, bus/merge routing, and small functional motifs; they are not visible
as labels on the SVG.

For `bioinformatics-dag`, candidates instead include DAG-oriented metrics:
`crossing_score`, `rank_alignment_score`, `edge_bundle_score`,
`label_density_score`, and `sink_balance_score`. This profile computes
Graphviz/Sugiyama-style ranks from the actual graph, aligns nodes into lanes,
keeps report/output nodes as compact sinks, and uses groups as light hulls
around positioned nodes rather than as large layout boxes.

`scientific-illustration` keeps the same evidence-backed graph, but first
compresses it into visual roles: hero object, sample rail, prep zone,
method cluster, result/validation panels, report strip, and output terminals.
It then scores scene families such as `graphical-abstract-core`,
`storyboard-panels`, `results-gallery`, `central-hub-orbit`,
`diagonal-assay-cascade`, `multi-panel-method-board`,
`results-led-composition`, and `split-experiment-map`. The default
`dense_scene_boldness` is `balanced`, which targets 16-24 visible key nodes and
compresses lower-weight steps into inset lists, result cards, badges, or
metadata while preserving the complete graph. `colorful-bio-figure` remains a
compatibility alias for this scene engine unless `dense_legacy_colorful` is
explicitly set.

Scene-style specs add pure-SVG illustration primitives: low-saturation
gradients, soft shadows, light texture/pattern fills, matrix/cell/network/assay
hero glyphs, sample strips, micro heatmaps, tiny barplots, mini curves, dot
panels, callout insets, annotation brackets, layered cards, and soft ribbons.
Use this for requests such as "rich and colorful", "more like a GPT image
scientific figure", or "graphical-abstract feel", provided the user still
needs deterministic editable SVG rather than a raster illustration. Do not
invent extra scientific content; visual richness must be driven by real generic
structure already present in `nodes`, `edges`, and `groups`.

For scene-style specs, the renderer records `scene_candidates`,
`visual_compression_map`, `visual_storyboard`, and `suppressed_edges` in
`dense_spec.detail_ledger` and in SVG metadata. Candidate records include
`family`, `variant`, `boldness`, `score`, `rank`, `selected`, `hero_role`,
`visible_node_count`, `compressed_node_count`, `density_score`,
`hierarchy_score`, `panel_rhythm_score`, `routing_score`, `hero_area_score`,
`node_reduction_score`, `panel_asymmetry_score`, `edge_suppression_score`,
`content_balance_score`, `content_balance_metrics`, `reasons`, and
`penalties`. The rendered SVG also records
`dense-scene-distribution-metrics`, including quadrant shares, center of mass,
dead-space ratio, and group spacing checks. These records are metadata only and
are not displayed in the SVG.

Use this route when a compact detailed diagram is more useful than a polished
overview. A good dense-flowchart often has 20-40 small boxes, visible method
families, and a few merge or shared-object nodes. It should default to a
bioinformatics DAG figure: white page, compact 28-38px nodes, low-radius
rectangles, thin gray orthogonal arrows, outline-only lane hulls, weak titles,
edge bundles for high fan-out, merge gates for high fan-in, compact sinks for
reports/outputs, and very few curves. Avoid large cards, big hero titles,
filled container panels, motif clutter, or empty poster-like layouts. Do not
copy target repository console banners or package startup text into generated
specs unless that text is itself a documented workflow artifact.

When the user explicitly wants a GPT-image-like editable scientific drawing,
switch only the style profile to `scientific-illustration` (or the compatible
`colorful-bio-figure` alias); keep the same detailed graph spec, evidence
ledger, candidate metadata, and project-agnostic routing rules. The scene route
is still pure SVG: use optional `group.scene_role` and `node.visual_role` to
make sample rails, shared objects, method clusters, result panels, and output
terminals explicit without switching to bitmap generation. The automatic CLI
accepts `--dense-style-profile scientific-illustration` plus optional
`--dense-visual-intensity paper`, `--dense-scene-boldness balanced`,
`--dense-scene-family`, and `--dense-scene-variant`;
omitting those flags keeps the paper balanced defaults, and omitting the style
flag keeps the rigorous black/gray DAG default.
The scientific-illustration renderer must pass the content distribution balance
gate: scene groups can be asymmetric, but the final SVG should not leave one
same-height corner empty while another quadrant carries most of the nodes,
panels, and result outputs.

## Scientific-figure specs

Use `diagram_type: "scientific-figure"` for package/toolkit/SDK repositories
where the best output is a publication-style scientific schematic rather than a
large workflow graph. This is the preferred automatic shape for toolkits with a
clear story and enough evidence, unless the repository is a strict workflow
engine or a module ecosystem with no visual mainline.

Scientific figures are selected from layout families instead of one fixed
template. Supported families are `comparison-merge`, `convergent-upstream`,
`hub-core`, `layered-bands`, and `fold-back`. The generator should choose the
family automatically from the project story; users should not need to specify it
for routine use. Automatic specs record ranked layout candidates in
`figure_spec.detail_ledger.layout_candidates` and
`_interpretation.scientific_layout_candidates`; these records explain the
selection but are not rendered into the SVG.

Minimal scientific figure example:

```json
{
  "diagram_type": "scientific-figure",
  "figure_style": "paper-biomed",
  "layout_family": "comparison-merge",
  "title": "Toolkit Scientific Figure",
  "subtitle": "Publication-style overview",
  "theme": "paper-biomed",
  "figure_spec": {
    "main_story": "Inputs are validated, alternative modes create a shared object, selected analyses run, and outputs are exported.",
    "story_signature": {
      "has_alternative_modes": true,
      "has_shared_object": true,
      "has_parallel_core_modules": true,
      "has_side_branches": false,
      "output_family_count": 4
    },
    "input_qc": {"nodes": [{"id": "inputs", "label": "Input data", "kind": "input"}]},
    "mode_panels": [{"id": "raw-mode", "label": "Raw-data mode"}],
    "shared_intermediate": {"id": "shared", "label": "Shared object", "kind": "bundle"},
    "core_analysis": {"nodes": [{"id": "scoring", "label": "Scoring"}]},
    "outputs": [{"id": "tables", "label": "Tables", "kind": "output"}],
    "visual_nodes": [],
    "detail_ledger": {},
    "evidence_map": {}
  }
}
```

Keep visible content compact: usually 8-16 main visual nodes. Put method lists,
function names, optional parameters, and shared-input relationships in
`detail_ledger` or `evidence_map` instead of expanding the drawing. The SVG is
pure vector and should read like a restrained paper methods figure: light panel
backplates, thin arrows, low-saturation fills, compact labels, and only subtle
icon-like glyphs. Dense `fold-back` scientific figures can display method lists
as small pills beneath core cards and render `side_branches` in a separate
downstream/optional analysis panel.

## Semantic-schematic specs

Use `diagram_type: "semantic-schematic"` for publication-style overview figures:
package/toolkit/SDK repositories with a clear story such as input/QC -> one or
more preparation modes -> shared object -> core analysis modules -> outputs.
This is not a shallow fallback. It is a compression format for deep understanding:
keep only 8-14 visible high-value nodes, put method lists in subtitles, and use
arrows only for data objects, result tables, model outputs, or report flow.
Classify relationships before drawing them. Semantic schematics use
`semantic_relations` with the relation types `backbone`, `mode_entry`,
`mode_merge`, `shared_to_core`, `core_to_outputs`, `side_branch`, and
`evidence_only`. Shared inputs, parallel methods, and function-call adjacency
should usually be `evidence_only` and recorded in `relationship_ledger`, not
drawn as fan-out arrows.

Prefer this shape over `module-map` when the repository has a visual narrative.
Prefer `module-map` when the repository is mostly a module ecosystem without a
clear mainline. Prefer the normal workflow spec for strict DAG repositories such
as Nextflow, Snakemake, WDL, or CWL, where exact dependency edges are the point.

Minimal semantic schematic example:

```json
{
  "diagram_type": "semantic-schematic",
  "schematic_style": "publication",
  "title": "Toolkit Semantic Schematic",
  "subtitle": "Publication-style overview",
  "theme": "amber-lab",
  "schematic_spec": {
    "schematic_style": "publication",
    "max_visible_nodes": 14,
    "max_arrows": 12,
    "edge_policy": "semantic-grammar",
    "main_story": "Inputs are validated, converted into a shared object, analyzed by selected modules, and exported as tables and reports.",
    "macro_regions": [
      {"id": "input-qc", "motif": "input-qc", "label": "Input / QC"},
      {"id": "mode-region", "motif": "alternative-mode", "label": "Modes"},
      {"id": "shared", "motif": "shared-intermediate", "label": "Shared object"},
      {"id": "core", "motif": "core-analysis", "label": "Core analysis"},
      {"id": "outputs", "motif": "output-ribbon", "label": "Outputs"}
    ],
    "input_qc": {
      "label": "Input / QC",
      "nodes": [
        {"id": "inputs", "label": "Raw data / matrices", "meta": "accepted inputs"},
        {"id": "qc", "label": "Input validation", "meta": "format and sample checks"}
      ]
    },
    "mode_panels": [
      {
        "id": "raw-mode",
        "label": "Raw-data mode",
        "nodes": [
          {"id": "prep", "label": "Preprocess", "meta": "QC / cleanup"},
          {"id": "quant", "label": "Quantify", "meta": "counts or abundance"}
        ]
      }
    ],
    "side_branches": [
      {"id": "reference", "label": "Reference preparation", "meta": "optional resources", "output_index": 2}
    ],
    "shared_intermediate": {"id": "shared-object", "label": "Shared analysis object", "meta": "matrix / object / call set"},
    "core_analysis": {
      "label": "Core analysis modules",
      "nodes": [
        {"id": "scoring", "label": "Scoring", "methods": ["PCA", "z-score", "enrichment"]},
        {"id": "modeling", "label": "Modeling", "methods": ["clustering", "classifiers"]}
      ]
    },
    "outputs": [
      {"id": "tables", "label": "Tables"},
      {"id": "figures", "label": "Figures"},
      {"id": "reports", "label": "Reports"}
    ],
    "semantic_relations": [
      {"id": "input-sequence", "type": "backbone", "channel": "input_sequence", "from": "inputs", "to": "qc"},
      {"id": "input-bus", "type": "backbone", "channel": "top_bus", "from": "input-qc", "to": "top-bus"},
      {"id": "mode-entry", "type": "mode_entry", "channel": "top_bus", "from": "top-bus", "to": "raw-mode"},
      {"id": "mode-merge", "type": "mode_merge", "channel": "merge_rail", "from": "raw-mode", "to": "shared-object"},
      {"id": "reference-side", "type": "side_branch", "channel": "bus", "from": "top-bus", "to": "reference"},
      {"id": "reference-output", "type": "side_branch", "channel": "output", "from": "reference", "to": "outputs"},
      {"id": "shared-core", "type": "shared_to_core", "channel": "trunk", "from": "shared-object", "to": "core"},
      {"id": "core-outputs", "type": "core_to_outputs", "channel": "trunk", "from": "core", "to": "outputs"},
      {"id": "shared-consumed-by-scoring", "type": "evidence_only", "from": "shared-object", "to": "scoring", "visible": false}
    ],
    "relationship_ledger": {
      "policy": "semantic-grammar",
      "shared_input_rule": "parallel consumers of the same shared object stay evidence_only unless a real result object flows between modules"
    },
    "visible_nodes": [],
    "hidden_details": {},
    "evidence_map": {}
  }
}
```

`schematic_spec.main_story` is the one-sentence project logic. `macro_regions`
declares the visual motifs the renderer should use; direct motif fields such as
`input_qc`, `mode_panels`, `side_branches`, `shared_intermediate`,
`core_analysis`, and `outputs` carry the actual nodes.

Compression rules:

- Multiple same-kind methods become one visible node with `methods` or
  `hidden_details`; do not split them into many small cards unless the project
  really has separate result handoffs.
- Alternative execution paths become `mode_panels`.
- Independent setup, reference, benchmark, validation, or helper work becomes
  `side_branches`, not extra main-spine boxes.
- Final artifacts should converge into the bottom `outputs` ribbon.
- Every visible node should appear in `evidence_map` or `_interpretation`.
- Do not draw an edge only because two modules share the same input object.
- If a hidden dependency matters to interpretation, preserve it in `meta`,
  `methods`, `hidden_details`, `evidence_map`, or a small number of explicit
  `edges`.

## Module-map specs

Use `diagram_type: "module-map"` when the repository is better understood as a
toolkit or method ecosystem than as one strict execution DAG. This is the right
shape for packages where many analysis modules consume the same matrix, object,
reference set, model, or result bundle. It intentionally renders only a few
spine arrows and puts methods inside module cards instead of drawing a connector
for every method relationship.

The goal of `module-map` is to lower arrow complexity, not to lower project
understanding depth. Apply the same repository inspection depth gate that a
normal workflow graph requires. The shared object, module families, methods,
sidecars, and deliverables should come from repository-specific docs, entrypoints,
source modules, examples, tests, or output evidence. A module map with generic
cards such as `Analysis`, `Visualization`, and `Outputs` is still shallow unless
those cards contain concrete repo-specific methods, inputs, outputs, and evidence.

Do not use `module-map` for strict workflow engines where every dependency edge
is important to reproduce execution order. Use the normal workflow spec for
Nextflow, Snakemake, WDL, CWL, and similar DAG-first repositories unless the user
explicitly asks for a high-level module overview.

Minimal module-map example:

```json
{
  "diagram_type": "module-map",
  "title": "Repository Module Map",
  "subtitle": "Shared objects, analysis modules, and deliverables",
  "theme": "forest-genome",
  "spine": [
    {"id": "inputs", "label": "Input data", "meta": "counts / tables / objects", "kind": "input"},
    {"id": "preprocess", "label": "Preprocess", "meta": "normalize / annotate / clean", "kind": "process"},
    {"id": "shared", "label": "Shared analysis object", "meta": "matrix / model / object", "kind": "bundle"},
    {"id": "modules", "label": "Analysis modules", "meta": "parallel consumers", "kind": "process"},
    {"id": "outputs", "label": "Deliverables", "meta": "tables / plots / reports", "kind": "output"}
  ],
  "modules": [
    {
      "id": "primary-family",
      "label": "Primary analysis family",
      "group": "profiling",
      "description": "Parallel methods consuming the shared object.",
      "input": "normalized matrix",
      "methods": ["Method A", "Method B", "Method C"],
      "outputs": ["result table", "score matrix"]
    },
    {
      "id": "secondary-family",
      "label": "Secondary analysis family",
      "group": "modeling",
      "input": "normalized matrix plus references",
      "methods": ["Method D", "Method E"],
      "outputs": ["annotations"]
    }
  ],
  "module_groups": [
    {"id": "profiling", "label": "Profiling Modules", "modules": ["primary-family"]},
    {"id": "modeling", "label": "Subtype and Models", "modules": ["secondary-family"]}
  ],
  "module_edges": [
    {"from": "primary-family", "to": "secondary-family", "label": "selected results"}
  ],
  "deliverables": ["score matrices", "summary tables", "figures"],
  "sidecars": [
    {"id": "references", "label": "Reference and setup resources"}
  ],
  "notes": [
    "Module cards are parallel consumers unless a card explicitly says otherwise."
  ]
}
```

`spine` is the short reading path across the top. Keep it to 4-6 items.
`modules` are the detailed repository-specific families; each module card may
include `description`, `input` or `consumes`, `methods`, `outputs`, and optional
`accent`. `deliverables` can be strings or objects with `label`. `sidecars` are
reference, setup, demo, benchmark, or optional regions that should not be forced
into the main dependency chain.

`module_groups` is the preferred way to keep the middle from becoming one
unstructured card block. Each group supports `id`, `label`, optional
`description`, optional `accent`, and `modules` containing module ids. The
renderer lays groups as ordered columns with fixed gutters between them so
selected arrows have corridors. If `module_groups` is missing, the renderer
groups modules by each module's `group`/`module_group`/`category`/`section`
field, then falls back to role inference from labels, methods, inputs, and
outputs.

`module_edges` adds a small number of relationship arrows inside the module
region. Use it for the few relationships that reveal the project logic: a module
that consumes another module's score table, a model that uses selected features,
a visualization/report module that summarizes upstream results, or a downstream
annotation step that depends on a prior caller. Each item supports `from`, `to`,
optional `label`, and optional `style` (`solid` or `dashed`). Endpoints should
match module `id` values. The renderer also accepts module-level `depends_on`,
`after`, `upstream`, `feeds_to`, and `downstream` fields and converts them into
module arrows.

Keep `module_edges` selective. A good module map often has 3-10 internal arrows
and never more than 15. It should not have zero arrows when there is real module
logic, and it should not draw one arrow between every pair. If modules are genuinely
parallel consumers of the same object, do not create fake serial arrows just to
add motion; use module `input` fields and group placement for those relationships.

For module maps, put most repository detail inside module cards and labels. The
renderer draws spine arrows, one arrow from the spine to the module region, a
small number of selected `module_edges`, and one arrow from the module region to
deliverables. It does not draw method-to-method arrows, so the spec should not
try to encode a dense graph in `modules`.
If an omitted arrow would hide an important dependency, preserve that fact in the
module `description`, `input`, `outputs`, `module_edges`, `notes`, or the internal
`_interpretation` evidence ledger instead of pretending the dependency does not
exist.

## Themes

Available built-in themes:

- `amber-lab`
- `deep-ocean`
- `forest-genome`
- `clean-biomed`
- `paper-biomed`

You can override the spec theme with `--theme`.

## Nodes

Each node needs:

```json
{
  "id": "qc",
  "label": "QC and trimming",
  "lane": "pipeline",
  "column": "core-a",
  "kind": "process"
}
```

Useful optional fields:

```json
{
  "meta": "paired-end",
  "slot": 1,
  "width": 230,
  "dx": 18
}
```

`dx` is a small horizontal offset that lets a node break out of a rigid grid when that improves the composition.
`show_columns` is optional and defaults to `false`. Keep it false for most detailed paper-style diagrams.

Supported `kind` values:

- `anchor`
- `input`
- `process`
- `bundle`
- `output`
- `report`
- `terminal`
- `decision`

`slot` controls vertical stacking when multiple nodes share the same lane and column. If omitted, the renderer assigns slots in insertion order.
Use `anchor` as an invisible routing hub when several branches should split or merge cleanly without adding another visible box.

## Fold-back layouts

Do not assume every later stage must sit in a farther-right column.

- A dense late-stage family can live in a lower `return` lane while reusing `core-b` or `core-a`.
- Deliverables can sit beneath the stage that produces them instead of occupying one distant far-right output stack.
- Use `anchor` nodes, method-family bundles, and dashed group containers to make this return structure readable.

Example:

```json
{
  "id": "late-method",
  "label": "Late method family",
  "lane": "return",
  "column": "core-b",
  "kind": "bundle"
}
```

## Edges

```json
{
  "from": "qc",
  "to": "align",
  "label": "cleaned reads",
  "style": "solid"
}
```

Optional edge styles:

- `solid`
- `dashed`
- `curved`
- `dashed-curved`

Use `dashed` or `dashed-curved` for optional or inferred branches.
Use `anchor` nodes or nearby merge nodes when several arrows would otherwise converge into a crowded crossing.
Do not encode every obvious grouped relationship as a separate edge; grouped placement, bundles, and anchors should carry part of that meaning.

Routing-aware edge rules:

- Put a shared object hub between one producer and many consumers.
- Put a merge/report hub between many method outputs and one deliverable region.
- Keep solid object handoff edges even when labels are suppressed; they are the workflow skeleton.
- Use dashed edges for optional modes, but do not rely on a dense mesh of dashed edges to explain shared inputs.
- If more than three edges would leave one visible node, add an `anchor` or `bundle` node close to that fan-out.
- If more than three edges would enter one output, split outputs by family or add a report/merge node near the producers.
- Spread siblings across adjacent columns or a lower lane before accepting an edge-heavy stack.
- For method families, prefer `shared object -> method-family bundle -> 2-3 representative methods` plus a group container over `shared object -> every method`.
- For deliverables, prefer `method-family bundle/merge hub -> output bundle` over `each method -> every output`.

## Groups

Groups create translucent containers around related stages.

```json
{
  "label": "Default bundle",
  "from_column": "core-a",
  "to_column": "core-c",
  "from_lane": "pipeline",
  "to_lane": "return"
}
```

Optional fields:

```json
{
  "accent": "#2f855a"
}
```

## Notes

Notes add contextual callouts without crowding nodes.

```json
{
  "text": "Optional branch driven by config.",
  "lane": "results",
  "column": "core-b",
  "slot": 0
}
```

## Style guidance

- Use title case for column and lane labels.
- Keep node labels to 1-3 short lines.
- Put file names or mode hints into `meta` or notes.
- Keep the primary story obvious, but do not force strictly monotonic rightward growth when a fold-back layout would use the page better.
- Use groups for repeated bundles such as `default six methods` or `rule set`.
- Choose the column count based on the workflow, not by habit.
- Compact workflows often read better with 4-6 columns; complex workflows may justify more.
- Prefer 12-30 nodes over a shallow diagram when the repository clearly documents a richer process.
- Split overloaded boxes into multiple nodes instead of packing too many ideas into one label.
- When a command dispatches several documented methods, show the dispatcher and the individual method nodes instead of one oversized bundle.
- If that dispatcher would need more than about three or four outgoing edges, add intermediate branch bundles or method-family nodes before the individual leaves.
- Treat edge count as a design budget. If a group container and placement already make a relationship obvious, prefer fewer representative edges.
- When two entrypoints share a downstream analysis family, converge them into a shared analysis region instead of duplicating the same list twice.
- Separate report and export artifacts into their own nodes when several deliverables exist.
- Use multiple lanes to reduce clutter and crossings.
- In dense diagrams, spread complex method families across extra columns or lanes instead of squeezing them into one compact block.
- If one lane-column stack would exceed roughly 4 nodes, treat that as a warning sign and redistribute the family before rendering.
- If one lane would become an overwide horizontal strip, regroup that lane so the renderer can fold it into a tighter multi-band region.
- Spread deliverables across several output columns when that avoids a very tall single output stack.
- Avoid routing every method box into the same output box when grouping and proximity already communicate that relationship.
- If several sibling nodes stacked in one local cell would all point to the same downstream node, add a merge/bundle node or keep only the most informative representative connectors.
- Prefer nearby merge/output nodes for each method family over one distant all-purpose report box at the far edge.
- Allow downstream optional branches, reports, or method families to reuse earlier columns in a lower return lane when that fills dead space and keeps arrows readable.
- Keep notes near the stage they qualify; avoid sending one note to a distant mostly empty column.
- Do not create a named output lane and then leave it mostly empty; pull the outputs closer to the active region instead.
- When a dispatcher or shared matrix would emit several long cross-lane arrows, add a local branch lane, anchor hub, or method-family container before accepting the layout.
- Prefer fewer well-used columns over many sparsely used columns in compact diagrams.
- Treat columns as stage-order hints for the renderer, not as rigid visual scaffolding.
- Let the renderer compress sparse lanes instead of stretching every lane across the same full-width skeleton.
- Use `dx` sparingly to stagger nearby nodes when a perfectly rigid grid looks mechanical.
- If the figure still looks like a simple right/down triangle, redesign the spec instead of hoping spacing tweaks will fix it.

## Rendering example

```bash
python scripts/render_workflow_svg.py \
  --spec assets/spec-template.json \
  --output /tmp/repo-workflow.svg
```
