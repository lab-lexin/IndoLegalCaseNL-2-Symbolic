"""Figures of Chapter 4, made from saved results only (analysis/results/summary.json and
decisions.csv in runs/report/subq/, written by scripts/eval/03_score.py; training logs in
runs/training/). No model calls. Needs matplotlib.

  python -B -X utf8 analysis/ch4_figures.py

v30 (2026-12-04): only figures that show something the tables do not. Removed: outcomes by cause,
accepted SRs against score, paired differences (the numbers stay in the text).
Writes PDFs to runs/report/analysis/:
  tokens.pdf       translation tokens and calls per decision, every condition    (Section 4.2.4)
  rq1-length.pdf   share of decisions with an accepted SR by decision length,
                   the five models of RQ1                                         (Section 4.3)
  accept-quality.pdf  accepted SRs against completeness on accepted SRs, all
                   conditions (v54)                                              (Section 4.2.2)
  rq2-length.pdf   the six RQ2 workflows by decision length: acceptance and
                   scores on accepted SRs (v54; replaces rq2b-length.pdf)        (Section 4.4)
  ft-loss.pdf      training and validation loss of the four runs; made only when
                   runs/training/qwen35_9b_final_<config>_v001/metrics.jsonl and
                   eval_summary.jsonl exist (written by training/train.py)        (Section 4.5)
Decision length = number of source passages (completeness labels of any judged condition; all
100 decisions have one and the counts agree). Bands: short <= 19, medium 20-28, long >= 29
passages (32, 35 and 33 decisions; no length is split between bands).
Palette: reference categorical slots (blue, aqua, orange, violet), checked with the dataviz
validator (adjacent pairs, light surface).
"""
import csv, json
from pathlib import Path
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt

ROOT = Path(__file__).resolve().parents[1]
REPORT = ROOT / 'runs/report/subq'    # written by scripts/eval/03_score.py
OUT = ROOT / 'runs/report/analysis'
HERE = REPORT
S = json.load(open(HERE / 'summary.json', encoding='utf-8'))
C = S['conditions']
ROWS = list(csv.DictReader(open(HERE / 'decisions.csv', encoding='utf-8')))
GROUPS = [['G4-a3', 'G2-a3', 'SL-a3', 'Q4-a3'], ['Q9-a3'], ['Q9-a0', 'Q9-a1', 'Q9-a2', 'Q9-b1', 'Q9-c1'],
          ['Q9FT-a0-zs', 'Q9FT-a0-fs', 'Q9FT-a1-zs', 'Q9FT-a1-fs']]  # students added 2026-12-09 (author)
BLUE, AQUA, ORANGE, VIOLET = '#257de0', '#00b894', '#f47230', '#6a4ce2'
INK, MUTED, GRID = '#191919', '#666666', '#e3e3e3'
plt.rcParams.update({'font.size': 8, 'axes.edgecolor': MUTED, 'axes.labelcolor': INK,
                     'xtick.color': MUTED, 'ytick.color': MUTED, 'axes.spines.top': False,
                     'axes.spines.right': False, 'pdf.fonttype': 42})


def save(fig, name):
    OUT.mkdir(parents=True, exist_ok=True)
    fig.savefig(OUT / name, bbox_inches='tight')
    plt.close(fig)
    print('wrote', name)


# ---- decision length (passages) and bands
LEN = {}
for r in ROWS:
    if r['judged'] == 'True' and r['C']:
        n = int(r['c_main_pass']) + int(r['c_main_partial']) + int(r['c_main_fail'])
        assert LEN.setdefault(r['packet_id'], n) == n, r['packet_id']
assert len(LEN) == 100
CUT = (19, 28)


def band(pid):
    n = LEN[pid]
    return 0 if n <= CUT[0] else (1 if n <= CUT[1] else 2)


N_BAND = [sum(band(p) == b for p in LEN) for b in range(3)]
BAND_NAMES = ['Short\n(%d–%d passages)' % (min(LEN.values()), CUT[0]),
              'Medium\n(%d–%d passages)' % (CUT[0] + 1, CUT[1]),
              'Long\n(%d–%d passages)' % (CUT[1] + 1, max(LEN.values()))]

# ---- tokens per decision, all conditions
names, ys, y = [], {}, 0
for i, g in enumerate(GROUPS):
    for n in g:
        ys[n] = y
        y -= 1
    y -= 0.6
fig, ax = plt.subplots(figsize=(6.3, 3.7))
# v41 (2026-12-09, author): means over the decisions with an accepted SR, because a failed
# decision stops early and would make a failing condition look cheap.
ACC = {}
for r in ROWS:
    if r['outcome'].startswith('succeeded'):
        ACC.setdefault(r['condition'], []).append(r)
