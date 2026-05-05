#!/usr/bin/env python3
from __future__ import annotations

import argparse
from concurrent.futures import ThreadPoolExecutor, as_completed
import io
import json
import os
import re
import shutil
import stat
import subprocess
import sys
import tempfile
import time
import urllib.error
import urllib.request
import zipfile
from collections.abc import Iterable
from pathlib import Path
from typing import Dict, List, Optional, Sequence, Tuple
from urllib.parse import quote, urlparse


IGNORE_DIRS = {
    ".git",
    ".github",
    ".idea",
    ".vscode",
    "__pycache__",
    ".pytest_cache",
    ".mypy_cache",
    "node_modules",
    ".next",
    "dist",
    "build",
}


WORKFLOW_FILE_PATTERNS = [
    "Snakefile",
    "*.smk",
    "main.nf",
    "nextflow.config",
    "*.wdl",
    "*.cwl",
    "*.ga",
    "*.ga.json",
    "workflows/*.ga",
    "workflows/*.gxwf.yml",
    "workflows/*.gxwf.yaml",
]


README_CANDIDATES = [
    "README.md",
    "README.rst",
    "README.txt",
    "readme.md",
    "docs/index.md",
    "docs/README.md",
    "docs/usage.md",
    "docs/tutorial.md",
]


DEFAULT_OUTPUT_DIRNAME = "bio-svg-output"
TOOL_SEMANTICS_FILENAME = "bio-tool-semantics.json"
TOOL_SEMANTICS_CACHE: Optional[List[Dict[str, object]]] = None
GITHUB_API_TIMEOUT_SECONDS = 12
GITHUB_RAW_TIMEOUT_SECONDS = 8
GITHUB_ARCHIVE_TIMEOUT_SECONDS = 42
GIT_CLONE_TIMEOUT_SECONDS = 35
MAX_GITHUB_LIGHT_SNAPSHOT_FILES = 56
MAX_GITHUB_DEEP_SNAPSHOT_FILES = 500
MAX_GITHUB_SNAPSHOT_FILE_BYTES = 1_400_000
MAX_GITHUB_ARCHIVE_BYTES = 180_000_000
GITHUB_SNAPSHOT_WORKERS = 12
MAX_KEY_SOURCE_FILES = 96
MAX_KEY_SOURCE_TEXT_BYTES = 680_000
MAX_INSPECTION_SOURCE_TEXT_BYTES = 360_000
MAX_INSPECTION_SECTION_BYTES = 80_000
MIN_DEEP_MAIN_STAGE_COUNT = 8
MIN_DEEP_REPO_SPECIFIC_STAGE_COUNT = 5
MIN_DEEP_WORKFLOW_SUMMARY_ITEMS = 8
TEXT_FILE_SUFFIXES = {
    ".md",
    ".markdown",
    ".rst",
    ".txt",
    ".py",
    ".r",
    ".rmd",
    ".qmd",
    ".nf",
    ".smk",
    ".wdl",
    ".cwl",
    ".ga",
    ".json",
    ".yml",
    ".yaml",
    ".toml",
    ".ini",
    ".cfg",
    ".xml",
    ".sh",
    ".bash",
    ".ipynb",
}
IMPORTANT_CONFIG_FILENAMES = {
    "pyproject.toml",
    "setup.py",
    "setup.cfg",
    "requirements.txt",
    "environment.yml",
    "environment.yaml",
    "nextflow.config",
    "snakefile",
    "wdl",
    "cwl",
    "agents.md",
    "claude.md",
}
ENTRYPOINT_NAME_HINTS = {
    "main.py",
    "cli.py",
    "workflow.py",
    "pipeline.py",
    "runall.py",
    "run.py",
    "analysis.py",
    "app.py",
    "server.py",
}
LOW_VALUE_REPO_PATH_TERMS = (
    "/agent_assets/",
    "/unsupported/",
    "/third_party/",
    "/third-party/",
    "/external/",
    "/vendor/",
    "/vendors/",
    "/eigen/",
    "/testdata/",
    "/tests/data/",
)
STAGE_ORDER_PATTERNS = [
    "qc",
    "trim",
    "alignment",
    "align",
    "count",
    "quantification",
    "variant calling",
    "peak calling",
    "assembly",
    "annotation",
    "normalization",
    "differential",
    "integration",
    "clustering",
    "typing",
    "deconvolution",
    "motif",
    "tree",
    "report",
    "aggregation",
]


