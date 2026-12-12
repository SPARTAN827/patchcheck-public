"""Display totals on reduced labels, plus a post hoc volume diagnostic."""
from collections import Counter, defaultdict
from pathlib import Path
import csv

ROOT = Path(__file__).resolve().parent


def compare(file, fields, games):
    groups = defaultdict(list)
    with (ROOT / file).open(encoding="utf-8", newline="") as f:
        for row in csv.DictReader(f):
            groups[row['game']].append(row)
    assert len(groups) == games
    match, state, cause = fields
    queue, plain, matched = [], [], []
    shared = empty = 0
    for group in groups.values():
        rows = sorted(group, key=lambda r: int(r["rank"]))
        assert [int(r["rank"]) for r in rows] == [1, 2, 3, 4, 5]
        selected = [r for tier in ('yes', 'uncertain') for r in rows
                    if r[match] == tier and r[state] == 'ongoing'
                    and r[cause] != 'contradicts'][:2]
        k = len(selected)
        plain.extend(rows[:2])
        matched.extend(rows[:k])
        queue.extend(selected)
        empty += (k == 0)
        shared += sum(r in rows[:k] for r in selected)

    def counts(rows):
        c = Counter(r["ref"] for r in rows)
        # No reader split occurs on any displayed card. Do not impute one.
        assert set(c) <= set("PNU")
        return tuple(c[t] for t in 'PNU')

    if games == 10:
        assert Counter(r['ref'] for g in groups.values() for r in g) == {'N':39, 'U':10, 'N/U':1}
        assert all(not (r[match] == 'yes' and r[state] == 'ongoing'
                        and r[cause] != 'contradicts') for g in groups.values() for r in g)
        assert sum(r in plain for r in queue) == 4
    return counts(plain), counts(queue), counts(matched), empty, shared


if __name__ == '__main__':
    pilot = compare('s2-s5/pilot.csv', ('revised_issue', 'revised_exp', 'revised_cause'), 6)
    reserve = compare('s7/cases.csv', ('model_match', 'model_experience', 'model_cause'), 10)
    assert pilot == ((2,9,1), (2,0,3), (2,2,1), 3, 3)
    assert reserve == ((0,16,4), (0,0,7), (0,3,4), 5, 4)
    print("Display totals (P,N,U): fusion top two; queue; post hoc fusion top k;"
          " empty queues; shared with top k")
    print('S4 games:', pilot)
    print('S7 games:', reserve)
    print('PASS: S7 49/50 category matches; 20 vs 7 cards, no supported leads.'
          ' Top k uses the queue count in each game; not an independent baseline.')
