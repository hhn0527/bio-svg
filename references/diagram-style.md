# Diagram Style Guide

Use this guide when turning repository analysis into a visual layout.

## Target feel

Aim for something closer to a paper figure, architecture diagram, or methods schematic than a generic block diagram.

Good qualities:
- Dense but readable
- Structured by lanes or bounded regions
- Many small purposeful boxes instead of a few overloaded ones
- Explicit branch points and report/output sidebars
- A clear dominant reading direction without forcing every downstream step farther right and lower
- The primary execution line must preserve execution order; compact fold-back is useful for downstream method regions but should not reverse the main preprocessing/quantification spine.
- Enough functional detail that a reader can infer what each major stage actually does
- Slightly asymmetric when that improves balance; not every node needs to sit on a perfect grid

## Node density

- 12-30 nodes is acceptable when the workflow genuinely has that much detail.
- Prefer 1 concept per node.
- If a node needs more than 3 short lines, split it.
- Meta text is not a compression valve. Do not use small text to pack a method list, parameter list, or output catalog into one box; create sibling boxes or a bundle node instead.
- If a node mixes inputs, transformation, and outputs, split it into separate nodes.
- If one lane-column position would contain more than about 4 nodes, split that family across extra columns, a dedicated lane, or a local method region instead of stacking everything vertically.
- Balance density across the page. One region can be busier than another, but avoid a layout where one corner is overloaded while another same-height corner contains almost nothing.
- For `scientific-illustration`, this is enforced by renderer metadata: check `dense-scene-distribution-metrics` for quadrant shares, center-of-mass drift, dead-space ratio, and group spacing before accepting a rich SVG as final.
- If a late-stage method family becomes the densest part of the figure, spread it into a local grid or pull nearby outputs and side branches closer rather than preserving a sparse global alignment at all costs.

## Recommended layout pattern

When the repository is complex, prefer something like:

1. Evidence / entrypoint lane
2. Inputs / references lane
3. Main execution lane
4. Optional or mode-specific branch lane
5. Outputs / reports lane

This often reads better than a single flat left-to-right strip.

If the densest part of the workflow is a late method family, prefer a fold-back lane or return cluster over pushing that family deeper into the lower-right corner.

## Boxes

- Use `input` or `terminal` for source data and final streams.
- Use `process` for ordinary stages.
- Use `bundle` when a box intentionally represents a grouped sub-pipeline.
- Use `decision` for explicit mode or branch choices.
- Use `report` or `output` for tables, plots, summaries, and exported artifacts.
- If a bundle label starts hiding the actual biological or computational methods, split it into several normal nodes.

## Text rules

- Prefer short action phrases: `Trim adapters`, `Merge quant tables`, `Compute TME scores`.
- Put filenames, tools, or mode hints into `meta`.
- Avoid paragraph text inside nodes.
- Keep meta to at most 1-2 short lines. If the meta would need semicolons, long commas, or parenthetical caveats, it belongs in a nearby note or separate node.
- Split large output bundles into multiple output/report boxes.

## Edge rules

