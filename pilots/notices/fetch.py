# SPDX-FileCopyrightText: 2026 The Open Kannada Authors
# SPDX-License-Identifier: MIT OR Apache-2.0

"""Downloads the notice PDFs listed in documents.tsv and checks their SHA-256.

Usage: uv run python pilots/notices/fetch.py [--data data]

PDFs go to <data>/pilots/notices/pdf/<doc>.pdf.
"""

from __future__ import annotations

import argparse
import csv
import sys
from pathlib import Path

from kannada_ocr.http import Client
from kannada_ocr.pilot import sha256_file

HERE = Path(__file__).resolve().parent


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--data", type=Path, default=Path("data"))
    args = parser.parse_args()
    client = Client(
        cache_dir=args.data / "cache" / "http",
        log_path=args.data / "sources" / "requests.jsonl",
    )
    root = args.data / "pilots" / "notices" / "pdf"
    with (HERE / "documents.tsv").open(encoding="utf-8", newline="") as f:
        documents = list(csv.DictReader(f, delimiter="\t"))
    bad = 0
    for doc in documents:
        dest = root / f"{doc['doc']}.pdf"
        if not dest.exists():
            client.download(doc["url"], dest)
        if sha256_file(dest) != doc["sha256"]:
            print(f"{doc['doc']}: checksum differs from documents.tsv", file=sys.stderr)
            bad += 1
    print(f"{len(documents) - bad} of {len(documents)} documents under {root}")
    return 1 if bad else 0


if __name__ == "__main__":
    raise SystemExit(main())
