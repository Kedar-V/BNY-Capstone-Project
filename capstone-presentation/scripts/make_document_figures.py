"""Render a real filing into images for the problem slide.

Converts the Eventbrite merger proxy (PREM14A) from the evaluation download into a PDF with
LibreOffice, then saves to capstone-presentation/figures/:
  doc_cover.png       the cover page
  doc_price_page.png  the first page stating the cash price, with that phrase highlighted
  doc_price_zoom.png  a magnified strip of that highlighted sentence
  doc_page_grid.png   every page as a thumbnail; pages stating the price are outlined

Run from the repository root (needs LibreOffice and the local evaluation download):
    python capstone-presentation/scripts/make_document_figures.py
"""
import shutil
import subprocess
import tempfile
from pathlib import Path

import fitz  # PyMuPDF
from PIL import Image, ImageDraw

ROOT = Path(__file__).resolve().parents[2]
FILING = (ROOT / 'notebooks/evaluation/data/merger_2026-01-01_2026-09-30/documents/'
          '0001140361-26-000200/ny20061430x1_prem14a.htm')
OUT = Path(__file__).resolve().parents[1] / 'figures'
SOFFICE = '/Applications/LibreOffice.app/Contents/MacOS/soffice'
PHRASE = '$4.50 in cash'
TEAL, SAND, HIGHLIGHT = (43, 156, 174), (216, 205, 184), (1.0, 0.85, 0.2)


def to_pdf(html, workdir):
    """HTML -> PDF with LibreOffice's Writer HTML import (scripts are not run)."""
    src = workdir / 'filing.htm'
    shutil.copy(html, src)
    subprocess.run([SOFFICE, f'-env:UserInstallation=file://{workdir}/lo_profile', '--headless',
                    '--infilter=HTML (StarWriter)', '--convert-to', 'pdf:writer_pdf_Export',
                    '--outdir', str(workdir), str(src)], check=True, capture_output=True)
    return fitz.open(workdir / 'filing.pdf')


def page_grid(doc, hits, cols=17, thumb_w=110, gap=10, border=10):
    """All pages as thumbnails in one image; pages in `hits` get a thick teal outline."""
    thumb_h = int(thumb_w * doc[0].rect.height / doc[0].rect.width)
    rows = -(-len(doc) // cols)
    grid = Image.new('RGB', (cols * (thumb_w + gap) + gap, rows * (thumb_h + gap) + gap), 'white')
    draw = ImageDraw.Draw(grid)
    zoom = thumb_w / doc[0].rect.width
    for i, page in enumerate(doc):
        pix = page.get_pixmap(matrix=fitz.Matrix(zoom, zoom))
        thumb = Image.frombytes('RGB', (pix.width, pix.height), pix.samples)
        x = gap + (i % cols) * (thumb_w + gap)
        y = gap + (i // cols) * (thumb_h + gap)
        hit = i in hits
        if hit:  # tint the page so it stands out at thumbnail size
            thumb = Image.blend(thumb, Image.new('RGB', thumb.size, TEAL), 0.35)
        grid.paste(thumb, (x, y))
        draw.rectangle([x - 1, y - 1, x + thumb_w, y + thumb_h], outline=TEAL if hit else SAND,
                       width=border if hit else 2)
    return grid


def main():
    OUT.mkdir(exist_ok=True)
    with tempfile.TemporaryDirectory() as tmp:
        doc = to_pdf(FILING, Path(tmp))
        hits = [i for i, page in enumerate(doc) if page.search_for(PHRASE)]
        print(f'{len(doc)} pages; "{PHRASE}" on pages {[i + 1 for i in hits]}')
        doc[0].get_pixmap(dpi=110).save(OUT / 'doc_cover.png')
        price = doc[hits[0]]
        rects = price.search_for(PHRASE)
        for rect in rects:
            price.add_highlight_annot(rect).set_colors(stroke=HIGHLIGHT)
        price.get_pixmap(dpi=130, annots=True).save(OUT / 'doc_price_page.png')
        # magnified strip around the first match, full text width, a line above and below
        r = rects[0]
        clip = fitz.Rect(price.rect.x0 + 30, r.y0 - 13, price.rect.x1 - 12, r.y1 + 13)
        price.get_pixmap(dpi=260, clip=clip, annots=True).save(OUT / 'doc_price_zoom.png')
        page_grid(doc, set(hits)).save(OUT / 'doc_page_grid.png')
    print('Saved document figures to', OUT)


if __name__ == '__main__':
    main()
