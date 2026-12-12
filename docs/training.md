# Fine-tuning Tesseract for Kannada

This recipe fine-tunes the `kan` model from tessdata_best on a CPU with tesstrain. It costs nothing to run. Training runs in rounds and stops when the dev score stops improving, or at a wall-clock limit, and a rerun resumes after the last finished round. The defaults build `kan_ft_ofl4`, the release candidate for v0.3.0. It is the `kan_ft_ofl3` recipe (release v0.2.0) plus synthetic lines set in 2 revivals of old Kannada metal type, and `kan_ft_ofl3` is the `kan_ft_ofl2` recipe (release v0.1.0) without the books in `sources/excluded-training-books.json`.

## Steps

First follow the setup in the README: the `kocr-text` build, `kan.traineddata` in `data/tessdata`, the MILE clones and the 2 text dumps. Training also needs Tesseract's training tools (`lstmtraining`, `combine_tessdata`, `dawg2wordlist`). Homebrew's `tesseract` includes them; on Linux they need a Tesseract build with the training tools.

```sh
uv run kocr fonts                      # the 10 OFL font families and the 2 revival fonts
uv run kocr bench                      # the evaluation sets; their dev books score each round
uv run kocr corpus                     # text lines for rendering
uv run kocr synth --name synth-v0 --count 17700
uv run kocr synth --name synth-v1-ofl --seed 1 --profile-weights 0.1 0.3 0.6 --count 40000
uv run kocr synth --name synth-v2-revival --seed 2 --profile-weights 0.1 0.3 0.6 --count 30000 --fonts revival --tracking 0.1
uv run kocr wslines --fetch-only --pages-per-book 120                                 # 1 request per second
uv run kocr wslines --pages-per-book 120 --name wikisource-lines-120                  # Tesseract finds the lines
./scripts/train-tesseract.sh           # ground truth, tesstrain, training in rounds, then data/tessdata/kan_ft_ofl4.traineddata
./scripts/eval-tesseract-ft.sh kan_ft_ofl4   # dev sets next to the start model, then the test sets
uv run kocr report
```

These steps follow the `kan_ft_ofl4` recipe, and the result will be close to it, though not identical. `kan_ft_ofl4`, `kan_ft_ofl3` and `kan_ft_ofl2` used the 17,608 OFL lines of a `synth-v0` of 49,581 lines rendered with `--fonts unicode`, which also needs `kocr fonts --kagapa`. `--fonts ofl`, now the default, renders every line in an OFL font, so `--count 17700` gives about as many OFL lines, in different samples, under the same license. `kocr tesstrain-gt` takes every OFL line of each synthetic set.

`train-tesseract.sh` reads these environment variables:

| Variable | Default | Meaning |
|---|---|---|
| `MODEL` | `kan_ft_ofl4` | model name; the result is `data/tessdata/$MODEL.traineddata` |
| `LEARNING_RATE` | `stored` | `lstmtraining` learning rate, or `stored` for the rate stored in the start model |
| `ROUND_LINES` | 10000 | training lines per round; the model is scored on dev after each one |
| `MAX_ROUNDS` | 12 | most rounds to train |
| `PATIENCE` | 2 | stop after this many rounds without a dev gain of 0.1 points of CER |
| `TRAIN_SECONDS` | 21600 | wall-clock limit for 1 run of `kocr tesstune` |
| `GT_ARGS` | `--synth synth-v0 synth-v1-ofl synth-v2-revival` | `kocr tesstrain-gt` options; its own defaults are `--lines wikisource-lines-120 --synth synth-v0 synth-v1-ofl --kagapa 0`, the `kan_ft_ofl3` mix |
| `MAKE` | `gmake` | GNU make 4.2 or newer; `make` on most Linux systems |

The script needs GNU make 4.2 or newer: `brew install make` on macOS gives `gmake`. It clones tesstrain into `data/tools/tesstrain` and checks out commit `405346a3a67d8e4e049341d1da6a4b752e0b8351` (Apache 2.0). `kocr tesstrain-gt` downloads 3 langdata files from `tesseract-ocr/langdata_lstm` at commit `07930fd9f246622c26eb5de794d9212ceac432d3` through the polite HTTP client.