for n, y in ys.items():
    a = ACC[n]
    i = sum(float(r['tr_input']) for r in a) / len(a) / 1000
    o = sum(float(r['tr_output']) for r in a) / len(a) / 1000
    t = {'calls_per_decision': sum(float(r['tr_calls']) for r in a) / len(a)}
    ax.barh(y, i, color=BLUE, height=0.7, edgecolor='white', linewidth=1, label='Input' if n == 'G4-a3' else None)
    ax.barh(y, o, left=i, color=ORANGE, height=0.7, edgecolor='white', linewidth=1,
            label='Output' if n == 'G4-a3' else None)
    ax.text(i + o + 1, y, '%.1f calls' % t['calls_per_decision'], va='center', fontsize=6.5, color=INK)
ax.set_yticks(list(ys.values()), list(ys.keys()))
ax.set_xlabel('Translation tokens per decision with an accepted SR (thousands)')
ax.legend(frameon=False, fontsize=7, loc='upper right')
save(fig, 'tokens.pdf')

# ---- RQ1: share of decisions with an accepted SR by length
fig, ax = plt.subplots(figsize=(6.3, 2.7))
for n, col in (('Q9-a3', BLUE), ('Q4-a3', AQUA), ('G4-a3', ORANGE), ('G2-a3', '#c2387a'), ('SL-a3', VIOLET)):
    acc = [0, 0, 0]
    for r in ROWS:
        if r['condition'] == n and r['outcome'].startswith('succeeded'):
            acc[band(r['packet_id'])] += 1
    share = [100 * acc[b] / N_BAND[b] for b in range(3)]
    ax.plot(range(3), share, color=col, lw=2, marker='o', ms=6, mec='white', mew=1.5, label=n)
    # end labels, nudged apart where two lines end close together
    nudge = {'Q9-a3': 2, 'Q4-a3': -2, 'SL-a3': 4, 'G4-a3': -6, 'G2-a3': 3}[n]
    ax.annotate('%s  %.0f%%' % (n, share[2]), (2, share[2]), xytext=(10, nudge), textcoords='offset points',
                va='center', fontsize=7, color=INK)
ax.set_xticks(range(3), ['%s\n%d decisions' % (BAND_NAMES[b], N_BAND[b]) for b in range(3)])
ax.set_xlim(-0.3, 2.7)
ax.set_ylim(0, 105)
ax.set_yticks([0, 25, 50, 75, 100])
ax.yaxis.grid(True, color=GRID, lw=0.8)
ax.set_axisbelow(True)
ax.set_ylabel('Decisions with an accepted SR (%)')
ax.legend(frameon=False, fontsize=7, ncol=5, loc='lower left', bbox_to_anchor=(0, 1.0))
save(fig, 'rq1-length.pdf')

# ---- v54 (2026-12-10, author): accepted SRs against completeness on accepted SRs, all 14
# conditions. Completeness over all 100 = (accepted / 100) x completeness on accepted SRs (printed
# below as a check). v54b: the curves of equal completeness removed (author). (Section 4.2.2)
import numpy as np
POINTS = {}
for n in sum(GROUPS, []):
    a = [r for r in ROWS if r['condition'] == n and r['judged'] == 'True' and r['C']]
    POINTS[n] = (len(a), sum(float(r['C']) for r in a) / len(a))
fig, ax = plt.subplots(figsize=(6.3, 3.6))
STYLE = {0: (ORANGE, 'o', 'RQ1 models'), 1: (INK, 'o', 'Q9-a3 (reference)'),
         2: (BLUE, 's', 'RQ2 workflows'), 3: (VIOLET, '^', 'RQ3 students')}
OFF = {'G4-a3': (6, -3), 'G2-a3': (6, -3), 'SL-a3': (6, -3), 'Q4-a3': (-29, 0), 'Q9-a3': (-12, 7), 'Q9-a0': (-30, 2),
       'Q9-a1': (6, -4), 'Q9-a2': (-30, -2), 'Q9-b1': (5, 4), 'Q9-c1': (-12, -12),
       'Q9FT-a0-zs': (6, -3), 'Q9FT-a0-fs': (-52, -3), 'Q9FT-a1-zs': (6, 0), 'Q9FT-a1-fs': (6, -6)}
for gi, g in enumerate(GROUPS):
    col, mk, lab = STYLE[gi]
    for k, n in enumerate(g):
        x, y = POINTS[n]
        ax.scatter(x, y, color=col, marker=mk, s=34, edgecolor='white', linewidth=0.8, zorder=3,
                   label=lab if k == 0 else None)
        ax.annotate(n, (x, y), xytext=OFF[n], textcoords='offset points', fontsize=6.5, color=INK)
