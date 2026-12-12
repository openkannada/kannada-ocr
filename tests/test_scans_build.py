# SPDX-FileCopyrightText: 2026 The Open Kannada Authors
# SPDX-License-Identifier: MIT OR Apache-2.0

import importlib.util
from pathlib import Path

SCRIPT = Path(__file__).resolve().parents[1] / "pilots" / "scans" / "build.py"
spec = importlib.util.spec_from_file_location("scans_build", SCRIPT)
build = importlib.util.module_from_spec(spec)
spec.loader.exec_module(build)


def test_well_formed_lines_are_not_broken():
    for line in ("ಜಿಲ್ಲಾ ಆರೋಗ್ಯ ಕಾಂಗ್ರೆಸ್", "ಕೆ.ಎಸ್. ರಾಮ್.", "ಎಸ್ಜಿಎಸ್ಆರ್ವೈ", "ಜ಼ಿಲ್ಲೆ ಸಂಖ್ಯೆ: 12", "ಕೇಂದ್ರ ಸರ್ಕಾರ"):
        assert not build.broken(line), line


def test_lines_with_a_broken_syllable_are_found():
    assert build.broken("ಲಿಂಕ್ನ್ನ್ನು ಾ")  # a vowel sign that starts a word
    assert build.broken("ಕಾೆ ಮನೆ")  # 2 vowel signs in a row
    assert build.broken("ಕ್ಾ")  # a virama before a vowel sign
    assert build.broken("ಕ್್")  # 2 viramas


def test_a_virama_before_a_vowel_letter_spells_an_abbreviation():
    assert not build.broken("ಕರ್ನಾಟಕ ಗ್ರಾಮ ಕಾಯ್ದೆ (ಹೆಚ್ಒಎ)")


def test_references_are_per_page_without_repeats_or_broken_lines():
    rows = [
        {"kind": "same-notice", "scan_id": "s1", "page": 1, "truth": "ಜಿಲ್ಲಾ ಆರೋಗ್ಯ"},
        {"kind": "same-notice", "scan_id": "s1", "page": 1, "truth": "ಜಿಲ್ಲಾ ಆರೋಗ್ಯ"},
        {"kind": "same-notice", "scan_id": "s1", "page": 2, "truth": "ಕ್ಾ ಸಾಲು"},
        {"kind": "shared-line", "scan_id": "s2", "page": 3, "truth": "ರಾಷ್ಟ್ರೀಯ ಅಭಿಯಾನ"},
        {"kind": "other", "scan_id": "s3", "page": 1, "truth": "ಬೇರೆ ಸಾಲು"},
    ]
    assert build.references(rows) == {
        "s1-p1": ["ಜಿಲ್ಲಾ ಆರೋಗ್ಯ"],
        "s2-p3": ["ರಾಷ್ಟ್ರೀಯ ಅಭಿಯಾನ"],
    }


def test_wayback_urls_point_at_the_archived_file():
    viewer = "https://web.archive.org/web/20250219114142/https://kla.kar.nic.in/a.pdf"
    raw = "https://web.archive.org/web/20250219114142id_/https://kla.kar.nic.in/a.pdf"
    assert build.raw_wayback(viewer) == raw
    assert build.raw_wayback(raw) == raw
    assert build.raw_wayback("https://cdn.s3waas.gov.in/a.pdf") == "https://cdn.s3waas.gov.in/a.pdf"
    assert build.raw_wayback("") == ""


def test_lines_seen_in_training_are_left_out():
    rows = [
        {
            "kind": "shared-line",
            "scan_id": "s1",
            "page": 1,
            "truth": "ಜಿಲ್ಲಾ ಆರೋಗ್ಯ ಮತ್ತು ಕುಟುಂಬ ಕಲ್ಯಾಣ ಇಲಾಖೆ",
        },
        {"kind": "shared-line", "scan_id": "s1", "page": 1, "truth": "ರಾಷ್ಟ್ರೀಯ ಗ್ರಾಮೀಣ ಉದ್ಯೋಗ ಖಾತರಿ ಯೋಜನೆ"},
    ]
    seen = build.shingles("ಮಾನ್ಯ ಜಿಲ್ಲಾ ಆರೋಗ್ಯ ಮತ್ತು ಕುಟುಂಬ ಕಲ್ಯಾಣ ಅಧಿಕಾರಿಗಳು")
    assert build.references(rows, seen) == {"s1-p1": ["ರಾಷ್ಟ್ರೀಯ ಗ್ರಾಮೀಣ ಉದ್ಯೋಗ ಖಾತರಿ ಯೋಜನೆ"]}
