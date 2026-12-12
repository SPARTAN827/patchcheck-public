# Rebuild S1 rankings from the 39,944 screened candidates

This stage runs BM25, MiniLM and reciprocal rank fusion (RRF), not the hosted context assessor. It uses the [original retrieval runner](../../evaluations/2026-11-03/source/retrieval-run.py), the [published queries](../../evaluations/2026-11-03/inputs/queries.json) and the separately prepared review candidates. The published query IDs, application IDs and quotes match the original retrieval input in the original order. This is an alternative to the much smaller saved-record replay.

## Before scoring

Use the complete repository ZIP from the project root to preserve line endings. Keep the input, model and outputs outside the public tree. These instructions target the recorded CPython 3.12 Linux x86-64 environment (CPU). Allow several minutes for inference. Package and model acquisition require network access; scoring and verification do not.

1. Generate a UTF-8 candidates.jsonl from the screening stage. The original file hash in [frozen.json](frozen.json) is checked before inference. The scorer reads query_id, appid, record_id and text from each object. This mode is intentionally restricted to the frozen study. Do not reformat JSON, reorder lines or convert line endings.
2. Install the [recorded versions](requirements.txt) in a separate environment. Install the CPU wheel first so that subsequent installation can use the default package index. This version list records the scoring environment, not a guarantee that every wheel is still hosted. Do not substitute a different model or package version silently.

```sh
python3.12 -m venv ../retrieval-env
. ../retrieval-env/bin/activate
python -m pip install --no-deps --index-url https://download.pytorch.org/whl/cpu 'torch==2.14.1+cpu'
python -m pip install -r pipeline/retrieval/requirements.txt
python -m pip check
```

3. Use an isolated model cache. If the pinned snapshot is already available locally, set MODEL to its directory and skip this download. The final directory name must be the 40-character revision. Only the twelve listed files are allowed; the wrapper verifies their SHA-256 hashes before the original code loads the model with local files only and remote code disabled.

```sh
MODEL=$(python - <<'PY'
import json
from pathlib import Path
from huggingface_hub import snapshot_download
freeze = json.loads(Path("pipeline/retrieval/frozen.json").read_text())
print(snapshot_download(repo_id=freeze["model"], revision=freeze["revision"],
                        allow_patterns=list(freeze["model_files_sha256"]),
                        cache_dir="../minilm-study-cache"))
PY
)
```

## Run offline

Set CANDIDATES to the actual file and choose a directory that does not exist yet.

```sh
CANDIDATES=../screened/candidates.jsonl
python -B pipeline/retrieval/run.py --candidates "$CANDIDATES" \
    --model-path "$MODEL" --output ../retrieval-results
```

The original engine uses four CPU threads, batch size 64, normalized embeddings and maximum cosine across 254-token windows with 32-token overlap. A long-token warning can occur when counting the full text before splitting. No query may exceed 256 tokens including special tokens. RRF uses all ranks and constant 60; ties are resolved in ascending record ID order. The outputs include all_scores.csv.gz for constructing the next stage's filter inputs, ranked_top10.csv, chunk_coverage.csv, query_status.csv and a local metadata.json containing paths. Do not publish raw working directories or candidate texts.

## Check an existing result without model dependencies

```sh
python3 -B pipeline/retrieval/run.py --verify-only --output ../retrieval-results
```

Verification checks 60 query pools, 119,832 scored rows, the RRF formula for all 39,944 candidates, full token coverage and 47,176 windows. It compares 600 top-ten positions per method to published rankings and tests the ordered RRF prefix (up to 50 rows per game, 2,899 in total) against a digest derived from the original filter selection map. A mismatch in the candidate universe, top-ten lists or filter prefix fails verification. Do not reuse historical assessor decisions with a changed input set or order.

Separate per-method checks compare every rank and floating-point score, not the gzip header or runtime timestamp. The standalone command warns about differences outside the checked decisions or in score values. Add --exact to stop on any difference. The integrated driver always enforces --exact. An identical rerun must show **true for every comparison**, not merely the final PASS. Fingerprints are SHA-256 over UTF-8 compact JSON arrays, each followed by LF. Ordered scores use the query ID, integer rank, record ID and Python float.hex() value; rank-only fingerprints omit the score. Filter-prefix rows use the same rank-only format. See [run.py](run.py) for the exact ordering.

No result here establishes that a human label is correct, that the hosted model can be regenerated or that the candidate source archive is complete.
