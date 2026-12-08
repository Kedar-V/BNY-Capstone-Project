"""Fill the merger TBD slide (slide 2) of the Nov 11 BNY deck with the merger extraction results.

Edits the deck in place and leaves every other slide untouched. Make the chart first:
    .venv/bin/python capstone-presentation/scripts/make_merger_results_figure.py
    <python with python-pptx> capstone-presentation/scripts/build_merger_results_slide.py
Numbers come from mergers_extraction/outputs (103 held-out filings, model medium_val_onepass).
"""
from pathlib import Path

from pptx import Presentation
from pptx.dml.color import RGBColor
from pptx.enum.shapes import MSO_SHAPE
from pptx.enum.text import MSO_ANCHOR, PP_ALIGN
from pptx.oxml.ns import qn
from pptx.util import Inches, Pt

HERE = Path(__file__).resolve().parents[1]  # capstone-presentation/
DECK = HERE / 'Weekly Slide Decks' / '11_11 BNY Client Update.pptx'
CHART = HERE / 'figures' / 'merger_results_by_field.png'
FONT = 'Helvetica Neue'
NAVY, TEAL, LTEAL, SLATE, SAND, WHITE = '04243C', '2B9CAE', 'CFE6E9', '475569', 'D8CDB8', 'FFFFFF'
ROYAL, DNAVY = '00539B', '012169'


def box(slide, x, y, w, h, fill=WHITE, line=SAND, shape=MSO_SHAPE.ROUNDED_RECTANGLE, radius=0.18):
    s = slide.shapes.add_shape(shape, Inches(x), Inches(y), Inches(w), Inches(h))
    style = s._element.find(qn('p:style'))
    if style is not None:
        s._element.remove(style)
    s.fill.solid()
    s.fill.fore_color.rgb = RGBColor.from_string(fill)
    if line:
        s.line.width = Pt(1)
        s.line.color.rgb = RGBColor.from_string(line)
    else:
        s.line.fill.background()
    if shape == MSO_SHAPE.ROUNDED_RECTANGLE:
        s.adjustments[0] = min(0.5, radius / min(w, h))
    return s


def text(slide, x, y, w, h, paras, size=14, color=NAVY, bold=False, align=PP_ALIGN.LEFT, anchor=MSO_ANCHOR.TOP,
         space_after=0):
    tf = slide.shapes.add_textbox(Inches(x), Inches(y), Inches(w), Inches(h)).text_frame
    tf.word_wrap = True
    tf.margin_left = tf.margin_right = tf.margin_top = tf.margin_bottom = 0
    tf.vertical_anchor = anchor
    for i, para in enumerate([paras] if isinstance(paras, str) else paras):
        p = tf.paragraphs[0] if i == 0 else tf.add_paragraph()
        p.alignment = align
        p.space_after = Pt(space_after)
        for t, o in ([(para, {})] if isinstance(para, str) else para):
            r = p.add_run()
            r.text = t
            r.font.name = FONT
            r.font.size = Pt(o.get('size', size))
            r.font.bold = o.get('bold', bold)
            r.font.color.rgb = RGBColor.from_string(o.get('color', color))


prs = Presentation(DECK)
slide = prs.slides[1]
assert slide.shapes.title.text_frame.text.startswith('Merger extraction'), 'slide 2 is not the merger slide'
for sh in list(slide.shapes):
    if sh != slide.shapes.title:
        sh._element.getparent().remove(sh._element)
title = slide.shapes.title.text_frame.paragraphs[0]
for r in title.runs[1:]:
    r._r.getparent().remove(r._r)
title.runs[0].text = 'Merger extraction: fine-tuning plus the best method for each field'

# --- left: three stepped tiles, then the per-field chart ---
text(slide, 0.9, 2.0, 10.9, 0.35, 'F1 score: agreement with the ground truth on the 10 core fields, held-out filings',
     size=13, color=SLATE)
tiles = [('0.19', 'GLiNER, no training', '1,202 wrong answers', TEAL),
         ('0.58', 'Fine-tuned GLiNER', '567 wrong answers', ROYAL),
         ('0.62', 'Best method per field', '473 wrong answers', DNAVY)]
for i, (num, label, sub, colour) in enumerate(tiles):
    x = 0.9 + i * 3.73
    box(slide, x, 2.4, 3.45, 1.1, fill=colour, line=None, radius=0.12)
    text(slide, x + 0.25, 2.4, 1.3, 1.1, [[('F1', {'size': 12})], [(num, {'size': 28, 'bold': True})]],
         color=WHITE, anchor=MSO_ANCHOR.MIDDLE)
    text(slide, x + 1.45, 2.4, 1.9, 1.1, [[(label, {'bold': True})], [(sub, {'size': 11.5})]],
         size=13, color=WHITE, anchor=MSO_ANCHOR.MIDDLE, space_after=3)
slide.shapes.add_picture(str(CHART), Inches(0.9), Inches(3.68), width=Inches(10.9))

