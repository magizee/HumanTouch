"""Aspect 2 — AI-slop detector, Tier 1: a pretrained Hugging Face classifier.

Separate module from qc_engine.py on purpose: this checks whether a
draft or delivered revision looks AI-generated, independently of production
readiness. Per direction, Tier 1 (the pretrained classifier) is the
only tier wired up for now — Tiers 2/3 (custom-trained classifier, heuristic
signals) are future enhancements (see docs/TASKS.md).
"""
from __future__ import annotations

from dataclasses import dataclass
from typing import Callable, List, Optional

from PIL import Image

DEFAULT_MODEL_NAME = "Organika/sdxl-detector"
REVIEW_AI_PROBABILITY_THRESHOLD = 0.20
FAIL_CONFIDENCE_THRESHOLD = REVIEW_AI_PROBABILITY_THRESHOLD

# "Verified" (buyer asked for human-made work) requires BOTH a low AI-likelihood
# verdict on the final file AND evidence (sketches/layered files/edit history)
# that at least loosely resembles it. Below either threshold -> pending human review.
VERIFIED_AI_LIKELIHOOD_MAX = 20
VERIFIED_EVIDENCE_MATCH_MIN = 35

# A classifier is any callable: image_path -> {"label": "artificial"|"human", "score": float}.
Classifier = Callable[[str], dict]

_pipeline_cache: dict = {}


class DetectorUnavailable(RuntimeError):
    """The model could not produce a real prediction."""


def _default_classifier(image_path: str) -> dict:
    """Run Hugging Face locally; download once and reuse the loaded model."""
    try:
        from transformers import pipeline
        if "pipe" not in _pipeline_cache:
            _pipeline_cache["pipe"] = pipeline("image-classification", model=DEFAULT_MODEL_NAME)
        with Image.open(image_path) as image:
            results = _pipeline_cache["pipe"](image.convert("RGB"), top_k=None)
        top = max(results, key=lambda r: r["score"])
        label = top["label"].lower()
        if label not in {"artificial", "human"}:
            raise ValueError(f"Unexpected detector label: {label}")
        return {"label": label, "score": float(top["score"])}
    except Exception as exc:
        raise DetectorUnavailable(
            "AI detection is unavailable. Check the local Hugging Face model and dependencies, then retry."
        ) from exc


@dataclass
class CheckOutcome:
    result: str  # "pass" | "fail"
    confidence: float
    ai_likelihood: int
    ai_probability: float


def check_revision(image_path: str, classifier: Optional[Classifier] = None) -> CheckOutcome:
    classify = classifier or _default_classifier
    verdict = classify(image_path)

    probability = _ai_probability(verdict)
    return CheckOutcome(
        result="fail" if probability > REVIEW_AI_PROBABILITY_THRESHOLD else "pass",
        confidence=verdict["score"], ai_likelihood=round(probability * 100),
        ai_probability=probability,
    )


def score_ai_likelihood(image_path: str, classifier: Optional[Classifier] = None) -> int:
    """0-100, higher = more likely AI-generated. Used as one of the dimension
    scores for BOTH the customer's original draft and a designer's revision —
    the same underlying classifier, just surfaced as a continuous score here
    instead of a pass/fail verdict."""
    classify = classifier or _default_classifier
    verdict = classify(image_path)

    return _likelihood(verdict)


def _ai_probability(verdict: dict) -> float:
    if verdict["score"] == 0.0:
        raise DetectorUnavailable("AI detection returned no prediction. Please retry.")
    probability = verdict["score"] if verdict["label"] == "artificial" else 1 - verdict["score"]
    # Remove floating-point noise at the 20% boundary without rounding display values first.
    return round(probability, 10)


def _likelihood(verdict: dict) -> int:
    return round(_ai_probability(verdict) * 100)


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