- Treat arrows as a limited budget. Draw only the connectors that materially improve readability.
- Treat arrows as an evidence budget too. If execution order is not clearly supported, do not draw a flow arrow.
- Use solid edges for confirmed execution flow.
- Use dashed edges for optional or inferred branches.
- Keep arrows mostly orthogonal and predictable.
- Avoid decorative labels on every edge; label only the transitions that need explanation.
- If several sibling nodes obviously belong to one grouped method family, do not insist on drawing every sibling-to-sibling or sibling-to-output connector.
- Edge labels should sit beside the route, not on top of the connector centerline.
- Do not place edge labels where they cover a node, a group badge, an arrowhead, or another edge label.
- If an edge label has no clean placement, simplify or omit it instead of forcing a collision.
- Prefer shared downstream hubs when several entrypoints feed the same later stages.
- Prefer shared data hubs for bioinformatics objects such as `TPM matrix`, `AnnData object`, `VCF`, `peak set`, or `protein matrix`; downstream analyses should fan out from the object they actually consume.
- Do not draw a serial arrow between two analyses that are parallel consumers of the same matrix or object. Connect both to the shared object, then connect only genuinely downstream synthesis steps.
- Before adding a long connector, check whether grouping, placement, a shared hub, or one representative connector communicates the relationship with less visual cost.
- When one dispatcher fans into many methods, insert branch bundles or merge nodes so the main dispatcher does not connect directly to every leaf.
- When several stacked siblings in one local cell all feed the same target, prefer one merge node, one bundle edge, or just a few representative connectors over a full comb of parallel arrows.
- Avoid near-parallel arrow trunks. If several routes would share almost the same corridor, route them through a hub or omit the least informative unlabeled connectors.
- If a side tool only shares an input class with the main workflow, show it as a sidecar region or note rather than inventing a main-flow connector.
- Avoid drawing long dashed connectors from primary inputs or shared matrices into every side tool. These usually create a visual mesh without adding workflow evidence.
- In dense figures, keep only representative optional connectors and let grouped placement, labels, and notes explain shared inputs.
- If three or more long cross-lane arrows leave the same node, redesign the spec so those arrows pass through a shared hub, anchor, or dedicated method lane instead of crisscrossing the figure.
- Prefer top-to-bottom routing for cross-lane transitions and left-to-right routing within a lane.
- A dominant direction does not require strictly monotonic placement. If a fold-back cluster uses the page better, let a later branch return into earlier columns.
- Do not use a snake or fold-back pattern for the main execution spine when it would make an earlier stage appear after its downstream consumer.
- Avoid long isolated trunks that look like unattached arrows.
- Use a few curved or dashed-curved arrows where they clarify optional branches, feedback paths, or long cross-region transitions.
- Do not force every box into a rigid one-to-one alignment if a slightly staggered arrangement produces cleaner flow and less dead space.
- Do not connect every method node to a single crowded output box when the relationship is obvious from grouping and placement; prefer fewer, more informative output connectors.

## Dense method flowchart option

Use `diagram_type: "dense-flowchart"` when the user asks for a rigorous,
small-box methods figure or when a repository has many concrete stages, method
families, optional branches, and outputs that would be lost in an overview.
This route should look closer to a bioinformatics methods DAG than to a
presentation infographic: compact rectangles, rank/lane alignment, thin
orthogonal arrows, dashed group hulls, white fills, gray strokes, and no
decorative color by default. If the user explicitly asks for a richer,
GPT-image-like scientific figure while preserving editable SVG logic, use the
`scientific-illustration` dense style profile; it changes the spatial grammar
to a scene-planned SVG scientific illustration while keeping the same
evidence-backed graph. `colorful-bio-figure` remains a compatible alias.

Choose it from generic signals only:

- The evidence ledger has many stages, workflow/source summary items, or
  method families.
- Several modules run in parallel from a shared object and then merge.
- The user explicitly asks for detail, small boxes, dense logic, or reference
  figure style.
- The figure needs around 20-40 meaningful nodes.

Do not choose it by repository name, path name, package banner, or output
directory. Test fixtures may use real repositories, but production renderer and
auto-builder logic must stay project-agnostic.

Dense flowchart rules:

- Prefer many short labels over a few large cards.
- Keep each box 1-2 title lines with optional tiny meta only for source or role.
- Let dense choose a layout family from structure instead of forcing one house
  template. `threaded-report` suits paired inputs plus a report sidebar;
  `split-core` suits two or more method families; `swimlane-return` suits many
  outputs and return/export lanes; `hub-and-workers` suits one shared object
  fanning out to many workers; `stacked-protocol` suits compact stepwise
  protocols.
- Default `dense_style_profile` to `bioinformatics-dag` and
  `dense_layout_backend` to `internal`; `scientific-illustration` is the
  explicit GPT-image-like editable SVG scene profile, `colorful-bio-figure` is
  a compatibility alias, and `paper-linework` remains accepted for old specs.
  The optional `dot` backend is reserved for explicit future use and must never
  be a required dependency.
