import os, sys; sys.path.insert(0, os.path.dirname(os.path.abspath(__file__))); from paths import *  # noqa: E402,F401,F403
import json,csv,sys,os,collections,random,math,re
H=os.path.expanduser; sys.path.insert(0,BACKEND)
from scorer import *
import extraction
from math import comb
random.seed(20261209)
OUT=os.path.join(ANA,'out'); os.makedirs(OUT,exist_ok=True)
AUD=AUD
TIER={'set1':'+3 dB','set2':'+8 dB','set3':'+18 dB'}
def load_audit(path):
    rows=list(csv.DictReader(open(path)))
    for r in rows:
        if r['field']=='rupture' and r['value']=='intact': r['field']='amniotic'   # LCG: I = membranes intact
        r['cond']='clean' if r['run'].endswith('clean') else TIER[r['run'][:4]]
    return rows
V={'V1':load_audit(AUD+'/combined_set1-3/test/ChartMate_Draft_Field_Audit.csv'),
   'V3':load_audit(AUD+'/0.3.1_combined_1-3/ChartMate_Draft_Field_Audit_Qwen3-8B.csv')}
# The version 1 field audit lists no spurious rows, but the version 1 evaluation log (row A001,
# Set 1 +3 dB) records one extra field: an unsupported companion entry ("trainees", from passage
# S04_08, which states that the companion was not confirmed). Add it so precision matches the log.
V['V1'].append(dict(run='set1_noise',script_id='S04_08',time='',field='companion',value='',status='Extra',
    output_observation='1',output_value='trainees',output_time='10:00',error='unsupported companion entry (V1 log A001)',cond='+3 dB'))
def prf(C,I,M,X):
    E=C+I+M; A=C+I+X
    P=C/A if A else float('nan'); R=C/E if E else float('nan'); F=2*P*R/(P+R) if A and E and P+R>0 else 0.0
    return P,R,F
def clusters(rows):
    # cluster = (run, script passage); spurious rows carry script_id too
    d=collections.defaultdict(lambda:collections.Counter())
    for r in rows:
        k=(r['run'],r['script_id'])
        d[k]['C' if r['status']=='Correct' else 'I' if r['status']=='Incorrect' else 'M' if r['status']=='Missing' else 'X']+=1
    return list(d.values())
def boot(cl,B=4000):
    vals=[]
    for _ in range(B):
        s=collections.Counter()
        for _ in cl: s.update(random.choice(cl))
        vals.append(prf(s['C'],s['I'],s['M'],s['X']))
    q=lambda xs,a:sorted(xs)[int(a*len(xs))]
    return [(q([v[i] for v in vals],.025),q([v[i] for v in vals],.975)) for i in range(3)]
res=[]
for ver,rows in V.items():
    groups=[('clean',lambda r:r['cond']=='clean'),('+18 dB',lambda r:r['cond']=='+18 dB'),('+8 dB',lambda r:r['cond']=='+8 dB'),('+3 dB',lambda r:r['cond']=='+3 dB'),('all noisy',lambda r:r['cond']!='clean'),('all',lambda r:True)]
    for g,f in groups:
        sub=[r for r in rows if f(r)]; c=collections.Counter(r['status'] for r in sub)
        C,I,M,X=c['Correct'],c['Incorrect'],c['Missing'],c['Extra']; P,R,F=prf(C,I,M,X); ci=boot(clusters(sub))
        res.append(dict(suite='A',version=ver,condition=g,E=C+I+M,C=C,I=I,M=M,X=X,precision=P,recall=R,F1=F,P_lo=ci[0][0],P_hi=ci[0][1],R_lo=ci[1][0],R_hi=ci[1][1],F_lo=ci[2][0],F_hi=ci[2][1],n_passages=len(clusters(sub))))
# incorrect decomposition
dec={}
for ver,rows in V.items():
    d=collections.Counter()
    for r in rows:
        if r['status']!='Incorrect':continue
        e=r['error'].lower(); t='time' in e; v='value' in e; fl='field' in e
        d['time only' if t and not(v or fl) else 'time + value/field' if t else 'field' if fl else 'value']+=1
    dec[ver]=dict(d)
