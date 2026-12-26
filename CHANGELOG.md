# Changelog

## Unreleased

### Added

- `kocr read` reads page images and keeps their English words, which the Kannada model turns into digits. `kocr eval tesseract@<lang>+eng` scores the same reading. An English word that the Kannada model missed is added to its line, as are "&" between 2 English words and numbers such as P-39646. A number that the Kannada model is surer of, such as 2019, stays. The 2 readings run at the same time.
- `kan_ft_gov1`, a model for Karnataka government documents: `kan_ft_ofl4` fine-tuned further, with 21,798 lines of notice text rendered in Nudi fonts and a new office-scan damage profile in its training data. On 106 held-out notice pages its CER is 1.42% against 1.74% for `kan_ft_ofl4` on clean renders and 3.24% against 4.01% on scan-like copies. On real scans it is ahead within the noise, 2.57% against 2.71%. It is worse on the degraded-words set, 17.3% against 15.8%, so `kan_ft_ofl4` stays the general model. It is trained on renders in Nudi fonts, which have no license, so it is not published.
- `pilots/scans`: OCR on real scans of notices, scored on sentences that a clean PDF also prints, with lines seen in training left out.
- The `scan` damage profile in `kannada_ocr.degrade`: toner spread, table rules, stamps, skew, blur, downscaling, noise, and binarizing or JPEG loss. The older profiles give the same images as before.
- `kocr notice-lines` cuts text lines from converted notices, split into train and dev by document, without lines that share 20 characters with any evaluation reference. `kocr synth --lines` renders them, `kocr synth-bench` turns a rendered set into an evaluation set, `kocr tesstrain-gt --nudi-synth` adds rendered Nudi lines to the ground truth, and `kocr tesstune --start-model --start --base --dev-set` continue from another model and score other dev sets.

- `pilots/notices`: OCR on 106 pages of 63 Karnataka government notices typed in Nudi, scored against kannadi's conversion of the same PDF pages, on clean renders and on scan-like copies. `kan_ft_ofl4` reads them at 1.74% CER, against 2.31% for stock `kan` (a difference of 0.56 points, 95% interval 0.32 to 0.86), and at 4.01% against 4.64% on the scan-like copies.
- `kocr clean` and `kannada_ocr.cleanup`: a zero right after a Kannada letter or vowel sign becomes the anusvara ಂ, and a ZWNJ after a Kannada virama and not before a consonant is left out. Stock `kan` often reads ಂ as ೦ on notices; the cleanup takes its CER there from 2.31% to 2.07% and its word error rate from 9.81% to 8.35%.

### Changed

- `train-tesseract.sh` reads `START_MODEL` and `TUNE_ARGS`, trains from the start model's network, and stops if a model folder holds a proto model from another start model.
- `pilots/notices/ocr.py` and `score.py` take `--pilot` and any number of `--model`.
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

## 0.1.0 - 2026-11-17

No longer published: v0.2.0 replaces it.

### Added

- `kan_ft_ofl2`, a Tesseract 5 model fine-tuned from `kan` on Wikisource lines and synthetic lines in openly licensed fonts, under Apache-2.0.
- The benchmark: 4 evaluation sets, character, word and akshara error rates, and baselines for stock Tesseract and dots.mocr.
- The synthetic data pipeline and the CPU fine-tuning recipe.

[Unreleased]: https://github.com/openkannada/kannada-ocr/compare/v0.3.0...HEAD
[0.3.0]: https://github.com/openkannada/kannada-ocr/releases/tag/v0.3.0
[0.2.0]: https://github.com/openkannada/kannada-ocr/releases/tag/v0.2.0
