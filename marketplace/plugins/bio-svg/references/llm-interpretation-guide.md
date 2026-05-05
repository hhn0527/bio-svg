# LLM Interpretation Guide

Use this guide when repository understanding matters more than a quick keyword match.
The renderer and auto script are evidence collectors and layout helpers; the model is
responsible for deciding the biological story.

When the user explicitly asks for deeper project understanding, combine this guide
with `deep-project-understanding.md` and require the user journey, execution graph,
and artifact graph to agree before drawing the main spine.

## Core stance

Think in biological artifacts first, tools second, filenames last.

Do not ask "which known template does this repo match?" first. Ask:

- What biological material or measurement enters the workflow?
- What computational object is created and reused?
- What final scientific claim or report does the workflow produce?
- Which command, workflow, notebook, or vignette proves the default user journey?

Keyword matches are triage hints. They are not a diagram.

## Interpretation Loop

Use this loop before finalizing a detailed diagram.

1. Inventory artifacts:
   Identify raw inputs, reference assets, intermediate objects, and final deliverables.
   Examples: FASTQ, BAM, VCF, h5ad, Seurat object, TPM matrix, peak set, mzML, Newick tree.

2. Infer the assay family from artifacts:
   Prefer input/intermediate/output triples over tool names.
   For example, FASTQ -> BAM -> VCF suggests variant calling; FASTQ -> BAM -> peaks suggests chromatin; matrix -> AnnData -> UMAP suggests single-cell.

3. Find the canonical journey:
   Locate the command, workflow file, notebook, vignette, or documented example users are meant to run.
   If there are multiple equal journeys, draw an overview or separate focused branches.

4. Trace only enough code:
   Follow the dispatcher into representative stage implementations.
   Stop when you can name what the stage does biologically and what object it emits.

5. Classify each component:
   Mark it as main path, optional branch, shared downstream region, setup/reference task, side utility, benchmark/demo, or test-only.

6. Build the dataflow:
   Connect nodes by objects or execution dependencies.
   If two stages both consume the same object, fan out from that object; do not invent a serial relationship.

7. Stress-test the story:
   Ask which node would be wrong if the user ran the documented command.
   Remove or demote anything not supported by execution evidence.

## Artifact-First Cues

Use these cues to disambiguate common overlaps:

- `FASTQ + STAR + gene counts/TPM`: bulk RNA-seq.
- `FASTQ + STARsolo/Cell Ranger + matrix.mtx/h5ad`: single-cell preprocessing.
- `FASTQ/BAM + BWA/GATK/VCF`: variant calling.
- `FASTQ/BAM + MACS/narrowPeak/bigWig`: ChIP-seq or ATAC-seq.
- `matrix/h5ad + clusters/UMAP/markers`: single-cell analysis, even without FASTQ.
- `expression matrix + CIBERSORT/ESTIMATE/signatures`: TME or expression-based immune profiling.
- `mzML/raw + PSM/peptides/proteinGroups`: proteomics.
- `FASTA/contigs + QUAST/BUSCO/Prokka`: assembly and annotation.
- `alignment + Newick/orthogroups`: phylogenetics or comparative genomics.

When cues conflict, inspect examples and deliverables before choosing a domain.

## Tool-Name Traps

Several tools appear in many assay families:

- `STAR`: bulk RNA-seq alignment, STARsolo single-cell preprocessing, or fusion detection context.
- `Bowtie2`: chromatin alignment, host depletion, or metagenomics mapping.
- `BWA`: variant calling, chromatin, or assembly polishing support.
- `samtools`: generic alignment processing; never enough to identify a workflow alone.
- `MultiQC`: report aggregation, not the biological pipeline itself.
- `PCA/UMAP/clustering`: generic downstream analysis; use the input object to decide domain.
- `DESeq2/limma`: differential testing in RNA-seq, proteomics, or region-count workflows.
- `cell-cell communication`: optional downstream branch unless a tutorial or command makes it default.

## Main Path vs Side Tool

Put a component on the main spine only when one of these proves it:

- workflow dependency graph invokes it
- CLI dispatcher calls it in the documented command
- tutorial/vignette runs it as part of the end-to-end path
- examples and output folders show it as a normal result of the default run

Demote it when:

- it is only imported but not called
- it has a separate command with separate inputs
- it prepares references or indexes
- it lives under examples, tests, benchmarks, notebooks, or dev utilities
- it shares input types but not execution with the main workflow

## Drawing Guidance For LLMs

The diagram should explain a scientific workflow, not prove that files exist.

- Use repository vocabulary for labels, but translate tool names into biological operations when useful.
- Use shared data objects as hubs: TPM matrix, AnnData object, VCF, peak set, protein matrix.
- Split method families into sibling nodes when methods are alternatives.
- Keep optional branches dashed or sidecar unless they are executed by default.
- Keep setup/reference tasks outside the main path.
- Avoid one box containing a whole paper methods section.

## Relationship And Arrow Discipline

Build a private edge ledger before writing the spec:

```text
from_node:
to_node:
relationship_type: execution | object_handoff | shared_input | merge | optional_mode | report/export
carried_object:
evidence:
style:
```

Prefer `execution` and `object_handoff` for the main spine. Use `shared_input` to justify fan-out from a data hub, not serial arrows between sibling methods. Use `merge` only when outputs are actually integrated, compared, or summarized by a downstream step.

For bioinformatics DAGs, topology matters as much as node labels:

- A preprocessing chain transforms objects step by step.
- A method panel usually consumes one shared object and emits parallel result tables.
- A report/export stage usually consumes many outputs and should sit near the method family it summarizes.
- Optional methods should be grouped and sparsely connected unless a documented mode invokes them.
- Reference/index/database preparation should connect to the stage that consumes the asset, not to every later analysis.

If a relationship is true but visually expensive, use proximity, grouping, a shared hub, or a representative labeled connector. Do not drop a biologically important handoff merely because the page is dense; redesign the layout so the handoff has room.

## Relationship Compression Pass

Before rendering, compress the graph into a few semantic relationship types:

1. Main spine: the minimum ordered chain needed to explain how the primary artifact is produced.
2. Shared-object hub: the reusable matrix/object/table/VCF/peak/protein/tree that downstream methods consume.
3. Method family: sibling methods that consume the same object and should be grouped, not serialized.
4. Merge/report hub: the stage or conceptual bundle that collects method outputs for tables, figures, models, or reports.
5. Sidecar/setup regions: optional, independent, setup, benchmark, or demo logic outside the main spine.

After this pass, arrows should usually be:

- main spine transitions
- producer -> shared-object hub
- shared-object hub -> method family hub
- a few representative method-family connectors only when needed for readability
- method family or merge hub -> deliverables
- sparse dashed connectors for optional modes

Do not create a complete bipartite mesh between shared inputs and every method, or between every method and every output. If the reader can infer membership from a group label and nearby placement, let the group carry that relationship.

## Private Self-Check

Before rendering, answer privately:

- What is the primary input object?
- What is the shared intermediate object?
- What are the final deliverables?
- Which file or command proves the main path?
- Which nodes are optional or side tools?
- Which arrows carry real objects?
- Which stage would I remove if I had to make the figure honest rather than impressive?
