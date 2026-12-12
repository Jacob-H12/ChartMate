import os, sys; sys.path.insert(0, os.path.dirname(os.path.abspath(__file__))); from paths import *  # noqa: E402,F401,F403
import json,csv,sys,os,collections
pass
from scorer import *
B=os.path.join(AUD,'0.3.1_combined_1-3')
aud=list(csv.DictReader(open(B+'/ChartMate_Draft_Field_Audit_Qwen3-8B.csv')))
human={};refs=collections.defaultdict(list);hx=collections.Counter()
for r in aud:
    if r['status']=='Extra': hx[r['run']]+=1;continue
    f='membranes' if r['field'] in('rupture','amniotic') and r['value']=='intact' else r['field']
    k=(r['run'],r['script_id'],r['time'],r['field'],r['value']); human[k]=r['status']
    refs[r['run']].append(dict(time=r['time'],field=r['field'],value=r['value'],key=k))
def llm_outputs(run):
    t=json.load(open(f'{B}/{run}/chartmate-time-segments.json'));outs=[]
    for s in t['segments']:
        res=s.get('result')
        if not res: continue
        for o in res['observations']:
            for k,v in o['fields'].items():
                outs.append(dict(obs=s['id'],time=o.get('observation_time') or s.get('time',''),field=k,value=v.get('value','')))
    return outs
A=[];H=[];auto_x=collections.Counter()
for run in sorted(refs):
    res,sp=score(refs[run],llm_outputs(run)); auto_x[run]=len(sp)
    for r in refs[run]: A.append(res[r['key']][0]); H.append(human[r['key']])
po,k=kappa(A,H,['Correct','Incorrect','Missing'])
print('n',len(A),'agreement %.3f kappa %.3f'%(po,k))
print('confusion human x auto');cats=['Correct','Incorrect','Missing']
for h in cats: print(h,[sum(1 for a,b in zip(A,H) if b==h and a==c) for c in cats])
print('auto counts',collections.Counter(A),'human',collections.Counter(H))
print('spurious auto',dict(auto_x),'human',dict(hx))
print('--- disagreements')
i=0
for run in sorted(refs):
    res,sp=score(refs[run],llm_outputs(run))
    for r in refs[run]:
        a=res[r['key']][0];h=human[r['key']]
        if a!=h:
            row=next(x for x in aud if (x['run'],x['script_id'],x['time'],x['field'],x['value'])==r['key'])
            print(run,r['key'][1:],'H',h,'A',a,res[r['key']][1],'| human out:',row['output_value'],row['output_time'],'|',row['error'][:60])
Ab=['C' if x=='Correct' else 'N' for x in A];Hb=['C' if x=='Correct' else 'N' for x in H]
print('binary correct-vs-not agreement %.3f kappa %.3f'%kappa(Ab,Hb,['C','N']))
