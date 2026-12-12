import os, sys; sys.path.insert(0, os.path.dirname(os.path.abspath(__file__))); from paths import *  # noqa: E402,F401,F403
import re,json,random,collections,math,os
H=os.path.expanduser
txt=open(os.path.join(AUD,'ChartMate_Evaluation_Completed.txt')).read()
pas=re.findall(r'^\s+(S\d\d_\d\d)\s+[\d, —-]+?\s+(\d+) / (\d+) / (\d+) / (\d+)',txt,re.M)
print(len(pas))
cl=[collections.Counter(C=int(c),I=int(i),M=int(m),X=int(x)) for _,c,i,m,x in pas]
tot=sum(cl,collections.Counter()); print(tot)
def prf(C,I,M,X):
    P=C/(C+I+X);R=C/(C+I+M);return P,R,2*P*R/(P+R)
random.seed(11);bs=[]
for _ in range(4000):
    s=collections.Counter()
    for _ in cl: s.update(random.choice(cl))
    bs.append(prf(s['C'],s['I'],s['M'],s['X']))
ci=[(sorted(v[i] for v in bs)[100],sorted(v[i] for v in bs)[3899]) for i in range(3)]
C=prf(tot['C'],tot['I'],tot['M'],tot['X'])
print('Suite C P %.3f R %.3f F1 %.3f'%C,ci)
def wilson(k,n,z=1.96):
    p=k/n;d=1+z*z/n;c=(p+z*z/(2*n))/d;h=z*math.sqrt(p*(1-p)/n+z*z/(4*n*n))/d;return c-h,c+h
B={'V1':[(67,42,4,21,0,195.44,79.06),(68,53,1,14,0,207.05,121.22),(67,39,3,25,0,205.02,96.77)],
   'V3':[(67,62,4,1,2,196.98,107.69),(68,64,2,2,2,209.1,122.41),(67,59,4,4,0,205.02,97.39)]}
outB={}
for v,rows in B.items():
    s=[sum(r[i] for r in rows) for i in range(5)]
    P,R,F=prf(s[1],s[2],s[3],s[4]); per=[prf(r[1],r[2],r[3],r[4]) for r in rows]
    rtf=[r[6]/r[5] for r in rows]
    outB[v]=dict(E=s[0],C=s[1],I=s[2],M=s[3],X=s[4],precision=P,recall=R,F1=F,recall_wilson=wilson(s[1],s[0]),per_recording=per,rtf=rtf,mean_time=sum(r[6] for r in rows)/3)
    print(v,outB[v])
# McNemar not possible (no field-level audit for suite B)
m=json.load(open(os.path.join(ANA,'out','metrics.json')));m['suiteB']=outB
m['suiteC']=dict(passages=len(cl),**{k:tot[k] for k in 'CIMX'},E=tot['C']+tot['I']+tot['M'],precision=C[0],recall=C[1],F1=C[2],ci=ci)
# Suite A timing (from logs) and LLM share
m['timing']=dict(A_V3=[(226.68,111.50,100.3),(226.58,161.49,150.0),(218.10,184.12,171.9),(218.44,174.55,162.2),(223.68,206.13,192.2),(225.24,191.05,177.5)],A_V1=[23.71,25.22,None,24.50,26.11,25.41],A_V3_M2_dec4_transcription=[25.52,25.16,23.71,23.57,24.72,25.01],
    # Version 3 log for Suite A repeats the version 1 (replay) durations, so the
    # real-time factor uses the source-file duration (ffprobe). Order: set1 +3, set1 clean, set2 +8, set2 clean, set3 +18, set3 clean.
    A_V3_source_s=[223.302,223.302,216.731,216.731,222.363,222.363])
m['timing']['A_V3_rtf_source']=[t[1]/d for t,d in zip(m['timing']['A_V3'],m['timing']['A_V3_source_s'])]
print('Suite A V3 RTF (source length):',[round(x,2) for x in m['timing']['A_V3_rtf_source']])
json.dump(m,open(os.path.join(ANA,'out','metrics.json'),'w'),indent=1,default=float)
