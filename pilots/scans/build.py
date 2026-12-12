# SPDX-FileCopyrightText: 2026 The Open Kannada Authors
# SPDX-License-Identifier: MIT OR Apache-2.0

"""Builds the real-scan pages: scanned government notices with reference lines from a clean
copy of the same notice.

Usage: uv run python pilots/scans/build.py --truth FILE [--data data] [--pick]
       [--held-out-from TSV ...]

FILE is a JSON-lines file of aligned lines, each with `kind`, `scan_id`, `scan_url`,
`scan_archive`, `page` and `truth`. With --pick, scans.tsv and pages.tsv are written again from
it: every scan of kind `same-notice` or `shared-line`, and its pages that have reference lines.
Then each scan PDF is fetched and checked against scans.tsv, each page is rendered at 300 dpi in
grayscale to <data>/pilots/scans/scan/<page>.png, and its reference lines go to
<data>/pilots/scans/gt/<page>.pdf.txt. Files already there are kept. With --held-out-from,
reference lines that share 20 characters with any training line are dropped, since notices
repeat template sentences.
"""

from __future__ import annotations

import argparse
import csv
import hashlib
import json
import re
import subprocess
from collections import defaultdict
from pathlib import Path

from kannada_ocr import text
from kannada_ocr.corpus import read_lines, shingles
from kannada_ocr.http import Client

HERE = Path(__file__).resolve().parent
KINDS = ("same-notice", "shared-line")
DPI = 300
WAYBACK = "https://web.archive.org/web/2id_/"
WAYBACK_URL = re.compile(r"(https?://web\.archive\.org/web/[0-9]+(?:id_)?)/(.+)")
BROKEN = re.compile(
    r"(?:^|\s)[\u0cbc-\u0cd6\u0c82\u0c83]"  # a sign that starts a word
    r"|[\u0cbe-\u0ccc][\u0cbc\u0cbe-\u0ccd]"  # a vowel sign, then another sign or a virama
    r"|\u0ccd[\u0cbc-\u0ccd]"  # a virama, then a sign or another virama
)
"""A syllable that the clean copy's conversion broke."""


def broken(line: str) -> bool:
    return bool(BROKEN.search(line))


def read_tsv(path: Path) -> list[dict[str, str]]:
    with path.open(encoding="utf-8", newline="") as f:
        return list(csv.DictReader(f, delimiter="\t"))


def write_tsv(path: Path, names: list[str], rows: list[dict]) -> None:
    with path.open("w", encoding="utf-8", newline="") as f:
        writer = csv.DictWriter(f, names, delimiter="\t", lineterminator="\n")
        writer.writeheader()
        writer.writerows(rows)


def training_shingles(paths: list[Path]) -> set[str]:
    found: set[str] = set()
    for path in paths:
        lines = [line for _, line in read_lines(path)]
        for i in range(0, len(lines), 50_000):
            for line in text.normalize(lines[i : i + 50_000]):
                found |= shingles(line)
    return found


def references(rows: list[dict], seen: set[str] = frozenset()) -> dict[str, list[str]]:
    """Reference lines per page, in file order, without repeats, broken lines or lines that
    share a stretch with `seen`, the training text's shingles."""
    pages: dict[str, list[str]] = defaultdict(list)
    normalized = text.normalize([" ".join(row["truth"].split()) for row in rows]) if seen else []
    for i, row in enumerate(rows):
        if row["kind"] not in KINDS or broken(row["truth"]):
            continue
        if seen and shingles(normalized[i]) & seen:
            continue
        page = f"{row['scan_id']}-p{row['page']}"
        if row["truth"] not in pages[page]:
            pages[page].append(row["truth"])
    return dict(pages)


def raw_wayback(url: str) -> str:
    """A Wayback Machine URL for the archived file itself, without the viewer page around it."""
    match = WAYBACK_URL.match(url)
    return f"{match[1]}id_/{match[2]}" if match and not match[1].endswith("id_") else url


