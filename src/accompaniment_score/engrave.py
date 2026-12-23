"""Engrave MusicXML into vector A4 pages."""

import io
import json
import math
import os
import sys
from pathlib import Path
from xml.etree import ElementTree as ET

from pypdf import PdfReader, PdfWriter, Transformation
from reportlab.lib.pagesizes import A4
from reportlab.pdfbase import pdfmetrics
from reportlab.pdfbase.cidfonts import UnicodeCIDFont
from reportlab.pdfgen.canvas import Canvas

from .midi import read
from .notation import build


def page_frame(title, number, pages, start, end):
    width, height = A4
    f = io.BytesIO()
    c = Canvas(f, pagesize=A4)
    font = "Times-Bold"
    if not title.isascii():
        font = "STSong-Light"
        pdfmetrics.registerFont(UnicodeCIDFont(font))
    c.setFillColorRGB(0.08, 0.20, 0.26)
    size = min(
        20 if number == 1 else 14, (width - 130) / max(1, pdfmetrics.stringWidth(title, font, 1))
    )
    if size < 7:
        raise ValueError("Choose a shorter title")
    c.setFont(font, size)
    c.drawString(30, height - 40, title)
    c.setFont("Times-Italic", 11)
    c.drawRightString(width - 30, height - 40, "Full Score")
    c.setStrokeColorRGB(0.28, 0.46, 0.5)
    c.setLineWidth(0.5)
    c.line(30, height - 52, width - 30, height - 52)
    c.line(30, 45, width - 30, 45)
    c.setFont("Times-Roman", 10)
    c.drawString(30, 29, f"Bars {start}–{end}")
    c.drawRightString(width - 30, 29, f"{number}   /   {pages}")
    c.save()
    return PdfReader(f).pages[0]


def pdf_bytes(xml, title, audit):
    if sys.platform == "darwin":
        for folder in ("/opt/homebrew/lib", "/usr/local/lib"):
            if Path(folder, "libcairo.dylib").is_file():
                os.environ.setdefault("DYLD_FALLBACK_LIBRARY_PATH", folder)
                break
    import cairosvg
    import verovio

    tk = verovio.toolkit()
    tk.setOptions(
        dict(
            breaks="encoded",
            header="none",
            footer="none",
            pageWidth=2220,
            pageHeight=4000,
            pageMarginLeft=20,
            pageMarginRight=20,
            pageMarginTop=30,
            pageMarginBottom=40,
            spacingStaff=17,
            spacingBraceGroup=15,
            spacingSystem=30,
            unit=9.5,
            spacingLinear=0.2,
            spacingNonLinear=0.55,
            condense="none",
            adjustPageHeight=True,
            svgTextAsPaths=True,
            minLastJustification=0.1,
            font="Bravura",
            systemDivider="none",
        )
    )
    if not tk.loadData(xml):
        raise ValueError("Verovio rejected the score")
    pages = tk.getPageCount()
    per_page = audit["bars_per_system"] * audit["systems_per_page"]
    if pages != math.ceil(audit["bars"] / per_page):
        raise ValueError("Unexpected page count")
    writer = PdfWriter()
    writer.add_metadata({"/Title": title})
    for k in range(1, pages + 1):
        svg = tk.renderToSVG(k)
        first = 1 + (k - 1) * per_page
        last = min(k * per_page, audit["bars"])
        doc = ET.fromstring(svg)
        if sum(el.get("class") == "measure" for el in doc.iter()) != last - first + 1:
            raise ValueError(f"Unexpected measure count on page {k}")
        score = PdfReader(io.BytesIO(cairosvg.svg2pdf(bytestring=svg.encode()))).pages[0]
        w, h = float(score.mediabox.width), float(score.mediabox.height)
        factor = min((A4[0] - 54) / w, (A4[1] - 136) / h)
        frame = writer.add_page(page_frame(title, k, pages, first, last))
        tx = (A4[0] - w * factor) / 2
        transform = Transformation().scale(factor).translate(tx, A4[1] - 72 - h * factor)
        frame.merge_transformed_page(score, transform)
    result = io.BytesIO()
    writer.write(result)
    if len(PdfReader(result).pages) != pages:
        raise ValueError("Failed PDF page audit")
    audit["pages"] = pages
    return result.getvalue()


def engrave(source, out, title, piano, bars):
    xml, audit = build(*read(source), title, piano, bars)
    pdf = pdf_bytes(xml, title, audit)
    out.mkdir()
    (out / "score.musicxml").write_text(xml, encoding="utf-8")
    (out / "score.pdf").write_bytes(pdf)
    (out / "audit.json").write_text(json.dumps(audit, indent=2) + "\n")
    return audit
