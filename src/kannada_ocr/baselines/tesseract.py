# SPDX-FileCopyrightText: 2026 The Open Kannada Authors
# SPDX-License-Identifier: MIT OR Apache-2.0

"""Tesseract 5 with the `kan` model from tessdata_best, or a model fine-tuned from it.

A language written `kan_ft_ofl4+eng` reads each image twice, at the same time, and keeps the
English words of the second reading (`kannada_ocr.english`)."""

from __future__ import annotations

import hashlib
import os
import subprocess
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

from ..english import add_english

PAGE_SEGMENTATION = {"word": 8, "line": 7, "page": 3}
"""Mode 3 finds columns. Mode 4, used by the Lipi Gnani evaluation, reads straight across
2-column pages, which the references list column by column, but copes better with drop
capitals and ornaments in old print. Both are reported."""


class Tesseract:
    def __init__(self, tessdata: Path, lang: str = "kan", page_mode: int = 3) -> None:
        lang, plus, _ = lang.partition("+eng")
        self.english = bool(plus)
        self.workers = 1 if self.english else 2
        for needed in [lang, "eng"] if self.english else [lang]:
            if not (tessdata / f"{needed}.traineddata").exists():
                raise FileNotFoundError(f"{tessdata}/{needed}.traineddata is missing")
        self.tessdata = tessdata
        self.lang = lang
        self.page_mode = page_mode
        suffix = "" if page_mode == PAGE_SEGMENTATION["page"] else f"-psm{page_mode}"
        version = self.version()
        best = "-best" if lang == "kan" else ""
        self.name = f"tesseract-{version}-{lang}{best}{plus}{suffix}"
        model = hashlib.sha256((tessdata / f"{lang}.traineddata").read_bytes()).hexdigest()[:16]
        read = f"{lang}{plus} {model}"
        self.config = f"tesseract {version} {read} oem 1 psm {PAGE_SEGMENTATION} page {page_mode}"

    @staticmethod
    def version() -> str:
        out = subprocess.run(["tesseract", "--version"], capture_output=True, text=True).stdout
        return out.split()[1]

    def recognize(self, image: Path, level: str) -> str:
        if self.english:
            with ThreadPoolExecutor(2) as pool:
                langs = (self.lang, f"{self.lang}+eng")
                return add_english(*pool.map(lambda x: self._run(image, level, x, tsv=True), langs))
        return self._run(image, level, self.lang).replace("\f", "").strip()

    def _run(self, image: Path, level: str, lang: str, tsv: bool = False) -> str:
        env = {**os.environ, "OMP_THREAD_LIMIT": "1"}
        result = subprocess.run(
            [
                "tesseract",
                str(image),
                "stdout",
                "--tessdata-dir",
                str(self.tessdata),
                "-l",
                lang,
                "--oem",
                "1",
                "--psm",
                str(self.page_mode if level == "page" else PAGE_SEGMENTATION[level]),
                *(["-c", "tessedit_create_tsv=1"] if tsv else []),
            ],
            capture_output=True,
            text=True,
            env=env,
            check=False,
        )
        if result.returncode != 0:
            raise RuntimeError(f"tesseract failed on {image}: {result.stderr.strip()}")
        return result.stdout
