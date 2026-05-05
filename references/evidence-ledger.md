# Evidence Ledger

Build this ledger privately before writing a workflow spec. It is a guardrail against
over-reading filenames, helper scripts, or unrelated modules.

## Ledger fields

```text
repository:
repo_style:
assay_or_analysis_family:
confidence:
canonical_entrypoint:
evidence_files:
user_journeys:
execution_graph:
artifact_graph:
primary_inputs:
reference_inputs:
shared_intermediates:
final_deliverables:
project_vocabulary:
same_domain_differentiators:
detected_tools:
tool_stage_hints:
domain_signal_rank:
accuracy_checks:
confirmed_main_path:
stage_evidence_table:
shallow_diagram_risk:
optional_branches:
shared_downstream_regions:
side_tools_or_helpers:
setup_or_reference_tasks:
test_or_demo_only:
negative_evidence:
depth_stop_status:
uncertainties:
```

## LLM interpretation notes

For complex repositories, add these private notes before mapping the spec:

```text
artifact_flow:
domain_reasoning:
main_path_evidence:
user_journey_evidence:
execution_graph_evidence:
artifact_graph_evidence:
parallel_or_alternative_methods:
side_or_setup_components:
edges_supported_by_objects:
```

- `artifact_flow`: raw input -> shared intermediate -> final deliverables.
- `domain_reasoning`: why this assay/analysis family fits better than nearby alternatives.
- `main_path_evidence`: exact docs, workflow rules, dispatcher calls, or examples proving the main path.
- `user_journey_evidence`: commands, examples, notebooks, or vignettes that show what a user is meant to run.
- `execution_graph_evidence`: dispatchers, rules, processes, function calls, and conditionals that prove execution order.
- `artifact_graph_evidence`: file/object handoffs that prove inputs, shared intermediates, and final deliverables.
- `parallel_or_alternative_methods`: methods that share an input object but should not be serialized.
- `side_or_setup_components`: utilities, reference builders, demos, tests, and benchmarks kept out of the spine.
- `edges_supported_by_objects`: what each major arrow carries.

## How to fill it

- `repo_style`: workflow engine, CLI toolkit, method repo, analysis compendium, package plus workflows, or mixed repository.
- `assay_or_analysis_family`: infer from inputs, intermediates, outputs, and docs. Avoid choosing from tool names alone.
- `confidence`: high when workflow files or dispatchers confirm the path; medium when README examples and outputs align; low when the path is inferred from loose signals.
- `canonical_entrypoint`: the command, workflow file, vignette, or dispatcher users are expected to run.
- `evidence_files`: only files you actually inspected or whose role is clear from repository structure.
- `user_journeys`: user-facing quick starts, tutorials, examples, or notebooks that prove intended usage.
- `execution_graph`: the main call/rule/process chain and important branch conditionals.
- `artifact_graph`: raw input -> shared intermediate -> final deliverables.
- `project_vocabulary`: mode names, stage names, output names, and method family nouns used by the repository.
- `same_domain_differentiators`: repo-specific commands, functions, workflow rules/processes, outputs, vignettes, and modes that would distinguish this repository from a related project in the same field.
- `detected_tools`: common bioinformatics tools found in workflow files, docs, or entrypoint code.
- `tool_stage_hints`: stage semantics inferred from `bio-tool-semantics.json`; use these as hints, not proof of execution.
- `domain_signal_rank`: competing assay/domain signals with scores and matches; use it to notice ambiguity.
- `accuracy_checks`: private conflict checks covering assay ambiguity, tool ambiguity, execution evidence, artifact consistency, and negative evidence.
- `confirmed_main_path`: stages with direct execution evidence.
- `stage_evidence_table`: one record per main node with role, evidence file/call, input artifact, output artifact, and outgoing object.
- `shallow_diagram_risk`: reasons the draft may be too simple for the repository; if non-empty, deepen or narrow the diagram before rendering.
- `optional_branches`: branches controlled by documented parameters, modes, conditionals, or separate examples.
- `side_tools_or_helpers`: utilities that share data types with the workflow but are not called by the canonical path.
- `negative_evidence`: demos, fixtures, setup scripts, benchmarks, wrappers, or imported-only modules intentionally excluded.
- `depth_stop_status`: whether the diagram passed the deep-project stop criteria.

## Decision rules

- If the canonical entrypoint is unclear, draw a conservative overview instead of inventing a single main path.
- If two workflows share inputs but produce different final deliverables, separate them or show a high-level dispatcher.
- If several methods are alternatives, draw them as sibling method nodes or a method family, not as a serial chain.
- If a branch is mentioned only in prose, use a dashed edge or note unless an example command proves it.
- If an output file is a temporary intermediate, do not place it in the deliverables lane.
- If a script builds indexes, downloads references, or prepares databases, classify it as setup unless the end-to-end command runs it.
- If a test fixture mirrors the workflow but uses toy data, use it to confirm shape but do not label it as the user-facing path.
- If a proposed main node cannot name an input artifact, output artifact, and supporting execution evidence, demote it or keep reading.
- If a proposed arrow cannot name the object or dependency it carries, replace it with grouping, proximity, or a note.
- If domain signals conflict, resolve them with artifact flow and the default user journey rather than the highest keyword count alone.
- If `shallow_diagram_risk` is non-empty for a non-trivial repository, do not accept the draft as final.

## Spec mapping

- `primary_inputs` become `input` or `terminal` nodes.
- `canonical_entrypoint` becomes an entry or decision node.
- `confirmed_main_path` becomes the main spine with solid edges.
- `optional_branches` become dashed branches, side lanes, or grouped method families.
- `shared_downstream_regions` become merge nodes or shared lower lanes.
- `final_deliverables` become output/report nodes close to the stage that produces them.
- `uncertainties` become notes only when they affect interpretation.

## Pre-render checklist

Ask these before rendering:

- Is every main-spine node supported by the ledger?
- Did the diagram preserve the repository's own vocabulary?
- Are optional branches visibly optional?
- Are side tools kept out of the main path?
- Are final outputs real deliverables rather than intermediates?
- Does every main node pass the depth gate?
- Does every main arrow carry a named object or execution dependency?
- Did `accuracy_checks` reveal competing assay signals or imported-only tools that should be demoted?
- Is `shallow_diagram_risk` empty, or did you intentionally choose a conservative overview because the evidence is genuinely sparse?
- Does the figure explain the biology or computation, not just file names?
