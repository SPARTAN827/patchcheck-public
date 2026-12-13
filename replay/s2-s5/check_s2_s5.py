"""Regression checks against the reported descriptive counts, not a source of inputs."""
from replay_s2_s5 import replay
o=replay()
def counts(x):return tuple(x[k] for k in ('cards','P','N','U','unlabeled'))
assert counts(o['audit'])==(150,4,98,48,0) and o['audit_games']==56
assert o['overlap']==76
assert [counts(o['S1_issue_vs_S2_reference'][m]) for m in ('yes','uncertain','no')]==[(2,2,0,0,0),(27,2,0,25,0),(47,0,41,6,0)]
assert sorted((r['rank'],r['s1_issue'],r['s1_exp']) for r in o['audit_misses'])==[(6,'uncertain','ongoing'),(7,'uncertain','ongoing')]
assert o['audit_miss_games']==1
x=o['S2_S3']
assert [counts(x[m]['displayed']) for m in ['saved','rerun','revised']]==[(3,2,0,1,0),(2,2,0,0,0),(4,4,0,0,0)]
assert all(x[m]['raw_recall']==0.5 and round(x[m]['weighted_recall'],2)==0.10 for m in ['saved','rerun'])
assert x['revised']['raw_recall']==x['revised']['weighted_recall']==1
assert counts(o['pilot'])==(30,2,25,3,0)
assert all(o['S4'][m]['displayed']['cards']==0 for m in ['original','revised'])
assert [counts(o['S5_extras'][m]) for m in ('0','1','3','5','10','50')]==[(0,0,0,0,0),(45,0,0,9,36),(112,1,0,14,97),(157,2,0,21,134),(231,2,1,28,200),(278,2,1,33,242)]
assert [counts(o['S5_uncapped'][m]) for m in ['rerun','revised']]==[(37,4,1,32,0),(43,4,2,37,0)]
assert [counts(o['S5_six_games'][m]) for m in ['top2','queue','fallback']]==[(12,2,9,1,0),(5,2,0,3,0),(11,2,6,3,0)]
assert o['S5_six_games']['queue']['empty_games']==3
print('PASS: S2 audit, S1 overlap, S3 reruns, S4 pilot, S5 cap, uncapped, and queue replays.')
