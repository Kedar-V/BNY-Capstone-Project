"""Fill the event tracking research section of the 11_11 client update: three slides from slide 6 on.

Slide 6 (the empty research slide) becomes "how filings link", and two slides are added after it:
edge cases, and the approach with the columns extraction needs to capture.

    python capstone-presentation/scripts/build_event_tracking_slides.py [deck_in] [deck_out]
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
ICON_CACHE = Path(tempfile.mkdtemp(prefix='track_icons_'))
FONT = 'Helvetica Neue'

NAVY, TEAL, LTEAL, SLATE, SAND, WHITE, BG = '04243C', '2B9CAE', 'CFE6E9', '475569', 'D8CDB8', 'FFFFFF', 'EEEEEE'
ROYAL, DNAVY = '00539B', '012169'  # Duke Royal Blue, Duke Navy


# ---------- helpers (same look as build_amendment_pipeline_slide.py) ----------
def strip_style(shape):
    style = shape._element.find(qn('p:style'))
    if style is not None:
        shape._element.remove(style)


def box(slide, x, y, w, h, fill=WHITE, line=SAND, width=1.0, shape=MSO_SHAPE.RECTANGLE, radius=None, adj=None):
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
    if adj is not None:
        s.adjustments[0] = adj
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


def line(slide, x1, y1, x2, y2, c=SLATE, width=1.5, head=False, dash=False):
    ln = slide.shapes.add_connector(MSO_CONNECTOR.STRAIGHT, Inches(x1), Inches(y1), Inches(x2), Inches(y2))
    strip_style(ln)
    ln.line.width = Pt(width)
    ln.line.color.rgb = RGBColor.from_string(c)
    el = ln.line._get_or_add_ln()
    if dash:
        etree.SubElement(el, qn('a:prstDash')).set('val', 'dash')
    if head:
        end = etree.SubElement(el, qn('a:tailEnd'))
        end.set('type', 'triangle')
        end.set('w', 'med')
        end.set('len', 'med')
    return ln


def icon(slide, name, x, y, size, color=WHITE):
    png = ICON_CACHE / f'{name}_{color}.png'
    if not png.exists():
        svg = (ICONS / f'{name}.svg').read_text(encoding='utf-8')
        svg = svg.replace('currentColor', '#' + color).replace('width="24"', 'width="512"') \
                 .replace('height="24"', 'height="512"')
        fitz.open(stream=svg.encode(), filetype='svg')[0].get_pixmap(alpha=True).save(str(png))
    slide.shapes.add_picture(str(png), Inches(x), Inches(y), Inches(size), Inches(size))


def badge(slide, name, x, y, d, fill):
    box(slide, x, y, d, d, fill=fill, line=None, shape=MSO_SHAPE.OVAL)
    pad = d * 0.24
    icon(slide, name, x + pad, y + pad, d - 2 * pad)


def dot(slide, cx, cy, d, fill):
    box(slide, cx - d / 2, cy - d / 2, d, d, fill=fill, line=None, shape=MSO_SHAPE.OVAL)


def chip(slide, x, y, w, h, label, fill=WHITE, line_c=SAND, color=NAVY, size=14, bold=False):
    box(slide, x, y, w, h, fill=fill, line=line_c, shape=MSO_SHAPE.ROUNDED_RECTANGLE, radius=h / 2)
    text(slide, x, y, w, h, label, size=size, color=color, bold=bold, align=PP_ALIGN.CENTER, anchor=MSO_ANCHOR.MIDDLE)


def set_title(slide, title):
    tf = slide.shapes.title.text_frame
    tf.text = ''
    r = tf.paragraphs[0].add_run()
    r.text = title
    r.font.name, r.font.size, r.font.bold = FONT, Pt(36), True


def set_notes(slide, script):
    """Speaker notes as bullets, one per line, 12 pt."""
    tf = slide.notes_slide.notes_text_frame
    tf.text = ''
    for i, ln in enumerate(l.strip() for l in script.strip().splitlines() if l.strip()):
        p = tf.paragraphs[0] if i == 0 else tf.add_paragraph()
        pPr = p._p.get_or_add_pPr()
        pPr.set('marL', '228600')
        pPr.set('indent', '-228600')
        etree.SubElement(pPr, qn('a:buChar')).set('char', '•')
        p.space_after = Pt(4)
        r = p.add_run()
        r.text = ln
        r.font.size = Pt(12)
        r.font.bold = False


def clear(slide):
    for sh in list(slide.shapes):
        if sh.is_placeholder and sh.placeholder_format.idx == 0:
            continue
        sh._element.getparent().remove(sh._element)


prs = Presentation(SRC)
first = prs.slides[5]
assert first.shapes.title.text_frame.text.startswith(('Research: temporal', 'Event tracking', 'Research: tracking')), 'slide 6 is not the research slide'
# a rerun replaces the slides this script added earlier
while len(prs.slides) > 6:
    sid = prs.slides._sldIdLst[-1]
    prs.part.drop_rel(sid.rId)
    prs.slides._sldIdLst.remove(sid)
LAYOUT = first.slide_layout


def new_slide():
    s = prs.slides.add_slide(LAYOUT)
    for ph in list(s.placeholders):
        if ph.placeholder_format.idx != 0:
            ph._element.getparent().remove(ph._element)
    return s


# =====================================================================
# Slide 6: how filings link
# =====================================================================
s = first
clear(s)
set_title(s, 'Research: tracking one event across many filings')

# the problem, visually: scattered filings -> questions nobody can answer -> one event with versions
py, ph = 2.05, 1.75
box(s, 0.9, py, 18.2, ph, fill=WHITE, line=None, shape=MSO_SHAPE.ROUNDED_RECTANGLE, radius=0.2)
# A: nine separate filings
text(s, 1.25, py + 0.15, 5.5, 0.4, 'The problem', size=16, bold=True, color=TEAL)
jitter = [0.0, 0.12, 0.03, 0.14, 0.0, 0.1, 0.02, 0.13, 0.05]
for k, j in enumerate(jitter):
    icon(s, 'file-text', 1.25 + k * 0.56, py + 0.58 + j, 0.42, color=SLATE)
text(s, 1.25, py + 1.27, 5.6, 0.4, 'Filings arrive one by one, with no shared event ID', size=14, color=NAVY)
line(s, 6.75, py + ph / 2, 7.35, py + ph / 2, c=SLATE, width=1.75, head=True)
# B: what operations cannot tell
text(s, 7.6, py + 0.15, 5.6, 0.4, 'Without linking, we can’t tell', size=16, bold=True, color=NAVY)
qs = [('history', 'Which terms are current?'), ('git-compare', 'What changed since the last filing?'),
      ('bell-ring', 'Have clients already been notified?')]
for k, (ic, q) in enumerate(qs):
    yy = py + 0.6 + k * 0.37
    icon(s, ic, 7.6, yy + 0.02, 0.3, color=ROYAL)
    text(s, 8.05, yy, 5.0, 0.34, q, size=14, color=NAVY, anchor=MSO_ANCHOR.MIDDLE)
line(s, 12.85, py + ph / 2, 13.45, py + ph / 2, c=SLATE, width=1.75, head=True)
# C: what we need
text(s, 13.7, py + 0.15, 5.2, 0.4, 'What we need', size=16, bold=True, color=NAVY)
for k in range(3):  # a small stack of versions
    o = (2 - k) * 0.12
    box(s, 13.7 + o, py + 0.62 + o, 1.25, 0.8, fill=[LTEAL, TEAL, NAVY][k], line=None,
        shape=MSO_SHAPE.ROUNDED_RECTANGLE, radius=0.1)
text(s, 13.7, py + 0.62, 1.25, 0.8, 'V1→V9', size=14, bold=True, color=WHITE, align=PP_ALIGN.CENTER,
     anchor=MSO_ANCHOR.MIDDLE)
text(s, 15.25, py + 0.55, 3.65, 1.05, 'One event per action, every filing a version in order', size=14,
     color=NAVY, anchor=MSO_ANCHOR.MIDDLE)

# three IDs on every filing: square tiles
ids = [('Accession number', 'one filing', [('0001193125-26-009651', {'color': TEAL, 'bold': True})]),
       ('CIK', 'one company', [('1029142', {'color': TEAL, 'bold': True})]),
       ('SEC file number', 'one program', [('005-80035', {'color': TEAL, 'bold': True}),
        ('    005- and 333- are deal-specific and link filings; 001- and 000- cover a whole company',
         {'color': SLATE, 'size': 14})])]
widths = [4.6, 3.3, 9.7]
x = 0.9
for (name, means, ex), w in zip(ids, widths):
    box(s, x, 4.0, w, 0.95, fill=LTEAL, line=None)
    text(s, x + 0.3, 4.07, w - 0.6, 0.4, [[(name, {'bold': True}), ('  (' + means + ')', {'color': SLATE})]], size=15)
    text(s, x + 0.3, 4.48, w - 0.4, 0.4, [ex], size=15)
    x += w + 0.3

# left panel: Dynavax, one 005- number across two filers
lx, ly, lw, lh = 0.9, 5.2, 11.0, 5.5
box(s, lx, ly, lw, lh, fill=WHITE, line=SAND)
text(s, lx + 0.4, ly + 0.25, lw - 0.8, 0.45, 'Tender offers: one 005- number joins the offer, the response and every amendment',
     size=17, bold=True)
text(s, lx + 0.4, ly + 0.7, lw - 0.8, 0.4, 'Sanofi / Dynavax: 9 filings by two companies, all under 005-80035', size=14, color=SLATE)
dates = ['Jan 12', 'Jan 28', 'Jan 30', 'Feb 2', 'Feb 10']
x0, step = 3.5, 1.45
L1, L2 = ly + 1.8, ly + 3.0
lanes = [('Sanofi', 'bidder', TEAL, L1, 'TO-T', [0, 1, 2, 4]),
         ('Dynavax', 'target', ROYAL, L2, '14D9', [0, 1, 2, 3, 4])]
for who, role, colour, yy, form, idx in lanes:
    text(s, lx + 0.4, yy - 0.4, 1.9, 0.8, [[(who, {'bold': True})], [(role, {'color': SLATE, 'size': 13})]], size=15,
         anchor=MSO_ANCHOR.MIDDLE)
    line(s, x0 - 0.3, yy, x0 + 4 * step + 0.3, yy, c=SAND, width=1.25)
    for k in idx:
        cx = x0 + k * step
        dot(s, cx, yy, 0.34, colour)
        lab = form if k == 0 else form + '/A'
        ty = yy - 0.58 if colour == TEAL else yy + 0.23
        text(s, cx - 0.65, ty, 1.3, 0.35, lab, size=12, color=colour, bold=True, align=PP_ALIGN.CENTER)
# date axis
for k, d in enumerate(dates):
    text(s, x0 + k * step - 0.6, L2 + 0.7, 1.2, 0.35, d, size=13, color=SLATE, align=PP_ALIGN.CENTER)
# both lanes feed one event node
ew_, eh_ = 1.85, 1.3
ex_, ey_ = 9.75, (L1 + L2) / 2 - eh_ / 2
for yy in (L1, L2):
    line(s, x0 + 4 * step + 0.3, yy, ex_, ey_ + eh_ / 2, c=TEAL, width=1.75)
box(s, ex_, ey_, ew_, eh_, fill=NAVY, line=None, shape=MSO_SHAPE.ROUNDED_RECTANGLE, radius=0.2)
text(s, ex_, ey_ + 0.12, ew_, 0.5, '1 event', size=18, bold=True, color=WHITE, align=PP_ALIGN.CENTER)
text(s, ex_, ey_ + 0.62, ew_, 0.5, '9 versions', size=14, color=LTEAL, align=PP_ALIGN.CENTER)
text(s, lx + 0.4, ly + lh - 0.65, lw - 0.8, 0.45,
     [[('Simple case: ', {'bold': True, 'color': TEAL}),
       ('Jefferies Credit Partners BDC’s offer and its amendment share 005-94255', {'color': SLATE})]], size=14)

# right panel: mergers, when numbers differ
rx, rw = 12.2, 6.9
text(s, rx, ly + 0.25, rw, 0.45, 'Mergers: when numbers differ, other clues link', size=17, bold=True)
links = [('Black Hills / NorthWestern Energy', ('S-4', '333-293105'), ('DEFM14A', '000-56598'),
          'Same merger agreement (Aug 18, 2025) and same acquirer and target'),
         ('Spring Valley / Eagle Nuclear', ('425', '001-41529'), ('S-4/A', '333-290631'),
          'The 425 cites the S-4/A’s number; SEC metadata lists both CIKs')]
cy = ly + 0.85
for name, a, b, clue in links:
    box(s, rx, cy, rw, 2.2, fill=WHITE, line=TEAL, width=1.5, shape=MSO_SHAPE.ROUNDED_RECTANGLE, radius=0.3)
    text(s, rx + 0.35, cy + 0.17, rw - 0.7, 0.4, name, size=15, bold=True)
    for j, (form, num) in enumerate((a, b)):
        yy = cy + 0.65 + j * 0.85
        chip(s, rx + 0.35, yy, 2.75, 0.5, '', line_c=SAND)
        text(s, rx + 0.35, yy, 2.75, 0.5, [[(form + '  ', {'bold': True}), (num, {'color': SLATE})]], size=14,
             align=PP_ALIGN.CENTER, anchor=MSO_ANCHOR.MIDDLE)
    line(s, rx + 1.72, cy + 1.15, rx + 1.72, cy + 1.5, c=TEAL, width=2.25)
    text(s, rx + 3.4, cy + 0.6, rw - 3.7, 1.4, clue, size=14, color=NAVY, anchor=MSO_ANCHOR.MIDDLE)
    cy += 2.45

set_notes(s, """
This section is our research on tracking one corporate action over time, across all the filings it produces.
One corporate action produces many filings. We group them into one event, and each new filing becomes a new version of it.
The problem is that filings arrive one by one, with no shared event ID. Dynavax's offer, for example, produced nine separate filings.
Without linking them, we can't tell which terms are current, what changed since the last filing, or whether clients have already been notified.
What we need is one event per corporate action, with every filing as a version in order. The amendment agent builds on this, because it compares each filing with the version before.
Every filing carries three IDs. The accession number is one filing. The CIK is one company. The SEC file number is one program.
File numbers starting 005- or 333- are specific to one deal, so they can link filings. 001- and 000- numbers cover a whole company, so they can't link a deal on their own.
For tender offers this is easy. Sanofi's offer for Dynavax and Dynavax's own response were written by different companies, but all nine filings, including every amendment, share 005-80035.
The simplest case is Jefferies Credit Partners BDC: one offer and one amendment under the same number.
Mergers are harder because the filings often carry different numbers.
For Black Hills and NorthWestern, the S-4 and the proxy have different numbers, but both cite the same merger agreement dated August 18, 2025, and name the same acquirer and target.
For Spring Valley and Eagle Nuclear, the 425 cites the S-4/A's 333- number, and the SEC metadata on the 425 lists both companies' CIKs.
So tender offers link by the 005- number, and mergers link by a cited or shared 333- number, with the agreement date and parties as the next best clue.
Next, the edge cases where these simple rules go wrong.""")

# =====================================================================
# Slide 7: edge cases
# =====================================================================
s = new_slide()
set_title(s, 'Research: edge cases in linking filings')
cols = [('ban', 'Would wrongly merge', 0.9), ('scan-search', 'Would miss a link', 10.2)]
for ic, head, x in cols:
    badge(s, ic, x, 2.1, 0.65, NAVY)
    text(s, x + 0.85, 2.1, 7.5, 0.65, head, size=20, bold=True, anchor=MSO_ANCHOR.MIDDLE)

CW, CH1, CY1, CY2 = 8.9, 3.6, 3.05, 6.9
SNIP = MSO_SHAPE.SNIP_1_RECTANGLE


def card(x, y, h, name, rule):
    box(s, x, y, CW, h, fill=WHITE, line=None, shape=SNIP, adj=0.12)
    text(s, x + 0.4, y + 0.3, CW - 1.0, 0.45, name, size=17, bold=True)
    text(s, x + 0.4, y + h - 0.7, CW - 0.8, 0.45, [[('Rule: ', {'bold': True, 'color': TEAL}), (rule, {'color': NAVY})]],
         size=14)


# Zoomcar: two offers under one number
x, y = 0.9, CY1
card(x, y, CH1, 'Zoomcar: two offers under one number, 005-92998', 'a new initial filing starts a new event')
forms = ['TO-I', 'TO-I/A', 'TO-I/A', 'TO-I', 'TO-I/A', 'TO-I/A', 'TO-I/A']
fdates = ['Jan 23', 'Jan 27', 'Feb 2', 'Feb 27', 'Mar 3', 'Mar 12', 'Mar 18']
gx, gstep, gy = x + 0.9, 1.08, y + 1.55
for k, (f, d) in enumerate(zip(forms, fdates)):
    cx = gx + k * gstep + (0.5 if k >= 3 else 0)
    c = TEAL if k < 3 else ROYAL
    dot(s, cx, gy, 0.3 if f.endswith('/A') else 0.42, c)
    text(s, cx - 0.55, gy - 0.62, 1.1, 0.35, f, size=12, bold=True, color=c, align=PP_ALIGN.CENTER)
    text(s, cx - 0.55, gy + 0.3, 1.1, 0.35, d, size=12, color=SLATE, align=PP_ALIGN.CENTER)
split = gx + 2 * gstep + 0.79
line(s, split, gy - 0.7, split, gy + 0.7, c=NAVY, width=2, dash=True)
text(s, gx - 0.3, gy + 0.7, 3.0, 0.35, 'Offer 1', size=13, bold=True, color=TEAL)
text(s, split + 0.3, gy + 0.7, 3.0, 0.35, 'Offer 2', size=13, bold=True, color=ROYAL)

# Fidelity: look-alike names
x, y = 0.9, CY2
card(x, y, CH1, 'Fidelity: look-alike names, different companies', 'the CIK is the identity; a name alone never links')
rows = [('Fidelity Private Credit Co LLC', '1899996'), ('Fidelity Private Credit Fund', '1920453'),
        ('Fidelity Private Credit Co LLC', '2112554')]
for k, (nm, cik) in enumerate(rows):
    yy = y + 0.95 + k * 0.62
    text(s, x + 0.4, yy, 5.2, 0.5, nm, size=14, color=NAVY, anchor=MSO_ANCHOR.MIDDLE)
    chip(s, x + 5.7, yy + 0.04, 2.6, 0.42, 'CIK ' + cik, fill=LTEAL, line_c=None, size=13, bold=True)

# Destiny: one offer, three filers
x, y = 10.2, CY1
card(x, y, CH1, 'Destiny Alternative Fund: one offer, three filers', 'link fund and feeder entities, then compare offer terms')
filers = [('TO-I', '005-95577'), ('TO-I/A', '005-93827'), ('TO-I/A', '005-93828')]
ox, oy = x + 6.4, y + 1.55
for k, (f, num) in enumerate(filers):
    yy = y + 0.9 + k * 0.62
    chip(s, x + 0.4, yy, 3.6, 0.48, '', line_c=SAND)
    text(s, x + 0.4, yy, 3.6, 0.48, [[(f + '  ', {'bold': True}), (num, {'color': SLATE})]], size=13,
         align=PP_ALIGN.CENTER, anchor=MSO_ANCHOR.MIDDLE)
    line(s, x + 4.05, yy + 0.24, ox - 0.05, oy, c=SAND, width=1.5, dash=True)
box(s, ox, oy - 0.45, 2.1, 0.9, fill=NAVY, line=None, shape=MSO_SHAPE.ROUNDED_RECTANGLE, radius=0.2)
text(s, ox, oy - 0.45, 2.1, 0.9, 'Same offer?', size=15, bold=True, color=WHITE, align=PP_ALIGN.CENTER,
     anchor=MSO_ANCHOR.MIDDLE)
text(s, x + 4.2, y + 2.3, 4.3, 0.4, 'No shared number or CIK', size=13, italic=True, color=SLATE, align=PP_ALIGN.CENTER)

# orphans and no clues
x, y = 10.2, CY2
card(x, y, CH1, 'Missing original, or no clue at all', 'fetch the missing filing from EDGAR; otherwise a person decides')
orphans = [('Fidelity TO-I/A', 'the original offer is outside our data'),
           ('Inflection Point 425', 'cites 333-283427, not in our data'),
           ('Open World 8-K, Key Mining 425', 'no agreement date or citation')]
for k, (nm, why) in enumerate(orphans):
    yy = y + 0.9 + k * 0.5
    dot(s, x + 0.5, yy + 0.22, 0.14, TEAL)
    text(s, x + 0.75, yy, CW - 1.1, 0.45, [[(nm + ': ', {'bold': True}), (why, {'color': SLATE})]], size=14,
         anchor=MSO_ANCHOR.MIDDLE)
text(s, x + 0.75, y + 2.4, CW - 1.1, 0.4, 'In our earlier merger sample, 19 of 71 filings had no clue like this',
     size=13, italic=True, color=SLATE)

set_notes(s, """
These are the cases where simple rules link the wrong filings, or miss a link.
Zoomcar ran two separate offers under the same file number, 005-92998. If we link on the number alone, they become one event. So the rule is that a new initial filing, a new SC TO-I, starts a new event.
Fidelity has look-alike names. Two filers are both called Fidelity Private Credit Co LLC, but they have different CIKs. So the CIK is the identity, and a name alone never links filings.
The same goes for shared dates. Cartica and Ventyx both cite an agreement dated January 7, 2026, but the parties differ, so they stay separate.
On the other side, Destiny Alternative Fund ran one offer through a master fund and its feeder funds. The three filings have different file numbers and different CIKs, so nothing simple links them. We need to know which funds are related, then compare the offer terms.
Some amendments arrive without their original. Fidelity's amendment from January 7 points to an offer outside our data, so we would fetch it from EDGAR.
Inflection Point's 425 cites a 333- number we don't have.
And some filings, like the Open World and VerifyMe 8-K, or the Key Mining and Titan 425, have no agreement date and no citation at all. In our earlier merger sample, 19 of 71 filings looked like that.
Next is how we plan to handle all of this.""")

# =====================================================================
# Slide 8: approach and results
# =====================================================================
s = new_slide()
set_title(s, 'Research: our linking approach and results')
tiers = [('1  Rules in code', 'Shared deal-specific number, citation, agreement plus parties, and vetoes', TEAL),
         ('2  Candidate search', 'Shortlist likely matches for the leftovers', ROYAL),
         ('3  Agent with EDGAR tools', 'Fetches missing filings and compares terms; answers with quotes or says “unsure”', DNAVY),
         ('4  Human approval', 'A person approves the link', NAVY)]
tw, tg, ty, th = 4.7, -0.13, 2.15, 1.85
for i, (name, desc, colour) in enumerate(tiers):
    x = 0.9 + i * (tw + tg)
    shp = MSO_SHAPE.PENTAGON if i == 0 else MSO_SHAPE.CHEVRON
    box(s, x, ty, tw, th, fill=colour, line=None, shape=shp, adj=0.25)
    inset = 0.35 if i == 0 else 0.75
    text(s, x + inset, ty + 0.22, tw - inset - 0.6, 0.45, name, size=17, bold=True, color=WHITE)
    text(s, x + inset, ty + 0.7, tw - inset - 0.6, 1.05, desc, size=14, color=WHITE)

# each link stores its evidence: one example record
by = 4.6
lx, lw, lh = 0.9, 9.3, 5.4
box(s, lx, by, lw, lh, fill=WHITE, line=TEAL, width=1.5, shape=MSO_SHAPE.ROUNDED_RECTANGLE, radius=0.3)
text(s, lx + 0.45, by + 0.35, lw - 0.9, 0.45, 'Each link stores its signals, quotes and confidence', size=17, bold=True)
text(s, lx + 0.45, by + 0.8, lw - 0.9, 0.4, 'Example: Black Hills / NorthWestern Energy', size=14, color=SLATE)
chip(s, lx + 0.45, by + 1.4, 3.6, 0.55, '', line_c=SAND)
text(s, lx + 0.45, by + 1.4, 3.6, 0.55, [[('S-4  ', {'bold': True}), ('333-293105', {'color': SLATE})]], size=14,
     align=PP_ALIGN.CENTER, anchor=MSO_ANCHOR.MIDDLE)
line(s, lx + 4.1, by + 1.675, lx + 5.0, by + 1.675, c=TEAL, width=2.25)
chip(s, lx + 5.05, by + 1.4, 3.8, 0.55, '', line_c=SAND)
text(s, lx + 5.05, by + 1.4, 3.8, 0.55, [[('DEFM14A  ', {'bold': True}), ('000-56598', {'color': SLATE})]], size=14,
     align=PP_ALIGN.CENTER, anchor=MSO_ANCHOR.MIDDLE)
fields = [('Signals', 'Same agreement date; same acquirer and target'),
          ('Quote', '“Merger Agreement, dated as of August 18, 2025”'),
          ('Confidence', 'High')]
for k, (lab, val) in enumerate(fields):
    yy = by + 2.35 + k * 0.85
    box(s, lx + 0.45, yy, lw - 0.9, 0.7, fill=LTEAL if k % 2 == 0 else WHITE, line=None)
    text(s, lx + 0.7, yy, 1.9, 0.7, lab, size=14, bold=True, color=TEAL, anchor=MSO_ANCHOR.MIDDLE)
    text(s, lx + 2.6, yy, lw - 3.3, 0.7, val, size=15, color=NAVY, anchor=MSO_ANCHOR.MIDDLE,
         italic=(lab == 'Quote'), bold=(lab == 'Confidence'))

# results on the demo data
bx, bw = 10.7, 8.4
box(s, bx, by, bw, lh, fill=WHITE, line=None, shape=MSO_SHAPE.ROUNDED_RECTANGLE, radius=0.15)
text(s, bx + 0.45, by + 0.35, bw - 0.9, 0.45, 'Results on our demo data', size=17, bold=True)
stats = [('578', 'filings'), ('326', 'events'), ('139', 'with more than one filing')]
for k, (num, lab) in enumerate(stats):
    sx = bx + 0.45 + k * 2.6
    text(s, sx, by + 0.95, 2.5, 0.8, num, size=44, bold=True, color=TEAL if k < 2 else NAVY)
    text(s, sx, by + 1.8, 2.5, 0.4, lab, size=14, color=SLATE)
text(s, bx + 0.45, by + 2.6, bw - 0.9, 0.4, 'Where the links came from', size=15, bold=True)
signals = [('Same file number', 250), ('Agreement plus parties', 2), ('Citation', 1)]
for k, (lab, n) in enumerate(signals):
    yy = by + 3.15 + k * 0.7
    text(s, bx + 0.45, yy, 3.0, 0.5, lab, size=14, color=NAVY, anchor=MSO_ANCHOR.MIDDLE)
    barw = max(0.06, 3.4 * n / 250)
    box(s, bx + 3.6, yy + 0.1, barw, 0.3, fill=TEAL if k == 0 else SLATE, line=None)
    text(s, bx + 3.6 + barw + 0.12, yy, 0.8, 0.5, str(n), size=14, bold=True, color=NAVY, anchor=MSO_ANCHOR.MIDDLE)

set_notes(s, """
Here's how we plan to link filings, in four tiers.
First, rules in code: a shared deal-specific file number, a citation of another filing's number, or the same agreement plus the same parties. The rules also include vetoes, like a new initial filing starting a new event, or different CIKs keeping look-alike names apart.
Second, for the leftovers, a candidate search shortlists likely matches.
Third, an agent with EDGAR tools fetches missing filings and compares the terms. It answers with quotes, or says it's unsure.
Fourth, a person approves.
Each link stores its signals, quotes and confidence. For Black Hills and NorthWestern, the signals are the same agreement date and the same parties, the quote is the merger agreement line, and the confidence is high.
On our demo data, we grouped 578 filings into 326 events, and 139 of those events have more than one filing.
Almost every link came from the same file number: 250 of them. Agreement plus parties gave 2, and a citation gave 1.
Next, what we need to add to extraction to make this work in production.""")

# =====================================================================
# Slide 9: columns to add, and next steps
# =====================================================================
s = new_slide()
set_title(s, 'Research: columns we need to add, and next steps')
text(s, 0.9, 2.1, 18.2, 0.45, 'In production, documents aren’t stored, so linking signals must be captured during extraction',
     size=16, color=SLATE)
cols = [('filer_ciks, filer_names, file_numbers', 'SEC search metadata (available, currently dropped)', 'Dynavax, Spring Valley'),
        ('subject_cik, bidder_cik', 'EDGAR header', 'Fidelity look-alikes'),
        ('is_amendment, amendment_number, amends_filing_date', 'metadata, rule, model', 'version order, orphan amendments'),
        ('offer_commencement_date', 'model', 'Zoomcar'),
        ('referenced_file_numbers', 'rule', 'Spring Valley, Inflection Point'),
        ('agreement_name, agreement_date', 'model', 'Black Hills / NorthWestern'),
        ('related_entities', 'model', 'Destiny'),
        ('securities (class, CUSIP, ISIN)', 'model / rule', 'CUSIP-to-class pairing')]
cx_ = [0.9, 7.9, 13.6]
cw_ = [7.0, 5.7, 5.5]
hy, rh = 2.8, 0.56
box(s, 0.9, hy, 18.2, rh, fill=NAVY, line=None)
for x, w, h in zip(cx_, cw_, ('New column', 'Source', 'Solves')):
    text(s, x + 0.25, hy, w - 0.3, rh, h, size=15, bold=True, color=WHITE, anchor=MSO_ANCHOR.MIDDLE)
for k, row in enumerate(cols):
    yy = hy + rh * (k + 1)
    box(s, 0.9, yy, 18.2, rh, fill=WHITE if k % 2 == 0 else LTEAL, line=None)
    for j, (x, w, val) in enumerate(zip(cx_, cw_, row)):
        text(s, x + 0.25, yy, w - 0.3, rh, val, size=14, bold=(j == 0), color=NAVY if j != 1 else SLATE,
             anchor=MSO_ANCHOR.MIDDLE)

ny = hy + rh * 9 + 0.45
text(s, 0.9, ny, 4.0, 0.45, 'Next steps', size=17, bold=True)
steps = ['Add the new columns', 'Build a labelled set from EDGAR file\u2011number families',
         'Add the agent for the Destiny and orphan cases', 'Add a human review queue']
sw, sg = 4.4, 0.2
for k, st in enumerate(steps):
    x = 0.9 + k * (sw + sg)
    y = ny + 0.55
    box(s, x, y, sw, 1.05, fill=WHITE, line=SAND, shape=MSO_SHAPE.ROUNDED_RECTANGLE, radius=0.15)
    box(s, x + 0.25, y + 0.25, 0.55, 0.55, fill=[TEAL, ROYAL, DNAVY, NAVY][k], line=None, shape=MSO_SHAPE.OVAL)
    text(s, x + 0.25, y + 0.25, 0.55, 0.55, str(k + 1), size=16, bold=True, color=WHITE, align=PP_ALIGN.CENTER,
         anchor=MSO_ANCHOR.MIDDLE)
    text(s, x + 1.0, y, sw - 1.2, 1.05, st, size=14, color=NAVY, anchor=MSO_ANCHOR.MIDDLE)

set_notes(s, """
In production, we don't store the documents, so the linking signals have to be captured during extraction, as new columns.
The filer CIKs, names and file numbers are already in the SEC search metadata, but we currently drop them. Keeping them solves cases like Dynavax and Spring Valley.
The subject and bidder CIK come from the EDGAR header, and they keep the Fidelity look-alikes apart.
Whether a filing is an amendment, its amendment number, and the date of the filing it amends come from metadata, a rule and the model. They give us the version order and help with orphan amendments.
The offer commencement date, from the model, separates Zoomcar's two offers.
Referenced file numbers, found by a rule, link Spring Valley and Inflection Point.
The agreement name and date, from the model, link Black Hills and NorthWestern.
Related entities, from the model, connect Destiny's master and feeder funds.
And the securities, with class, CUSIP and ISIN, let us pair a CUSIP with the right share class.
Next steps: add these columns, build a labelled set from EDGAR file-number families, add the agent for the Destiny and orphan cases, and add a human review queue.""")

prs.save(OUT)
print('Saved', OUT, len(prs.slides), 'slides')
