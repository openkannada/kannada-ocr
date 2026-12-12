# SPDX-FileCopyrightText: 2026 The Open Kannada Authors
# SPDX-License-Identifier: MIT OR Apache-2.0

"""Scores the notice OCR against kannadi's conversion of the same pages.

Usage: uv run python pilots/notices/score.py [--data data] [--pilot notices] [--model NAME ...]

Each reference line with at least 6 Kannada letters is matched to the closest stretch of
its page's OCR, Kannada words only, and scored by kocr-text. Every run is scored as
Tesseract wrote it and after `kannada_ocr.cleanup.clean`. Writes results/scores.json and
results/scores.md.
"""

from __future__ import annotations

import argparse
import collections
import csv
import json
import random
import unicodedata
from pathlib import Path

from rapidfuzz.distance import Levenshtein

from kannada_ocr import text
from kannada_ocr.cleanup import clean
from kannada_ocr.linematch import closest_stretch, project

HERE = Path(__file__).resolve().parent
MIN_LETTERS = 6
RESAMPLES = 2000
VARIANTS = ("clean", "scan")
VOWELS = {"A", "AA", "I", "II", "U", "UU", "E", "EE", "AI", "O", "OO", "AU"}
JOINERS = {0x200C: None, 0x200D: None}
"""The scorer leaves joiners out (rule S2 of the normalization profile), so matching and the
error classes do too."""


def char_class(c: str) -> str:
    if c == " ":
        return "space"
    if not "\u0c80" <= c <= "\u0cff":
        return "digit" if c.isdigit() else "other"
    name = unicodedata.name(c, "")
    for word, label in (
        ("DIGIT", "digit"),
        ("VOWEL SIGN", "vowel sign"),
        ("LENGTH MARK", "vowel sign"),
        ("VIRAMA", "virama"),
        ("NUKTA", "nukta"),
        ("ANUSVARA", "anusvara or visarga"),
        ("VISARGA", "anusvara or visarga"),
    ):
        if word in name:
            return label
    letter = name.removeprefix("KANNADA LETTER ")
    return "vowel" if letter in VOWELS or "VOCALIC" in name else "consonant"


def lines_of(root: Path, page: str) -> list[str]:
    gt = (root / "gt" / f"{page}.pdf.txt").read_text(encoding="utf-8").splitlines()
    lines = [project(line, "kn") for line in gt]
    return [line for line in lines if sum("\u0c80" <= c <= "\u0cff" for c in line) >= MIN_LETTERS]


def run(root: Path, pages: list[str], refs: dict[str, list[str]], path: str, fix: bool) -> dict:
    ids, hyps = [], []
    for page in pages:
        ocr = root / "ocr" / path / f"{page}.txt"
        if not ocr.exists():
            raise SystemExit(f"{ocr} is missing; run ocr.py first")
        hyp = ocr.read_text(encoding="utf-8")
        lines = [project(line, "kn") for line in (clean(hyp) if fix else hyp).splitlines()]
        hyp_page = " ".join(text.normalize([line for line in lines if line])).translate(JOINERS)
        for i, line in enumerate(refs[page]):
            ids.append(f"{page}:{i}")
            hyps.append(closest_stretch(line.translate(JOINERS), hyp_page))
    flat = [line for page in pages for line in refs[page]]
    hyps = text.normalize(hyps)
    result = text.score(list(zip(ids, flat, hyps, strict=True)))
    classes, subs = collections.Counter(), collections.Counter()
    for r, h in zip(flat, hyps, strict=True):
        r, h = r.translate(JOINERS), h.translate(JOINERS)
        for op in Levenshtein.editops(r, h):
            if op.tag == "insert":
                classes[f"insert {char_class(h[op.dest_pos])}"] += 1
            elif op.tag == "delete":
                classes[f"delete {char_class(r[op.src_pos])}"] += 1
            else:
                classes[f"replace {char_class(r[op.src_pos])}"] += 1
                subs[f"{r[op.src_pos]}>{h[op.dest_pos]}"] += 1
    by_doc = collections.defaultdict(lambda: [0, 0])
    for item in result["items"]:
        doc = item["id"].rsplit("-p", 1)[0]
        by_doc[doc][0] += item["char_edits"]
        by_doc[doc][1] += item["ref_chars"]
    summary = result["summary"]
    return {
        "lines": summary["items"],
        "cer": summary["cer"],
        "wer": summary["wer"],
        "aer": summary["aer"],
        "classes": dict(classes.most_common()),
        "substitutions": dict(subs.most_common(30)),
        "documents": {doc: e for doc, e in by_doc.items()},
    }


