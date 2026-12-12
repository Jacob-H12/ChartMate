"""Paired V1 vs V3 field-level analysis (combinations 1-3).
Usage: python3 paired_field_analysis.py <path to ChartMate-main/Audio_Recordings>
Reads the two field audit CSVs directly from the zip archives."""
import csv,io,sys,zipfile,collections
from math import comb
A=sys.argv[1].rstrip('/')
def rows(zp,member):
    with zipfile.ZipFile(f'{A}/{zp}') as z: return list(csv.DictReader(io.TextIOWrapper(z.open(member),encoding='utf-8')))
v1=rows('combined_set1-3.zip','combined_set1-3/test/ChartMate_Draft_Field_Audit.csv')
v3all=rows('0.3.1_combined_1-3.zip','0.3.1_combined_1-3/ChartMate_Draft_Field_Audit_Qwen3-8B.csv')
v3=[r for r in v3all if r['status']!='Extra']
print('V1 status',dict(collections.Counter(r['status'] for r in v1)))
print('V3 status',dict(collections.Counter(r['status'] for r in v3all)))
# Harmonise the one known reference-mapping difference (membranes 'intact': rupture vs amniotic)
def key(r): return (r['run'],r['script_id'],r['time'],'membranes' if r['field'] in('rupture','amniotic') and r['value']=='intact' else r['field'],r['value'])
a={key(r):r['status']=='Correct' for r in v1}; b={key(r):r['status']=='Correct' for r in v3}
common=sorted(set(a)&set(b)); print('matched reference fields',len(common))
def mcnemar(ks):
    n01=sum(1 for k in ks if not a[k] and b[k]); n10=sum(1 for k in ks if a[k] and not b[k]); n=n01+n10
    p=min(1,2*sum(comb(n,i) for i in range(min(n01,n10)+1))/2**n) if n else 1.0
    return n01,n10,p
for lab,f in [('clean',lambda k:k[0].endswith('clean')),('noise',lambda k:k[0].endswith('noise')),('all',lambda k:True)]+[(r,(lambda r:lambda k:k[0]==r)(r)) for r in ['set1_clean','set2_clean','set3_clean','set1_noise','set2_noise','set3_noise']]:
    ks=[k for k in common if f(k)]; n01,n10,p=mcnemar(ks)
    print(f'{lab:11s} n={len(ks):3d} V1 correct={sum(a[k] for k in ks):3d} V3 correct={sum(b[k] for k in ks):3d} V3-only={n01:3d} V1-only={n10:3d} exact McNemar p={p:.2g}')
SC=['Basic obs','Brief conversational','Contractions/cervix','Supportive care','Baby obs','Combined assessment','Pauses/fillers','Spoken corrections','Missing info','Previous vs current','Delayed documentation','Second stage']
print('\nScenario,n,V3_C,V3_I,V3_M,V3_clean_C/n,V1_C/n')
for i,s in enumerate(SC,1):
    r3=[r for r in v3 if r['script_id'].startswith(f'S{i:02d}')]; r1=[r for r in v1 if r['script_id'].startswith(f'S{i:02d}')]
    c=collections.Counter(r['status'] for r in r3); cl=[r for r in r3 if r['run'].endswith('clean')]
    print(f"S{i:02d} {s},{len(r3)},{c['Correct']},{c['Incorrect']},{c['Missing']},{sum(r['status']=='Correct' for r in cl)}/{len(cl)},{sum(r['status']=='Correct' for r in r1)}/{len(r1)}")
inc=[r for r in v3 if r['status']=='Incorrect']
t=sum(1 for r in inc if r['error'].lower().startswith('time'))
print(f'\nV3 incorrect fields: {len(inc)}; error text starts with "time": {t} ({100*t/len(inc):.0f}%)')
print(collections.Counter(r['error'] for r in inc).most_common(8))
