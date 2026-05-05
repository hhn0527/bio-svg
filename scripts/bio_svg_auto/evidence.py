from .semantics import *

def tool_ids_by_stage(matched_tools: Sequence[Dict[str, object]]) -> Dict[str, List[str]]:
    grouped: Dict[str, List[str]] = {}
    for tool in matched_tools:
        stage = str(tool.get("stage", "")).strip()
        tool_id = str(tool.get("id", "")).strip()
        if not stage or not tool_id:
            continue
        grouped.setdefault(stage, []).append(tool_id)
    return {stage: ordered_unique(ids) for stage, ids in grouped.items()}


def stage_tool_meta(stage_label: str, matched_tools: Sequence[Dict[str, object]]) -> Optional[str]:
    lower = stage_label.lower()
    tool_ids = [str(tool.get("id", "")).strip() for tool in matched_tools if str(tool.get("id", "")).strip()]
    category_rules = [
        (["qc", "preprocessing", "trimming"], ["fastqc", "multiqc", "fastp", "trimmomatic"]),
        (["alignment", "pseudoalignment", "quantification", "rna-seq quant"], ["star", "hisat2", "salmon", "kallisto", "featurecounts", "htseq-count"]),
        (["matrix preparation", "counts", "abundance"], ["salmon", "kallisto", "featurecounts", "htseq-count"]),
        (["signature"], ["gsva", "ips", "estimate", "mcpcounter"]),
        (["deconvolution"], ["cibersort", "quantiseq", "epic", "bayesprism"]),
        (["ligand", "receptor", "communication"], ["ligand-receptor", "cellchat", "cellphonedb", "nichenet"]),
        (["subtype", "cluster"], ["nmf", "consensusclusterplus"]),
        (["hla"], ["spechla", "optitype", "arcasHLA"]),
        (["repertoire", "clonotype", "tcr", "bcr"], ["trust4", "mixcr"]),
        (["cnv"], ["infercnv", "copykat", "cnvkit"]),
        (["trajectory", "velocity"], ["scvelo", "monocle"]),
    ]
    matched_ids: List[str] = []
    for label_terms, allowed_ids in category_rules:
        if any(term in lower for term in label_terms):
            allowed_lower = {item.lower() for item in allowed_ids}
            matched_ids = [tool_id for tool_id in tool_ids if tool_id.lower() in allowed_lower]
            break
    if not matched_ids:
        for tool in matched_tools:
            tool_id = str(tool.get("id", "")).strip()
            stage = str(tool.get("stage", "")).strip().lower()
            if tool_id and stage and stage in lower:
                matched_ids.append(tool_id)
    if not matched_ids:
        return None
    ids = ordered_unique(matched_ids)[:3]
    suffix = " +" if len(ordered_unique(matched_ids)) > 3 else ""
    return ", ".join(ids) + suffix


GENERIC_STAGE_LABELS = {
    "workflow orchestration",
    "core analysis pipeline",
    "core analysis",
    "rule execution",
    "result aggregation",
    "reporting / figures",
    "reports / figures",
    "workflow deliverables",
    "tme / immune profiling",
    "downstream subtype / interaction analysis",
}


def compact_identifier_label(name: str) -> str:
    cleaned = re.sub(r"\.(py|r|rmd|qmd|sh|bash|nf|smk|wdl|cwl)$", "", name.strip(), flags=re.I)
    cleaned = re.sub(r"(?<=[a-z])(?=[A-Z])", " ", cleaned)
    cleaned = cleaned.replace("_", " ").replace("-", " ").replace(".", " ")
    cleaned = re.sub(r"\s+", " ", cleaned).strip()
    if not cleaned:
        return ""
    words = []
    for word in cleaned.split(" "):
        lower = word.lower()
        if lower in {"tme", "qc", "hla", "tcr", "bcr", "rna", "dna", "cnv", "tpm", "ips", "nmf"}:
            words.append(lower.upper())
        elif lower in {"ssgsea", "gsva", "fastq", "bam", "vcf"}:
            words.append(word)
        else:
            words.append(word[0].upper() + word[1:] if word else word)
    return " ".join(words)


def stage_label_is_generic(label: str) -> bool:
    normalized = re.sub(r"\s+", " ", label.strip().lower())
    if not normalized:
        return True
    if normalized in GENERIC_STAGE_LABELS:
        return True
    if normalized.endswith(" analysis") and len(normalized.split()) <= 3:
        return True
    if normalized.endswith(" processing") and len(normalized.split()) <= 3:
        return True
    return False


def identifier_is_stage_like(name: str) -> bool:
    lower = name.lower()
    if lower in {"main", "cli", "app", "server", "setup", "test", "tests", "config"}:
        return False
    return any(
        term in lower
        for term in STAGE_ORDER_PATTERNS
        + [
            "runall",
            "profile",
            "score",
            "scoring",
            "matrix",
            "merge",
            "prepare",
            "convert",
            "typing",
            "deconv",
            "signature",
            "receptor",
            "salmon",
            "star",
            "trust",
            "bayes",
            "hla",
        ]
    )


def repo_specific_stage_labels(
    workflow_summary: Sequence[Dict[str, object]],
    bio_domain: str,
    limit: int = 12,
) -> List[str]:
    labels: List[str] = []
    blueprint_labels = {
        str(item.get("label", "")).strip().lower()
        for item in blueprint_stage_items(bio_domain, "main")
        if str(item.get("label", "")).strip()
    }
    for item in workflow_summary:
        kind = str(item.get("kind", ""))
        stage = str(item.get("stage", "")).strip()
        name = str(item.get("name", "")).strip()
        if stage and not stage_label_is_generic(stage) and stage.lower() not in blueprint_labels:
            labels.append(stage)
        for key in ["rules", "processes", "commands", "functions"]:
            values = item.get(key)
            if not isinstance(values, list):
                continue
            for value in values:
                raw = str(value).strip()
                if not raw or not identifier_is_stage_like(raw):
                    continue
                label = compact_identifier_label(raw)
                if label and not stage_label_is_generic(label):
                    labels.append(label)
        if kind in {"rule", "process", "source_module"} and name and identifier_is_stage_like(Path(name).stem):
            label = compact_identifier_label(Path(name).stem)
            if label and not stage_label_is_generic(label):
                labels.append(label)
    return ordered_unique(labels)[:limit]


