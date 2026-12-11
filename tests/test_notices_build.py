# SPDX-FileCopyrightText: 2026 The Open Kannada Authors
# SPDX-License-Identifier: MIT OR Apache-2.0

import importlib.util
from pathlib import Path

SCRIPT = Path(__file__).resolve().parents[1] / "pilots" / "notices" / "build.py"
spec = importlib.util.spec_from_file_location("notices_build", SCRIPT)
build = importlib.util.module_from_spec(spec)
spec.loader.exec_module(build)

LISTING = """\
name                                 type              encoding         emb sub uni object ID
------------------------------------ ----------------- ---------------- --- --- --- ---------
AAAAAA+Nudi01e                       CID TrueType      Identity-H       yes yes yes      8  0
Nudi 01 e                            TrueType          WinAnsi          no  no  no      12  0
Times New Roman                      TrueType          WinAnsi          no  no  no      14  0
BRH Vijay                            Type 1            Custom           no  no  no      16  0
NirmalaUI                            TrueType          WinAnsi          no  no  no      61  0
"""


def test_only_legacy_fonts_left_out_of_the_file_count():
    assert build.unembedded_legacy(LISTING) == ["Nudi 01 e", "BRH Vijay"]


def test_a_page_with_every_font_embedded_passes():
    rows = LISTING.splitlines()[:3]
    assert build.unembedded_legacy("\n".join(rows)) == []
