"""Local designer matching — no API, pure scoring over the mock roster."""
from __future__ import annotations

from typing import List, Tuple

# Which designer skill tag addresses each kind of QC flag.
FLAG_TO_SKILL = {
    "resolution": "print prep",
    "color_mode": "print prep",
    "contrast": "accessibility",
    "legibility": "typography",
    "bleed": "packaging design",
}


def score_designer(flag_types: List[str], designer_skills: List[str]) -> float:
    """Score = fraction of flag types this designer has a matching skill tag for."""
    if not flag_types:
        return 0.0

    skills_set = {s.strip().lower() for s in designer_skills}
    matched = sum(1 for flag_type in flag_types if FLAG_TO_SKILL.get(flag_type) in skills_set)
    return matched / len(flag_types)


def rank_designers(
    flag_types: List[str], designers: List[Tuple[int, List[str]]]
) -> List[Tuple[int, float]]:
    """designers: [(designer_id, skills), ...]. Returns [(designer_id, score), ...] sorted desc."""
    scored = [(designer_id, score_designer(flag_types, skills)) for designer_id, skills in designers]
    return sorted(scored, key=lambda pair: pair[1], reverse=True)


def explain_match(flag_types: List[str], designer_skills: List[str]) -> str:
    needs = {"resolution": "print resolution", "color_mode": "print color preparation", "contrast": "accessible contrast", "legibility": "legible typography", "bleed": "safe print margins"}
    skills = {skill.strip().lower() for skill in designer_skills}
    addressed = list(dict.fromkeys(needs[flag] for flag in flag_types if FLAG_TO_SKILL.get(flag) in skills))
    if not addressed:
        return "Available for general finishing; other matches may cover more of this draft's specific issues."
    return "Recommended for " + ", ".join(addressed) + ". Their skills address these issues in your draft."