def detect_inputs(context: Dict[str, object], bio_domain: str) -> Tuple[str, str]:
    corpus = repo_corpus(context)
    labels: List[str] = []
    rule = bio_domain_rule(bio_domain)
    if rule:
        labels.extend(rule["inputs"])  # type: ignore[arg-type]
    if any(term in corpus for term in ["fastq", "fq.gz", "reads"]):
        labels.append("FASTQ / reads")
    has_fastq_input = any(term in corpus for term in ["fastq", "fq.gz", "reads"])
    has_bam_signal = any(term in corpus for term in ["bam", "cram"])
    explicit_bam_input = any(
        term in corpus
        for term in [
            "input bam",
            "bam input",
            "bam files",
            "bam/cram",
            "--bam",
            "--cram",
            "accepts bam",
            "accept bam",
        ]
    )
    if has_bam_signal and (explicit_bam_input or not has_fastq_input):
        labels.append("BAM / CRAM")
    if any(term in corpus for term in ["tpm", "counts matrix", "expression matrix", "matrix.mtx", "abundance"]):
        labels.append("matrix / abundance")
    if any(term in corpus for term in ["vcf", "variant"]):
        labels.append("VCF / variants")
    if any(term in corpus for term in ["bed", "peak", "fragment"]):
        labels.append("BED / peaks")
    if any(term in corpus for term in ["fasta", "reference", "genome", "gtf", "gff"]) and not any("reference" in label.lower() for label in labels):
        labels.append("reference assets")
    if any(term in corpus for term in ["mzml", "raw mass spec", "proteomics"]):
        labels.append("raw mass spec / mzML")
    if any(term in corpus for term in ["newick", "tree", "alignment file", "ortholog"]):
        labels.append("sequences / alignments")
    if not labels:
        labels.append("project inputs")
    return "\n".join(ordered_unique(labels)[:4]), "accepted sources"


def choose_stage_labels(
    context: Dict[str, object],
    repo_style: str,
    bio_domain: str,
    matched_tools: Optional[Sequence[Dict[str, object]]] = None,
    workflow_summary: Optional[Sequence[Dict[str, object]]] = None,
) -> List[str]:
    path_blob, text_blob = context_blobs(context)

    rules = [
        (
            "QC / preprocessing",
            ["fastqc", "multiqc", "fastp", "trim", "adapter", "qc"],
            ["fastq_qc.py", "multiqc"],
            2,
        ),
        (
            "Alignment / mapping",
            ["star", "hisat", "bwa", "bowtie", "align", "mapping"],
            ["star", "hisat", "bwa", "bowtie", "align", "mapping"],
            2,
        ),
        (
            "Quantification / matrix assembly",
            ["salmon", "kallisto", "featurecounts", "htseq", "counts to tpm", "count to tpm", "abundance", "tpm", "counts matrix"],
            ["salmon", "kallisto", "featurecount", "htseq", "quant", "abundance", "tpm"],
            2,
        ),
        (
            "TME / immune profiling",
            ["tme", "tumor microenvironment", "deconvolution", "cibersort", "quantiseq", "epic", "estimate", "mcpcounter", "ips", "immune score", "signature", "ligand", "receptor"],
            ["cibersort", "quantiseq", "epic", "estimate", "mcpcounter", "signature", "ligand", "receptor"],
            2,
        ),
        (
            "Repertoire / HLA analysis",
            ["trust4", "hla", "spechla", "tcr", "bcr", "clonotype"],
            ["trust4.py", "hla_typing.py", "spechla"],
            2,
        ),
        (
            "Clustering / subtype discovery",
            ["cluster", "nmf", "subtype", "consensus"],
            ["cluster", "nmf", "subtype", "consensus"],
            2,
        ),
        (
            "Single-cell annotation",
            ["scanpy", "seurat", "single-cell", "h5ad", "cell type"],
            [],
            3,
        ),
        (
            "Variant / genomic interpretation",
            ["variant", "vcf", "mutect", "freebayes", "annovar", "vep", "snv"],
            [],
            3,
        ),
        (
            "Peak / chromatin analysis",
            ["macs", "peak", "motif", "atac", "chip-seq", "chromatin"],
            [],
            3,
        ),
        (
            "Proteomics / mass-spec quantification",
            ["mzml", "proteomics", "peptide", "protein group", "maxquant", "msfragger", "diann", "openms"],
            [],
            3,
        ),
        (
            "Assembly / annotation",
            ["spades", "flye", "canu", "hifiasm", "contig", "scaffold", "quast", "busco", "prokka", "bakta"],
            [],
            3,
        ),
        (
            "Phylogeny / comparative genomics",
            ["mafft", "iqtree", "iq-tree", "raxml", "fasttree", "orthofinder", "ortholog", "newick", "pangenome"],
            [],
            3,
        ),
        (
            "Reporting / figures",
            ["report", "summary", "dashboard", "html", "plot", "figure"],
            ["report"],
            2,
        ),
    ]

    matched_tool_list = list(matched_tools or [])
    workflow_summary_list = list(workflow_summary or [])
    blueprint_stages = choose_blueprint_main_stages(context, bio_domain, matched_tool_list, workflow_summary_list)
    repo_specific_stages = repo_specific_stage_labels(workflow_summary_list, bio_domain, limit=14)

    scored: List[Tuple[str, int]] = []
    for label, text_patterns, file_patterns, threshold in rules:
        score = 0
        for pattern in text_patterns:
            if pattern in text_blob:
                score += 1
            if pattern in path_blob:
                score += 2
        for pattern in file_patterns:
            if pattern.lower() in path_blob:
                score += 3
        if score >= threshold:
            scored.append((label, score))

    ordered: List[str] = []
    ordered.extend(repo_specific_stages)
    semantic_count = 0
    if matched_tool_list and not repo_specific_stages:
        semantic_stages = semantic_stage_labels(matched_tool_list)
        semantic_count = len(semantic_stages)
        ordered.extend(semantic_stages)
    domain_rule = bio_domain_rule(bio_domain)
    if domain_rule and semantic_count < 3 and not repo_specific_stages:
        ordered.extend(domain_rule["stages"])  # type: ignore[arg-type]
    if semantic_count < 3 and not repo_specific_stages:
        ordered.extend(label for label, _score in scored)
    if not repo_specific_stages:
        ordered.extend(label for label in blueprint_stages if label not in ordered)
    ordered = ordered_unique(ordered)
    if repo_style in {"snakemake", "nextflow", "wdl", "cwl", "galaxy"} and not ordered:
        ordered = ["Workflow orchestration", "Rule execution", "Result aggregation"]
    elif repo_style == "cli-toolkit" and not ordered:
        ordered = ["CLI orchestration", "Core analysis", "Result export"]
    elif not ordered:
        ordered = ["Core analysis pipeline"]

    if "Alignment / mapping" in ordered and "Quantification / matrix assembly" in ordered:
        align_index = ordered.index("Alignment / mapping")
        quant_index = ordered.index("Quantification / matrix assembly")
        if quant_index < align_index:
            ordered[align_index], ordered[quant_index] = ordered[quant_index], ordered[align_index]

    return ordered[:12]


