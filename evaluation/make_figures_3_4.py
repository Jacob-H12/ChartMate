import os, sys; sys.path.insert(0, os.path.dirname(os.path.abspath(__file__))); from paths import *  # noqa: E402,F401,F403
"""Figures 3 and 4 of the ChartMate report.

Design: MIT CommLab figure guide (message titles, direct labels, simple colour) and the
nature-figure contract (one claim per figure, paired comparisons on matched passages,
one uncertainty definition per panel family, 5 pt text floor, render-time alignment check).

Figure 3 claim: within the same passages, adding noise lowered recall and raised word error rate.
Each Suite A set exists in a clean and a noise-added version, so each noise level is drawn as a
paired change (clean -> noisy) on the same 12 passages, not against a pooled clean value.
"""
import csv, json, random, collections
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
import numpy as np

F = FIGDIR; P = os.path.join(ANA, 'out')
m = json.load(open(os.path.join(P, 'metrics.json'))); wer = json.load(open(os.path.join(SCR, 'wer.json')))
plt.rcParams.update({'font.family': 'sans-serif', 'font.sans-serif': ['Arial', 'Helvetica', 'Liberation Sans', 'DejaVu Sans'],
                     'font.size': 7, 'axes.linewidth': 0.6, 'axes.edgecolor': '#555555', 'xtick.color': '#333333',
                     'ytick.color': '#333333', 'axes.labelcolor': '#191919', 'text.color': '#191919',
                     'pdf.fonttype': 42, 'svg.fonttype': 'none', 'axes.spines.top': False,
                     'axes.spines.right': False, 'legend.frameon': False, 'xtick.major.size': 2.5,
                     'ytick.major.size': 2.5})
BLUE, ORANGE, LORANGE, GRAY, DGRAY = '#1f6fd1', '#f47230', '#f9b48e', '#c4c4c4', '#8c8c8c'
MM = 1 / 25.4
AUD_V1 = os.path.join(AUD, 'combined_set1-3/test/ChartMate_Draft_Field_Audit.csv')
AUD_V3 = os.path.join(AUD, '0.3.1_combined_1-3/ChartMate_Draft_Field_Audit_Qwen3-8B.csv')


def load_rows(path):
    rows = list(csv.DictReader(open(path)))
    if path == AUD_V1:  # spurious entry recorded in the version 1 log (row A001) but not in its field audit; see metrics.py
        rows.append(dict(run='set1_noise', script_id='S04_08', time='', field='companion', value='', status='Extra',
                         output_observation='1', output_value='trainees', output_time='10:00', error='unsupported companion entry (V1 log A001)'))
    return rows


def try_alignment(fig, name):
    """Render-time panel alignment check (nature-figure QA). Optional: skipped if the auditor is absent."""
    try:
        from audit_panel_alignment import require_matplotlib_panel_alignment
    except ImportError:
        return
    fig.canvas.draw()
    require_matplotlib_panel_alignment(fig, json_out=os.path.join(F, name + '.alignment.json'),
                                       tolerance_pt=1.5, gutter_tolerance_pt=1.5, strict=True)


# ---------- per-run counts and passage-cluster bootstrap (same method as metrics.py) ----------
def runs(path):
    rows = load_rows(path)
    out = {}
    for run in sorted(set(r['run'] for r in rows)):
        cl = collections.defaultdict(collections.Counter)
        for r in rows:
            if r['run'] == run:
                s = r['status']; cl[r['script_id']]['C' if s == 'Correct' else 'I' if s == 'Incorrect' else 'M' if s == 'Missing' else 'X'] += 1
        out[run] = list(cl.values())
    return out


def rp(c):
    C, I, M, X = c['C'], c['I'], c['M'], c['X']
    return (C / (C + I + M) if C + I + M else float('nan'), C / (C + I + X) if C + I + X else float('nan'))


def boot(cl, rng, B=4000):
    tot = sum(cl, collections.Counter()); est = rp(tot); vals = []
    for _ in range(B):
        s = collections.Counter()
        for _ in cl: s.update(rng.choice(cl))
        vals.append(rp(s))
    ci = []
    for i in range(2):
        v = sorted(x[i] for x in vals if x[i] == x[i])
        ci.append((v[int(.025 * len(v))], v[min(len(v) - 1, int(.975 * len(v)))]) if v else (float('nan'),) * 2)
    return est, ci


rng = random.Random(20261209)
RUNS = {'V1': runs(AUD_V1), 'V3': runs(AUD_V3)}
STATS = {(v, run): boot(cl, rng) for v in ('V1', 'V3') for run, cl in RUNS[v].items()}
SETS = [('set3', '+18 dB'), ('set2', '+8 dB'), ('set1', '+3 dB')]   # ordered by added noise
WRUN = {'V1': 'V1 0.1.0 (M2, 22 Nov)', 'V3': 'V3 0.3.1 (M5, 5 Dec, scored)'}
WTIER = {'set1': ('Set 1 clean', 'Set 1 severe +3'), 'set2': ('Set 2 clean', 'Set 2 medium +8'), 'set3': ('Set 3 clean', 'Set 3 light +18')}
WER = {(w['run'], w['recording']): w['WER'] for w in wer}

