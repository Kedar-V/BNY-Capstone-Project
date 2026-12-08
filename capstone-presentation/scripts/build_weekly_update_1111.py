"""Build the Nov 11 BNY weekly update deck (title, merger TBD, tender TBD, amendment agent, demo, research TBD).

Run from the repository root:
    python capstone-presentation/scripts/build_weekly_update_1111.py
"""
import shutil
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
SRC = HERE / 'Weekly Slide Decks' / '11_4 BNY Client Update.pptx'
OUT = HERE / 'Weekly Slide Decks' / '11_11 BNY Client Update.pptx'
ICONS = HERE / 'icons'  # Lucide icons (ISC license)
ICON_CACHE = Path(tempfile.mkdtemp(prefix='amend_icons_'))
FONT = 'Helvetica Neue'

NAVY, TEAL, LTEAL, SLATE, SAND, WHITE, BG = '04243C', '2B9CAE', 'CFE6E9', '475569', 'D8CDB8', 'FFFFFF', 'EEEEEE'
ROYAL, DNAVY = '00539B', '012169'  # Duke Royal Blue, Duke Navy

prs = Presentation(SRC)
LAYOUT = next(l for l in prs.slide_layouts if l.name == 'BNY_CONTENT')
for sh in list(LAYOUT.shapes):  # no "BNY" footer text
    if not sh.is_placeholder and sh.has_text_frame and sh.text_frame.text.strip() == 'BNY':
        sh._element.getparent().remove(sh._element)


# ---------- helpers (same look as build_weekly_update_1029.py) ----------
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


