# SPDX-FileCopyrightText: 2026 The Open Kannada Authors
# SPDX-License-Identifier: MIT OR Apache-2.0

"""Command line: `uv run kocr <command>`. Run `uv run kocr -h` for the list."""

from __future__ import annotations

import argparse
import sys
from pathlib import Path

from .http import Client

BENCH_SETS = ("mile-lines", "mile-pages", "degraded-words", "wikisource-old")


def _client(data: Path) -> Client:
    return Client(cache_dir=data / "cache" / "http", log_path=data / "sources" / "requests.jsonl")


def cmd_bench(args: argparse.Namespace) -> None:
    from . import bench

    data: Path = args.data
    mile_pages = data / "raw" / "mile" / "Kannada-OCR-test-images-with-ground-truth"
    mile_words = data / "raw" / "mile" / "DegradedWordsKannada"
    for name in args.sets:
        out = data / "bench" / name
        if name == "mile-lines":
            bench.build_mile_lines(mile_pages, out)
        elif name == "mile-pages":
            bench.build_mile_pages(mile_pages, out)
        elif name == "degraded-words":
            bench.build_degraded_words(mile_words, out)
        elif name == "wikisource-old":
            bench.build_wikisource_old(_client(data), out, pages_per_book=args.pages_per_book)


def cmd_wslines(args: argparse.Namespace) -> None:
    from . import wslines

    data: Path = args.data
    bench = data / "bench" / "wikisource-old"
    if args.fetch_only:
        print(f"{wslines.fetch(_client(data), bench, args.pages_per_book)} pages fetched")
        return
    wslines.build(
        _client(data),
        data / "train" / args.name,
        bench,
        data / "tessdata",
        [data / "bench" / name for name in BENCH_SETS],
        workers=args.workers,
        pages_per_book=args.pages_per_book,
    )


def tesstrain_sources(args: argparse.Namespace) -> tuple[list, list]:
    """Training and dev sources for `kocr tesstrain-gt`."""
    from .fonts import KAGAPA, OFL
    from .tesstrain import Source

    data: Path = args.data
    lines = data / "train" / args.lines
    synth = data / "synth" / "synth-v0"
    train = [
        Source("ws", lines, split="train", count=args.ws),
        *(
            Source(
                "ofl" if name == "synth-v0" else f"ofl-{name}",
                data / "synth" / name,
                count=args.ofl,
                font_license=OFL,
            )
            for name in args.synth
        ),
        Source("nudiuni", synth, count=args.kagapa, font_license=KAGAPA),
        Source("nudi", data / "synth" / "synth-v0-nudi", count=args.kagapa),
        *(Source(f"nudi-{name}", data / "synth" / name) for name in args.nudi_synth),
    ]
    dev = [
        Source("wsdev", lines, split="dev"),
        Source("miledev", data / "bench" / "mile-lines", split="dev", count=args.mile_dev),
    ]
    return train, dev


def cmd_tesstrain_gt(args: argparse.Namespace) -> None:
    from .tesstrain import export, fetch_langdata

    data: Path = args.data
    out = args.out or data / "train" / "tesstrain" / "data"
    train, dev = tesstrain_sources(args)
    fetch_langdata(_client(data), out / "langdata")
    print("train", export([s for s in train if s.count != 0], out / f"{args.model}-ground-truth"))
    print("dev", export(dev, out / f"{args.model}-dev-ground-truth"))


def cmd_tesstrain_pack(args: argparse.Namespace) -> None:
    from .tesstrain import pack

    out = args.out or args.data / "train" / "tesstrain" / "data"
    model = out / args.model
    model.mkdir(parents=True, exist_ok=True)
    for gt, packs, listfile in (
        (f"{args.model}-ground-truth", model / "packs", model / "list.train"),
        (
            f"{args.model}-dev-ground-truth",
            out / f"{args.model}-dev" / "packs",
            model / "list.eval",
        ),
    ):
        files = pack(out / gt, packs, workers=args.workers)
        listfile.write_text("".join(f"{f}\n" for f in files))
        print(f"{listfile.name}: {len(files)} files")