def detect_outputs(context: Dict[str, object], bio_domain: str) -> Tuple[str, str]:
    corpus = repo_corpus(context)
    labels: List[str] = []
    rule = bio_domain_rule(bio_domain)
    if bio_domain == "tme-immune-oncology":
        if any(term in corpus for term in ["signature", "ssgsea", "gsva", "ips", "estimate", "mcpcounter"]):
            labels.append("score matrices")
        if any(term in corpus for term in ["deconvolution", "cibersort", "quantiseq", "epic", "bayesprism"]):
            labels.append("deconvolution tables")
        if any(term in corpus for term in ["ligand", "receptor", "ligand-receptor", "interaction", "cell-cell communication"]):
            labels.append("interaction reports")
        if any(term in corpus for term in ["nmf", "subtype", "cluster", "consensus clustering"]):
            labels.append("cluster / subtype reports")
    elif rule:
        labels.extend(rule["outputs"])  # type: ignore[arg-type]
    if any(term in corpus for term in ["csv", "tsv", "table", "matrix", "h5ad", "loom"]):
        labels.append("tables / matrices")
    if any(term in corpus for term in ["report", "html", "plot", "figure", "pdf"]):
        labels.append("reports / figures")
    if any(term in corpus for term in ["vcf", "peak", "bed", "bam", "clonotype", "trust4", "hla"]):
        labels.append("domain outputs")
    if any(term in corpus for term in ["mzml", "peptide", "protein group", "psm"]):
        labels.append("peptide / protein tables")
    if any(term in corpus for term in ["assembly", "contig", "scaffold", "gff", "gbk"]):
        labels.append("assembly / annotation files")
    if any(term in corpus for term in ["newick", "tree", "ortholog", "alignment"]):
        labels.append("trees / alignments")
    if not labels:
        labels.append("workflow deliverables")
    return "\n".join(ordered_unique(labels)[:4]), "exported results"


def detect_repo_evidence_label(context: Dict[str, object], repo_style: str) -> Tuple[str, str]:
    workflow_files = context["workflow_files"]  # type: ignore[index]
    readme_exists = bool(context["readme_text"])
    if repo_style in {"snakemake", "nextflow", "wdl", "cwl", "galaxy"} and workflow_files:
        primary = Path(workflow_files[0]).name
        return f"{primary}\nREADME / docs", "workflow truth"
    if readme_exists and workflow_files:
        primary = Path(workflow_files[0]).name
        return f"README / docs\n{primary}", "repo evidence"
    if readme_exists:
        return "README / docs", "repo evidence"
    return "Repository files", "repo evidence"


def detect_evidence_files(context: Dict[str, object], repo_style: str) -> List[str]:
    rel_paths = [str(item) for item in context["files"]]  # type: ignore[index]
    workflow_files = [str(item) for item in context["workflow_files"]]  # type: ignore[index]
    source_files = [str(item) for item in context.get("source_files", [])]
    evidence: List[str] = []
    readme_candidates = {item.lower() for item in README_CANDIDATES}
    for rel in rel_paths:
        lower = rel.lower()
        name = Path(lower).name
        depth = len(rel.replace("\\", "/").split("/"))
        if is_low_value_repo_path(rel):
            continue
        if lower in readme_candidates or (name.startswith("readme") and depth <= 3):
            evidence.append(rel)

    evidence.extend(workflow_files[:8])
    evidence.extend(source_files[:10])

    style_patterns = {
        "nextflow": ["nextflow.config", "nextflow_schema.json", "modules.json", "conf/", "subworkflows/", "modules/"],
        "snakemake": ["config.yaml", "config.yml", "workflow/", "rules/", "envs/"],
        "galaxy": [".ga", ".ga.json", ".gxwf.yml", ".gxwf.yaml", "tools/", "workflows/"],
        "wdl": [".wdl", "inputs.json", "input.json"],
        "cwl": [".cwl", "job.yml", "job.yaml", "job.json"],
        "cli-toolkit": ["pyproject.toml", "setup.py", "setup.cfg", "cli.py", "__main__.py"],
        "r-analysis": ["description", "namespace", ".rmd", "vignettes/"],
    }
    patterns = style_patterns.get(repo_style, ["docs/", "examples/", "tests/"])
    for rel in rel_paths:
        lower = rel.lower()
        if any(pattern in lower for pattern in patterns):
            evidence.append(rel)

    return ordered_unique(evidence)[:14]


def detect_reference_inputs(context: Dict[str, object]) -> List[str]:
    corpus = repo_corpus(context)
    references: List[str] = []
    if any(term in corpus for term in ["reference genome", "genome fasta", ".fa", ".fasta", "gtf", "gff"]):
        references.append("reference genome / annotation")
    if any(term in corpus for term in ["index", "indices", "star index", "bwa index", "salmon index"]):
        references.append("prebuilt indexes")
    if any(term in corpus for term in ["database", "db", "kraken", "metaphlan", "vep cache", "annovar"]):
        references.append("external databases")
    if any(term in corpus for term in ["signature", "marker genes", "gene set", "gmt"]):
        references.append("signatures / gene sets")
    if any(term in corpus for term in ["fasta database", "protein database", "spectral library"]):
        references.append("protein database / spectral library")
    return ordered_unique(references)[:5]


