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

The 909 carried codes were all negative on issue identity. On the returned sheets, 993 pairs matched on issue and 617 on experience. These counts are not independent first-pass agreement. None of the 1,215 pairs met the original formal reference requirement. Recall across all 39,944 candidates is unknown. The [December 12 recheck](../../replay/README.md) covers 83 selected pairs for sensitivity analysis; it does not replace the historical labels.
