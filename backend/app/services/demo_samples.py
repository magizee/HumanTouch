"""Reusable, locally drawn café artwork for the presentation walkthrough."""
from pathlib import Path
from PIL import Image, ImageDraw, ImageFont
from ..database import UPLOAD_ROOT

SAMPLE_CUSTOMER = "Maria (sample café)"


def sample_paths():
    root = UPLOAD_ROOT.parent / "sample-library"
    root.mkdir(parents=True, exist_ok=True)
    paths = {"original": root / "cafe-original.png", "final": root / "cafe-final.jpg", "needs-revision": root / "cafe-needs-revision.png"}
    if all(path.exists() for path in paths.values()):
        return paths
    font_paths = ["/System/Library/Fonts/Supplemental/Arial Bold.ttf", "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf"]
    font_path = next((path for path in font_paths if Path(path).exists()), None)

    def font(size):
        return ImageFont.truetype(font_path, size) if font_path else ImageFont.load_default(size=size)

    original = Image.new("RGB", (200, 200), "#f2e7d5")
    draw = ImageDraw.Draw(original)
    draw.ellipse((4, 4, 196, 196), fill="#b8a58c")
    draw.text((100, 83), "MARIA'S CAFÉ", font=font(13), fill="#dfd1bc", anchor="mm")
    draw.text((100, 113), "COFFEE & COMMUNITY", font=font(6), fill="#dfd1bc", anchor="mm")
    original.save(paths["original"])
    original.save(paths["needs-revision"])

    final = Image.new("RGB", (1200, 1200), "#fff9ed")
    draw = ImageDraw.Draw(final)
    draw.ellipse((165, 165, 1035, 1035), fill="#163e32")
    draw.ellipse((195, 195, 1005, 1005), outline="#fff9ed", width=6)
    draw.rounded_rectangle((500, 325, 670, 440), radius=16, outline="#fff9ed", width=12)
    draw.arc((635, 335, 720, 421), -90, 90, fill="#fff9ed", width=12)
    draw.line((480, 465, 710, 465), fill="#fff9ed", width=10)
    draw.arc((540, 235, 575, 315), 80, 270, fill="#fff9ed", width=8)
    draw.arc((610, 235, 645, 315), 80, 270, fill="#fff9ed", width=8)
    draw.text((600, 590), "MARIA'S", font=font(136), fill="#fff9ed", anchor="mm")
    draw.text((600, 760), "CAFÉ", font=font(140), fill="#fff9ed", anchor="mm")
    final.convert("CMYK").save(paths["final"], quality=96, dpi=(300, 300))
    return paths