def detect_shared_intermediates(context: Dict[str, object], bio_domain: str) -> List[str]:
    corpus = repo_corpus(context)
    intermediates: List[str] = []
    if bio_domain == "tme-immune-oncology":
        intermediates.extend(["TPM / expression matrix", "signature score matrix", "immune cell fraction table"])
    elif bio_domain == "bulk-rna-seq":
        intermediates.extend(["aligned BAM or quant files", "count / abundance matrix"])
    elif bio_domain == "single-cell":
        intermediates.extend(["AnnData / Seurat object", "normalized matrix", "cluster labels"])
    elif bio_domain == "spatial-transcriptomics":
        intermediates.extend(["spatial expression object", "spot coordinates / tissue image"])
    elif bio_domain == "variant-calling":
        intermediates.extend(["sorted BAM / CRAM", "raw VCF / gVCF"])
    elif bio_domain == "chromatin":
        intermediates.extend(["filtered BAM / fragments", "peak set", "signal track"])
    elif bio_domain == "microbiome-metagenomics":
        intermediates.extend(["taxonomy table", "abundance profile"])
    elif bio_domain == "proteomics":
        intermediates.extend(["PSM table", "peptide / protein quantification table"])
    elif bio_domain == "genome-assembly-annotation":
        intermediates.extend(["draft assembly FASTA", "polished assembly FASTA"])
    elif bio_domain == "phylogenetics-comparative":
        intermediates.extend(["alignment file", "ortholog table", "tree file"])

    if any(term in corpus for term in ["bam", "cram"]):
        intermediates.append("BAM / CRAM")
    if any(term in corpus for term in ["count matrix", "counts matrix", "tpm", "abundance"]):
        intermediates.append("expression / abundance matrix")
    if any(term in corpus for term in ["h5ad", "seurat", "anndata"]):
        intermediates.append("single-cell analysis object")
    if any(term in corpus for term in ["vcf", "gvcf"]):
        intermediates.append("variant call set")
    if any(term in corpus for term in ["peak", "bigwig", "fragment"]):
        intermediates.append("peaks / tracks")
    if any(term in corpus for term in ["mzml", "psm", "peptide"]):
        intermediates.append("mass-spec quantification tables")
    if any(term in corpus for term in ["newick", "tree", "ortholog"]):
        intermediates.append("trees / alignments")
    return ordered_unique(intermediates)[:6]


def detect_optional_branches(context: Dict[str, object], repo_style: str) -> List[str]:
    corpus = repo_corpus(context)
    branches: List[str] = []
    if repo_style in {"nextflow", "snakemake", "wdl", "cwl", "galaxy"} and any(term in corpus for term in ["optional", "params.", "if ", "when:", "branch", "mode"]):
        branches.append("config- or mode-controlled branches")
    if any(term in corpus for term in ["--method", "method:", "methods:", "choose method", "deconvolution"]):
        branches.append("alternative method family")
    if any(term in corpus for term in ["skip", "only", "resume", "profile"]):
        branches.append("selective execution modes")
    return ordered_unique(branches)[:4]


def detect_user_journeys(context: Dict[str, object], repo_style: str) -> List[str]:
    text = f"{context.get('readme_text', '')}\n{context.get('docs_text', '')}"
    journeys: List[str] = []
    command_patterns = [
        r"\bnextflow\s+run\b.+",
        r"\bsnakemake\b.+",
        r"\bcromwell\s+run\b.+",
        r"\bwdl-runner\b.+",
        r"\bpython(?:3)?\s+\S+\.(?:py|ipynb)\b.*",
        r"\bRscript\s+\S+\.[Rr]\b.*",
        r"\b[a-zA-Z0-9_.-]+\s+(?:run|runall|profile|analyze|analyse|workflow|pipeline|process|call|build)\b.*",
    ]
    for raw_line in text.splitlines():
        line = raw_line.strip().strip("`").strip()
        if not line or len(line) > 180:
            continue
        for pattern in command_patterns:
            match = re.search(pattern, line)
            if match:
                cleaned = re.sub(r"\s+", " ", match.group(0)).strip()
                journeys.append(cleaned)
                break
        if len(journeys) >= 8:
            break
    if not journeys:
        if repo_style in {"snakemake", "nextflow", "wdl", "cwl", "galaxy"}:
            journeys.append(f"{repo_style} workflow launch")
        elif context.get("workflow_files"):
            journeys.append("workflow definition in repository")
        elif context.get("source_files"):
            journeys.append("package or script entrypoints")
    return ordered_unique(journeys)[:6]


def detect_execution_graph(context: Dict[str, object], workflow_summary: Sequence[Dict[str, object]]) -> List[str]:
    graph: List[str] = []
    for item in workflow_summary[:16]:
        source = str(item.get("source", "")).strip()
        stage = str(item.get("stage", "")).strip()
        name = str(item.get("name", "")).strip()
        calls: List[str] = []
        for key in ["rules", "processes", "commands", "functions", "tools"]:
            values = item.get(key)
            if isinstance(values, list):
                calls.extend(str(value) for value in values[:4] if str(value).strip())
        label_bits = [bit for bit in [stage, name or source] if bit]
        if calls:
            label_bits.append("uses " + ", ".join(ordered_unique(calls)[:4]))
        if label_bits:
            graph.append(" - ".join(label_bits))
    if not graph:
        workflow_files = [str(item) for item in context.get("workflow_files", [])]
        source_files = [str(item) for item in context.get("source_files", [])]
        graph.extend(workflow_files[:4] or source_files[:4])
    return ordered_unique(graph)[:12]


