"""Build the explanatory figures for the class capstone presentation.

Run from the repository root:
    python capstone-presentation/scripts/make_figures.py

Reads the evaluation outputs in notebooks/evaluation/ and writes PNGs to
capstone-presentation/figures/. Colors and fonts follow the BNY deck theme.
"""
import json
import os
from pathlib import Path

import matplotlib.pyplot as plt
import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parents[2]
# EVAL_DIR can point at a snapshot of notebooks/evaluation so charts match a given deck's numbers
EVAL = Path(os.environ.get('EVAL_DIR', ROOT / 'notebooks' / 'evaluation'))
MERGER_DIR = EVAL / 'data' / 'merger_2026-01-01_2026-09-30'
OUT = Path(__file__).resolve().parents[1] / 'figures'
OUT.mkdir(exist_ok=True)

# BNY theme colors (from the deck's theme)
NAVY, SLATE, TEAL, LIGHT_TEAL = '#04243C', '#475569', '#2B9CAE', '#CFE6E9'
SAND, RUST, GRID = '#D8CDB8', '#B4552D', '#E2E8F0'

plt.rcParams.update({
    'font.family': 'Helvetica', 'font.size': 21, 'text.color': NAVY,
    'axes.labelcolor': SLATE, 'axes.edgecolor': SLATE, 'xtick.color': SLATE, 'ytick.color': NAVY,
    'axes.spines.top': False, 'axes.spines.right': False, 'figure.facecolor': 'white',
    'axes.facecolor': 'white', 'savefig.dpi': 200,
})


def filled(series):
    """True when the LLM returned a value (not blank or N/A)."""
    text = series.astype(str).str.strip().str.lower()
    return series.notna() & ~text.isin({'n/a', 'na', 'none', 'null', '', 'nan'})


merger_log = pd.read_csv(MERGER_DIR / 'merger_run_log.csv')
tender_log = pd.read_csv(EVAL / 'tender_offer_run_log.csv')
mergers = pd.read_csv(MERGER_DIR / 'mergers.csv')
tenders = pd.read_csv(EVAL / 'tender_offers.csv')


# 1. Filing length by SEC form: merger filings dwarf tender filings
def filing_length():
    logs = pd.concat([merger_log.assign(action='Merger'), tender_log.assign(action='Tender offer')], ignore_index=True)
    order = logs.groupby('form').text_chars.median().sort_values().index
    fig, ax = plt.subplots(figsize=(11.2, 7.0))
    rng = np.random.default_rng(7)
    novel = 500_000  # roughly a 90,000-word novel
    for y, form in enumerate(order):
        rows = logs[logs.form == form]
        jitter = rng.uniform(-0.18, 0.18, len(rows))
        ax.scatter(rows.text_chars, y + jitter, s=50, color=TEAL, alpha=0.55, linewidths=0)
        med = rows.text_chars.median()
        ax.plot([med, med], [y - 0.32, y + 0.32], color=NAVY, lw=3)
    ax.axvline(novel, color=RUST, ls='--', lw=2)
    ax.text(novel / 1.1, 1.6, 'Typical novel\n≈ 500K characters', color=RUST,
            fontsize=19, va='center', ha='right')
    # call out the spread the same pipeline has to handle
    pos = {f: i for i, f in enumerate(order)}
    lo, hi = logs.loc[logs.text_chars.idxmin()], logs.loc[logs.text_chars.idxmax()]
    # describe the sample only; it is not a census, so no population rates
    ax.text(2.0e3, len(order) - 0.7,
            f'{lo.text_chars / 1e3:.1f}K to {hi.text_chars / 1e6:.1f}M characters',
            fontsize=21, fontweight='bold', color=TEAL, va='top')
    ax.text(2.0e3, len(order) - 1.75,
            f'Sample of {len(logs)} tender-offer\nand merger filings',
            fontsize=18, color=NAVY, va='top', linespacing=1.4)
    ax.set_xscale('log')
    ax.set_xticks([1e3, 1e4, 1e5, 1e6, 1e7], ['1K', '10K', '100K', '1M', '10M'])
    kind = logs.groupby('form').action.first().map({'Merger': 'merger', 'Tender offer': 'tender offer'})
    ax.set_yticks(range(len(order)), [f'{f} · {kind[f]}' for f in order], fontsize=17)
    ax.set_xlabel('Characters of text per filing, incl. exhibits (log scale)')
    ax.grid(axis='x', color=GRID)
    ax.set_axisbelow(True)
    ax.annotate('| = median per form', xy=(0.99, 0.03), xycoords='axes fraction', ha='right', color=NAVY,
                fontsize=18)
    ax.set_xlim(1.5e3, 1.2e7)
    fig.tight_layout()
    fig.savefig(OUT / 'filing_length_by_form.png')
    plt.close(fig)