ax.set_xlim(40, 101)
ax.set_ylim(0.3, 1.0)
ax.set_xlabel('Decisions with an accepted SR (of 100)')
ax.set_ylabel('Completeness on accepted SRs')
ax.yaxis.grid(True, color=GRID, lw=0.8)
ax.set_axisbelow(True)
ax.legend(frameon=False, fontsize=7, ncol=4, loc='lower left', bbox_to_anchor=(0, 1.0))
save(fig, 'accept-quality.pdf')
for n, (x, y) in POINTS.items():
    print('%-11s accepted %3d  C(acc) %.3f  C(all) %.3f' % (n, x, y, x * y / 100))

# ---- v54 (2026-12-10, author): the six RQ2 workflows by decision length: share of decisions
# with an accepted SR, and completeness and support on the accepted SRs.    (Section 4.4)
WF = [('Q9-a3', INK), ('Q9-a0', ORANGE), ('Q9-a1', BLUE), ('Q9-a2', VIOLET), ('Q9-b1', AQUA),
      ('Q9-c1', '#c2387a')]
fig, axes = plt.subplots(1, 3, figsize=(6.3, 2.6))
TAB = {}
for n, col in WF:
    acc = [[] for _ in range(3)]
    for r in ROWS:
        if r['condition'] == n and r['judged'] == 'True' and r['C']:
            acc[band(r['packet_id'])].append((float(r['C']), float(r['S'])))
    share = [100 * len(acc[b]) / N_BAND[b] for b in range(3)]
    comp = [sum(c for c, _ in acc[b]) / len(acc[b]) for b in range(3)]
    supp = [sum(s for _, s in acc[b]) / len(acc[b]) for b in range(3)]
    TAB[n] = (share, comp, supp)
    for ax, vals in zip(axes, (share, comp, supp)):
        ax.plot(range(3), vals, color=col, lw=2.2 if n == 'Q9-a3' else 1.5, marker='o', ms=4.5,
                mec='white', mew=1, label=n, zorder=3 if n == 'Q9-a3' else 2)
for ax, title in zip(axes, ('Decisions with an accepted SR (%)', 'Completeness on accepted SRs',
                             'Support on accepted SRs')):
    ax.set_title(title, fontsize=7.5, color=INK)
    ax.set_xticks(range(3), ['Short', 'Medium', 'Long'])
    ax.set_xlim(-0.3, 2.3)
    ax.yaxis.grid(True, color=GRID, lw=0.8)
    ax.set_axisbelow(True)
axes[0].set_ylim(60, 101)
axes[1].set_ylim(0.6, 0.85)
axes[2].set_ylim(0.85, 1.0)
h, l = axes[0].get_legend_handles_labels()
fig.legend(h, l, frameon=False, fontsize=7, ncol=6, loc='upper center', bbox_to_anchor=(0.5, 1.02))
fig.tight_layout(rect=(0, 0, 1, 0.92), w_pad=1.2)
save(fig, 'rq2-length.pdf')
for n, (sh, c, s) in TAB.items():
    print('%-6s share %s  C %s  S %s' % (n, ['%.0f' % v for v in sh], ['%.3f' % v for v in c],
                                         ['%.3f' % v for v in s]))
print('bands (all 100):', N_BAND)

# ---- v59 (2026-12-10, author): the four RQ3 students and their baselines by decision length, in
# the form of rq2-length.pdf. Format by colour (a0 orange, a1 blue); baselines dashed; zero-shot
# circles, few-shot triangles.                                                (Section 4.5)
FT_LINES = [('Q9-a0', ORANGE, '--', 'o'), ('Q9FT-a0-zs', ORANGE, '-', 'o'), ('Q9FT-a0-fs', ORANGE, '-', '^'),
            ('Q9-a1', BLUE, '--', 'o'), ('Q9FT-a1-zs', BLUE, '-', 'o'), ('Q9FT-a1-fs', BLUE, '-', '^')]
fig, axes = plt.subplots(1, 3, figsize=(6.3, 2.6))
TAB3 = {}
for n, col, ls, mk in FT_LINES:
    acc = [[] for _ in range(3)]
    for r in ROWS:
        if r['condition'] == n and r['judged'] == 'True' and r['C']:
            acc[band(r['packet_id'])].append((float(r['C']), float(r['S'])))
    share = [100 * len(acc[b]) / N_BAND[b] for b in range(3)]
    comp = [sum(c for c, _ in acc[b]) / len(acc[b]) for b in range(3)]
    supp = [sum(s for _, s in acc[b]) / len(acc[b]) for b in range(3)]
    TAB3[n] = (share, comp, supp, [len(a) for a in acc])
    for ax, vals in zip(axes, (share, comp, supp)):
        ax.plot(range(3), vals, color=col, ls=ls, lw=1.5, marker=mk, ms=4.5, mec='white', mew=1,
                label=n, zorder=2 if ls == '--' else 3)