`kan_ft`'s mix needs `GT_ARGS="--lines wikisource-lines --synth synth-v0 --kagapa 6000"`, and before it `kocr fonts --kagapa`, a `synth-v0` rendered with `--fonts unicode`, `synth-v0-nudi` and the 40-page `wikisource-lines`. Its Nudi lines make a model that cannot be published.

## Retraining without excluded books

`sources/excluded-training-books.json` lists books that must not be trained on. It holds ಸಂದೇಶದ ಕಥೆಗಳು (2001), which `kan_ft_ofl2` in release v0.1.0 was trained on; its public-domain tag on Commons is probably wrong. The next release is retrained without it, with the same recipe under a new model name:

```sh
MODEL=kan_ft_ofl3 GT_ARGS="--synth synth-v0 synth-v1-ofl" ./scripts/train-tesseract.sh   # ground truth without excluded books, then training in rounds
./scripts/eval-tesseract-ft.sh kan_ft_ofl3
uv run kocr report
```

- The new name matters. `train-tesseract.sh` reuses an existing `$MODEL-ground-truth` folder, and the `kan_ft_ofl2` one still holds the excluded book's lines.
- `kocr tesstrain-gt` drops the lines of excluded books from `wikisource-lines-120`, so the line set does not need to be rebuilt. A rebuild with `kocr wslines --pages-per-book 120 --name wikisource-lines-120` skips those books too.
- It is a heavy run with the same data needs as the steps above: ground truth, packing, then rounds of about 17 minutes each on the Mac used for `kan_ft_ofl2`. Run it when the machine is free. It was run on 2026-11-18 as `kan_ft_ofl3`, released as v0.2.0; "The `kan_ft_ofl3` run" below has the results.
- A new model needs a new release, with its own SHA-256, scores and model card entry. The v0.1.0 release asset stays as published.

## Training data

The defaults, which `kan_ft_ofl4` used. `kan_ft_ofl3` had the same without `synth-v2-revival`, and `kan_ft_ofl2` also had the excluded book's 1659 lines, for 94,973 Wikisource lines.

| Source | Lines | Use |
|---|---|---|
| `wikisource-lines-120`: Wikisource lines from books outside the benchmark, less excluded books | all, 93,314 | training |
| `synth-v0` lines in the 10 OFL font families, with scan and letterpress damage | all, 17,608 | training |
| `synth-v1-ofl`, OFL fonts, 60% letterpress damage | all, 39,964 | training |
| `synth-v2-revival`, the 2 revival fonts, 60% letterpress damage, letter spacing on half the lines | all, 29,237 | training |
| Wikisource lines from the benchmark's dev books | all, 1235 | checkpoint evaluation |
| `mile-lines` dev split | 300 sampled | checkpoint evaluation |

`kan_ft` also had 6000 sampled lines in KaGaPa's Unicode Nudi fonts and 6000 in legacy Nudi fonts, and the 40-page Wikisource lines.

No test-split book is used. Wikisource lines that share a 20-character window with any benchmark reference are dropped.

### Wikisource lines

`kocr wslines` takes up to 40 proofread pages (`--pages-per-book`, 120 for `kan_ft_ofl2`) from each Kannada Wikisource book outside the benchmark, and 15 from each benchmark dev book. It fetches each scan at 1280 pixels wide. Tesseract finds the printed lines, and `align.py` labels each one with the stretch of proofread text that is closest to Tesseract's reading by edit distance. Labels start and end between kannadi aksharas, because old Kannada print often breaks a word across lines without a hyphen. A line is dropped if its reading is far from the text, if its first or last characters disagree with the label, or if it ends in a hyphen.

35% of lines also get a copy shrunk to 500 pixels of page width, the narrowest of the `wikisource-old` scans, so the model sees that resolution as well.

The labels are only as good as the proofreading. In a visual check of 16 aligned dev lines, 15 had the right start and end, and 3 carried a typo that was already in the Wikisource text.

### Labels for Tesseract