def detect_project_vocabulary(
    context: Dict[str, object],
    stages: Sequence[str],
    workflow_summary: Sequence[Dict[str, object]],
    matched_tools: Sequence[Dict[str, object]],
) -> List[str]:
    vocabulary: List[str] = []
    vocabulary.extend(stages)
    for item in workflow_summary[:20]:
        for key in ["name", "stage"]:
            value = str(item.get(key, "")).strip()
            if value:
                vocabulary.append(value)
        for key in ["rules", "processes", "commands", "functions", "tools"]:
            values = item.get(key)
            if isinstance(values, list):
                vocabulary.extend(str(value) for value in values[:5] if str(value).strip())
    vocabulary.extend(str(tool.get("id", "")).strip() for tool in matched_tools[:20] if str(tool.get("id", "")).strip())
    for rel in [str(item) for item in context.get("files", [])]:
        lower = rel.lower()
        if any(term in lower for term in ["output", "results", "report", "workflow", "pipeline", "vignette", "tutorial"]):
            vocabulary.append(Path(rel).stem.replace("_", " ").replace("-", " "))
    cleaned = []
    for item in vocabulary:
        label = re.sub(r"\s+", " ", item).strip()
        if 2 <= len(label) <= 70 and not label.lower().startswith("stage-node"):
            cleaned.append(label)
    return ordered_unique(cleaned)[:28]


def detect_same_domain_differentiators(
    context: Dict[str, object],
    workflow_summary: Sequence[Dict[str, object]],
    repo_specific_stages: Sequence[str],
    final_deliverables: Sequence[str],
) -> List[str]:
    differentiators: List[str] = []
    differentiators.extend(repo_specific_stages[:10])
    for item in workflow_summary[:24]:
        source = str(item.get("source", "")).strip()
        name = str(item.get("name", "")).strip()
        if source and not is_low_value_repo_path(source):
            differentiators.append(source)
        if name and identifier_is_stage_like(name):
            differentiators.append(compact_identifier_label(name))
        for key in ["commands", "rules", "processes", "functions"]:
            values = item.get(key)
            if isinstance(values, list):
                differentiators.extend(compact_identifier_label(str(value)) for value in values[:6] if identifier_is_stage_like(str(value)))
    differentiators.extend(final_deliverables[:6])
    for rel in [str(item) for item in context.get("files", [])]:
        lower = rel.lower()
        if any(term in lower for term in ["vignette", "tutorial", "example", "docs/", "report", "results", "outputs"]):
            differentiators.append(rel)
    return ordered_unique([item for item in differentiators if item])[:24]


def detect_negative_evidence(context: Dict[str, object]) -> List[str]:
    negative: List[str] = []
    for rel in [str(item) for item in context.get("files", [])]:
        lower = rel.lower()
        if any(term in lower for term in ["/test", "tests/", "testdata", "fixture", "benchmark", "benchmarks/", "demo", "example_data"]):
            negative.append(rel)
        elif Path(lower).name in {"setup.py", "conftest.py"}:
            negative.append(rel)
        if len(negative) >= 10:
            break
    return ordered_unique(negative)[:8]


def infer_stage_output_artifact(stage_label: str, shared_intermediates: Sequence[str], final_deliverables: Sequence[str]) -> str:
    lower = stage_label.lower()
    if any(term in lower for term in ["qc", "trim", "preprocess"]):
        return "cleaned reads / QC report"
    if any(term in lower for term in ["align", "mapping"]):
        return "aligned BAM / mapped reads"
    if any(term in lower for term in ["quant", "count", "matrix", "abundance", "tpm"]):
        return "count / abundance matrix"
    if any(term in lower for term in ["variant", "vcf"]):
        return "variant call set"
    if any(term in lower for term in ["peak", "chromatin", "motif"]):
        return "peak set / signal tracks"
    if any(term in lower for term in ["single-cell", "cluster", "annotation", "trajectory"]):
        return "annotated cell object / labels"
    if any(term in lower for term in ["signature", "score"]):
        return "signature score table"
    if any(term in lower for term in ["deconvolution", "immune"]):
        return "cell fraction / immune score table"
    if any(term in lower for term in ["report", "figure"]):
        return final_deliverables[0] if final_deliverables else "report / figures"
    if shared_intermediates:
        return str(shared_intermediates[0])
    if final_deliverables:
        return str(final_deliverables[0])
    return "stage artifact"


def stage_evidence_source(stage_label: str, workflow_summary: Sequence[Dict[str, object]], evidence_files: Sequence[str]) -> str:
    label_terms = {
        term
        for term in re.split(r"[^a-z0-9]+", stage_label.lower())
        if len(term) >= 4 and term not in {"analysis", "workflow", "processing"}
    }
    best_source = ""
    best_score = 0
    for item in workflow_summary:
        signal = " ".join(
            [
                str(item.get("source", "")),
                str(item.get("stage", "")),
                str(item.get("name", "")),
                " ".join(str(value) for key in ["rules", "processes", "commands", "functions", "tools"] for value in (item.get(key) if isinstance(item.get(key), list) else [])),
            ]
        ).lower()
        score = sum(1 for term in label_terms if term in signal)
        if score > best_score:
            best_score = score
            best_source = str(item.get("source", "") or item.get("name", ""))
    if best_source:
        return best_source
    return "repository evidence"


def build_stage_evidence_table(
    stages: Sequence[str],
    workflow_summary: Sequence[Dict[str, object]],
    evidence_files: Sequence[str],
    primary_inputs: Sequence[str],
    shared_intermediates: Sequence[str],
    final_deliverables: Sequence[str],
) -> List[Dict[str, str]]:
    rows: List[Dict[str, str]] = []
    current_input = str(primary_inputs[0]) if primary_inputs else "project inputs"
    for index, stage in enumerate(stages):
        output_artifact = infer_stage_output_artifact(stage, shared_intermediates, final_deliverables)
        next_stage = stages[index + 1] if index + 1 < len(stages) else ""
        evidence = stage_evidence_source(stage, workflow_summary, evidence_files)
        rows.append(
            {
                "node": stage,
                "role": "main path",
                "entry_or_call_evidence": evidence,
                "implementation_evidence": evidence,
                "evidence": evidence,
                "input_artifact": current_input,
                "output_artifact": output_artifact,
                "edge_to_next_carries": stage_transition_label(stage, next_stage) if next_stage else "deliverable",
            }
        )
        current_input = output_artifact
    return rows


