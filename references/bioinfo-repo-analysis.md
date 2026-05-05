# Bioinformatics Repo Analysis Guide

Use this guide before building a diagram spec.

For stronger repository interpretation, also load these references when relevant:

- `domain-playbooks.md` when deciding the assay or analysis family.
- `llm-interpretation-guide.md` when the repo is complex, ambiguous, or the first automated result looks too shallow.
- `deep-project-understanding.md` when the user asks for deeper repository understanding, when the previous diagram looked generic, or when code, docs, and outputs need to be reconciled.
- `workflow-engine-reading.md` when a repository contains Nextflow, Snakemake, Galaxy, WDL, CWL, CLI, R, or notebook workflows.
- `evidence-ledger.md` before writing the final spec for any non-trivial repository.
- `bio-tool-semantics.json` when common tool names need stage, input, output, or operation hints.

## 0. Let the model lead the interpretation

Treat this guide as guardrails, not as the source of truth.

- Infer the workflow from repository evidence, not from hardcoded keyword buckets alone.
- Prefer the repo's own nouns, mode names, stage names, report names, and output folders.
- When the docs and code disagree, inspect both and resolve the conflict explicitly.
- When a repo is unusual, draw the unusual parts instead of forcing it into a canned RNA-seq or variant-calling template.
- Use keyword patterns only as hints that guide inspection, never as the final workflow.
- Do not rely on a static encyclopedia of bioinformatics workflows; there are too many valid assay types, branches, and specialized tools for that approach to stay accurate.
- Treat scripts and keyword matchers as evidence collectors. The LLM should still perform artifact-first reasoning: inputs, reference assets, shared intermediates, deliverables, then tools.
- When the automated draft and repository evidence disagree, revise the interpretation rather than defending the draft.

## 1. Classify the repository

Choose the smallest honest category first:

- Workflow engine repo: `Snakefile`, `*.smk`, `main.nf`, `nextflow.config`, `*.wdl`, `*.cwl`
- CLI toolkit: packaged commands, shell wrappers, or Python/R entrypoints that chain several stages
- Library plus workflows: reusable code plus one or more documented end-to-end pipelines
- Method repo: one main algorithm plus preprocessing or evaluation scripts
- Analysis compendium: notebooks, scripts, and example outputs with a loose process but no canonical pipeline

The category changes what to draw:

- Workflow engine repo: emphasize data dependencies, rules, branch points, and outputs
- CLI toolkit: emphasize user entrypoints, mode switches, shared outputs, and resumable stages
- Library plus workflows: draw one overview plus focused workflow diagrams
- Method repo: draw the canonical method pipeline, not every helper script
- Analysis compendium: draw a conservative overview of repeated stages and outputs, and label uncertainty

## 2. Inspect evidence in this order

1. `README*`, docs index, wiki pages, and usage examples
2. workflow definitions
3. packaging and command entrypoints
4. config files and environment files
5. tests, fixtures, example outputs, and sample reports
6. implementation files for the main dispatcher or orchestration functions when the earlier evidence is too shallow

Do not trust only one source if the repo has both docs and executable workflow definitions.
Do not stop at filenames alone when the user asked for a detailed methods-style diagram.

## 2.5 Minimum reading depth for detailed diagrams

For a documentation-quality detailed diagram, read far enough to explain stage behavior, not just stage names.

- Build three private views: the user journey, the execution graph, and the artifact graph.
- Only place a node on the main spine when those views agree that it belongs in the default or dominant workflow.
- Run accuracy checks before drawing: domain ambiguity, tool ambiguity, object consistency, execution consistency, branch consistency, negative evidence, and deliverable consistency.
- Read the main dispatcher, pipeline entrypoint, or workflow definition.
- Follow representative calls one level deeper into the concrete stage implementations.
- Read config schemas or default parameters when they change the pipeline shape.
- Read at least one example, test, or sample output path when it clarifies real artifacts.
- If a stage is a method family, inspect the specific method modules enough to describe their distinct roles.

Do not describe a box as `quantify`, `analyze`, or `process` if the code or docs make the biology or computation more specific.
Do not guess the main workflow from directory names alone when the repository is complex; resolve the actual dominant path from the dispatcher, examples, and concrete stage implementations.

For complex repositories, use two passes:
- Pass 1: identify dominant user journeys, entrypoints, deliverables, branch points, and any shared downstream regions.
- Pass 2: confirm the dominant path in dispatcher or orchestration code, then read representative stage implementations deeply enough to label the boxes with real behavior.

Before writing the spec, build a private evidence ledger for yourself:
- assay or analysis family inferred from evidence
- canonical entrypoint or dispatcher file
- user-facing journey from docs, examples, commands, or notebooks
- execution graph from dispatcher, rules, processes, or stage calls
- artifact graph from inputs, references, shared intermediates, and deliverables
- primary input artifact types
- primary shared intermediate artifact or matrix
- final deliverables actually produced by the main path
- optional branches that are truly executed from the main path
- helper tools that are documented in the repo but not part of the default end-to-end pipeline
- node-level evidence that names the implementation evidence, input artifact, output artifact, and outgoing object carried by each main arrow
- competing domain signals and accuracy checks that could make the diagram too confident
- shallow diagram risks such as generic 3-5 stage summaries, missing shared intermediates, missing implementation evidence, or unclassified side utilities

If you cannot tie a proposed main-path node or edge to that evidence ledger, do not place it on the main spine.
If competing domain signals remain unresolved, prefer a conservative artifact-level overview over a confident but possibly wrong pipeline.
If the repository is non-trivial and the draft is shallow, deepen the interpretation before rendering instead of accepting a styled overview.

