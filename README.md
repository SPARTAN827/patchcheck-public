# PatchCheck

Find player reviews about the specific problems described in game-fix announcements.

PatchCheck compares keyword retrieval (BM25), semantic retrieval, reciprocal-rank fusion (RRF), and RRF with a context filter. It helps inspect whether reviews describe the same issue and whether that issue is still occurring.

[Pipeline](docs/PIPELINE.md) · [Results](evaluations/2026-11-03/README.md) · [Run the analysis](evaluations/2026-11-03/REPRODUCTION.md)

## Submitted paper: Which Player Reports Should Testers Read After a Game Patch?

Evidence cutoff: December 1, 2026. [AI and label provenance](AI-USE.md) · [Seven-study results and limits](docs/STUDIES.md). Appendix C pins the public S1 replay to commit `f39ac761fc28882aa617f589288f53bb8b645964`. S2–S7 are summarized, not distributed as replay materials.

## Historical 60-game comparison (S1)

The November 3, 2026 experiment covers 60 games, 39,944 eligible statement-review pairs, and 1,215 distinct pairs in the returned results.

![Returned items and target-labeled items across 60 queries](docs/assets/results.png)

The context method returned 3 items and no items for 57 of 60 games. Its target yield exceeded RRF by 0.167 percentage points (paired sign-flip p = 1.0). These sparse results do not establish a performance advantage. The [reference labels](evaluations/2026-11-03/REFERENCE-PROVENANCE.md) support exploratory comparison, not independent validation or claims that a patch fixed an issue.

At equal retrieval depth (top ten fused results), both methods found one target. The extra strict-filter target was at fused rank 16. Keep standard search available when the filter returns nothing. A player report warrants follow-up, not a conclusion that a fix failed.

## Run locally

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