BIO_DOMAIN_RULES: List[Dict[str, object]] = [
    {
        "id": "tme-immune-oncology",
        "label": "Tumor microenvironment and immune profiling",
        "patterns": [
            "tme",
            "deconvolution",
            "cibersort",
            "quantiseq",
            "epic",
            "estimate",
            "mcpcounter",
            "ips",
            "signature score",
            "signature scoring",
            "immune score",
            "bayesprism",
        ],
        "inputs": ["FASTQ / reads", "expression / TPM matrix", "reference assets"],
        "stages": [
            "QC / preprocessing",
            "Alignment or pseudoalignment",
            "Matrix preparation",
            "TME / immune profiling",
            "Downstream subtype / interaction analysis",
        ],
        "outputs": ["score matrices", "deconvolution tables", "cluster / interaction reports"],
        "threshold": 3,
    },
    {
        "id": "bulk-rna-seq",
        "label": "Bulk RNA-seq",
        "patterns": [
            "salmon",
            "kallisto",
            "star",
            "hisat2",
            "featurecounts",
            "count2tpm",
            "deseq2",
            "edger",
            "rna-seq",
            "transcript",
            "gene expression",
        ],
        "inputs": ["FASTQ / reads", "reference FASTA / GTF"],
        "stages": [
            "QC / trimming",
            "Alignment or pseudoalignment",
            "Count / TPM quantification",
            "Normalization / differential analysis",
            "Reporting / figures",
        ],
        "outputs": ["count or TPM matrices", "differential tables", "reports / figures"],
        "threshold": 3,
    },
    {
        "id": "single-cell",
        "label": "Single-cell transcriptomics",
        "patterns": [
            "scanpy",
            "seurat",
            "anndata",
            "h5ad",
            "cellranger",
            "scrna",
            "single-cell",
            "umap",
            "leiden",
            "cell type",
            "cellchat",
            "cellphonedb",
            "nichenet",
            "infercnv",
            "copykat",
            "scvelo",
            "monocle",
            "doubletfinder",
        ],
        "inputs": ["matrix / h5ad", "FASTQ / reads", "reference assets"],
        "stages": [
            "Matrix import / QC",
            "Normalization / feature selection",
            "Embedding / clustering",
            "Annotation / integration",
            "Markers / figures",
        ],
        "outputs": ["annotated matrices", "cluster labels", "marker tables / plots"],
        "threshold": 3,
    },
    {
        "id": "spatial-transcriptomics",
        "label": "Spatial transcriptomics",
        "patterns": [
            "spatial",
            "visium",
            "stlearn",
            "squidpy",
            "spot",
            "tissue image",
            "spaceranger",
        ],
        "inputs": ["spatial matrix", "tissue images", "reference assets"],
        "stages": [
            "Spot import / QC",
            "Normalization / image alignment",
            "Spatial annotation / deconvolution",
            "Domain / interaction analysis",
            "Spatial reports / figures",
        ],
        "outputs": ["spatial matrices", "domain annotations", "figures / reports"],
        "threshold": 3,
    },
    {
        "id": "variant-calling",
        "label": "Variant calling and interpretation",
        "patterns": [
            "vcf",
            "variant",
            "mutect",
            "gatk",
            "freebayes",
            "vep",
            "annovar",
            "snv",
            "indel",
            "somatic",
            "cnvkit",
        ],
        "inputs": ["FASTQ / reads", "BAM / CRAM", "reference FASTA / intervals"],
        "stages": [
            "QC / alignment",
            "Post-alignment cleanup",
            "Variant calling",
            "Annotation / filtering",
            "VCF / report export",
        ],
        "outputs": ["VCF / variant tables", "annotations", "reports"],
        "threshold": 3,
    },
    {
        "id": "chromatin",
        "label": "ATAC-seq / ChIP-seq chromatin analysis",
        "patterns": [
            "atac",
            "chip-seq",
            "macs",
            "peak",
            "chromatin",
            "motif",
            "fragment",
            "cutandrun",
        ],
        "inputs": ["FASTQ / reads", "BAM / CRAM", "reference assets"],
        "stages": [
            "QC / alignment",
            "Deduplication / filtering",
            "Peak calling",
            "Quantification / motif analysis",
            "Track / report export",
        ],
        "outputs": ["peak sets", "signal tracks", "motif / summary reports"],
        "threshold": 3,
    },
    {
        "id": "immune-repertoire-hla",
        "label": "Immune repertoire and HLA typing",
        "patterns": [
            "trust4",
            "tcr",
            "bcr",
            "clonotype",
            "hla",
            "spechla",
            "mixcr",
            "vdj",
        ],
        "inputs": ["FASTQ / reads", "BAM / CRAM", "reference assets"],
        "stages": [
            "Read extraction / preparation",
            "Typing or clonotype calling",
            "Aggregation / clonotype metrics",
            "Immune repertoire summaries",
        ],
        "outputs": ["HLA calls", "clonotype tables", "repertoire summaries"],
        "threshold": 3,
    },
    {
        "id": "microbiome-metagenomics",
        "label": "Microbiome and metagenomics",
        "patterns": [
            "kraken",
            "bracken",
            "metaphlan",
            "humann",
            "metagenome",
            "microbiome",
            "taxonomy",
            "assembly",
        ],
        "inputs": ["FASTQ / reads", "reference databases"],
        "stages": [
            "QC / host removal",
            "Taxonomic profiling",
            "Functional profiling / assembly",
            "Abundance summaries / reports",
        ],
        "outputs": ["taxonomy tables", "functional profiles", "reports / figures"],
        "threshold": 3,
    },
    {
        "id": "proteomics",
        "label": "Proteomics and mass spectrometry",
        "patterns": [
            "mzml",
            "mass spectrometry",
            "proteomics",
            "peptide",
            "protein group",
            "maxquant",
            "msfragger",
            "fragpipe",
            "diann",
            "openms",
            "fdr",
        ],
        "inputs": ["raw mass spec / mzML", "FASTA database", "metadata"],
        "stages": [
            "Raw conversion / peak processing",
            "Database or library search",
            "FDR control",
            "Peptide / protein quantification",
            "Differential analysis / reports",
        ],
        "outputs": ["protein matrices", "peptide tables", "QC / differential reports"],
        "threshold": 3,
    },
    {
        "id": "genome-assembly-annotation",
        "label": "Genome assembly and annotation",
        "patterns": [
            "spades",
            "flye",
            "canu",
            "hifiasm",
            "assembly",
            "contig",
            "scaffold",
            "quast",
            "busco",
            "prokka",
            "bakta",
            "medaka",
            "pilon",
        ],
        "inputs": ["short or long reads", "reference databases"],
        "stages": [
            "Read QC / correction",
            "Assembly",
            "Polishing",
            "Assembly QC",
            "Annotation / export",
        ],
        "outputs": ["assembly FASTA", "annotation GFF / GBK", "QC reports"],
        "threshold": 4,
    },
    {
        "id": "phylogenetics-comparative",
        "label": "Phylogenetics and comparative genomics",
        "patterns": [
            "phylogen",
            "newick",
            "tree",
            "mafft",
            "iqtree",
            "iq-tree",
            "raxml",
            "fasttree",
            "orthofinder",
            "ortholog",
            "pangenome",
            "roary",
        ],
        "inputs": ["sequences / genomes", "gene sets", "metadata"],
        "stages": [
            "Sequence or gene set collection",
            "Filtering / ortholog selection",
            "Multiple sequence alignment",
            "Tree inference",
            "Annotation / visualization",
        ],
        "outputs": ["alignment files", "Newick trees", "ortholog tables / figures"],
        "threshold": 3,
    },
]