Labels are put in the canonical form of kannadi's normalization profile, which removes a ZWNJ after a word-final virama, turns a ZWJ between a virama and a consonant into ZWNJ, and writes the non-arkavattu ರ as ರ + ZWJ + virama; then they are put in the units Tesseract's Kannada unicharset can encode. A virama that is not followed by a consonant gets a ZWNJ after it (U+0CCD U+200C), which is how that unicharset writes an explicit virama; `lstmtraining` cannot encode a bare one. A ZWNJ between a virama and a consonant is dropped, since it cannot be encoded either. In a 400-line smoke test the first rule cut the skipped lines from 21% to 1.3%, mostly English loanwords that end in a consonant. Scoring removes ZWNJ, so neither change alters what is scored. Labels can hold ರ + ZWJ + virama since kannadi 93fa091; the models up to `kan_ft_ofl3` were trained before that. The `kan_ft_ofl4` unicharset encodes ZWJ + virama as 1 unit, so those labels train.

### From lines to `.lstmf`

tesstrain makes 1 `.lstmf` per line with 1 Tesseract call each, which ran at about 6 lines per second on the Mac used here: 3 hours for this data. `kocr tesstrain-pack` instead writes 400 lines at a time into a multi-page TIFF with 1 WordStr box file, in the format of tesstrain's `generate_wordstr_box.py` plus a page number, and runs Tesseract once per pack. Lines are ordered by a hash of their names, so each pack mixes the sources, and a rerun keeps finished packs. tesstrain still builds the unicharset and the proto model.

## Training

tesstrain merges the start model's unicharset with the new characters, and builds a proto model with the start model's word, number and punctuation lists. The base `kan` model has no ಋ, ಙ or ಽ; fine-tuning adds them. `lstmtraining` continues from the `kan` LSTM with `OMP_THREAD_LIMIT=2` and `--max_image_MB 1000`, and writes a checkpoint every 100 iterations. With `LEARNING_RATE=stored`, the default, it keeps the rate stored in the start model. With a number, it is passed as `--learning_rate` together with `--reset_learning_rate`; without that flag `lstmtraining` ignores `--learning_rate` and keeps the stored rate. `kan_ft` and `kan_ft_ofl` were trained at the stored rate for that reason, and a sweep over 3 rates gave identical models, which is how this was found.

The checkpoint evaluation list holds only dev lines. `lstmtraining` keeps the checkpoint with the lowest training error, which says little about books it has not seen, so `kocr tesstune` trains in rounds instead. After each round it converts the checkpoint to a model and scores it on 600 `mile-lines` dev lines and the 32 `wikisource-old` dev pages in page mode 4. The score is the mean of the 2 CERs. Training stops after `PATIENCE` rounds without a gain, and the best round becomes the model. Rounds are recorded in `tune-stored/rounds.json`, or `tune-lr<rate>/rounds.json` for a set rate, under the model's folder, so a rerun resumes after the last finished round, and a rerun with a higher `MAX_ROUNDS` continues a run that stopped at its round limit.

`kan_ft` was trained before `kocr tesstune` existed, with 1 run of `lstmtraining` to 60,000 lines; its model is the last checkpoint.

## The `kan_ft` run

Run on 2026-11-16 with the script of that day, `MAX_ITERATIONS=60000` and the default sources: 66,661 training lines (37,053 Wikisource, 17,608 OFL, 6000 Unicode Nudi, 6000 legacy Nudi) and 1535 dev lines (1235 Wikisource, 300 MILE). Packing took 167 training and 4 dev `.lstmf` files.

- 60,000 training lines, about 0.9 of an epoch, in 97 minutes with 2 threads: about 10 lines per second.
- 0.3% to 0.9% of lines per 100 were skipped because their label could not be encoded.
- Training BCER fell from 12.6% at 100 lines to about 4.4% at the end.
- Dev BCER, which lstmtraining first reports at 13,400 lines, fell from 6.9% to 6.0%, and dev BWER from 24.7% to 23.2%. It was still falling slowly, so a longer run may help.

The checkpoints take 645 MB and the packs 1.6 GB; both stay under `data/`.

