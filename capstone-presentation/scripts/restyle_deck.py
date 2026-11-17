"""Restyle an existing BNY deck in place, keeping its content and edits.

- Every font becomes Helvetica (slides, layouts, master, theme); sizes, weights and colors are
  kept. Icon fonts (Material Icons) are left alone so icons do not turn into words.
- Removes the small section label above each content-slide title and the "BNY" footer text.
- Softens the card style: rectangles become rounded with no outline and a soft shadow; header
  strips on top of cards get rounded top corners; cards inside other cards keep their outline.
- Swaps the two chart images for the current figures/ versions (drawn in Helvetica).

    python capstone-presentation/scripts/restyle_deck.py IN.pptx OUT.pptx
"""
import sys
from pathlib import Path

from lxml import etree
from pptx import Presentation
from pptx.oxml.ns import qn

FONT = 'Helvetica'
KEEP_FONTS = {'Material Icons'}
FIG = Path(__file__).resolve().parents[1] / 'figures'
EMU = 914400
RADIUS = 0.16      # inches, for cards and banners
FRAME_RADIUS = 0.03  # inches, for frames hugging a picture
SHADOW = ('<a:effectLst xmlns:a="http://schemas.openxmlformats.org/drawingml/2006/main">'
          '<a:outerShdw blurRad="203200" dist="50800" dir="5400000" algn="t" rotWithShape="0">'
          '<a:srgbClr val="0F172A"><a:alpha val="13000"/></a:srgbClr></a:outerShdw></a:effectLst>')
# slide title keyword -> chart image to swap in
CHARTS = {'longer than a novel': 'filing_length_by_form.png', 'core deal terms': 'field_fill_rates.png'}


def set_fonts(root):
    for tag in ('a:latin', 'a:ea', 'a:cs', 'a:sym'):
        for el in root.iter(qn(tag)):
            face = el.get('typeface', '')
            if face and not face.startswith('+') and face not in KEEP_FONTS:
                el.set('typeface', FONT)


def theme_fonts(prs):
    for part in prs.part.package.iter_parts():
        if '/theme/' in str(part.partname):
            root = etree.fromstring(part.blob)
            for font in root.iter(qn('a:majorFont'), qn('a:minorFont')):
                latin = font.find(qn('a:latin'))
                if latin is not None:
                    latin.set('typeface', FONT)
            part._blob = etree.tostring(root, xml_declaration=True, encoding='UTF-8', standalone=True)


def remove_bny_footer(prs):
    for master in prs.slide_masters:
        for container in [master, *master.slide_layouts]:
            for sh in list(container.shapes):
                if sh.has_text_frame and sh.text_frame.text.strip() == 'BNY' and sh.top > 9 * EMU:
                    sh._element.getparent().remove(sh._element)


def remove_section_label(slide):
    for ph in list(slide.placeholders):
        if ph.placeholder_format.idx == 1 and ph.top < 1.0 * EMU:
            ph._element.getparent().remove(ph._element)


def bbox(el):
    off = el.find('.//' + qn('a:off'))
    ext = el.find('.//' + qn('a:ext'))
    return (int(off.get('x')) / EMU, int(off.get('y')) / EMU, int(ext.get('cx')) / EMU, int(ext.get('cy')) / EMU)


def candidate_rects(slide):
    """Filled, non-text-box rectangles big enough to be cards, banners or header strips."""
    out = []
    for sp in slide._element.iter(qn('p:sp')):
        if sp.find('.//' + qn('p:ph')) is not None:
            continue
        nv = sp.find(qn('p:nvSpPr')).find(qn('p:cNvSpPr'))
        if nv is not None and nv.get('txBox') == '1':
            continue
        sppr = sp.find(qn('p:spPr'))
        geom = sppr.find(qn('a:prstGeom'))
        if geom is None or geom.get('prst') != 'rect' or sppr.find(qn('a:solidFill')) is None:
            continue
        x, y, w, h = bbox(sppr)
        if w >= 1.0 and h >= 0.6:
            out.append((sp, (x, y, w, h)))
    return out


def picture_boxes(slide):
    return [bbox(p.find(qn('p:spPr'))) for p in slide._element.iter(qn('p:pic'))]


def near(a, b, tol):
    return all(abs(i - j) <= tol for i, j in zip(a, b))


def set_geom(sp, prst, radius, w, h, top_only=False):
    geom = sp.find(qn('p:spPr')).find(qn('a:prstGeom'))
    geom.set('prst', prst)
    av = geom.find(qn('a:avLst'))
    if av is None:
        av = etree.SubElement(geom, qn('a:avLst'))
    for gd in list(av):
        av.remove(gd)
    adj = str(int(min(50000, radius / min(w, h) * 100000)))
    for name, val in ((('adj1', adj), ('adj2', '0')) if top_only else (('adj', adj),)):
        gd = etree.SubElement(av, qn('a:gd'))
        gd.set('name', name)
        gd.set('fmla', f'val {val}')


def no_outline(sp):
    sppr = sp.find(qn('p:spPr'))
    ln = sppr.find(qn('a:ln'))
    if ln is None:
        ln = etree.SubElement(sppr, qn('a:ln'))
    for child in list(ln):
        ln.remove(child)
    etree.SubElement(ln, qn('a:noFill'))