# --- right: what we tried ---
box(slide, 12.2, 2.05, 6.9, 3.95)
text(slide, 12.55, 2.2, 6.3, 0.4, 'What we tried, and where each method won', size=16, bold=True)
methods = [('Fine-tuned GLiNER', 'security, expected closing, acquirer'),
           ('Party-definition rule', 'merger subsidiary, target'),
           ('Cash filter on GLiNER’s amounts', 'cash per share'),
           ('Date rules', 'vote date, effective date, election deadline'),
           ('Qwen3 4B, a local LLM', 'exchange ratio, deal status, summaries'),
           ('Temporal NER', 'tested on dates: a close second, not used')]
for i, (name, won) in enumerate(methods):
    y = 2.72 + i * 0.54
    box(slide, 12.55, y + 0.09, 0.14, 0.14, fill=[TEAL, ROYAL, ROYAL, ROYAL, DNAVY, SLATE][i], line=None,
        shape=MSO_SHAPE.OVAL)
    text(slide, 12.85, y, 6.0, 0.6, [[(name, {'bold': True})], [(won, {'size': 12, 'color': SLATE})]], size=13.5)

# --- right: weaker fields, each with what we do next ---
box(slide, 12.2, 6.2, 6.9, 4.1, fill=LTEAL, line=None, radius=0.1)
text(slide, 12.55, 6.38, 6.3, 0.4, 'Weaker fields and what we do next', size=16, bold=True)
weak = [('Effective date, election deadline', 'Too few in our sample to measure',
         'Collect filings that contain them, then research a date method'),
        ('Acquirer 0.49, target 0.55', 'Which company counts as acquirer varies',
         'Fix the role rules with one definition, applied the same way in every deal'),
        ('Exchange ratio 0.37', 'Formula ratios have no single number',
         'Detect formulas and quote them; keep GLiNER for fixed ratios'),
        ('Conditions, options, qualifications', 'Under 0.10 with the local LLM',
         'Stricter prompt: confirm the term exists, then require a quote')]
for i, (field, why, nxt) in enumerate(weak):
    y = 6.95 + i * 0.83
    text(slide, 12.55, y, 6.3, 0.8, [[(field, {'bold': True}), ('   ' + why, {'color': SLATE, 'size': 11.5})],
                                     [('→ ' + nxt, {'color': ROYAL})]], size=12.5, space_after=2)

text(slide, 0.9, 10.45, 18.2, 0.35,
     '103 held-out filings the models never trained on; the method per field was chosen on 52 separate validation '
     'filings. Ground truth is LLM-labelled and not yet human-verified.', size=11, color=SLATE)

slide.notes_slide.notes_text_frame.text = (
    "This week I took over merger extraction. The goal is the same as for tender offers: get close to LLM-level "
    "accuracy with smaller, cheaper models.\n\n"
    "We tested on 103 merger filings the models never saw in training. GLiNER with no training agreed with our "
    "ground truth on only about one value in five. After fine-tuning it on our labelled merger filings, that went "
    "up to 0.58. Then, for each field, we picked whichever method worked best on a separate set of validation "
    "filings. That brought it to 0.62, with far fewer wrong answers.\n\n"
    "Different fields suit different methods, and three of them are simple rules. The party-definition rule reads "
    "how the merger agreement defines each party, such as Parent, Merger Sub and the Company, and works best for the "
    "merger subsidiary and the target. The cash filter takes the dollar amounts GLiNER finds and keeps only a "
    "per-share merger price, dropping totals, fees and trading prices. And the date rules read the meeting and "
    "completion sentences and check each date against the filing date. Dates matter most, so the date rules leave "
    "a field blank rather than guess.\n\n"
    "The chart shows every field and the method it uses. The weaker fields are the exchange ratio, the acquirer and "
    "target names, the election deadline, and the summaries of closing conditions, holder options and "
    "qualifications, where the local LLM rarely matches.\n\n"
    "The effective date and the election deadline score zero for a simple reason: our sample has almost no filings "
    "that contain them. An effective date only appears once a deal closes, in a completion 8-K, and only 3 of our 113 "
    "8-Ks are completions. Election deadlines only exist in the few deals where holders choose cash or stock. So we "
    "need to collect those filings on purpose, and then research the right method for these dates.\n\n"
    "For acquirer and target, the question is which company counts as the acquirer, so we'll fix the role rules "
    "around one definition and apply it the same way in every deal. For the exchange ratio, we'll detect formula "
    "ratios and quote them, and keep GLiNER for fixed ratios. And for the summaries, a stricter prompt that first "
    "confirms the term exists and then requires a quote.\n\n"
    "Next, the same kind of work on tender offers.")
for p in slide.notes_slide.notes_text_frame.paragraphs:
    for r in p.runs:
        r.font.size = Pt(12)
        r.font.bold = False

prs.save(DECK)
print('saved', DECK)
