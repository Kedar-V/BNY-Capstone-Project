"""Rebuild the amendment impact agent slide (slide 4) of the 11_11 client update in place.

Shows the agent's pipeline, which steps are rules and where the LLM comes in, the four tiers, and the synthetic test.
Only slide 4's content and notes change; every other slide is left as it is.

    python capstone-presentation/scripts/build_amendment_pipeline_slide.py [deck_in] [deck_out]
"""
import sys
import tempfile
from pathlib import Path

import fitz  # PyMuPDF, renders the SVG icons
from lxml import etree
from pptx import Presentation
from pptx.dml.color import RGBColor
from pptx.enum.shapes import MSO_CONNECTOR, MSO_SHAPE
from pptx.enum.text import MSO_ANCHOR, PP_ALIGN
from pptx.oxml.ns import qn
from pptx.util import Inches, Pt

HERE = Path(__file__).resolve().parents[1]  # capstone-presentation/
DECK = HERE / 'Weekly Slide Decks' / '11_11 BNY Client Update.pptx'
SRC = Path(sys.argv[1]) if len(sys.argv) > 1 else DECK
OUT = Path(sys.argv[2]) if len(sys.argv) > 2 else DECK
ICONS = HERE / 'icons'  # Lucide icons (ISC license)
ICON_CACHE = Path(tempfile.mkdtemp(prefix='amend_icons_'))
FONT = 'Helvetica Neue'
SLIDE_INDEX = 3  # slide 4

NAVY, TEAL, LTEAL, SLATE, SAND, WHITE = '04243C', '2B9CAE', 'CFE6E9', '475569', 'D8CDB8', 'FFFFFF'
ROYAL, DNAVY = '00539B', '012169'  # Duke Royal Blue, Duke Navy


def strip_style(shape):
    style = shape._element.find(qn('p:style'))
    if style is not None:
        shape._element.remove(style)


def box(slide, x, y, w, h, fill=WHITE, line=SAND, width=1.0, shape=MSO_SHAPE.RECTANGLE, radius=None):
    s = slide.shapes.add_shape(shape, Inches(x), Inches(y), Inches(w), Inches(h))
    strip_style(s)
    if fill is None:
        s.fill.background()
    else:
        s.fill.solid()
        s.fill.fore_color.rgb = RGBColor.from_string(fill)
    if line is None:
        s.line.fill.background()
    else:
        s.line.width = Pt(width)
        s.line.color.rgb = RGBColor.from_string(line)
    if radius is not None:
        s.adjustments[0] = min(0.5, radius / min(w, h))
    return s


def text(slide, x, y, w, h, paras, size=16, color=NAVY, bold=False, align=PP_ALIGN.LEFT,
         anchor=MSO_ANCHOR.TOP, space_after=0, italic=False):
    tb = slide.shapes.add_textbox(Inches(x), Inches(y), Inches(w), Inches(h))
    tf = tb.text_frame
    tf.word_wrap = True
    tf.margin_left = tf.margin_right = tf.margin_top = tf.margin_bottom = 0
    tf.vertical_anchor = anchor
    for i, para in enumerate([paras] if isinstance(paras, str) else paras):
        p = tf.paragraphs[0] if i == 0 else tf.add_paragraph()
        p.alignment = align
        if space_after:
            p.space_after = Pt(space_after)
        for t, o in ([(para, {})] if isinstance(para, str) else para):
            r = p.add_run()
            r.text = t
            r.font.name = FONT
            r.font.size = Pt(o.get('size', size))
            r.font.bold = o.get('bold', bold)
            r.font.italic = o.get('italic', italic)
            r.font.color.rgb = RGBColor.from_string(o.get('color', color))
    return tb


def arrow(slide, x1, y1, x2, y2, c=SLATE, width=1.75):
    ln = slide.shapes.add_connector(MSO_CONNECTOR.STRAIGHT, Inches(x1), Inches(y1), Inches(x2), Inches(y2))
    strip_style(ln)
    ln.line.width = Pt(width)
    ln.line.color.rgb = RGBColor.from_string(c)
    end = etree.SubElement(ln.line._get_or_add_ln(), qn('a:tailEnd'))
    end.set('type', 'triangle')
    end.set('w', 'med')
    end.set('len', 'med')


def icon(slide, name, x, y, size, color=WHITE):
    png = ICON_CACHE / f'{name}_{color}.png'
    if not png.exists():
        svg = (ICONS / f'{name}.svg').read_text(encoding='utf-8')
        svg = svg.replace('currentColor', '#' + color).replace('width="24"', 'width="512"') \
                 .replace('height="24"', 'height="512"')
        fitz.open(stream=svg.encode(), filetype='svg')[0].get_pixmap(alpha=True).save(str(png))
    slide.shapes.add_picture(str(png), Inches(x), Inches(y), Inches(size), Inches(size))


