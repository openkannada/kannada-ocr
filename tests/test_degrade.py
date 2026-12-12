# SPDX-FileCopyrightText: 2026 The Open Kannada Authors
# SPDX-License-Identifier: MIT OR Apache-2.0

import numpy as np
import pytest

from kannada_ocr.degrade import (
    MIN_INK_KEPT,
    PROFILES,
    degrade,
    stamp,
    stroke_weight,
    table_rules,
    toner,
    wear,
)


def strokes(width: int = 3) -> np.ndarray:
    ink = np.zeros((40, 120), dtype=np.float32)
    for x in range(10, 110, 12):
        ink[8:32, x : x + width] = 1.0
    return ink


@pytest.mark.parametrize("profile", PROFILES)
def test_degrade_is_reproducible_and_in_range(profile):
    a, pa = degrade(strokes(), profile, np.random.default_rng(7), ghost=strokes())
    b, pb = degrade(strokes(), profile, np.random.default_rng(7), ghost=strokes())
    assert pa == pb and pa["profile"] == profile
    assert np.array_equal(a, b)
    assert a.min() >= 0.0 and a.max() <= 1.0


def test_text_stays_darker_than_paper():
    for seed in range(20):
        page, p = degrade(strokes(), "print", np.random.default_rng(seed))
        assert "skew" in p
        assert page.min() < page.mean() - 0.1


def test_stroke_weight_spreads_or_thins_ink():
    ink = strokes()
    assert stroke_weight(ink, 0.3, 1.0).sum() > ink.sum()
    assert stroke_weight(ink, 0.7, 1.0).sum() < ink.sum()


def test_wear_never_erases_thin_strokes():
    thin = strokes(width=1) * 0.6
    for seed in range(40):
        worn = wear(thin, np.random.default_rng(seed), {})
        assert worn.sum() >= MIN_INK_KEPT * thin.sum()


def test_unknown_profile_is_an_error():
    with pytest.raises(ValueError):
        degrade(strokes(), "fax", np.random.default_rng(0))


def test_a_rule_never_crosses_a_line_of_text():
    for seed in range(60):
        p: dict = {}
        ruled = table_rules(strokes(), np.random.default_rng(seed), p)
        text_rows = np.nonzero((ruled == 1.0).any(axis=1))[0]
        text_cols = np.nonzero((ruled == 1.0).any(axis=0))[0]
        full_rows = np.nonzero((ruled > 0).all(axis=1))[0]
        full_cols = np.nonzero((ruled > 0).all(axis=0))[0]
        assert not set(full_rows) & set(range(text_rows.min() - 1, text_rows.max() + 2))
        assert not set(full_cols) & set(range(text_cols.min() - 1, text_cols.max() + 2))
        assert len(full_rows) + len(full_cols) > 0 or not p["rules"]


def test_a_stamp_is_lighter_than_the_text():
    for seed in range(40):
        p: dict = {}
        layer = stamp((40, 120), np.random.default_rng(seed), p)
        assert layer.max() <= 0.35 + 1e-6
        assert p["stamp"] <= 0.35


def test_scan_pages_keep_the_text_darker_than_the_paper():
    seen = set()
    for seed in range(60):
        page, p = degrade(strokes(), "scan", np.random.default_rng(seed))
        assert p["profile"] == "scan" and "skew" in p
        assert page.min() < page.mean() - 0.1
        seen |= {k for k in ("rules", "stamp", "jpeg", "binarized", "speckle", "scale") if k in p}
    assert seen == {"rules", "stamp", "jpeg", "binarized", "speckle", "scale"}


def test_the_older_profiles_draw_the_same_images_as_before():
    page, p = degrade(strokes(), "print", np.random.default_rng(3), ghost=strokes())
    assert p == {
        "profile": "print",
        "paper": 0.89,
        "skew": -0.8290914553449025,
        "blur": 0.47371515765257977,
        "scale": 0.7067849797279004,
        "noise": 0.004287805023206574,
        "jpeg": 86,
    }
    assert round(float(page.sum()), 3) == 4004.753


def test_toner_never_erases_thin_strokes():
    thin = strokes(width=1) * 0.6
    for seed in range(40):
        assert toner(thin, np.random.default_rng(seed)).sum() >= MIN_INK_KEPT * thin.sum()
