import os, sys; sys.path.insert(0, os.path.dirname(os.path.abspath(__file__))); from paths import *  # noqa: E402,F401,F403
"""Figure: accuracy at each stage from recording to chart entry (version 3).

Claim: where transcripts were usable, most accuracy was lost when values were linked to observation
times; at +3 dB the transcript itself failed. Panel (a) shows three stage measures per Suite A file.
Panel (b) shows that word accuracy did not predict entry accuracy across the 12 version 3 files.
Design: nature-figure contract (one claim, hero panel, restrained palette, direct labels,
5 pt text floor, render-time alignment check) and MIT CommLab message titles.
"""
import json
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt

m = json.load(open(os.path.join(ANA, 'out', 'metrics.json')))['stage_and_overall_accuracy']
plt.rcParams.update({'font.family': 'sans-serif', 'font.sans-serif': ['Arial', 'Helvetica', 'Liberation Sans', 'DejaVu Sans'], 'font.size': 7,
                     'axes.linewidth': 0.6, 'axes.edgecolor': '#555555', 'xtick.color': '#333333', 'ytick.color': '#333333',
                     'pdf.fonttype': 42, 'svg.fonttype': 'none', 'axes.spines.top': False, 'axes.spines.right': False,
                     'xtick.major.size': 2.5, 'ytick.major.size': 2.5})
BLUE, ORANGE, GRAY, DGRAY = '#1f6fd1', '#f47230', '#b0b0b0', '#6e6e6e'
MM = 1 / 25.4
# Canvas sized so the tight-cropped PDF is about 165 mm wide (report text width) and prints at 1:1. Marker code shared with Figure 3: open = clean, filled = added noise.
fig, ax = plt.subplots(1, 2, figsize=(188 * MM, 70 * MM), gridspec_kw=dict(wspace=0.32, width_ratios=[1.15, 1]))

# (a) stage slope chart, Suite A version 3 files
a = ax[0]
tr = {r['file']: r for r in m['transcripts'] if r['suite'] == 'A'}
va = m['value_accuracy_suiteA']
order = [('Set 1 clean', 'Set 1 clean', 'clean'), ('Set 2 clean', 'Set 2 clean', 'clean'), ('Set 3 clean', 'Set 3 clean', 'clean'),
         ('Set 3 +18', 'Set 3 +18', '+18 dB'), ('Set 2 +8', 'Set 2 +8', '+8 dB'), ('Set 1 +3', 'Set 1 +3', '+3 dB')]
# Suite A only, so one marker shape (circle); noise level by colour and line style, open marker = clean file.
style = {'clean': (BLUE, 1.4, 'o', '-'), '+18 dB': (DGRAY, 1.0, 'o', '-'), '+8 dB': (DGRAY, 1.0, 'o', (0, (3, 1.5))), '+3 dB': (ORANGE, 1.4, 'o', '-')}
X = [0, 1, 2]
for wkey, vkey, cond in order:
    ys = [tr[wkey]['word_accuracy'], va[vkey]['value_accuracy'], va[vkey]['entry_accuracy']]
    col, lw, mk, ls = style[cond]
    a.plot(X, ys, color=col, lw=lw, ls=ls, marker=mk, ms=3.6, mfc='white' if cond == 'clean' else col, mec=col, mew=0.9,
           alpha=0.9 if cond == 'clean' else 1, zorder=3 if cond in ('clean', '+3 dB') else 2)
# direct labels at the right end, de-overlapped by hand-free spreading
ends = sorted([(va[v]['entry_accuracy'], cond, v) for _, v, cond in order])
lab = {'clean': 'clean (3 files)', '+18 dB': '+18 dB', '+8 dB': '+8 dB', '+3 dB': '+3 dB'}
placed = []
for y, cond, v in ends:
    if cond == 'clean' and any(c == 'clean' for c, _ in placed): continue
    yy = max(y, 5) if cond != 'clean' else sum(va[k]['entry_accuracy'] for k in ('Set 1 clean', 'Set 2 clean', 'Set 3 clean')) / 3
    while any(abs(yy - p) < 6 for _, p in placed): yy += 6
    placed.append((cond, yy))
    a.text(2.12, yy, lab[cond], va='center', ha='left', fontsize=6.5, color=style[cond][0], fontweight='bold' if cond in ('clean', '+3 dB') else 'normal')