### Results

Dev books, from `uv run kocr report --split dev`, next to the start model:

| Set | Items | `kan` CER | `kan_ft` CER | `kan` WER | `kan_ft` WER |
|---|---|---|---|---|---|
| mile-lines | 600 of 1977 | 5.8% | 3.5% | 27.8% | 18.0% |
| wikisource-old, psm 3 | 32 | 12.4% | 9.8% | 48.2% | 41.6% |
| wikisource-old, psm 4 | 32 | 11.4% | 8.8% | 47.8% | 41.0% |

Test split, on the fixed samples every model shares. The full-set rows are in the README.

| Set | `kan` | `kan_ft` | dots.mocr |
|---|---|---|---|
| mile-lines, 600 lines | 3.8% | 2.8% | **2.0%** |
| degraded-words, 400 words | 24.4% | **17.4%** | 29.1% |
| wikisource-old, 60 pages, psm 4 | 8.7% | **5.8%** | 7.0% |
| mile-pages, 30 pages, psm 3 | 7.3% | 5.5% | **4.3%** |

Where it wins and where it loses:

- It is better than `kan` on every set and on 17 of the 18 old-print test books; the 18th is a tie.
- On degraded words it beats `kan` by 7 points of CER and dots.mocr by 11.7, and it never writes another script.
- On old print it beats dots.mocr on average, but by book only on 11 of 18. dots.mocr is far better on the oldest type: 3.4% against 11.1% on the 1868 Canarese selections, and 7.9% against 15.6% on ಇಂದ್ರವಜ್ರ.
- dots.mocr is still better on modern print, on lines and on pages. By book, `kan_ft` is better on 8 of 26 MILE line books and 6 of 19 MILE page books.
- Its Wikisource training lines come from later books in similar typefaces, with the same transcription conventions as `wikisource-old`, though no test book is used. Part of the old-print gain may come from that match.
- It reads about 30 times faster than dots.mocr on the same Apple Silicon Mac: 1.2 seconds per old-print page against 39.

It was trained with KaGaPa Nudi fonts, whose archive has no license, so it is not published.

## The `kan_ft_ofl` run

`kan_ft_ofl` leaves out both Nudi sources (`--kagapa 0`, now the default), so every training line is Wikisource text or an OFL font, and the model can be released. It was trained like `kan_ft`, with 1 run to 60,000 lines.

| Set | `kan` | `kan_ft` | `kan_ft_ofl` | dots.mocr |
|---|---|---|---|---|
| mile-lines, 600 lines | 3.8% | 2.8% | 2.8% | **2.0%** |
| degraded-words, 400 words | 24.4% | **17.4%** | 20.3% | 29.1% |
| wikisource-old, 60 pages, psm 4 | 8.7% | **5.8%** | **5.8%** | 7.0% |

It matches `kan_ft` on lines and old pages. It loses 2.9 points on degraded words, which are the set closest to the Nudi typefaces.

## The `kan_ft_ofl2` runs

`kan_ft_ofl2` adds more of both kinds of training data and keeps the license of `kan_ft_ofl`:

- Wikisource lines from up to 120 pages per book in place of 40: 94,973 lines from 33 books outside the benchmark, plus 1235 dev lines from the 4 dev books. Labels with letters of another Indic script are dropped, since some proofread pages keep Telugu or Sinhala letters left by old OCR.
- `synth-v1-ofl`: 39,964 lines in the OFL fonts, rendered with `--seed 1 --profile-weights 0.1 0.3 0.6 --fonts ofl`, so 60% of lines get letterpress damage.
- The 17,608 `synth-v0` OFL lines, as before.

That is 152,545 training lines in 382 packs. A sweep trained 3 rounds of 10,000 lines at each learning rate. Mean dev CER, in percent:

| Learning rate | 10,000 lines | 20,000 | 30,000 | mile-lines at 30,000 | wikisource-old at 30,000 |
|---|---|---|---|---|---|
| 0.0001 | 6.86 | 6.47 | 6.39 | 3.73 | 9.06 |
| 0.0003 | 6.53 | 6.40 | 6.39 | 3.62 | 9.17 |
| 0.001 | 7.00 | 6.50 | 6.46 | 3.61 | 9.32 |
| stored in `kan` | 6.71 | 6.41 | 6.33 | 3.69 | 8.96 |