- In `bioinformatics-dag`, compute rank/lane placement from real edges before
  drawing: inputs, preparation, shared objects, method lanes, merge/decision
  nodes, report sinks, and terminal outputs. Record `aesthetic_candidates`
  metadata with crossing, rank alignment, edge bundle, label density, and sink
  balance scores; do not show those scores in the SVG.
- Use explicit `dense_layout_family` only when the user asks for a specific
  composition. Otherwise record candidates in metadata and let the renderer pick
  deterministically from input rails, method groups, fan-out/merge degree,
  decision nodes, reports, outputs, and overall node count.
- Use functional motif groups: `paired-inputs`, `process-region`,
  `method-grid`, `report-sidebar`, and `output-stream`. Legacy `mainline`,
  `grid`, `sidebar`, and `outputs` are accepted aliases, but new specs should
  use the motif names.
- In `scientific-illustration`, keep the same evidence rules but let a scene
  planner compress low-weight nodes into metadata-backed insets and choose a
  non-uniform composition from generic structure. It should expose a focal
  analytical object, sample rails, prep zones, method clusters, result panels,
  report strips, output terminals, soft ribbons, and micro result glyphs.
  `dense_scene_boldness` defaults to `balanced`: keep 16-24 visible key nodes,
  expand the hero object and result panels, and move lower-weight details into
  `visual_compression_map`, `visual_storyboard`, and `suppressed_edges`
  metadata. Scene families include `graphical-abstract-core`,
  `storyboard-panels`, and `results-gallery` in addition to the older
  structure-led scene families. `dense_visual_intensity` defaults to `paper`:
  pure-SVG low-saturation
  gradients, soft shadows, light grid/texture patterns, matrix/cell/network or
  assay hero glyphs, sample strips, micro heatmaps, tiny barplots, mini curves,
  dot panels, callout insets, annotation brackets, and layered cards should
  make real modules easier to scan; they must not add fake assays, fake
  outputs, or project-specific decorative content.
- Use dashed hulls for inputs, preparation, method families, downstream logic,
  outputs, and optional branches; hulls must hug positioned nodes instead of
  driving the layout or becoming large empty containers.
- Use `worker` shapes for repeated method/worker siblings, `stack` for shared
  matrices or collections, `tag` for report/sidebar entries, and `diamond` for
  decisions or merges. Keep ordinary process nodes as small rectangles.
- Use shared-object and merge nodes plus bus-style fan-out/merge routing to
  avoid a full comb of arrows; use those motifs only when the graph structure
  actually has high fan-out or high fan-in.
- Keep arrows thin and mostly orthogonal; label only transitions that need it.
  Reserve curved dashed links for `example`, `feedback`, optional cross-region,
  or report relationships so they add rhythm without becoming a mesh.
- Put report/statistics lists in a right sidebar when several diagnostics or
  export summaries exist, and put final deliverables into a bottom or nearby
  `output-stream` instead of a distant large output card.
- Do not add large icons, output ribbons, decorative panels, or tall empty
  poster layouts.
- Do not copy a target repository's console startup banner into the diagram
  unless the banner is a real workflow artifact being documented.

## Routing-Aware Layout

Lay out the figure so arrows have corridors before asking the renderer to solve the routing.

- Leave horizontal gutters beside dense method families, shared matrices, and report/export hubs.
- Avoid putting a dispatcher, shared object hub, and all consumers in the same tight lane-column stack.
- If a node has more than three meaningful outgoing or incoming relationships, give it nearby branch/merge nodes or spread its neighbors across adjacent columns.
- Do not pack method siblings so tightly that all arrows must enter the same side of every box; use two-column local grids, staggered `dx`, or a lower branch lane.
- Prefer short local arrows inside a method family and one longer summarized arrow out of the family.
- Place report/output nodes near the producing method family so output arrows are short and do not all converge on one distant corner.
- If a region has unused whitespace, move low-risk outputs, optional branches, or merge hubs into that space instead of leaving a dense cluster elsewhere.
- Preserve enough vertical space between lanes for cross-lane bus routes, especially when a shared data object fans out to several downstream analyses.
- When a relationship arrow disappears or becomes ambiguous, first move the target/source closer or add a hub; only then consider removing the edge.