def cmd_tesstune(args: argparse.Namespace) -> None:
    import shutil

    from . import text
    from .tesstune import (
        DEV_SETS,
        Settings,
        dev_score,
        parse_dev_set,
        start_files,
        tune,
        tune_dir,
    )

    text.binary()  # dev scoring needs it; check before the first round of training
    data: Path = args.data
    out = (args.out or data / "train" / "tesstrain" / "data") / args.model
    settings = Settings(args.learning_rate, args.round_lines, args.max_rounds, args.patience)
    results = tune_dir(out, settings) / "dev-results"
    sets = tuple(parse_dev_set(spec) for spec in args.dev_set) or DEV_SETS
    start, base = start_files(out, args.model, data / "tessdata", args.start_model)
    model = tune(
        out,
        args.model,
        args.start or start,
        args.base or base,
        settings,
        lambda tessdata: dev_score(tessdata, args.model, data / "bench", results, sets),
    )
    name = args.name or args.model
    shutil.copy(model, data / "tessdata" / f"{name}.traineddata")
    print(f"wrote {data / 'tessdata' / name}.traineddata")


def _recognizer(name: str, data: Path):
    if name.startswith("tesseract"):
        from .baselines.tesseract import Tesseract

        name, _, lang = name.partition("@")
        mode = name.removeprefix("tesseract").removeprefix("-psm")
        return Tesseract(data / "tessdata", lang=lang or "kan", page_mode=int(mode) if mode else 3)
    from .baselines.vlm import VLM

    return VLM(name)


def cmd_eval(args: argparse.Namespace) -> None:
    from .evaluate import evaluate
    from .text import telugu_as_kannada

    recognizer = _recognizer(args.model, args.data)
    split = None if args.split == "all" else args.split
    transform = telugu_as_kannada if args.telugu_as_kannada else None
    for name in args.sets:
        bench = args.data / "bench" / name
        evaluate(recognizer, bench, args.results, split, args.limit, transform=transform)


def cmd_read(args: argparse.Namespace) -> None:
    from .baselines.tesseract import Tesseract

    for image in args.images:
        if not image.is_file():
            raise SystemExit(f"{image}: no such file")
    reader = Tesseract(args.tessdata, lang=f"{args.model}+eng", page_mode=args.psm)
    for image in args.images:
        if len(args.images) > 1:
            print(f"== {image}")
        print(reader.recognize(image, "page"))


def cmd_fonts(args: argparse.Namespace) -> None:
    from . import fonts

    fonts.download(_client(args.data), args.data / "fonts", kagapa=args.kagapa)
    for font in fonts.inventory(args.data / "fonts"):
        digits = f"  (digits: {font.digit_style})" if font.digit_style else ""
        print(f"{font.design:24} {font.face.name}{digits}")


def cmd_corpus(args: argparse.Namespace) -> None:
    from . import corpus

    raw = args.data / "raw" / "text"
    corpus.build_lines(
        {
            "wikipedia": raw / "wikipedia-20231101.kn.parquet",
            "wikisource": raw / "wikisource-20231201.kn.parquet",
        },
        [args.data / "bench" / name for name in BENCH_SETS],
        args.data / "corpus" / "lines.tsv",
        per_source=args.per_source,
    )


def cmd_notice_lines(args: argparse.Namespace) -> None:
    from . import corpus

    texts = {f.stem: f.read_text(encoding="utf-8") for f in sorted(args.texts.glob("*.txt"))}
    ref_dir = args.refs or args.data / "pilots" / "notices" / "gt"
    refs = [f.read_text(encoding="utf-8") for f in sorted(ref_dir.glob("*.txt"))]
    if not refs:
        raise SystemExit(f"no reference texts in {ref_dir}; build pilots/notices first")
    corpus.build_notice_lines(
        texts,
        refs,
        [args.data / "bench" / name for name in BENCH_SETS],
        args.data / "corpus" / "notices",
        dev_share=args.dev_share,
    )


