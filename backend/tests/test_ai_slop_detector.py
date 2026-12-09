"""Tests inject a fake classifier — no transformers/torch install or network
call needed. See ai_slop_detector.py's module docstring for why.
"""
import pytest

from app.services import ai_slop_detector


def fake_classifier(label: str, score: float):
    def _classify(image_path: str) -> dict:
        return {"label": label, "score": score}

    return _classify


def test_check_revision_fails_confident_ai_image():
    outcome = ai_slop_detector.check_revision(
        "unused.png", classifier=fake_classifier("artificial", 0.92)
    )
    assert outcome.result == "fail"
    assert outcome.confidence == 0.92


def test_check_revision_passes_confident_human_image():
    outcome = ai_slop_detector.check_revision(
        "unused.png", classifier=fake_classifier("human", 0.88)
    )
    assert outcome.result == "pass"


def test_check_revision_flags_above_twenty_percent():
    """Even a 40% AI estimate now requires employee review."""
    outcome = ai_slop_detector.check_revision(
        "unused.png", classifier=fake_classifier("artificial", 0.4)
    )
    assert outcome.result == "fail"


def test_score_ai_likelihood_high_for_confident_ai_label():
    score = ai_slop_detector.score_ai_likelihood(
        "unused.png", classifier=fake_classifier("artificial", 0.9)
    )
    assert score == 90


def test_score_ai_likelihood_low_for_confident_human_label():
    score = ai_slop_detector.score_ai_likelihood(
        "unused.png", classifier=fake_classifier("human", 0.9)
    )
    assert score == 10


def test_no_prediction_never_passes_or_verifies(plain_image):
    classifier = fake_classifier("human", 0.0)
    with pytest.raises(ai_slop_detector.DetectorUnavailable):
        ai_slop_detector.check_revision("unused.png", classifier=classifier)
    with pytest.raises(ai_slop_detector.DetectorUnavailable):
        ai_slop_detector.check_authenticity(str(plain_image), [str(plain_image)], classifier=classifier)


def test_score_evidence_match_high_for_identical_image(plain_image):
    score = ai_slop_detector.score_evidence_match(str(plain_image), [str(plain_image)])
    assert score == 100.0


def test_score_evidence_match_low_for_very_different_images(tmp_path):
    """A vertical split (left black/right white) vs. a horizontal split
    (top black/bottom white) — genuinely different spatial structure.

    Note: aHash thresholds each image against its OWN mean, so two FLAT
    solid-color images (all-black vs. all-white) hash identically — a real
    limitation of this coarse, free heuristic, not a bug. Structure is what
    it detects, not absolute color."""
    from PIL import Image, ImageDraw

    vertical_path = tmp_path / "vertical.png"
    horizontal_path = tmp_path / "horizontal.png"

    v = Image.new("RGB", (200, 200), color=(255, 255, 255))
    ImageDraw.Draw(v).rectangle([0, 0, 99, 199], fill=(0, 0, 0))
    v.save(vertical_path)

    h = Image.new("RGB", (200, 200), color=(255, 255, 255))
    ImageDraw.Draw(h).rectangle([0, 0, 199, 99], fill=(0, 0, 0))
    h.save(horizontal_path)

    score = ai_slop_detector.score_evidence_match(str(vertical_path), [str(horizontal_path)])
    assert score < 100.0


def test_score_evidence_match_zero_with_no_evidence(plain_image):
    assert ai_slop_detector.score_evidence_match(str(plain_image), []) == 0.0


def test_score_evidence_match_takes_best_of_multiple(plain_image, high_contrast_image):
    """One matching file among several unrelated ones should still verify."""
    score = ai_slop_detector.score_evidence_match(str(plain_image), [str(high_contrast_image), str(plain_image)])
    assert score == 100.0


def test_check_authenticity_verifies_with_matching_evidence_and_low_ai_likelihood(plain_image):
    outcome = ai_slop_detector.check_authenticity(
        str(plain_image), [str(plain_image)], classifier=fake_classifier("human", 0.95)
    )
    assert outcome.review_status == "verified"


def test_check_authenticity_holds_for_review_with_no_evidence(plain_image):
    outcome = ai_slop_detector.check_authenticity(
        str(plain_image), [], classifier=fake_classifier("human", 0.95)
    )
    assert outcome.review_status == "pending_review"


def test_check_authenticity_holds_for_review_when_likely_ai(plain_image):
    outcome = ai_slop_detector.check_authenticity(
        str(plain_image), [str(plain_image)], classifier=fake_classifier("artificial", 0.9)
    )
    assert outcome.review_status == "pending_review"


def test_default_classifier_reports_missing_transformers(monkeypatch):
    """A missing model dependency must never silently approve work."""
    import builtins

    real_import = builtins.__import__

    def fake_import(name, *args, **kwargs):
        if name == "transformers":
            raise ImportError("simulated: transformers not installed")
        return real_import(name, *args, **kwargs)

    monkeypatch.setattr(builtins, "__import__", fake_import)
    with pytest.raises(ai_slop_detector.DetectorUnavailable):
        ai_slop_detector.check_revision("unused.png")


@pytest.mark.parametrize("probability,expected", [(0.1999, "pass"), (0.2, "pass"), (0.2001, "fail"), (0.8, "fail")])
def test_employee_review_boundary(probability, expected):
    outcome = ai_slop_detector.check_revision("unused.png", classifier=fake_classifier("human", 1 - probability))
    assert outcome.result == expected
    assert outcome.ai_probability == probability