def fetch(client: Client, scan: dict[str, str], dest: Path) -> str:
    """Downloads the scan from its archive copy, else its URL, else the Wayback Machine's
    latest copy, keeping only a PDF; returns the URL that worked."""
    tried = []
    candidates = [raw_wayback(scan["archive"]), scan["url"], WAYBACK + scan["url"]]
    for url in dict.fromkeys(candidates):
        if not url:
            continue
        try:
            client.download(url, dest)
        except Exception as error:  # noqa: BLE001
            tried.append(f"{url}: {error}")
            continue
        if dest.read_bytes()[:5] == b"%PDF-":
            return url
        dest.unlink()
        tried.append(f"{url}: not a PDF")
    raise RuntimeError("; ".join(tried))


def sha256_file(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--truth", type=Path, required=True)
    parser.add_argument("--data", type=Path, default=Path("data"))
    parser.add_argument("--pick", action="store_true")
    parser.add_argument(
        "--held-out-from",
        type=Path,
        nargs="*",
        default=[],
        help="training line files; reference lines sharing 20 characters with them are dropped",
    )
    args = parser.parse_args()
    root = args.data / "pilots" / "scans"
    rows = [json.loads(line) for line in args.truth.read_text(encoding="utf-8").splitlines()]
    refs = references(rows, training_shingles(args.held_out_from))
    client = Client(
        cache_dir=args.data / "cache" / "http", log_path=args.data / "sources" / "requests.jsonl"
    )
    if args.pick:
        scans: dict[str, dict] = {}
        for row in rows:
            if row["kind"] in KINDS:
                archive = row["scan_archive"] if row["scan_archive"] != row["scan_url"] else ""
                scans.setdefault(
                    row["scan_id"],
                    {"scan": row["scan_id"], "kind": row["kind"], "url": row["scan_url"],
                     "archive": archive, "sha256": ""},
                )  # fmt: skip
        for scan in scans.values():
            pdf = root / "pdf" / f"{scan['scan']}.pdf"
            pdf.parent.mkdir(parents=True, exist_ok=True)
            try:
                if not pdf.exists():
                    fetch(client, scan, pdf)
                scan["sha256"] = sha256_file(pdf)
            except RuntimeError as error:
                print(f"{scan['scan']}: not fetched ({error})")
        kept = [s for s in scans.values() if s["sha256"]]
        write_tsv(HERE / "scans.tsv", ["scan", "kind", "url", "archive", "sha256"], kept)
        ids = {s["scan"] for s in kept}
        pages = [
            {"page": page, "scan": page.rsplit("-p", 1)[0], "lines": len(lines)}
            for page, lines in sorted(refs.items())
            if page.rsplit("-p", 1)[0] in ids
        ]
        write_tsv(HERE / "pages.tsv", ["page", "scan", "lines"], pages)
    scans_by_id = {s["scan"]: s for s in read_tsv(HERE / "scans.tsv")}
    for row in read_tsv(HERE / "pages.tsv"):
        scan = scans_by_id[row["scan"]]
        pdf = root / "pdf" / f"{scan['scan']}.pdf"
        if not pdf.exists():
            fetch(client, scan, pdf)
        if sha256_file(pdf) != scan["sha256"]:
            print(f"{scan['scan']}: checksum differs from scans.tsv")
        number = int(row["page"].rsplit("-p", 1)[1])
        image = root / "scan" / f"{row['page']}.png"
        if not image.exists():
            image.parent.mkdir(parents=True, exist_ok=True)
            subprocess.run(
                ["pdftoppm", "-r", str(DPI), "-gray", "-png", "-singlefile",
                 "-f", str(number), "-l", str(number), str(pdf), str(image.with_suffix(""))],
                check=True,
            )  # fmt: skip
        gt = root / "gt" / f"{row['page']}.pdf.txt"
        gt.parent.mkdir(parents=True, exist_ok=True)
        gt.write_text("\n".join(refs[row["page"]]) + "\n", encoding="utf-8")
    print(f"{len(read_tsv(HERE / 'pages.tsv'))} pages under {root}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
