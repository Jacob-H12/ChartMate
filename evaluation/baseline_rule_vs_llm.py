import os, sys; sys.path.insert(0, os.path.dirname(os.path.abspath(__file__))); from paths import *  # noqa: E402,F401,F403
import json,csv,sys,os,collections,re
sys.path.insert(0,BACKEND)
from scorer import *
import extraction, time_assignment
B=os.path.join(AUD,'0.3.1_combined_1-3')
aud=list(csv.DictReader(open(B+'/ChartMate_Draft_Field_Audit_Qwen3-8B.csv')))
refs=collections.defaultdict(list); human={}
for r in aud:
    if r['status']=='Extra':continue
    k=(r['run'],r['script_id'],r['time'],r['field'],r['value']);human[k]=r['status']
    refs[r['run']].append(dict(time=r['time'],field=r['field'],value=r['value'],key=k))
def rule_outputs(segments):
    outs=[]
    for s in segments:
        r=extraction.extract(s['text'])
        for k,v in r['fields'].items():
            if v['value']: outs.append(dict(obs=s['id'],time=s.get('time',''),field=k,value=v['value']))
    return outs
def llm_outputs(run):
    t=json.load(open(f'{B}/{run}/chartmate-time-segments.json'));outs=[]
    for s in t['segments']:
        res=s.get('result')
        if not res: continue
        for o in res['observations']:
            for k,v in o['fields'].items(): outs.append(dict(obs=s['id'],time=o.get('observation_time') or s.get('time',''),field=k,value=v.get('value','')))
    return outs
# script text (oracle transcript)
exec(open(os.path.join(HERE,'wer_script_reference.py')).read().split('ONES=')[0])
man=list(csv.DictReader(open(os.path.join(AUD,'combined_set1-3/noise/Script_Manifest.csv'))))
rows=[]
def tally(res,sp,refs_):
    c=collections.Counter(res[r['key']][0] for r in refs_); return c['Correct'],c['Incorrect'],c['Missing'],len(sp)
for run in sorted(refs):
    t=json.load(open(f'{B}/{run}/chartmate-time-segments.json'))
    segs=t['segments']
    for sysname,outs in [('Qwen3-8B (V3)',llm_outputs(run)),('Rule-based',rule_outputs(segs))]:
        res,sp=score(refs[run],outs); C,I,M,X=tally(res,sp,refs[run])
        rows.append(dict(input='ASR transcript (V3 run)',run=run,system=sysname,C=C,I=I,M=M,X=X,E=C+I+M))
    if run.endswith('clean'):
        k=run[3]; ids=[r['script_id'] for r in man if r['set']==k]
        text='\n'.join(S[i] for i in ids)
        segs=time_assignment.split_transcript(text)['segments']
        res,sp=score(refs[run],rule_outputs(segs)); C,I,M,X=tally(res,sp,refs[run])
        rows.append(dict(input='Script text (no ASR)',run=f'set{k}',system='Rule-based',C=C,I=I,M=M,X=X,E=C+I+M))
for r in rows:
    P=r['C']/(r['C']+r['I']+r['X']) if r['C']+r['I']+r['X'] else 0; R=r['C']/r['E']; F=2*P*R/(P+R) if P+R else 0
    r.update(P=round(100*P,1),R=round(100*R,1),F1=round(100*F,1)); print(r)
json.dump(rows,open(os.path.join(ANA,'baseline_rows.json'),'w'),indent=1)
# pooled
agg=collections.defaultdict(lambda:collections.Counter())
for r in rows:
    cond='clean' if r['run'].endswith('clean') or r['input'].startswith('Script') else 'noise'
    agg[(r['input'],r['system'],cond)].update({k:r[k] for k in 'CIMXE'})
for k,c in sorted(agg.items()):
    P=c['C']/(c['C']+c['I']+c['X']) if c['C']+c['I']+c['X'] else 0;R=c['C']/c['E'];F=2*P*R/(P+R) if P+R else 0
    print(k,dict(c),'P %.1f R %.1f F1 %.1f'%(100*P,100*R,100*F))
