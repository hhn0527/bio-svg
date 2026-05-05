from .core import *

def ordered_unique(items: Sequence[str]) -> List[str]:
    seen = set()
    ordered: List[str] = []
    for item in items:
        cleaned = item.strip()
        if not cleaned or cleaned in seen:
            continue
        seen.add(cleaned)
        ordered.append(cleaned)
    return ordered


def sparse_indices(count: int, max_items: int = 3) -> List[int]:
    if count <= max_items:
        return list(range(count))
    if max_items <= 1:
        return [0]
    if max_items == 2:
        return [0, count - 1]
    selected = {0, count // 2, count - 1}
    cursor = 1
    while len(selected) < max_items and cursor < count - 1:
        selected.add(cursor)
        cursor += 1
    return sorted(selected)


def context_blobs(context: Dict[str, object]) -> Tuple[str, str]:
    path_blob = "\n".join(context["files"]).lower()  # type: ignore[index]
    text_blob = (
        str(context["readme_text"])
        + "\n"
        + str(context["docs_text"])
        + "\n"
        + str(context.get("workflow_text", ""))
        + "\n"
        + str(context.get("source_text", ""))
    ).lower()
    return path_blob, text_blob


def repo_corpus(context: Dict[str, object]) -> str:
    path_blob, text_blob = context_blobs(context)
    return f"{path_blob}\n{text_blob}"


def load_tool_semantics() -> List[Dict[str, object]]:
    global TOOL_SEMANTICS_CACHE
    if TOOL_SEMANTICS_CACHE is not None:
        return TOOL_SEMANTICS_CACHE
    path = Path(__file__).resolve().parent.parent / "references" / TOOL_SEMANTICS_FILENAME
    try:
        payload = json.loads(path.read_text(encoding="utf-8-sig"))
        tools = payload.get("tools", [])
    except Exception:
        tools = []
    TOOL_SEMANTICS_CACHE = [item for item in tools if isinstance(item, dict)]
    return TOOL_SEMANTICS_CACHE


def pattern_in_corpus(pattern: str, corpus: str) -> bool:
    cleaned = pattern.strip().lower()
    if not cleaned:
        return False
    if re.fullmatch(r"[a-z0-9_.-]+", cleaned):
        return re.search(rf"(?<![a-z0-9]){re.escape(cleaned)}(?![a-z0-9])", corpus) is not None
    return cleaned in corpus


def detect_tool_semantics(context: Dict[str, object]) -> List[Dict[str, object]]:
    corpus = repo_corpus(context)
    matched: List[Dict[str, object]] = []
    for tool in load_tool_semantics():
        patterns = tool.get("patterns", [])
        if not isinstance(patterns, list):
            continue
        hits = [str(pattern) for pattern in patterns if pattern_in_corpus(str(pattern), corpus)]
        if not hits:
            continue
        item = dict(tool)
        item["matches"] = hits[:5]
        matched.append(item)
    return matched


def summarize_tools(tools: Sequence[Dict[str, object]], limit: int = 12) -> List[str]:
    labels: List[str] = []
    for tool in tools[:limit]:
        tool_id = str(tool.get("id", "")).strip()
        stage = str(tool.get("stage", "")).strip()
        if tool_id and stage:
            labels.append(f"{tool_id}: {stage}")
        elif tool_id:
            labels.append(tool_id)
    return labels


def stage_sort_key(stage: str) -> Tuple[int, str]:
    lower = stage.lower()
    if "report" in lower or "aggregation" in lower:
        return STAGE_ORDER_PATTERNS.index("report"), lower
    for index, pattern in enumerate(STAGE_ORDER_PATTERNS):
        if pattern in lower:
            return index, lower
    return len(STAGE_ORDER_PATTERNS), lower


def semantic_stage_labels(tools: Sequence[Dict[str, object]]) -> List[str]:
    labels = ordered_unique([str(tool.get("stage", "")).strip() for tool in tools if str(tool.get("stage", "")).strip()])
    return sorted(labels, key=stage_sort_key)


def planning_signal_text(
    context: Dict[str, object],
    matched_tools: Optional[Sequence[Dict[str, object]]] = None,
    workflow_summary: Optional[Sequence[Dict[str, object]]] = None,
) -> str:
    tool_blob = "\n".join(
        " ".join(
            str(tool.get(key, ""))
            for key in ("id", "stage", "operation")
        )
        + " "
        + " ".join(str(item) for item in tool.get("matches", []) if item)
        for tool in matched_tools or []
    )
    summary_blob = "\n".join(
        " ".join(str(item.get(key, "")) for key in ("kind", "name", "stage", "source"))
        + " "
        + " ".join(str(tool) for tool in item.get("tools", []) if tool)
        + " "
        + " ".join(str(command) for command in item.get("commands", []) if command)
        + " "
        + " ".join(str(function) for function in item.get("functions", []) if function)
        for item in workflow_summary or []
        if isinstance(item, dict)
    )
    return f"{repo_corpus(context)}\n{tool_blob}\n{summary_blob}".lower()


def signal_has_any(patterns: Sequence[str], signal: str) -> bool:
    return any(pattern_in_corpus(str(pattern), signal) or str(pattern).lower() in signal for pattern in patterns)


def blueprint_stage_items(bio_domain: str, section: str) -> List[Dict[str, object]]:
    blueprint = DOMAIN_STAGE_BLUEPRINTS.get(bio_domain, {})
    items = blueprint.get(section, [])
    return [item for item in items if isinstance(item, dict)]


def choose_blueprint_main_stages(
    context: Dict[str, object],
    bio_domain: str,
    matched_tools: Sequence[Dict[str, object]],
    workflow_summary: Sequence[Dict[str, object]],
) -> List[str]:
    signal = planning_signal_text(context, matched_tools, workflow_summary)
    labels: List[str] = []
    for item in blueprint_stage_items(bio_domain, "main"):
        patterns = [str(pattern) for pattern in item.get("patterns", [])]
        if signal_has_any(patterns, signal):
            labels.append(str(item.get("label", "")).strip())
    return ordered_unique([label for label in labels if label])


def detect_side_branch_plans(
    context: Dict[str, object],
    bio_domain: str,
    matched_tools: Sequence[Dict[str, object]],
    workflow_summary: Sequence[Dict[str, object]],
) -> List[Dict[str, str]]:
    signal = planning_signal_text(context, matched_tools, workflow_summary)
    side_plans: List[Dict[str, str]] = []
    for item in blueprint_stage_items(bio_domain, "side"):
        patterns = [str(pattern) for pattern in item.get("patterns", [])]
        if signal_has_any(patterns, signal):
            label = str(item.get("label", "")).strip()
            detail = str(item.get("detail", "")).strip()
            if label:
                side_plans.append({"label": label, "detail": detail})
    return side_plans[:4]


def shared_intermediate_label(bio_domain: str, ledger: Dict[str, object]) -> str:
    blueprint = DOMAIN_STAGE_BLUEPRINTS.get(bio_domain, {})
    label = str(blueprint.get("shared_intermediate", "")).strip()
    if label:
        return label
    intermediates = ledger.get("shared_intermediates", [])
    if isinstance(intermediates, list) and intermediates:
        return str(intermediates[0])
    return "shared analysis object"


def is_matrix_stage(label: str) -> bool:
    lower = label.lower()
    return any(term in lower for term in ["matrix", "quantification", "counts", "abundance", "tpm", "normalization"])


def is_downstream_analysis_stage(label: str) -> bool:
    lower = label.lower()
    return any(
        term in lower
        for term in [
            "signature",
            "scoring",
            "deconvolution",
            "interaction",
            "ligand",
            "subtype",
            "differential",
            "annotation / filtering",
            "motif",
            "cell type",
            "markers",
            "domain analysis",
            "tree inference",
            "assembly qc",
        ]
    )


def stage_transition_label(from_label: str, to_label: str) -> str:
    pair = f"{from_label.lower()} -> {to_label.lower()}"
    if "qc" in pair or "trimming" in pair:
        return "clean reads"
    if any(term in pair for term in ["alignment", "pseudoalignment", "quantification", "counting"]):
        return "mapped reads"
    if any(term in pair for term in ["matrix", "abundance", "tpm", "counts"]):
        return "matrix"
    if any(term in pair for term in ["signature", "deconvolution", "scoring"]):
        return "expression matrix"
    if any(term in pair for term in ["ligand", "receptor", "subtype", "cluster"]):
        return "analysis results"
    if any(term in pair for term in ["variant", "annotation", "filtering"]):
        return "calls"
    if any(term in pair for term in ["peak", "motif", "signal"]):
        return "peaks"
    return "data"


def choose_output_source(label: str, default_source: str, stage_ids_by_label: Dict[str, str]) -> str:
    lower = label.lower()
    for stage_label, stage_id in stage_ids_by_label.items():
        stage_lower = stage_label.lower()
        if ("score" in lower or "signature" in lower) and ("signature" in stage_lower or "scoring" in stage_lower):
            return stage_id
        if ("deconvolution" in lower or "cell fraction" in lower) and "deconvolution" in stage_lower:
            return stage_id
        if any(term in lower for term in ["interaction", "ligand", "receptor"]) and any(term in stage_lower for term in ["interaction", "ligand", "receptor"]):
            return stage_id
        if any(term in lower for term in ["cluster", "subtype"]) and any(term in stage_lower for term in ["cluster", "subtype"]):
            return stage_id
        if "variant" in lower and "variant" in stage_lower:
            return stage_id
        if "peak" in lower and "peak" in stage_lower:
            return stage_id
        if ("protein" in lower or "peptide" in lower) and ("protein" in stage_lower or "peptide" in stage_lower):
            return stage_id
    return default_source


def read_repo_rel(context: Dict[str, object], rel: str, limit: int = 100_000) -> str:
    root = context["root"]  # type: ignore[index]
    return read_text(Path(root) / rel, limit=limit)


def bio_domain_signal_scores(context: Dict[str, object]) -> List[Dict[str, object]]:
    path_blob, text_blob = context_blobs(context)
    scores: List[Dict[str, object]] = []
    for rule in BIO_DOMAIN_RULES:
        score = 0
        matches: List[str] = []
        for pattern in rule["patterns"]:  # type: ignore[index]
            if pattern in text_blob:
                score += 1
                matches.append(str(pattern))
            if pattern in path_blob:
                score += 2
                if str(pattern) not in matches:
                    matches.append(str(pattern))
        if score > 0:
            scores.append(
                {
                    "id": str(rule["id"]),
                    "label": str(rule["label"]),
                    "score": score,
                    "threshold": int(rule["threshold"]),
                    "matches": matches[:10],
                }
            )
    return sorted(scores, key=lambda item: int(item["score"]), reverse=True)


def infer_bio_domain_details(context: Dict[str, object]) -> Tuple[str, int, List[str]]:
    best_id = "generic-bioinformatics"
    best_score = 0
    best_matches: List[str] = []
    for item in bio_domain_signal_scores(context):
        score = int(item["score"])
        threshold = int(item["threshold"])
        if score >= threshold and score > best_score:
            best_id = str(item["id"])
            best_score = score
            best_matches = [str(match) for match in item.get("matches", [])]
    return best_id, best_score, best_matches[:10]


def infer_bio_domain(context: Dict[str, object]) -> str:
    best_id, _score, _matches = infer_bio_domain_details(context)
    return best_id


def bio_domain_rule(domain_id: str) -> Optional[Dict[str, object]]:
    for rule in BIO_DOMAIN_RULES:
        if rule["id"] == domain_id:
            return rule
    return None


def infer_repo_style(context: Dict[str, object]) -> str:
    files = [item.lower() for item in context["files"]]  # type: ignore[index]
    corpus = "\n".join(files) + "\n" + repo_corpus(context)
    if any(item.endswith("snakefile") or item.endswith(".smk") for item in files):
        return "snakemake"
    if "main.nf" in files or "nextflow.config" in files or "nextflow" in corpus:
        return "nextflow"
    if any(item.endswith(".wdl") for item in files):
        return "wdl"
    if any(item.endswith(".cwl") for item in files):
        return "cwl"
    if any(item.endswith(".ga") or item.endswith(".ga.json") or item.endswith(".gxwf.yml") or item.endswith(".gxwf.yaml") for item in files):
        return "galaxy"
    if "galaxy" in corpus and ("tool xml" in corpus or "workflow" in corpus):
        return "galaxy"
    if "pyproject.toml" in files or "setup.py" in files or "cli.py" in corpus or "argparse" in corpus:
        return "cli-toolkit"
    if any(item.endswith(".r") or item.endswith(".rmd") for item in files):
        return "r-analysis"
    return "mixed-repo"


def parse_pyproject_scripts(text: str) -> List[str]:
    block_match = re.search(r"(?ms)^\[project\.scripts\]\s*(.+?)(?:^\[|\Z)", text)
    if not block_match:
        return []
    block = block_match.group(1)
    commands = []
    for line in block.splitlines():
        cleaned = line.strip()
        if not cleaned or cleaned.startswith("#") or "=" not in cleaned:
            continue
        commands.append(cleaned.split("=", 1)[0].strip().strip('"').strip("'"))
    return commands[:8]


def detect_entrypoints(context: Dict[str, object], repo_style: str) -> Tuple[str, Optional[str], str]:
    root = context["root"]  # type: ignore[index]
    files = [item.lower() for item in context["files"]]  # type: ignore[index]
    workflow_files = context["workflow_files"]  # type: ignore[index]
    readme_text = str(context["readme_text"])
    pyproject_path = root / "pyproject.toml"
    setup_path = root / "setup.py"

    script_names: List[str] = []
    if pyproject_path.exists():
        script_names.extend(parse_pyproject_scripts(read_text(pyproject_path)))
    if not script_names and setup_path.exists():
        setup_text = read_text(setup_path)
        script_names.extend(re.findall(r"['\"]([A-Za-z0-9_.-]+)\s*=\s*[A-Za-z0-9_.:]+['\"]", setup_text))
        script_names = script_names[:6]

    if repo_style == "snakemake":
        return "Snakemake", "workflow engine", "Snakefile / .smk rules"
    if repo_style == "nextflow":
        return "Nextflow", "workflow engine", "main.nf / nextflow.config"
    if repo_style == "wdl":
        return "WDL workflow", "workflow engine", ".wdl pipelines"
    if repo_style == "cwl":
        return "CWL workflow", "workflow engine", ".cwl pipeline"
    if repo_style == "galaxy":
        return "Galaxy workflow", "workflow engine", ".ga / gxformat2 steps"
    if script_names:
        if len(script_names) == 1:
            return script_names[0], "CLI entrypoint", "packaged command"
        preview = ", ".join(script_names[:3])
        return "CLI entrypoints", preview, "packaged commands"

    candidates = []
    for rel in context["top_files"]:  # type: ignore[index]
        rel_lower = str(rel).lower()
        if rel_lower.endswith(("main.py", "cli.py", "main.r", ".sh")):
            candidates.append(rel)
    if candidates:
        chosen = Path(candidates[0]).name
        return chosen, "entry script", "repo entrypoint"

    if workflow_files:
        return Path(workflow_files[0]).name, "workflow file", "declared pipeline"

    if "usage" in readme_text.lower() or "command" in readme_text.lower():
        return "Documented commands", "README usage", "documented interface"

    return "Repository workflow", "auto-detected", "inferred entry"


def tools_in_text(text: str, tools: Optional[Sequence[Dict[str, object]]] = None) -> List[str]:
    corpus = text.lower()
    matched: List[str] = []
    for tool in tools or load_tool_semantics():
        patterns = tool.get("patterns", [])
        if not isinstance(patterns, list):
            continue
        if any(pattern_in_corpus(str(pattern), corpus) for pattern in patterns):
            tool_id = str(tool.get("id", "")).strip()
            if tool_id:
                matched.append(tool_id)
    return ordered_unique(matched)


def stage_from_tool_ids(tool_ids: Sequence[str], tools: Optional[Sequence[Dict[str, object]]] = None) -> Optional[str]:
    tool_map = {str(tool.get("id", "")).strip(): tool for tool in tools or load_tool_semantics()}
    for tool_id in tool_ids:
        stage = str(tool_map.get(tool_id, {}).get("stage", "")).strip()
        if stage:
            return stage
    return None


def extract_snakemake_directive(block: str, directive: str) -> Optional[str]:
    match = re.search(rf"(?ms)^\s*{re.escape(directive)}\s*:\s*(.+?)(?=^\s*[A-Za-z_][A-Za-z0-9_]*\s*:|\Z)", block)
    if not match:
        return None
    text = " ".join(line.strip() for line in match.group(1).splitlines())
    text = re.sub(r"\s+", " ", text).strip()
    return text[:180] if text else None


def summarize_snakemake(context: Dict[str, object], tools: Sequence[Dict[str, object]]) -> List[Dict[str, object]]:
    summary: List[Dict[str, object]] = []
    workflow_files = [str(item) for item in context["workflow_files"]]  # type: ignore[index]
    for rel in workflow_files:
        if not (rel.lower().endswith(".smk") or Path(rel).name.lower() == "snakefile"):
            continue
        text = read_repo_rel(context, rel, limit=120_000)
        matches = list(re.finditer(r"(?m)^rule\s+([A-Za-z0-9_]+)\s*:", text))
        for index, match in enumerate(matches[:24]):
            start = match.start()
            end = matches[index + 1].start() if index + 1 < len(matches) else len(text)
            block = text[start:end]
            name = match.group(1)
            if name.lower() in {"all", "localrules"}:
                kind = "target"
                stage = "Final target aggregation"
            else:
                kind = "rule"
                ids = tools_in_text(block, tools)
                stage = stage_from_tool_ids(ids, tools) or name.replace("_", " ").strip().title()
            item: Dict[str, object] = {
                "source": rel,
                "kind": kind,
                "name": name,
                "stage": stage,
            }
            ids = tools_in_text(block, tools)
            if ids:
                item["tools"] = ids[:6]
            output = extract_snakemake_directive(block, "output")
            if output:
                item["outputs"] = output
            script = extract_snakemake_directive(block, "script") or extract_snakemake_directive(block, "shell") or extract_snakemake_directive(block, "wrapper")
            if script:
                item["execution_hint"] = script
            summary.append(item)
        if summary:
            break
    return summary[:24]


def summarize_nextflow(context: Dict[str, object], tools: Sequence[Dict[str, object]]) -> List[Dict[str, object]]:
    summary: List[Dict[str, object]] = []
    workflow_files = [str(item) for item in context["workflow_files"]]  # type: ignore[index]
    candidate_files = [rel for rel in workflow_files if rel.lower().endswith(".nf") or Path(rel).name.lower() == "nextflow.config"]
    for rel in candidate_files[:12]:
        text = read_repo_rel(context, rel, limit=140_000)
        for include_match in re.finditer(r"(?m)^\s*include\s*\{\s*([^}]+)\s*\}\s*from\s*['\"]([^'\"]+)['\"]", text):
            names = re.split(r"[;,]", include_match.group(1))
            for raw_name in names:
                name = raw_name.strip()
                if not name:
                    continue
                summary.append(
                    {
                        "source": rel,
                        "kind": "include",
                        "name": name,
                        "stage": name.replace("_", " ").strip().title(),
                        "module": include_match.group(2),
                    }
                )
        process_matches = list(re.finditer(r"(?ms)^\s*process\s+([A-Za-z0-9_.'\"-]+)\s*\{(.+?)(?=^\s*process\s+|\Z)", text))
        for match in process_matches[:24]:
            raw_name = match.group(1).strip("'\"")
            block = match.group(2)
            ids = tools_in_text(block + "\n" + raw_name, tools)
            summary.append(
                {
                    "source": rel,
                    "kind": "process",
                    "name": raw_name,
                    "stage": stage_from_tool_ids(ids, tools) or raw_name.replace("_", " ").strip().title(),
                    **({"tools": ids[:6]} if ids else {}),
                }
            )
    return summary[:30]


def summarize_galaxy(context: Dict[str, object], tools: Sequence[Dict[str, object]]) -> List[Dict[str, object]]:
    summary: List[Dict[str, object]] = []
    workflow_files = [str(item) for item in context["workflow_files"]]  # type: ignore[index]
    for rel in workflow_files:
        lower = rel.lower()
        if not (lower.endswith(".ga") or lower.endswith(".ga.json")):
            continue
        text = read_repo_rel(context, rel, limit=160_000)
        try:
            payload = json.loads(text)
        except Exception:
            continue
        steps = payload.get("steps", {})
        step_items = steps.values() if isinstance(steps, dict) else steps
        if not isinstance(step_items, Iterable):
            continue
        for step in list(step_items)[:30]:
            if not isinstance(step, dict):
                continue
            name = str(step.get("name") or step.get("label") or step.get("tool_id") or "Galaxy step")
            tool_id = str(step.get("tool_id") or "")
            ids = tools_in_text(f"{name}\n{tool_id}", tools)
            summary.append(
                {
                    "source": rel,
                    "kind": "galaxy_step",
                    "name": name,
                    "stage": stage_from_tool_ids(ids, tools) or name.replace("_", " ").strip(),
                    **({"tools": ids[:6]} if ids else {}),
                }
            )
        if summary:
            break
    return summary[:30]


def summarize_wdl_cwl(context: Dict[str, object], repo_style: str, tools: Sequence[Dict[str, object]]) -> List[Dict[str, object]]:
    summary: List[Dict[str, object]] = []
    workflow_files = [str(item) for item in context["workflow_files"]]  # type: ignore[index]
    suffix = ".wdl" if repo_style == "wdl" else ".cwl"
    for rel in [item for item in workflow_files if item.lower().endswith(suffix)][:10]:
        text = read_repo_rel(context, rel, limit=120_000)
        if repo_style == "wdl":
            for kind, name, block in re.findall(r"(?ms)^\s*(workflow|task)\s+([A-Za-z0-9_]+)\s*\{(.+?)(?=^\s*(?:workflow|task)\s+|\Z)", text):
                ids = tools_in_text(block + "\n" + name, tools)
                summary.append(
                    {
                        "source": rel,
                        "kind": kind,
                        "name": name,
                        "stage": stage_from_tool_ids(ids, tools) or name.replace("_", " ").strip().title(),
                        **({"tools": ids[:6]} if ids else {}),
                    }
                )
        else:
            ids = tools_in_text(text, tools)
            if "class: Workflow" in text or "class:Workflow" in text:
                summary.append(
                    {
                        "source": rel,
                        "kind": "cwl_workflow",
                        "name": Path(rel).stem,
                        "stage": "CWL workflow",
                        **({"tools": ids[:8]} if ids else {}),
                    }
                )
            elif ids:
                summary.append(
                    {
                        "source": rel,
                        "kind": "cwl_tool",
                        "name": Path(rel).stem,
                        "stage": stage_from_tool_ids(ids, tools) or "CWL command-line tool",
                        "tools": ids[:8],
                    }
                )
    return summary[:30]


def source_stage_hint(name: str, text: str, tools: Sequence[Dict[str, object]]) -> str:
    lower_name = name.lower()
    lower_signal = f"{lower_name}\n{text[:4000].lower()}"
    name_rules = [
        ("Workflow orchestration", ["main", "runall", "run_all", "workflow", "cli", "pipeline"]),
        ("Read QC / preprocessing", ["fastq", "read_qc", "fastqc", "fastp", "trim", "quality"]),
        ("RNA-seq quantification", ["salmon", "kallisto", "star", "featurecount", "htseq", "quant", "abundance"]),
        ("Matrix preparation", ["tpm", "count_to_tpm", "counts_to_tpm", "normalize", "expression_matrix", "matrix"]),
        ("Signature scoring", ["signature", "sig_score", "geneset", "gene_set", "enrichment", "ssgsea", "gsva", "ips"]),
        ("Immune deconvolution", ["cibersort", "quantiseq", "epic", "deconv"]),
        ("Ligand-receptor scoring", ["ligand", "receptor", "communication"]),
        ("Clustering / subtype analysis", ["cluster", "nmf", "subtype", "consensus"]),
        ("HLA typing", ["hla", "typing", "spechla"]),
        ("Repertoire assembly", ["trust4", "mixcr", "repertoire", "clonotype"]),
    ]
    for label, patterns in name_rules:
        target = lower_name if label == "Workflow orchestration" else lower_signal
        if any(pattern in target for pattern in patterns):
            return label
    ids = tools_in_text(text + "\n" + name, tools)
    stage = stage_from_tool_ids(ids, tools)
    if stage:
        return stage
    heuristics = [
        ("Read QC / preprocessing", ["fastq", "fastp", "fastqc", "trim", "multiqc", "qc"]),
        ("Alignment or pseudoalignment", ["align", "star", "hisat", "bwa", "bowtie", "salmon", "kallisto"]),
        ("Matrix preparation", ["matrix", "counts to tpm", "count to tpm", "merge", "prepare", "abundance", "counts", "tpm"]),
        ("Signature scoring", ["signature", "ssgsea", "gsva", "score", "geneset", "gene set"]),
        ("Immune deconvolution", ["deconvolution", "cibersort", "quantiseq", "epic", "mcpcounter", "estimate"]),
        ("Ligand-receptor scoring", ["ligand", "receptor", "ligand-receptor", "communication"]),
        ("Clustering / subtype analysis", ["cluster", "nmf", "subtype", "consensus"]),
        ("Reporting / figures", ["report", "plot", "figure", "html", "pdf"]),
    ]
    for label, patterns in heuristics:
        if any(pattern in lower_signal for pattern in patterns):
            return label
    return name.replace("_", " ").replace("-", " ").strip().title()


def extract_python_cli_commands(text: str) -> List[str]:
    commands: List[str] = []
    commands.extend(re.findall(r"\.add_parser\(\s*['\"]([A-Za-z0-9_.-]+)['\"]", text))
    commands.extend(re.findall(r"@(?:[A-Za-z0-9_]+\.)?command\(\s*(?:name\s*=\s*)?['\"]([A-Za-z0-9_.-]+)['\"]", text))
    commands.extend(re.findall(r"@(?:[A-Za-z0-9_]+\.)?group\(\s*(?:name\s*=\s*)?['\"]([A-Za-z0-9_.-]+)['\"]", text))
    return ordered_unique(commands)[:18]


def extract_function_names(text: str, suffix: str) -> List[str]:
    if suffix == ".py":
        pattern = r"(?m)^\s*def\s+([A-Za-z_][A-Za-z0-9_]*)\s*\("
    elif suffix in {".r", ".rmd", ".qmd"}:
        pattern = r"(?m)^\s*([A-Za-z.][A-Za-z0-9_.]*)\s*(?:<-|=)\s*function\s*\("
    else:
        return []
    names = [
        name
        for name in re.findall(pattern, text)
        if not name.startswith("_")
        and any(
            term in name.lower()
            for term in STAGE_ORDER_PATTERNS
            + ["run", "profile", "score", "scoring", "matrix", "merge", "deconv", "receptor", "signature"]
        )
    ]
    return ordered_unique(names)[:24]


def summarize_source_modules(context: Dict[str, object], tools: Sequence[Dict[str, object]]) -> List[Dict[str, object]]:
    summary: List[Dict[str, object]] = []
    for rel in [str(item) for item in context.get("source_files", [])][:MAX_KEY_SOURCE_FILES]:
        lower = rel.lower()
        suffix = Path(lower).suffix
        if suffix not in {".py", ".r", ".rmd", ".qmd", ".sh", ".bash", ".json", ".yml", ".yaml", ".toml"}:
            continue
        text = read_repo_rel(context, rel, limit=120_000)
        if not text.strip():
            continue
        ids = tools_in_text(text + "\n" + rel, tools)
        commands = extract_python_cli_commands(text) if suffix == ".py" else []
        functions = extract_function_names(text, suffix)
        lower_text = text.lower()
        has_workflow_signal = bool(
            ids
            or commands
            or functions
            or any(term in lower_text for term in ["pipeline", "workflow", "run all", "subcommand", "argparse", "click.group", "snakemake", "nextflow"])
        )
        if not has_workflow_signal:
            continue
        stage = source_stage_hint(Path(rel).stem, text, tools)
        item: Dict[str, object] = {
            "source": rel,
            "kind": "source_module",
            "name": Path(rel).name,
            "stage": stage,
        }
        if ids:
            item["tools"] = ids[:8]
        if commands:
            item["commands"] = commands[:8]
        if functions:
            item["functions"] = functions[:8]
        summary.append(item)
    return summary[:36]


def summarize_workflow(context: Dict[str, object], repo_style: str, tools: Sequence[Dict[str, object]]) -> List[Dict[str, object]]:
    source_summary = summarize_source_modules(context, tools)
    if repo_style == "snakemake":
        return (summarize_snakemake(context, tools) + source_summary)[:36]
    if repo_style == "nextflow":
        return (summarize_nextflow(context, tools) + source_summary)[:36]
    if repo_style == "galaxy":
        return (summarize_galaxy(context, tools) + source_summary)[:36]
    if repo_style in {"wdl", "cwl"}:
        return (summarize_wdl_cwl(context, repo_style, tools) + source_summary)[:36]
    return source_summary
