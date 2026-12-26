# SPDX-FileCopyrightText: 2026 The Open Kannada Authors
# SPDX-License-Identifier: MIT OR Apache-2.0

"""English words for a Kannada reading of a page.

A Kannada model has no Latin letters, so it reads "Intelligent" as digits and stray signs.
Tesseract's own `kan+eng` reads English but also turns some Kannada words into English ones.
So the page is read both ways, and an English word replaces what the Kannada model read in the
same place only when it is long enough, Tesseract is sure of it, and the Kannada model did not
read Kannada letters there. Everything else stays as the Kannada model read it.
"""

from __future__ import annotations

import re
from itertools import groupby

from .tesstsv import Word, words

MIN_LETTERS = 2
MIN_CONF = 80
"""Chosen on the dev split: at 60, some Kannada words of old books turn into English."""
MIN_OVERLAP = 0.5

LATIN = re.compile(r"[A-Za-z]")
KANNADA = re.compile(r"[\u0c80-\u0cff]")
KANNADA_LETTER = re.compile(r"[\u0c80-\u0ce5\u0cf1-\u0cf3]")
"""Without the digits, which is how a Kannada model reads most English."""


def add_english(kannada_tsv: str, both_tsv: str) -> str:
    """The text of `kannada_tsv` with the sure English words of `both_tsv` in their places."""
    kannada = words(kannada_tsv)
    real = [w for w in kannada if _is_kannada(w)]
    english = [
        w
        for w in words(both_tsv)
        if _is_english(w) and not any(_overlap(k, w) > MIN_OVERLAP for k in real)
    ]
    placed: set[Word] = set()
    out: list[tuple[tuple[int, int, int], str]] = []
    for word in kannada:
        here = [e for e in english if _overlap(word, e) > MIN_OVERLAP]
        if not here:
            out.append((word.line, word.text))
        for e in here:
            if e not in placed:
                placed.add(e)
                out.append((word.line, e.text))
    return "\n\n".join(
        "\n".join(" ".join(text for _, text in line) for _, line in groupby(par, lambda w: w[0]))
        for _, par in groupby(out, lambda w: w[0][:2])
    )


def _is_english(word: Word) -> bool:
    return (
        word.conf >= MIN_CONF
        and len(LATIN.findall(word.text)) >= MIN_LETTERS
        and not KANNADA.search(word.text)
    )


def _is_kannada(word: Word) -> bool:
    return len(KANNADA_LETTER.findall(word.text)) > len(word.text) / 2


def _overlap(a: Word, b: Word) -> float:
    """The shared area, as a share of the smaller box."""
    width = min(a.right, b.right) - max(a.left, b.left)
    height = min(a.bottom, b.bottom) - max(a.top, b.top)
    if width <= 0 or height <= 0:
        return 0.0
    return width * height / min(_area(a), _area(b))


def _area(w: Word) -> int:
    return (w.right - w.left) * (w.bottom - w.top)