def badge(slide, name, x, y, d, fill, icon_color=WHITE):
    box(slide, x, y, d, d, fill=fill, line=None, shape=MSO_SHAPE.OVAL)
    pad = d * 0.24
    icon(slide, name, x + pad, y + pad, d - 2 * pad, color=icon_color)


def set_notes(slide, script):
    """Speaker notes as bullets, one per line, 12 pt."""
    tf = slide.notes_slide.notes_text_frame
    tf.text = ''
    for i, line in enumerate(l.strip() for l in script.strip().splitlines() if l.strip()):
        p = tf.paragraphs[0] if i == 0 else tf.add_paragraph()
        pPr = p._p.get_or_add_pPr()
        pPr.set('marL', '228600')
        pPr.set('indent', '-228600')
        etree.SubElement(pPr, qn('a:buChar')).set('char', '\u2022')
        p.space_after = Pt(4)
        r = p.add_run()
        r.text = line
        r.font.size = Pt(12)
        r.font.bold = False


prs = Presentation(SRC)
s = prs.slides[SLIDE_INDEX]
assert 'Amendment' in s.shapes.title.text_frame.text, 'slide 4 is not the amendment slide'

# clear the old content; keep the title placeholder
for sh in list(s.shapes):
    if not sh.is_placeholder:
        sh._element.getparent().remove(sh._element)
title_run = s.shapes.title.text_frame.paragraphs[0].runs[0]
title_run.text = 'Amendment agent: rules first, the LLM only for reworded text'
for extra in s.shapes.title.text_frame.paragraphs[0].runs[1:]:
    extra._r.getparent().remove(extra._r)
title_run.font.size = Pt(36)

# ---------- 1. pipeline: six steps, each tagged rules or LLM ----------
steps = [
    ('layers', 'Group into events', 'Same SEC file number, deal parties or issuer'),
    ('file-diff', 'Spot the amendment', 'Any filing after an event\'s first is replayed against it'),
    ('git-compare', 'Compare fields', 'Dates, prices, ratios, status as parsed values'),
    ('bot', 'Judge reworded text', 'Old vs new wording only; must quote the new text'),
    ('shield-check', 'Check and match', 'Flag odd changes; find clients holding it'),
    ('file-text', 'Draft notice', 'Template from the record; operations approves'),
]
LLM_STEP = 3
cw, gap, cy, chh = 2.8, 0.28, 2.25, 2.2
for k, (ic, name, desc) in enumerate(steps):
    x = 0.9 + k * (cw + gap)
    llm = k == LLM_STEP
    box(s, x, cy, cw, chh, fill=DNAVY if llm else WHITE, line=None if llm else SAND,
        shape=MSO_SHAPE.ROUNDED_RECTANGLE, radius=0.18)
    badge(s, ic, x + 0.25, cy + 0.25, 0.7, fill=TEAL if llm else NAVY)
    text(s, x + 1.1, cy + 0.25, 0.6, 0.7, str(k + 1), size=28, bold=True, color=LTEAL if llm else SAND,
         anchor=MSO_ANCHOR.MIDDLE)
    text(s, x + 0.25, cy + 1.1, cw - 0.45, 0.4, name, size=17, bold=True, color=WHITE if llm else NAVY)
    text(s, x + 0.25, cy + 1.52, cw - 0.45, 0.95, desc, size=14, color=LTEAL if llm else SLATE)
    if k < len(steps) - 1:
        arrow(s, x + cw + 0.03, cy + chh / 2, x + cw + gap - 0.03, cy + chh / 2)

# lane underneath: which steps are rules, which is the LLM
ly, lh = cy + chh + 0.2, 0.5
rules_spans = [(0, 2), (4, 5)]
for a, b in rules_spans:
    x0 = 0.9 + a * (cw + gap)
    x1 = 0.9 + b * (cw + gap) + cw
    box(s, x0, ly, x1 - x0, lh, fill=LTEAL, line=None, shape=MSO_SHAPE.ROUNDED_RECTANGLE, radius=0.25)
    text(s, x0, ly, x1 - x0, lh, 'Deterministic rules', size=15, bold=True, color=NAVY,
         align=PP_ALIGN.CENTER, anchor=MSO_ANCHOR.MIDDLE)