At 30,000 lines the 4 settings are within 0.13 points, about the noise of the dev set. Higher rates help modern lines a little and hurt old print a little. The stored rate was best, so the final run continued it with `LEARNING_RATE=stored`.

That run stopped after 6 rounds. Round 4, at 40,000 lines, was best, with a mean dev CER of 6.15%: 3.59% on `mile-lines` and 8.71% on `wikisource-old`. Rounds 5 and 6 scored 6.20% and 6.19%. Each round of 10,000 lines took about 17 minutes, scoring included.

Test split, on the fixed samples:

| Set | `kan` | `kan_ft` | `kan_ft_ofl` | `kan_ft_ofl2` | dots.mocr |
|---|---|---|---|---|---|
| mile-lines, 600 lines | 3.8% | 2.8% | 2.8% | 2.8% | **2.0%** |
| degraded-words, 400 words | 24.4% | 17.4% | 20.3% | **16.7%** | 29.1% |
| wikisource-old, 60 pages, psm 4 | 8.7% | **5.8%** | **5.8%** | 5.9% | 7.0% |
| mile-pages, 30 pages, psm 3 | 7.3% | 5.5% | 5.4% | 5.4% | **4.3%** |

On the full sets `kan_ft_ofl2` scores 3.1% on `mile-lines`, 17.6% on `degraded-words`, 6.9% on `wikisource-old` in page mode 4 and 5.6% on `mile-pages`.

What the extra data did:

- The letterpress lines won back the degraded words that `kan_ft_ofl` lost without the Nudi fonts, and a little more: 16.7% against 20.3% and 17.4%.
- 2.6 times as many Wikisource lines left old print where it was. On dev, `kan_ft_ofl` and `kan_ft_ofl2` both score about 6.15%. Old print seems limited by something other than the amount of matching text, such as layout or the oldest typefaces.

By book, in page mode 4, `kan_ft_ofl2` is better than `kan` on 17 of the 18 old-print books and ties on the 18th. Against `kan_ft` it is better on 7, worse on 7 and level on 4. All but 1 differ by 0.6 points or less; ಸುಶೀಲೆ is 1.2 points worse. It beats dots.mocr on 11 of 18. Its worst books are the ones `kan_ft` also reads worst:

| Book | `kan` | `kan_ft` | `kan_ft_ofl2` | dots.mocr |
|---|---|---|---|---|
| ಇಂದ್ರವಜ್ರ | 22.8% | 15.6% | 15.7% | **7.9%** |
| ಕರ್ನಾಟಕ ಗತವೈಭವ | 15.6% | 15.6% | 15.6% | 25.0% |
| ಸುಶೀಲೆ | 15.1% | 11.8% | 13.0% | **8.2%** |
| Canarese selections, 1868 | 13.2% | 11.1% | 10.5% | **3.4%** |
| ಪರಂತಪ ವಿಜಯ ೨ | 12.5% | 7.8% | 8.1% | **3.9%** |

On MILE, `kan_ft_ofl2` is better than `kan` on 22 of 26 line books and 16 of 19 page books, and better than dots.mocr on 6 of 26 and 6 of 19. Its weakest MILE book is Kan_169, at 20.5% on pages against 13.0% for dots.mocr.

`kan_ft_ofl2` was released as v0.1.0: it uses no Nudi font, and on every set its CER is lower than `kan_ft`'s or within 0.1 points of it.

## The `kan_ft_ofl3` run

`kan_ft_ofl3` is `kan_ft_ofl2` without ಸಂದೇಶದ ಕಥೆಗಳು (2001), the book in `sources/excluded-training-books.json`. It ran on 2026-11-18 with `MODEL=kan_ft_ofl3 ./scripts/train-tesseract.sh` and everything else at the defaults. `synth-v1-ofl` was rebuilt first with its original arguments and came out at the same 39,964 lines.

