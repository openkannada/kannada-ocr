# SPDX-FileCopyrightText: 2026 The Open Kannada Authors
# SPDX-License-Identifier: MIT OR Apache-2.0

import pytest

from kannada_ocr import cli
from kannada_ocr.baselines import tesseract


class Reader:
    def __init__(self, *args, **kwargs):
        pass

    def recognize(self, image, level):
        return f"text of {image.stem}"


def read(monkeypatch, *images):
    monkeypatch.setattr(tesseract, "Tesseract", Reader)
    args = cli.build_parser().parse_args(["read", *map(str, images)])
    args.func(args)


def test_a_missing_image_is_named_before_anything_is_read(monkeypatch, tmp_path, capsys):
    (tmp_path / "a.png").touch()
    with pytest.raises(SystemExit, match=r"b\.png: no such file"):
        read(monkeypatch, tmp_path / "a.png", tmp_path / "b.png")
    assert capsys.readouterr().out == ""


def test_several_images_are_each_named(monkeypatch, tmp_path, capsys):
    a, b = tmp_path / "a.png", tmp_path / "b.png"
    a.touch()
    b.touch()
    read(monkeypatch, a, b)
    assert capsys.readouterr().out == f"== {a}\ntext of a\n== {b}\ntext of b\n"
    read(monkeypatch, a)
    assert capsys.readouterr().out == "text of a\n"
