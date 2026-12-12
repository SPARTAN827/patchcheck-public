"""Rebuild S1 assessor batches locally, then apply the archived decision codes.

Never transmits review text. Temporary batches are private; only aggregate
status is printed. The saved judgments are inputs, not fresh inference.
"""
import argparse
import csv
import hashlib
import json
from pathlib import Path
import subprocess
import sys
import tempfile

HERE = Path(__file__).resolve().parent
REPO = HERE.parent
S1 = REPO / "evaluations/2026-11-03"
EVIDENCE = REPO / "evaluations/2026-11-02/evidence"
CHECKS = json.loads((HERE / "context-digests.json").read_text(encoding="utf-8"))


def read(path):
    return json.loads(path.read_text(encoding="utf-8"))


def digest(path):
    # Generated batches are JSON with escaped embedded newlines. Normalize
    # physical CRLF only, so Windows writes compare to the original Linux bytes.
    return hashlib.sha256(path.read_bytes().replace(b"\r\n", b"\n")).hexdigest()


def require(condition, step):
    if not condition:
        raise ValueError("S1 reconstruction failed: " + step)


def prepare(tmp, candidates, scores):
    protocol = EVIDENCE / "protocol-v3.frozen.json"
    runner = S1 / "source/prepare_context.py"
    require(digest(protocol) == CHECKS["protocol_sha256"], "protocol")
    require(digest(runner) == CHECKS["script_sha256"], "preparation script")
    # Original program resolves its prompt and schema relative to __file__.
    for source in (runner, EVIDENCE / "context-assessor-prompt.txt",
                   REPO / "replay/s1-frame/context-output.schema.json"):
        (tmp / source.name).write_bytes(source.read_bytes().replace(b"\r\n", b"\n"))
    folder = tmp / "prepared"
    subprocess.run([sys.executable, "-I", "-B", "-X", "utf8", tmp / runner.name,
                    "--protocol", protocol, "--candidates", candidates, "--scores", scores,
                    "--queries", S1 / "inputs/queries.json", "--output", folder,
                    "--batch-size", "30"], stdout=subprocess.DEVNULL, check=True)
    batches = sorted((folder / "batches").glob("batch-*.json"))
    require(len(batches) == 97, "batch count")
    for i, (path, expected) in enumerate(zip(batches, CHECKS["batch_sha256"], strict=True), 1):
        require(digest(path) == expected, "rank-hidden batch " + str(i))
    require(digest(folder / "private-selection-map.json") == CHECKS["selection_map_sha256"],
            "query, record or fused rank mismatch; cannot reuse saved decisions")
    return folder


def check(folder):
    pool = REPO / "replay/s2-s5/audit_pool.csv"
    require(digest(pool) == CHECKS["audit_sha256"], "saved decision file")
    mapping = read(folder / "private-selection-map.json")
    require(len(mapping) == len({r["case_id"] for r in mapping}) == 2899, "unique cases")
    baseline = read(folder / "private-baseline-lists.json")
    with pool.open(encoding="utf-8", newline="") as f:
        codes = list(csv.DictReader(f))
    with (S1 / "inputs/reference-codes.csv").open(encoding="utf-8-sig", newline="") as f:
        refs = {r["pair_id"]: r for r in csv.DictReader(f)}
    # Public row order is ascending case ID. Do not align by score or by
    # position alone: validate the full map digest and every rank first.
    observed, keep, overlap = {}, set(), 0
    pairs = zip(sorted(mapping, key=lambda r: r["case_id"]), codes, strict=True)
    for i, (r, code) in enumerate(pairs, 1):
        key = r["case_id"]
        require(i == int(code["order"]) and r["rrf_rank"] == int(code["rank"]), "row/rank")
        require(observed.setdefault(r["query_id"], code["game"]) == code["game"], "group")
        ref = refs.get(key, {})
        require((code["s1_issue"], code["s1_exp"]) ==
                (ref.get("same_issue", ""), ref.get("experience", "")), "S1 reference join")
        overlap += int(bool(ref) and bool(code["ref"]))
        if code["saved_issue"] == "yes" and code["saved_exp"] == "ongoing":
            keep.add(key)
    require(len(set(observed.values())) == len(observed) == 60, "game count")
    selected = []
    counts = {}
    for r in sorted(mapping, key=lambda r: (r["query_id"], r["rrf_rank"])):
        game = r["query_id"]
        if r["case_id"] not in keep or counts.get(game, 0) >= 10:
            continue
        counts[game] = counts.get(game, 0) + 1
        selected.append(dict(query_id=game, appid=r["appid"], method="rrf_context",
                             record_id=r["record_id"], rank=counts[game], case_id=r["case_id"]))
    rebuilt = baseline + selected
    require(rebuilt == read(S1 / "inputs/method-rankings.json"), "ordered display lists")
    require({r["case_id"] for r in rebuilt} == set(refs), "display union")
    require((len(baseline), len(selected), len(refs), overlap) == (1800, 3, 1215, 76),
            "historical totals")
    print("PASS: 97 exact batches, 2,899 rank-bound saved codes, 1,803 display positions,"
          " 1,215 unique pairs, 76 also audited. No model calls.")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--candidates", type=Path, required=True)
    parser.add_argument("--scores", type=Path, required=True)
    args = parser.parse_args()
    with tempfile.TemporaryDirectory(prefix="patchcheck-") as tmp:
        check(prepare(Path(tmp), args.candidates.resolve(), args.scores.resolve()))


if __name__ == "__main__":
    main()
