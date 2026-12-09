"""Aspect 1 — deterministic draft QC. No AI model, no API calls.

Checks the customer's uploaded draft against the stated use case: resolution,
color mode, contrast, text legibility at size, and bleed/margin. Each check is
a pure function so it can be unit tested against fixture images independently
of the API layer.
"""
from __future__ import annotations

import shutil
from dataclasses import dataclass
from pathlib import Path
from typing import List, Optional, Tuple

import cv2
import numpy as np
import pytesseract
from PIL import Image

# Some environments (notably macOS + Homebrew) don't put tesseract on PATH
# for every process. Fall back to the common Homebrew location if needed.
if shutil.which("tesseract") is None:
    for candidate in ("/opt/homebrew/bin/tesseract", "/usr/local/bin/tesseract"):
        if Path(candidate).exists():
            pytesseract.pytesseract.tesseract_cmd = candidate
            break

MM_PER_INCH = 25.4

MIN_PRINT_DPI = 150
MIN_LEGIBLE_TEXT_HEIGHT_MM = 3.0
MIN_CONTRAST_RATIO = 3.0  # WCAG AA for large text is 3:1; single simplified threshold for this demo
BORDER_PX = 3
BLEED_EDGE_FRACTION_THRESHOLD = 0.08  # fraction of border pixels that look like content, not background
BACKGROUND_COLOR_TOLERANCE = 30  # per-pixel summed channel diff before a border pixel counts as "content"

# Which of the checks below apply per asset category. Chosen per-category because
# the underlying measurements don't all mean the same thing across media: DPI/CMYK
# are print-specific (skip for websites, which are screen-only); legibility-at-size
# assumes a known physical print size (doesn't apply to a t-shirt graphic the same
# way it does a small logo). "creativity" (visual-complexity heuristic) and the
# AI-authenticity score (from ai_slop_detector) apply to every category — they're
# added separately by callers, not listed here.
LOGO_CHECKS = ["resolution", "color_mode", "contrast", "legibility", "bleed"]
CATEGORY_CHECKS = {
    "logo": LOGO_CHECKS,
    "emblem": LOGO_CHECKS,
    "tshirt": ["resolution", "color_mode", "contrast", "bleed"],
    "website": ["contrast", "legibility", "bleed"],
}
DEFAULT_CATEGORY = "logo"

SEVERITY_DEDUCTIONS = {"high": 30, "medium": 15, "warning": 10}


@dataclass
class QCFlag:
    flag_type: str
    detail: str
    severity: str = "warning"

    def as_dict(self) -> dict:
        return {"flag_type": self.flag_type, "detail": self.detail, "severity": self.severity}


def parse_size_mm(size_str: str) -> Tuple[float, float]:
    """"80x80" -> (80.0, 80.0)"""
    parts = (size_str or "").lower().split("x")
    if len(parts) != 2:
        raise ValueError(f"size_mm must be WIDTHxHEIGHT (e.g. '80x80'), got {size_str!r}")
    try:
        return float(parts[0]), float(parts[1])
    except ValueError:
        raise ValueError(f"size_mm must be two numbers like '80x80', got {size_str!r}") from None


def check_resolution(image_path: str, size_mm: Tuple[float, float]) -> Optional[QCFlag]:
    width_mm, height_mm = size_mm
    with Image.open(image_path) as img:
        px_w, px_h = img.size

    dpi_w = px_w / (width_mm / MM_PER_INCH)
    dpi_h = px_h / (height_mm / MM_PER_INCH)
    effective_dpi = min(dpi_w, dpi_h)

    if effective_dpi < MIN_PRINT_DPI:
        return QCFlag(
            flag_type="resolution",
            detail=(
                f"Effective resolution is ~{effective_dpi:.0f} DPI at the stated size "
                f"({width_mm:.0f}x{height_mm:.0f}mm); print quality needs at least {MIN_PRINT_DPI} DPI."
            ),
            severity="high",
        )
    return None


def check_color_mode(image_path: str, use_case_format: str) -> Optional[QCFlag]:
    wants_print = "print" in (use_case_format or "").lower()
    with Image.open(image_path) as img:
        mode = img.mode

    if wants_print and mode != "CMYK":
        return QCFlag(
            flag_type="color_mode",
            detail=f"Image is in {mode} mode; print production typically needs CMYK.",
            severity="medium",
        )
    return None