DOMAIN_STAGE_BLUEPRINTS: Dict[str, Dict[str, object]] = {
    "tme-immune-oncology": {
        "main": [
            {
                "label": "Read QC / preprocessing",
                "patterns": ["fastq", "fastp", "fastqc", "multiqc", "adapter trimming", "read qc", "qc / preprocessing"],
            },
            {
                "label": "RNA-seq quantification",
                "patterns": [
                    "salmon",
                    "kallisto",
                    "star",
                    "featurecounts",
                    "htseq",
                    "transcript quantification",
                    "gene-level counting",
                    "splice-aware alignment",
                ],
            },
            {
                "label": "Expression matrix preparation",
                "patterns": ["tpm", "counts to tpm", "count matrix", "abundance matrix", "expression matrix", "matrix preparation", "normalization"],
            },
            {
                "label": "Signature scoring",
                "patterns": ["signature", "signature scoring", "ssgsea", "gsva", "gene set", "geneset", "estimate", "ips", "tme scoring", "immune abundance scoring"],
            },
            {
                "label": "Immune deconvolution",
                "patterns": ["cibersort", "quantiseq", "epic", "mcpcounter", "xcell", "timer", "immune deconvolution"],
            },
            {
                "label": "Ligand-receptor scoring",
                "patterns": ["ligand", "receptor", "ligand-receptor", "cell-cell communication", "interaction database"],
            },
            {
                "label": "TME subtype clustering",
                "patterns": ["cluster", "nmf", "subtype", "consensus clustering", "subclass"],
            },
        ],
        "side": [
            {
                "label": "TCR/BCR repertoire",
                "detail": "clonotype table",
                "patterns": ["trust4", "mixcr", "vdj", "tcr", "bcr", "repertoire assembly"],
            },
            {
                "label": "HLA typing",
                "detail": "HLA calls",
                "patterns": ["hla", "spechla", "optitype", "arcashla", "hla typing"],
            },
            {
                "label": "Reference deconvolution",
                "detail": "scRNA reference",
                "patterns": ["bayesprism", "bayes prism", "single-cell reference"],
            },
        ],
        "shared_intermediate": "TPM / expression matrix",
    },
    "bulk-rna-seq": {
        "main": [
            {"label": "Read QC / trimming", "patterns": ["fastq", "fastqc", "fastp", "multiqc", "trimmomatic", "adapter trimming"]},
            {"label": "Alignment or pseudoalignment", "patterns": ["star", "hisat2", "salmon", "kallisto", "splice-aware alignment", "transcript quantification"]},
            {"label": "Counts / abundance matrix", "patterns": ["featurecounts", "htseq", "count matrix", "tpm", "abundance", "gene-level counting"]},
            {"label": "Normalization / differential testing", "patterns": ["deseq2", "edger", "limma", "normalization", "differential expression"]},
            {"label": "Reports / figures", "patterns": ["multiqc", "report", "plot", "figure", "html"]},
        ],
        "shared_intermediate": "counts / TPM matrix",
    },
    "single-cell": {
        "main": [
            {"label": "Matrix import / QC", "patterns": ["cellranger", "h5ad", "anndata", "seurat", "scanpy", "quality control"]},
            {"label": "Normalization / feature selection", "patterns": ["normalization", "highly variable", "scale", "scran"]},
            {"label": "Embedding / clustering", "patterns": ["pca", "umap", "tsne", "leiden", "louvain", "clustering"]},
            {"label": "Cell type annotation", "patterns": ["annotation", "cell type", "marker", "single r", "azimuth"]},
            {"label": "Markers / figures", "patterns": ["marker", "differential", "plot", "figure"]},
            {"label": "Cell-cell communication", "patterns": ["cellchat", "cellphonedb", "nichenet", "ligand", "receptor"]},
            {"label": "Trajectory / velocity", "patterns": ["scvelo", "rna velocity", "monocle", "pseudotime", "trajectory"]},
            {"label": "Single-cell CNV inference", "patterns": ["infercnv", "copykat", "cnv", "aneuploid"]},
        ],
        "shared_intermediate": "annotated single-cell object",
    },
    "variant-calling": {
        "main": [
            {"label": "Read QC / alignment", "patterns": ["fastq", "bwa", "bowtie", "alignment", "bam"]},
            {"label": "BAM cleanup", "patterns": ["sort", "markdup", "dedup", "recalibration", "realign"]},
            {"label": "Variant calling", "patterns": ["mutect", "gatk", "freebayes", "bcftools", "variant calling"]},
            {"label": "Annotation / filtering", "patterns": ["vep", "annovar", "snpEff", "filter", "annotation"]},
            {"label": "VCF / report export", "patterns": ["vcf", "report", "table"]},
        ],
        "shared_intermediate": "BAM / VCF",
    },
    "chromatin": {
        "main": [
            {"label": "Read QC / alignment", "patterns": ["fastq", "fastqc", "bwa", "bowtie", "alignment"]},
            {"label": "Filtering / deduplication", "patterns": ["dedup", "filter", "fragment", "tn5"]},
            {"label": "Peak calling", "patterns": ["macs", "peak calling", "narrowpeak", "broadpeak"]},
            {"label": "Signal / motif analysis", "patterns": ["bigwig", "motif", "homer", "deeptools"]},
            {"label": "Tracks / reports", "patterns": ["track", "report", "figure"]},
        ],
        "shared_intermediate": "peaks / signal tracks",
    },
    "spatial-transcriptomics": {
        "main": [
            {"label": "Spatial matrix import", "patterns": ["spaceranger", "visium", "spatial matrix", "spot"]},
            {"label": "Spot QC / normalization", "patterns": ["quality control", "normalization", "filter spots", "squidpy", "scanpy"]},
            {"label": "Image / coordinate registration", "patterns": ["tissue image", "coordinates", "histology", "image alignment"]},
            {"label": "Spatial domain analysis", "patterns": ["domain", "neighborhood", "spatial graph", "hotspot", "stlearn"]},
            {"label": "Spatial interaction reports", "patterns": ["interaction", "cell-cell", "report", "figure"]},
        ],
        "shared_intermediate": "spatial expression object",
    },
    "immune-repertoire-hla": {
        "main": [
            {"label": "Read extraction / preparation", "patterns": ["fastq", "bam", "read extraction", "vdj"]},
            {"label": "Receptor assembly", "patterns": ["trust4", "mixcr", "tcr", "bcr", "clonotype"]},
            {"label": "HLA typing", "patterns": ["hla", "spechla", "optitype", "arcashla"]},
            {"label": "Clonotype / allele summaries", "patterns": ["clonotype table", "hla calls", "repertoire", "summary"]},
        ],
        "shared_intermediate": "immune calls / clonotypes",
    },
    "microbiome-metagenomics": {
        "main": [
            {"label": "Read QC / host removal", "patterns": ["fastp", "fastqc", "host removal", "kneaddata", "bowtie2"]},
            {"label": "Taxonomic profiling", "patterns": ["kraken", "bracken", "metaphlan", "taxonomy"]},
            {"label": "Functional profiling", "patterns": ["humann", "pathway", "functional profile", "assembly"]},
            {"label": "Abundance tables", "patterns": ["abundance", "feature table", "biom", "profile"]},
            {"label": "Diversity / reports", "patterns": ["alpha diversity", "beta diversity", "report", "figure"]},
        ],
        "shared_intermediate": "taxonomy / abundance table",
    },
    "proteomics": {
        "main": [
            {"label": "Raw spectra conversion", "patterns": ["mzml", "raw", "msconvert", "peak processing"]},
            {"label": "Database / library search", "patterns": ["maxquant", "msfragger", "fragpipe", "diann", "spectral library"]},
            {"label": "FDR and peptide filtering", "patterns": ["fdr", "psm", "peptide", "q-value"]},
            {"label": "Protein quantification", "patterns": ["protein group", "proteinGroups", "quantification", "lfq"]},
            {"label": "Differential / reports", "patterns": ["differential", "report", "figure", "volcano"]},
        ],
        "shared_intermediate": "peptide / protein matrix",
    },
    "genome-assembly-annotation": {
        "main": [
            {"label": "Read QC / correction", "patterns": ["fastq", "read correction", "porechop", "filtlong"]},
            {"label": "Genome assembly", "patterns": ["spades", "flye", "canu", "hifiasm", "assembly"]},
            {"label": "Polishing", "patterns": ["pilon", "medaka", "racon", "polish"]},
            {"label": "Assembly QC", "patterns": ["quast", "busco", "completeness"]},
            {"label": "Genome annotation", "patterns": ["prokka", "bakta", "gff", "gbk", "annotation"]},
        ],
        "shared_intermediate": "assembly FASTA",
    },
    "phylogenetics-comparative": {
        "main": [
            {"label": "Sequence / genome collection", "patterns": ["fasta", "genome", "protein", "sequence collection"]},
            {"label": "Ortholog selection", "patterns": ["orthofinder", "ortholog", "pangenome", "roary"]},
            {"label": "Multiple sequence alignment", "patterns": ["mafft", "muscle", "alignment"]},
            {"label": "Tree inference", "patterns": ["iqtree", "iq-tree", "raxml", "fasttree", "newick"]},
            {"label": "Tree annotation / figures", "patterns": ["tree annotation", "visualization", "figure", "report"]},
        ],
        "shared_intermediate": "alignment / tree files",
    },
}


