"""December follow-up: final categories and pre-discussion agreement flags only."""
import json,csv,hashlib
from pathlib import Path
from collections import Counter
root=Path(__file__).resolve().parent
p=root.parent/'evaluations/2026-11-03/inputs'
def read(f):
    with f.open(encoding='utf-8-sig',newline='') as h:return list(csv.DictReader(h))
def label(i,e):
    assert i in ('yes','no','uncertain') and e in ('ongoing','historical','improved_or_absent','not_applicable','mixed','unclear')
    assert (i=='no')==(e=='not_applicable')
    return 'P' if i=='yes' and e=='ongoing' else 'N' if i=='no' or (i=='yes' and e in ('historical','improved_or_absent')) else 'U'
ref=read(p/'reference-codes.csv')
old={r['pair_id']:label(r['same_issue'],r['experience']) for r in ref}
assert len(old)==len(ref)==1215
strata={'P':[k for k in old if old[k]=='P'],'U':[k for k in old if old[k]=='U'],'C':[r['pair_id'] for r in ref if r['basis'].startswith('carried')]}
assert [len(v) for v in strata.values()]==[3,214,909]
sel=set()
for s,n in zip('PUC',(3,30,50)):
    sel.update(sorted(strata[s],key=lambda k:hashlib.sha256(('PC-S1-R83-v1|2026-12-12|'+s+'|'+k).encode()).hexdigest())[:n])
rows=read(root/'s1-recheck.csv')
assert {x['pair'] for x in rows}==sel and len(rows)==len(sel)==83
assert len({r['query_id'] for r in ref if r['pair_id'] in sel})==40
assert Counter(old.values()) == {"P": 3, "U": 214, "N": 998}
new = old.copy()
transitions = Counter()
for row in rows:
    key, final = row["pair"], row["final"]
    transitions[old[key]+final] += 1
    new[key] = final
assert transitions == dict(PP=2, PU=1, UU=24, UN=6, NN=50)
for field, expected in [("same_category",78), ("same_fields",77), ("discussed",9)]:
    assert sum(int(r[field]) for r in rows) == expected
ranks=json.loads((p/'method-rankings.json').read_text(encoding='utf8'))
def counts(t):
    return [sum(t[x['case_id']]=='P' for x in ranks if x['method']==m) for m in ('bm25','semantic','rrf','rrf_context')]
assert counts(old)==[2,1,1,2] and counts(new)==[1,1,1,2]
print('PASS: S1 post-hoc 83/40 games; 77/83 both fields, 78/83 categories; P2 N56 U25; BM25 2->1; semantic/fusion/filter 1/1/2 unchanged.')