# McNemar V1 vs V3
def key(r): return (r['run'],r['script_id'],r['time'],r['field'],r['value'])
def mcn(a,b,keys):
    n01=sum(1 for k in keys if not a[k] and b[k]); n10=sum(1 for k in keys if a[k] and not b[k]); n=n01+n10
    p=min(1,2*sum(comb(n,i) for i in range(min(n01,n10)+1))/2**n) if n else 1.0
    return dict(n=len(keys),b_only=n01,a_only=n10,p=p)
a={key(r):r['status']=='Correct' for r in V['V1'] if r['status']!='Extra'}; b={key(r):r['status']=='Correct' for r in V['V3'] if r['status']!='Extra'}
common=sorted(set(a)&set(b))
mc={c:mcn(a,b,[k for k in common if (k[0].endswith('clean'))==(c=='clean')]) for c in ('clean','noisy')}
mc['all']=mcn(a,b,common)
# Rule-based vs LLM, same V3 transcripts + segments, automated scorer
B3=AUD+'/0.3.1_combined_1-3'
refs=collections.defaultdict(list)
for r in V['V3']:
    if r['status']!='Extra': refs[r['run']].append(dict(time=r['time'],field=r['field'],value=r['value'],key=key(r)))
def seg_outputs(run):
    t=json.load(open(f'{B3}/{run}/chartmate-time-segments.json'));llm=[];rule=[];meta={}
    for s in t['segments']:
        meta[s['id']]=s
        res_=s.get('result')
        if res_:
            for o in res_['observations']:
                for k,v in o['fields'].items(): llm.append(dict(obs=s['id'],time=o.get('observation_time') or s.get('time',''),field=k,value=v.get('value',''),conflict=v.get('conflict',False),warnings=o.get('warnings',[])))
        rr=extraction.extract(s['text'])
        for k,v in rr['fields'].items():
            if v['value']: rule.append(dict(obs=s['id'],time=s.get('time',''),field=k,value=v['value']))
    return llm,rule,meta
cmp_rows=[];A_llm={};A_rule={};flag_data=[]
for run in sorted(refs):
    llm,rule,meta=seg_outputs(run)
    for name,outs,store in [('Qwen3-8B',llm,A_llm),('Rule-based',rule,A_rule)]:
        r_,sp=score(refs[run],outs); c=collections.Counter(v[0] for v in r_.values())
        cmp_rows.append(dict(run=run,system=name,C=c['Correct'],I=c['Incorrect'],M=c['Missing'],X=len(sp)))
        for k,v in r_.items(): store[k]=v[0]=='Correct'
        if name=='Qwen3-8B':
            for k,v in r_.items():
                if v[2] is None: continue
                o=outs[v[2]]; s=meta[o['obs']]
                nwarn=len([w for w in o['warnings'] if not w.startswith('AI draft') and not w.startswith('Automatic draft')])
                score_=nwarn+2*(s.get('status')!='explicit')+2*(o['time']=='')+ (1 if o.get('conflict') else 0)
                flag_data.append(dict(run=run,score=score_,error=v[0]!='Correct',flag=(s.get('status')!='explicit') or o['time']=='' ))
kk=sorted(A_llm)
mc_rule=mcn(A_rule,A_llm,kk)
agg=collections.defaultdict(collections.Counter)
for r in cmp_rows: agg[(r['system'],'clean' if r['run'].endswith('clean') else 'noisy')].update({x:r[x] for x in 'CIMX'})
cmp={f'{s}|{c}':dict(v,**dict(zip(['precision','recall','F1'],prf(v['C'],v['I'],v['M'],v['X'])))) for (s,c),v in agg.items()}
# AUROC of review-priority score among populated LLM entries
def auroc(pos,neg):
    n=0;s=0
    for p in pos:
        for q in neg: s+=1 if p>q else 0.5 if p==q else 0; n+=1
    return s/n
