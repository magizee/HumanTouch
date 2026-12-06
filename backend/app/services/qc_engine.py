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


@dataclass
class QCFlag:
    flag_type: str
    detail: str
    severity: str = "warning"

    def as_dict(self) -> dict:
        return {"flag_type": self.flag_type, "detail": self.detail, "severity": self.severity}


def parse_size_mm(size_str: str) -> Tuple[float, float]:
    """"80x80" -> (80.0, 80.0)"""
    width_str, height_str = size_str.lower().split("x")
    return float(width_str), float(height_str)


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


def analyze_draft(image_path: str, use_case: dict) -> List[dict]:
    size_mm = parse_size_mm(use_case["size_mm"])
    use_case_format = use_case.get("format", "")

    checks = [
        check_resolution(image_path, size_mm),
        check_color_mode(image_path, use_case_format),
        check_contrast(image_path),
        check_legibility(image_path, size_mm),
        check_bleed_margin(image_path),
    ]

    return [flag.as_dict() for flag in checks if flag is not None]
