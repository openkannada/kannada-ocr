# SPDX-FileCopyrightText: 2026 The Open Kannada Authors
# SPDX-License-Identifier: MIT OR Apache-2.0

import shutil
from threading import Barrier

import pytest
from test_tesstsv import HEAD

from kannada_ocr.baselines.tesseract import Tesseract


def test_missing_model_is_reported(tmp_path):
    with pytest.raises(FileNotFoundError):
        Tesseract(tmp_path)


@pytest.mark.skipif(shutil.which("tesseract") is None, reason="tesseract is not installed")
def test_page_mode_is_named_unless_default(tmp_path):
    (tmp_path / "kan.traineddata").write_bytes(b"")
    assert not Tesseract(tmp_path).name.endswith("psm3")
    assert Tesseract(tmp_path, page_mode=4).name.endswith("-best-psm4")


@pytest.mark.skipif(shutil.which("tesseract") is None, reason="tesseract is not installed")
def test_a_fine_tuned_model_is_named_by_its_language(tmp_path):
    (tmp_path / "kan_ft.traineddata").write_bytes(b"")
    assert Tesseract(tmp_path, lang="kan_ft").name.endswith("-kan_ft")


@pytest.mark.skipif(shutil.which("tesseract") is None, reason="tesseract is not installed")
def test_cli_model_names_pick_language_and_page_mode(tmp_path):
    from kannada_ocr.cli import _recognizer

    (tmp_path / "tessdata").mkdir()
    (tmp_path / "tessdata" / "kan_ft.traineddata").write_bytes(b"")
    recognizer = _recognizer("tesseract-psm4@kan_ft", tmp_path)
    assert (recognizer.lang, recognizer.page_mode) == ("kan_ft", 4)


@pytest.mark.skipif(shutil.which("tesseract") is None, reason="tesseract is not installed")
def test_reading_english_too_needs_the_english_model_and_is_named(tmp_path, monkeypatch):
    (tmp_path / "kan_ft.traineddata").write_bytes(b"")
    with pytest.raises(FileNotFoundError, match="eng"):
        Tesseract(tmp_path, lang="kan_ft+eng")
    (tmp_path / "eng.traineddata").write_bytes(b"")
    reader = Tesseract(tmp_path, lang="kan_ft+eng")
    assert (reader.lang, reader.name.endswith("-kan_ft+eng")) == ("kan_ft", True)
    assert (reader.workers, Tesseract(tmp_path, lang="kan_ft").workers) == (1, 2)
    asked = []
    both_running = Barrier(2, timeout=5)

    def run(image, level, lang, tsv):
        both_running.wait()
        asked.append((lang, tsv))
        return HEAD

    monkeypatch.setattr(reader, "_run", run)
    assert reader.recognize(tmp_path / "page.png", "page") == ""
    assert sorted(asked) == [("kan_ft", True), ("kan_ft+eng", True)]
