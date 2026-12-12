# SPDX-FileCopyrightText: 2026 The Open Kannada Authors
# SPDX-License-Identifier: MIT OR Apache-2.0

import io
import json

import pyarrow.parquet as pq
import pytest
from PIL import Image

from kannada_ocr.fonts import Font
from kannada_ocr.synth import Plan, generate, label_for, make_sample, to_imagefolder


def font(face, digit_style=None):
    return Font(face, face.family, "OFL-1.1", digit_style)


def test_labels_follow_the_digits_the_font_draws(noto):
    assert label_for(font(noto, "latin"), "ಕ್ರಿ.ಶ. ೧೯೨೦") == "ಕ್ರಿ.ಶ. 1920"
    assert label_for(font(noto, "kannada"), "ISO 9001") == "ISO ೯೦೦೧"
    assert label_for(font(noto), "೧೯೨೦ 1920") == "೧೯೨೦ 1920"


def test_samples_are_reproducible(noto):
    plan = Plan(lines=[("wikipedia", "ಕನ್ನಡ ನಾಡು ನುಡಿ")], fonts=[font(noto)], seed=5)
    a, b = make_sample(plan, 3), make_sample(plan, 3)
    assert a == b and a["text"] == "ಕನ್ನಡ ನಾಡು ನುಡಿ"
    assert json.loads(a["degradation"])["profile"] in ("clean", "print", "letterpress")


def test_profile_weights_choose_the_damage(noto):
    plan = Plan(lines=[("w", "ಕನ್ನಡ")], fonts=[font(noto)], seed=1, profile_weights=(0, 0, 1))
    profiles = {json.loads(make_sample(plan, i)["degradation"])["profile"] for i in range(20)}
    assert profiles == {"letterpress"}


def test_generate_writes_parquet_shards(tmp_path, noto):
    plan = Plan(lines=[("wikisource", "ಹಳೆಯ ಪುಸ್ತಕ")], fonts=[font(noto)], seed=0)
    summary = generate(plan, tmp_path, 5, workers=2, shard_size=2, log=lambda _: None)
    assert summary["samples"] == 5
    assert summary["shards"] == [f"train-0000{i}-of-00003.parquet" for i in range(3)]
    table = pq.read_table(tmp_path / "data" / summary["shards"][0])
    features = json.loads(table.schema.metadata[b"huggingface"])["info"]["features"]
    assert features["image"] == {"_type": "Image"}
    assert set(features) == set(table.column_names)
    rows = table.to_pylist()
    assert Image.open(io.BytesIO(rows[0]["image"]["bytes"])).mode == "L"


def test_more_than_4_workers_is_refused(tmp_path, noto):
    with pytest.raises(ValueError):
        generate(Plan([("wikipedia", "ಕ")], [font(noto)], 0), tmp_path, 0, workers=5)


def test_a_second_run_into_the_same_directory_is_refused(tmp_path, noto):
    plan = Plan(lines=[("wikisource", "ಹಳೆಯ ಪುಸ್ತಕ")], fonts=[font(noto)], seed=0)
    generate(plan, tmp_path / "run", 2, workers=1, log=lambda _: None)
    with pytest.raises(FileExistsError):
        generate(plan, tmp_path / "run", 1, workers=1, log=lambda _: None)


def test_generation_stops_at_the_size_limit_across_runs(tmp_path, noto):
    plan = Plan(lines=[("wikisource", "ಹಳೆಯ ಪುಸ್ತಕ")], fonts=[font(noto)], seed=0)
    (tmp_path / "older").mkdir()
    (tmp_path / "older" / "big.bin").write_bytes(b"x" * 1000)
    summary = generate(
        plan, tmp_path / "run", 6, workers=1, shard_size=2, max_bytes=1500, log=lambda _: None
    )
    assert summary["stopped_early"] == "generated data reached its size limit"
    assert summary["samples"] == 2 and len(summary["shards"]) == 1


def test_generation_writes_nothing_when_the_disk_is_nearly_full(tmp_path, noto, monkeypatch):
    import kannada_ocr.synth as synth

    monkeypatch.setattr(synth.shutil, "disk_usage", lambda _: type("U", (), {"free": 0})())
    plan = Plan(lines=[("wikisource", "ಹಳೆಯ ಪುಸ್ತಕ")], fonts=[font(noto)], seed=0)
    summary = generate(plan, tmp_path / "run", 4, workers=1, shard_size=2, log=lambda _: None)
    assert summary["samples"] == 0 and summary["shards"] == []
    assert summary["stopped_early"].startswith("not written")


def legacy(name, digit_style):
    from conftest import font_or_skip

    face = font_or_skip("nudi", f"{name}.ttf")
    return Font(face, "legacy-" + name, "KaGaPa free download", digit_style, "nudi")


