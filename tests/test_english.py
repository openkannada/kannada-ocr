# SPDX-FileCopyrightText: 2026 The Open Kannada Authors
# SPDX-License-Identifier: MIT OR Apache-2.0

from test_tesstsv import HEAD, row

from kannada_ocr.english import add_english


def page(*words):
    """A TSV of 1 line: (left, width, text, confidence) for each word."""
    rows = [
        row(5, 1, i, left, width, text, conf) for i, (left, width, text, conf) in enumerate(words)
    ]
    return HEAD + row(4, 1, 0, 0, 900) + "".join(rows)


KANNADA = page((0, 100, "ಅವರು", "95"), (120, 200, "1110೮111", "40"), (340, 80, "ಎಂದರು", "95"))


def test_an_english_word_replaces_what_the_kannada_model_read_there():
    both = page((0, 100, "ಅವರು", "95"), (121, 198, "Intelligent", "96"), (340, 80, "ಎಂದರು", "95"))
    assert add_english(KANNADA, both) == "ಅವರು Intelligent ಎಂದರು"


def test_unsure_short_and_mixed_words_are_left_out():
    for text, conf in [("Intelligent", "79"), ("I", "96"), ("INಅ", "96"), ("1110", "96")]:
        both = page((121, 198, text, conf))
        assert add_english(KANNADA, both) == "ಅವರು 1110೮111 ಎಂದರು", text


def test_1_english_word_over_2_misread_ones_appears_once():
    kannada = page((0, 100, "೧110", "40"), (120, 200, "1110೮111", "40"), (340, 80, "ಎಂದರು", "95"))
    both = page((0, 320, "Intelligent", "96"))
    assert add_english(kannada, both) == "Intelligent ಎಂದರು"


def test_a_word_read_in_kannada_letters_is_never_replaced():
    kannada = page((0, 300, "(ಸಾವಕಾಶವಾಗಿ", "60"), (320, 90, "ಮಾತು", "60"), (420, 90, "೦೦೮", "40"))
    narrow = page((200, 50, "Ind", "95"))
    wide = page((200, 200, "Ind", "95"))
    assert add_english(kannada, narrow) == "(ಸಾವಕಾಶವಾಗಿ ಮಾತು ೦೦೮"
    assert add_english(kannada, wide) == "(ಸಾವಕಾಶವಾಗಿ ಮಾತು ೦೦೮"
    assert add_english(kannada, page((420, 90, "the", "95"))) == "(ಸಾವಕಾಶವಾಗಿ ಮಾತು the"


def test_an_english_word_elsewhere_is_ignored():
    assert add_english(KANNADA, page((600, 90, "Margin", "96"))) == "ಅವರು 1110೮111 ಎಂದರು"


def test_lines_and_paragraphs_are_kept():
    tsv = HEAD + row(5, 1, 1, 0, 50, "ಒಂದು") + row(5, 2, 1, 0, 50, "ಎರಡು", top=60)
    tsv += row(5, 1, 1, 0, 50, "ಮೂರು", top=200).replace("5\t1\t1\t1", "5\t1\t1\t2")
    assert add_english(tsv, HEAD) == "ಒಂದು\nಎರಡು\n\nಮೂರು"
