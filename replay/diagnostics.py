"""Post hoc checks on saved codes. No new judgments or changes to historical labels."""
from collections import Counter, defaultdict
from datetime import date
from hashlib import sha256
from itertools import combinations
from pathlib import Path
import csv
import json
import sys

HERE = Path(__file__).resolve().parent
S1 = HERE.parent / "evaluations/2026-11-03/inputs"


def read(path):
    with path.open(encoding="utf-8-sig", newline="") as f:
        return json.load(f) if path.suffix == ".json" else list(csv.DictReader(f))


def index(rows, field):
    by_id = {r[field]: r for r in rows}
    assert len(rows) == len(by_id) and all(by_id)
    return by_id


def check_labels(misses):
    ref = index(read(S1 / "reference-codes.csv"), "pair_id")
    rechecked = set(index(read(HERE / "s1-recheck.csv"), "pair"))
    ranks = read(S1 / "method-rankings.json")
    assert len(ref) == 1215 and len(rechecked) == 83 and rechecked <= ref.keys()
    assert {r["case_id"] for r in ranks} == ref.keys()
    targets = {i for i, r in ref.items() if (r["same_issue"], r["experience"]) == ("yes", "ongoing")}
    assert len(targets) == 3 and targets <= rechecked
    fusion, strict = [set(index([r for r in ranks if r["method"] == m], "case_id"))
                      for m in ("rrf", "rrf_context")]
    assert (len(fusion), len(strict), len(fusion & strict)) == (600, 3, 1)
    carried = {i for i, r in ref.items() if r["basis"].startswith("carried")}
    for name, cases, expected in [("fusion", fusion, (438, 41)), ("strict", strict, (0, 3))]:
        counts = len(cases & carried), len(cases & rechecked)
        assert counts == expected
        print(f"S1 {name}: {len(cases)} shown; {counts[0]} carried; {counts[1]} rechecked.")

    # The named game comes from the paper, not a join on anonymized S2 game numbers.
    positions = sorted(int(r["rank"]) for r in misses)
    assert positions == [6, 7] and len({r["game"] for r in misses}) == 1
    reports = [r["case_id"] for r in ranks if r["method"] == "rrf" and int(r["rank"]) in positions
               and ref[r["case_id"]]["game"] == "Empire of Sin"]
    assert len(set(reports)) == 2 and not set(reports) & (rechecked | strict)
    assert all((ref[i]["same_issue"], ref[i]["experience"]) == ("uncertain", "ongoing") for i in reports)
    for n in range(3):
        for extra in combinations(reports, n):
            scenario = targets.union(extra)
            a, b = len(strict & scenario), len(fusion & scenario)
            assert (a, b) == (2, 1 + n)
        label = "historical" if not n else f"hypothetical: {n} extra target(s)"
        print(f"S1 {label}: strict {a}, fusion {b}; difference {(a-b)/600*100:+.3f} pp.")


def route(rows, fields, games):
    """Read only match, experience, cause (where present), game and rank for selection."""
    match, exp, cause = fields
    groups = defaultdict(list)
    for r in rows:
        groups[r["game"]].append(r)
    assert len(groups) == games
    strict, eligible, queue, fused = [], [], [], []
    for game in sorted(groups):
        group = sorted(groups[game], key=lambda r: int(r["rank"]))
        assert [int(r["rank"]) for r in group] == [1, 2, 3, 4, 5]
        fused.extend(group[:2])
        ordered = [r for tier in ("yes", "uncertain") for r in group
                   if r[match] == tier and r[exp] == "ongoing"
                   and (cause is None or r[cause] != "contradicts")]
        strict.extend(r for r in ordered if r[match] == "yes")
        eligible.extend(ordered)
        queue.extend(ordered[:2])
    return strict, eligible, queue, fused


def labels(rows):
    return Counter(r["ref"] for r in rows)