- Training lines: 93,314 Wikisource lines from 32 books, 17,608 `synth-v0` OFL lines and 39,964 `synth-v1-ofl` lines, in 378 packs. The Wikisource lines are the 94,973 of `kan_ft_ofl2` less the excluded book's 1659.
- Mean dev CER by round: 6.73% at 10,000 lines, 6.30% at 20,000, 6.24% at 30,000 and 6.27% at 40,000. Training stopped there, and the round at 30,000 lines became the model. `kan_ft_ofl2` scored 6.33% at 30,000 lines and 6.15% at 40,000.
- The whole run, from rebuilding `synth-v1-ofl` to the last test set, took 2 hours 13 minutes.

Test split, on the fixed samples:

| Set | `kan` | `kan_ft_ofl2` | `kan_ft_ofl3` | dots.mocr |
|---|---|---|---|---|
| mile-lines, 600 lines | 3.8% | 2.8% | 2.8% | **2.0%** |
| degraded-words, 400 words | 24.4% | **16.7%** | 17.0% | 29.1% |
| wikisource-old, 60 pages, psm 4 | 8.7% | **5.9%** | 6.0% | 7.0% |
| mile-pages, 30 pages, psm 3 | 7.3% | 5.4% | 5.4% | **4.3%** |

On the full sets `kan_ft_ofl3` scores 3.2% on `mile-lines`, 18.3% on `degraded-words`, 7.1% on `wikisource-old` in page mode 4 and 5.7% on `mile-pages`, 0.1 to 0.7 points above `kan_ft_ofl2`. Its WER on degraded words is lower: 80.3% against 86.2% on the shared 400.

By book, in page mode 4, it is better than `kan` on 17 of the 18 old-print books and ties on the 18th, and better than dots.mocr on 11 of 18. Against `kan_ft_ofl2` it is better on 5, worse on 11 and level on 2. The worse ones are within 0.4 points, and ಇಂದ್ರವಜ್ರ is 0.7 points better. On MILE it is better than `kan` on 24 of 26 line books and 15 of 19 page books.

`kan_ft_ofl3` scores a little lower than `kan_ft_ofl2`. Part of the gap may be run-to-run variance: the learning-rate sweep for `kan_ft_ofl2` gave runs up to 0.13 points of dev CER apart, but the recipe was not repeated with another seed, so this is not measured. `kan_ft_ofl3` is released as v0.2.0 because its training data no longer includes a book whose license is in doubt.

## The `kan_ft_ofl4` run

`kan_ft_ofl4` adds synthetic lines set in old type to the `kan_ft_ofl3` recipe. Everything else is the same: start model, stored learning rate, Wikisource lines and the 2 earlier synthetic sets. It ran on 2026-12-03 with the defaults of `train-tesseract.sh`.

