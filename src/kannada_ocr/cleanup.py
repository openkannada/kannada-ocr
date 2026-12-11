# SPDX-FileCopyrightText: 2026 The Open Kannada Authors
# SPDX-License-Identifier: MIT OR Apache-2.0

"""Fixes OCR output where the text holds what no printed page can show."""

from __future__ import annotations

import re

ZERO_AS_ANUSVARA = re.compile("(?<=[\u0c85-\u0cb9\u0cbe-\u0ccc])[\u0ce60](?![\u0ce6-\u0cef0-9])")
"""A zero (U+0CE6 or 0) right after a Kannada vowel, consonant or vowel sign, read or typed
for the anusvara U+0C82."""

STRAY_ZWNJ = re.compile("(?<=\u0ccd)\u200c(?![\u0c95-\u0cb9])")
"""A ZWNJ after a Kannada virama and not before a consonant, where it changes nothing drawn."""


def anusvara_for_zero(text: str) -> str:
    """Puts the anusvara (U+0C82) where a zero follows a letter inside a word."""
    return ZERO_AS_ANUSVARA.sub("\u0c82", text)


def clean(text: str) -> str:
    """The text with zeros in Kannada words read as the anusvara and stray ZWNJs left out."""
    return STRAY_ZWNJ.sub("", anusvara_for_zero(text))
