"""Turns QC flags into a short, actionable brief. One LLM call per draft.

The real call targets Gemini's free tier. It's injected rather than hardcoded
so tests (and a cost-conscious demo run) can swap in a stub with zero network
calls and zero API cost.
"""
from __future__ import annotations

import os
from typing import Callable, List, Optional

GEMINI_MODEL = "gemini-1.5-flash"

LlmCall = Callable[[str], str]


def _template_brief(flags: List[dict], use_case: dict) -> str:
    """Zero-dependency fallback: a deterministic, templated brief built from
    the flags alone. Used whenever Gemini isn't configured, so the demo runs
    with no setup and no API cost by default."""
    medium = use_case.get("medium") or "this use case"
    lines = [f"Revision needed for {medium}:"]
    lines += [f"- {f['flag_type']}: {f['detail']}" for f in flags]
    return "\n".join(lines)


def _gemini_available() -> bool:
    if not os.environ.get("GOOGLE_API_KEY"):
        return False
    try:
        import google.generativeai  # noqa: F401
    except ImportError:
        return False
    return True


def _default_llm_call(prompt: str) -> str:
    """Real call to Gemini's free-tier API. Only invoked when `_gemini_available()`
    is true (see `write_brief`), so this module has no hard dependency on
    `google-generativeai` otherwise.
    """
    import google.generativeai as genai

    api_key = os.environ["GOOGLE_API_KEY"]
    genai.configure(api_key=api_key)
    model = genai.GenerativeModel(GEMINI_MODEL)
    response = model.generate_content(prompt)
    return response.text


def build_prompt(flags: List[dict], use_case: dict) -> str:
    flag_lines = "\n".join(f"- {f['flag_type']}: {f['detail']}" for f in flags)
    medium = use_case.get("medium") or "an unspecified use"
    return (
        "Write a short, actionable brief (3-5 sentences) for a freelance designer fixing "
        f"these production issues in a draft intended for {medium}:\n"
        f"{flag_lines}\n"
        "Be specific about what needs to change. Do not add issues not listed above."
    )


def write_brief(flags: List[dict], use_case: dict, llm_call: Optional[LlmCall] = None) -> str:
    if not flags:
        return "No production issues were flagged — the draft looks ready as-is."

    if llm_call is None and not _gemini_available():
        # Zero-setup default: no GOOGLE_API_KEY or package installed yet.
        return _template_brief(flags, use_case)

    call = llm_call or _default_llm_call
    prompt = build_prompt(flags, use_case)
    return call(prompt).strip()