def cmd_synth_bench(args: argparse.Namespace) -> None:
    from . import synth

    out = args.data / "bench" / args.bench
    if out.exists():
        raise SystemExit(f"{out} exists")
    print(synth.to_imagefolder(args.data / "synth" / args.synth, out, args.split), "lines")


def cmd_synth(args: argparse.Namespace) -> None:
    from . import corpus, fonts, synth, text

    if args.profile_weights and len(args.profile_weights) not in (3, 4):
        raise SystemExit("--profile-weights takes 3 or 4 shares")
    if args.fonts not in ("ofl", "revival") and not (args.data / "fonts" / "nudi").is_dir():
        raise SystemExit(f"--fonts {args.fonts} needs the Nudi fonts; run `kocr fonts --kagapa`")
    if args.tracking and args.fonts in ("legacy", "all"):
        # A legacy font draws 1 akshara from several glyph codes, each its own cluster.
        raise SystemExit("--tracking would pull legacy Nudi glyphs apart; use another --fonts")
    lines = corpus.read_lines(args.lines or args.data / "corpus" / "lines.tsv")
    groups = {
        "ofl": {"google"},
        "revival": {"revival"},
        "unicode": {"google", "nudi"},
        "all": {"google", "nudi"},
    }.get(args.fonts, set())
    chosen = [f for f in fonts.inventory(args.data / "fonts") if f.group in groups]
    if args.fonts == "revival" and not chosen:
        raise SystemExit("--fonts revival needs the revival fonts; run `kocr fonts`")
    if args.fonts in ("legacy", "all"):
        chosen += fonts.legacy_inventory(args.data / "fonts")
    nudi = text.to_nudi([line for _, line in lines]) if args.fonts in ("legacy", "all") else []
    plan = synth.Plan(
        lines=lines,
        fonts=chosen,
        seed=args.seed,
        nudi=tuple(nudi),
        profile_weights=tuple(args.profile_weights or synth.PROFILE_WEIGHTS),
        tracking=args.tracking,
    )
    out = args.data / "synth" / args.name
    summary = synth.generate(plan, out, args.count, workers=args.workers)
    synth.preview(out, out / "preview.png")
    print({k: summary[k] for k in ("samples", "skipped_missing_glyphs", "bytes", "stopped_early")})


def cmd_clean(args: argparse.Namespace) -> None:
    from .cleanup import clean

    for path in args.files:
        with path.open(encoding="utf-8", newline="") as f:
            fixed = clean(f.read())
        with path.open("w", encoding="utf-8", newline="") as f:
            f.write(fixed)
    if not args.files:
        sys.stdout.write(clean(sys.stdin.read()))


