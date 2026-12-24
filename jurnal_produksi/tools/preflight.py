"""Pemeriksaan teknis PDF dan log LaTeX. Tidak menyentuh database, supaya mudah dites sendiri."""

import io
import re

from odoo.tools.pdf import PdfReader

POINT_PER_MM = 72 / 25.4
OVERFULL_LIMIT = 5  # pt. Kelebihan lebar di bawah ini hampir tidak terlihat di hasil cetak


def read_pdf(content):
    """Kembalikan {pages, sizes, missing_fonts, title}. ValueError bila isinya bukan PDF yang bisa dibaca."""
    try:
        reader = PdfReader(io.BytesIO(content), strict=False)
        if reader.is_encrypted:
            raise ValueError("encrypted")
        pages = list(reader.pages)
        sizes = [(float(page.mediabox.width) / POINT_PER_MM, float(page.mediabox.height) / POINT_PER_MM) for page in pages]
        missing = sorted({name for page in pages for name in _missing_fonts(page)})
        title = str((reader.metadata or {}).get("/Title") or "").strip()
        title = "" if title.lower() == "untitled" else title  # isian bawaan beberapa program
    except Exception as error:  # pustaka PDF melempar banyak jenis galat untuk berkas rusak
        raise ValueError(str(error)) from error
    if not pages:
        raise ValueError("empty")
    return {"pages": len(pages), "sizes": sizes, "missing_fonts": missing, "title": title}


def _missing_fonts(page):
    """Nama huruf yang tidak ditanam. Huruf seperti ini bisa berubah bentuk di komputer pembaca atau percetakan."""
    fonts = (page.get("/Resources") or {}).get("/Font") or {}
    for reference in fonts.get_object().values() if fonts else ():
        font = reference.get_object()
        if font.get("/Subtype") == "/Type3":  # bentuk hurufnya sudah ada di dalam berkas
            continue
        source = font["/DescendantFonts"][0].get_object() if "/DescendantFonts" in font else font
        descriptor = source.get("/FontDescriptor")
        if not descriptor or not {"/FontFile", "/FontFile2", "/FontFile3"} & descriptor.get_object().keys():
            yield str(font.get("/BaseFont", "?")).lstrip("/").split("+")[-1]


def wrong_size_pages(sizes, width, height, tolerance=1.0):
    """Nomor halaman (mulai 1) yang ukurannya beda lebih dari 1 mm dari ukuran jurnal."""
    return [index for index, (w, h) in enumerate(sizes, 1) if abs(w - width) > tolerance or abs(h - height) > tolerance]


def read_latex_log(content):
    """Ambil masalah yang penting bagi pembaca dari berkas .log LaTeX."""
    text = content.decode("utf-8", "replace").replace("\r\n", "\n")
    # LaTeX memotong baris log tepat di 79 karakter, jadi disambung dulu agar polanya utuh
    text = "".join(line if len(line) == 79 else line + "\n" for line in text.split("\n"))
    return {
        "errors": re.findall(r"^! (.+)$", text, re.M),
        "citations": sorted(set(re.findall(r"Citation [`'](.+?)' .*?undefined", text))),
        "references": sorted(set(re.findall(r"Reference [`'](.+?)' .*?undefined", text))),
        "overfull": [
            (float(width), lines)
            for width, lines in re.findall(r"Overfull \\hbox \(([\d.]+)pt too wide\)[^\n]*?lines? (\d+(?:--\d+)?)", text)
            if float(width) > OVERFULL_LIMIT
        ],
    }
