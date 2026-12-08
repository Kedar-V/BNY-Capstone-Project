"""Figures for the monthly progress report (Sprints 3-5).

Run from the repository root:
    python capstone-presentation/scripts/make_report_figures.py <demo_screenshot.jpg>

The demo screenshot is the ops-view image used on the class presentation's demo slide.
"""
import sys
from pathlib import Path

import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
from matplotlib.patches import FancyBboxPatch
from PIL import Image, ImageDraw, ImageFont

HERE = Path(__file__).resolve().parents[1]  # capstone-presentation/
OUT = HERE / 'figures'
NAVY, TEAL, LTEAL, SLATE, SAND = '#04243C', '#2B9CAE', '#CFE6E9', '#475569', '#D8CDB8'
ROYAL, DNAVY = '#00539B', '#012169'
plt.rcParams['font.family'] = ['Helvetica Neue', 'Helvetica', 'DejaVu Sans']


def annotate_demo(src):
    """Number the parts of the ops view that the report caption explains."""
    im = Image.open(src).convert('RGB')
    s = im.width / 2000  # positions measured on a 2000-px-wide view of the image
    draw = ImageDraw.Draw(im)
    try:
        font = ImageFont.truetype('/System/Library/Fonts/HelveticaNeue.ttc', int(30 * s))
    except OSError:
        font = ImageFont.load_default()
    boxes = {  # number: (outline box, badge centre), in 2000-px coordinates
        1: ((1690, 172, 1955, 238), (1660, 160)),
        2: ((372, 255, 1952, 390), (360, 250)),
        3: ((372, 505, 1952, 1090), (360, 500)),
        4: ((1548, 1002, 1690, 1048), (1694, 998)),
    }
    for n, ((x0, y0, x1, y1), (cx, cy)) in boxes.items():
        draw.rounded_rectangle([x0 * s, y0 * s, x1 * s, y1 * s], radius=int(14 * s), outline=TEAL,
                               width=int(5 * s))
        r = 26 * s
        draw.ellipse([cx * s - r, cy * s - r, cx * s + r, cy * s + r], fill=TEAL)
        draw.text((cx * s, cy * s), str(n), fill='white', font=font, anchor='mm')
    out = OUT / 'report_demo_ops_annotated.png'
    im.save(out)
    return out


def task_board():
    """Completed, ongoing and upcoming tasks with owner initials, from our weekly action items."""
    cols = [
        ('Completed', NAVY, [
            ('SEC loaders for all five action types', 'AG · AL · PB'),
            ('Tender offer reference set (613 records)', 'PB'),
            ('Merger reference set (118) with quotes', 'AG'),
            ('Structure-first tender extraction', 'KV'),
            ('Merger extraction notebooks', 'AJ'),
            ('Demo app and demo for Lauren', 'PB · All'),
            ('Mandatory/voluntary + identifiers', 'AG'),
            ('Class mid-semester presentation', 'All'),
            ('Merger filings expanded to 600', 'AG'),
        ]),
        ('In progress', ROYAL, [
            ('Standardize tender offer extraction', 'KV'),
            ('Standardize merger extraction', 'AJ'),
            ('Retrain GLiNER (more samples)', 'KV · AJ'),
            ('Rule-based CUSIP and ISIN', 'KV · AJ'),
            ('Vendor reconciliation agent research', 'PB'),
            ('Amendment impact agent research', 'AG'),
            ('Client briefing agent research', 'AL'),
        ]),
        ('Up next', TEAL, [
            ('Hand-check 30 tender offer records', 'AG · PB'),
            ('Field-level scoring, cost and runtime', 'PB · KV'),
            ('Re-run filings with the CUSIP issue', 'PB'),
            ('LLM run on the 600 merger filings', 'AG'),
            ('Add the other three action types', 'AL · AG'),
            ('Structured event store (event tracking)', 'KV · AG'),
            ('Sketch the agents BNY picks', 'PB · AG · AL'),
        ]),
    ]
    fig, ax = plt.subplots(figsize=(12, 7.6), dpi=200)
    ax.set_xlim(0, 3)
    ax.set_ylim(0, 10.6)
    ax.axis('off')
    for i, (name, colour, cards) in enumerate(cols):
        x = i + 0.04
        w = 0.92
        ax.add_patch(FancyBboxPatch((x, 0.1), w, 10.4, boxstyle='round,pad=0,rounding_size=0.08',
                                    fc='#EEEEEE', ec='none'))
        ax.add_patch(FancyBboxPatch((x, 9.75), w, 0.75, boxstyle='round,pad=0,rounding_size=0.08',
                                    fc=colour, ec='none'))
        ax.text(x + 0.05, 10.12, f'{name}  ({len(cards)})', color='white', fontsize=13, fontweight='bold',
                va='center')
        for k, (task, who) in enumerate(cards):
            y = 8.85 - k * 1.03
            ax.add_patch(FancyBboxPatch((x + 0.04, y), w - 0.08, 0.85, boxstyle='round,pad=0,rounding_size=0.05',
                                        fc='white', ec=SAND, lw=0.8))
            ax.text(x + 0.08, y + 0.56, task, fontsize=9.3, color=NAVY, va='center')
            ax.text(x + 0.08, y + 0.22, who, fontsize=9, color=colour, fontweight='bold', va='center')
    out = OUT / 'report_task_board.png'
    fig.savefig(out, bbox_inches='tight', facecolor='white')
    plt.close(fig)
    return out


if __name__ == '__main__':
    OUT.mkdir(exist_ok=True)
    print(annotate_demo(sys.argv[1]))
    print(task_board())