pos=[d['score'] for d in flag_data if d['error']]; neg=[d['score'] for d in flag_data if not d['error']]
au=auroc(pos,neg); bs=[]
for _ in range(2000):
    smp=[random.choice(flag_data) for _ in flag_data]; P_=[d['score'] for d in smp if d['error']]; N_=[d['score'] for d in smp if not d['error']]
    if P_ and N_: bs.append(auroc(P_,N_))
bs.sort(); au_ci=(bs[int(.025*len(bs))],bs[int(.975*len(bs))])
fl=collections.Counter((d['flag'],d['error']) for d in flag_data)
# LCG alert-status confusion matrix
def alert(field,v):
    if v is None or v=='': return None
    x=num(v) if field in NUMERIC else None
    vl=v.lower()
    if field=='fhr' and x is not None: return x<110 or x>=160
    if field=='pulse' and x is not None: return x<60 or x>=120
    if field=='systolic' and x is not None: return x<80 or x>=140
    if field=='diastolic' and x is not None: return x>=90
    if field=='temperature' and x is not None: return x<35.0 or x>=37.5
    if field=='contractions' and x is not None: return x<=2 or x>5
    if field=='duration' and x is not None: return x<20 or x>60
    if field=='companion': return ('absent' in vl or 'declin' in vl or re.search(r'\bnot\b',vl) is not None or vl.strip() in('no','n'))
    if field=='oral': return bool(re.search(r'\b(not|no|declined|nil)\b',vl))
    if field=='pain': return bool(re.search(r'\b(no|declined|not offered)\b',vl)) and 'not yet' not in vl
    if field=='posture': return 'supine' in vl
    if field=='deceleration': return 'late' in vl
    if field=='amniotic': return 'blood' in vl or 'thick' in vl or '+++' in vl
    if field=='position': return 'posterior' in vl or 'transverse' in vl
    if field in('caput','moulding'): return '+++' in vl or 'three plus' in vl
    return None
cm={}
for ver,rows in V.items():
    for cond in ('clean','noisy'):
        m=collections.Counter()
        for r in rows:
            if r['status']=='Extra' or ((r['cond']=='clean')!=(cond=='clean')): continue
            ra=alert(r['field'],r['value'])
            if ra is None: continue
            pa=alert(r['field'],r['output_value']) if r['status']!='Missing' else None
            pa=bool(pa)  # missing or unparseable -> no alert recorded
            m[('ref+' if ra else 'ref-','pred+' if pa else 'pred-')]+=1
        sp_alerts=sum(1 for r in rows if r['status']=='Extra' and ((r['cond']=='clean')==(cond=='clean')) and alert(r['field'],r['output_value']))
        cm[f'{ver}|{cond}']=dict(TP=m[('ref+','pred+')],FN=m[('ref+','pred-')],FP=m[('ref-','pred+')],TN=m[('ref-','pred-')],spurious_alerts=sp_alerts)
json.dump(dict(suiteA=res,incorrect_decomposition=dec,mcnemar_v1_v3=mc,rule_vs_llm=cmp,mcnemar_rule_vs_llm=mc_rule,auroc=dict(value=au,ci=au_ci,n_pos=len(pos),n_neg=len(neg),flag_table={f'flag={k[0]},error={k[1]}':v for k,v in fl.items()}),alert_cm=cm),open(OUT+'/metrics.json','w'),indent=1,default=float)
for r in res: print('%s %-9s E=%3d C=%3d I=%2d M=%3d X=%2d P=%.3f [%.3f,%.3f] R=%.3f [%.3f,%.3f] F1=%.3f [%.3f,%.3f] pass=%d'%(r['version'],r['condition'],r['E'],r['C'],r['I'],r['M'],r['X'],r['precision'],r['P_lo'],r['P_hi'],r['recall'],r['R_lo'],r['R_hi'],r['F1'],r['F_lo'],r['F_hi'],r['n_passages']))
print('dec',dec);print('mcnemar',mc);print('rule vs llm',json.dumps(cmp,default=float));print('mcn rule',mc_rule)
print('AUROC %.3f CI %.3f-%.3f pos %d neg %d'%(au,au_ci[0],au_ci[1],len(pos),len(neg)),dict(fl))
print('alerts',cm)
