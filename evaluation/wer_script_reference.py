import os, sys; sys.path.insert(0, os.path.dirname(os.path.abspath(__file__))); from paths import *  # noqa: E402,F401,F403
import re,glob,json,csv,sys,os
W=AUD
txt=open(W+'/ChartMate_240_English_Recording_Scripts.txt').read().split('\n')
S={};cur=None;buf=[]
for line in txt:
    m=re.fullmatch(r'S(\d{2}) (\d{2})',line.strip())
    if m:
        if cur:S[cur]=' '.join(buf).strip()
        cur=f'S{m[1]}_{m[2]}';buf=[];continue
    if cur and line.strip() and not re.match(r'^(\d{2} [A-Z]|Scripts \d)',line.strip()):buf.append(line.strip())
if cur:S[cur]=' '.join(buf).strip()
ONES='zero one two three four five six seven eight nine ten eleven twelve thirteen fourteen fifteen sixteen seventeen eighteen nineteen'.split()
TENS={2:'twenty',3:'thirty',4:'forty',5:'fifty',6:'sixty',7:'seventy',8:'eighty',9:'ninety'}
def n2w(n):
    n=int(n)
    if n<20:return ONES[n]
    if n<100:return TENS[n//10]+('' if n%10==0 else ' '+ONES[n%10])
    if n<1000:return ONES[n//100]+' hundred'+('' if n%100==0 else ' '+n2w(n%100))
    return ' '.join(ONES[int(d)] for d in str(n))
def norm(t):
    t=t.lower().replace('’',"'")
    t=re.sub(r'\b([ap])\.?\s*m\.?','\\1m',t)
    t=re.sub(r'(\d+)\.(\d+)',lambda m:n2w(m[1])+' point '+' '.join(ONES[int(d)] for d in m[2]) if len(m[1])>1 or int(m[1])>12 else n2w(m[1])+' '+n2w(m[2]),t)
    t=re.sub(r'(\d+)/(\d+)',lambda m:n2w(m[1])+' over '+n2w(m[2]),t)
    t=re.sub(r'(\d{1,2}):(\d{2})',lambda m:n2w(m[1])+' '+n2w(m[2]),t)
    t=re.sub(r'\d+',lambda m:n2w(m[0]),t)
    t=re.sub(r'\b(hundred) and\b',r'\1',t)
    t=t.replace('-',' ')
    t=re.sub(r"\[blank_audio\]|>>",' ',t)
    t=re.sub(r"[^a-z' ]",' ',t)
    t=re.sub(r"\b(um|uh|er|ah|oh)\b",' ',t)  # fillers excluded both sides
    return t.split()
def ed(a,b):
    import numpy as np
    d=list(range(len(b)+1))
    S_=D_=I_=0
    prev=[(j,0,0,j) for j in range(len(b)+1)]
    for i in range(1,len(a)+1):
        cur=[(i,0,i,0)]
        for j in range(1,len(b)+1):
            sub=prev[j-1]; c=sub[0]+(a[i-1]!=b[j-1])
            cands=[(c,sub[1]+(a[i-1]!=b[j-1]),sub[2],sub[3]),(prev[j][0]+1,prev[j][1],prev[j][2]+1,prev[j][3]),(cur[j-1][0]+1,cur[j-1][1],cur[j-1][2],cur[j-1][3]+1)]
            cur.append(min(cands))
        prev=cur
    return prev[-1]
def ref(ids):return sum((norm(S[i]) for i in ids),[])
man=list(csv.DictReader(open(W+'/combined_set1-3/noise/Script_Manifest.csv')))
sets={k:[r['script_id'] for r in man if r['set']==k] for k in '123'}
demo={'01':'S09_01 S01_02 S02_03 S08_04 S04_05 S06_06 S05_06 S03_08 S07_09 S11_04 S10_05 S12_06'.split(),
      '02':'S04_01 S02_04 S08_05 S01_06 S11_13 S05_10 S07_11 S09_12 S06_14 S10_11 S03_20 S12_09'.split(),
      '03':'S09_03 S04_03 S01_04 S05_05 S02_07 S07_12 S06_13 S10_13 S03_15 S11_15 S08_18 S12_17'.split()}
new={'1':'S01_05 S02_01 S02_05 S03_03 S03_17 S04_02 S05_19 S06_18 S06_10 S07_08 S08_10 S09_06 S09_19 S10_10 S11_02 S12_02 S12_07'.split(),
     '2':'S01_18 S02_12 S03_18 S04_06 S04_17 S05_17 S06_11 S07_13 S07_17 S08_20 S08_09 S09_08 S10_02 S10_15 S11_09 S11_11 S12_03'.split(),
     '3':'S01_16 S02_08 S02_19 S03_16 S03_02 S04_10 S04_12 S05_14 S06_16 S07_03 S08_08 S08_17 S09_16 S10_03 S10_09 S11_19 S12_05'.split()}
runs=[]
for ver,base in [('V1 0.1.0 (M2, 22 Nov)','combined_set1-3/test'),('V3 0.3.1 (M2, 4 Dec, unscored)','combined_set1-3_test_v0.3.1'),('V3 0.3.1 (M5, 5 Dec, scored)','0.3.1_combined_1-3')]:
    for k in '123':
        for c in ['clean','noise']:
            f=glob.glob(f'{W}/{base}/set{k}_{c}/chartmate_*.txt'); 
            if f: runs.append((ver,f'Set {k} {c if c=="clean" else ["","severe +3","medium +8","light +18"][int(k)]}',sets[k],f[0]))
for k in ['01','02','03']:
    f=glob.glob(f'{W}/ChartMate_Demo_{k}_noisy/chartmate_*.txt'); runs.append(('V3 0.3.1 (Win11, 5 Dec, scored)',f'Demo {k} noisy (~+19-21)',demo[k],f[0]))
runs.append(('V1? (Demo_01 clean export)','Demo 01 clean',demo['01'],W+'/ChartMate_Demos/Demo_01_clean/Transcript_Demo_01_clean.txt'))
runs.append(('V1? (Demo_01 noisy export)','Demo 01 noisy',demo['01'],W+'/ChartMate_Demos/Demo_01_noisy/Transcript_Demo_01_noisy.txt'))
for i,f in enumerate(sorted(glob.glob(W+'/combined_sets_results/chartmate_*.txt'))):
    runs.append(('V3 0.3.1 (M3, 6 Dec, additional)',f'New set {i+1} (noise n/a)',new[str(i+1)],f))
out=[]
for ver,lab,ids,f in runs:
    r=ref(ids); h=norm(open(f).read()); dist,sub,dele,ins=ed(r,h)
    out.append(dict(run=ver,recording=lab,ref_words=len(r),hyp_words=len(h),S=sub,D=dele,I=ins,WER=round(100*dist/len(r),1),file=f.replace(W+'/','')))
    print(f'{ver:34s} {lab:28s} N={len(r):4d} S={sub:3d} D={dele:3d} I={ins:3d} WER={100*dist/len(r):5.1f}%')
json.dump(out,open(os.path.join(SCR,'wer.json'),'w'),indent=1)
print(len(S),'scripts parsed')