def interval(a: dict, b: dict) -> tuple[float, float]:
    """95% interval of CER a minus CER b, resampling documents."""
    docs = sorted(a["documents"])
    rng = random.Random(0)
    diffs = []
    for _ in range(RESAMPLES):
        sample = [rng.choice(docs) for _ in docs]
        n = sum(a["documents"][d][1] for d in sample)
        diffs.append(sum(a["documents"][d][0] - b["documents"][d][0] for d in sample) / n)
    diffs.sort()
    return diffs[int(0.025 * RESAMPLES)], diffs[int(0.975 * RESAMPLES) - 1]


def differences(report: dict, models: list[str], variants: list[str]) -> dict:
    """CER of each model minus the next one's, with its interval, per variant and cleanup."""
    found = {}
    for before, after in zip(models, models[1:], strict=False):
        for variant in variants:
            for fix in ("", "+cleanup"):
                a, b = report[f"{variant}/{before}{fix}"], report[f"{variant}/{after}{fix}"]
                name = f"`{before}` minus `{after}`, {variant}{fix}"
                found[name] = (*interval(a, b), a["cer"] - b["cer"])
    return found


def markdown(report: dict, pages: int, docs: int) -> str:
    lines = next(iter(report.values()))["lines"]
    rows = [
        f"{pages} pages from {docs} documents, {lines} reference lines.",
        "",
        "| Images | Model | Cleanup | CER | WER | Akshara error rate |",
        "|---|---|---|---|---|---|",
    ]
    for key, r in report.items():
        if "/" not in key:
            continue
        variant, model = key.split("/")
        model, _, fix = model.partition("+")
        cells = (
            variant,
            model,
            "yes" if fix else "no",
            *(f"{100 * r[k]:.2f}%" for k in ("cer", "wer", "aer")),
        )
        rows.append("| " + " | ".join(cells) + " |")
    rows += ["", "Differences in CER points, 95% interval from resampling documents:", ""]
    for key, (low, high, diff) in report["differences"].items():
        rows.append(f"- {key}: {100 * diff:+.2f} ({100 * low:+.2f} to {100 * high:+.2f})")
    return "\n".join(rows) + "\n"


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--data", type=Path, default=Path("data"))
    parser.add_argument(
        "--pilot", default="notices", help="pilot folder: notices, or scans for real scans"
    )
    parser.add_argument(
        "--model",
        action="append",
        help="models to score, repeatable; each is compared with the one before it; "
        "kan and kan_ft_ofl4 by default",
    )
    args = parser.parse_args()
    models = args.model or ["kan", "kan_ft_ofl4"]
    root = args.data / "pilots" / args.pilot
    here = HERE.parent / args.pilot
    variants = [v for v in VARIANTS if (root / v).is_dir()]
    if not variants:
        raise SystemExit(f"no page images under {root}; run the pilot's build.py first")
    with (here / "pages.tsv").open(encoding="utf-8", newline="") as f:
        pages = [row["page"] for row in csv.DictReader(f, delimiter="\t")]
    refs = {page: text.normalize(lines_of(root, page)) for page in pages}
    report: dict = {}
    for variant in variants:
        for model in models:
            for fix in (False, True):
                key = f"{variant}/{model}" + ("+cleanup" if fix else "")
                report[key] = run(root, pages, refs, f"{variant}/{model}", fix)
                print(key, {k: round(report[key][k], 4) for k in ("cer", "wer", "aer")})
    report["differences"] = differences(report, models, variants)
    out = here / "results"
    out.mkdir(exist_ok=True)
    (out / "scores.json").write_text(
        json.dumps(report, ensure_ascii=False, indent=1) + "\n", encoding="utf-8"
    )
    docs = len({page.rsplit("-p", 1)[0] for page in pages})
    (out / "scores.md").write_text(markdown(report, len(pages), docs), encoding="utf-8")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
