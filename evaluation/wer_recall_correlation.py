import os, sys; sys.path.insert(0, os.path.dirname(os.path.abspath(__file__))); from paths import *  # noqa: E402,F401,F403
"""Spearman correlation between WER and recall across version 3 recordings.

Recordings: Suite A (scored M5 run, 6 files), Suite B (3 noisy demo files), Suite C (3 files).
Reported in the paper without the +3 dB file (11 recordings), because that file is an outlier on both axes.
Inputs: scr/wer.json (wer_script_reference.py), the version 3 field audit, metrics.json (Suite B per-file
counts), and the Suite C per-passage counts in ChartMate_Evaluation_Completed.txt.
"""
import csv, json, re

wer = json.load(open(os.path.join(SCR, 'wer.json')))
m = json.load(open(os.path.join(ANA, 'out', 'metrics.json')))
W = {}
for w in wer:
    if w['run'] == 'V3 0.3.1 (M5, 5 Dec, scored)':
        W['A ' + w['recording']] = w['WER']
    elif w['run'].startswith('V3 0.3.1 (Win11'):
        W['B ' + w['recording'].split(' noisy')[0]] = w['WER']
    elif w['run'].startswith('V3 0.3.1 (M3'):
        W['C ' + w['recording'].split(' (')[0]] = w['WER']
R = {}
aud = list(csv.DictReader(open(os.path.join(AUD, '0.3.1_combined_1-3/ChartMate_Draft_Field_Audit_Qwen3-8B.csv'))))
lab = {'set1_clean': 'Set 1 clean', 'set2_clean': 'Set 2 clean', 'set3_clean': 'Set 3 clean',
       'set1_noise': 'Set 1 severe +3', 'set2_noise': 'Set 2 medium +8', 'set3_noise': 'Set 3 light +18'}
for run, name in lab.items():
    rows = [r for r in aud if r['run'] == run and r['status'] != 'Extra']
    R['A ' + name] = sum(r['status'] == 'Correct' for r in rows) / len(rows)
for k, per in zip(['01', '02', '03'], m['suiteB']['V3']['per_recording']):
    R['B Demo ' + k] = per[1]
# Suite C: per-passage counts, grouped by file with the passage lists used in wer_script_reference.py
src = open(os.path.join(HERE, 'wer_script_reference.py')).read()
new = eval(re.search(r"new=(\{.*?\})\nruns=", src, re.S).group(1))
txt = open(os.path.join(AUD, 'ChartMate_Evaluation_Completed.txt')).read()
pas = {sid: tuple(int(x) for x in v) for sid, *v in re.findall(r'^\s+(S\d\d_\d\d)\s+[\d, —-]+?\s+(\d+) / (\d+) / (\d+) / (\d+)', txt, re.M)}
for i in '123':
    C = sum(pas[s][0] for s in new[i]); E = sum(pas[s][0] + pas[s][1] + pas[s][2] for s in new[i])
    R['C New set ' + i] = C / E


def ranks(x):
    o = sorted(range(len(x)), key=lambda i: x[i]); r = [0.0] * len(x); i = 0
    while i < len(x):
        j = i
        while j + 1 < len(x) and x[o[j + 1]] == x[o[i]]: j += 1
        for k in range(i, j + 1): r[o[k]] = (i + j) / 2 + 1
        i = j + 1
    return r


def spearman(a, b):
    ra, rb = ranks(a), ranks(b); n = len(a); ma, mb = sum(ra) / n, sum(rb) / n
    num = sum((x - ma) * (y - mb) for x, y in zip(ra, rb))
    return num / (sum((x - ma) ** 2 for x in ra) * sum((y - mb) ** 2 for y in rb)) ** 0.5


keys = sorted(k for k in W if k in R)
for k in keys: print(f'{k:22s} WER {W[k]:5.1f}  recall {100*R[k]:5.1f}')
k11 = [k for k in keys if '+3' not in k]
rho11 = spearman([W[k] for k in k11], [R[k] for k in k11]); rho12 = spearman([W[k] for k in keys], [R[k] for k in keys])
print(f'n={len(k11)} without +3 dB: Spearman rho = {rho11:.2f};  n={len(keys)} with it: rho = {rho12:.2f}')
m['wer_recall_spearman'] = dict(n_without_plus3=len(k11), rho_without_plus3=rho11, n_all=len(keys), rho_all=rho12,
                                points={k: [W[k], R[k]] for k in keys})
json.dump(m, open(os.path.join(ANA, 'out', 'metrics.json'), 'w'), indent=1, default=float)
