# SPDX-FileCopyrightText: 2026 The Open Kannada Authors
# SPDX-License-Identifier: MIT OR Apache-2.0

import io

from kannada_ocr.cleanup import clean
from kannada_ocr.cli import main

ZWNJ = "\u200c"


def test_a_zero_inside_a_word_is_the_anusvara():
    assert clean("ಸ೦ಖ್ಯೆ ಕ0ಡ ಬೆ೦ಗಳೂರು") == "ಸಂಖ್ಯೆ ಕಂಡ ಬೆಂಗಳೂರು"
    assert clean("ಒ೦ದು ಎ0ದು ಅ೦ತ") == "ಒಂದು ಎಂದು ಅಂತ"


def test_numbers_keep_their_zeros():
    assert clean("ಸರ್ವೆ ನಂ. ೧೦೨ ರಲ್ಲಿ 2017 ರ ೨೦ ಎಕರೆ") == "ಸರ್ವೆ ನಂ. ೧೦೨ ರಲ್ಲಿ 2017 ರ ೨೦ ಎಕರೆ"
    assert clean("ಪುಟ೦೫") == "ಪುಟ೦೫"


def test_a_zwnj_after_a_final_virama_is_left_out():
    assert clean(f"ಸೆಪ್ಟೆಂಬರ್{ZWNJ} ೭, ಹೀರೆಮಠ್{ZWNJ}.") == "ಸೆಪ್ಟೆಂಬರ್ ೭, ಹೀರೆಮಠ್."
    assert clean(f"ಮಠ್{ZWNJ}\n") == "ಮಠ್\n"


def test_a_zwnj_before_a_consonant_shows_the_virama_and_stays():
    assert clean(f"ಅಂತರ್{ZWNJ}ವಿಷಯ") == f"ಅಂತರ್{ZWNJ}ವಿಷಯ"


def test_a_zwnj_in_another_script_stays():
    assert clean(f"क्{ZWNJ}ष, ab{ZWNJ} ") == f"क्{ZWNJ}ष, ab{ZWNJ} "


def test_clean_fixes_files_in_place_or_stdin(tmp_path, capsys, monkeypatch):
    page = tmp_path / "page.txt"
    page.write_bytes(f"ಬೆ೦ಗಳೂರು ಮಠ್{ZWNJ}\r\n".encode())
    main(["clean", str(page)])
    assert page.read_bytes() == "ಬೆಂಗಳೂರು ಮಠ್\r\n".encode()
    monkeypatch.setattr("sys.stdin", io.StringIO("ಸ೦ಖ್ಯೆ"))
    main(["clean"])
    assert capsys.readouterr().out == "ಸಂಖ್ಯೆ"
