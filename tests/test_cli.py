# SPDX-FileCopyrightText: 2026 The Open Kannada Authors
# SPDX-License-Identifier: MIT OR Apache-2.0

from pathlib import Path

import pytest

from kannada_ocr import cli


def parse(*argv: str):
    return cli.build_parser().parse_args(argv)


def test_tesstrain_gt_takes_wikisource_count_and_nudi_sets(tmp_path):
    args = parse("--data", str(tmp_path), "tesstrain-gt", "--ws", "500", "--nudi-synth", "gov")
    train, _ = cli.tesstrain_sources(args)
    by_name = {s.name: s for s in train}
    assert by_name["ws"].count == 500
    assert by_name["nudi-gov"].root == tmp_path / "synth" / "gov"
    assert by_name["nudi-gov"].count is None
    assert by_name["nudi-gov"].font_license is None


def test_tesstrain_gt_takes_no_nudi_sets_by_default(tmp_path):
    train, _ = cli.tesstrain_sources(parse("--data", str(tmp_path), "tesstrain-gt"))
    assert not [s for s in train if s.name.startswith("nudi-")]


def test_profile_weights_take_3_or_4_shares(tmp_path):
    args = parse("--data", str(tmp_path), "synth", "--profile-weights", "0.5", "0.5")
    with pytest.raises(SystemExit, match="3 or 4 shares"):
        cli.cmd_synth(args)


def test_synth_bench_never_overwrites_a_set(tmp_path):
    (tmp_path / "bench" / "notices-dev").mkdir(parents=True)
    with pytest.raises(SystemExit, match="exists"):
        cli.cmd_synth_bench(parse("--data", str(tmp_path), "synth-bench", "gov", "notices-dev"))


def test_notice_lines_need_the_evaluation_references(tmp_path):
    (tmp_path / "texts").mkdir()
    args = parse("--data", str(tmp_path), "notice-lines", "--texts", str(tmp_path / "texts"))
    with pytest.raises(SystemExit, match=str(tmp_path / "pilots" / "notices" / "gt")):
        cli.cmd_notice_lines(args)


def test_tesstune_starts_from_the_start_model():
    from kannada_ocr.tesstune import start_files

    out = Path("data/train/tesstrain/data/kan_ft_gov1")
    start, base = start_files(out, "kan_ft_gov1", Path("tessdata"), "kan_ft_ofl4")
    assert start == Path("data/train/tesstrain/data/kan_ft_ofl4/kan_ft_gov1.lstm")
    assert base == Path("tessdata/kan_ft_ofl4.traineddata")
    assert parse("tesstune").start_model == "kan"
