# bio-svg

Generate polished, documentation-quality SVG workflow diagrams for bioinformatics and computational biology repositories.

`bio-svg` is a Claude/Codex skill and local plugin that inspects a repository, infers its real analysis workflow, and renders an editable SVG figure. It is designed for repository documentation, methods figures, project overviews, and review-ready workflow schematics.

## What It Does

- Inspects local directories or GitHub repositories.
- Detects common bioinformatics workflow evidence, including README files, workflow engines, scripts, CLI entrypoints, notebooks, source modules, and output artifacts.
- Builds a repository-specific interpretation instead of relying only on broad assay templates.
- Renders deterministic SVG diagrams from JSON specs.
- Supports several diagram families:
  - normal workflow graphs for execution DAGs
  - dense flowcharts for detailed method logic
  - scientific figures for package/toolkit overviews
  - semantic schematics for publication-style compressed stories
  - module maps for method ecosystems around shared objects
- Provides strict shallow-draft checks for non-trivial repositories.

## Repository Layout

```text
.
├── assets/                  # JSON spec templates
├── bin/                     # Local wrapper commands
├── marketplace/             # Generated Claude plugin marketplace copy
├── references/              # Interpretation and rendering guidance
├── scripts/
│   ├── auto_repo_to_svg.py   # Automatic repository-to-SVG entrypoint
│   ├── render_workflow_svg.py
│   ├── bio_svg_auto/        # Repository inspection and spec generation
│   └── bio_svg_renderer/    # SVG renderers and layout engines
├── skills/bio-svg/SKILL.md  # Plugin skill instructions
├── standalone-skill/        # Standalone skill install copy
└── install-linux.sh         # Linux install/update script
```

## Requirements

- Python 3.9+
- Bash-compatible shell for the wrapper commands and installer
- Claude Code CLI if installing as a Claude plugin or skill

The renderer uses the Python standard library only.

## Installation

From the repository root on Linux or WSL:

```bash
chmod +x install-linux.sh
./install-linux.sh
```

The installer copies the skill to:

```text
~/.claude/skills/bio-svg
```

and installs wrapper commands in:

```text
~/.local/bin/bio-svg-auto
~/.local/bin/bio-svg-render
```

If `~/.local/bin` is not in `PATH`, add:

```bash
export PATH="$HOME/.local/bin:$PATH"
```

If Claude Code is already open, reload plugins after installation:

```text
/reload-plugins
```

## Usage

### Claude/Codex Skill

Use the skill from Claude Code:

```text
/bio-svg /path/to/repository
```

or:

```text
/bio-svg https://github.com/owner/repository
```

By default, the generated SVG is written to:

```text
./bio-svg-output/<repo>-workflow.svg
```

### Automatic CLI

Generate an SVG from a local repository:

```bash
bio-svg-auto --source /path/to/repository --output ./bio-svg-output/workflow.svg
```

Generate from GitHub:

```bash
bio-svg-auto \
  --source https://github.com/owner/repository \
  --output ./bio-svg-output/workflow.svg
```

For an intentional quick draft, allow shallow automatic output:

```bash
bio-svg-auto \
  --source /path/to/repository \
  --output ./bio-svg-output/workflow.svg \
  --allow-shallow
```

For a richer editable SVG scientific illustration:

```bash
bio-svg-auto \
  --source /path/to/repository \
  --output ./bio-svg-output/workflow.svg \
  --dense-style-profile scientific-illustration \
  --dense-visual-intensity paper \
  --dense-scene-boldness balanced
```

### Render a Hand-Written Spec

```bash
bio-svg-render \
  --spec assets/spec-template.json \
  --output ./bio-svg-output/example.svg
```

Equivalent direct Python command:

```bash
python scripts/render_workflow_svg.py \
  --spec assets/spec-template.json \
  --output ./bio-svg-output/example.svg
```

## Shallow Draft Gate

`bio-svg-auto` uses strict shallow-draft checking by default. For complex repositories, a purely heuristic diagram may be rejected with an inspection bundle and draft spec path. In that case, the intended workflow is:

1. Read the inspection bundle.
2. Perform model-led repository interpretation.
3. Write a repository-specific JSON spec.
4. Render the final SVG with `bio-svg-render`.

This prevents diagrams that look plausible but would still fit many unrelated repositories in the same biological domain.

## Development

Render a template:

```bash
python scripts/render_workflow_svg.py \
  --spec assets/dense-flowchart-template.json \
  --output /tmp/bio-svg-dense.svg
```

Run the automatic tool from source:

```bash
python scripts/auto_repo_to_svg.py \
  --source . \
  --output ./bio-svg-output/self-test.svg \
  --allow-shallow
```

Useful reference files:

- `references/workflow-spec.md`
- `references/diagram-style.md`
- `references/deep-project-understanding.md`
- `references/bioinfo-repo-analysis.md`

## Notes

- Keep generated transient outputs such as `bio-svg-output/` out of commits unless they are intentional examples.
- Do not commit `__pycache__/` files.
- The `marketplace/plugins/bio-svg/` tree mirrors the plugin package used by the installer.

## License

Add a license before publishing if this repository will be public or reused by other groups.
