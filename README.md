# PatchCheck

Which player reports should testers inspect after a game patch? PatchCheck ranks later Steam reviews against one official fix statement per game. The comparison separates what search retrieves from what a filter lets testers see.

**[Download the exact R6 snapshot](https://codeload.github.com/SPARTAN827/patchcheck-public/zip/808af333d8b7be309198ac9997b8a0c459d2f6c4)** · [Rebuild instructions](pipeline/README.md) · [Study guide](docs/STUDIES.md) · [AI and reference labels](AI-USE.md)

## Start here: check the saved results

Extract the complete ZIP. Open a terminal in the directory that contains `pipeline/`. With CPython 3.12 or newer, run:

    python3 -B pipeline/run.py check

On Windows with the Python launcher, use `py -3.12 -B pipeline/run.py check`. No extra packages, credentials or network are required for this check. The final line should read:

    PASS: saved records and projected selection only; no raw inputs or inference.

To rebuild candidate pools and rankings, follow [build and verify](pipeline/README.md). This requires external review files, two Python environments and local models. Neither path regenerates human judgments or calls the hosted assessor. The [R6 source tree](https://github.com/SPARTAN827/patchcheck-public/tree/808af333d8b7be309198ac9997b8a0c459d2f6c4) pins the calculation code and inputs. This branch adds navigation and provenance notes.

## Historical comparison (S1)

The November 3, 2026 experiment covers 60 games, 39,944 eligible statement-review pairs, and 1,215 distinct pairs in the returned results.

![Returned items and target-labeled items across 60 queries](docs/assets/results.png)

The context method returned 3 items and no items for 57 of 60 games. Its target yield exceeded RRF by 0.167 percentage points (paired sign-flip p = 1.0). These sparse results do not establish a performance advantage. The [reference labels](evaluations/2026-11-03/REFERENCE-PROVENANCE.md) support exploratory comparison, not independent validation or claims that a patch fixed an issue.

At equal retrieval depth (top ten fused results), both methods found one target. The extra strict-filter target was at fused rank 16. Keep standard search available when the filter returns nothing. A player report warrants follow-up, not a conclusion that a fix failed.

## Additional checks

### Recalculate S1–S7 without rebuilding the passage inventory

The command above already includes the saved-record analysis. To run just that analysis from the root:

    python3 -B replay/verify.py

[Study-by-study instructions and expected results](replay/README.md) · CPython 3.12+, standard library only. The December 12 supplement checks saved records, not an end-to-end model rerun. S6 covers summary arithmetic only. In the reserve games the queue displayed seven reports instead of 20; neither reader identified a supported lead. Fewer cards do not establish time savings or recall.

[Additional post hoc checks](replay/README.md#additional-post-hoc-checks) distinguish changes in the prompt from changes in what the tester sees. In the six-game pilot, allowing uncertain ongoing reports displayed the same five cards under either prompt. Both strict rules displayed none.

### Historical S1 only

Python 3.12 or newer; standard library only. From the repository root:

```sh
python3 evaluations/2026-11-03/reproduce_analysis.py --output replay.json
```

The command verifies 23 source files and reproduces the saved numerical comparison without network access. Choose a new output filename for each run.

## Repository

| Path | Contents |
|---|---|
| [docs/PIPELINE.md](docs/PIPELINE.md) | Method and source-code guide |
| [evaluations/2026-11-03/](evaluations/2026-11-03/) | Analysis code, deidentified reference codes and saved results |
| [evaluations/2026-11-02/evidence/](evaluations/2026-11-02/evidence/) | Frozen protocol, context prompt and run summaries |
| [DATA-SOURCES.md](DATA-SOURCES.md) | Dataset attribution and reuse boundaries |
| [AI-USE.md](AI-USE.md) | AI disclosure |

This repository contains code and a saved-data analysis subset. Full review archives, model environments, reports and presentation files are not included.
