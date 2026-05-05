#!/usr/bin/env python3
from __future__ import annotations

import json
from pathlib import Path

from bio_svg_renderer.core import load_spec, parse_args
from bio_svg_renderer.dense import render_dense_flowchart
from bio_svg_renderer.module_map import render_module_map
from bio_svg_renderer.scientific import render_scientific_figure
from bio_svg_renderer.semantic import render_semantic_schematic
from bio_svg_renderer.workflow import render


def main() -> None:
    args = parse_args()
    spec_path = Path(args.spec)
    raw = json.loads(spec_path.read_text(encoding="utf-8-sig"))
    if str(raw.get("diagram_type", "")).lower() == "dense-flowchart":
        svg = render_dense_flowchart(raw, args.theme)
    elif str(raw.get("diagram_type", "")).lower() == "scientific-figure":
        svg = render_scientific_figure(raw, args.theme)
    elif str(raw.get("diagram_type", "")).lower() == "semantic-schematic":
        svg = render_semantic_schematic(raw, args.theme)
    elif str(raw.get("diagram_type", "")).lower() == "module-map":
        svg = render_module_map(raw, args.theme)
    else:
        spec = load_spec(spec_path, args.theme)
        svg = render(spec)
    output_path = Path(args.output).expanduser().resolve()
    output_path.parent.mkdir(parents=True, exist_ok=True)
    output_path.write_text(svg, encoding="utf-8")
    print(f"Wrote SVG to {output_path}")


if __name__ == "__main__":
    main()
