import os, sys; sys.path.insert(0, os.path.dirname(os.path.abspath(__file__))); from paths import *  # noqa: E402,F401,F403
"""Passage-clustered paired comparison of version 3 and version 1 (Suite A, human field audits).

McNemar tests treat reference entries as independent, but entries from one passage are correlated.
This script resamples passages (with all their entries, both versions together) and reports the
recall difference V3 - V1 with a percentile 95% CI (4,000 resamples). It also reports a sign-flip
permutation p-value at passage level (passage-level differences in correct-entry counts).
"""
import csv, json, random, collections

def load(path):
    rows = list(csv.DictReader(open(path)))
    for r in rows:
        if r['field'] == 'rupture' and r['value'] == 'intact': r['field'] = 'amniotic'
    return {(r['run'], r['script_id'], r['time'], r['field'], r['value']): r['status'] == 'Correct'
            for r in rows if r['status'] != 'Extra'}

v1 = load(os.path.join(AUD, 'combined_set1-3/test/ChartMate_Draft_Field_Audit.csv'))
v3 = load(os.path.join(AUD, '0.3.1_combined_1-3/ChartMate_Draft_Field_Audit_Qwen3-8B.csv'))
keys = sorted(set(v1) & set(v3))
out = {}
rng = random.Random(20261210)
for cond, sel in [('clean', lambda k: k[0].endswith('clean')), ('noisy', lambda k: not k[0].endswith('clean'))]:
    clusters = collections.defaultdict(lambda: [0, 0, 0])   # n entries, V1 correct, V3 correct
    for k in keys:
        if sel(k):
            c = clusters[(k[0], k[1])]; c[0] += 1; c[1] += v1[k]; c[2] += v3[k]
    cl = list(clusters.values())
    n = sum(c[0] for c in cl); d = (sum(c[2] for c in cl) - sum(c[1] for c in cl)) / n
    boots = []
    for _ in range(4000):
        s = [rng.choice(cl) for _ in cl]; nn = sum(c[0] for c in s)
        boots.append((sum(c[2] for c in s) - sum(c[1] for c in s)) / nn)
    boots.sort(); ci = (boots[100], boots[3899])
    diffs = [c[2] - c[1] for c in cl]; obs = abs(sum(diffs)); ext = 0; B = 20000
    for _ in range(B):
        if abs(sum(x if rng.random() < .5 else -x for x in diffs)) >= obs: ext += 1
    out[cond] = dict(n_entries=n, n_passages=len(cl), recall_v1=sum(c[1] for c in cl) / n, recall_v3=sum(c[2] for c in cl) / n,
                     diff=d, ci=ci, perm_p=(ext + 1) / (B + 1))
    print(f"{cond}: {len(cl)} passages, {n} entries; V3-V1 recall {100*d:.1f} points (95% CI {100*ci[0]:.1f} to {100*ci[1]:.1f}); passage-level sign-flip p={out[cond]['perm_p']:.4f}")
m = json.load(open(os.path.join(ANA, 'out', 'metrics.json'))); m['paired_cluster_v1_v3'] = out
json.dump(m, open(os.path.join(ANA, 'out', 'metrics.json'), 'w'), indent=1, default=float)