def remove_tree(path: Path, ignore_errors: bool = True) -> None:
    def retry_readonly(func, failed_path, _exc_info):
        try:
            os.chmod(failed_path, stat.S_IWRITE)
            func(failed_path)
        except Exception:
            if not ignore_errors:
                raise

    try:
        if path.exists():
            shutil.rmtree(path, onerror=retry_readonly)
    except FileNotFoundError:
        return
    except Exception:
        if not ignore_errors:
            raise


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(
        description="Inspect a local bioinformatics repository or GitHub URL and generate a workflow SVG automatically."
    )
    parser.add_argument(
        "--source",
        default=".",
        help="Local directory path or GitHub repository URL. Defaults to the current directory.",
    )
    parser.add_argument(
        "--output",
        default=None,
        help="Output SVG path.",
    )
    parser.add_argument(
        "--spec-out",
        default=None,
        help="Optional path to save the generated JSON spec.",
    )
    parser.add_argument(
        "--keep-spec",
        action="store_true",
        help="Keep the generated JSON spec even when --spec-out is not provided.",
    )
    parser.add_argument(
        "--theme",
        default=None,
        choices=["amber-lab", "deep-ocean", "forest-genome"],
        help="Optional render theme override.",
    )
    parser.add_argument(
        "--dense-style-profile",
        default=None,
        choices=["bioinformatics-dag", "scientific-illustration", "colorful-bio-figure", "paper-linework"],
        help="Optional dense-flowchart style profile. Use scientific-illustration/colorful-bio-figure only for explicitly requested rich SVG scientific figures.",
    )
    parser.add_argument(
        "--dense-visual-intensity",
        default=None,
        choices=["minimal", "paper", "vivid"],
        help="Optional scientific-illustration SVG visual intensity. Defaults to paper.",
    )
    parser.add_argument(
        "--dense-scene-boldness",
        default=None,
        choices=["logic", "balanced", "illustrative"],
        help="Optional scientific-illustration scene compression level. Defaults to balanced.",
    )
    parser.add_argument(
        "--dense-scene-family",
        default=None,
        choices=[
            "graphical-abstract-core",
            "storyboard-panels",
            "results-gallery",
            "central-hub-orbit",
            "diagonal-assay-cascade",
            "multi-panel-method-board",
            "results-led-composition",
            "split-experiment-map",
        ],
        help="Optional scientific-illustration scene family override for debugging or explicit user requests.",
    )
    parser.add_argument(
        "--dense-scene-variant",
        default=None,
        choices=[
            "central-object-panels",
            "hero-left-results",
            "orbit-card-board",
            "three-panel-story",
            "diagonal-storyboard",
            "cascade-with-zoom",
            "result-wall",
            "bottom-result-gallery",
            "crescent-gallery",
            "orbit-panels",
            "left-rail-orbit",
            "nested-hub",
            "stepped-cascade",
            "s-curve-panels",
            "top-left-to-bottom-right",
            "board-quadrants",
            "staggered-panels",
            "layered-methods",
            "right-results-wall",
            "bottom-gallery",
            "results-crescent",
            "dual-source-map",
            "two-island-merge",
            "parallel-assays",
        ],
        help="Optional scientific-illustration scene variant override for regression tests or explicit user requests.",
    )
    parser.add_argument(
        "--title",
        default=None,
        help="Optional title override.",
    )
    parser.add_argument(
        "--keep-clone",
        action="store_true",
        help="Keep the temporary clone when the source is a remote GitHub URL.",
    )
    parser.add_argument(
        "--fetch-strategy",
        choices=["deep", "deep-api", "api", "archive", "clone"],
        default="deep",
        help=(
            "Remote GitHub fetch strategy. deep (default) tries a full archive first, "
            "then a deep API snapshot of up to 500 selected text/source files, then a "
            "short clone fallback. deep-api forces the 500-file API snapshot. api uses "
            "only the light API snapshot for speed."
        ),
    )
    parser.add_argument(
        "--max-files",
        type=int,
        default=3500,
        help="Maximum number of repository files to scan.",
    )
    parser.set_defaults(fail_on_shallow=True)
    parser.add_argument(
        "--fail-on-shallow",
        dest="fail_on_shallow",
        action="store_true",
        help="Exit with an error when the automatic draft is too template-like for a non-trivial repository. This is the default.",
    )
    parser.add_argument(
        "--allow-shallow",
        dest="fail_on_shallow",
        action="store_false",
        help="Allow a heuristic automatic draft instead of forcing model-led deep interpretation.",
    )
    return parser.parse_args()