def text(slide, x, y, w, h, paras, size=18, color=NAVY, bold=False, align=PP_ALIGN.LEFT,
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


def arrow(slide, x1, y1, x2, y2, c=TEAL, width=2.25):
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


def set_notes(slide, script):
    tf = slide.notes_slide.notes_text_frame
    tf.text = ''
    for i, para in enumerate(script.strip().split('\n\n')):
        p = tf.paragraphs[0] if i == 0 else tf.add_paragraph()
        if i:
            p.space_before = Pt(8)
        r = p.add_run()
        r.text = para.strip()
        r.font.size = Pt(12)
        r.font.bold = False



# ---------- title slide: keep slide 1 of the 11_4 deck, change the subtitle ----------
title_slide = prs.slides[0]
for sh in title_slide.shapes:
    if sh.has_text_frame and sh.text_frame.text.startswith('Weekly update'):
        runs = sh.text_frame.paragraphs[0].runs
        runs[0].text = 'Weekly update: Merger and Tender Offer Extraction, Amendment Impact Agent and Event Tracking Research'
        for r in runs[1:]:
            r.text = ''
        for p in sh.text_frame.paragraphs[1:]:
            for r in p.runs:
                r.text = ''
title_slide.notes_slide.notes_text_frame.text = ''


def new_slide(title):
    sl = prs.slides.add_slide(LAYOUT)
    for ph in list(sl.placeholders):
        if ph.placeholder_format.idx == 0:
            ph.text_frame.text = title
            r = ph.text_frame.paragraphs[0].runs[0]
            r.font.name, r.font.size, r.font.bold = FONT, Pt(36), True
        else:
            ph._element.getparent().remove(ph._element)
    return sl


def tbd_slide(title, hint, colour, notes='TBD'):
    """Placeholder slide for a teammate to fill in; no content is claimed."""
    sl = new_slide(title)
    box(sl, 0.9, 2.3, 18.2, 7.4, fill=WHITE, line=colour, width=2.0, shape=MSO_SHAPE.ROUNDED_RECTANGLE, radius=0.35)
    text(sl, 0.9, 4.6, 18.2, 1.4, 'TBD', size=72, bold=True, color=colour, align=PP_ALIGN.CENTER,
         anchor=MSO_ANCHOR.MIDDLE)
    text(sl, 2.5, 6.2, 15.0, 1.2, hint, size=20, color=SLATE, align=PP_ALIGN.CENTER)
    set_notes(sl, notes)
    return sl


tbd_slide('Merger extraction: improving accuracy', 'To be filled in', TEAL)
tbd_slide('Tender offer extraction: improving accuracy', 'To be filled in by a teammate', ROYAL)

# ---------- amendment agent (unchanged from build_amendment_slide.py apart from the footnote) ----------

s = new_slide('Amendment impact agent: notify clients only when a change matters')

# 1. the flow, left to right; step 3 is the decision the rest of the slide explains
steps = [('file-diff', 'Amendment\nfiled'), ('git-compare', 'Compare with\nprior version'),
         ('list-checks', 'Does it\nmatter?'), ('users-round', 'Find affected\nclients'),
         ('file-text', 'Draft\nnotice'), ('user-check', 'Operations\napproves'),
         ('calendar-days', 'Update\ndeadlines')]
fills = [TEAL, TEAL, None, ROYAL, ROYAL, DNAVY, DNAVY]
w, g, y0, h = 2.42, 0.21, 2.25, 1.15
for k, ((ic, label), fill) in enumerate(zip(steps, fills)):
    x = 0.9 + k * (w + g)
    if fill is None:  # the decision step: outlined and highlighted
        box(s, x, y0, w, h, fill=LTEAL, line=TEAL, width=2.5, shape=MSO_SHAPE.ROUNDED_RECTANGLE, radius=0.2)
        icon(s, ic, x + 0.2, y0 + 0.3, 0.55, color=NAVY)
        text(s, x + 0.9, y0, w - 1.0, h, label.split('\n'), size=16, bold=True, anchor=MSO_ANCHOR.MIDDLE)
    else:
        box(s, x, y0, w, h, fill=fill, line=None, shape=MSO_SHAPE.ROUNDED_RECTANGLE, radius=0.2)
        icon(s, ic, x + 0.2, y0 + 0.3, 0.55)
        text(s, x + 0.9, y0, w - 1.0, h, label.split('\n'), size=15, bold=True, color=WHITE,
             anchor=MSO_ANCHOR.MIDDLE)
    if k < len(steps) - 1:
        arrow(s, x + w + 0.02, y0 + h / 2, x + w + g - 0.02, y0 + h / 2, c=SLATE, width=1.75)

# connector from the decision step down to the tiers
dx = 0.9 + 2 * (w + g) + w / 2
ln = s.shapes.add_connector(MSO_CONNECTOR.STRAIGHT, Inches(dx), Inches(y0 + h), Inches(dx), Inches(3.62))
strip_style(ln)
ln.line.width = Pt(2.25)
ln.line.color.rgb = RGBColor.from_string(TEAL)
text(s, 0.9, 3.72, 18.2, 0.55, [[('How it decides: ', {'bold': True, 'color': TEAL}),
                                 ('simple rules for clear changes; the LLM reads only reworded sections and quotes its '
                                  'reason; unclear cases go to a person', {'color': SLATE})]], size=17)

# 2. the three tiers
tiers = [
    ('Action needed', 'Notify holders and update deadlines', TEAL,
     ['Deadline extended or moved', 'Offer price or consideration changed', 'Conditions or holder options changed',
      'Offer terminated or withdrawn']),
    ('Informational', 'Short FYI, no action needed', ROYAL,
     ['Final results with proration (only part of the shares accepted)', 'Payment or settlement date set']),
    ('Log only', 'Saved to the event history, no notice', DNAVY,
     ['Final results, offer closed with no proration', 'Progress update (shares tendered so far)',
      'Exhibit-only filing or correction', 'Same change already notified from another filing']),
]
cw, cg, cy, ch = 5.85, 0.325, 4.45, 4.55
for i, (name, outcome, colour, examples) in enumerate(tiers):
    x = 0.9 + i * (cw + cg)
    box(s, x, cy, cw, ch, fill=WHITE, line=None)
    box(s, x, cy, cw, 1.15, fill=colour, line=None)
    text(s, x + 0.35, cy + 0.12, cw - 0.7, 0.55, name, size=22, bold=True, color=WHITE)
    text(s, x + 0.35, cy + 0.65, cw - 0.7, 0.45, outcome, size=15, color=LTEAL if colour != TEAL else WHITE)
    for j, ex in enumerate(examples):
        ey = cy + 1.4 + j * 0.76
        dot = box(s, x + 0.38, ey + 0.2, 0.16, 0.16, fill=colour, line=None, shape=MSO_SHAPE.OVAL)
        text(s, x + 0.72, ey, cw - 1.05, 0.72, ex, size=15, color=NAVY, anchor=MSO_ANCHOR.MIDDLE)
# evidence from our data, under the log-only tier
text(s, 0.9 + 2 * (cw + cg), cy + ch + 0.12, cw, 0.5,
     [[('In our sample, ', {'color': SLATE}), ('about 6 in 10', {'bold': True}),
       (' tender offer amendments only reported completion or final results', {'color': SLATE})]], size=13)

# 3. checks before anything is sent
text(s, 0.9, 9.75, 3.6, 0.55, 'Before notifying:', size=16, bold=True, color=TEAL, anchor=MSO_ANCHOR.MIDDLE)
checks = ['Already notified?', 'Client holds this CUSIP or class?', 'Deadline already passed?',
          'Price change leaves 10+ business days?']
cx = 2.95
for c in checks:
    cwid = 0.55 + 0.104 * len(c)
    chip = box(s, cx, 9.75, cwid, 0.55, fill=WHITE, line=SAND, shape=MSO_SHAPE.ROUNDED_RECTANGLE, radius=0.3)
    text(s, cx, 9.75, cwid, 0.55, c, size=14, align=PP_ALIGN.CENTER, anchor=MSO_ANCHOR.MIDDLE)
    cx += cwid + 0.2
text(s, 0.9, 10.45, 18.2, 0.45,
     'Tiers would follow BNY\'s notification policy. Client positions are simulated.', size=13, italic=True, color=SLATE)

set_notes(s, """
This agent handles amendments: when a company changes a corporate action after announcing it.

The flow is across the top. A new amendment comes in, and the agent compares it with the previous version. Then it asks one question: does this change matter to holders? If it does, the agent finds the affected clients, drafts a notice, and operations approves it before it goes out.

There are three outcomes. If the deadline, price, conditions or options change, or the offer is cancelled, holders need to act, so we notify them. If it's final results with proration or a payment date, we send a short FYI. Everything else, like progress updates or exhibit-only filings, is just saved to the event history.

Most changes are sorted with simple rules, like "the deadline changed". When an amendment only rewrites some wording, the LLM reads just that changed section, not the whole filing, and has to quote the sentence behind its answer. If it isn't sure, a person decides.

This matters because most amendments don't need a notice. In our sample, about 6 in 10 only reported that the offer was finished.

Before sending anything, the agent checks that we haven't already notified this change, that the client holds the security, and that the deadline hasn't passed.

We'd like your input on which changes always need a client notice at BNY, so the agent matches your policy.""")




# ---------- demo ----------
d = new_slide('Demo: the amendment impact agent in the operations view')
shots = [('demo_amendment_queue.png', 'Amendment queue',
          'Later filings checked against the version before; each change gets a tier'),
         ('demo_amendment_detail.png', 'One amendment, opened',
          'What changed, the filing quote behind it, affected clients and a draft notice')]
for k, (fn, cap, sub) in enumerate(shots):
    x = 0.9 + k * 9.35
    pic = d.shapes.add_picture(str(HERE / 'figures' / fn), Inches(x), Inches(2.3), Inches(8.85), Inches(5.53))
    pic.line.width = Pt(1)
    pic.line.color.rgb = RGBColor.from_string(SAND)
    text(d, x, 8.08, 8.85, 0.35, cap, size=16, bold=True)
    text(d, x, 8.5, 8.85, 0.35, sub, size=13, color=SLATE)
text(d, 0.9, 9.75, 18.2, 0.3, 'Client positions are simulated. Amendments come from our LLM extraction runs on '
     'public SEC filings. Nothing is sent until operations approves it.', size=11, italic=True, color=SLATE)
set_notes(d, """
Here is the agent in the operations view. On the left is the amendment queue. We ran it across the events that have more than one filing, and it compared 358 later filings with the version before them.

Each change gets a tier. 135 were action needed, and 66 were held back for an operations reviewer because a check flagged them. Nothing goes out on its own: every draft notice waits for an operations decision.

On the right is one amendment opened up. It shows what changed, with the old and new wording side by side, and the sentence from the filing that supports it. Below that are the clients who hold the security, using simulated positions, and a draft notice that operations can edit, approve or dismiss.

Next, an update on the research we are doing on tracking events over time.""")

# ---------- research ----------
tbd_slide('Research: temporal event tracking and knowledge graphs', 'To be filled in by a teammate', DNAVY)

# keep only the slides we built (drop the other 11_4 slides)
keep = [prs.slides._sldIdLst[0]] + list(prs.slides._sldIdLst)[10:]
for el in list(prs.slides._sldIdLst):
    if el not in keep:
        prs.slides._sldIdLst.remove(el)
        prs.part.drop_rel(el.rId)
prs.save(OUT)
print('Saved', OUT)