def depth_stop_status(
    user_journeys: Sequence[str],
    execution_graph: Sequence[str],
    artifact_graph: Sequence[str],
    stage_evidence_table: Sequence[Dict[str, str]],
) -> str:
    if user_journeys and execution_graph and artifact_graph and stage_evidence_table:
        missing = [
            row.get("node", "stage")
            for row in stage_evidence_table
            if not row.get("input_artifact")
            or not row.get("output_artifact")
            or row.get("evidence") in {"repository evidence", ""}
        ]
        if not missing:
            return "passed: user journey, execution graph, artifact graph, and node evidence available"
    return "partial: verify missing journey, execution, artifact, or node-level evidence before publication"


def build_accuracy_checks(
    context: Dict[str, object],
    bio_domain: str,
    domain_signal_rank: Sequence[Dict[str, object]],
    user_journeys: Sequence[str],
    execution_graph: Sequence[str],
    artifact_graph: Sequence[str],
    stage_evidence_table: Sequence[Dict[str, str]],
    optional_branches: Sequence[str],
    negative_evidence: Sequence[str],
) -> List[str]:
    checks: List[str] = []
    if not user_journeys:
        checks.append("missing user-facing journey evidence; prefer conservative overview")
    if not execution_graph:
        checks.append("missing execution graph evidence; avoid claiming a strict main path")
    if not artifact_graph:
        checks.append("missing artifact graph; name inputs/intermediates/outputs before drawing arrows")

    top_scores = [item for item in domain_signal_rank if int(item.get("score", 0)) >= int(item.get("threshold", 1))]
    if len(top_scores) >= 2:
        first = int(top_scores[0].get("score", 0))
        second = int(top_scores[1].get("score", 0))
        if second >= max(2, int(first * 0.65)):
            checks.append(
                "competing domain signals: "
                + ", ".join(str(item.get("label", item.get("id", ""))) for item in top_scores[:3])
            )

    generic_rows = [
        row.get("node", "")
        for row in stage_evidence_table
        if row.get("evidence") in {"repository evidence", ""}
    ]
    if generic_rows:
        checks.append("some main nodes use generic evidence fallback: " + ", ".join(generic_rows[:4]))

    corpus = repo_corpus(context)
    if "star" in corpus and any(term in corpus for term in ["starsolo", "cell ranger", "matrix.mtx", "10x"]):
        checks.append("STAR-like signals may indicate single-cell preprocessing; verify bulk versus single-cell artifact flow")
    if any(term in corpus for term in ["cellchat", "cellphonedb", "nichenet", "communication"]) and bio_domain not in {"single-cell", "spatial-transcriptomics", "tme-immune-oncology"}:
        checks.append("cell communication tools are usually downstream branches; verify they are not mistaken for the main pipeline")
    if any(term in corpus for term in ["benchmark", "simulation", "synthetic"]) and negative_evidence:
        checks.append("benchmark or simulation evidence present; keep evaluation code out of the biological main path")
    if optional_branches and len(optional_branches) >= 2:
        checks.append("multiple optional branch signals; prefer explicit side regions or mode decision nodes")

    if not checks:
        checks.append("passed: domain, execution, artifact, optional-branch, and negative-evidence checks have no obvious conflicts")
    return checks[:8]


def model_led_depth_required_reasons(
    context: Dict[str, object],
    repo_style: str,
    stages: Sequence[str],
    workflow_summary: Sequence[Dict[str, object]],
) -> List[str]:
    source_files = [str(item) for item in context.get("source_files", [])]
    workflow_files = [str(item) for item in context.get("workflow_files", [])]
    docs_present = bool(context.get("readme_text")) or bool(context.get("docs_text"))
    reasons: List[str] = []
    if repo_style in {"snakemake", "nextflow", "wdl", "cwl", "galaxy"}:
        reasons.append(f"{repo_style} workflow engine evidence")
    if repo_style in {"cli-toolkit", "r-analysis"}:
        reasons.append(f"{repo_style} repository style")
    if len(source_files) >= 8:
        reasons.append(f"{len(source_files)} key source/config files selected for inspection")
    if workflow_files:
        reasons.append(f"{len(workflow_files)} workflow definition file(s)")
    if len(workflow_summary) >= 4:
        reasons.append(f"{len(workflow_summary)} workflow/source summary items")
    if docs_present and len(stages) >= 3:
        reasons.append("documentation plus multiple inferred stages")
    return ordered_unique(reasons)[:6]