def check_contrast(image_path: str) -> Optional[QCFlag]:
    gray = cv2.imread(image_path, cv2.IMREAD_GRAYSCALE)
    if gray is None:
        return None

    # Representative "background"/"foreground" luminance from the 5th/95th
    # percentile of the grayscale histogram, avoiding noise/anti-aliasing at
    # the true extremes. This is a simplified single-ratio stand-in for a
    # real per-region WCAG contrast audit.
    dark = float(np.percentile(gray, 5))
    light = float(np.percentile(gray, 95))

    l_light = light / 255.0
    l_dark = dark / 255.0
    ratio = (l_light + 0.05) / (l_dark + 0.05)

    if ratio < MIN_CONTRAST_RATIO:
        return QCFlag(
            flag_type="contrast",
            detail=(
                f"Estimated contrast ratio is {ratio:.1f}:1, below the "
                f"{MIN_CONTRAST_RATIO:.0f}:1 minimum for legibility."
            ),
            severity="medium",
        )
    return None


def check_legibility(image_path: str, size_mm: Tuple[float, float]) -> Optional[QCFlag]:
    width_mm, _ = size_mm
    with Image.open(image_path) as img:
        px_w, _ = img.size
        ocr_data = pytesseract.image_to_data(img, output_type=pytesseract.Output.DICT)

    mm_per_px = width_mm / px_w
    smallest_height_mm = None

    for i, text in enumerate(ocr_data.get("text", [])):
        if not text.strip():
            continue
        height_px = ocr_data["height"][i]
        height_mm = height_px * mm_per_px
        if smallest_height_mm is None or height_mm < smallest_height_mm:
            smallest_height_mm = height_mm

    if smallest_height_mm is not None and smallest_height_mm < MIN_LEGIBLE_TEXT_HEIGHT_MM:
        return QCFlag(
            flag_type="legibility",
            detail=(
                f"Smallest detected lettering renders at ~{smallest_height_mm:.1f}mm at the "
                f"stated size, below the ~{MIN_LEGIBLE_TEXT_HEIGHT_MM:.0f}mm minimum for legibility."
            ),
            severity="high",
        )
    return None


def check_bleed_margin(image_path: str) -> Optional[QCFlag]:
    with Image.open(image_path) as img:
        arr = np.array(img.convert("RGB"))

    # Median color across the whole image as a robust background estimate —
    # works whether the artwork is a small mark or a large shape, as long as
    # background still covers more than half the canvas.
    background = np.median(arr.reshape(-1, 3), axis=0)

    border_pixels = np.concatenate(
        [
            arr[:BORDER_PX, :, :].reshape(-1, 3),
            arr[-BORDER_PX:, :, :].reshape(-1, 3),
            arr[:, :BORDER_PX, :].reshape(-1, 3),
            arr[:, -BORDER_PX:, :].reshape(-1, 3),
        ]
    )

    diff = np.abs(border_pixels.astype(int) - background.astype(int)).sum(axis=1)
    non_background_fraction = float(np.count_nonzero(diff > BACKGROUND_COLOR_TOLERANCE)) / len(diff)

    if non_background_fraction > BLEED_EDGE_FRACTION_THRESHOLD:
        return QCFlag(
            flag_type="bleed",
            detail="Artwork appears to extend to the canvas edge with no safety margin.",
            severity="medium",
        )
    return None


_FLAG_CHECKS = {
    "resolution": lambda path, size_mm, fmt: check_resolution(path, size_mm),
    "color_mode": lambda path, size_mm, fmt: check_color_mode(path, fmt),
    "contrast": lambda path, size_mm, fmt: check_contrast(path),
    "legibility": lambda path, size_mm, fmt: check_legibility(path, size_mm),
    "bleed": lambda path, size_mm, fmt: check_bleed_margin(path),
}


def analyze_draft(image_path: str, use_case: dict, category: str = DEFAULT_CATEGORY) -> List[dict]:
    size_mm = parse_size_mm(use_case["size_mm"])
    use_case_format = use_case.get("format", "")
    applicable = CATEGORY_CHECKS.get(category, CATEGORY_CHECKS[DEFAULT_CATEGORY])

    flags = [
        _FLAG_CHECKS[name](image_path, size_mm, use_case_format)
        for name in applicable
    ]
    return [flag.as_dict() for flag in flags if flag is not None]


def score_resolution(image_path: str, size_mm: Tuple[float, float]) -> int:
    width_mm, height_mm = size_mm
    with Image.open(image_path) as img:
        px_w, px_h = img.size
    dpi_w = px_w / (width_mm / MM_PER_INCH)
    dpi_h = px_h / (height_mm / MM_PER_INCH)
    effective_dpi = min(dpi_w, dpi_h)
    return max(0, min(100, round(effective_dpi / MIN_PRINT_DPI * 100)))


def score_color_mode(image_path: str, use_case_format: str) -> int:
    wants_print = "print" in (use_case_format or "").lower()
    if not wants_print:
        return 100
    with Image.open(image_path) as img:
        mode = img.mode
    return 100 if mode == "CMYK" else 35


