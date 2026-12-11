# Government notices: OCR against exact ground truth

Karnataka's government notices are mostly PDFs typed in legacy Nudi fonts. Their text layer holds glyph codes, and kannadi converts those to Unicode. That gives an exact reference for every page with no hand transcription: render the PDF page to an image, run OCR on the image, and compare the OCR with kannadi's conversion of the same page. Scans of printed notices, which have no text layer, are what the OCR will be used for, so the pages are also scored after the `print` degradation of `kannada_ocr.degrade`, which adds blur, noise, skew and JPEG loss.

I used this to compare Tesseract's stock `kan` model with `kan_ft_ofl4` (release v0.3.0) on notices, and to find the errors each one makes there.

**Result.** `kan_ft_ofl4` is better on notices: 1.75% CER on clean renders against 2.33% for stock `kan`, and 4.02% against 4.65% on the scan-like copies. The difference holds when documents are resampled. Most of stock `kan`'s extra error is 1 habit: it reads the anusvara ಂ as the Kannada zero ೦, 356 times on the clean pages. `kannada_ocr.cleanup.clean` (`kocr clean`) fixes that and leaves out the stray ZWNJ both models write after a word-final virama, which brings stock `kan` to 2.12% CER and its word error rate from 9.88% to 8.61%. It changes `kan_ft_ofl4`'s scores very little.

## Sources

`documents.tsv` lists 102 PDFs with their URL and SHA-256: 97 notices from district websites on the S3WaaS platform (`cdn.s3waas.gov.in`) and 5 from the Karnataka Gazette and the DPAL portal, fetched through the Internet Archive's copies. The archive URLs ask for the capture nearest to a date, so a newer capture could change a file; `fetch.py` reports a checksum that differs.

Nothing from the documents is committed: no PDF, page image, converted text or OCR output. The images are drawn with the Nudi fonts embedded in the PDFs, which have no license, and the notices' text can be rebuilt from the URLs. Only the lists, the scripts and the scores are here.

## Method

**Pages.** `build.py --pick` splits the first 4 pages of each document, converts them with the kannadi command-line tool, and keeps a page when all of these hold:

- kannadi converted it with no report: no unknown glyph and no malformed syllable;
- it has at least 300 Kannada characters, and Kannada is at least 70% of its letters;
- every legacy Kannada font it uses is embedded. Without the font file, Poppler draws the glyph codes as Latin letters, so the image would not show the reference text. 1 page, the cover of a 2017 gazette, was dropped for this.

At most 2 pages per document are kept, those with the most Kannada first. That gives `pages.tsv`: 106 pages from 63 documents, 149,406 Kannada characters.

**Images.** `build.py` renders each page with `pdftoppm` at 300 dpi in grayscale, and makes the scan-like copy with the `print` profile, seeded by the page ID, so a rebuild gives the same images byte for byte.

**OCR.** `ocr.py` runs Tesseract 5.5.5 with LSTM only (`--oem 1`) and automatic page segmentation (`--psm 3`), 1 thread per process.

**Scoring.** `score.py` takes each line of the reference with at least 6 Kannada letters (4423 lines), matches it to the stretch of the page's OCR with the least edit distance, Kannada words only (`kannada_ocr.linematch`), and scores the pairs with kocr-text. The interval for the difference between the models resamples documents 2000 times. The error classes count edits on the normalized text without joiners, as the scorer does.

## Results

`results/scores.md` has every run and `results/scores.json` the error classes, the commonest substitutions and the edits per document.

| Images | Model | CER | WER | Akshara error rate |
|---|---|---|---|---|
| clean | `kan` | 2.33% | 9.88% | 3.58% |
| clean | `kan` + cleanup | 2.12% | 8.61% | 2.91% |
| clean | `kan_ft_ofl4` | 1.75% | 6.95% | 2.33% |
| clean | `kan_ft_ofl4` + cleanup | 1.74% | 6.91% | 2.31% |
| scan | `kan` | 4.65% | 14.34% | 6.08% |
| scan | `kan` + cleanup | 4.50% | 13.42% | 5.60% |
| scan | `kan_ft_ofl4` | 4.02% | 11.71% | 4.90% |
| scan | `kan_ft_ofl4` + cleanup | 4.00% | 11.63% | 4.88% |

Stock `kan` minus `kan_ft_ofl4`, in CER points with a 95% interval: +0.58 [0.34, 0.87] on clean renders and +0.63 [0.31, 1.00] on scan-like copies; after the cleanup, +0.38 [0.17, 0.62] and +0.51 [0.21, 0.82].

## Errors that remain

- **Dropped letters.** About a quarter of `kan_ft_ofl4`'s edits are consonants left out and 17% are vowel signs left out. Some come from bold headings and tables, where whole words go missing.
- **Nudi letter shapes.** The commonest substitutions are ಕ read as ಠ (66 on clean pages), ದ as ಧ, ಖ as ಮ and ಷ as ಬ or ಪ. Most of the ಠ and ಮ errors are 1 land-records word, ಖುಷ್ಕಿ (dry land), read as ಮುಷ್ಠಿ: Nudi's subscript ಕ looks like ಠ to a model trained without Nudi. A Tesseract `--user-words` list does not change the LSTM output, so a fix needs either a correction pass with a vocabulary of notice words or training lines in a typeface close to Nudi under an open license.
- **The checked set is not a sample of all notices.** Pages that kannadi could not convert cleanly are left out, and so are scanned notices with no text layer.

## Reproducing

```sh
uv run python pilots/notices/fetch.py
cargo install --git https://github.com/openkannada/kannadi --rev eb58d28 kannadi-cli
uv run python pilots/notices/build.py --kannadi kannadi
uv run python pilots/notices/ocr.py --tessdata data/tessdata
uv run python pilots/notices/score.py
```

`build.py --pick` writes `pages.tsv` again from the first 4 pages of every document. The pages here were converted with kannadi at eb58d28. `ocr.py` reads 424 page images. With 3 processes it took 7 minutes on an Apple Silicon Mac.