def test_legacy_fonts_render_glyph_codes_with_a_unicode_label():
    from kannada_ocr import text

    lines = [("wikisource", "ಕನ್ನಡ ನಾಡು ೧೯೨೦")]
    plan = Plan(lines, [legacy("Nudi 01 e", "latin")], 0, tuple(text.to_nudi([lines[0][1]])))
    sample = make_sample(plan, 1)
    assert sample["text"] == "ಕನ್ನಡ ನಾಡು 1920" and sample["font_encoding"] == "nudi"


def test_a_line_kannadi_cannot_encode_is_not_set_in_a_legacy_font():
    lines = [("wikipedia", "ಕನ್ನಡ ISO")]
    plan = Plan(lines, [legacy("Nudi 01 k", "kannada")], 0, (None,))
    assert make_sample(plan, 0) is None


def _pixels(sample) -> str:
    import hashlib

    import numpy as np

    image = Image.open(io.BytesIO(sample["image"]["bytes"]))
    return hashlib.sha256(np.asarray(image).tobytes()).hexdigest()


def test_sets_made_without_tracking_still_reproduce(noto):
    plan = Plan(
        lines=[("wikipedia", "ಕನ್ನಡ ನಾಡು ನುಡಿ")],
        fonts=[font(noto)],
        seed=5,
        profile_weights=(0, 0, 1),
    )
    # The pixels this sample had before the tracking option existed.
    assert _pixels(make_sample(plan, 3)) == (
        "1c7314a5a99510816a32d735752477908d0e91ed2076738410f1de100f97a3d0"
    )


def test_tracking_reaches_the_renderer(noto, monkeypatch):
    from kannada_ocr import synth

    seen = []
    real = synth.render

    def spy(*args, tracking=0.0, **kwargs):
        seen.append(tracking)
        return real(*args, tracking=tracking, **kwargs)

    monkeypatch.setattr(synth, "render", spy)
    plan = Plan(lines=[("w", "ಕನ್ನಡ ನಾಡು ನುಡಿ")], fonts=[font(noto)], seed=2, tracking=0.1)
    params = [json.loads(make_sample(plan, i)["degradation"]) for i in range(20)]
    assert [round(t, 3) for t in seen if t] == [p["tracking"] for p in params if "tracking" in p]
    assert any(seen)


def test_tracking_spreads_some_lines_and_records_it(noto):
    plan = Plan(lines=[("w", "ಕನ್ನಡ ನಾಡು ನುಡಿ")], fonts=[font(noto)], seed=2, tracking=0.1)
    params = [json.loads(make_sample(plan, i)["degradation"]) for i in range(40)]
    spread = [p["tracking"] for p in params if "tracking" in p]
    assert 5 < len(spread) < 35
    assert all(0 < t <= 0.1 for t in spread)


def test_a_plan_with_3_shares_draws_what_it_drew_before_the_scan_profile(noto):
    lines = [("w", "ಕನ್ನಡ ನಾಡು"), ("w", "ಹಳೆಯ ಪುಸ್ತಕ")]
    old = Plan(lines=lines, fonts=[font(noto)], seed=9, profile_weights=(0.2, 0.4, 0.4))
    new = Plan(lines=lines, fonts=[font(noto)], seed=9, profile_weights=(0.2, 0.4, 0.4, 0.0))
    assert [make_sample(old, i) for i in range(12)] == [make_sample(new, i) for i in range(12)]


def test_the_scan_share_draws_office_scans(noto):
    plan = Plan(lines=[("w", "ಕನ್ನಡ")], fonts=[font(noto)], seed=1, profile_weights=(0, 0, 0, 1))
    profiles = {json.loads(make_sample(plan, i)["degradation"])["profile"] for i in range(10)}
    assert profiles == {"scan"}


def test_a_synthetic_set_becomes_an_evaluation_set_of_lines(tmp_path, noto):
    plan = Plan(lines=[("notices", "ಜಿಲ್ಲಾ ಪಂಚಾಯತ್")], fonts=[font(noto)], seed=0)
    generate(plan, tmp_path / "synth", 3, workers=1, log=lambda _: None)
    assert to_imagefolder(tmp_path / "synth", tmp_path / "bench", "dev") == 3
    rows = [json.loads(r) for r in (tmp_path / "bench" / "metadata.jsonl").read_text().splitlines()]
    assert {(r["split"], r["level"], r["text"]) for r in rows} == {("dev", "line", "ಜಿಲ್ಲಾ ಪಂಚಾಯತ್")}
    assert all((tmp_path / "bench" / r["file_name"]).is_file() for r in rows)
