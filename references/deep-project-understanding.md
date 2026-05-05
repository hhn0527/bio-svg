# Deep Project Understanding Protocol

Use this protocol when a generated diagram feels too shallow, when the user asks for
stronger repository interpretation, or when the repository mixes several biological
tasks.

The goal is not to read more files for its own sake. The goal is to prove a coherent
scientific workflow from three independent views: user journey, execution graph, and
artifact graph.

## Three-Graph Reading

Build these three private graphs before committing to the main spine.

### 1. User Journey Graph

Answer what a normal user is meant to run.

Evidence to inspect:
- README quick start, tutorials, vignettes, notebooks, example commands.
- CLI entrypoints, package scripts, workflow engine launch commands.
- Example config files and documented output directories.
- Tests only when they mirror documented usage.

Record:
- Dominant commands or notebooks.
- Required inputs and references.
- Default mode versus named optional modes.
- Expected outputs named in docs or examples.

### 2. Execution Graph

Answer what code actually calls what.

Evidence to inspect:
- Workflow rules/processes and their dependencies.
- CLI dispatchers, `run_all` functions, subcommand registration, notebook cell order.
- Main stage modules called by the dispatcher.
- Config schema, defaults, and conditionals that change the path.
- Writers, report builders, and output path construction.

Record:
- Entrypoint -> stage calls -> method families.
- Branch conditions and mode switches.
- Parallel alternatives that share inputs but are not serial steps.
- Setup/reference builders that should stay outside the main path.

### 3. Artifact Graph

Answer what biological or computational object flows through the project.

Evidence to inspect:
- Input extensions and object classes.
- Reference assets and indexes.
- Intermediate files, matrices, objects, and databases.
- Final tables, figures, reports, model outputs, and exported objects.

Record:
- Raw input -> shared intermediate -> final deliverables.
- Which stage emits each main artifact.
- Which later stages consume the same artifact in parallel.
- Which outputs are final deliverables versus temporary intermediates.

## Depth Gate For Main Nodes

Each main-spine node should pass this gate:

```text
node:
role:
entry_or_call_evidence:
implementation_evidence:
input_artifact:
output_artifact:
edge_to_next_carries:
confidence:
```

If a node cannot name an input artifact, output artifact, and execution evidence, it
should become a dashed optional branch, side utility, note, or be omitted.

## Mandatory Deep Interpretation Dossier

For any non-trivial repository, assemble this private dossier before accepting the
diagram:

```text
user_journey_graph:
execution_graph:
artifact_graph:
same_domain_differentiators:
domain_signal_rank:
accuracy_checks:
stage_evidence_table:
negative_evidence:
shallow_diagram_risk:
```

This dossier is required when the repository has any of these signals:

- More than one entrypoint, command, workflow file, vignette, or notebook.
- More than one analysis module or method family.
- A config file that changes execution.
- A shared intermediate object consumed by multiple downstream methods.
- Optional branches, setup/reference tasks, demos, tests, or benchmarks.
- The user asks for a deeper interpretation or says previous output was too simple.

Do not render a confident detailed SVG until the dossier can explain why the chosen
main path is the right one.

The `same_domain_differentiators` field is mandatory for related projects. Fill it
with repo-specific commands, stage functions, workflow rules/processes, output names,
vignettes, and mode names. If this field is sparse, the diagram is not deep enough.

## Required Evidence Matrix

For detailed diagrams, collect at least one item from each row when the repository
contains it:

```text
entrypoint evidence: command, workflow file, vignette, or notebook proving how users start
stage implementation evidence: concrete modules/rules/processes behind the main labels
parameter evidence: config schema, defaults, CLI options, or documented mode switches
artifact evidence: input/intermediate/output objects or path builders
optional branch evidence: conditionals, separate subcommands, or documented alternative modes
negative evidence: tests, demos, setup scripts, or benchmarks excluded from the main path
```

Use negative evidence deliberately. It is how the diagram avoids pulling every nearby
module into the main workflow.

## Project Vocabulary Extraction

Before inventing labels, extract the repository's own vocabulary:

- Mode names and subcommand names.
- Stage names from rules, processes, functions, or notebook headings.
- Output folder names and report/table names.
- Object names used repeatedly in docs and code.
- Method family names explicitly advertised by the project.