# ---------- Figure 3 ----------
# Canvas sized so the tight-cropped PDF is about 165 mm wide (report text width): text prints at its set size (7 pt, minimum 6 pt).
fig, ax = plt.subplots(1, 3, figsize=(190 * MM, 66 * MM), gridspec_kw=dict(wspace=0.40))
STY = {'V3': dict(color=BLUE, lw=1.3, ms=4.2, mk='o', dx=0.06, z=4), 'V1': dict(color=DGRAY, lw=0.8, ms=3.2, mk='s', dx=-0.06, z=3)}
titles = ['(a) Recall fell in every set\nonce noise was added',
          '(b) V3 precision held at +18 dB,\nthen fell at +8 and +3 dB',
          '(c) Word error rate rose\nin every set']
for j in range(3):
    a = ax[j]
    for v in ('V1', 'V3'):
        st = STY[v]
        for k, (s, lab) in enumerate(SETS):
            xs = [k - 0.17 + st['dx'], k + 0.17 + st['dx']]
            if j < 2:
                pts = [STATS[(v, f'{s}_clean')], STATS[(v, f'{s}_noise')]]
                ys = [100 * p[0][j] for p in pts]; los = [100 * p[1][j][0] for p in pts]; his = [100 * p[1][j][1] for p in pts]
            else:
                ys = [WER[(WRUN[v], WTIER[s][0])], WER[(WRUN[v], WTIER[s][1])]]; los = his = ys
            ok = [y == y for y in ys]
            if all(ok): a.plot(xs, ys, color=st['color'], lw=st['lw'], zorder=st['z'])
            for i, (x, y, lo, hi) in enumerate(zip(xs, ys, los, his)):
                if y != y:
                    a.text(x, 4, 'run\nfailed', ha='center', va='bottom', fontsize=6, color=DGRAY); continue
                if j < 2: a.plot([x, x], [lo, hi], color=st['color'], lw=0.7, alpha=0.55, zorder=st['z'] - 1)
                a.plot(x, y, st['mk'], ms=st['ms'], mec=st['color'], mew=0.9,
                       mfc='white' if i == 0 else st['color'], zorder=st['z'] + 1)
    a.set_xticks(range(3)); a.set_xticklabels([f'Set {s[-1]}\n{lab}' for s, lab in SETS])
    a.set_xlim(-0.55, 2.55)
    a.set_ylim((-3, 103) if j < 2 else (0, 75))
    a.set_ylabel(['Recall (%)', 'Precision (%)', 'Word error rate (%)'][j])
    a.yaxis.grid(True, color='#ececec', lw=0.5); a.set_axisbelow(True)
    a.set_title(titles[j], loc='left', fontsize=7, fontweight='bold')
# direct labels: versions and the open/filled marker meaning, once
r3 = 100 * STATS[('V3', 'set3_clean')][0][0]; r1 = 100 * STATS[('V1', 'set3_clean')][0][0]
n3 = 100 * STATS[('V3', 'set3_noise')][0][0]
ax[0].text(0.17 + 0.06 + 0.11, n3, 'V3', color=BLUE, fontsize=7, fontweight='bold', ha='left', va='center')
ax[0].text(0.17 - 0.06 + 0.10, 9, 'V1', color=DGRAY, fontsize=7, fontweight='bold', ha='left', va='center')
fig.text(0.5, -0.07, 'Suite A files (12 passages each). Open marker: clean file; filled marker: the same file with added noise.\n'
         'Vertical lines: passage-level bootstrap 95% CI. V3, version 3; V1, version 1.', ha='center', va='top', fontsize=6.5, color='#333333')
try_alignment(fig, 'fig3_performance')
fig.savefig(os.path.join(F, 'fig3_performance.pdf'), bbox_inches='tight'); fig.savefig(os.path.join(F, 'fig3_performance.svg'), bbox_inches='tight')
fig.savefig(os.path.join(ANA, 'fig3.png'), dpi=600, bbox_inches='tight')

# ---------- Figure 4 ----------
conds = ['clean', '+18 dB', '+8 dB', '+3 dB']
fig = plt.figure(figsize=(172 * MM, 108 * MM)); gs = fig.add_gridspec(2, 3, height_ratios=[1.05, 1], hspace=0.62, wspace=0.55)
a = fig.add_subplot(gs[0, :]); ax_top = a


def comp(path):
    rows = load_rows(path); out = {}
    for c in conds:
        sub = [r for r in rows if (('clean' if r['run'].endswith('clean') else {'set1': '+3 dB', 'set2': '+8 dB', 'set3': '+18 dB'}[r['run'][:4]]) == c)]
        n = dict(C=0, T=0, V=0, M=0, X=0)
        for r in sub:
            s = r['status']
            if s == 'Correct': n['C'] += 1
            elif s == 'Missing': n['M'] += 1
            elif s == 'Extra': n['X'] += 1
            else:
                e = r['error'].lower(); n['T' if ('time' in e and 'value' not in e and 'field' not in e) else 'V'] += 1
        out[c] = n
    return out