Why old type: on the 118 old-print pages of the [Kannada OCR benchmark](https://github.com/openkannada/kannada-ocr-benchmark), `kan_ft_ofl3` got 7.4% of characters wrong. Wrong consonants were the largest kind of error (19%), then inserted spaces (16%), then errors next to a virama, in conjuncts (15%). ಶ read as ಕ alone was 126 errors, mostly in 5 books printed from 1913 to 1916. ೞ and ಱ were rare, 7 characters in all. The Google fonts are modern designs, and the Wikisource training books were printed from 1951 on, so the model had never seen 19th-century letterforms.

- `synth-v2-revival`: 29,237 lines rendered with `--seed 2 --profile-weights 0.1 0.3 0.6 --count 30000 --fonts revival --tracking 0.1`. 15,349 are set in Karnata F Kittel and 13,888 in Karnata Wesleyan Mission Press. 17,575 have letterpress damage, 8887 scan damage and 2775 none. Half have up to 0.1 em of extra letter spacing. 763 lines were skipped for missing or blank glyphs, mostly punctuation the revival fonts lack. 17 lines set in Wesleyan carry a nukta (ಜ಼, ಫ಼) in the label that the font drew with no ink: the blank-sign check that now catches it came after the set was built. That is 17 of 180,123 training lines, and the model was kept. Rebuilding the set with the current code sets those 17 lines in Kittel or skips them, and leaves every other line as it was.
- Training lines: 93,314 Wikisource lines, 17,608 `synth-v0` OFL lines, 39,964 `synth-v1-ofl` lines and the 29,237 new ones, 180,123 in all, in 451 packs.
- Mean dev CER by round: 6.40% at 10,000 lines, 6.23% at 20,000, 6.14% at 30,000, 6.08% at 40,000 and 6.16% at 50,000. Rounds 4 and 5 did not beat round 3 by 0.1 points, so training stopped, and round 4, at 40,000 lines, became the model. On its dev sets it scored 3.41% on `mile-lines` and 8.74% on `wikisource-old`, against 3.55% and 8.92% for `kan_ft_ofl3`'s best round.
- The run took 2 hours 24 minutes, from rendering the new set to the last test set, on a machine shared with other jobs.

Test split, all on Tesseract 5.5.5 except the line and word rows of `kan_ft_ofl3`, which are from 5.5.4:

| Set | `kan` | `kan_ft_ofl3` | `kan_ft_ofl4` | dots.mocr |
|---|---|---|---|---|
| mile-lines, 600 lines | 3.8% | 2.8% | 2.7% | **2.0%** |
| degraded-words, 400 words | 24.4% | 17.0% | **14.8%** | 29.1% |
| wikisource-old, 60 pages, psm 4 | 8.7% | 5.9% | **5.8%** | 7.0% |
| mile-pages, 30 pages, psm 3 | 7.3% | 5.4% | 5.5% | **4.3%** |

On the full sets `kan_ft_ofl4` scores 3.1% on `mile-lines`, 15.8% on `degraded-words`, 6.8% on `wikisource-old` in page mode 4 and 5.7% on `mile-pages`. Against `kan_ft_ofl3` that is 0.1 points better, 2.5 better, 0.2 better and level; the page sets compare both on Tesseract 5.5.5, and the line and word sets compare with `kan_ft_ofl3` on 5.5.4. WER on degraded words fell from 84.1% to 73.9%.

On the Kannada OCR benchmark, page mode 4, `kan_ft_ofl4` minus `kan_ft_ofl3`, both on Tesseract 5.5.5, in points of CER with 95% intervals from resampling books:

| Subset | Pages | CER difference | WER difference |
|---|---|---|---|
| modern | 37 | -0.04 [-0.12, 0.12] | -0.2 [-0.7, 0.6] |
| old | 118 | -0.43 [-0.71, -0.21] | -2.6 [-3.7, -1.6] |
| degraded | 80 | -0.23 [-0.59, 0.01] | -1.2 [-2.6, -0.1] |
| all | 235 | -0.29 [-0.52, -0.13] | -1.7 [-2.5, -1.0] |

The rule for releasing it was set before the run: the interval on old print must lie below 0, and the interval on modern print must not show it worse. Both hold. Page mode 3 gives the same picture: -0.42 [-0.72, -0.19] on old print.

What changed on the Kannada OCR benchmark's old print, in errors: ಶ read as ಕ fell from 126 to 57, wrong consonants from 1884 to 1618, errors next to a virama from 1526 to 1233, and inserted spaces from 1629 to 1522. Deleted spaces rose from 425 to 487, and ಆ read as ಅ from 49 to 64. Books printed before 1900 went from 6.2% to 5.5%. By book, it is better on 24 of 33 old-print books and worse on 8, by at most 0.4 points.


## The `kan_ft_gov1` run

`kan_ft_gov1` continues from `kan_ft_ofl4` on text from Karnataka government notices, set in the Nudi fonts most of them were typed in. It is for reading scanned government documents. It is not published: the Nudi fonts have no license, and models trained on their renders stay local, as `kan_ft` did. It ran on 2026-12-12.

**Text.** `pilots/notices/training-documents.tsv` lists 774 notices with clean converted text, by URL and SHA-256: legacy-font PDFs converted with kannadi and Unicode PDFs read from their text layer. The 63 documents of `pilots/notices` are not among them. `kocr notice-lines` cut them into 259,368 training lines from 697 documents and 32,346 dev lines from 77, split by a hash of the document ID. It keeps lines of 8 characters or more that are at least 60% Kannada and hold no U+FFFD. It drops lines that share 20 characters with the `pilots/notices` reference text or any benchmark set, and dev lines already in train.

**Images.** `kocr synth --fonts legacy` rendered the lines in the Nudi fonts through kannadi's Unicode to Nudi mapping. Most lines got the new `scan` profile, which imitates an office printout that was scanned: toner spread, table rules near the text, a stamp arc, skew up to 2 degrees, blur, downscaling, noise, and binarizing or JPEG loss.

```sh
uv run kocr fonts --kagapa
uv run kocr notice-lines --texts TEXTS --refs data/pilots/notices/gt
uv run kocr synth --name synth-gov-nudi --fonts legacy --lines data/corpus/notices-train.tsv --count 24000 --profile-weights 0.1 0.2 0 0.7 --seed 1
uv run kocr synth --name synth-gov-dev --fonts legacy --lines data/corpus/notices-dev.tsv --count 1500 --profile-weights 0 0.3 0 0.7 --seed 2
uv run kocr synth-bench synth-gov-dev notices-dev --split dev
START_MODEL=kan_ft_ofl4 MODEL=kan_ft_gov1 ROUND_LINES=5000 MAX_ROUNDS=10 PATIENCE=2 TRAIN_SECONDS=28800 \
GT_ARGS="--ws 20000 --ofl 4000 --synth synth-v1-ofl synth-v2-revival --nudi-synth synth-gov-nudi" \
TUNE_ARGS="--dev-set mile-lines:600 --dev-set wikisource-old::4 --dev-set notices-dev:500" \
./scripts/train-tesseract.sh
```

`TEXTS` is a folder with 1 text file per document. `START_MODEL` builds the proto model from `kan_ft_ofl4`, so the unicharset starts from its 282 symbols, and training continues from its network; with the default `kan` the unicharset had 235, and 47 symbols would have been lost. The script stops if a model folder holds a proto model built from another start model. The run itself passed the start network and base with `--start` and `--base`, which is what `--start-model` now does by default.

**Mix.** 21,798 Nudi lines (2,202 of 24,000 were skipped, for glyphs a font does not draw or text kannadi cannot write in Nudi), 19,979 Wikisource lines, and 4,000 lines from each of `synth-v1-ofl` and `synth-v2-revival`, so the model keeps what it learned on old and modern print. The rendered `synth-gov-dev` set gave 1,286 dev lines.

**Training.** Rounds of 5,000 lines, scored after each on 600 dev lines of `mile-lines`, the `wikisource-old` dev pages in page mode 4 and 500 of the notice dev lines. It stopped after 7 rounds and kept round 6, at 30,000 lines.

| Dev set | `kan_ft_ofl4` | `kan_ft_gov1` |
|---|---|---|
| notices-dev, 500 lines | 13.17% | 5.44% |
| mile-lines, 600 | 3.41% | 3.47% |
| wikisource-old, psm 4 | 8.74% | 8.47% |

**Test sets**, CER on Tesseract 5.5.5:

| Set | `kan_ft_ofl4` | `kan_ft_gov1` |
|---|---|---|
| mile-lines, 6295 | 3.10% | 3.01% |
| degraded-words, 1685 | 15.83% | 17.27% |
| wikisource-old, 144, psm 4 | 6.84% | 6.85% |
| mile-pages, 190 | 5.71% | 5.55% |
| `pilots/notices`, clean renders | 1.74% | 1.42% |
| `pilots/notices`, scan-like copies | 4.01% | 3.24% |
| `pilots/scans`, held-out lines | 2.71% | 2.57% |

On degraded words `kan_ft_gov1` is worse: 425 words get worse and 276 better, and without punctuation the CER is 16.07% against 14.59%. The degraded-words set is word crops from 1 damaged old book. `kan_ft_ofl4` stays the general model, and `kan_ft_gov1` is for government documents.