def is_github_url(source: str) -> bool:
    if source.startswith("git@github.com:"):
        return True
    try:
        parsed = urlparse(source)
    except Exception:
        return False
    return parsed.scheme in {"http", "https"} and parsed.netloc.lower().endswith("github.com")


def normalize_github_source(source: str) -> str:
    if source.startswith("git@github.com:"):
        return source
    if not is_github_url(source):
        return source
    parsed = urlparse(source)
    segments = [segment for segment in parsed.path.split("/") if segment]
    if len(segments) < 2:
        return source
    owner = segments[0]
    repo = re.sub(r"\.git$", "", segments[1])
    return f"https://github.com/{owner}/{repo}.git"


def github_source_candidates(source: str) -> List[str]:
    normalized = normalize_github_source(source)
    candidates = [normalized]
    if normalized.endswith(".git"):
        candidates.append(normalized[:-4])
    elif is_github_url(normalized):
        candidates.append(f"{normalized}.git")
    deduped: List[str] = []
    for candidate in candidates:
        if candidate not in deduped:
            deduped.append(candidate)
    return deduped


def parse_github_owner_repo(source: str) -> Tuple[str, str]:
    if source.startswith("git@github.com:"):
        raw_path = source.split(":", 1)[1]
    else:
        raw_path = urlparse(source).path
    segments = [segment for segment in raw_path.split("/") if segment]
    if len(segments) < 2:
        raise ValueError(f"Unable to parse GitHub owner/repo from source: {source}")
    owner = segments[0]
    repo = re.sub(r"\.git$", "", segments[1])
    return owner, repo


def log_progress(message: str) -> None:
    print(f"[bio-svg] {message}", file=sys.stderr, flush=True)


