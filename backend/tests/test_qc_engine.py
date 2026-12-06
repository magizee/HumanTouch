from app.services import qc_engine

SIZE_80x80 = (80.0, 80.0)


def test_parse_size_mm():
    assert qc_engine.parse_size_mm("80x80") == (80.0, 80.0)
    assert qc_engine.parse_size_mm("100x50") == (100.0, 50.0)


def test_resolution_flags_low_dpi(low_res_rgb_image):
    flag = qc_engine.check_resolution(str(low_res_rgb_image), SIZE_80x80)
    assert flag is not None
    assert flag.flag_type == "resolution"


def test_resolution_passes_high_dpi(high_res_rgb_image):
    flag = qc_engine.check_resolution(str(high_res_rgb_image), SIZE_80x80)
    assert flag is None


def test_color_mode_flags_rgb_when_print_requested(high_res_rgb_image):
    flag = qc_engine.check_color_mode(str(high_res_rgb_image), "print, paper cup")
    assert flag is not None
    assert flag.flag_type == "color_mode"


def test_color_mode_passes_cmyk_when_print_requested(cmyk_image):
    flag = qc_engine.check_color_mode(str(cmyk_image), "print, paper cup")
    assert flag is None


def test_color_mode_ignores_rgb_when_print_not_requested(high_res_rgb_image):
    flag = qc_engine.check_color_mode(str(high_res_rgb_image), "web banner")
    assert flag is None


def test_contrast_flags_low_contrast(low_contrast_image):
    flag = qc_engine.check_contrast(str(low_contrast_image))
    assert flag is not None
    assert flag.flag_type == "contrast"


def test_contrast_passes_high_contrast(high_contrast_image):
    flag = qc_engine.check_contrast(str(high_contrast_image))
    assert flag is None


def test_legibility_flags_tiny_text(illegible_text_image):
    flag = qc_engine.check_legibility(str(illegible_text_image), (80.0, 20.0))
    assert flag is not None
    assert flag.flag_type == "legibility"


def test_legibility_passes_large_text(legible_text_image):
    flag = qc_engine.check_legibility(str(legible_text_image), (80.0, 20.0))
    assert flag is None


def test_bleed_flags_edge_to_edge_content(bleed_image):
    flag = qc_engine.check_bleed_margin(str(bleed_image))
    assert flag is not None
    assert flag.flag_type == "bleed"


def test_bleed_passes_content_with_margin(no_bleed_image):
    flag = qc_engine.check_bleed_margin(str(no_bleed_image))
    assert flag is None


def test_analyze_draft_aggregates_flags(low_res_rgb_image):
    use_case = {"size_mm": "80x80", "format": "print"}
    flags = qc_engine.analyze_draft(str(low_res_rgb_image), use_case)
    flag_types = {f["flag_type"] for f in flags}
    assert "resolution" in flag_types
    assert "color_mode" in flag_types  # RGB image, print requested


def test_analyze_draft_no_flags_on_clean_input(plain_image):
    use_case = {"size_mm": "80x80", "format": "digital"}
    flags = qc_engine.analyze_draft(str(plain_image), use_case)
    assert flags == []
