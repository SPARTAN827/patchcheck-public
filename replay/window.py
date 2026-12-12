"""Post hoc check: archive tails, not a test of complete review coverage."""
from collections import Counter
from datetime import date
from pathlib import Path
import csv
import json

here = Path(__file__).resolve().parent
inputs = here.parent / 'evaluations/2026-11-03/inputs'
with (here / 's1-frame/archive.csv').open(encoding='utf-8', newline='') as f:
    dates = {r['appid']: date.fromisoformat(r['last_source_date']) for r in csv.DictReader(f)}
queries = json.loads((inputs / 'queries.json').read_text(encoding='utf-8'))
assert len(dates) == len(queries) == 60
days = {q['appid']: (dates[q['appid']] - date.fromisoformat(q['published_at'][:10])).days
        for q in queries}
short = {k: v for k, v in days.items() if v < 90}
assert short == {'2223840': 86, '1456940': 61}
with (inputs / 'reference-codes.csv').open(encoding='utf-8-sig', newline='') as f:
    targets = {r['pair_id'] for r in csv.DictReader(f)
               if (r['same_issue'], r['experience']) == ('yes', 'ongoing')}
rankings = json.loads((inputs / 'method-rankings.json').read_text(encoding='utf-8'))
hits = Counter(r['method'] for r in rankings
               if r['appid'] not in short and r['case_id'] in targets)
print('Post hoc: last source record before day 90 (AppID: day):', short)
print('Historical target counts across the other 58 games:', dict(hits))
assert hits == {'bm25': 2, 'semantic': 1, 'rrf': 1, 'rrf_context': 2}
