"""Chart for the Nov 11 merger results slide: held-out F1 for every merger field, with the method the combined
pipeline uses for it, and fine-tuned GLiNER alone as a marker on the fields GLiNER can extract.

Reads the scored runs in mergers_extraction/outputs, so it stays in sync with the pipeline:
    .venv/bin/python capstone-presentation/scripts/make_merger_results_figure.py
Writes capstone-presentation/figures/merger_results_by_field.png
"""
import math
from pathlib import Path

import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
import pandas as pd

ROOT = Path(__file__).resolve().parents[2]
OUT = ROOT / 'mergers_extraction' / 'outputs'
MODEL = 'medium_val_onepass'
NAVY, TEAL, SLATE, GREY = '#04243C', '#2B9CAE', '#475569', '#9AA5B1'

CORE = {'merger_subsidiary': 'Merger subsidiary', 'cash_consideration': 'Cash per share',
        'expected_closing': 'Expected closing', 'shareholder_vote_date': 'Shareholder vote date',
        'security_description': 'Security', 'target': 'Target', 'acquirer': 'Acquirer',
        'stock_exchange_ratio': 'Exchange ratio', 'election_deadline': 'Election deadline',
        'effective_date': 'Effective date'}
SUMMARY = {'event_status_details': 'Status details', 'event_status': 'Event status',
           'consideration_type': 'Consideration type', 'closing_conditions': 'Closing conditions',
           'available_options': 'Holder options', 'stock_exchange_ratio_qualifications': 'Ratio qualifications',
           'cash_consideration_qualifications': 'Cash qualifications', 'default_option': 'Default option',
           'other_consideration': 'Other consideration'}
METHODS = {'fine-tuned GLiNER': 'fine-tuned GLiNER', 'role rule': 'party-definition rule',
           'cash filter': 'cash filter', 'date rules': 'date rules', 'Qwen3 4B': 'Qwen3 4B'}

best = pd.read_csv(OUT / 'pipeline' / f'combined_{MODEL}_holdout' / 'per_field.csv').set_index('field')
gliner = pd.read_csv(OUT / f'gliner_finetuned_{MODEL}_holdout' / 'learned_windows' / 'finetuned' / 'per_field.csv').set_index('field')


def f1(f):
    v = best.at[f, 'combined_f1']
    return -1 if pd.isna(v) else v


rows = []  # top to bottom: (label, field) or (heading, None)
rows.append(('Core deal terms', None))
rows += [(CORE[f], f) for f in sorted(CORE, key=f1, reverse=True)]
rows.append(('Summaries (LLM only)', None))
rows += [(SUMMARY[f], f) for f in sorted(SUMMARY, key=f1, reverse=True)]

plt.rcParams.update({'font.family': 'Helvetica Neue', 'font.size': 13, 'text.color': NAVY,
                     'axes.edgecolor': GREY, 'xtick.color': SLATE, 'ytick.color': NAVY})
fig, ax = plt.subplots(figsize=(10.9, 6.6), dpi=220)
n = len(rows)
ticks, labels = [], []
for i, (label, f) in enumerate(rows):
    y = n - 1 - i
    if f is None:
        ax.text(-0.012, y - 0.05, label, ha='right', va='center', fontsize=12.5, fontweight='bold', color=TEAL,
                transform=ax.get_yaxis_transform())
        continue
    ticks.append(y)
    labels.append(label)
    b = best.at[f, 'combined_f1']
    method = METHODS[best.at[f, 'method_used']]
    if pd.isna(b):  # the method gave no answer at all
        ax.text(0.01, y, f'no answers given (0 wrong)   {method}', va='center', fontsize=11.5, color=SLATE)
        continue
    ax.barh(y, b, height=0.62, color=TEAL, zorder=2)
    end = b
    if f in gliner.index and not pd.isna(gliner.at[f, 'learned_f1']):
        g = gliner.at[f, 'learned_f1']
        ax.plot([g, g], [y - 0.42, y + 0.42], color=NAVY, lw=2.2, zorder=3)
        end = max(b, g)
    ax.text(end + 0.015, y, f'{b:.2f}', va='center', fontsize=12.5, color=NAVY)
    wrong = f'  ({int(best.at[f, "fp"])} wrong)' if b == 0 and best.at[f, 'fp'] else ''
    ax.text(end + 0.085, y, method + wrong, va='center', fontsize=11.5, color=SLATE)
ax.set_yticks(ticks, labels, fontsize=12.5)
ax.set_ylim(-0.6, n + 0.4)
ax.set_xlim(0, 1.25)
ax.set_xticks([0, 0.25, 0.5, 0.75, 1.0])
ax.tick_params(axis='x', labelsize=11.5)
ax.tick_params(axis='y', length=0)
ax.set_xlabel('F1 on held-out filings', fontsize=12, color=SLATE)
for side in ('top', 'right', 'left'):
    ax.spines[side].set_visible(False)
ax.grid(axis='x', color='#DDDDDD', lw=0.8, zorder=0)
# direct legend, top right
ly = 5.2  # empty space to the right of the short summary bars
ax.add_patch(plt.Rectangle((0.70, ly - 0.18), 0.025, 0.36, color=TEAL))
ax.text(0.74, ly, 'method used for the field', fontsize=11.5, va='center')
ax.plot([0.7125, 0.7125], [ly - 1.0 - 0.3, ly - 1.0 + 0.3], color=NAVY, lw=2.2)
ax.text(0.74, ly - 1.0, 'fine-tuned GLiNER alone', fontsize=11.5, va='center')
fig.tight_layout()
dest = Path(__file__).resolve().parents[1] / 'figures' / 'merger_results_by_field.png'
fig.savefig(dest, transparent=True)
print('wrote', dest)
