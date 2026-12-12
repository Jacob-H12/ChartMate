"""Automated field scorer (Correct / Incorrect / Missing / Spurious) for ChartMate outputs.
Reference entries: (run, script_id, time, field, value) from the human field audit.
System outputs: list of dicts {obs, time, field, value}."""
import re
WORDNUM={w:i for i,w in enumerate('zero one two three four five six seven eight nine ten eleven twelve'.split())}
NUMERIC={'fhr','pulse','systolic','diastolic','temperature','contractions','duration','cervix'}
def num(v):
    v=v.lower()
    m=re.search(r'\d+(?:\.\d+)?',v)
    if m: return float(m[0])
    for w,i in WORDNUM.items():
        if re.search(r'\b'+w+r'\b',v): return float(i)
    if 'fully' in v: return 10.0
    return None
def qual(field,v):
    v=v.lower()
    neg=bool(re.search(r"\b(not|no|declined|absent|unknown|n/a)\b",v))
    if field=='companion':
        if 'absent' in v or 'declin' in v or 'not present' in v: return 'absent'
        if 'present' in v or 'companion' in v: return 'present'
    if field=='amniotic':
        for k in ('blood','meconium','intact','clear'):
            if k in v: return k
    if field=='posture':
        for k in ('upright','standing','walking','left side','supine','lying'):
            if k in v: return k
    if field=='pain':
        if 'not yet' in v or 'requested' in v: return 'requested'
        if 'received' in v or 'given' in v: return 'received'
    if field=='oral':
        if 'sips' in v: return 'sips'
        if 'drinking' in v or 'water' in v: return 'not drinking' if re.search(r'\bnot\b',v) else 'drinking'
    if field=='position':
        for k in ('transverse','posterior','anterior'):
            if k in v: return k
    if field in('caput','moulding'):
        if 'absent' in v or v.strip() in ('0','none'): return 'absent'
        if 'one' in v or '+' in v or '1' in v: return 'one plus'
    if field=='pushing':
        if 'not' in v: return 'not begun'
        if 'began' in v or 'start' in v or 'begun' in v or re.search(r'\d',v): return 'began'
    if field=='deceleration':
        for k in ('early','late','variable','none'):
            if k in v: return k
    return v.strip()
def canon(field,v):
    if v is None: return None
    if field in NUMERIC: return num(v)
    return qual(field,v)
def score(refs,outs):
    """refs: list of dict(time,field,value,key); outs: list of dict(obs,time,field,value). Returns (status per ref key, spurious list)."""
    used=set(); res={}
    for r in refs:
        cv=canon(r['field'],r['value'])
        cands=[(i,o) for i,o in enumerate(outs) if i not in used and o['field']==r['field'] and o['value'] not in ('',None)]
        exact=[i for i,o in cands if canon(o['field'],o['value'])==cv and o['time']==r['time']]
        if exact: used.add(exact[0]); res[r['key']]=('Correct','',exact[0]);continue
        vt=[i for i,o in cands if canon(o['field'],o['value'])==cv]
        if vt: used.add(vt[0]); res[r['key']]=('Incorrect','time',vt[0]);continue
        tv=[i for i,o in cands if o['time']==r['time']]
        if tv: used.add(tv[0]); res[r['key']]=('Incorrect','value',tv[0]);continue
        res[r['key']]=('Missing','',None)
    spur=[o for i,o in enumerate(outs) if i not in used and o['value'] not in ('',None)]
    return res,spur
def kappa(a,b,cats):
    n=len(a); po=sum(x==y for x,y in zip(a,b))/n
    pe=sum((a.count(c)/n)*(b.count(c)/n) for c in cats)
    return po,(po-pe)/(1-pe) if pe<1 else 1.0