a.set_xticks(X); a.set_xticklabels(['Word accuracy\n(100 - WER)', 'Values correct\n(time ignored)', 'Entries correct\n(value and time)'])
a.set_xlim(-0.25, 2.75); a.set_ylim(-3, 103); a.set_ylabel('Accuracy (%)')
a.yaxis.grid(True, color='#ececec', lw=0.5); a.set_axisbelow(True)
a.set_title('(a) Linking values to times lost the most accuracy,\nexcept at +3 dB, where the transcript failed', loc='left', fontsize=7, fontweight='bold')

# (b) word accuracy vs entry accuracy, all 12 version 3 files
b = ax[1]
rec = m.get('_recall_by_file')
import csv
wr = json.load(open(os.path.join(ANA, 'out', 'metrics.json'))).get('wer_recall_spearman', {}).get('points', {})
# Marker code: Suite A circles (open = clean, filled = added noise; orange = +3 dB), Suite B filled squares
# (noise-added files, +19 to +21 dB), Suite C open triangles (no added noise).
from matplotlib.lines import Line2D
for k, (w, r) in wr.items():
    s = k[0]
    if s == 'A':
        marker = 'o'; col = ORANGE if '+3' in k else (BLUE if 'clean' in k else DGRAY); fill = 'white' if 'clean' in k else col
    elif s == 'B':
        marker, col = 's', DGRAY; fill = col
    else:
        marker, col = '^', DGRAY; fill = 'white'
    b.plot(100 - w, 100 * r, marker, ms=4.2, mec=col, mfc=fill, mew=0.9, color=col, zorder=3)
b.set_xlim(35, 100); b.set_ylim(-3, 103); b.set_xlabel('Word accuracy, 100 - WER (%)'); b.set_ylabel('Entries correct (%)')
# no grid in (b): the key sits in the empty upper-left area and grid lines would cross its text
b.text(45, 10, '+3 dB', color=ORANGE, fontsize=6.5, fontweight='bold', va='center')
H = [Line2D([], [], ls='', marker='o', ms=4.2, mec=BLUE, mfc='white', mew=0.9, label='Suite A, clean'),
     Line2D([], [], ls='', marker='o', ms=4.2, mec=DGRAY, mfc=DGRAY, mew=0.9, label='Suite A, +18 or +8 dB'),
     Line2D([], [], ls='', marker='s', ms=4.2, mec=DGRAY, mfc=DGRAY, mew=0.9, label='Suite B, +19 to +21 dB'),
     Line2D([], [], ls='', marker='^', ms=4.2, mec=DGRAY, mfc='white', mew=0.9, label='Suite C, no added noise')]
b.legend(handles=H, loc='upper left', bbox_to_anchor=(0.0, 1.0), fontsize=6, frameon=True, facecolor='white', edgecolor='none', framealpha=1, handletextpad=0.3, borderaxespad=0.2, labelspacing=0.35)
sp = json.load(open(os.path.join(ANA, 'out', 'metrics.json')))['wer_recall_spearman']
b.text(37, 40, 'Spearman ρ = %.2f\nwithout +3 dB (n = %d)' % (sp['rho_without_plus3'], sp['n_without_plus3']), fontsize=6, color='#333333', va='center')
b.set_title('(b) At 79% word accuracy or more, entries\ncorrect varied from 53% to 94%', loc='left', fontsize=7, fontweight='bold')
fig.canvas.draw()
try:
    from audit_panel_alignment import require_matplotlib_panel_alignment
    require_matplotlib_panel_alignment(fig, json_out=os.path.join(FIGDIR, 'fig_stage_accuracy.alignment.json'), tolerance_pt=1.5,
                                       exemptions=[{'panels': ['a', 'b'], 'checks': ['panel-width'], 'reason': 'panel (a) is the hero panel and is intentionally wider'}],
                                       strict=True)
except ImportError:
    pass
fig.savefig(os.path.join(FIGDIR, 'fig_stage_accuracy.pdf'), bbox_inches='tight')
fig.savefig(os.path.join(FIGDIR, 'fig_stage_accuracy.svg'), bbox_inches='tight')
fig.savefig(os.path.join(ANA, 'fig_stage_accuracy.png'), dpi=600, bbox_inches='tight')
print('ok')
