# Reference provenance

The current reference is developmental and has mixed provenance. It is not independent gold-standard validation.

| Component | Pairs |
|---|---:|
| Final assessment round | 306 |
| Carried concordant records | 909 |
| Combined reference | 1,215 |

The current codes contain 997 `no`, 214 `uncertain` and 4 `yes` issue-identity labels. Three of the four `yes` pairs have `ongoing` experience labels. The 909 carried records were not newly reviewed in the final round. See [AI use](../../AI-USE.md) for the review procedure.

[reference-codes.csv](inputs/reference-codes.csv) contains pair and query identifiers, game names, current codes, basis fields, eligibility flags and reported dates. Reviewer names, freeform reasons and private receipt references are omitted. The [source manifest](source-manifest.json) records the derivative's hash and its original source hash.

Use these labels for exploratory comparison and descriptive error analysis. Numerical reproducibility does not establish independent human agreement, model superiority or whether a patch repaired an issue.

The 909 carried pairs were all “no.” On the returned sheets, issue codes matched on 993 pairs and experience codes on 617; these are not independent first-reading agreement statistics. None of the 1,215 pairs qualified under the planned formal reference procedure. Only 1,215 of 39,944 eligible pairs had S1 working labels, so full-corpus recall is unknown.
