# Rebuild the S1 candidates from review CSVs

This stage takes the [60 selected announcements](../../evaluations/2026-11-03/inputs/queries.json) as fixed. It runs language identification on the raw records. It does not select the announcements, run a relevance model or generate human judgments.

## Inputs

- Hisham Abdelqader (2025), *Steam Games Metadata and Player Reviews (2020–2024)*, [Mendeley Data v2](https://doi.org/10.17632/jxy85cr3th.2), [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/). Download **Game Reviews.zip** (publisher listing: 4,461,901,964 bytes), not games.json. Alternatively supply the directory containing the 60 unchanged CSVs listed in [members.csv](members.csv), directly or under a Game Reviews subdirectory. The script checks each uncompressed file against [the archive ledger](../../replay/s1-frame/archive.csv). It does not require the rest of the collection.
- Use the original [fastText language identification model](https://fasttext.cc/docs/en/language-identification.html), [lid.176.bin](https://dl.fbaipublicfiles.com/fasttext/supervised-models/lid.176.bin), not the compressed model. Expected SHA-256: `7e69ec5451bc261cc7844e49e4792a85d7f09c06789ec800fc4a44aec362764e`.
- Keep both inputs and the generated file **outside the repository**. The output contains player text and source row numbers. Do not upload it. See [data attribution](../../DATA-SOURCES.md).

## Commands

Run from the repository root, replacing the paths with local files. A dedicated environment avoids conflicts with the ranking dependencies. The screening calculation is offline once inputs and dependencies are available.

```sh
python3.12 -m venv ../screen-env
../screen-env/bin/python -m pip install -r pipeline/screen/requirements.txt
mkdir -p ../private-run
../screen-env/bin/python -B pipeline/screen/rebuild.py \
  --archive "/path/to/Game Reviews.zip" \
  --model /path/to/lid.176.bin \
  --output ../private-run/candidates.jsonl
```

On Windows use the environment's Scripts/python.exe and a single command line. The output directory must already exist. An existing file will not be overwritten. For reproducibility we tested CPython 3.12.3 on Linux x86-64. Other builds can differ in fastText floating-point scores. A digest mismatch is a failed exact reconstruction even when the counts agree.

## What gets checked

For each CSV, count rows from 1 after its header. Parse the English month/day/year date. For language identification only, replace line breaks with spaces, then predict the top language on the whole review in batches of 512. Drop empty reviews; keep English with score at least 0.80. Use creation dates strictly after the announcement's UTC date through day 90 inclusive. Within this window, keep the first source row for each exact review text using a SHA-256 digest of its original UTF-8 bytes. These dates do not establish the player's build, review edits or full 90-day coverage.

The script verifies counts for each game against [screening.csv](../../replay/s1-frame/screening.csv) and its last raw record date against the archive ledger. It writes UTF-8 JSON Lines sorted by query ID and record ID. It checks the complete output against the frozen candidate file's SHA-256:

```text
PASS: raw / English / eligible 657375 303692 39944 SHA256 9f608b2dc573e022f4c2d34c8bd0b45f9a6f72cbe2c64cad41bd8ef20d0c92eb
```

The reconstruction used 60 source CSVs (280,422,429 bytes) originally obtained as individual ZIP members. We did not re-download or validate the entire 4.46 GB archive in this check. The counts and candidate digest apply to this selection, not to the full Mendeley dataset.
