# SPDX-FileCopyrightText: 2026 The Open Kannada Authors
# SPDX-License-Identifier: MIT OR Apache-2.0

"""English words for a Kannada reading of a page.

A Kannada model has no Latin letters, so it reads "Intelligent" as digits and stray signs.
Tesseract's own `kan+eng` reads English but also turns some Kannada words into English ones.
So the page is read both ways, and an English word replaces what the Kannada model read in the
same place only when it is long enough, Tesseract is sure of it, and the Kannada model did not
read Kannada letters there. A sure English word where the Kannada model read nothing goes into
its line. Everything else stays as the Kannada model read it.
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
CODE = re.compile(r"\(?[A-Z][-/.]?\d{2,}[,.;)]*")
"""A letter and a number, such as P-39646."""
NUMBER = re.compile(r"\W*\d[\d\W]*")


def add_english(kannada_tsv: str, both_tsv: str) -> str:
    """The text of `kannada_tsv` with the sure English words of `both_tsv` in their places."""
    kannada = words(kannada_tsv)
    real = [w for w in kannada if _is_kannada(w)]
    numbers = [w for w in kannada if NUMBER.fullmatch(w.text)]
    english = [
        w
        for w in _english(words(both_tsv))
        if not any(_overlap(k, w) > MIN_OVERLAP for k in real) and not _is_number(w, numbers)
    ]
    placed: set[Word] = set()
    lines: list[tuple[tuple[int, int, int], list[Word]]] = []
    for key, line in groupby(kannada, lambda w: w.line):
        out: list[Word] = []
        for word in line:
            here = [e for e in english if _overlap(word, e) > MIN_OVERLAP]
            out += [e for e in here if e not in placed] if here else [word]
            placed.update(here)
        lines.append((key, out))
    for word in english:
        if word not in placed:
            _insert(word, [line for _, line in lines if line])
    return "\n\n".join(
        "\n".join(" ".join(w.text for w in line) for _, line in par)
        for _, par in groupby(((k, line) for k, line in lines if line), lambda x: x[0][:2])
    )


def _english(both: list[Word]) -> list[Word]:
    """The sure English words, and the signs and numbers between 2 of them, as in "A & B"."""
    sure = [_is_english(w) for w in both]
    between = [
        0 < i < len(both) - 1
        and sure[i - 1]
        and sure[i + 1]
        and both[i - 1].line == word.line == both[i + 1].line
        and word.conf >= MIN_CONF
        and not KANNADA.search(word.text)
        for i, word in enumerate(both)
    ]
    return [w for w, a, b in zip(both, sure, between, strict=True) if a or b]


def _insert(word: Word, lines: list[list[Word]]) -> None:
    """Puts `word` into the nearest line at its height, if there is one."""
    beside = []
    for line in lines:
        top, bottom = min(w.top for w in line), max(w.bottom for w in line)
        shared = min(bottom, word.bottom) - max(top, word.top)
        if shared > min(bottom - top, word.bottom - word.top) / 2:
            left, right = min(w.left for w in line), max(w.right for w in line)
            beside.append((max(0, left - word.right, word.left - right), -shared, line))
    if beside:
        _, _, line = min(beside, key=lambda x: x[:2])
        after = (i for i, w in enumerate(line) if w.left > word.left)
        line.insert(next(after, len(line)), word)


def _is_english(word: Word) -> bool:
    return (
        word.conf >= MIN_CONF
        and (len(LATIN.findall(word.text)) >= MIN_LETTERS or bool(CODE.fullmatch(word.text)))
        and not KANNADA.search(word.text)
    )


def _is_kannada(word: Word) -> bool:
    return len(KANNADA_LETTER.findall(word.text)) > len(word.text) / 2


def _is_number(word: Word, numbers: list[Word]) -> bool:
    """Whether a code such as Z019 is a number that the Kannada model read more surely: 2019."""
    return bool(CODE.fullmatch(word.text)) and any(
        n.conf > word.conf and _overlap(n, word) > MIN_OVERLAP for n in numbers
    )


def _overlap(a: Word, b: Word) -> float:
    """The shared area, as a share of the smaller box."""
    width = min(a.right, b.right) - max(a.left, b.left)
    height = min(a.bottom, b.bottom) - max(a.top, b.top)
    if width <= 0 or height <= 0:
        return 0.0
    return width * height / min(_area(a), _area(b))


def _area(w: Word) -> int:
    return (w.right - w.left) * (w.bottom - w.top)