def github_http_get(
    url: str,
    timeout: int = GITHUB_API_TIMEOUT_SECONDS,
    *,
    total_timeout: Optional[int] = None,
    max_bytes: Optional[int] = None,
    accept: str = "application/vnd.github+json",
) -> bytes:
    headers = {
        "User-Agent": "bio-svg/1.1",
        "Accept": accept,
    }
    token = os.environ.get("GITHUB_TOKEN") or os.environ.get("GH_TOKEN")
    if token:
        headers["Authorization"] = f"Bearer {token}"
    request = urllib.request.Request(url, headers=headers)
    with urllib.request.urlopen(request, timeout=timeout) as response:
        if total_timeout is None and max_bytes is None:
            return response.read()
        started = time.monotonic()
        chunks: List[bytes] = []
        total = 0
        while True:
            if total_timeout is not None and time.monotonic() - started > total_timeout:
                raise TimeoutError(f"Timed out downloading {url}")
            chunk = response.read(1024 * 256)
            if not chunk:
                break
            chunks.append(chunk)
            total += len(chunk)
            if max_bytes is not None and total > max_bytes:
                raise RuntimeError(f"Download exceeded size limit for {url}")
        return b"".join(chunks)


def github_default_branch(source: str) -> Optional[str]:
    owner, repo = parse_github_owner_repo(source)
    api_url = f"https://api.github.com/repos/{owner}/{repo}"
    try:
        payload = json.loads(github_http_get(api_url).decode("utf-8", errors="ignore"))
    except Exception:
        return None
    default_branch = payload.get("default_branch")
    return str(default_branch) if default_branch else None


def github_branch_candidates(source: str) -> List[str]:
    branches: List[str] = []
    for branch in [github_default_branch(source), "main", "master"]:
        if branch and branch not in branches:
            branches.append(branch)
    return branches


def github_archive_branch_candidates(source: str) -> List[str]:
    default_branch = github_default_branch(source)
    if default_branch:
        return [default_branch]
    return ["main", "master"]


def github_tree_entries(owner: str, repo: str, branch: str) -> List[Dict[str, object]]:
    tree_url = f"https://api.github.com/repos/{owner}/{repo}/git/trees/{quote(branch, safe='')}?recursive=1"
    payload = json.loads(github_http_get(tree_url, timeout=GITHUB_API_TIMEOUT_SECONDS).decode("utf-8", errors="ignore"))
    tree = payload.get("tree", [])
    return [entry for entry in tree if isinstance(entry, dict)]


def github_raw_url(owner: str, repo: str, branch: str, rel_path: str) -> str:
    quoted_path = quote(rel_path, safe="/")
    quoted_branch = quote(branch, safe="")
    return f"https://raw.githubusercontent.com/{owner}/{repo}/{quoted_branch}/{quoted_path}"


def is_safe_relative_path(rel_path: str) -> bool:
    if rel_path.startswith("/") or "\\" in rel_path:
        return False
    return all(part not in {"", ".", ".."} for part in rel_path.split("/"))


def is_low_value_repo_path(rel_path: str) -> bool:
    normalized = "/" + rel_path.lower().replace("\\", "/").strip("/") + "/"
    return any(term in normalized for term in LOW_VALUE_REPO_PATH_TERMS)


def github_snapshot_path_score(rel_path: str, size: int) -> int:
    if not is_safe_relative_path(rel_path):
        return -1
    if is_low_value_repo_path(rel_path):
        return -1
    parts = rel_path.split("/")
    if any(part in IGNORE_DIRS for part in parts):
        return -1
    lower = rel_path.lower()
    name = Path(lower).name
    suffix = Path(lower).suffix
    if size > MAX_GITHUB_SNAPSHOT_FILE_BYTES:
        return -1
    if suffix and suffix not in TEXT_FILE_SUFFIXES and name not in IMPORTANT_CONFIG_FILENAMES:
        return -1

    score = 0
    if name.startswith("readme") or lower in [item.lower() for item in README_CANDIDATES]:
        score += max(30, 135 - (len(parts) - 1) * 18)
    if any(Path(rel_path).match(pattern) for pattern in WORKFLOW_FILE_PATTERNS):
        score += 115
    if name in IMPORTANT_CONFIG_FILENAMES:
        score += 90
    if name in ENTRYPOINT_NAME_HINTS:
        score += 80
    if lower.startswith(("docs/", "doc/")):
        score += 40
        if any(term in lower for term in ["usage", "tutorial", "workflow", "pipeline", "quickstart", "install", "example"]):
            score += 35
    if lower.startswith(("src/", "scripts/", "workflow/", "workflows/", "pipelines/", "modules/", "bin/", "r/")):
        score += 35
    if any(term in lower for term in ["workflow", "pipeline", "entry", "cli", "command", "main", "runall", "quant", "profile", "deconv", "analysis", "core", "pipeline_map"]):
        score += 35
    if suffix in {".py", ".r", ".nf", ".smk", ".wdl", ".cwl", ".ga"}:
        score += 18
    if suffix in {".json", ".yml", ".yaml", ".toml"}:
        score += 10
    score -= max(0, len(parts) - 3) * 3
    return score if score > 0 else -1


def select_github_snapshot_paths(entries: Sequence[Dict[str, object]], limit: int = MAX_GITHUB_DEEP_SNAPSHOT_FILES) -> List[str]:
    scored: List[Tuple[int, int, str]] = []
    for entry in entries:
        if entry.get("type") != "blob":
            continue
        rel_path = str(entry.get("path", ""))
        try:
            size = int(entry.get("size", 0) or 0)
        except Exception:
            size = 0
        score = github_snapshot_path_score(rel_path, size)
        if score < 0:
            continue
        scored.append((-score, len(rel_path.split("/")), rel_path))
    scored.sort()
    return [rel_path for _score, _depth, rel_path in scored[:limit]]


