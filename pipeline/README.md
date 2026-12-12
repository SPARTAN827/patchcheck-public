# PatchCheck: rebuild the pipeline

Choose the check that corresponds to the claim. This is a reconstruction of a frozen study, not a new evaluation service. Nothing in these commands sends reviews to a model provider.

| Command | Inputs | Evidence if successful |
|---|---|---|
| **check** | This repository; CPython 3.12+ | Rebuild the projected S1 sampling frame and recalculate results from recorded decisions. No raw review reading, model execution or new labels. |
| **build** | Research inputs and two prepared Python environments below | Reclassify review language, rebuild candidates, run local BM25, MiniLM and RRF, rebuild the context batches and apply stored decision codes. |
| **verify** | Existing private build folder | Recheck query content, complete candidate file, ranks, scores, context input digests and outputs. Does not repeat model execution. |

## 1. Check the public snapshot first

Extract the **whole repository** (not just this folder). From the repository root:

    python3 -B pipeline/run.py check

This runs [source selection](upstream/README.md) and [saved-record analysis](../replay/README.md). The historical S1 replay remains unchanged. The public selection projection uses flags and saved gates, not a fresh reading of each announcement. The public verification data and scripts share a source; the checks guard against drift, not malicious replacement or incorrect judgments.

## 2. Rebuild from review CSVs and the local models

Use a Linux x86-64 host with CPython 3.12 and adequate CPU, disk and RAM. Do not share the work folder: it will contain player text and local paths. Use **separate** virtual environments: the tested screening and ranking stacks depend on different versions of NumPy.

1. Obtain *Game Reviews.zip* from [Mendeley Data v2](https://doi.org/10.17632/jxy85cr3th.2) and [lid.176.bin](https://dl.fbaipublicfiles.com/fasttext/supervised-models/lid.176.bin). See [data attribution](../DATA-SOURCES.md) and [screen setup](screen/README.md) for the screening environment. A directory of original, unmodified member CSVs also works. The 60-game run needs [these files](screen/members.csv). The complete window audit uses [all 211](frame-members.csv), including the reserve inputs.
2. Follow [retrieval setup](retrieval/README.md) to install the CPU stack and fetch only the 12 pinned MiniLM files. Set MODEL to the complete snapshot directory named with the full revision. The setup steps require access to the upstream distributions. Do not assume the recorded wheel versions are available for every platform.
3. Run from the repository root, changing paths to match your machine. The output must not exist. The paths below are examples.

```sh
python3.12 -B pipeline/run.py build \
      --archive "/data/Game Reviews.zip" --lid "/models/lid.176.bin" \
      --screen-python ../screen-env/bin/python --rank-python ../retrieval-env/bin/python \
      --model "$MODEL" --work ../private-build --all-windows --reserve
```

Use the two commands below to recheck without rerunning inference. The second prints the S2–S5 numerical breakdown.

    python3 -B pipeline/run.py verify --work ../private-build --reserve
    python3 -B replay/s2-s5/replay_s2_s5.py

Omit **--all-windows** to skip the extra 211-member audit. Omit **--reserve** from both commands to rebuild S1 only and use saved records for later studies. A failing build stops without overwriting existing files; use a fresh destination for a retry. This driver requires exact score equality. A platform difference can change floating-point values even when the top lists agree. See the standalone retrieval diagnostics before drawing conclusions. Never attach stored judgments to changed input cases.

## 3. What is rebuilt, and what stays fixed?

| Stage | Recomputed | Fixed inputs or limits |
|---|---|---|
| Steam news → S1 queries | Select from the 4,492 specific-span projections, apply full exclusion and ordering rules, test the decision sequence and compare all 60 queries. With authorized captures, first regenerate 33,482 updates and 8,403 proposed spans. | Use **--captures** followed by the original capture directories, or **--tables** followed by the five original update CSVs, as described in [upstream](upstream/README.md). Without those private inputs, quote text comes from the published queries. Scope and historical event decisions are recorded inputs in both modes. |
| Eligibility | **--all-windows** classifies 1,800,997 source rows, checks 827,908 rows passing the English screen and recomputes all 166 gate counts across 126 distinct game/date windows, including 54 below 20. Every selected CSV is screened again, not taken from a cached English subset. | Uncompressed file digests, original order and frozen query dates. The raw audit compares window counts to the gates, not a new choice of scope. |
| S1 ranking | 657,375 raw rows → 303,692 English → 39,944 candidates. Compute all 119,832 method scores and 47,176 semantic windows; compare complete ordered rank and score fingerprints. | Frozen tokenizer, encoder weights and settings. The ranking engine reads the pinned query file only after the regenerated query list equals it. |
| S1 context filter | Assemble 97 rank-hidden batches using the original preparation program. Compare each digest and the full ordered map of 2,899 pairs. Rejoin by ascending case ID, check rank and group, apply yes + ongoing in fused order (cap ten), compare all 1,803 display positions and the union of 1,215 pairs, including 76 audit overlaps. | The hosted assessor is **not called**. The input-batch hashes cover the original content and order. The two code fields are recorded decisions. No quote text from reviews or model rationales are distributed. |
| S2, S3, S5 | Recreate the audit draw, weights and display rules. | Stored judgments, rerun outputs and adopted references, not new prompt runs. |
| S4 and S7 | With **--reserve**, rebuild from [16 frozen queries](reserve.json). S4: 2,293 after within-game screening, minus 101 earlier matches = 2,192. S7: 7,704 minus 260 earlier and three across games = 7,441. Verify every rank and score, including 30 and 50 top-five positions respectively. | Query rosters remain fixed. Earlier-corpus exclusions are 1-based offsets within each date-eligible deduplicated game in source order. Provide **--cleaned /private/analysis_english.csv** to regenerate the earlier-corpus check using September original and cleaned text, S1 and, for S7, S4. Otherwise these offsets are saved inputs; overlaps with available pools are checked. The separate coded analysis omits the private reader keys and does not reproduce the private join. |
| S6 | Recalculate differences from reported medians. | No individual discovery records; participant behavior and timing cannot be regenerated. |

A new model run or new human judgments would be a **new experiment**. No single PASS establishes defect status, label independence or the completeness of a historical archive. The December 1 cutoff and December 12 supplements remain separate. Only the original internal saved-record package was tested on a second computer.

## 4. Follow one query

The first query in [queries.json](../evaluations/2026-11-03/inputs/queries.json) is E60-Q001, AppID 976590. Locate it in [the selection ledger](../replay/s1-frame/screening.csv) and [the archive digest list](../replay/s1-frame/archive.csv). The input member has 5,652 rows, 1,546 pass the English screen and 249 remain after the window and duplicate rules. The three rankings use the same 249 records. See [the original source code](../evaluations/2026-11-03/source/) and [the exact new context join](context.py). The original prompt and revised prompt are in [the historical evidence](../evaluations/2026-11-02/evidence/context-assessor-prompt.txt) and [the later replay](../replay/revised-assessor-prompt.txt). The scripts do not need a key or a network connection after inputs and environments are available.