## Arrow Simplification By Understanding

Simplify arrows by simplifying the interpretation, not by hiding random edges.

- Identify the single object handoff that makes a method family coherent, then draw that handoff once.
- Use a visible bundle node for `parallel methods`, `signature collections`, `variant annotation tools`, `peak analyses`, `protein quantification methods`, or any equivalent method family.
- Use group containers and labels to communicate method membership; avoid one arrow from the shared object to every leaf method when the methods are clearly siblings.
- Use a merge/report hub when many method outputs feed one deliverable set.
- Keep only representative leaf connectors when they clarify that a hub fans into the family.
- If removing an arrow would make execution order or object flow ambiguous, do not remove it; introduce a better hub instead.
- The best complex diagram often has fewer arrows than relationships because groups, lanes, and hubs carry part of the meaning.

## Scientific figure option

For package/toolkit/SDK repositories with a clear analysis story, prefer
`diagram_type: "scientific-figure"`. This is the default route for polished
scientific drawings: the renderer chooses a layout family instead of forcing one
fixed schematic format.

Use layout families as visual grammar:

- `comparison-merge`: alternative upstream modes converge into a shared object.
- `convergent-upstream`: several preparation or side channels converge into one analysis object.
- `hub-core`: a central shared object feeds several analysis families.
- `layered-bands`: the story is cleanly layered from input to outputs.
- `fold-back`: a dense downstream region uses a lower return area to avoid an oversized canvas.

Scientific figures should feel like an editable paper methods figure: compact
labels, low-saturation fills, thin arrows, light semantic regions, a few subtle
icon-like glyphs, and compact outputs. The default `paper-biomed` theme favors
print-friendly contrast over saturated presentation colors.
For dense toolkit stories, prefer a fold-back figure that keeps preprocessing
modes, the shared matrix/object, core modules, visible method pills, downstream
side branches, and outputs in distinct panels instead of compressing everything
into a few broad cards.
Do not make the canvas larger to fit every function name. Preserve accuracy in
`detail_ledger` and `evidence_map`, and reserve the SVG for the visual story.
Automatic scientific specs should keep ranked layout candidates in
`detail_ledger.layout_candidates` and `_interpretation.scientific_layout_candidates`
so reviewers can see why a family was chosen without adding scoring text to the
figure itself.

## Publication semantic schematic option

When a package or toolkit has a clear visual story, prefer
`diagram_type: "semantic-schematic"` over a dense workflow graph or a module
map. This is the "paper methods figure" shape: wide horizontal canvas, a few
large semantic regions, compact node budget, and a bottom output ribbon.

Use it when the real story can be compressed into something like:

`input/QC -> preparation modes -> shared object -> core analyses -> outputs`

The target is 8-14 visible nodes. Method lists, function names, and tool
families should live inside node subtitles through `methods` or
`hidden_details`, not as one card per method. Keep 4-6 macro regions:
input/QC, alternative modes, shared intermediate, core analysis, side branches,
and output ribbon. Not every repository needs every motif.

Arrow rules for semantic schematics:

- Arrows carry data objects, result tables, model outputs, or reports.
- Classify every relationship first as `backbone`, `mode_entry`,
  `mode_merge`, `shared_to_core`, `core_to_outputs`, `side_branch`, or
  `evidence_only`.
- Do not draw every function call or every shared-input relationship.
- Shared input consumption is expressed by the shared object anchor, grouping,
  node text, and `relationship_ledger` entries.
