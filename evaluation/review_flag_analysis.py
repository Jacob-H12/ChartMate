import os, sys; sys.path.insert(0, os.path.dirname(os.path.abspath(__file__))); from paths import *  # noqa: E402,F401,F403
exec(open(os.path.join(HERE,'metrics.py')).read().split('# AUROC of review-priority')[0])
import itertools
def auroc(pos,neg):
    s=0
    for p in pos:
        for q in neg: s+=1 if p>q else 0.5 if p==q else 0
    return s/(len(pos)*len(neg))
rows=[]
for run in sorted(refs):
    llm,rule,meta=seg_outputs(run); r_,sp=score(refs[run],llm)
    for k,v in r_.items():
        if v[2] is None: continue
        o=llm[v[2]]; s=meta[o['obs']]
        rows.append(dict(err=v[0]!='Correct',kind=v[1],blank=o['time']=='',status=s.get('status'),nwarn=len([w for w in o['warnings'] if not w.startswith(('AI draft','Automatic draft','Observation time remains unknown'))]),conflict=bool(o.get('conflict')),run=run))
print(collections.Counter((r['status'],r['blank'],r['err']) for r in rows))
nb=[r for r in rows if not r['blank']]
pos=[r['nwarn']+r['conflict']+2*(r['status']!='explicit') for r in nb if r['err']];neg=[r['nwarn']+r['conflict']+2*(r['status']!='explicit') for r in nb if not r['err']]
print('entries with a time: n',len(nb),'err',len(pos),'AUROC warnings+status %.3f'%auroc(pos,neg))
print('error kinds among unflagged timed entries',collections.Counter(r['kind'] for r in nb if r['err']))
random.seed(7); bs=[]
for _ in range(2000):
    smp=[random.choice(nb) for _ in nb]; P_=[r['nwarn']+r['conflict']+2*(r['status']!='explicit') for r in smp if r['err']]; N_=[r['nwarn']+r['conflict']+2*(r['status']!='explicit') for r in smp if not r['err']]
    if P_ and N_: bs.append(auroc(P_,N_))
bs.sort(); ci=(bs[50],bs[1949]); print('AUROC CI %.3f-%.3f'%ci)
m=json.load(open(os.path.join(ANA,'out','metrics.json')))
m['review_flags']=dict(flag_def='blank or non-explicit observation time shown on the entry',flagged_errors=sum(r['blank'] and r['err'] for r in rows),flagged_correct=sum(r['blank'] and not r['err'] for r in rows),unflagged_errors=sum((not r['blank']) and r['err'] for r in rows),unflagged_correct=sum((not r['blank']) and not r['err'] for r in rows),auroc_timed_entries=auroc(pos,neg),auroc_ci=ci,n_timed=len(nb),n_timed_errors=len(pos),silent_error_kinds=dict(collections.Counter(r['kind'] for r in nb if r['err'])))
m.pop('auroc',None); json.dump(m,open(os.path.join(ANA,'out','metrics.json'),'w'),indent=1,default=float); print('saved')