for ax, title in zip(axes, ('Decisions with an accepted SR (%)', 'Completeness on accepted SRs',
                             'Support on accepted SRs')):
    ax.set_title(title, fontsize=7.5, color=INK)
    ax.set_xticks(range(3), ['Short', 'Medium', 'Long'])
    ax.set_xlim(-0.3, 2.3)
    ax.yaxis.grid(True, color=GRID, lw=0.8)
    ax.set_axisbelow(True)
axes[0].set_ylim(0, 101)
axes[1].set_ylim(0.6, 1.0)
axes[2].set_ylim(0.85, 1.0)
h, l = axes[0].get_legend_handles_labels()
fig.legend(h, l, frameon=False, fontsize=7, ncol=6, loc='upper center', bbox_to_anchor=(0.5, 1.02))
fig.tight_layout(rect=(0, 0, 1, 0.92), w_pad=1.2)
save(fig, 'rq3-length.pdf')
for n, (sh, c, s, k) in TAB3.items():
    print('%-11s n %s share %s  C %s  S %s' % (n, k, ['%.0f' % v for v in sh], ['%.3f' % v for v in c],
                                              ['%.3f' % v for v in s]))

# ---- RQ3: training and validation loss (only when the logs are copied in)
FT = {'Q9FT-a0-zs': 'w0_zs', 'Q9FT-a0-fs': 'w0_fs', 'Q9FT-a1-zs': 'w1_zs', 'Q9FT-a1-fs': 'w1_fs'}


def ftdir(n):
    return ROOT / 'runs/training' / f'qwen35_9b_final_{FT[n]}_v001'


RUNS = [('Q9FT-a0-zs', 0, 0), ('Q9FT-a0-fs', 0, 1), ('Q9FT-a1-zs', 1, 0), ('Q9FT-a1-fs', 1, 1)]
UPDATES_PER_EPOCH = 155
CHOSEN = {'Q9FT-a0-zs': 0.5, 'Q9FT-a0-fs': 1.5, 'Q9FT-a1-zs': 2.0, 'Q9FT-a1-fs': 1.5}


def lines(p):
    return [json.loads(x) for x in open(p, encoding='utf-8') if x.strip()]


if all((ftdir(n) / f).exists() for n, _, _ in RUNS for f in ('metrics.jsonl', 'eval_summary.jsonl')):
    fig, axes = plt.subplots(2, 2, figsize=(6.3, 4.2), sharex=True, sharey='row')
    for n, i, j in RUNS:
        ax = axes[i][j]
        # Q9FT-a0-zs stopped after update 47 and resumed from update 45, so updates 46-47 appear
        # twice; keep the last record of each update (2026-12-09)
        tr = sorted({r['step']: r['loss'] for r in lines(ftdir(n) / 'metrics.jsonl') if 'loss' in r}.items())
        ev = {}
        for r in lines(ftdir(n) / 'eval_summary.jsonl'):
            ev[r['step']] = r['token_loss']          # a resumed run can repeat a step; keep the last
        ax.plot([s / UPDATES_PER_EPOCH for s, _ in tr], [l for _, l in tr], color=BLUE, lw=0.8,
                alpha=0.8, label='Training loss (each update)')
        st = sorted(ev)
        ax.plot([s / UPDATES_PER_EPOCH for s in st], [ev[s] for s in st], color=ORANGE, lw=2, marker='o',
                ms=6, mec='white', mew=1.5, label='Validation loss (160 pairs)')
        # chosen checkpoint (Table ft-checkpoint: most accepted SRs on validation)
        c = CHOSEN[n]
        ax.axvline(c, color=INK, lw=0.8, ls=(0, (2, 2)))
        ax.annotate('chosen', (c, 1), xycoords=('data', 'axes fraction'), xytext=(-3 if c == 2 else 3, -2),
                    textcoords='offset points', va='top', ha='right' if c == 2 else 'left',
                    fontsize=6.5, color=INK)
        ax.set_title(n, fontsize=8, color=INK)
        ax.yaxis.grid(True, color=GRID, lw=0.8)
        ax.set_axisbelow(True)
    for ax in axes[1]:
        ax.set_xlabel('Epoch')
        ax.set_xticks([0, 0.5, 1, 1.5, 2])
    for ax in axes[:, 0]:
        ax.set_ylabel('Loss per answer token')
    for ax in axes[:, 1]:
        ax.tick_params(axis='y', length=0)
    h, l = axes[0][0].get_legend_handles_labels()
    fig.legend(h, l, frameon=False, fontsize=7, ncol=2, loc='upper center', bbox_to_anchor=(0.5, 1.0))
    fig.tight_layout(rect=(0, 0, 1, 0.95), w_pad=1.0)
    save(fig, 'ft-loss.pdf')
else:
    print('ft-loss.pdf skipped: training logs not in', FT)