- Treat `max_arrows` as a safety valve. The main simplification mechanism is
  relationship grammar plus fixed channels: top bus, merge rail, shared-to-core
  trunk, core-to-output trunk, and side-branch lanes.
- The reader should see a small semantic skeleton, not a dependency mesh.
- If an important dependency is not drawn, write it into the visible node text,
  `hidden_details`, or the evidence ledger.

Reject this format when exact DAG order is the main message. For workflow-engine
repositories, the normal workflow graph should remain the default.

## Module-map option

When a repository is a package or toolkit with many methods that consume the
same object, prefer a `diagram_type: "module-map"` spec over a dense workflow
graph. A module map should show:

- A short top spine: inputs, preprocessing, shared object, analysis modules, deliverables.
- Ordered `module_groups` for preprocessing, profiling, scoring, modeling, reporting, or equivalent repository-specific regions.
- Module cards inside those groups, with methods listed inside cards.
- A few selected arrows between module cards when they reveal real dependency or result flow.
- Deliverables as a compact output region.
- Sidecars for references, demos, benchmarks, setup helpers, or optional utilities.

The goal is lower arrow complexity, not lower project understanding depth. This
is not a fallback for shallow understanding. The module cards still need
repository-specific methods, inputs, outputs, and evidence-backed distinctions.
It is a way to express the real logic when the honest topology is parallel
module consumption rather than a long dependency chain.

Reject a module map if it simply replaces a shallow workflow with broad buckets.
The card content should preserve what deep inspection learned: the real shared
object, the major module families, representative methods, important sidecars,
and final deliverables. Missing arrows are acceptable only when grouping,
labels, module inputs, and outputs still preserve the relationship.

Do not let the middle become a shapeless block of cards. Add selected
`module_edges` when the project has real module-to-module logic, usually 3-10
and never more than 15. Examples include
feature selection feeding modeling, deconvolution outputs feeding clustering,
annotation results feeding reporting, or evaluation results feeding summaries.
Do not add arrows between modules that merely share the same input object.

Leave clear gutters between module groups. If arrows need to cross several
groups, route them through top or bottom rails rather than through card centers.
If several modules all share the same matrix or object, put them in the same
group or neighboring groups and record the shared object in `input`; do not draw
shared-input fan-out arrows.

Use normal workflow specs when exact execution order or rule dependencies are
the main story. Use module maps when drawing all honest relationships would
produce a visually noisy arrow mesh.

## Tightness rules

- Keep the active content region compact; do not spread a small number of nodes across many empty columns.
- If a lane uses only a few stages, keep notes and outputs close to the active nodes rather than parking them at the far edge.
- Split deliverables across nearby positions before creating one very tall output stack.
- If one method family is much denser than the rest of the diagram, give it its own local branch structure instead of forcing the rest of the figure to stretch around it.
- If a method family still feels tall after being isolated, arrange it as a 2-column local grid before accepting a single long vertical stack.
- If one lane becomes a very wide horizontal strip, break it into a fold-back banded region instead of preserving one endless left-to-right row.
- If density is still lopsided after grouping, rebalance by spreading the dense region horizontally or by moving nearby outputs and optional branches into the underused area.
- Do not let the whole figure devolve into a simple right/down triangle if a fold-back or return layout would use the empty side of the page better.
- Do not leave a named output lane mostly empty. Collapse it, merge it with a nearby lane, or move the real outputs closer to where they are produced.
- Before accepting a diagram, ask whether it looks like something that could plausibly appear in a paper methods figure or repository documentation figure.
- Then ask whether there is visible dead space, any cramped text, or any arrow whose source or destination is visually ambiguous.
- If so, tighten the layout and simplify the routing before accepting it.

## Grouping rules

- Use a dashed group container for repeated bundles, optional branches, or method families.
- Let grouping communicate family membership so arrows do not have to restate every obvious relationship.
- Use notes only for caveats, external dependencies, or ambiguity.
- If a note is central to the process, convert it into normal workflow nodes instead.
