"""Rebuild the 60 selected S1 query pools from unmodified Mendeley v2 CSVs."""
import argparse
from contextlib import ExitStack
import csv
from datetime import date, datetime, timedelta
import hashlib
import io
import itertools
import json
import locale
import os
from pathlib import Path
from zipfile import ZipFile

HERE = Path(__file__).resolve().parent
MODEL_SHA = "7e69ec5451bc261cc7844e49e4792a85d7f09c06789ec800fc4a44aec362764e"
EXPECTED_SHA = "9f608b2dc573e022f4c2d34c8bd0b45f9a6f72cbe2c64cad41bd8ef20d0c92eb"


def check(ok, msg):
    if not ok:
        raise ValueError(msg)


def by_game(path):
    with path.open(encoding="utf-8-sig", newline="") as f:
        rows = list(csv.DictReader(f))
    index = {r["appid"]: r for r in rows}
    check(len(index) == len(rows), f"Duplicate AppIDs in {path.name}")
    return index


def member_bytes(archive, zf, member, size, digest):
    """Read just one pinned CSV, never unpack arbitrary archive paths."""
    check(member.startswith("Game Reviews/") and member.endswith(".csv")
          and Path(member).name == member[13:] and 0 < size <= 50_000_000,
          f"Invalid member metadata: {member}")
    if zf is not None:
        check(zf.getinfo(member).file_size == size, f"Wrong ZIP size: {member}")
        data = zf.read(member)
    else:
        path = archive / member
        if not path.exists():
            path = archive / Path(member).name
        check(path.stat().st_size == size, f"Wrong CSV size: {member}")
        data = path.read_bytes()
    check(hashlib.sha256(data).hexdigest() == digest, f"CSV checksum mismatch: {member}")
    return data


def screen(data, model, query, member, archive, summary):
    aid, qid = query["appid"], query["query_id"]
    day0 = date.fromisoformat(query["published_at"][:10])
    day90 = day0 + timedelta(days=90)
    rows = csv.DictReader(io.TextIOWrapper(io.BytesIO(data), encoding="utf-8-sig", newline=""))
    seen, pool = set(), []
    raw = english = 0
    last = date.min
    for batch in itertools.batched(rows, 512):
        # The model sees line breaks replaced with spaces; the text digest does not.
        labels, scores = model.predict([" ".join(x["review"].splitlines()) or " "
                                        for x in batch], k=1)
        for row, label, score in zip(batch, labels, scores, strict=True):
            raw += 1
            day = datetime.strptime(row["post_date"], "%B %d, %Y").date()
            last = max(last, day)
            text = row["review"]
            if not text.strip() or label[0] != "__label__en" or float(score[0]) < 0.8:
                continue
            english += 1
            if not day0 < day <= day90:
                continue
            digest = hashlib.sha256(text.encode("utf-8")).hexdigest()
            if digest in seen:
                continue
            seen.add(digest)
            pool.append({
                "record_id": f"mend-v2-{aid}-r{raw:06d}-{digest[:12]}",
                "appid": aid, "source_member": member,
                "source_csv_sha256": archive["member_sha256"], "source_row_1based": raw,
                "text_sha256": digest, "post_date": day.isoformat(),
                "language_prediction": label[0], "language_score": float(score[0]),
                "text": text, "temporal_status": "coarse_creation_date_only;modified_unknown",
                "query_id": qid,
            })
    check(last.isoformat() == archive["last_source_date"], f"Wrong last date: {aid}")
    expected = tuple(int(summary[k]) for k in ("raw", "english", "selected_pairs"))
    counts = (raw, english, len(pool))
    check(counts == expected, f"{qid}: counts {counts}, expected {expected}")
    return sorted(pool, key=lambda r: r["record_id"]), counts


def build(args):
    import fasttext
    locale.setlocale(locale.LC_TIME, "C")
    csv.field_size_limit(10_000_000)
    frame = args.repo / "replay/s1-frame"
    archive, ledger = by_game(frame / "archive.csv"), by_game(frame / "screening.csv")
    members = by_game(HERE / "members.csv")
    queries = json.loads((args.repo / "evaluations/2026-11-03/inputs/queries.json")
                         .read_text(encoding="utf-8"))
    ids = [q["appid"] for q in queries]
    check(len(queries) == len(set(ids)) == 60 and set(ids) == set(archive) == set(members)
          and ids == [k for k, v in ledger.items() if v["stage"] == "selected"],
          "Need the 60 frozen S1 AppIDs in their original order")
    check([q["query_id"] for q in queries] == [f"E60-Q{i:03d}" for i in range(1, 61)],
          "Unexpected query order")
    with args.model.open("rb") as file:
        check(hashlib.file_digest(file, "sha256").hexdigest() == MODEL_SHA,
              "Use the pinned lid.176.bin, not lid.176.ftz")
    model = fasttext.load_model(str(args.model))
    totals = [0, 0, 0]
    digest = hashlib.sha256()
    with ExitStack() as stack:
        zf = None if args.archive.is_dir() else stack.enter_context(ZipFile(args.archive))
        out = stack.enter_context(open(args.output, "xb", opener=lambda p, f: os.open(p, f, 0o600)))
        try:
            for q in queries:
                aid = q["appid"]
                member = members[aid]["member"]
                data = member_bytes(args.archive, zf, member, int(ledger[aid]["member_bytes"]),
                                    archive[aid]["member_sha256"])
                pool, counts = screen(data, model, q, member, archive[aid], ledger[aid])
                for record in pool:
                    line = (json.dumps(record, ensure_ascii=False) + "\n").encode("utf-8")
                    out.write(line)
                    digest.update(line)
                totals = [a + b for a, b in zip(totals, counts)]
                print(q["query_id"], *counts, flush=True)
            check(totals == [657375, 303692, 39944], f"Unexpected totals {totals}")
            check(digest.hexdigest() == EXPECTED_SHA,
                  f"Candidate byte mismatch: {digest.hexdigest()}; check platform and fastText")
            out.flush()
        except BaseException:
            out.close()
            args.output.unlink()  # Only the new, incomplete file created exclusively above.
            raise
    print("PASS: raw / English / eligible", *totals, "SHA256", digest.hexdigest())


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--repo", type=Path, default=HERE.parents[1])
    parser.add_argument("--archive", type=Path, required=True, help="Game Reviews ZIP or raw CSV directory")
    parser.add_argument("--model", type=Path, required=True, help="Path to lid.176.bin")
    parser.add_argument("--output", type=Path, required=True, help="New private candidates.jsonl path")
    build(parser.parse_args())
