# Rebuild the S1 source frame

Run from the repository root with CPython 3.12+, standard library only:

    python3 -B pipeline/upstream/rebuild.py --output new_queries.json

The output must be a new filename. Omit the output flag for a read-only check. The default mode does **not** recreate missing source text. Starting from 4,492 provisional specific passages represented by rule flags, it reapplies the archive join, exclusions, text-rule gates, seeded ordering, decision gates and stop rule. It checks the resulting frame against the [ledger](../../replay/s1-frame/screening.csv). Only after selection does it read the [published queries](../../evaluations/2026-11-03/inputs/queries.json) for game names and quote text, verify each quote digest and check the query ID, game ID, date and canonical event URL.

## Re-extract from the research archives

These options require original, authorized files, not included in the public download. No page, article or private review is downloaded by this code. Current Steam results may differ from archived edits or lack old entries.

    python3 -B pipeline/upstream/rebuild.py --captures NEWS_DIRECTORY --output from_news.json

The directory must contain the 531 normalized Steam news response files listed in [news-files.csv](news-files.csv), named `<request>.json`. Multiple directories may be supplied. Each file contains the `appnews.newsitems` array. The code verifies file hashes, skips cross-app records and deduplicates within run by AppID, item ID and canonical payload hash. The September and four October input groups correspond to the five request prefixes.

Alternatively, provide all five frozen update tables (their SHA-256 values are in [inventory.json](inventory.json)):

    python3 -B pipeline/upstream/rebuild.py --tables A.csv B.csv C.csv D.csv E.csv --output from_tables.json

Both paths normalize HTML and BBCode from the saved source, preserve internal line boundaries, rerun [provisional extraction](extract.py), compare digests of **all** normalized body and passage records and regenerate the complete flag projection. In these modes each selected quote comes from the newly extracted text, not the published query. Both still use saved scope and event outcomes. To check the archived review file inventory, add `--archive GAME_REVIEWS.zip` with the original [Mendeley Data v2](https://doi.org/10.17632/jxy85cr3th.2) ZIP. This compares central-directory member sizes, CRCs and filename counts; it does not verify or classify individual reviews.

## Inputs and stop rule

1. The five groups cover 33,482 unique announcement snapshots across 515 AppIDs, of which 19,467 for 459 AppIDs predate December 1, 2024 UTC. The historical heuristic generates 8,403 provisional passages from the full archive. It segments lines and sentences and requires a fix verb and a symptom. A trigger, at least six whitespace-separated words and no negative marker yield the 4,492 specific passages. This is a limited search frame, not a census.
2. [spans.csv](spans.csv) contains only AppID, publication timestamp, sort order, span key and three match flags (action, symptom, exclusion). Order preserves tie-breaking by source URL, snapshot ID, character offset and span key. Join to the review archive by AppID, exclude 29 early development IDs, keep dates before the cutoff, require action and symptom, and reject prospective or known-issue wording. The second-stage regular expressions in [rebuild.py](rebuild.py) apply to each passage, not the full article.
3. The 1,704 leads cover 211 AppIDs, all within the 50,000,000-byte uncompressed member limit. Sort by ascending SHA-256 of the UTF-8 string `PatchCheck-E60-2026-11-02|<decimal appid>`. The [final protocol](../../evaluations/2026-11-02/evidence/protocol-v3.frozen.json) supplies the development and non-game exclusions. The final development list is not 62 additional IDs on top of the initial 29.
4. [gates.csv](gates.csv) supplies 166 decisions needed before the stopping point. Each row contains a span key, the number of eligible reviews in its window, and where applicable a source-scope decision, event match code, event ID and selected-quote hash. Of these 166 passages, 54 had fewer than 20 eligible reviews, 49 failed the source-content screen, three lacked the exact target quote on the checked event, and 60 passed. Missing fields mean the next check was unnecessary. These decisions are **not** review relevance judgments. The content screen involved AI. Event checks used the original same-game announcement and publication time, not evidence of the installed build or wording on release day.
5. Retain only the earliest passing statement per game. Stop at 60 games: 86 considered, 8 development exclusions, one non-game, 17 held and 60 selected. The 125 after the boundary are **not** failures.

[Inventory](inventory.json) includes the initial exclusions, five table hashes, 515 announcement AppIDs, saved review member metadata (uncompressed bytes, CRC32, filename count), and digest checks. The source receipts, scope decisions and window counts cannot be independently regenerated from public flags. File checks detect changes; they do not validate those scientific judgments.