def detect_shallow_diagram_risk(
    context: Dict[str, object],
    repo_style: str,
    stages: Sequence[str],
    workflow_summary: Sequence[Dict[str, object]],
    shared_intermediates: Sequence[str],
    final_deliverables: Sequence[str],
    optional_branches: Sequence[str],
    negative_evidence: Sequence[str],
    stage_evidence_table: Sequence[Dict[str, str]],
) -> List[str]:
    risks: List[str] = []
    source_files = [str(item) for item in context.get("source_files", [])]
    workflow_files = [str(item) for item in context.get("workflow_files", [])]
    nontrivial = bool(model_led_depth_required_reasons(context, repo_style, stages, workflow_summary))
    if not nontrivial:
        return risks

    if len(stages) <= 4:
        risks.append("main path has four or fewer inferred stages for a non-trivial repository")
    elif len(stages) < MIN_DEEP_MAIN_STAGE_COUNT and (
        len(source_files) >= 12 or len(workflow_summary) >= MIN_DEEP_WORKFLOW_SUMMARY_ITEMS or workflow_files
    ):
        risks.append(
            f"main path has fewer than {MIN_DEEP_MAIN_STAGE_COUNT} evidence-backed stages despite non-trivial repository structure"
        )
    repo_specific = repo_specific_stage_labels(workflow_summary, infer_bio_domain(context), limit=8)
    if not repo_specific:
        risks.append("no repository-specific stage labels were extracted from rules, commands, functions, or source modules")
    elif len(repo_specific) < MIN_DEEP_REPO_SPECIFIC_STAGE_COUNT and (len(source_files) >= 8 or workflow_files):
        risks.append(
            f"fewer than {MIN_DEEP_REPO_SPECIFIC_STAGE_COUNT} repository-specific stages were extracted for a non-trivial repository"
        )
    if len(workflow_summary) >= MIN_DEEP_WORKFLOW_SUMMARY_ITEMS and len(stages) < min(MIN_DEEP_MAIN_STAGE_COUNT, len(workflow_summary)):
        risks.append("workflow/source summary was collapsed into too few diagram stages")
    generic_terms = {"analysis", "processing", "workflow", "pipeline", "reporting / figures", "project inputs"}
    generic_stage_count = 0
    for stage in stages:
        normalized = re.sub(r"\s+", " ", stage.strip().lower())
        if normalized in generic_terms or normalized.endswith(" analysis") or normalized.endswith(" processing"):
            generic_stage_count += 1
    if generic_stage_count >= max(2, len(stages) // 2):
        risks.append("stage labels are too generic; split them into repo-specific biological operations")
    blueprint_labels = {
        str(item.get("label", "")).strip().lower()
        for item in blueprint_stage_items(infer_bio_domain(context), "main")
        if str(item.get("label", "")).strip()
    }
    if stages and blueprint_labels:
        blueprint_count = sum(1 for stage in stages if stage.strip().lower() in blueprint_labels)
        if blueprint_count >= max(3, int(len(stages) * 0.7)):
            risks.append("stage list is dominated by domain blueprint labels rather than repository-specific evidence")
    if not workflow_summary:
        risks.append("no workflow/source summary supports the draft stages")
    generic_rows = [row.get("node", "") for row in stage_evidence_table if row.get("evidence") in {"repository evidence", ""}]
    if generic_rows:
        risks.append("main nodes lack implementation-level evidence: " + ", ".join(generic_rows[:4]))
    if stage_evidence_table:
        evidence_backed_rows = [
            row for row in stage_evidence_table
            if row.get("input_artifact")
            and row.get("output_artifact")
            and row.get("evidence") not in {"repository evidence", ""}
        ]
        if len(evidence_backed_rows) < min(len(stage_evidence_table), MIN_DEEP_MAIN_STAGE_COUNT):
            risks.append("not enough main nodes pass the depth gate with input, output, and implementation evidence")
    if not shared_intermediates and len(stages) >= 4:
        risks.append("no named shared intermediate or handoff object was identified")
    if not final_deliverables:
        risks.append("no final deliverables were identified")
    if len(source_files) >= 12 and not optional_branches and not negative_evidence:
        risks.append("many source files but no optional, setup, side, demo, or benchmark classification")
    return risks[:8]


def confidence_from_evidence(context: Dict[str, object], repo_style: str, domain_score: int) -> str:
    workflow_files = context["workflow_files"]  # type: ignore[index]
    readme_exists = bool(context["readme_text"])
    if repo_style in {"snakemake", "nextflow", "wdl", "cwl", "galaxy"} and workflow_files:
        return "high"
    if readme_exists and domain_score > 0:
        return "medium"
    if workflow_files or readme_exists:
        return "medium"
    return "low"


def build_evidence_ledger(
    context: Dict[str, object],
    repo_style: str,
    bio_domain: str,
    domain_score: int,
    domain_matches: Sequence[str],
    entry_label: str,
    input_label: str,
    output_label: str,
    stages: Sequence[str],
    matched_tools: Sequence[Dict[str, object]],
    workflow_summary: Sequence[Dict[str, object]],
) -> Dict[str, object]:
    rule = bio_domain_rule(bio_domain)
    evidence_files = detect_evidence_files(context, repo_style)
    primary_inputs = [item.strip() for item in input_label.splitlines() if item.strip()]
    reference_inputs = detect_reference_inputs(context)
    shared_intermediates = detect_shared_intermediates(context, bio_domain)
    final_deliverables = [item.strip() for item in output_label.splitlines() if item.strip()]
    user_journeys = detect_user_journeys(context, repo_style)
    execution_graph = detect_execution_graph(context, workflow_summary)
    artifact_graph = ordered_unique(primary_inputs + reference_inputs + shared_intermediates + final_deliverables)[:16]
    project_vocabulary = detect_project_vocabulary(context, stages, workflow_summary, matched_tools)
    repo_specific_stages = repo_specific_stage_labels(workflow_summary, bio_domain, limit=14)
    same_domain_differentiators = detect_same_domain_differentiators(
        context,
        workflow_summary,
        repo_specific_stages,
        final_deliverables,
    )
    optional_branches = detect_optional_branches(context, repo_style)
    negative_evidence = detect_negative_evidence(context)
    domain_signal_rank = bio_domain_signal_scores(context)[:8]
    stage_evidence_table = build_stage_evidence_table(
        stages,
        workflow_summary,
        evidence_files,
        primary_inputs,
        shared_intermediates,
        final_deliverables,
    )
    shallow_diagram_risk = detect_shallow_diagram_risk(
        context,
        repo_style,
        stages,
        workflow_summary,
        shared_intermediates,
        final_deliverables,
        optional_branches,
        negative_evidence,
        stage_evidence_table,
    )
    model_led_reasons = model_led_depth_required_reasons(context, repo_style, stages, workflow_summary)
    return {
        "repo_style": repo_style,
        "assay_or_analysis_family": rule["label"] if rule else "Generic bioinformatics",
        "confidence": confidence_from_evidence(context, repo_style, domain_score),
        "canonical_entrypoint": entry_label,
        "evidence_files": evidence_files,
        "user_journeys": user_journeys,
        "execution_graph": execution_graph,
        "artifact_graph": artifact_graph,
        "primary_inputs": primary_inputs,
        "reference_inputs": reference_inputs,
        "shared_intermediates": shared_intermediates,
        "final_deliverables": final_deliverables,
        "project_vocabulary": project_vocabulary,
        "same_domain_differentiators": same_domain_differentiators,
        "detected_tools": summarize_tools(matched_tools, limit=18),
        "tool_stage_hints": semantic_stage_labels(matched_tools)[:18],
        "workflow_summary": list(workflow_summary)[:30],
        "confirmed_main_path": list(stages),
        "stage_evidence_table": stage_evidence_table,
        "shallow_diagram_risk": shallow_diagram_risk,
        "model_led_depth_required": model_led_reasons,
        "optional_branches": optional_branches,
        "shared_downstream_regions": [],
        "side_tools_or_helpers": [],
        "setup_or_reference_tasks": [],
        "test_or_demo_only": [],
        "negative_evidence": negative_evidence,
        "domain_signal_rank": domain_signal_rank,
        "accuracy_checks": build_accuracy_checks(
            context,
            bio_domain,
            domain_signal_rank,
            user_journeys,
            execution_graph,
            artifact_graph,
            stage_evidence_table,
            optional_branches,
            negative_evidence,
        ),
        "depth_stop_status": depth_stop_status(user_journeys, execution_graph, artifact_graph, stage_evidence_table),
        "domain_signal_matches": list(domain_matches),
    }


def infer_output_name(output_path: Path, repo_name: str) -> Path:
    if output_path.suffix.lower() == ".svg":
        return output_path
    return output_path / f"{repo_name}-workflow.svg"


def default_output_root() -> Path:
    return Path.cwd().resolve() / DEFAULT_OUTPUT_DIRNAME


def output_paths(args: argparse.Namespace, source_desc: str) -> Tuple[Path, Path]:
    repo_name = repo_name_from_source(source_desc)
    output_target = Path(args.output).expanduser().resolve() if args.output else default_output_root()
    return output_target, infer_output_name(output_target, repo_name)


def inspection_bundle_dir(output_path: Path) -> Path:
    return output_path.parent / ".bio-svg-inspection"


def truncate_section(text: object, limit: int) -> str:
    value = str(text or "")
    if len(value) <= limit:
        return value
    return value[:limit] + f"\n\n[truncated: kept first {limit} characters]\n"


def write_depth_gate_artifacts(
    args: argparse.Namespace,
    source_desc: str,
    root: Path,
    repo_style: str,
    context: Dict[str, object],
    spec: Dict[str, object],
    reasons: Sequence[str],
) -> Tuple[Path, Path]:
    repo_name = repo_name_from_source(source_desc)
    _output_target, output_path = output_paths(args, source_desc)
    bundle_dir = inspection_bundle_dir(output_path)
    bundle_dir.mkdir(parents=True, exist_ok=True)

    draft_spec_path = bundle_dir / f"{repo_name}-auto-draft.json"
    inspection_path = bundle_dir / f"{repo_name}-inspection-bundle.md"
    draft_spec_path.write_text(json.dumps(spec, indent=2, ensure_ascii=False), encoding="utf-8")

    interpretation = spec.get("_interpretation", {})
    ledger_text = json.dumps(interpretation, indent=2, ensure_ascii=False) if isinstance(interpretation, dict) else "{}"
    workflow_summary = interpretation.get("workflow_summary", []) if isinstance(interpretation, dict) else []
    source_files = [str(item) for item in context.get("source_files", [])]
    evidence_files = interpretation.get("evidence_files", []) if isinstance(interpretation, dict) else []
    files = [str(item) for item in context.get("files", [])]
    top_files = [str(item) for item in context.get("top_files", [])]

    bundle = "\n".join(
        [
            "# bio-svg Deep Inspection Bundle",
            "",
            "Read this single bundle first when the automatic depth gate blocks final rendering.",
            "Do not clone the repository or read many individual source files unless this bundle is insufficient.",
            "Use the auto draft spec as a layout/evidence draft only; rewrite it when repository evidence requires it.",
            "",
            "## Depth Gate Reasons",
            "",
            "\n".join(f"- {item}" for item in reasons) or "- depth gate requested model-led interpretation",
            "",
            "## Paths",
            "",
            f"- Source: `{source_desc}`",
            f"- Temporary snapshot used by auto tool: `{root}` (may be removed after the command)",
            f"- Draft spec: `{draft_spec_path}`",
            f"- Intended SVG: `{output_path}`",
            "",
            "## Repository Summary",
            "",
            f"- Workflow style: `{repo_style}`",
            f"- File count scanned: `{len(files)}`",
            f"- Key source/config files selected: `{len(source_files)}`",
            "",
            "## Evidence Files",
            "",
            "\n".join(f"- `{item}`" for item in evidence_files) or "- none",
            "",
            "## Top-Level Files",
            "",
            "\n".join(f"- `{item}`" for item in top_files[:120]) or "- none",
            "",
            "## Workflow / Source Summary",
            "",
            "```json",
            truncate_section(json.dumps(workflow_summary, indent=2, ensure_ascii=False), MAX_INSPECTION_SECTION_BYTES),
            "```",
            "",
            "## Evidence Ledger",
            "",
            "```json",
            truncate_section(ledger_text, MAX_INSPECTION_SECTION_BYTES),
            "```",
            "",
            "## README Excerpt",
            "",
            "```text",
            truncate_section(context.get("readme_text", ""), MAX_INSPECTION_SECTION_BYTES),
            "```",
            "",
            "## Docs Excerpt",
            "",
            "```text",
            truncate_section(context.get("docs_text", ""), MAX_INSPECTION_SECTION_BYTES),
            "```",
            "",
            "## Workflow File Excerpts",
            "",
            "```text",
            truncate_section(context.get("workflow_text", ""), MAX_INSPECTION_SECTION_BYTES),
            "```",
            "",
            "## Key Source Excerpts",
            "",
            "```text",
            truncate_section(context.get("source_text", ""), MAX_INSPECTION_SOURCE_TEXT_BYTES),
            "```",
            "",
            "## Model-Led Spec Checklist",
            "",
            "- Build the final diagram from user journey, execution graph, and artifact graph.",
            "- Preserve object handoffs: input artifact -> shared intermediate -> method outputs -> deliverables.",
            "- Use shared hubs for matrices, objects, VCFs, peaks, protein tables, trees, reports, or method bundles.",
            "- Compress dense relationship meshes into main spine -> shared object -> method-family hub -> merge/report hub -> deliverables.",
            "- Do not draw every shared-object-to-method or every-method-to-output arrow when a group label and hub communicate the relationship.",
            "- Keep optional, setup, benchmark, demo, and side utilities out of the main spine unless execution evidence proves otherwise.",
            "- Before rendering, ensure every meaningful solid arrow carries an object or execution dependency.",
            "",
        ]
    )
    inspection_path.write_text(bundle, encoding="utf-8")
    return inspection_path, draft_spec_path