# 2. LLM extraction success by filing length (mergers)
def success_by_length():
    bins = [0, 1e5, 1e6, 2e6, 1e8]
    labels = ['Under 100K', '100K – 1M', '1M – 2M', 'Over 2M']
    log = merger_log.assign(ok=merger_log.status.eq('ok'),
                            bucket=pd.cut(merger_log.text_chars, bins, labels=labels))
    stats = log.groupby('bucket', observed=False).agg(rate=('ok', 'mean'), n=('ok', 'size'))
    fig, ax = plt.subplots(figsize=(11.2, 7.0))
    colors = [SAND, SAND, SAND, RUST]
    bars = ax.bar(labels, stats.rate * 100, color=colors, width=0.62)
    for bar, (rate, n) in zip(bars, stats.itertuples(index=False)):
        ax.text(bar.get_x() + bar.get_width() / 2, rate * 100 + 2, f'{rate:.0%}',
                ha='center', fontsize=28, fontweight='bold', color=NAVY)
        ax.text(bar.get_x() + bar.get_width() / 2, 4, f'n = {n}', ha='center', fontsize=18, color=NAVY)
    ax.set_ylim(0, 110)
    ax.set_yticks([0, 25, 50, 75, 100], ['0%', '25%', '50%', '75%', '100%'])
    ax.set_ylabel('Merger filings extracted successfully')
    ax.set_xlabel('Filing length (characters of text)')
    ax.grid(axis='y', color=GRID)
    ax.set_axisbelow(True)
    ax.tick_params(axis='x', colors=NAVY)
    fig.tight_layout()
    fig.savefig(OUT / 'success_by_length.png')
    plt.close(fig)


# 3. Share of records where the LLM found a value, per field
def field_fill():
    tender_fields = {
        'subject_company': 'Target company', 'bidder': 'Bidder', 'offer_price': 'Offer price',
        'expiration_date': 'Expiration date', 'settlement_date': 'Settlement date', 'cusip': 'CUSIP',
        'withdrawal_deadline': 'Withdrawal deadline', 'proration_terms': 'Proration terms',
        'minimum_tender_condition': 'Minimum tender condition'}
    merger_fields = {
        'target': 'Target', 'acquirer': 'Acquirer', 'consideration_type': 'Consideration type',
        'cash_consideration': 'Cash per share', 'stock_exchange_ratio': 'Stock exchange ratio',
        'effective_date': 'Effective date', 'shareholder_vote_date': 'Shareholder vote date',
        'election_deadline': 'Election deadline'}
    fig, axes = plt.subplots(1, 2, figsize=(11.2, 7.0))
    for ax, df, fields, name in [(axes[0], tenders, tender_fields, f'Tender offers (n={len(tenders)})'),
                                 (axes[1], mergers, merger_fields, f'Mergers (n={len(mergers)})')]:
        rates = pd.Series({label: filled(df[col]).mean() * 100 for col, label in fields.items()}).sort_values()
        colors = [TEAL if r >= 75 else SAND for r in rates]
        ax.barh(rates.index, rates.values, color=colors, height=0.66)
        for y, r in enumerate(rates.values):
            ax.text(r + 2, y, f'{r:.0f}%', va='center', fontsize=19, color=NAVY)
        ax.set_xlim(0, 125)
        ax.set_xticks([])
        ax.spines['bottom'].set_visible(False)
        ax.tick_params(axis='y', length=0, labelsize=19)
        ax.set_title(name, loc='left', fontsize=21, fontweight='bold', color=NAVY, pad=12)
    fig.text(0.01, 0.01, '% of extracted records with a value for the field.  '
             'Teal = core terms (≥75%); sand = terms that often do not apply.',
             fontsize=16, color=SLATE)
    fig.tight_layout(rect=(0, 0.04, 1, 1), w_pad=2.5)
    fig.savefig(OUT / 'field_fill_rates.png')
    plt.close(fig)


# 4. Relevance scores the LLM assigned to its supporting quotes (mergers)
def evidence_scores():
    scores = []
    for raw in mergers.passages.dropna():
        for quotes in json.loads(raw).values():
            scores += [q['relevance_score'] for q in quotes or [] if isinstance(q, dict) and 'relevance_score' in q]
    counts = pd.Series(scores).value_counts().reindex([1, 2, 3, 4, 5], fill_value=0)
    fig, ax = plt.subplots(figsize=(6.2, 5.6))
    colors = [SAND] * 4 + [TEAL]
    ax.bar([str(i) for i in counts.index], counts.values, color=colors, width=0.62)
    for x, c in enumerate(counts.values):
        ax.text(x, c + 40, f'{c:,}', ha='center', fontsize=16, color=NAVY)
    ax.set_xlabel('Relevance score (1 = weak, 5 = direct support)')
    ax.set_ylabel('Supporting quotes')
    ax.set_yticks([])
    ax.spines['left'].set_visible(False)
    ax.tick_params(axis='x', colors=NAVY)
    fig.tight_layout()
    fig.savefig(OUT / 'evidence_scores.png')
    plt.close(fig)
    return counts


if __name__ == '__main__':
    filing_length()
    success_by_length()
    field_fill()
    print(evidence_scores().to_dict())
    print('Saved figures to', OUT)
