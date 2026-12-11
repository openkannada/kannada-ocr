# Changelog

## Unreleased

### Added

- `pilots/notices`: OCR on 106 pages of 63 Karnataka government notices typed in Nudi, scored against kannadi's conversion of the same PDF pages, on clean renders and on scan-like copies. `kan_ft_ofl4` reads them at 1.74% CER, against 2.31% for stock `kan` (a difference of 0.56 points, 95% interval 0.32 to 0.86), and at 4.01% against 4.64% on the scan-like copies.
- `kocr clean` and `kannada_ocr.cleanup`: a zero right after a Kannada letter or vowel sign becomes the anusvara ಂ, and a ZWNJ after a Kannada virama and not before a consonant is left out. Stock `kan` often reads ಂ as ೦ on notices; the cleanup takes its CER there from 2.31% to 2.07% and its word error rate from 9.81% to 8.35%.

### Changed

- The zero rule for proofread Wikisource labels (`wslines.fix_proofreading`) is now the cleanup's rule, and it also fixes a zero after an independent vowel, as in ಒ೦ದು.

## [0.3.0] - 2026-12-03

### Added

- `kan_ft_ofl4`, the new model: the `kan_ft_ofl3` recipe plus 29,237 synthetic lines set in old Kannada type. On the Kannada OCR benchmark's 118 old-print pages its CER is 0.43 points lower than `kan_ft_ofl3`'s [0.21, 0.71], and modern print is level. On this repository's test sets: 5.8% on old print with `--psm 4`, 14.8% on degraded words, 2.7% on modern lines and 5.5% on modern pages, on the shared samples.
- A `revival` font group in `fonts.json`: Karnata F Kittel and Karnata Wesleyan Mission Press, 2 OFL revivals of 19th-century metal type from the Sanchaya project, pinned by commit and SHA-256. `kocr fonts` downloads them and `kocr synth --fonts revival` renders in them.
- `kocr synth --tracking`, extra space between letters on half the lines, as loosely set old lines have.

### Changed

- The README leads with the result on old print and a 4-line quick start; the full results table moved to `docs/results.md`.
- Rendering skips a line when the font draws a Kannada letter in it with no ink, or when a cluster of visible characters draws nothing. Lines rendered in the Google fonts are unchanged.
- `train-tesseract.sh` and `eval-tesseract-ft.sh` default to the `kan_ft_ofl4` recipe.

## [0.2.0] - 2026-11-18

### Changed

- New model `kan_ft_ofl3`, trained without 1 book whose public-domain tag is probably wrong (`sources/excluded-training-books.json`). Character error rate on the shared samples: 6.0% on old print with `--psm 4`, 17.0% on degraded words, 2.8% on modern lines and 5.4% on modern pages.

## [0.1.0] - 2026-11-17

### Added

- `kan_ft_ofl2`, a Tesseract 5 model fine-tuned from `kan` on Wikisource lines and synthetic lines in openly licensed fonts, under Apache-2.0.
- The benchmark: 4 evaluation sets, character, word and akshara error rates, and baselines for stock Tesseract and dots.mocr.
- The synthetic data pipeline and the CPU fine-tuning recipe.

[Unreleased]: https://github.com/openkannada/kannada-ocr/compare/v0.2.0...HEAD
[0.2.0]: https://github.com/openkannada/kannada-ocr/releases/tag/v0.2.0
[0.1.0]: https://github.com/openkannada/kannada-ocr/releases/tag/v0.1.0