def check_routing(audit, misses, pilot, reserve):
    for name, rows, field, unknown in [("S3", audit, "revised_cause", 12),
                                       ("S4", pilot, "revised_cause", 5),
                                       ("S7", reserve, "model_cause", 0)]:
        counts = Counter(r[field] for r in rows)
        assert counts == Counter(unknown=unknown, not_stated_in_fix=len(rows)-unknown)
        print(name, "revised model cause codes:", dict(counts))
    assert all(r["revised_cause"] == "unknown" for r in misses)
    assert all(r["revised_cause"] == "not_stated_in_fix" for r in pilot if r["ref"] == "P")
    assert all((r["original_issue"], r["original_exp"]) == (r["revised_issue"], r["revised_exp"])
               for r in pilot)
    original = route(pilot, ("original_issue", "original_exp", None), 6)
    revised = route(pilot, ("revised_issue", "revised_exp", "revised_cause"), 6)
    assert original == revised  # Compares the actual ordered rows, not just counts.
    strict, eligible, queue, fused = revised
    assert not strict and eligible == queue and labels(queue) == {"P": 2, "U": 3}
    assert [r for r in queue if r["ref"] == "P"] == [r for r in fused if r["ref"] == "P"]
    assert [int(r["rank"]) for r in queue if r["ref"] == "P"] == [1, 2]
    print("S4: codes agree on 30/30 despite different definitions. Both strict rules show 0.")
    print("S4 post hoc: with uncertainty allowed, both show the same five cards (2 P, 3 U).")
    strict, eligible, queue, fused = route(reserve, ("model_match", "model_experience", "model_cause"), 10)
    assert not strict and labels(eligible) == {"U": 10} and labels(queue) == {"U": 7}
    assert labels(fused) == {"N": 16, "U": 4}
    print("S7: 10 uncertain ongoing reports eligible; the two-card cap omits three, all unresolved.")
    return queue, fused


def check_dates(reserve, queue, fused):
    pipeline = HERE.parent / "pipeline"
    path = pipeline / "reserve.json"
    assert sha256(path.read_bytes()).hexdigest() == read(pipeline / "sha256.json")[path.name]
    meta = read(path)
    def short_windows(stage, size):
        games = meta[stage]["games"]
        assert len(games) == size
        days = [(date.fromisoformat(g["last_source_date"]) -
                 date.fromisoformat(g["query"]["published_at"][:10])).days for g in games]
        short = sorted(day for day in days if day < 90)
        print(stage, "last source records before day 90 (days):", short)
        return short

    assert short_windows("S4", 6) == []
    s7_short = short_windows("S7", 10)
    assert s7_short == [47, 62]

    # Public game codes are not query numbers. Subtract a reported aggregate only.
    removed = read(HERE / "s7/short-window-summary.json")
    excluded = removed["games"]
    assert excluded == len(s7_short) == 2
    assert removed["pool"] == {"N": 5*excluded}
    assert removed["fused_top_two"] == {"N": 2*excluded} and removed["queue"] == {}
    kept = []
    for key, rows in [("pool", reserve), ("fused_top_two", fused), ("queue", queue)]:
        remaining = labels(rows)
        remaining.subtract(removed[key])
        assert min(remaining.values()) >= 0
        kept.append(remaining)
    pool, plain, cards = kept
    assert pool == {"N": 29, "U": 10, "N/U": 1} and plain == {"N": 12, "U": 4} and cards == {"U": 7}
    n = len(meta["S7"]["games"]) - excluded
    empty = n - len({r["game"] for r in queue})  # Both excluded queues were empty.
    reduction = 100*(1 - cards.total()/plain.total())
    assert (n, empty, reduction) == (8, 3, 56.25)
    print(f"S7 aggregate subtraction ONLY (private link not verified): {n} games, "
          f"fusion {plain.total()} vs queue {cards.total()} ({reduction}% fewer), "
          f"{empty} empty queues, no supported leads.")


if __name__ == "__main__":
    if not __debug__:
        sys.exit("Run without -O.")
    audit = [r for r in read(HERE / "s2-s5/audit_pool.csv") if r["ref"]]
    assert len(audit) == 150
    misses = [r for r in audit if r["ref"] == "P" and
              (r["saved_issue"], r["saved_exp"]) != ("yes", "ongoing")]
    check_labels(misses)
    pilot = read(HERE / "s2-s5/pilot.csv")
    reserve = read(HERE / "s7/cases.csv")
    selected, plain = check_routing(audit, misses, pilot, reserve)
    check_dates(reserve, selected, plain)