cmpd = {'V1': comp(AUD_V1), 'V3': comp(AUD_V3)}
labels = []; y = 0; ys = []
cats = [('C', 'Correct', BLUE), ('T', 'Wrong time only', ORANGE), ('V', 'Wrong value or field', LORANGE), ('M', 'Missing', GRAY)]
for c in conds:
    for v in ('V1', 'V3'):
        n = cmpd[v][c]; E = n['C'] + n['T'] + n['V'] + n['M']; left = 0
        for k, lab, col in cats:
            w = 100 * n[k] / E
            a.barh(y, w, left=left, height=0.72, color=col, edgecolor='white', linewidth=1, label=lab if y == 0 else None)
            # label only the two error types the panel argues about
            if k in ('T', 'V') and w >= 6: a.text(left + w / 2, y, f"{n[k]}", ha='center', va='center', fontsize=6, color='#191919')
            left += w
        if E == n['M'] and v == 'V1': a.text(50, y, 'run failed: no table', ha='center', va='center', fontsize=6, color='#333333')
        a.text(101, y, f"+{n['X']} spurious", va='center', fontsize=6, color='#555555')
        labels.append(f"{v}  {'Clean' if c == 'clean' else c}"); ys.append(y); y += 1
    y += 0.4
a.set_yticks(ys); a.set_yticklabels(labels); a.invert_yaxis(); a.set_xlim(0, 100); a.set_xlabel('Share of reference entries (%)')
a.legend(ncol=4, loc='lower left', bbox_to_anchor=(0, 1.0), fontsize=6.5, handlelength=1.2, columnspacing=1.2)
a.set_title('(a) A wrong observation time was the most common error, except for V3 at +3 dB', loc='left', fontsize=7, fontweight='bold', pad=16)


def cmplot(a, M, title, rl, cl):
    M = np.array(M); a.imshow(np.zeros_like(M), cmap=matplotlib.colors.ListedColormap(['#f3f3f3']), vmin=0, vmax=1)
    for i in range(2):
        for j in range(2):
            off = i != j
            if off: a.add_patch(plt.Rectangle((j - 0.47, i - 0.47), 0.94, 0.94, fill=True, facecolor='#fef0e8', edgecolor=ORANGE, lw=1.2))
            a.text(j, i, str(M[i, j]), ha='center', va='center', fontsize=9, color=ORANGE if off else '#191919', fontweight='bold')
    a.set_xticks([0, 1]); a.set_xticklabels(cl); a.set_yticks([0, 1]); a.set_yticklabels(rl)
    for s in a.spines.values(): s.set_visible(False)
    a.tick_params(length=0); a.set_title(title, loc='left', fontsize=7, fontweight='bold')


def alert_title(letter, cond, c):
    n = c['TP'] + c['FN']; got = 'all %d alerts' % n if c['FN'] == 0 else '%d of %d alerts' % (c['TP'], n)
    return '(%s) V3, %s: %s\nextracted; %d false alert%s' % (letter, cond, got, c['FP'], '' if c['FP'] == 1 else 's')


for k, (key, letter, cond) in enumerate([('V3|clean', 'b', 'clean'), ('V3|noisy', 'c', 'noisy')]):
    c = m['alert_cm'][key]; a = fig.add_subplot(gs[1, k])
    if k == 0: ax_b = a
    cmplot(a, [[c['TP'], c['FN']], [c['FP'], c['TN']]], alert_title(letter, cond, c), ['Alert in\nreference', 'No alert in\nreference'], ['Alert\nextracted', 'No alert\nextracted'])
rf = m['review_flags']; a = fig.add_subplot(gs[1, 2])
cmplot(a, [[rf['flagged_errors'], rf['unflagged_errors']], [rf['flagged_correct'], rf['unflagged_correct']]],
       '(d) V3: %d of %d wrong entries\nshowed no warning' % (rf['unflagged_errors'], rf['flagged_errors'] + rf['unflagged_errors']),
       ['Entry\nwrong', 'Entry\ncorrect'], ['Warning\nshown', 'No\nwarning'])
# align panel (a) with the outer edges of the square matrices (b) and (d)
fig.canvas.draw(); pa, pb, pd = ax_top.get_position(), ax_b.get_position(), a.get_position()
ax_top.set_position([pb.x0, pa.y0, pd.x1 - pb.x0, pa.height])
try_alignment(fig, 'fig4_errors_confusion')
fig.savefig(os.path.join(F, 'fig4_errors_confusion.pdf'), bbox_inches='tight'); fig.savefig(os.path.join(F, 'fig4_errors_confusion.svg'), bbox_inches='tight')
fig.savefig(os.path.join(ANA, 'fig4.png'), dpi=600, bbox_inches='tight')
json.dump({f'{v}|{run}': dict(recall=s[0][0], precision=s[0][1], recall_ci=s[1][0], precision_ci=s[1][1]) for (v, run), s in STATS.items()},
          open(os.path.join(P, 'fig3_per_file_stats.json'), 'w'), indent=1, default=float)
print('ok')