def fetch_github_snapshot_file(owner: str, repo: str, branch: str, rel_path: str, snapshot_root: Path) -> bool:
    try:
        data = github_http_get(
            github_raw_url(owner, repo, branch, rel_path),
            timeout=GITHUB_RAW_TIMEOUT_SECONDS,
            accept="application/octet-stream",
        )
    except Exception:
        return False
    if not data or len(data) > MAX_GITHUB_SNAPSHOT_FILE_BYTES:
        return False
    dest = snapshot_root / Path(*rel_path.split("/"))
    dest.parent.mkdir(parents=True, exist_ok=True)
    dest.write_bytes(data)
    return True


def download_github_api_snapshot(source: str, target_root: Path, *, deep: bool = True) -> Optional[Path]:
    owner, repo = parse_github_owner_repo(source)
    for branch in github_branch_candidates(source):
        try:
            entries = github_tree_entries(owner, repo, branch)
        except Exception:
            continue
        selected_paths = select_github_snapshot_paths(
            entries,
            limit=MAX_GITHUB_DEEP_SNAPSHOT_FILES if deep else MAX_GITHUB_LIGHT_SNAPSHOT_FILES,
        )
        if not selected_paths:
            continue

        remove_tree(target_root)
        snapshot_root = target_root / f"{repo}-{branch}-api"
        snapshot_root.mkdir(parents=True, exist_ok=True)
        mode = "deep GitHub API snapshot" if deep else "light GitHub API snapshot"
        log_progress(f"Using {mode} ({branch}, {len(selected_paths)} selected files).")

        written = 0
        with ThreadPoolExecutor(max_workers=GITHUB_SNAPSHOT_WORKERS) as pool:
            futures = [
                pool.submit(fetch_github_snapshot_file, owner, repo, branch, rel_path, snapshot_root)
                for rel_path in selected_paths
            ]
            for future in as_completed(futures):
                try:
                    if future.result():
                        written += 1
                except Exception:
                    continue

        if written >= 3 or any((snapshot_root / candidate).exists() for candidate in README_CANDIDATES):
            log_progress(f"Snapshot ready ({written} files fetched).")
            return snapshot_root
        remove_tree(target_root)
    return None


def download_github_archive(source: str, target_root: Path) -> Optional[Path]:
    owner, repo = parse_github_owner_repo(source)
    branches = github_archive_branch_candidates(source)
    tried_urls: List[str] = []
    for branch in branches:
        if not branch:
            continue
        archive_url = f"https://codeload.github.com/{owner}/{repo}/zip/refs/heads/{branch}"
        if archive_url in tried_urls:
            continue
        tried_urls.append(archive_url)
        try:
            log_progress(f"Trying full GitHub archive snapshot ({branch}).")
            archive_bytes = github_http_get(
                archive_url,
                timeout=15,
                total_timeout=GITHUB_ARCHIVE_TIMEOUT_SECONDS,
                max_bytes=MAX_GITHUB_ARCHIVE_BYTES,
                accept="application/zip",
            )
        except Exception:
            continue
        remove_tree(target_root)
        target_root.mkdir(parents=True, exist_ok=True)
        try:
            with zipfile.ZipFile(io.BytesIO(archive_bytes)) as archive:
                archive.extractall(target_root)
        except zipfile.BadZipFile:
            continue
        directories = [path for path in target_root.iterdir() if path.is_dir()]
        if len(directories) == 1:
            return directories[0]
        if directories:
            return directories[0]
    return None


def repo_name_from_source(source: str) -> str:
    if is_github_url(source):
        tail = source.rstrip("/").split("/")[-1]
        return re.sub(r"\.git$", "", tail) or "repository"
    return Path(source).resolve().name or "repository"


def make_work_temp_dir(prefix: str) -> Path:
    workspace_tmp = Path.cwd().resolve() / ".bio-svg-tmp"
    try:
        workspace_tmp.mkdir(parents=True, exist_ok=True)
        for attempt in range(100):
            candidate = workspace_tmp / f"{prefix}{os.getpid()}_{int(time.time() * 1000)}_{attempt}"
            try:
                candidate.mkdir()
                return candidate
            except FileExistsError:
                continue
    except Exception:
        pass
    return Path(tempfile.mkdtemp(prefix=prefix))


def short_clone_fallback(source: str, clone_dir: Path) -> Optional[Path]:
    env = os.environ.copy()
    env["GIT_TERMINAL_PROMPT"] = "0"
    env["GCM_INTERACTIVE"] = "never"
    attempts: List[List[str]] = []
    for index, candidate in enumerate(github_source_candidates(source)):
        if index > 0:
            break
        attempts.append(["git", "-c", "http.version=HTTP/1.1", "clone", "--depth", "1", "--single-branch", candidate, str(clone_dir)])

    for cmd in attempts:
        remove_tree(clone_dir)
        try:
            log_progress("Trying shallow git clone fallback.")
            result = subprocess.run(cmd, capture_output=True, text=True, env=env, timeout=GIT_CLONE_TIMEOUT_SECONDS)
        except subprocess.TimeoutExpired:
            continue
        if result.returncode == 0:
            return clone_dir
    return None