Preserve those nouns, but translate vague code names into biological actions when the
implementation makes the action clear.

## Deep Inspection Stop Criteria

Stop reading and draw only when these are true:

- The primary input object is known.
- The shared intermediate or handoff object is known, if one exists.
- The final deliverables are known.
- The dominant user journey is known, or the diagram is explicitly an overview.
- Every main-spine node has a file, rule, command, or example supporting it.
- Every main arrow carries a named data object or execution dependency.
- Parallel alternatives are not serialized just to make a pretty line.
- Side utilities, setup tasks, benchmarks, and demos are classified outside the spine.

If these are not true, do not compensate with generic boxes such as `analysis`,
`processing`, or `workflow`. Read the missing evidence or draw a conservative overview.

## Accuracy Checks For Bioinformatics Repos

Before drawing, run these conflict checks privately:

- Assay ambiguity: if two assay families have strong evidence, keep the diagram at the
  shared artifact level until the default user journey resolves the ambiguity.
- Tool ambiguity: tools such as STAR, Bowtie2, BWA, samtools, PCA, UMAP, and MultiQC
  do not identify a domain by themselves.
- Object consistency: the claimed domain must match the input -> intermediate ->
  deliverable chain. For example, FASTQ -> BAM -> VCF is not an RNA-seq expression
  workflow even if RNA-seq tools appear elsewhere.
- Execution consistency: an imported module, helper function, or installed dependency
  is not a workflow stage unless a dispatcher, workflow rule, tutorial, or command
  actually invokes it.
- Branch consistency: alternative methods that consume the same object should be
  siblings or a method region, not a serial chain.
- Negative evidence: tests, benchmarks, reference builders, simulations, and demos can
  confirm vocabulary but should not define the production path.
- Deliverable consistency: final outputs should be user-facing tables, figures,
  reports, models, objects, or file bundles, not transient scratch files.

If any check fails, fix the interpretation before fixing the layout.

## Shallow Diagram Rejection Gate

Reject the draft as too shallow if any of these are true for a non-trivial repo:

- The main figure has fewer than 10 meaningful workflow nodes.
- The main spine is only `inputs -> workflow -> analysis -> outputs` or another
  generic 3-5 step chain.
- Node labels could apply to almost any repository in the same assay family.
- The diagram would still look correct after changing only the repository name to a
  related project in the same domain.
- The main topology comes mostly from a domain blueprint rather than repository
  commands, functions, rules/processes, modes, or output names.
- There is no implementation evidence beyond README text or file names.
- There is no named shared intermediate or handoff object.
- There are no final deliverables named with the repository's own vocabulary.
- Optional branches, setup/reference tasks, side utilities, demos, tests, and
  benchmarks are not classified.
- Parallel method families are collapsed into one box or serialized without evidence.

When this gate triggers, deepen the diagram rather than merely styling it:

- Split broad stages into concrete sub-stages.
- Add mode/entrypoint decisions that the repo actually exposes.
- Add shared data hubs for matrices, objects, VCFs, peaks, protein tables, reports,
  or other handoff artifacts.
- Split method families into sibling nodes or a local region.
- Move side tools and setup tasks out of the main spine.
- Use output/report nodes that match real deliverables.

## Anti-Shallow Checklist

Before writing the spec, reject these failure modes:

- A diagram that could apply to any repository in the same broad domain.
- A main path inferred only from filenames.
- A stage label that repeats a module name without explaining its biological or
  computational responsibility.
- A tool list stuffed into one box instead of a method family region.
- A serial chain of analyses that actually consume the same matrix, object, VCF,
  peak set, protein table, or report bundle.
- An optional side tool connected to the main path only because it shares an input
  format.
- An output box that contains intermediate files rather than deliverables.
- A figure that uses edge density to hide weak interpretation.

## Private Prompt Recipe

When guiding the LLM, answer these privately before drawing:

1. What is the repository's promised scientific job?
2. What exact command, workflow, notebook, or vignette proves the default journey?
3. What object enters, what object is reused, and what deliverables leave?
4. Which files prove each main stage?
5. Which components are optional, setup, benchmark, demo, or library support?
6. Which arrows carry real objects, and which relationships should be shown by
   grouping instead of connectors?
7. What would make this diagram wrong if a user ran the documented command?
