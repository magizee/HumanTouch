import sys
from pathlib import Path

import pytest
from PIL import Image, ImageDraw, ImageFont

SYSTEM_FONT = "/System/Library/Fonts/Supplemental/Arial.ttf"


def _text_image(path: Path, size_px, font_size, text="LOGO", bg=(255, 255, 255), fg=(0, 0, 0)):
    img = Image.new("RGB", size_px, color=bg)
    draw = ImageDraw.Draw(img)
    font = ImageFont.truetype(SYSTEM_FONT, font_size)
    draw.text((size_px[0] // 4, size_px[1] // 2 - font_size // 2), text, font=font, fill=fg)
    img.save(path)
    return path


@pytest.fixture()
def high_res_rgb_image(tmp_path) -> Path:
    """600x600px, 80x80mm use case -> ~190 DPI, above the 150 DPI threshold."""
    path = tmp_path / "high_res.png"
    Image.new("RGB", (600, 600), color=(255, 255, 255)).save(path)
    return path


@pytest.fixture()
def low_res_rgb_image(tmp_path) -> Path:
    """200x200px, 80x80mm use case -> ~64 DPI, below the 150 DPI threshold."""
    path = tmp_path / "low_res.png"
    Image.new("RGB", (200, 200), color=(255, 255, 255)).save(path)
    return path


@pytest.fixture()
def cmyk_image(tmp_path) -> Path:
    path = tmp_path / "cmyk.tif"
    Image.new("CMYK", (600, 600), color=(0, 0, 0, 255)).save(path)
    return path


@pytest.fixture()
def high_contrast_image(tmp_path) -> Path:
    """Pure black text area on pure white -> high contrast ratio."""
    path = tmp_path / "high_contrast.png"
    img = Image.new("RGB", (400, 400), color=(255, 255, 255))
    draw = ImageDraw.Draw(img)
    draw.rectangle([100, 100, 300, 300], fill=(0, 0, 0))
    img.save(path)
    return path


@pytest.fixture()
def low_contrast_image(tmp_path) -> Path:
    """Light gray on white -> low contrast ratio."""
    path = tmp_path / "low_contrast.png"
    img = Image.new("RGB", (400, 400), color=(245, 245, 245))
    draw = ImageDraw.Draw(img)
    draw.rectangle([100, 100, 300, 300], fill=(225, 225, 225))
    img.save(path)
    return path


@pytest.fixture()
def legible_text_image(tmp_path) -> Path:
    """Large text relative to the image -> renders well above the legibility floor."""
    path = tmp_path / "legible.png"
    return _text_image(path, (800, 200), font_size=140)


@pytest.fixture()
def illegible_text_image(tmp_path) -> Path:
    """Tiny text relative to the image -> renders below the legibility floor."""
    path = tmp_path / "illegible.png"
    return _text_image(path, (800, 200), font_size=10)


@pytest.fixture()
def no_bleed_image(tmp_path) -> Path:
    """White canvas with content kept well inside the edges."""
    path = tmp_path / "no_bleed.png"
    img = Image.new("RGB", (400, 400), color=(255, 255, 255))
    draw = ImageDraw.Draw(img)
    draw.rectangle([80, 80, 320, 320], fill=(0, 0, 0))
    img.save(path)
    return path


@pytest.fixture()
def bleed_image(tmp_path) -> Path:
    """White canvas with a black frame right at the edges on all four sides —
    background (white) still covers most of the canvas's area, but content
    clearly touches every border."""
    path = tmp_path / "bleed.png"
    img = Image.new("RGB", (400, 400), color=(255, 255, 255))
    draw = ImageDraw.Draw(img)
    for box in ([0, 0, 399, 9], [0, 390, 399, 399], [0, 0, 9, 399], [390, 0, 399, 399]):
        draw.rectangle(box, fill=(0, 0, 0))
    img.save(path)
    return path


@pytest.fixture()
def plain_image(tmp_path) -> Path:
    """A simple image with no flags expected at a generous use case."""
    path = tmp_path / "plain.png"
    img = Image.new("RGB", (1200, 1200), color=(255, 255, 255))
    draw = ImageDraw.Draw(img)
    draw.rectangle([400, 400, 800, 800], fill=(0, 0, 0))
    img.save(path)
    return path


@pytest.fixture()
def client(tmp_path, monkeypatch):
    """A TestClient wired to a throwaway SQLite file and upload dir, isolated per test."""
    db_path = tmp_path / "test.db"
    monkeypatch.setenv("DATABASE_URL", f"sqlite:///{db_path}")
    monkeypatch.setenv("UPLOAD_DIR", str(tmp_path / "uploads"))

    for mod_name in list(sys.modules):
        if mod_name == "app" or mod_name.startswith("app."):
            del sys.modules[mod_name]

    from fastapi.testclient import TestClient

    from app.main import app as fastapi_app

    with TestClient(fastapi_app) as test_client:
        yield test_client


@pytest.fixture()
def production_ready_image(client):
    from app.services.demo_samples import sample_paths
    return sample_paths()["final"]
