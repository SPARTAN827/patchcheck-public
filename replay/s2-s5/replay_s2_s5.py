"""Saved-output replay of S2–S5. Standard library only. No live calls or writes."""
import csv, json, random, hashlib, sys
from collections import Counter, defaultdict
from fractions import Fraction
from pathlib import Path
D=Path(__file__).resolve().parent
if not __debug__:sys.exit("Run without -O: data integrity checks are required.")

def load(name):
    path=D/name
    digest=hashlib.sha256(path.read_bytes()).hexdigest()
    assert digest==json.loads((D/'data_sha256.json').read_text())[name], name
    with path.open(encoding='utf-8',newline='') as f:return list(csv.DictReader(f))

def by_game(rows,n):
    groups=defaultdict(list)
    for r in rows:groups[int(r['game'])].append(r)
    assert len(groups)==n
    for values in groups.values():
        values.sort(key=lambda r:int(r['rank']))
        assert [int(r['rank']) for r in values]==list(range(1,len(values)+1))
    return list(groups.values())

def split(r,arm):
    """Eligibility using only model fields, before joining any reference."""
    if r[arm+'_exp']!='ongoing' or r.get(arm+'_cause')=='contradicts':return ''
    return {'yes':'keep','uncertain':'extra','no':''}[r[arm+'_issue']]

def labels(rows):
    c=Counter(r['ref'] or 'unlabeled' for r in rows)
    assert set(c)<=set('PNU')|{'unlabeled'}
    return dict(cards=len(rows),**{v:c[v] for v in ['P','N','U','unlabeled']})

def classify(r,prefix):
    m,x=r[prefix+'_issue'],r[prefix+'_exp']
    ended=x in ('improved_or_absent','historical')
    # Audit uncertainty about identity takes precedence over an ended experience.
    if prefix=='audit' and m=='uncertain':return 'U'
    if m=='no' or ended or r.get(prefix+'_cause')=='contradicts':return 'N'
    return 'P' if m=='yes' and x=='ongoing' else 'U'

def evaluate(rows,arm,weights):
    shown=[r for r in rows if split(r,arm)=='keep']
    hidden=[r for r in rows if split(r,arm)!='keep']
    def mass(rr):return sum(weights[r.get('saved_issue','pilot')] for r in rr if r['ref']=='P')
    total=mass(rows)
    return dict(displayed=labels(shown),not_displayed=labels(hidden),
        raw_recall=labels(shown)['P']/labels(rows)['P'] if labels(rows)['P'] else None,
        weighted_recall=float(mass(shown)/total) if total else None)

def replay():
    pool=load('audit_pool.csv');games=by_game(pool,60)
    assert [int(r['order']) for r in pool]==list(range(1,2900))
    assert all(20<=len(g)<=50 for g in games)
    assert sum(bool(r['s1_issue']) for r in pool)==1215
    strata={m:[r for r in pool if r['saved_issue']==m] for m in ['yes','uncertain','no']}
    rng=random.Random(20261112)
    audit=strata['yes']+rng.sample(strata['uncertain'],46)+rng.sample(strata['no'],100)
    assert len(audit)==150 and {r['order'] for r in audit}=={r['order'] for r in pool if r['ref']}
    assert all(classify(r,'audit')==r['ref'] for r in audit)
    sampled=Counter(r['saved_issue'] for r in audit)
    weights={k:Fraction(len(v),sampled[k]) for k,v in strata.items()}
    overlap=[r for r in audit if r['s1_issue']]
    cross={m:labels([r for r in overlap if r['s1_issue']==m]) for m in strata}
    misses=[r for r in audit if r['ref']=='P' and split(r,'saved')!='keep']
    out={'audit':labels(audit),'audit_games':len({r['game'] for r in audit}),
         'strata':{m:dict(population=len(v),sample=sampled[m],weight=str(weights[m])) for m,v in strata.items()},
         'S1_issue_vs_S2_reference':cross,'overlap':len(overlap),
         'audit_misses':[dict(rank=int(r['rank']),s1_issue=r['s1_issue'],s1_exp=r['s1_exp']) for r in misses],
         'audit_miss_games':len({r['game'] for r in misses}),
         'S2_S3':{a:evaluate(audit,a,weights) for a in ['saved','rerun','revised']}}
    out['S5_uncapped']={a:labels([r for r in audit if split(r,a)]) for a in ['rerun','revised']}
    fixed=[r for r in pool if split(r,'saved')=='keep']
    assert all(r['ref'] for r in fixed)
    out['S5_fixed']=labels(fixed)
    out['S5_extras']={}
    for cap in (0,1,3,5,10,50):
        extra=[r for g in games for r in [x for x in g if split(x,'saved')=='extra'][:cap]]
        out['S5_extras'][str(cap)]=dict(**labels(extra),games_with_extras=len({r['game'] for r in extra}))
    pilot=load('pilot.csv');pg=by_game(pilot,6)
    assert all(len(g)==5 for g in pg) and all(r['ref'] in ('P','N','U') for r in pilot)
    out['pilot']=labels(pilot)
    out['S4']={}
    for a in ['original','revised']:
        result=evaluate(pilot,a,{'pilot':1});del result['weighted_recall']
        out['S4'][a]=result
    queues=[[r for tier in ['keep','extra'] for r in g if split(r,'revised')==tier][:2] for g in pg]
    out['S5_six_games']={}
    for name,lists in [('top2',[g[:2] for g in pg]),('queue',queues),
                       ('fallback',[q or g[:2] for q,g in zip(queues,pg)])]:
        out['S5_six_games'][name]=dict(**labels([r for l in lists for r in l]),empty_games=lists.count([]))
    return out

if __name__=='__main__':
    print(json.dumps(replay(),indent=2))
