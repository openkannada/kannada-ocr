# SPDX-FileCopyrightText: 2026 The Open Kannada Authors
# SPDX-License-Identifier: MIT OR Apache-2.0

import random

import pyarrow as pa
import pyarrow.parquet as pq

from kannada_ocr import corpus
from kannada_ocr.dataset import write_jsonl


def test_chunks_are_word_aligned_and_lose_nothing():
    paragraph = " ".join(["ಕನ್ನಡ"] * 50)
    pieces = list(corpus.chunk(paragraph, random.Random(1), low=10, high=20))
    assert " ".join(pieces) == paragraph
    assert all(len(p) <= 20 for p in pieces)


def test_kannada_share_ignores_digits_and_punctuation():
    assert corpus.kannada_share("ಕನ್ನಡ 2026!") == 1.0
    assert corpus.kannada_share("ಕ abc") == 0.25
    assert corpus.kannada_share("123") == 0.0


def test_lines_overlapping_the_benchmark_are_dropped(tmp_path):
    secret = "ಈ ಸಾಲು ಪರೀಕ್ಷೆಯ ಪುಟದಲ್ಲಿ ಇರುವ ಒಂದು ಉದ್ದವಾದ ವಾಕ್ಯವಾಗಿದೆ"
    bench = tmp_path / "bench"
    write_jsonl(bench / "metadata.jsonl", [{"text": secret}])
    docs = [secret, "ಹೊಸ ಸಾಲು", "ಹೊಸ ಸಾಲು"]
    parquet = tmp_path / "wiki.parquet"
    pq.write_table(pa.table({"text": docs}), parquet)
    out = tmp_path / "lines.tsv"
    rng_seed = 3
    corpus.build_lines(
        {"wikipedia": parquet}, [bench], out, per_source=10, seed=rng_seed, log=lambda _: None
    )
    lines = [t for _, t in corpus.read_lines(out)]
    assert lines == ["ಹೊಸ ಸಾಲು"]


def test_overlap_ignores_joiners():
    assert corpus.shingles("ಕಾರ್ಯ\u200cನಿರ್ವಹಿಸುವ ಸಂಸ್ಥೆಯಲ್ಲಿ ಇದೆ") == corpus.shingles(
        "ಕಾರ್ಯನಿರ್ವಹಿಸುವ ಸಂಸ್ಥೆಯಲ್ಲಿ ಇದೆ"
    )


def test_film_song_pages_are_skipped(tmp_path):
    parquet = tmp_path / "ws.parquet"
    pq.write_table(pa.table({"text": ["ಚಿತ್ರ: ಅಭಿ\nಗಾಯನ: ಯಾರೋ\nಹಾಡು", "ಪುರಾತನ ಕೃತಿ"]}), parquet)
    assert list(corpus.documents(parquet, "wikisource")) == ["ಪುರಾತನ ಕೃತಿ"]


def test_shingles_ignore_what_scoring_removes():
    plain = "ಅವರು ಮನೆಗೆ ಬಂದರು ಎಂದು ಹೇಳಿದರು"
    hidden = "ಅವರು ಮನೆ­ಗೆ ಬಂ​ದರು ಎಂದು⁠ ಹೇಳಿ﻿ದರು‌"
    assert corpus.shingles(hidden) == corpus.shingles(plain)


def test_a_notice_document_goes_to_1_split_and_the_split_is_stable():
    splits = {corpus.notice_split(f"doc{i}", 0.1) for i in range(5)}
    assert splits <= {"train", "dev"}
    assert [corpus.notice_split(f"doc{i}", 0.1) for i in range(200)] == [
        corpus.notice_split(f"doc{i}", 0.1) for i in range(200)
    ]
    share = sum(corpus.notice_split(f"doc{i}", 0.1) == "dev" for i in range(2000)) / 2000
    assert 0.07 < share < 0.13


def test_notice_lines_leave_out_evaluation_text_and_train_lines_in_dev(tmp_path):
    secret = "ಮೌಲ್ಯಮಾಪನದಪುಟದಲ್ಲಿರುವಉದ್ದವಾದಸಾಲು"
    common = "ಜಿಲ್ಲಾ ಕಚೇರಿ"
    train_doc = next(f"t{i}" for i in range(100) if corpus.notice_split(f"t{i}", 0.5) == "train")
    dev_doc = next(f"d{i}" for i in range(100) if corpus.notice_split(f"d{i}", 0.5) == "dev")
    # Lines of 12 characters or fewer are never cut by `chunk`.
    texts = {
        train_doc: f"{common}\nಆದೇಶ {secret}\nಗ್ರಾಮ ಸಭೆಗಳು\nabc def ghi jkl",
        dev_doc: f"{common}\nತಾಲ್ಲೂಕು ಕರೆ\nಬದಲಾದ \ufffd ಸಾಲು ಇದು",
    }
    out = tmp_path / "notices"
    counts = corpus.build_notice_lines(texts, [secret], [], out, dev_share=0.5, log=lambda _: None)
    train = [t for _, t in corpus.read_lines(tmp_path / "notices-train.tsv")]
    dev = [t for _, t in corpus.read_lines(tmp_path / "notices-dev.tsv")]
    assert sorted(train) == sorted([common, "ಗ್ರಾಮ ಸಭೆಗಳು"])
    assert dev == ["ತಾಲ್ಲೂಕು ಕರೆ"]
    assert counts == {"train": 2, "dev": 1}
