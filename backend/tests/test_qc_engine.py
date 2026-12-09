from app.services import qc_engine

SIZE_80x80 = (80.0, 80.0)


def test_parse_size_mm():
    assert qc_engine.parse_size_mm("80x80") == (80.0, 80.0)
    assert qc_engine.parse_size_mm("100x50") == (100.0, 50.0)


def test_parse_size_mm_raises_clear_error_on_missing_x():
    import pytest

    with pytest.raises(ValueError, match="WIDTHxHEIGHT"):
        qc_engine.parse_size_mm("80")


def test_parse_size_mm_raises_clear_error_on_non_numeric():
    import pytest

    with pytest.raises(ValueError, match="two numbers"):
        qc_engine.parse_size_mm("eightyxeighty")


def test_parse_size_mm_raises_clear_error_on_empty():
    import pytest

    with pytest.raises(ValueError, match="WIDTHxHEIGHT"):
        qc_engine.parse_size_mm("")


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


def test_website_category_skips_resolution_and_color_mode(low_res_rgb_image):
    """Resolution/DPI and CMYK don't mean anything for a screen-only asset —
    the website category shouldn't run those two checks at all."""
    use_case = {"size_mm": "80x80", "format": "print"}
    flags = qc_engine.analyze_draft(str(low_res_rgb_image), use_case, category="website")
    flag_types = {f["flag_type"] for f in flags}
    assert "resolution" not in flag_types
    assert "color_mode" not in flag_types


def test_tshirt_category_skips_legibility(illegible_text_image):
    """Legibility-at-print-size assumes a known physical size the way a logo
    does; the t-shirt category doesn't run that check."""
    use_case = {"size_mm": "80x20", "format": "print"}
    flags = qc_engine.analyze_draft(str(illegible_text_image), use_case, category="tshirt")
    flag_types = {f["flag_type"] for f in flags}
    assert "legibility" not in flag_types


def test_score_draft_includes_creativity_for_every_category(plain_image):
    use_case = {"size_mm": "80x80", "format": "digital"}
    for category in qc_engine.CATEGORY_CHECKS:
        scores = qc_engine.score_draft(str(plain_image), use_case, category=category)
        assert "creativity" in scores
        assert 0 <= scores["creativity"] <= 100


def test_score_draft_only_includes_applicable_dimensions(plain_image):
    use_case = {"size_mm": "80x80", "format": "digital"}
    website_scores = qc_engine.score_draft(str(plain_image), use_case, category="website")
    assert "resolution" not in website_scores
    assert "color_mode" not in website_scores
    assert "contrast" in website_scores


def test_compute_overall_score_deducts_heavily_for_high_severity():
    flags = [{"severity": "high"}, {"severity": "high"}]
    assert qc_engine.compute_overall_score(flags) == 40  # 100 - 30 - 30


def test_compute_overall_score_floors_at_zero():
    flags = [{"severity": "high"}] * 10
    assert qc_engine.compute_overall_score(flags) == 0


def test_compute_overall_score_is_100_with_no_flags():
    assert qc_engine.compute_overall_score([]) == 100


def test_creativity_blends_visual_score_and_inverse_ai_likelihood():
    assert qc_engine.adjust_creativity_for_ai(80, 0) == 90
    assert qc_engine.adjust_creativity_for_ai(80, 50) == 65
    assert qc_engine.adjust_creativity_for_ai(80, 100) == 40
    assert qc_engine.adjust_creativity_for_ai(80, 83) == 48
