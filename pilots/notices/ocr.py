# SPDX-FileCopyrightText: 2026 The Open Kannada Authors
# SPDX-License-Identifier: MIT OR Apache-2.0

"""Reads every clean and scan-like notice page with each Tesseract model.

Usage: uv run python pilots/notices/ocr.py --tessdata DIR [--data data] [--pilot notices]
       [--model NAME ...] [--workers 2]

Text goes to <data>/pilots/<pilot>/ocr/<variant>/<model>/<page>.txt. Pages already read
are skipped.
"""

from __future__ import annotations

import argparse
import csv
import os
import subprocess
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

HERE = Path(__file__).resolve().parent
VARIANTS = ("clean", "scan")
MODELS = ("kan", "kan_ft_ofl4")
PAGE_SECONDS = 600


def read(image: Path, out: Path, tessdata: Path, model: str) -> None:
    out.parent.mkdir(parents=True, exist_ok=True)
    command = ["tesseract", str(image), str(out.with_suffix("")), "--tessdata-dir", str(tessdata)]
    command += ["-l", model, "--oem", "1", "--psm", "3"]
    env = {**os.environ, "OMP_THREAD_LIMIT": "1"}
    subprocess.run(command, capture_output=True, env=env, check=True, timeout=PAGE_SECONDS)


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--tessdata", type=Path, required=True)
    parser.add_argument("--data", type=Path, default=Path("data"))
    parser.add_argument(
        "--pilot", default="notices", help="pilot folder: notices, or scans for real scans"
    )
    parser.add_argument("--model", action="append")
    parser.add_argument("--workers", type=int, default=2, choices=range(1, 5))
    args = parser.parse_args()
    root = args.data / "pilots" / args.pilot
    here = HERE.parent / args.pilot
    variants = [v for v in VARIANTS if (root / v).is_dir()]
    if not variants:
        raise SystemExit(f"no page images under {root}; run the pilot's build.py first")
    with (here / "pages.tsv").open(encoding="utf-8", newline="") as f:
        pages = [row["page"] for row in csv.DictReader(f, delimiter="\t")]
    jobs = [
        (root / variant / f"{page}.png", root / "ocr" / variant / model / f"{page}.txt", model)
        for variant in variants
        for model in args.model or MODELS
        for page in pages
    ]
    todo = [job for job in jobs if not job[1].exists()]
    with ThreadPoolExecutor(args.workers) as pool:
        list(pool.map(lambda job: read(job[0], job[1], args.tessdata, job[2]), todo))
    print(f"read {len(todo)} of {len(jobs)} page images")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
