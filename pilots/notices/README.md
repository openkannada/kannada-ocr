# Government notices: OCR against exact ground truth

Many of Karnataka's government notices are PDFs typed in legacy Nudi fonts. Their text layer holds glyph codes, and kannadi converts those to Unicode. That gives an exact reference for every page with no hand transcription: render the PDF page to an image, run OCR on the image, and compare the OCR with kannadi's conversion of the same page. Scans of printed notices, which have no text layer, are what the OCR will be used for, so the pages are also scored after the `print` degradation of `kannada_ocr.degrade`, which adds blur, noise, skew and JPEG loss.

I used this to compare Tesseract's stock `kan` model with `kan_ft_ofl4` (release v0.3.0) on notices, and to find the errors each one makes there.

**Result.** `kan_ft_ofl4` is better on notices: 1.74% CER on clean renders against 2.31% for stock `kan`, and 4.01% against 4.64% on the scan-like copies. The difference holds when documents are resampled. About 2 in 5 of stock `kan`'s extra errors come from 1 habit: it reads the anusvara ಂ as the Kannada zero ೦, 359 times on the clean pages. `kannada_ocr.cleanup.clean` (`kocr clean`) fixes that and leaves out the stray ZWNJ both models write after a word-final virama. That brings stock `kan` to 2.07% CER and its word error rate from 9.81% to 8.35%, still behind `kan_ft_ofl4`. It changes `kan_ft_ofl4`'s scores very little.

**`kan_ft_gov1`.** A model trained on notice text rendered in Nudi fonts (see `docs/training.md`) reads these pages at 1.42% CER on clean renders and 3.24% on the scan-like copies. Against `kan_ft_ofl4` that is 0.33 points better [0.18, 0.49] and 0.76 points better [0.55, 0.98]. None of these 63 documents was trained on, and training lines that share 20 characters with their text were dropped.

## Sources

`documents.tsv` lists 102 PDFs with their URL and SHA-256: 97 notices from district websites on the S3WaaS platform (`cdn.s3waas.gov.in`) and 5 from the Karnataka Gazette and the DPAL portal, fetched through the Internet Archive's copies. The archive URLs ask for the capture nearest to a date, so a newer capture could change a file; `fetch.py` reports a checksum that differs.

Nothing from the documents is committed: no PDF, page image, converted text or OCR output. The images are drawn with the Nudi fonts embedded in the PDFs, which have no license, and the notices' text can be rebuilt from the URLs. Only the lists, the scripts and the scores are here.

## Method

**Pages.** `build.py --pick` splits the first 4 pages of each document, converts them with the kannadi command-line tool, and keeps a page when all of these hold:

- kannadi converted it with no report: no unknown glyph and no malformed syllable;
- it has at least 300 Kannada characters, and they are at least 70% of its Kannada characters and Latin letters together;
- every legacy Kannada font it uses is embedded. Without the font file, Poppler draws the glyph codes as Latin letters, so the image would not show the reference text. 3 candidate pages failed this check. Only 1 of them, the cover of a 2017 gazette, would have been picked otherwise.

At most 2 pages per document are kept, those with the most Kannada first. That gives `pages.tsv`: 106 pages from 63 documents, 149,406 Kannada characters.

**Images.** `build.py` renders each page with `pdftoppm` at 300 dpi in grayscale, and makes the scan-like copy with the `print` profile, seeded by the page ID. With the same versions (Poppler 26.11.0, Pillow 13.0.0 and numpy 2.5.5 here) a rebuild gives the same images byte for byte.

**OCR.** `ocr.py` runs Tesseract 5.5.5 with LSTM only (`--oem 1`) and automatic page segmentation (`--psm 3`), 1 thread per process.

**Scoring.** `score.py` takes each line of the reference with at least 6 Kannada letters (4423 lines), matches it to the stretch of the page's OCR with the least edit distance, Kannada words only (`kannada_ocr.linematch`), and scores the pairs with kocr-text. Matching and the error classes use the normalized text without joiners, as the scorer does. The interval for the difference between the models resamples documents 2000 times.

Each reference line finds its own stretch, so OCR text that matches no reference line is never counted, such as words read twice or read from noise, and 2 lines can match the same stretch. Shorter lines, such as table cells with a few letters, are left out. The rates are best read as how well the text of each line is recovered.

## Results

`results/scores.md` has every run and `results/scores.json` the error classes, the commonest substitutions and the edits per document.

| Images | Model | CER | WER | Akshara error rate |
|---|---|---|---|---|
| clean | `kan` | 2.31% | 9.81% | 3.56% |
| clean | `kan` + cleanup | 2.07% | 8.35% | 2.75% |
| clean | `kan_ft_ofl4` | 1.74% | 6.92% | 2.32% |
| clean | `kan_ft_ofl4` + cleanup | 1.74% | 6.91% | 2.32% |
| scan | `kan` | 4.64% | 14.27% | 6.06% |
| scan | `kan` + cleanup | 4.47% | 13.26% | 5.49% |
| scan | `kan_ft_ofl4` | 4.01% | 11.61% | 4.88% |
| scan | `kan_ft_ofl4` + cleanup | 4.00% | 11.60% | 4.88% |
| clean | `kan_ft_gov1` | 1.42% | 5.31% | 1.79% |
| scan | `kan_ft_gov1` | 3.24% | 9.03% | 3.84% |

Stock `kan` minus `kan_ft_ofl4`, in CER points with a 95% interval: +0.56 [0.32, 0.86] on clean renders and +0.64 [0.31, 0.99] on scan-like copies; after the cleanup, +0.33 [0.13, 0.56] and +0.47 [0.19, 0.77].

## Errors that remain

- **Dropped letters.** About a quarter of `kan_ft_ofl4`'s edits are consonants left out and 17% are vowel signs left out. Some come from bold headings and tables, where whole words go missing.
- **Nudi letter shapes.** The commonest substitutions are ಕ read as ಠ (66 on clean pages), ದ as ಧ, ಖ as ಮ and ಷ as ಬ or ಪ. Most of the ಠ and ಮ errors are 1 land-records word, ಖುಷ್ಕಿ (dry land), read as ಮುಷ್ಠಿ or ಖುಷ್ಠಿ: Nudi's subscript ಕ looks like ಠ to a model trained without Nudi. A Tesseract `--user-words` list does not change the LSTM output, so a fix needs either a correction pass with a vocabulary of notice words or training lines in a typeface close to Nudi under an open license.
- **The scan-like copies are synthetic.** `pilots/scans` scores real scans.
- **The checked set is not a sample of all notices.** Pages that kannadi could not convert cleanly are left out, and so are scanned notices with no text layer.

## Reproducing

```sh
uv run python pilots/notices/fetch.py
cargo install --git https://github.com/openkannada/kannadi --rev eb58d28 kannadi-cli
uv run python pilots/notices/build.py --kannadi kannadi
. scripts/heavy.sh && heavy 3600 uv run python pilots/notices/ocr.py --tessdata data/tessdata
uv run python pilots/notices/score.py
```

`ocr.py` and `score.py` take `--model` once per model, and `--pilot scans` for the pages in `pilots/scans`.

`build.py --pick` writes `pages.tsv` again from the first 4 pages of every document. The pages here were converted with kannadi at eb58d28. `ocr.py` reads 424 page images. With 3 processes it took 7 minutes on an Apple Silicon Mac.