def cmd_report(args: argparse.Namespace) -> None:
    from .report import by_book, table

    if args.by_book:
        print(by_book(args.results, args.by_book, args.split), end="")
    else:
        print(table(args.results, args.split), end="")


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(prog="kocr", description=__doc__)
    parser.add_argument("--data", type=Path, default=Path("data"), help="data directory")
    sub = parser.add_subparsers(required=True)

    p = sub.add_parser("bench", help="build evaluation sets")
    p.add_argument("sets", nargs="*", choices=BENCH_SETS, default=list(BENCH_SETS))
    p.add_argument("--pages-per-book", type=int, default=8)
    p.set_defaults(func=cmd_bench)

    p = sub.add_parser("fonts", help="download fonts and list the usable ones")
    p.add_argument(
        "--kagapa",
        action="store_true",
        help="also download KaGaPa's Nudi fonts, which have no license; keep their images local",
    )
    p.set_defaults(func=cmd_fonts)

    p = sub.add_parser("corpus", help="cut text lines for rendering from the text dumps")
    p.add_argument("--per-source", type=int, default=200_000)
    p.set_defaults(func=cmd_corpus)

    p = sub.add_parser(
        "read",
        help="read page images, English words included, to stdout",
        description="Read page images to stdout, English words included. Each page is read twice, "
        "with and without English, so it takes about twice as long as tesseract alone.",
    )
    p.add_argument("images", nargs="+", type=Path)
    p.add_argument("--tessdata", type=Path, default=Path("tessdata"))
    p.add_argument("--model", default="kan_ft_ofl4")
    p.add_argument("--psm", type=int, default=3, help="4 for old 1-column books; default 3")
    p.set_defaults(func=cmd_read)

    p = sub.add_parser("clean", help="fix zeros read for ಂ and stray ZWNJs in OCR text")
    p.add_argument("files", nargs="*", type=Path, help="text files to fix in place; else stdin")
    p.set_defaults(func=cmd_clean)

    p = sub.add_parser("synth", help="render and degrade synthetic line images")
    p.add_argument("--name", default="synth-v0")
    p.add_argument("--count", type=int, default=10_000)
    p.add_argument("--seed", type=int, default=0)
    p.add_argument("--workers", type=int, default=2)
    p.add_argument(
        "--fonts",
        choices=("unicode", "ofl", "revival", "legacy", "all"),
        default="ofl",
        help="ofl: the OFL Google Fonts, shareable; revival: OFL revivals of old metal type; "
        "unicode adds KaGaPa's Unicode Nudi fonts to ofl, legacy is its legacy Nudi fonts "
        "through kannadi's encoder, and all is unicode plus legacy, without the revival fonts; "
        "keep Nudi images local",
    )
    p.add_argument(
        "--tracking",
        type=float,
        default=0.0,
        help="half the lines get up to this many ems of extra space between letters, as "
        "loosely set letterpress lines have; 0 by default, and not with legacy fonts",
    )
    p.add_argument(
        "--profile-weights",
        type=float,
        nargs="+",
        metavar="SHARE",
        help="shares of the clean, print, letterpress and scan damage profiles; "
        "0.2 0.4 0.4 0 by default, and a missing fourth share is 0",
    )
    p.add_argument(
        "--lines", type=Path, help="text lines to render; data/corpus/lines.tsv by default"
    )
    p.set_defaults(func=cmd_synth)

    p = sub.add_parser(
        "notice-lines", help="cut text lines for rendering from converted government notices"
    )
    p.add_argument("--texts", type=Path, required=True, help="1 Unicode .txt file per document")
    p.add_argument(
        "--refs",
        type=Path,
        help="reference texts of the evaluation pages, kept out of training; "
        "pilots/notices/gt under the data folder by default",
    )
    p.add_argument("--dev-share", type=float, default=0.1)
    p.set_defaults(func=cmd_notice_lines)

    p = sub.add_parser("synth-bench", help="write a synthetic set as an evaluation set of lines")
    p.add_argument("synth", help="synthetic set under data/synth")
    p.add_argument("bench", help="name of the new set under data/bench")
    p.add_argument("--split", default="dev", choices=("dev", "test"))
    p.set_defaults(func=cmd_synth_bench)

    p = sub.add_parser("wslines", help="cut labeled training lines from Wikisource scans")
    p.add_argument("--fetch-only", action="store_true", help="download pages and scans, no OCR")
    p.add_argument("--workers", type=int, default=2)
    p.add_argument("--pages-per-book", type=int, default=40, help="for books outside the benchmark")
    p.add_argument("--name", default="wikisource-lines", help="output folder under data/train")
    p.set_defaults(func=cmd_wslines)

    p = sub.add_parser("tesstrain-gt", help="write tesstrain ground truth for fine-tuning")
    p.add_argument("--model", default="kan_ft_ofl3")
    p.add_argument("--ofl", type=int, help="OFL-font lines per synthetic set; all by default")
    p.add_argument(
        "--kagapa",
        type=int,
        default=0,
        help="lines in KaGaPa Nudi fonts from each of synth-v0 and synth-v0-nudi; such a model "
        "stays local",
    )
    p.add_argument("--mile-dev", type=int, default=300, help="MILE dev lines for checkpoints")
    p.add_argument(
        "--lines", default="wikisource-lines-120", help="Wikisource line folder in data/train"
    )
    p.add_argument("--ws", type=int, help="Wikisource training lines to sample; all by default")
    p.add_argument(
        "--nudi-synth",
        nargs="*",
        default=[],
        metavar="SET",
        help="synthetic sets to take every line from, Nudi fonts included; such a model stays "
        "local",
    )
    p.add_argument(
        "--synth",
        nargs="+",
        default=["synth-v0", "synth-v1-ofl"],
        help="synthetic sets to take OFL lines from",
    )
    p.add_argument("--out", type=Path, help="tesstrain data directory")
    p.set_defaults(func=cmd_tesstrain_gt)

    p = sub.add_parser("tesstune", help="fine-tune in rounds and keep the best round on dev")
    p.add_argument("--model", default="kan_ft_ofl3")
    p.add_argument("--name", help="name of the result in data/tessdata; the model's by default")
    p.add_argument(
        "--learning-rate",
        type=lambda v: None if v == "stored" else float(v),
        default=None,
        help="a rate, or 'stored' for the rate stored in the start model",
    )
    p.add_argument("--round-lines", type=int, default=10_000)
    p.add_argument("--max-rounds", type=int, default=12)
    p.add_argument("--patience", type=int, default=2)
    p.add_argument("--out", type=Path, help="tesstrain data directory")
    p.add_argument(
        "--start-model",
        default="kan",
        help="model in data/tessdata that tesstrain's proto model was built from",
    )
    p.add_argument(
        "--start",
        type=Path,
        help="network to train from: an .lstm file or a checkpoint; the start model's by default",
    )
    p.add_argument(
        "--base",
        type=Path,
        help="the traineddata the start network came with; the start model's by default",
    )
    p.add_argument(
        "--dev-set",
        action="append",
        default=[],
        metavar="SET[:LIMIT[:MODE]]",
        help="a set under data/bench to score rounds on, repeatable; mile-lines:600 and "
        "wikisource-old with page mode 4 by default",
    )
    p.set_defaults(func=cmd_tesstune)

    p = sub.add_parser("tesstrain-pack", help="build the .lstmf files and lists for lstmtraining")
    p.add_argument("--model", default="kan_ft_ofl3")
    p.add_argument("--workers", type=int, default=2)
    p.add_argument("--out", type=Path, help="tesstrain data directory")
    p.set_defaults(func=cmd_tesstrain_pack)

    p = sub.add_parser("eval", help="run a baseline on evaluation sets")
    p.add_argument(
        "model",
        help="'tesseract', 'tesseract-psm4', 'tesseract@<lang>' for data/tessdata/<lang>"
        ".traineddata, '...@<lang>+eng' to keep English words too, or an mlx-vlm model id",
    )
    p.add_argument("sets", nargs="+", choices=BENCH_SETS)
    p.add_argument("--split", default="test", choices=("test", "dev", "all"))
    p.add_argument("--limit", type=int, help="score a fixed sample of this many items")
    p.add_argument("--results", type=Path, default=Path("results"))
    p.add_argument(
        "--telugu-as-kannada",
        action="store_true",
        help="diagnostic: score predictions with Telugu letters moved to Kannada",
    )
    p.set_defaults(func=cmd_eval)

    p = sub.add_parser("report", help="print a markdown table of the results for 1 split")
    p.add_argument("--results", type=Path, default=Path("results"))
    p.add_argument("--split", default="test", help="dev, test or all")
    p.add_argument("--by-book", metavar="SET", help="CER per book on 1 set instead")
    p.set_defaults(func=cmd_report)
    return parser


def main(argv: list[str] | None = None) -> None:
    args = build_parser().parse_args(argv)
    args.func(args)


if __name__ == "__main__":
    main()
