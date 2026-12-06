"""Tests inject a fake classifier — no transformers/torch install or network
call needed. See ai_slop_detector.py's module docstring for why.
"""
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


def test_check_revision_passes_low_confidence_ai_label():
    """Below the fail threshold even though the label says 'artificial' — not confident enough."""
    outcome = ai_slop_detector.check_revision(
        "unused.png", classifier=fake_classifier("artificial", 0.4)
    )
    assert outcome.result == "pass"


def test_default_classifier_degrades_gracefully_without_transformers(monkeypatch):
    """transformers isn't installed in this environment by default (heavy,
    optional dependency) — the real path must not raise."""
    import builtins

    real_import = builtins.__import__

    def fake_import(name, *args, **kwargs):
        if name == "transformers":
            raise ImportError("simulated: transformers not installed")
        return real_import(name, *args, **kwargs)

    monkeypatch.setattr(builtins, "__import__", fake_import)
    outcome = ai_slop_detector.check_revision("unused.png")
    assert outcome.result == "pass"
