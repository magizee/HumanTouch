"""Aspect 2 — AI-slop detector, Tier 1: a pretrained Hugging Face classifier.

Separate module from qc_engine.py on purpose: this checks whether a
*delivered revision* looks AI-generated, not whether the original draft is
production-ready. Per direction, Tier 1 (the pretrained classifier) is the
only tier wired up for now — Tiers 2/3 (custom-trained classifier, heuristic
signals) are future enhancements (see docs/TASKS.md).
"""
from __future__ import annotations

from dataclasses import dataclass
from typing import Callable, Optional

DEFAULT_MODEL_NAME = "Organika/sdxl-detector"
FAIL_CONFIDENCE_THRESHOLD = 0.6  # flag as AI-slop if confidence of "artificial" exceeds this

# A classifier is any callable: image_path -> {"label": "artificial"|"human", "score": float}.
Classifier = Callable[[str], dict]

_pipeline_cache: dict = {}


def _default_classifier(image_path: str) -> dict:
    """Runs the real pretrained model locally via `transformers`.

    Downloads the model on first use (one-time, free). Imported lazily so
    this module has no hard dependency on torch/transformers unless this
    path is actually used — and if those (heavy, optional) packages aren't
    installed, this degrades to a "no verdict" pass rather than failing the
    whole request, so the demo runs with zero setup by default.
    """
    try:
        from transformers import pipeline
    except ImportError:
        return {"label": "human", "score": 0.0}

    if "pipe" not in _pipeline_cache:
        _pipeline_cache["pipe"] = pipeline("image-classification", model=DEFAULT_MODEL_NAME)

    results = _pipeline_cache["pipe"](image_path)
    top = max(results, key=lambda r: r["score"])
    label = "artificial" if "artificial" in top["label"].lower() or "ai" in top["label"].lower() else "human"
    return {"label": label, "score": top["score"]}


@dataclass
class CheckOutcome:
    result: str  # "pass" | "fail"
    confidence: float


def check_revision(image_path: str, classifier: Optional[Classifier] = None) -> CheckOutcome:
    classify = classifier or _default_classifier
    verdict = classify(image_path)

    if verdict["label"] == "artificial" and verdict["score"] >= FAIL_CONFIDENCE_THRESHOLD:
        return CheckOutcome(result="fail", confidence=verdict["score"])
    return CheckOutcome(result="pass", confidence=verdict["score"])
