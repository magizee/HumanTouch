from app.services import brief_writer


def test_write_brief_no_flags_short_circuits():
    text = brief_writer.write_brief([], {"medium": "paper cup"})
    assert "no production issues" in text.lower()


def test_write_brief_calls_injected_llm():
    flags = [{"flag_type": "resolution", "detail": "too low", "severity": "high"}]
    stub = lambda prompt: "  stubbed brief text  "
    text = brief_writer.write_brief(flags, {"medium": "paper cup"}, llm_call=stub)
    assert text == "stubbed brief text"


def test_build_prompt_includes_flags_and_medium():
    flags = [{"flag_type": "resolution", "detail": "too low", "severity": "high"}]
    prompt = brief_writer.build_prompt(flags, {"medium": "paper cup"})
    assert "paper cup" in prompt
    assert "resolution" in prompt
    assert "too low" in prompt


def test_write_brief_falls_back_to_template_when_gemini_not_configured(monkeypatch):
    """No GOOGLE_API_KEY / no google-generativeai installed -> degrade to a
    templated brief instead of raising, so the demo runs with zero setup."""
    monkeypatch.delenv("GOOGLE_API_KEY", raising=False)
    flags = [{"flag_type": "resolution", "detail": "too low", "severity": "high"}]
    text = brief_writer.write_brief(flags, {"medium": "paper cup"})
    assert "paper cup" in text
    assert "resolution" in text
    assert "too low" in text
