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

## Additional post hoc checks

Run `python3 -B replay/diagnostics.py` for these details alone, or use the full verifier above for file integrity checks. These calculations do not replace historical labels or turn the later checks into planned tests.

- **S1 reference coverage.** Among 600 fused results, 438 carried earlier codes and 41 appeared in the later recheck. All three strictly filtered results were rechecked; none used carried codes. The lists overlap. The audit records show two missed leads at ranks six and seven. Using the paper's identification of *Empire of Sin*, the script locates those positions in S1. Both were uncertain and ongoing, neither in the recheck. Treating either as a hypothetical S1 target changes strict vs fusion from 2:1 to 2:2; treating both as targets gives 2:3. The game identification is supplied, not inferred from anonymous S2 codes. Audit leads are not automatically S1 targets.
- **S4 display rule.** The definitions changed, but the two prompts returned identical match and experience codes on all 30 pairs. Both strict rules retained nothing. Allowing uncertain ongoing reports under the same two-card limit and rank order yielded the same five positions with either prompt (2 P, 3 U). Applying this rule to the original codes is post hoc. The original prompt had no cause field.
- **Model cause codes.** The revised prompt returned unknown on 12/150 audit pairs, 5/30 pilot pairs and 0/50 reserve pairs. All remaining outputs said the fix did not state a cause. No contradictory cause was flagged, so its exclusion could not change these lists. This is not an independent reading of the announcements.
- **S7 queue size.** Ten uncertain ongoing reports qualified; the two-card limit left seven. The three omitted reports were also unresolved under both readers' labels.
- **S4 and S7 archive dates.** [Source dates](../pipeline/reserve.json) show that no S4 game and two S7 games had last records before day 90 (days 47 and 62). A later record does not imply complete coverage. The original ten-game comparison stands. For the eight-game sensitivity check, the authors supplied a [combined summary](s7/short-window-summary.json) for those two games: ten non-leads, four of them in the fused top two, both queues empty. Subtracting these counts gives 16 cards (12 N, 4 U) vs 7 (7 U), or 56.25% fewer cards, with three empty queues and no supported leads. **Only the dates and arithmetic are publicly checkable.** The game-to-decision link is private; do not join study-local numbers to source query numbers.

## Boundary of reproduction

[Data attribution](../DATA-SOURCES.md) · [Historical code](../docs/PIPELINE.md) · [Original prompt](../evaluations/2026-11-02/evidence/context-assessor-prompt.txt) · [Revised prompt](revised-assessor-prompt.txt) · [S1 response schema](s1-frame/context-output.schema.json).

This distribution begins with saved screening decisions, rankings, assessment codes and summaries. It omits review text, participant records, reviewer workbooks, explanations and individual reading times. No raw source snapshot, hosted model or annotation session is reconstructed. The public projection is not the private team package, and the latter's two-machine run is not a test of these public files. The November S1 snapshot remains available at [f39ac76](https://github.com/SPARTAN827/patchcheck-public/tree/f39ac761fc28882aa617f589288f53bb8b645964).
