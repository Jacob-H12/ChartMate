import os, sys; sys.path.insert(0, os.path.dirname(os.path.abspath(__file__))); from paths import *  # noqa: E402,F401,F403
"""Stage-wise and overall accuracy (version 3).

1. Recording -> transcript: word accuracy (100 - WER) and substitution, deletion and insertion rates
   for the 12 scored version 3 transcripts (from scr/wer.json).
2. Transcript -> entries (Suite A, human audit): value accuracy with time ignored
   (correct + incorrect-only-by-time) / reference entries, next to entry accuracy (recall).
3. Overall accuracy: share of all reference entries filled correctly (recall pooled over suites),
   with a suite-stratified, passage-clustered bootstrap 95% CI (Suite B: recording clusters,
   because Suite B was scored per recording).
"""
import csv, json, random, re, collections

wer = json.load(open(os.path.join(SCR, 'wer.json')))
m = json.load(open(os.path.join(ANA, 'out', 'metrics.json')))
rng = random.Random(20261211)
out = {}

# 1. transcripts
FILES = [('V3 0.3.1 (M5, 5 Dec, scored)', 'Set 1 clean', 'A', 'clean'), ('V3 0.3.1 (M5, 5 Dec, scored)', 'Set 2 clean', 'A', 'clean'),
         ('V3 0.3.1 (M5, 5 Dec, scored)', 'Set 3 clean', 'A', 'clean'), ('V3 0.3.1 (M5, 5 Dec, scored)', 'Set 3 light +18', 'A', '+18 dB'),
         ('V3 0.3.1 (M5, 5 Dec, scored)', 'Set 2 medium +8', 'A', '+8 dB'), ('V3 0.3.1 (M5, 5 Dec, scored)', 'Set 1 severe +3', 'A', '+3 dB'),
         ('V3 0.3.1 (Win11, 5 Dec, scored)', 'Demo 01 noisy (~+19-21)', 'B', '+19-21 dB'), ('V3 0.3.1 (Win11, 5 Dec, scored)', 'Demo 02 noisy (~+19-21)', 'B', '+19-21 dB'),
         ('V3 0.3.1 (Win11, 5 Dec, scored)', 'Demo 03 noisy (~+19-21)', 'B', '+19-21 dB'), ('V3 0.3.1 (M3, 6 Dec, additional)', 'New set 1 (noise n/a)', 'C', 'none added'),
         ('V3 0.3.1 (M3, 6 Dec, additional)', 'New set 2 (noise n/a)', 'C', 'none added'), ('V3 0.3.1 (M3, 6 Dec, additional)', 'New set 3 (noise n/a)', 'C', 'none added')]
W = {(w['run'], w['recording']): w for w in wer}
rows = []
for run, rec, suite, cond in FILES:
    w = W[(run, rec)]; N = w['ref_words']
    rows.append(dict(suite=suite, file=rec.split(' (')[0].replace(' severe', '').replace(' medium', '').replace(' light', ''), condition=cond,
                     ref_words=N, word_accuracy=100 - w['WER'], WER=w['WER'], sub=100 * w['S'] / N, dele=100 * w['D'] / N, ins=100 * w['I'] / N))
for r in rows:
    print(f"{r['suite']} {r['file']:16s} {r['condition']:11s} N={r['ref_words']} acc {r['word_accuracy']:5.1f}  S {r['sub']:4.1f} D {r['dele']:5.1f} I {r['ins']:4.1f}")
def pool(sel):
    s = [r for r in rows if sel(r)]; N = sum(r['ref_words'] for r in s)
    S = sum(r['sub'] * r['ref_words'] for r in s) / 100; D = sum(r['dele'] * r['ref_words'] for r in s) / 100; I = sum(r['ins'] * r['ref_words'] for r in s) / 100
    return dict(files=len(s), ref_words=N, WER=100 * (S + D + I) / N, word_accuracy=100 - 100 * (S + D + I) / N, sub=100 * S / N, dele=100 * D / N, ins=100 * I / N)
out['transcripts'] = rows
out['transcripts_pooled'] = {'all files except +3 dB (11 files)': pool(lambda r: r['condition'] != '+3 dB'),
                             '+3 dB (1 file)': pool(lambda r: r['condition'] == '+3 dB'), 'all 12 files': pool(lambda r: True)}
for k, v in out['transcripts_pooled'].items(): print(k, {a: round(b, 1) for a, b in v.items()})

