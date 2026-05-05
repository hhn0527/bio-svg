from __future__ import annotations

from typing import Any, Dict, List, Sequence


SCIENTIFIC_LAYOUT_FAMILIES = (
    "comparison-merge",
    "convergent-upstream",
    "hub-core",
    "layered-bands",
    "fold-back",
)

FIGURE_LAYOUT_FAMILIES = set(SCIENTIFIC_LAYOUT_FAMILIES)


def _count(value: object) -> int:
    if isinstance(value, Sequence) and not isinstance(value, (str, bytes, bytearray)):
        return len(value)
    return 0


def scientific_layout_counts(nodes: Dict[str, object]) -> Dict[str, int]:
    return {
        "inputs": _count(nodes.get("inputs")),
        "modes": _count(nodes.get("modes")),
        "side": _count(nodes.get("side")),
        "core": _count(nodes.get("core")),
        "outputs": _count(nodes.get("outputs")),
    }


def _score_family(family: str, counts: Dict[str, int]) -> Dict[str, object]:
    modes = counts["modes"]
    side = counts["side"]
    core = counts["core"]
    outputs = counts["outputs"]
    score = 0.0
    reasons: List[str] = []
    penalties: List[str] = []

    def reward(points: float, message: str) -> None:
        nonlocal score
        score += points
        reasons.append(message)

    def penalize(points: float, message: str) -> None:
        nonlocal score
        score -= points
        penalties.append(message)

    if family == "comparison-merge":
        if modes >= 2:
            reward(8.0, "multiple upstream modes converge cleanly")
        else:
            penalize(4.0, "fewer than two upstream modes")
        if 2 <= core <= 4:
            reward(2.0, "compact downstream core fits a merge layout")
        elif core > 4:
            penalize(2.0, "many core modules can crowd the merge region")
        if outputs >= 2:
            reward(1.0, "outputs can sit as a compact bottom ribbon")
        if side >= 2:
            penalize(1.5, "side branches compete with the mode comparison")
    elif family == "convergent-upstream":
        if modes + side >= 3:
            reward(6.0, "several preparation or side channels converge")
        else:
            penalize(2.0, "few converging upstream channels")
        if modes <= 1:
            reward(2.0, "limited mode count leaves room for side channels")
        elif modes >= 3:
            penalize(1.5, "many modes read better as comparison-merge")
        if side:
            reward(2.0, "side branches have a natural convergent placement")
        if outputs >= 2:
            reward(1.0, "deliverables can remain grouped")
    elif family == "hub-core":
        if core >= 4:
            reward(8.0, "many core modules benefit from a central shared hub")
        else:
            penalize(3.0, "small core does not need a hub layout")
        if modes <= 1:
            reward(3.0, "few modes keep the hub visually central")
        else:
            penalize(2.0, "multiple modes compete with a single hub")
        if outputs >= 3:
            reward(1.5, "several output families can radiate from the hub")
        if outputs >= 5:
            penalize(2.0, "many output families may need a fold-back output area")
    elif family == "layered-bands":
        reward(4.0, "layered fallback preserves a clear top-to-bottom story")
        if outputs >= 3:
            reward(2.0, "several outputs fit a bottom band")
        if core <= 4:
            reward(1.5, "moderate core size stays readable in bands")
        if modes <= 2:
            reward(1.0, "limited branching keeps layers simple")
        if core >= 5:
            penalize(1.5, "dense core may need hub or fold-back treatment")
        if side >= 3:
            penalize(1.0, "many side branches can overload simple bands")
    elif family == "fold-back":
        if core >= 4:
            reward(5.0, "dense downstream core can reuse page width")
        if outputs >= 5:
            reward(5.0, "many outputs benefit from a return/fold-back area")
        if core + outputs >= 9:
            reward(3.0, "large downstream surface needs a compact composition")
        if side:
            reward(1.0, "side branches can be tucked into the return region")
        if core <= 3 and outputs <= 4:
            penalize(3.0, "not enough downstream density to justify fold-back")
        if modes >= 2:
            penalize(1.0, "mode comparison should remain visually prominent")
    else:
        penalize(99.0, "unknown scientific layout family")

    return {
        "family": family,
        "score": round(score, 2),
        "reasons": reasons,
        "penalties": penalties,
    }


def scientific_layout_candidates_from_counts(
    mode_count: int,
    side_count: int,
    core_count: int,
    output_count: int,
    requested_family: str = "",
) -> List[Dict[str, object]]:
    counts = {
        "inputs": 0,
        "modes": max(0, mode_count),
        "side": max(0, side_count),
        "core": max(0, core_count),
        "outputs": max(0, output_count),
    }
    requested = requested_family.strip().lower()
    scored = [_score_family(family, counts) for family in SCIENTIFIC_LAYOUT_FAMILIES]
    order = {family: index for index, family in enumerate(SCIENTIFIC_LAYOUT_FAMILIES)}
    scored.sort(key=lambda item: (-float(item["score"]), order[str(item["family"])]))
    selected = requested if requested in FIGURE_LAYOUT_FAMILIES else str(scored[0]["family"])
    candidates: List[Dict[str, object]] = []
    for rank, item in enumerate(scored, start=1):
        copy = dict(item)
        copy["rank"] = rank
        copy["selected"] = copy["family"] == selected
        candidates.append(copy)
    return candidates


def scientific_layout_candidates(nodes: Dict[str, object], requested_family: str = "") -> List[Dict[str, object]]:
    counts = scientific_layout_counts(nodes)
    return scientific_layout_candidates_from_counts(
        mode_count=counts["modes"],
        side_count=counts["side"],
        core_count=counts["core"],
        output_count=counts["outputs"],
        requested_family=requested_family,
    )


def choose_scientific_layout_family(nodes: Dict[str, object], requested_family: str = "") -> str:
    candidates = scientific_layout_candidates(nodes, requested_family)
    for item in candidates:
        if item.get("selected"):
            return str(item["family"])
    return "layered-bands"


def figure_score(family: str, nodes: Dict[str, object]) -> float:
    counts = scientific_layout_counts(nodes)
    return float(_score_family(family, counts)["score"])
