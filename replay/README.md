# Recalculate PatchCheck results

Download the entire repository ZIP and extract it. From its root, with CPython 3.12 or later, run:

    python3 -B replay/verify.py

On Windows use `py -3.12 -B replay/verify.py`. No installation, account, network, API key or external dataset is needed for these calculations. Use an unmodified extraction; line-ending conversions can affect exact file checks. Do not use Python optimization. The command checks SHA-256 digests, calls the original S1 verifier in a temporary directory, then checks the additional studies. A successful run ends with **PASS: saved records only**. Failure indicates an integrity, environment or numerical problem, not a new estimate. Do not regenerate checksums to suppress a failure.

## What the numbers mean

The original study record closes on December 1, 2026. The S1 recheck, S7 reading results and additional diagnostics are December 12 supplements. P is a target under S1 or a supported investigation lead under the later study's rule; N is a non-target or non-lead; U is unresolved. These are not defect or repair confirmations.

| Stage | Inputs and operation | Expected check |
|---|---|---|
| S1 frame | [Selection rules](s1-frame/README.md), ordered AppIDs, sizes, counts and dispositions | 211 entries; inspect prefix of 86; 60 selected, 9 excluded, 17 held. 657,375 raw reviews, 303,692 English, 39,944 eligible. |
| S1 historical | [Original verifier](../evaluations/2026-11-03/REPRODUCTION.md), unchanged | 23 files; 1,215 unique pairs. Strict filter found two targets vs fusion's one, but only one each at equal depth. |
| S1 recheck | Redraw the hash sample of 3 targets, 30 uncertain and 50 carried negatives from published keys. Use final codes for this sensitivity only. | 83 pairs, 40 games. 78 category matches, 77 two-field matches before discussion; 9 discussed. Final 2 P, 56 N, 25 U. Only BM25 falls from 2 P to 1. Agreement flags are supplied, not independently reannotated. |
| S2 | Redraw the audit from 2,899 ordered saved decisions. All 4 yes, then sample 46 of 402 uncertain and 100 of 2,493 no with one Python Random(20261112) generator. | 150 pairs, 76 also in S1. Adopted reference: 4 P, 98 N, 48 U. Recall among decided audit cases: 2/4 raw, about 0.10 weighted by stratum size/sample size. No estimate for the full corpus. |
| S3 | Score historical, original-prompt rerun and revised-prompt decisions on the same sample. | 2/4, 2/4 and 4/4 leads retained. Revision followed inspection of errors. |
| S4 | Reapply both decision rules to 30 saved rows in six other games. | Both returned zero; two leads missed. Precision undefined. |
| S5 | Count extras in the saved pool; separately test a queue limited to the top five. | Up to five extras per game: 157 additional cards, 134 unaudited. Six-game fusion, queue and fallback: 12, 5 and 11 cards. |
| S6 | Check only the [reported summaries](s6.json). | Median handoff contrasts +15.1 and −15.4 seconds. Individual discovery times are unavailable. No independent timing or quality evaluation. |
| S7 | No human ratings by December 1. Later, two readers rated the same 50 pairs across ten games. Reapply display rules to recorded model fields. | Category agreement 49/50. Fusion: 20 cards, 16 N and 4 U. Queue: 7 U and five empty lists. No P for either reader, so lead coverage is undefined. |

## Inspect or extend the analysis

- Run **python3 -B replay/s2-s5/replay_s2_s5.py** to print the full numerical breakdown. The audit file retains the original within-stratum draw order through the order column. Game numbers are local codes. Blank references mean unassessed, not negative. Audit issue uncertainty takes precedence over an ended experience. S4 supplies derived categories, not a reader's form.
- In the queue, take ongoing reports without a contradicted cause, yes before uncertain, then fused rank within tier. Show up to two without padding. S7 records only local game, rank, model fields and a joint category. N/U means a split, not a consensus. It occurs on neither display.
- **Post hoc, not a new test set:** run **python3 -B replay/queues.py**. Set k to the number the queue displayed in each game, including zero. Compare against the first k fused reports. On S4 at five cards, fusion P/N/U = 2/2/1 vs queue 2/0/3; on S7 at seven cards, 0/3/4 vs 0/0/7. The queue replaced some non-leads with uncertain reports, not additional confirmed leads. This comparison depends on knowing the queue size.
- **Post hoc archive check:** run **python3 -B replay/window.py**. The last source dates for AppIDs 2223840 and 1456940 fell on days 86 and 61, respectively. Omitting both leaves historical target counts unchanged. A later record does not guarantee complete coverage. The archive ledger contains last source dates and SHA-256 hashes of the individual uncompressed review CSV files.

## Boundary of reproduction

[Data attribution](../DATA-SOURCES.md) · [Historical code](../docs/PIPELINE.md) · [Original prompt](../evaluations/2026-11-02/evidence/context-assessor-prompt.txt) · [Revised prompt](revised-assessor-prompt.txt) · [S1 response schema](s1-frame/context-output.schema.json).

This distribution begins with saved screening decisions, rankings, assessment codes and summaries. It omits review text, participant records, reviewer workbooks, explanations and individual reading times. No raw source snapshot, hosted model or annotation session is reconstructed. The public projection is not the private team package, and the latter's two-machine run is not a test of these public files. The November S1 snapshot remains available at [f39ac76](https://github.com/SPARTAN827/patchcheck-public/tree/f39ac761fc28882aa617f589288f53bb8b645964).