# 2. value accuracy, Suite A version 3
aud = list(csv.DictReader(open(os.path.join(AUD, '0.3.1_combined_1-3/ChartMate_Draft_Field_Audit_Qwen3-8B.csv'))))
lab = {'set1_clean': 'Set 1 clean', 'set2_clean': 'Set 2 clean', 'set3_clean': 'Set 3 clean', 'set3_noise': 'Set 3 +18', 'set2_noise': 'Set 2 +8', 'set1_noise': 'Set 1 +3'}
def time_only(r):
    e = r['error'].lower(); return r['status'] == 'Incorrect' and 'time' in e and 'value' not in e and 'field' not in e
va = {}
for run, name in lab.items():
    s = [r for r in aud if r['run'] == run and r['status'] != 'Extra']; E = len(s)
    C = sum(r['status'] == 'Correct' for r in s); T = sum(time_only(r) for r in s)
    va[name] = dict(E=E, correct=C, time_only=T, entry_accuracy=100 * C / E, value_accuracy=100 * (C + T) / E)
    print(f"A {name:12s} entry {100*C/E:5.1f}  value (time ignored) {100*(C+T)/E:5.1f}")
out['value_accuracy_suiteA'] = va
for grp, sel in [('clean', lambda n: 'clean' in n), ('noise added', lambda n: 'clean' not in n), ('all', lambda n: True)]:
    E = sum(v['E'] for n, v in va.items() if sel(n)); C = sum(v['correct'] for n, v in va.items() if sel(n)); T = sum(v['time_only'] for n, v in va.items() if sel(n))
    out.setdefault('value_accuracy_suiteA_pooled', {})[grp] = dict(E=E, entry_accuracy=100 * C / E, value_accuracy=100 * (C + T) / E)
    print('A', grp, E, round(100 * C / E, 1), round(100 * (C + T) / E, 1))

# 3. overall accuracy
cA = collections.defaultdict(collections.Counter)
for r in aud:
    s = r['status']; cA[(r['run'], r['script_id'])]['C' if s == 'Correct' else 'I' if s == 'Incorrect' else 'M' if s == 'Missing' else 'X'] += 1
txt = open(os.path.join(AUD, 'ChartMate_Evaluation_Completed.txt')).read()
cC = [collections.Counter(C=int(c), I=int(i), M=int(mm), X=int(x)) for _, c, i, mm, x in re.findall(r'^\s+(S\d\d_\d\d)\s+[\d, —-]+?\s+(\d+) / (\d+) / (\d+) / (\d+)', txt, re.M)]
src = open(os.path.join(HERE, 'suites_b_c.py')).read()
Bv3 = eval(re.search(r"'V3':(\[.*?\])\}", src, re.S).group(1))
cB = [collections.Counter(C=r[1], I=r[2], M=r[3], X=r[4]) for r in Bv3]
SUITES = {'A': list(cA.values()), 'B': cB, 'C': cC}
def prf(t):
    C, I, M, X = t['C'], t['I'], t['M'], t['X']; R = C / (C + I + M); P = C / (C + I + X); return R, P, 2 * P * R / (P + R), C + I + M, C
def overall(suites, filt=None):
    tot = collections.Counter()
    for s in suites: tot.update(sum(SUITES[s] if filt is None or s != 'A' else [v for k, v in cA.items() if filt(k)], collections.Counter()))
    return tot
def boot(suites, filt=None, B=4000):
    vals = []
    for _ in range(B):
        tot = collections.Counter()
        for s in suites:
            cl = SUITES[s] if (filt is None or s != 'A') else [v for k, v in cA.items() if filt(k)]
            for _ in cl: tot.update(rng.choice(cl))
        vals.append(prf(tot)[:3])
    return [(sorted(v[i] for v in vals)[int(.025 * B)], sorted(v[i] for v in vals)[int(.975 * B)]) for i in range(3)]
light = lambda k: k[0] in ('set1_clean', 'set2_clean', 'set3_clean', 'set3_noise')
for name, suites, filt in [('all conditions (721 entries)', 'ABC', None), ('no or light added noise (+18 dB or more)', 'ABC', light)]:
    t = overall(suites, filt); R, P, F, E, C = prf(t); ci = boot(suites, filt)
    out.setdefault('overall', {})[name] = dict(entries=E, correct=C, outputs=t['C'] + t['I'] + t['X'], recall=R, precision=P, F1=F, recall_ci=ci[0], precision_ci=ci[1], F1_ci=ci[2])
    print(f"overall {name}: {C}/{E} = {100*R:.1f}% ({100*ci[0][0]:.1f}-{100*ci[0][1]:.1f}); precision {100*P:.1f}% ({100*ci[1][0]:.1f}-{100*ci[1][1]:.1f}); F1 {100*F:.1f}")
m['stage_and_overall_accuracy'] = out
json.dump(m, open(os.path.join(ANA, 'out', 'metrics.json'), 'w'), indent=1, default=float)
