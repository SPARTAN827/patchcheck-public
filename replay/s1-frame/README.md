# S1 selection: what the ledger checks

From the directory containing this note run:

    python3 -B check_screening.py

The check verifies hash order, sizes, counts, the stopping boundary and the protocol's output-schema hash. It uses screening.csv, a reduced extract from the archived member manifest, source-lead ledger, per-game acquisition receipts and screening summaries, protocol exclusions and frozen roster. Raw and English counts refer to each complete file; selected_pairs is blank where the final 60 did not use the entry. A blank is not zero. Stage records disposition in the selection prefix, not an independently regenerated qualification. Rows beyond the stop could have been inspected during preparation; they were not used as replacements.

**Source frame.** Five archived Steam update tables contained 33,482 rows covering 515 AppIDs. The date screen retained 19,467 rows from 459 AppIDs published before 2024-12-01 UTC. Existing fix spans marked specific were joined by update snapshot ID; the inventory recorded quote offsets against plain announcement text. It required a matching AppID in the Mendeley v2 review archive (doi:10.17632/jxy85cr3th.2), excluded an initial 29 development AppIDs and applied the following case-insensitive regular expressions to the extracted quote, not the entire update. An action and a symptom were required; any exclusion blocked the quote.

    action     \b(fixed|fixes|resolved|corrected|improved|reduced|optimised|optimized)\b
    symptom    crash|freez|freezing|stutter|performance|frame.?rate|\bfps\b|\bhang(?:ing|s)?\b
    exclusion  \b(will|working on|plan to|aim to|intend|upcoming|known issues)\b

**Selection.** The screen yielded 1,704 leads for 211 AppIDs; all 211 uncompressed CSV members met the 50,000,000-byte limit. The files contained 1,800,997 review rows. This was neither a census nor 211 eligible games. Sort AppIDs by ascending SHA-256 of the UTF-8 string PatchCheck-E60-2026-11-02|<appid> (decimal AppID without brackets). Use the final exclusion lists (62 development games and four non-game applications), not an additional 62 on top of 29. Of the first 86 entries, eight were development exclusions, one was a non-game application, 17 were held under source, scope or review-window checks and 60 were selected. The other 125 were outside the stopping boundary, not failures.

Within an AppID, choose the earliest qualifying extracted PC fix with a named feature or trigger, a verified official event, matching quoted text and publication time, and at least 20 eligible reviews. The protocol lists URL and snapshot before body offset for ties in publication time. The inventory sorted by publication, offset and fix ID. No selected publication time had multiple archived snapshots for that game. Source judgments included AI-assisted screening, not independent human relevance labels. The 60 selected files had 657,375 rows; 303,692 passed the English screen (top fastText lid.176 label en, score at least 0.80). Keep dates 1–90 days after the UTC announcement date, then keep the first source row of each exact full text within that window. This left 39,944 pairs.

## What the November snapshot cannot reproduce

- The November tree lacks the original source-inventory builder, update/fix snapshot tables, candidate-member manifest and semantic decisions needed by the early stages. The reduced ledger checks counts but does not replace those files. A full rebuild would require a rights-cleared source frame, original offsets, exclusions, qualifying and held decisions, archive checksums and reproducible paths to the language model and retrieval weights.
- prepare_context.py expects the prompt and context-output.schema.json next to it. The public prompt is under evaluations/2026-11-02/evidence; the schema is missing in the November tree. This supplement includes the original schema, verified against the recorded SHA-256. Restoring it alone does not restore the upstream files, directory structure, or service settings.
- Full source reviews, private reader returns, exact hosted-model snapshot and sampling settings are not in this release. Neither check regenerates the machine decisions, validates human independence or estimates recall over the full corpus. The November tree does not include follow-up study inputs.
