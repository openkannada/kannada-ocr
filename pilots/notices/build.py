# SPDX-FileCopyrightText: 2026 The Open Kannada Authors
# SPDX-License-Identifier: MIT OR Apache-2.0

"""Builds the notice pages: page PDFs, their Unicode text, clean renders and scan-like copies.

Usage: uv run python pilots/notices/build.py --kannadi BIN [--data data] [--pick]

BIN is the kannadi command-line tool. Files go under <data>/pilots/notices: pages/ID.pdf,
gt/ID.pdf.txt (kannadi's conversion, with ID.pdf.txt.report.tsv when anything was not clean),
clean/ID.png (300 dpi grayscale) and scan/ID.png (the `print` profile of kannada_ocr.degrade,
seeded by the page ID). Files already there are kept.

With --pick, the first 4 pages of every document in documents.tsv are split and converted
first, and pages.tsv is written again with the pages that qualify (see `qualifies`), at most
2 per document, those with the most Kannada first.
"""

from __future__ import annotations

import argparse
import csv
import json
import re
import subprocess
import zlib
from collections import defaultdict
from pathlib import Path

import numpy as np
from PIL import Image

from kannada_ocr.degrade import degrade, to_uint8

HERE = Path(__file__).resolve().parent
FIRST_PAGES = 4
PER_DOCUMENT = 2
MIN_KANNADA = 300
MIN_KANNADA_SHARE = 0.7
DPI = 300
LEGACY_FONT = re.compile(r"nudi|baraha|brh|akruti|shree|srilipi|kan-?eng", re.IGNORECASE)
"""Legacy Kannada font families. Without the font file a renderer draws their codes as Latin."""


def read_tsv(path: Path) -> list[dict[str, str]]:
    with path.open(encoding="utf-8", newline="") as f:
        return list(csv.DictReader(f, delimiter="\t"))


def missing_legacy_fonts(pdf: Path) -> list[str]:
    """Legacy Kannada fonts the page uses without embedding them."""
    rows = subprocess.run(["pdffonts", str(pdf)], capture_output=True, text=True, check=True)
    missing = []
    for row in rows.stdout.splitlines()[2:]:
        cells = row.split()
        if len(cells) >= 7 and cells[-5] == "no" and LEGACY_FONT.search(cells[0]):
            missing.append(cells[0])
    return missing


def kannada_counts(text: str) -> tuple[int, float]:
    kannada = sum("ಀ" <= c <= "೿" for c in text)
    latin = sum(c.isascii() and c.isalpha() for c in text)
    return kannada, kannada / (kannada + latin + 1)


def qualifies(root: Path, page: str) -> int:
    """The page's Kannada letter count if it is usable as ground truth, else 0: kannadi
    converted it with no report, it has enough Kannada, and its legacy fonts are embedded."""
    gt = root / "gt" / f"{page}.pdf.txt"
    if not gt.exists() or (root / "gt" / f"{page}.pdf.txt.report.tsv").exists():
        return 0
    kannada, share = kannada_counts(gt.read_text(encoding="utf-8"))
    if kannada < MIN_KANNADA or share < MIN_KANNADA_SHARE:
        return 0
    return 0 if missing_legacy_fonts(root / "pages" / f"{page}.pdf") else kannada


def split(root: Path, doc: str, first: int, last: int) -> None:
    (root / "pages").mkdir(parents=True, exist_ok=True)
    if all((root / "pages" / f"{doc}-p{n}.pdf").exists() for n in range(first, last + 1)):
        return
    pattern = str(root / "pages" / f"{doc}-p%d.pdf")
    pdf = str(root / "pdf" / f"{doc}.pdf")
    subprocess.run(["pdfseparate", "-f", str(first), "-l", str(last), pdf, pattern], check=True)


def page_count(pdf: Path) -> int:
    """The number of pages, or 0 if Poppler cannot read the file."""
    info = subprocess.run(["pdfinfo", str(pdf)], capture_output=True, text=True, check=False)
    found = re.search(r"^Pages:\s+(\d+)", info.stdout, re.MULTILINE)
    return int(found.group(1)) if found else 0


def convert(root: Path, kannadi: str, pages: list[str]) -> None:
    todo = [
        str(root / "pages" / f"{p}.pdf")
        for p in pages
        if not (root / "gt" / f"{p}.pdf.txt").exists()
    ]
    if todo:
        (root / "gt").mkdir(exist_ok=True)
        subprocess.run([kannadi, "to-unicode", "--out", str(root / "gt"), *todo], check=False)


def render(root: Path, page: str) -> None:
    clean, scan = root / "clean" / f"{page}.png", root / "scan" / f"{page}.png"
    clean.parent.mkdir(exist_ok=True)
    scan.parent.mkdir(exist_ok=True)
    if not clean.exists():
        stem = str(clean.with_suffix(""))
        pdf = str(root / "pages" / f"{page}.pdf")
        subprocess.run(
            ["pdftoppm", "-r", str(DPI), "-gray", "-png", "-singlefile", pdf, stem], check=True
        )
    if not scan.exists():
        rng = np.random.default_rng(zlib.crc32(page.encode()))
        ink = 1.0 - np.asarray(Image.open(clean).convert("L"), dtype=np.float32) / 255.0
        image, params = degrade(ink, "print", rng)
        Image.fromarray(to_uint8(image)).save(scan)
        scan.with_suffix(".json").write_text(json.dumps(params), encoding="utf-8")


def pick(root: Path, kannadi: str) -> list[dict[str, str]]:
    candidates = []
    for doc in read_tsv(HERE / "documents.tsv"):
        last = min(FIRST_PAGES, page_count(root / "pdf" / f"{doc['doc']}.pdf"))
        if not last:
            continue
        split(root, doc["doc"], 1, last)
        candidates += [f"{doc['doc']}-p{n}" for n in range(1, last + 1)]
    convert(root, kannadi, candidates)
    per_doc = defaultdict(list)
    for page in candidates:
        if kannada := qualifies(root, page):
            per_doc[page.rsplit("-p", 1)[0]].append((kannada, page))
    rows = []
    for doc in per_doc:
        for kannada, page in sorted(per_doc[doc], key=lambda x: -x[0])[:PER_DOCUMENT]:
            rows.append({"page": page, "doc": doc, "kannada": str(kannada)})
    return rows


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--kannadi", required=True)
    parser.add_argument("--data", type=Path, default=Path("data"))
    parser.add_argument("--pick", action="store_true")
    args = parser.parse_args()
    root = args.data / "pilots" / "notices"
    if args.pick:
        rows = pick(root, args.kannadi)
        with (HERE / "pages.tsv").open("w", encoding="utf-8", newline="") as f:
            writer = csv.DictWriter(
                f, ["page", "doc", "kannada"], delimiter="\t", lineterminator="\n"
            )
            writer.writeheader()
            writer.writerows(rows)
    pages = [row["page"] for row in read_tsv(HERE / "pages.tsv")]
    for page in pages:
        doc, n = page.rsplit("-p", 1)
        split(root, doc, int(n), int(n))
    convert(root, args.kannadi, pages)
    for page in pages:
        render(root, page)
    print(f"{len(pages)} pages under {root}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