def add_shadow(sp):
    sppr = sp.find(qn('p:spPr'))
    if sppr.find(qn('a:effectLst')) is not None:
        return
    anchor = sppr.find(qn('a:ln'))
    if anchor is None:
        anchor = sppr.find(qn('a:solidFill'))
    anchor.addnext(etree.fromstring(SHADOW))


def teal_outline(sp, width_pt=1.5):
    sppr = sp.find(qn('p:spPr'))
    ln = sppr.find(qn('a:ln'))
    if ln is None:
        ln = etree.SubElement(sppr, qn('a:ln'))
    for child in list(ln):
        ln.remove(child)
    ln.set('w', str(int(width_pt * 12700)))
    fill = etree.SubElement(ln, qn('a:solidFill'))
    etree.SubElement(fill, qn('a:schemeClr')).set('val', 'accent1')


# Each slide gets one card treatment so neighbouring slides do not look alike.
#   soft:    small rounded corners, no outline, soft shadow
#   flat:    larger rounding, no outline, no shadow
#   snip:    one cut corner, thin outline kept, no shadow
#   outline: strongly rounded, teal outline, no shadow
#   tile:    square corners, no outline, shadow
SLIDE_STYLES = [('cover today', 'flat'), ('every holder', 'snip'), ('longer than a novel', 'soft'),
                ('into four', 'flat'), ('pipeline turns', 'snip'), ('fails differently', 'outline'),
                ('search hits', 'tile'), ('exact quote', 'soft'), ('LLM-level', 'flat'),
                ('core deal terms', 'outline'), ('Demo', 'soft'), ('limitations', 'snip'),
                ('Next:', 'soft')]


def slide_style(slide):
    title = next((ph.text_frame.text for ph in slide.placeholders if ph.placeholder_format.idx == 0), '')
    return next((style for key, style in SLIDE_STYLES if key in title), 'soft')


def style_card(sp, style, w, h, has_band):
    if style == 'snip' and has_band:
        style = 'flat'  # a cut corner would clash with a coloured header strip
    if style == 'soft':
        set_geom(sp, 'roundRect', RADIUS, w, h)
        no_outline(sp)
        add_shadow(sp)
    elif style == 'flat':
        set_geom(sp, 'roundRect', RADIUS * 1.8, w, h)
        no_outline(sp)
    elif style == 'snip':
        set_geom(sp, 'snip1Rect', 0.4, w, h)
    elif style == 'outline':
        set_geom(sp, 'roundRect', 0.45, w, h)
        teal_outline(sp)
    elif style == 'tile':
        no_outline(sp)
        add_shadow(sp)


def band_radius(style):
    return {'flat': RADIUS * 1.8, 'outline': 0.45, 'tile': 0}.get(style, RADIUS)


def restyle_shapes(slide):
    style = slide_style(slide)
    rects = candidate_rects(slide)
    pics = picture_boxes(slide)
    boxes = [b for _, b in rects]
    for sp, (x, y, w, h) in rects:
        others = [b for b in boxes if b != (x, y, w, h)]
        # a strip sharing a card's top edge and width, but shorter: round only its top corners
        band = any(abs(x - ox) < 0.03 and abs(y - oy) < 0.03 and abs(w - ow) < 0.03 and oh > h + 0.1
                   for ox, oy, ow, oh in others)
        has_band = any(abs(x - ox) < 0.03 and abs(y - oy) < 0.03 and abs(w - ow) < 0.03 and oh < h - 0.1
                       for ox, oy, ow, oh in others)
        nested = any(ox - 0.01 <= x and oy - 0.01 <= y and x + w <= ox + ow + 0.01 and y + h <= oy + oh + 0.01
                     and ow * oh > w * h for ox, oy, ow, oh in others)
        frame = any(near((x, y, w, h), p, 0.12) for p in pics)
        if band:
            if band_radius(style):
                set_geom(sp, 'round2SameRect', band_radius(style), w, h, top_only=True)
            no_outline(sp)
        elif frame:
            set_geom(sp, 'roundRect', FRAME_RADIUS, w, h)
            add_shadow(sp)
        elif nested:
            if style != 'tile':
                set_geom(sp, 'roundRect', RADIUS * 0.75, w, h)  # keeps its outline so it stays visible
        else:
            style_card(sp, style, w, h, has_band)


def swap_charts(slide):
    title = next((ph.text_frame.text for ph in slide.placeholders if ph.placeholder_format.idx == 0), '')
    for key, name in CHARTS.items():
        if key in title:
            pics = [sh for sh in slide.shapes if sh.shape_type == 13]
            chart = max(pics, key=lambda p: p.width * p.height)
            rid = chart._element.find('.//' + qn('a:blip')).get(qn('r:embed'))
            slide.part.related_part(rid)._blob = (FIG / name).read_bytes()


def main(src, dst):
    prs = Presentation(src)
    theme_fonts(prs)
    remove_bny_footer(prs)
    for master in prs.slide_masters:
        set_fonts(master._element)
        for layout in master.slide_layouts:
            set_fonts(layout._element)
    for slide in prs.slides:
        set_fonts(slide._element)
        if slide.slide_layout.name == 'BNY_CONTENT':
            remove_section_label(slide)
            if slide._element.get('show') != '0':
                restyle_shapes(slide)
                swap_charts(slide)
    prs.save(dst)
    print('Saved', dst)


if __name__ == '__main__':
    main(sys.argv[1], sys.argv[2])
