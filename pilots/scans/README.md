# Real scans of government notices

Most of Karnataka's scanned notices were typed in Nudi, printed and scanned, so they have no text layer. This pilot scores OCR on such scans. It has no hand transcription: a reference line is a sentence that a scan prints and that a clean PDF of another notice also prints, in its converted text. Notices repeat a lot of fixed wording (office names, scheme names, standard clauses), so many scans share lines with a clean PDF.

I used it to check whether `kan_ft_gov1`, trained on notice text rendered in Nudi fonts, reads real scans better than `kan_ft_ofl4`.

**Result.** On lines held out from training, `kan_ft_gov1` reads the scans at 2.57% CER against 2.71% for `kan_ft_ofl4`, a gain of 0.14 points with a 95% interval of -0.06 to 0.33. It is ahead, but the gain is within the noise of 281 lines from 20 scans. Stock `kan` reads them at 3.39%.

## Sources

`scans.tsv` lists the scanned PDFs with their URL, an Internet Archive copy where one exists, and SHA-256. `pages.tsv` lists the pages with reference lines. Nothing from the documents is committed: no PDF, page image, reference line or OCR output.

The reference lines come from a separate tool that pairs each line of a scan's OCR with the closest line in the converted text of clean PDFs, keeping pairs that match at a ratio of 0.75 or higher. It is not published yet. Each line was paired against the readings of 3 models, `kan`, `kan_ft_ofl4` and `kan_ft_gov1`, and kept if any of them matched. Pairing against 1 model's reading would leave out the lines that model misreads badly.

## Method

**Lines.** `build.py` reads the paired lines from a JSON-lines file and drops:

- repeated lines on a page;
- lines whose clean side has a broken syllable: a sign at the start of a word, a vowel sign followed by another sign or a virama, or a virama followed by a sign or another virama;
- with `--held-out-from`, lines that share 20 characters with any training line, and shorter lines found whole in the training text. 91% of the first set of lines shared a stretch with the `kan_ft_gov1` training text, because notices repeat their wording. Scores on those lines would favor the model that saw them.

The broken-syllable check runs on NFC text, so a vowel sign written in 2 parts counts as 1.

**Images.** `build.py` fetches each PDF through the polite HTTP client, trying the archive copy first, and keeps a download only if it is a PDF. It renders each page with `pdftoppm` at 300 dpi in grayscale.

**OCR and scoring.** As in `pilots/notices`: Tesseract 5.5.5, `--oem 1 --psm 3`, then each reference line is matched to the closest stretch of the page's OCR and scored with kocr-text. The interval resamples documents 2000 times.

## Results

`results/scores.md` has every run and `results/scores.json` the error classes and the edits per document.

| Lines | Model | CER | WER | Akshara error rate |
|---|---|---|---|---|
| Model | CER | WER | Akshara error rate |
|---|---|---|---|
| `kan` | 3.39% | 12.44% | 4.55% |
| `kan_ft_ofl4` | 2.71% | 9.04% | 3.28% |
| `kan_ft_gov1` | 2.57% | 8.29% | 3.12% |

281 held-out lines from 68 pages of 20 scans. `kan_ft_ofl4` minus `kan_ft_gov1`: +0.14 CER points [-0.06, 0.33]. Stock `kan` minus `kan_ft_ofl4`: +0.68 [0.29, 1.25].

## Limits

- The lines are easy ones. A line is kept only if some model read it well enough to pair, so a page no model could read is missing, and the rates here are lower than on whole scans.
- The held-out set is small: 281 lines from 20 scans.
- No scan in the set is the same notice as a clean PDF. Pairs of a gazette scan and the digital issue of the same date would give whole pages of reference text.

## Reproducing

```sh
uv run python pilots/scans/build.py --truth LINES.jsonl --pick --held-out-from data/corpus/notices-train.tsv data/corpus/notices-dev.tsv
. scripts/heavy.sh && heavy 14400 uv run python pilots/notices/ocr.py --tessdata data/tessdata --pilot scans --model kan --model kan_ft_ofl4 --model kan_ft_gov1
uv run python pilots/notices/score.py --pilot scans --model kan --model kan_ft_ofl4 --model kan_ft_gov1
```