def clone_repo(source: str, fetch_strategy: str = "deep") -> Tuple[Path, Path]:
    clone_dir = make_work_temp_dir("bio_svg_repo_")
    if is_github_url(source):
        if fetch_strategy == "api":
            snapshot_root = download_github_api_snapshot(source, clone_dir, deep=False)
            if snapshot_root is not None:
                return snapshot_root, clone_dir
        elif fetch_strategy == "deep-api":
            snapshot_root = download_github_api_snapshot(source, clone_dir, deep=True)
            if snapshot_root is not None:
                return snapshot_root, clone_dir
        elif fetch_strategy == "archive":
            archive_root = download_github_archive(source, clone_dir)
            if archive_root is not None:
                return archive_root, clone_dir
        elif fetch_strategy == "clone":
            clone_root = short_clone_fallback(source, clone_dir)
            if clone_root is not None:
                return clone_root, clone_dir
        else:
            archive_root = download_github_archive(source, clone_dir)
            if archive_root is not None:
                return archive_root, clone_dir

            snapshot_root = download_github_api_snapshot(source, clone_dir, deep=True)
            if snapshot_root is not None:
                return snapshot_root, clone_dir

            clone_root = short_clone_fallback(source, clone_dir)
            if clone_root is not None:
                return clone_root, clone_dir

    remove_tree(clone_dir)
    raise RuntimeError(f"Unable to fetch {source} with strategy '{fetch_strategy}'.")


def resolve_source(source: str, fetch_strategy: str = "deep") -> Tuple[Path, Optional[Path], str]:
    if is_github_url(source):
        root, cleanup_path = clone_repo(source, fetch_strategy=fetch_strategy)
        return root, cleanup_path, source
    path = Path(source).expanduser().resolve()
    if not path.exists():
        raise FileNotFoundError(f"Source not found: {path}")
    if not path.is_dir():
        raise NotADirectoryError(f"Source must be a directory or GitHub URL: {path}")
    return path, None, str(path)


def iter_repo_files(root: Path, max_files: int) -> List[Path]:
    found: List[Path] = []
    for path in root.rglob("*"):
        if len(found) >= max_files:
            break
        if any(part in IGNORE_DIRS for part in path.parts):
            continue
        if path.is_file():
            found.append(path)
    return found


def read_text(path: Path, limit: int = 120_000) -> str:
    try:
        return path.read_text(encoding="utf-8", errors="ignore")[:limit]
    except Exception:
        return ""


def first_existing(root: Path, candidates: Sequence[str]) -> Optional[Path]:
    for candidate in candidates:
        path = root / candidate
        if path.exists() and path.is_file():
            return path
    return None


def key_source_score(rel_path: str) -> int:
    if is_low_value_repo_path(rel_path):
        return -1
    lower = rel_path.lower().replace("\\", "/")
    name = Path(lower).name
    suffix = Path(lower).suffix
    if suffix not in TEXT_FILE_SUFFIXES and name not in IMPORTANT_CONFIG_FILENAMES:
        return -1

    score = 0
    if any(Path(rel_path).match(pattern) for pattern in WORKFLOW_FILE_PATTERNS):
        score += 130
    if name in IMPORTANT_CONFIG_FILENAMES:
        score += 95
    if name in ENTRYPOINT_NAME_HINTS or name == "__main__.py":
        score += 90
    if lower.startswith(("src/", "r/", "scripts/", "workflow/", "workflows/", "pipelines/", "modules/", "bin/")):
        score += 45
    if any(term in lower for term in ["cli", "main", "workflow", "pipeline", "runall", "profile", "quant", "count", "deconv", "signature", "cluster", "report", "pipeline_map"]):
        score += 45
    if suffix in {".py", ".r", ".rmd", ".qmd", ".nf", ".smk", ".wdl", ".cwl", ".ga"}:
        score += 28
    if suffix in {".json", ".yml", ".yaml", ".toml"}:
        score += 14
    score -= max(0, len(lower.split("/")) - 4) * 4
    return score if score > 0 else -1


def select_key_source_files(rel_paths: Sequence[str], limit: int = MAX_KEY_SOURCE_FILES) -> List[str]:
    scored: List[Tuple[int, int, str]] = []
    for rel in rel_paths:
        score = key_source_score(rel)
        if score < 0:
            continue
        scored.append((-score, len(rel.split("/")), rel))
    scored.sort()
    return [rel for _score, _depth, rel in scored[:limit]]


def gather_repo_context(root: Path, max_files: int) -> Dict[str, object]:
    files = iter_repo_files(root, max_files)
    rel_paths = [str(path.relative_to(root)).replace("\\", "/") for path in files]
    workflow_files = [
        rel for rel in rel_paths
        if any(Path(rel).match(pattern) for pattern in WORKFLOW_FILE_PATTERNS)
    ]
    workflow_text = "\n".join(
        f"\n# {rel}\n{read_text(root / rel, limit=80_000)}"
        for rel in workflow_files[:24]
    )[:180_000]
    readme_path = first_existing(root, README_CANDIDATES)
    readme_text = read_text(readme_path) if readme_path else ""
    docs_blob = "\n".join(
        read_text(root / rel)
        for rel in rel_paths[:160]
        if rel.lower().startswith("docs/") and rel.lower().endswith((".md", ".rst", ".txt"))
    )[:120_000]
    key_source_files = select_key_source_files(rel_paths)
    source_text = "\n".join(
        f"\n# {rel}\n{read_text(root / rel, limit=80_000)}"
        for rel in key_source_files
    )[:MAX_KEY_SOURCE_TEXT_BYTES]
    top_files = [rel for rel in rel_paths if rel.count("/") <= 1][:120]
    return {
        "root": root,
        "files": rel_paths,
        "workflow_files": workflow_files,
        "workflow_text": workflow_text,
        "source_files": key_source_files,
        "source_text": source_text,
        "readme_text": readme_text,
        "docs_text": docs_blob,
        "top_files": top_files,
    }