x0 = 0.9 + LLM_STEP * (cw + gap)
box(s, x0, ly, cw, lh, fill=TEAL, line=None, shape=MSO_SHAPE.ROUNDED_RECTANGLE, radius=0.25)
text(s, x0, ly, cw, lh, 'LLM', size=15, bold=True, color=WHITE, align=PP_ALIGN.CENTER, anchor=MSO_ANCHOR.MIDDLE)
text(s, x0 - 0.6, ly + lh + 0.1, cw + 1.2, 0.4, 'Only text under 80% word overlap', size=13, italic=True,
     color=SLATE, align=PP_ALIGN.CENTER)

# ---------- 2. tiers ----------
ty = 6.45
text(s, 0.9, ty, 11.0, 0.45, 'Each change gets a tier; the filing takes the most urgent', size=18, bold=True, color=NAVY)
tiers = [
    ('Action needed', 'Deadline, price, ratio or consideration changed; offer ended', TEAL),
    ('Needs review', 'Wording changed and no one has judged it yet', ROYAL),
    ('Informational', 'Event completed; settlement or closing date set', DNAVY),
    ('Log only', 'Restated or reworded terms; nothing new for holders', NAVY),
]
tw, tg, th = 2.6, 0.2, 2.1
for i, (name, when, colour) in enumerate(tiers):
    x = 0.9 + i * (tw + tg)
    box(s, x, ty + 0.65, tw, th, fill=colour, line=None)
    text(s, x + 0.22, ty + 0.85, tw - 0.44, 0.45, name, size=18, bold=True, color=WHITE)
    text(s, x + 0.22, ty + 1.4, tw - 0.44, 1.8, when, size=14, color=WHITE)
text(s, 0.9, ty + 0.65 + th + 0.2, 11.0, 0.45,
     [[('Held for a reviewer: ', {'bold': True, 'color': TEAL}),
       ('deadline moved earlier or already passed, price change under 10 business days, missing quote',
        {'color': SLATE})]], size=14)

# ---------- 3. synthetic test ----------
px, pw, ph = 12.4, 6.7, 3.4
box(s, px, ty, pw, ph, fill=WHITE, line=TEAL, width=2.0, shape=MSO_SHAPE.ROUNDED_RECTANGLE, radius=0.35)
text(s, px + 0.45, ty + 0.3, pw - 0.9, 0.45, 'Tested on synthetic amendments', size=18, bold=True, color=NAVY)
text(s, px + 0.45, ty + 0.85, pw - 0.9, 1.0,
     [[('525', {'size': 54, 'bold': True, 'color': TEAL}), (' / 525', {'size': 30, 'bold': True, 'color': NAVY})]])
text(s, px + 0.45, ty + 1.85, pw - 0.9, 0.4, 'planted cases at the expected tier', size=15, color=SLATE)
text(s, px + 0.45, ty + 2.4, pw - 0.9, 1.2,
     ['13 case types across mergers, tenders and rights offerings',
      '4 types must not notify; the LLM got all 45 text changes'], size=14, color=NAVY, space_after=4)
text(s, px, ty + ph + 0.12, pw, 0.5,
     'We wrote both cases and rules: a logic check, not real-world accuracy',
     size=12, italic=True, color=SLATE)

set_notes(s, """
This slide shows how the amendment agent works, step by step.
First, it groups filings into events. Tender offers share an SEC file number, mergers share a deal file number or the same acquirer and target, and rights offerings come from the same issuer.
That's how it knows a filing is an amendment: any filing after an event's first one is an amendment.
It replays each amendment against what we already know, in date order. A blank in a later filing never erases an earlier value.
Next, it compares fields. Dates, prices, ratios and status are compared as parsed values, so "$25.00" and "$25.00 per share, net in cash" count as the same price.
Steps one to three are all deterministic rules, with no LLM.
The LLM comes in at step four only, for descriptive text like offer conditions or holder options, because every filing words these differently.
If the old and new wording share less than 80% of their words, the LLM sees just those two wordings, never the whole filing. It decides whether holders are affected and has to quote the new text.
If the LLM is unsure, or its quote isn't in the text, a person decides.
Step five is rules again. The agent flags anything unusual, like a deadline moving earlier or a price change too close to expiry, and finds the simulated clients who hold the security.
Step six drafts a notice from a template, and operations approves it before anything goes out.
Each change gets one of four tiers: action needed, needs review, informational or log only. The filing takes its most urgent tier.
We don't have a labelled set of real amendments yet, so we planted changes with known answers into real events.
That gave 525 cases across 13 types, and all 525 landed at the expected tier. That includes four types that must not trigger a notice.
The LLM got all 45 planted text changes right.
We wrote both the cases and the rules, so this checks the logic, not accuracy on real amendments.
Next, here's the agent running in the operations view.""")

prs.save(OUT)
print('Saved', OUT)
