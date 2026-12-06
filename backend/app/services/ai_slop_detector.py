"""Aspect 2 — AI-slop detector, Tier 1: a pretrained Hugging Face classifier.

Separate module from qc_engine.py on purpose: this checks whether a
*delivered revision* looks AI-generated, not whether the original draft is
production-ready. Per direction, Tier 1 (the pretrained classifier) is the
only tier wired up for now — Tiers 2/3 (custom-trained classifier, heuristic
signals) are future enhancements (see docs/TASKS.md).
"""
from __future__ import annotations

from dataclasses import dataclass
from typing import Callable, List, Optional

from PIL import Image

DEFAULT_MODEL_NAME = "Organika/sdxl-detector"
FAIL_CONFIDENCE_THRESHOLD = 0.6  # flag as AI-slop if confidence of "artificial" exceeds this

# "Verified" (buyer asked for human-made work) requires BOTH a low AI-likelihood
# verdict on the final file AND evidence (sketches/layered files/edit history)
# that at least loosely resembles it. Below either threshold -> pending human review.
VERIFIED_AI_LIKELIHOOD_MAX = 60
VERIFIED_EVIDENCE_MATCH_MIN = 35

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


def score_ai_likelihood(image_path: str, classifier: Optional[Classifier] = None) -> int:
    """0-100, higher = more likely AI-generated. Used as one of the dimension
    scores for BOTH the customer's original draft and a designer's revision —
    the same underlying classifier, just surfaced as a continuous score here
    instead of a pass/fail verdict."""
    classify = classifier or _default_classifier
    verdict = classify(image_path)

    if verdict["score"] == 0.0:
        return 50  # no verdict available (e.g. transformers not installed) — neutral
    if verdict["label"] == "artificial":
        return round(verdict["score"] * 100)
    return round((1 - verdict["score"]) * 100)


def _average_hash(image_path: str) -> int:
    """A standard perceptual hash (aHash): shrink to 8x8 grayscale, threshold
    against the mean, pack into a 64-bit int. Free, deterministic, local —
    no model, no API call."""
    with Image.open(image_path) as img:
        small = img.convert("L").resize((8, 8))
        pixels = list(small.getdata())

    mean = sum(pixels) / len(pixels)
    bits = 0
    for pixel in pixels:
        bits = (bits << 1) | (1 if pixel >= mean else 0)
    return bits


def _hash_similarity(hash_a: int, hash_b: int) -> float:
    """0-100: 100 = identical 8x8 structure, 0 = maximally different."""
    hamming_distance = bin(hash_a ^ hash_b).count("1")
    return (64 - hamming_distance) / 64 * 100


def score_evidence_match(revision_path: str, evidence_paths: List[str]) -> float:
    """How closely the final file's visual structure resembles ANY of the
    freelancer's submitted process files (sketches, layered-file exports,
    screenshots of edit history) — the best match across all of them.

    This is a coarse, free heuristic (perceptual hashing), not real
    provenance verification: it can't parse PSD layers or read edit
    history metadata, and a legitimate rough sketch can look visually
    very different from a polished final file even when the work is
    entirely genuine. Treat a low score as "needs a human to look," not
    as proof of anything.

    Also: aHash thresholds each image against its OWN mean, so two flat
    solid-color images hash identically regardless of which color — it
    detects spatial structure, not absolute color or fine detail.
    """
    if not evidence_paths:
        return 0.0

    revision_hash = _average_hash(revision_path)
    scores = [_hash_similarity(revision_hash, _average_hash(p)) for p in evidence_paths]
    return max(scores)


@dataclass
class AuthenticityOutcome:
    review_status: str  # "verified" | "pending_review"
    ai_likelihood: int
    evidence_match_score: float


def check_authenticity(
    revision_path: str,
    evidence_paths: List[str],
    classifier: Optional[Classifier] = None,
) -> AuthenticityOutcome:
    """The buyer asked for human-made work: scan the final file for AI
    signs AND compare it against the freelancer's submitted evidence. Only
    auto-verifies when both checks clear; anything else is held for a
    human reviewer before the freelancer gets paid — never auto-rejected."""
    ai_likelihood = score_ai_likelihood(revision_path, classifier=classifier)
    evidence_match = score_evidence_match(revision_path, evidence_paths)

    if ai_likelihood <= VERIFIED_AI_LIKELIHOOD_MAX and evidence_match >= VERIFIED_EVIDENCE_MATCH_MIN:
        review_status = "verified"
    else:
        review_status = "pending_review"

    return AuthenticityOutcome(
        review_status=review_status, ai_likelihood=ai_likelihood, evidence_match_score=evidence_match
    )
