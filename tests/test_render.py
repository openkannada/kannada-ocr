# SPDX-FileCopyrightText: 2026 The Open Kannada Authors
# SPDX-License-Identifier: MIT OR Apache-2.0

import numpy as np
import pytest
from conftest import FONTS, font_or_skip

from kannada_ocr.fonts import design_key, digit_style
from kannada_ocr.render import blank_letters, render, shape, shapes_kannada


def test_conjuncts_shape_to_fewer_glyphs(noto):
    ids, _ = shape(noto, "ಕ್ಷ")
    assert len(ids) < 3 and all(ids)
    assert shapes_kannada(noto)


def test_render_gives_cropped_ink_in_unit_range(noto):
    ink = render(noto, "ಕನ್ನಡ ನಾಡು", 40)
    assert ink is not None and ink.dtype == np.float32
    assert ink.min() >= 0.0 and ink.max() <= 1.0 and ink.max() > 0.9
    assert ink.shape[0] < 4 * 40 and ink.shape[1] > ink.shape[0]


def test_render_refuses_text_the_font_cannot_draw(noto):
    assert render(noto, "ಕನ್ನಡ 漢", 40) is None


def test_render_refuses_a_blank_drawn_latin_character(noto, monkeypatch):
    import kannada_ocr.render as r

    real = r._glyph

    def blank_for_question_mark(loaded, glyph_id):
        bitmap, left, top = real(loaded, glyph_id)
        if glyph_id == shape(noto, "?")[0][0]:
            return np.zeros_like(bitmap), left, top
        return bitmap, left, top

    monkeypatch.setattr(r, "_glyph", blank_for_question_mark)
    assert render(noto, "ಕನ್ನಡ?", 40) is None
    assert render(noto, "ಕನ್ನಡ", 40) is not None


def test_render_refuses_a_kannada_letter_drawn_blank(noto, monkeypatch):
    import kannada_ocr.render as r

    real = r._glyph
    blank = shape(noto, "ಡ")[0][0]

    def blank_da(loaded, glyph_id):
        bitmap, left, top = real(loaded, glyph_id)
        return (np.zeros_like(bitmap), left, top) if glyph_id == blank else (bitmap, left, top)

    monkeypatch.setattr(r, "_glyph", blank_da)
    monkeypatch.setattr(r, "blank_letters", lambda face: frozenset())  # test the cluster rule alone
    assert render(noto, "ಕನ್ನಡ", 40) is None
    assert render(noto, "ಕನ್ನ", 40) is not None


def test_zero_width_joiners_need_no_ink_but_a_zero_width_space_does(noto):
    assert render(noto, "ಕನ್ನಡ\u200c ನಾಡು", 40) is not None
    assert render(noto, "ಕನ್ನಡ\u200dನಾಡು", 40) is not None
    # Lines like this were dropped before the cluster check, and synth-v1-ofl relies on it.
    assert render(noto, "ಪೋಸ್ಟ್\u200bಮೆನ್", 40) is None


def test_tracking_widens_the_line_only(noto):
    plain, spread = render(noto, "ಕನ್ನಡ ನಾಡು", 40), render(noto, "ಕನ್ನಡ ನಾಡು", 40, tracking=0.1)
    assert spread.shape[0] == plain.shape[0]
    # 5 cluster boundaries in ಕ|ನ್ನ|ಡ| |ನಾ|ಡು, 4 pixels each at 40 pixels per em
    assert spread.shape[1] - plain.shape[1] == pytest.approx(20, abs=2)


def test_revival_fonts_draw_old_print_and_drop_blank_letters():
    kittel = font_or_skip("revival", "Karnata F Kittel.otf")
    wesleyan = font_or_skip("revival", "KarnataWesleyanMissionPress.ttf")
    assert shapes_kannada(kittel) and shapes_kannada(wesleyan)
    assert render(wesleyan, "ಕನ್ನಡ", 40) is not None
    # Wesleyan maps these letters to glyphs that hold no ink.
    assert blank_letters(wesleyan) == {"ಌ", "ಱ", "ಽ", "ೞ", "ೡ", "ಁ", "಼", "ೢ", "ೣ", "ೳ"}
    assert render(wesleyan, "ಬಾೞ್", 40) is None
    assert not blank_letters(kittel)
    assert render(kittel, "ಱ", 40) is not None


def test_legacy_nudi_font_fails_the_kannada_check():
    assert not shapes_kannada(font_or_skip("nudi", "Nudi 01 e.ttf"))


def test_unicode_font_without_conjuncts_fails_the_kannada_check():
    assert not shapes_kannada(font_or_skip("nudi", "NudiParijatha.ttf"))


def test_shared_digit_glyphs_are_detected_with_their_style(noto):
    assert digit_style(font_or_skip("nudi", "NUDI UNI 01E.ttf")) == "latin"
    assert digit_style(font_or_skip("nudi", "NUDI UNI 01K.ttf")) == "kannada"
    assert digit_style(noto) is None
    assert digit_style(font_or_skip("google", "PadyakkeExpandedOne-Regular.ttf")) is None


def test_design_key_groups_variants_of_one_design():
    assert design_key("NUDI UNI 01E BOLD") == design_key("NudiUni01e") == "nudiuni01"
    assert design_key("NotoSansKannada[wdth,wght]") == "notosanskannada"


def test_a_glyph_off_the_canvas_drops_the_sample(noto, monkeypatch):
    import kannada_ocr.render as r

    real = r._glyph

    def far_left(loaded, glyph_id):
        bitmap, left, top = real(loaded, glyph_id)
        return bitmap, left - 10_000, top

    monkeypatch.setattr(r, "_glyph", far_left)
    assert render(noto, "ಕನ್ನಡ", 40) is None


def test_legacy_inventory_keeps_nudi_layouts_and_drops_excluded_files():
    from kannada_ocr.fonts import legacy_inventory

    font_or_skip("nudi", "Nudi 01 e.ttf")
    names = {f.face.family: f for f in legacy_inventory(FONTS, log=lambda _: None)}
    assert names["Nudi 01 e"].encoding == "nudi"
    assert names["Nudi 01 e"].digit_style == "latin"
    assert names["Nudi 01 k"].digit_style == "kannada"
    assert "Nudi B Akshara-1" not in names and "Nudi 17 e" not in names
    assert "NUDI UNI 01E" not in names
    assert "NudiParijatha" not in names, "a Unicode font with Latin-1 glyphs is not legacy"