## 2.6 Execution hygiene

After the repository target and output path are known, treat the request as permission to finish the run end-to-end.

- Do not stop for extra confirmation before fetch, inspect, spec writing, rendering, visual self-check, or cleanup.
- Use temporary locations for fetched repositories, specs, downloaded archives, extracted snapshots, screenshots, and HTML previews.
- Delete those transient artifacts before finishing unless the user explicitly asked to keep them.
- If a remote fetch fails, try one or two reasonable non-interactive fallbacks before reporting a blocker.

## 2.7 Bioinformatics flow ontology

Before drawing, classify each major component by the biological or computational object it consumes and emits. This keeps the diagram useful across many assay types instead of overfitting to familiar tools.

Common object classes:
- acquisition objects: FASTQ, images, raw spectra, genotype tables, sequence sets
- alignment or mapping objects: BAM/CRAM, quant.sf, fragment files, taxonomic profiles
- feature objects: count matrix, TPM matrix, peak set, variant set, peptide table, methylation table, ortholog table
- analysis objects: AnnData/Seurat object, normalized matrix, score matrix, model state, graph, tree
- deliverables: reports, figures, exported tables, interactive apps, model outputs, database bundles

For each arrow, name the object or execution dependency it carries. If the carried object is the same for several downstream analyses, insert a shared object hub and fan out from it.

Use these topology patterns:
- linear preprocessing only when each stage transforms the previous artifact
- fan-out when methods independently consume the same matrix, VCF, peak set, object, or table
- fan-in when several method outputs are summarized, compared, integrated, or reported together
- sidecar region when a tool is independently runnable or shares inputs but not execution
- setup/reference region when a script builds indexes, downloads databases, or prepares assets

Do not connect two boxes just because both mention the same tool family, file extension, or biological theme. Connect them only when the repository proves an execution call, workflow dependency, or object handoff.

## 3. Recognize common bioinformatics patterns

Treat the examples below as loose priors, not as a complete catalog.
They are only there to help you ask better questions about inputs, shared intermediates, and deliverables.

### RNA-seq

Common stages:
- FASTQ or BAM input
- QC and trimming
- alignment or pseudoalignment
- counts or TPM abundance
- normalization or transformation
- signatures, deconvolution, clustering, or differential analysis
- reports, plots, or matrices

### Single-cell

Common stages:
- matrix import or FASTQ
- cell calling and QC
- normalization and HVG selection
- dimensionality reduction
- clustering and annotation
- trajectory, integration, differential markers
- cell-type outputs and figures

### Variant calling

Common stages:
- FASTQ
- QC
- alignment
- sort and mark duplicates
- recalibration or filtering
- variant calling
- annotation
- report or VCF bundle

### ChIP-seq / ATAC-seq

Common stages:
- FASTQ
- QC
- alignment
- deduplication or filtering
- peak calling
- quantification or motif analysis
- tracks, peaks, summary reports

### Immune repertoire / HLA / TME

Common stages:
- FASTQ or BAM
- extraction or preprocessing
- calling or typing
- aggregation
- summary tables, clonotype metrics, or immune scores

## 4. Decide diagram scope

Default to the most useful detailed diagram, not the shallowest overview.

Use one overview when the repo has several entrypoints and no single workflow clearly dominates.

Use a focused pipeline diagram when:
- one workflow dominates the repo
- a mode switch creates a clearly different path
- the user asks for documentation-ready process detail

Split into multiple SVGs when:
- the repo has separate DNA, RNA, and single-cell branches
- one diagram would exceed 12-15 nodes on the main path
- different audiences need different levels of detail

Do not ask the user to choose the detail level by default.
When a repository has one clearly dominant pipeline, choose the detailed primary workflow automatically.
Do not preserve a fixed six-column layout by habit; let the workflow complexity decide the structure.

## 5. Evidence standards

Use solid edges when a transition is confirmed by:
- workflow definitions
- command orchestration code
- README examples plus output structure
- tests or examples that match the docs

Use dashed edges when a transition is only inferred from:
- directory naming
- comments without execution evidence
- partial docs that imply but do not confirm the branch

Use notes when:
- a branch is optional
- an external tool or container is required
- outputs are reused across multiple later stages

Use multiple nodes instead of one longer note when the information is actually part of the workflow.

When a dispatcher fans out into several documented methods, prefer a dispatcher node plus several method nodes instead of a single large bundle label.
When several entrypoints converge on the same downstream analysis family, prefer a shared downstream region rather than duplicating the same long method list twice.
When a repository contains auxiliary tools, benchmarks, or optional side analyses, separate them from the primary flow unless the dispatcher or documented examples clearly execute them as part of the same run.
If two tools merely consume the same input class but do not call each other, do not draw a direct execution arrow between them.

## 6. What not to do

- Do not mirror every helper module as a box.
- Do not mistake repository adjacency for execution order.
- Do not turn a DAG with dozens of rules into unreadable spaghetti; collapse repeated internals into grouped stages.
- Do not invent biological semantics that the repo does not claim.
- Do not label everything as `analysis` or `processing`; prefer the repo's nouns.
- Do not hide important branching decisions such as reference choice, mode choice, paired-end vs single-end, tumor-only vs tumor-normal, or bulk vs single-cell when the repo makes them explicit.
- Do not default to a simplistic five-box overview when the repository clearly documents a richer workflow.
- Do not attach every documented side tool to the main pipeline just because it appears in the same repository.
