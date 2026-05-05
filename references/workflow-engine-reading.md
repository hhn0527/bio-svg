# Workflow Engine Reading Guide

Use this reference when a repository contains a workflow engine, workflow language,
or package entrypoint. The goal is to identify the real execution graph before drawing.

## Evidence priority

Highest confidence:
- workflow definitions that wire inputs, processes, outputs, and dependencies
- command dispatchers and packaged CLI entrypoints
- tests or examples that run the documented workflow
- config schemas that define required inputs and modes

Medium confidence:
- README usage examples with explicit commands and output paths
- tutorials that match files in the repository
- sample output folders

Low confidence:
- tool names in comments
- orphan scripts
- notebooks without a documented entrypoint
- directories named after methods but not called from the main path

Use solid edges only for high or medium confidence transitions. Use dashed edges or sidecar notes for low-confidence relationships.

## Nextflow and nf-core

Read in this order:

1. `README*`, `docs/`, and usage examples
2. `main.nf`
3. `nextflow.config`
4. `conf/`, `modules.json`, `subworkflows/`, `modules/`
5. `nextflow_schema.json` or parameter schema files
6. tests, `assets/`, example profiles, and expected outputs

Extract:
- pipeline entry workflow and included subworkflows
- input channels and required parameters
- major `process` blocks and emitted channels
- conditional branches controlled by params
- final `publishDir`, report, or output channel targets

nf-core-specific signals:
- `modules.json` maps included modules and helps separate real modules from vendored templates.
- `nextflow_schema.json` clarifies input types, modes, and optional branches.
- `conf/modules.config` often contains tool-specific settings and output publishing.

Interpretation traps:
- `modules/` can contain many reusable modules; only included modules belong to the pipeline.
- `params` may define optional branches; verify the default or documented profile.
- Setup, test, and lint workflows are not biological analysis stages.

## Snakemake

Read in this order:

1. `README*`, `docs/`, usage examples
2. `Snakefile`
3. `workflow/Snakefile`, `rules/*.smk`, and included rule files
4. `config.yaml`, `config/*.yaml`, and schema files
5. `envs/`, `scripts/`, `notebooks/`, `report/`
6. test data and expected output paths

Extract:
- `rule all` targets
- rules that produce final targets
- input/output file patterns
- checkpoints, subworkflows, wrappers, and reports
- config-controlled optional branches

Interpretation traps:
- A script under `scripts/` is not a workflow stage unless a rule calls it.
- Rule names can be terse; label nodes by the biological operation inferred from input/output/tool directives.
- `rule all` is a target aggregator, not a biological process.

## Galaxy workflows

Read in this order:

1. `.ga` workflow files or gxformat2 YAML
2. tool XML wrappers referenced by workflow steps
3. README or Galaxy Training Network style tutorial
4. test data and expected histories

Extract:
- workflow inputs
- ordered tool steps and data collections
- conditional branches, subworkflows, and repeats
- final outputs marked in the workflow

Interpretation traps:
- Tool XML describes a tool wrapper; it is not proof that the tool is used by a workflow.
- Galaxy histories can contain exploratory steps; prefer saved workflow structure.

## WDL

Read in this order:

1. top-level workflow `.wdl`
2. imported task files
3. input JSON examples
4. README, docs, and output descriptions

Extract:
- top-level `workflow` calls
- task command blocks and declared outputs
- scatters, conditionals, and runtime hints
- input JSON defaults

Interpretation traps:
- Imported tasks may be utilities not called by the selected workflow.
- Multiple workflows in one repo may represent separate products; choose the documented one.

## CWL

Read in this order:

1. top-level `Workflow` CWL file
2. `CommandLineTool` files referenced by steps
3. example job YAML/JSON
4. README and expected outputs

Extract:
- workflow inputs and outputs
- step `in` and `out` mappings
- scatter and conditional requirements
- command-line tool base commands and output bindings

Interpretation traps:
- CommandLineTool files can be reusable building blocks; include only referenced tools.
- CWL input/output names may be generic; use docs and formats to infer biological meaning.

## CLI toolkit or package

Read in this order:

1. README usage commands
2. `pyproject.toml`, `setup.py`, `setup.cfg`, `DESCRIPTION`, or package metadata
3. CLI dispatcher files such as `cli.py`, `main.py`, `__main__.py`
4. command implementations called by the dispatcher
5. examples, tests, and output folders

Extract:
- user-facing commands and subcommands
- mode switches and default command path
- input formats and required references
- output files actually written

Interpretation traps:
- Libraries expose many helper functions; draw the documented end-to-end command path.
- A demo notebook may be more representative than the package API if that is what users run.

## R analysis packages and notebooks

Read in this order:

1. README, vignettes, and tutorial notebooks
2. `DESCRIPTION`, `NAMESPACE`, exported functions
3. R scripts or Rmd notebooks that implement the advertised analysis
4. example data and saved outputs

Extract:
- canonical vignette or exported pipeline function
- data object classes such as Seurat, SingleCellExperiment, SummarizedExperiment
- branch points for optional analyses
- final tables, objects, and figures

Interpretation traps:
- Notebooks are often exploratory; draw repeated or documented stages, and label uncertainty.
- Exported helper functions are not necessarily a serial workflow.

## Component classification

Before writing a spec, classify every major component:

- `main_path`: executed in the canonical command or workflow.
- `optional_branch`: reachable from the main path through documented params, modes, or conditionals.
- `shared_downstream`: reused by several entrypoints or branches.
- `side_tool`: documented but independently runnable.
- `setup_or_reference`: index building, database download, or reference preparation.
- `test_or_demo`: fixture, example, or validation-only path.

Only `main_path`, confirmed `optional_branch`, and useful `shared_downstream` components should become normal workflow nodes.
Everything else should become a note, sidecar group, or be omitted.