def score_contrast(image_path: str) -> int:
    gray = cv2.imread(image_path, cv2.IMREAD_GRAYSCALE)
    if gray is None:
        return 50
    dark = float(np.percentile(gray, 5))
    light = float(np.percentile(gray, 95))
    ratio = (light / 255.0 + 0.05) / (dark / 255.0 + 0.05)
    return max(0, min(100, round(ratio / MIN_CONTRAST_RATIO * 60)))


def score_legibility(image_path: str, size_mm: Tuple[float, float]) -> int:
    width_mm, _ = size_mm
    with Image.open(image_path) as img:
        px_w, _ = img.size
        ocr_data = pytesseract.image_to_data(img, output_type=pytesseract.Output.DICT)

    mm_per_px = width_mm / px_w
    smallest_height_mm = None
    for i, text in enumerate(ocr_data.get("text", [])):
        if not text.strip():
            continue
        height_mm = ocr_data["height"][i] * mm_per_px
        if smallest_height_mm is None or height_mm < smallest_height_mm:
            smallest_height_mm = height_mm

    if smallest_height_mm is None:
        return 100  # no text detected, nothing to judge legibility against
    return max(0, min(100, round(smallest_height_mm / MIN_LEGIBLE_TEXT_HEIGHT_MM * 60)))


def score_bleed(image_path: str) -> int:
    with Image.open(image_path) as img:
        arr = np.array(img.convert("RGB"))
    background = np.median(arr.reshape(-1, 3), axis=0)
    border_pixels = np.concatenate(
        [
            arr[:BORDER_PX, :, :].reshape(-1, 3),
            arr[-BORDER_PX:, :, :].reshape(-1, 3),
            arr[:, :BORDER_PX, :].reshape(-1, 3),
            arr[:, -BORDER_PX:, :].reshape(-1, 3),
        ]
    )
    diff = np.abs(border_pixels.astype(int) - background.astype(int)).sum(axis=1)
    non_background_fraction = float(np.count_nonzero(diff > BACKGROUND_COLOR_TOLERANCE)) / len(diff)
    return max(0, min(100, round(100 - (non_background_fraction / BLEED_EDGE_FRACTION_THRESHOLD) * 60)))


def score_creativity(image_path: str) -> int:
    """Not a real aesthetic/creativity judgment — there's no free, deterministic
    way to measure that. This is a visual-complexity proxy (edge density +
    color-palette diversity) labeled "creativity" at the product layer per
    direction. Documented here so the computation is transparent."""
    img = cv2.imread(image_path)
    if img is None:
        return 50

    gray = cv2.cvtColor(img, cv2.COLOR_BGR2GRAY)
    edges = cv2.Canny(gray, 50, 150)
    edge_density = float(np.count_nonzero(edges)) / edges.size

    small = cv2.resize(img, (64, 64))
    quantized = (small // 32) * 32
    distinct_colors = len(np.unique(quantized.reshape(-1, 3), axis=0))

    edge_score = min(1.0, edge_density / 0.15)
    color_score = min(1.0, distinct_colors / 64.0)
    return round(((edge_score + color_score) / 2) * 100)


def adjust_creativity_for_ai(visual_score: int, ai_likelihood: int) -> int:
    """Demo proxy: equal weight for visual complexity and inverse AI likelihood."""
    return max(0, min(100, round((visual_score + 100 - ai_likelihood) / 2)))


_SCORE_FUNCS = {
    "resolution": lambda path, size_mm, fmt: score_resolution(path, size_mm),
    "color_mode": lambda path, size_mm, fmt: score_color_mode(path, fmt),
    "contrast": lambda path, size_mm, fmt: score_contrast(path),
    "legibility": lambda path, size_mm, fmt: score_legibility(path, size_mm),
    "bleed": lambda path, size_mm, fmt: score_bleed(path),
}


def score_draft(image_path: str, use_case: dict, category: str = DEFAULT_CATEGORY) -> dict:
    """Per-dimension 0-100 scores for every check applicable to this category,
    plus "creativity" (visual-complexity heuristic), which applies to all
    categories. Does not include "ai_generated" — that's a separate aspect
    (see ai_slop_detector.py) merged in by the caller."""
    size_mm = parse_size_mm(use_case["size_mm"])
    use_case_format = use_case.get("format", "")
    applicable = CATEGORY_CHECKS.get(category, CATEGORY_CHECKS[DEFAULT_CATEGORY])

    scores = {name: _SCORE_FUNCS[name](image_path, size_mm, use_case_format) for name in applicable}
    scores["creativity"] = score_creativity(image_path)
    return scores


def compute_overall_score(flags: List[dict]) -> int:
    """Deduction-based headline score: starts at 100, subtracts a flat amount
    per flagged issue by severity (high deductions, per direction, since a
    flag means a revision is genuinely needed)."""
    deduction = sum(SEVERITY_DEDUCTIONS.get(f["severity"], 10) for f in flags)
    return max(0, 100 - deduction)
