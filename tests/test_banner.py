from zazouim.cli import banner


def test_zazouim_banner_is_a_large_five_line_block():
    art = banner.render("ZAZOUIM")
    lines = art.splitlines()
    assert len(lines) == 5
    assert max(map(len, lines)) >= 45


def test_banner_has_ascii_safe_and_unicode_moon_variants():
    assert "\\u2588" not in banner.MOON_UNICODE
    assert "-" in banner.MOON_ASCII
