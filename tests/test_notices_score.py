# SPDX-FileCopyrightText: 2026 The Open Kannada Authors
# SPDX-License-Identifier: MIT OR Apache-2.0

import importlib.util
from pathlib import Path

SCRIPT = Path(__file__).resolve().parents[1] / "pilots" / "notices" / "score.py"
spec = importlib.util.spec_from_file_location("notices_score", SCRIPT)
score = importlib.util.module_from_spec(spec)
spec.loader.exec_module(score)


def run(edits: dict[str, int]) -> dict:
    documents = {doc: [e, 100] for doc, e in edits.items()}
    cer = sum(edits.values()) / (100 * len(edits))
    return {"lines": 7, "cer": cer, "wer": 0.1, "aer": 0.1, "documents": documents}


def report() -> dict:
    found = {}
    for model, edits in (
        ("a", {"d1": 6, "d2": 4}),
        ("b", {"d1": 4, "d2": 2}),
        ("c", {"d1": 2, "d2": 2}),
    ):
        found[f"scan/{model}"] = found[f"scan/{model}+cleanup"] = run(edits)
    return found


def test_each_model_is_compared_with_the_one_before_it():
    found = score.differences(report(), ["a", "b", "c"], ["scan"])
    assert sorted(found) == sorted(
        [
            "`a` minus `b`, scan",
            "`a` minus `b`, scan+cleanup",
            "`b` minus `c`, scan",
            "`b` minus `c`, scan+cleanup",
        ]
    )
    low, high, diff = found["`a` minus `b`, scan"]
    assert round(diff, 4) == 0.02
    assert low - 1e-9 <= diff <= high + 1e-9


def test_markdown_counts_reference_lines():
    found = report()
    found["differences"] = score.differences(found, ["a", "b"], ["scan"])
    text = score.markdown(found, pages=3, docs=2)
    assert text.startswith("3 pages from 2 documents, 7 reference lines.")
    assert "| scan | b | yes | 3.00% |" in text
