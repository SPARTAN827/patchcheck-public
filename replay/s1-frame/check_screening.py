"""Check saved S1 frame selection arithmetic; no web access or source reclassification."""
from collections import Counter
from pathlib import Path
import csv, hashlib
base = Path(__file__).resolve().parent
with (base/'screening.csv').open(newline='') as f:
    rows = list(csv.DictReader(f))
def digest(x):
    return hashlib.sha256(('PatchCheck-E60-2026-11-02|'+x['appid']).encode()).hexdigest()
assert len(rows)==len({x['appid'] for x in rows})==211
assert sorted(rows,key=digest)==rows
assert all(int(x['index'])==i and 0<int(x['member_bytes'])<=50000000 for i,x in enumerate(rows,1))
assert sum(int(x['leads']) for x in rows)==1704
assert sum(int(x['raw']) for x in rows)==1800997
assert Counter(x['stage'] for x in rows[:86])==dict(selected=60,development=8,non_game=1,held=17)
assert rows[85]['stage']=='selected' and all(x['stage']=='outside_prefix' for x in rows[86:])
selected=[x for x in rows if x['stage']=='selected']
assert all(int(x['selected_pairs'])>=20 for x in selected)
assert tuple(sum(int(x[k]) for x in selected) for k in ('raw','english','selected_pairs'))==(657375,303692,39944)
assert hashlib.sha256((base/'context-output.schema.json').read_bytes()).hexdigest()=='7c0e9a60d9c13c5206b9522fcd2f20d402aa62e20f4e41e2e8f847c5ffd9e4d1'
print('PASS: 211 ordered entries; prefix 86 = 60 selected + 9 excluded + 17 held; 657375 / 303692 / 39944; schema hash matches.')
