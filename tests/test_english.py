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


def test_an_english_word_that_the_kannada_model_missed_joins_its_line():
    after = page((600, 90, "Margin", "96"))
    assert add_english(KANNADA, after) == "ಅವರು 1110೮111 ಎಂದರು Margin"
    first = HEAD + row(5, 1, 1, 0, 40, "Mr.") + row(5, 2, 1, 0, 90, "ಒಂದು", top=100)
    missed = row(5, 1, 2, 50, 90, "Jagnath", "93") + row(5, 1, 3, 150, 90, "Reddy", "93")
    assert add_english(first, HEAD + missed) == "Mr. Jagnath Reddy\nಒಂದು"


def test_an_english_word_goes_to_the_nearer_of_2_columns():
    columns = HEAD + row(5, 1, 1, 0, 90, "ಎಡ") + row(5, 2, 1, 500, 90, "ಬಲ")
    assert add_english(columns, page((420, 60, "right", "96"))) == "ಎಡ\nright ಬಲ"


def test_an_english_word_on_no_line_is_ignored():
    below = HEAD + row(5, 1, 0, 0, 90, "Stamp", "96", top=400)
    assert add_english(KANNADA, below) == "ಅವರು 1110೮111 ಎಂದರು"


def test_a_sign_between_2_english_words_is_kept():
    kannada = page((0, 100, "ಅವರು", "95"))
    both = [(120, 90, "Commissioner", "96"), (220, 20, "&", "93"), (250, 90, "Chair", "96")]
    assert add_english(kannada, page(*both)) == "ಅವರು Commissioner & Chair"
    assert add_english(kannada, page(*both[:2])) == "ಅವರು Commissioner"
    unsure = [both[0], (220, 20, "&", "60"), both[2]]
    assert add_english(kannada, page(*unsure)) == "ಅವರು Commissioner Chair"
    in_kannada = [both[0], (220, 20, "ಮ", "93"), both[2]]
    assert add_english(kannada, page(*in_kannada)) == "ಅವರು Commissioner Chair"
    for sign_line in (1, 2):
        split = row(5, 1, 1, 120, 90, "Commissioner") + row(5, sign_line, 2, 220, 20, "&")
        split += row(5, 2, 3, 250, 90, "Chair")
        assert add_english(kannada, HEAD + split) == "ಅವರು Commissioner Chair"


def test_a_letter_with_a_number_is_english():
    kannada = page((0, 200, "839646,", "60"))
    assert add_english(kannada, page((0, 200, "P-39646,", "92"))) == "P-39646,"
    assert add_english(kannada, page((0, 200, "P-3", "92"))) == "839646,"
    kannada = page((0, 200, "ಏ-39646,", "95"))
    assert add_english(kannada, page((0, 200, "P-39646,", "92"))) == "P-39646,"


def test_a_number_the_kannada_model_is_surer_of_is_kept():
    for number, code in [("2019", "Z019"), ("8123", "B123"), ("(೨೦೧೯),", "Z019")]:
        kannada = page((0, 90, number, "96"), (100, 90, "ರಂದು", "95"))
        assert add_english(kannada, page((0, 90, code, "85"))) == f"{number} ರಂದು"
    kannada = page((0, 90, "2019", "96"), (100, 200, "839646,", "22"))
    both = page((0, 90, "2019", "96"), (100, 200, "P-39646,", "92"))
    assert add_english(kannada, both) == "2019 P-39646,"
    assert (
        add_english(page((0, 90, "110", "96")), page((0, 90, "Intelligent", "85"))) == "Intelligent"
    )


def test_lines_and_paragraphs_are_kept():
    tsv = HEAD + row(5, 1, 1, 0, 50, "ಒಂದು") + row(5, 2, 1, 0, 50, "ಎರಡು", top=60)
    tsv += row(5, 1, 1, 0, 50, "ಮೂರು", top=200).replace("5\t1\t1\t1", "5\t1\t1\t2")
    assert add_english(tsv, HEAD) == "ಒಂದು\nಎರಡು\n\nಮೂರು"
