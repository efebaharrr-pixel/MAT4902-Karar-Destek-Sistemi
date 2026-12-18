"""MAT 4902 - Otomatik metin, tutarlilik ve gorsel QA denetimi."""

from __future__ import annotations

import json
import math
import re
import sys
from pathlib import Path

BUILD_DIR = Path(__file__).resolve().parent
OUT_DIR = BUILD_DIR.parent
PYLIBS = BUILD_DIR / "_pylibs"
if PYLIBS.exists():
    sys.path.insert(0, str(PYLIBS))

from PIL import Image, ImageDraw  # noqa: E402
from pypdf import PdfReader  # noqa: E402
import pypdfium2 as pdfium  # noqa: E402

FORBIDDEN = [
    r"\\frac",
    r"\*\*",
    r"##",
    r"\[cite\]",
    r"İZZET GÖKSEL",
    r"090\.\.\.",
    r"090…",
    r"XX\.01\.2021",
    r"ExtendOffice",
]


def audit_pdf(pdf_path: Path, expected_label: str) -> str:
    reader = PdfReader(str(pdf_path))
    n = len(reader.pages)
    full_text = "\n".join((p.extract_text() or "") for p in reader.pages)
    print(f"=== AUDIT: {expected_label} ({n} pages, {pdf_path.stat().st_size:,} bytes) ===")
    bad_hits = []
    for pat in FORBIDDEN:
        m = re.findall(pat, full_text, flags=re.IGNORECASE)
        if m:
            bad_hits.append((pat, len(m)))
    print(f"  Forbidden tokens: {bad_hits if bad_hits else 'NONE (CLEAN)'}")

    tr_chars = "ğüşıöçĞÜŞİÖÇ"
    missing_tr = [ch for ch in tr_chars if ch not in full_text]
    print(f"  Turkish chars check: {'ALL PRESENT' if not missing_tr else 'Missing: ' + ''.join(missing_tr)}")
    return full_text


def render_contact_sheets(pdf_path: Path, prefix: str, cols: int = 2, rows: int = 2, scale: float = 1.45) -> list[Path]:
    qa_dir = BUILD_DIR / "qa_pages"
    qa_dir.mkdir(exist_ok=True)
    doc = pdfium.PdfDocument(str(pdf_path))
    n = len(doc)
    imgs = []
    for i in range(n):
        page = doc[i]
        bmp = page.render(scale=scale)
        pil_im = bmp.to_pil()
        # Add thin border & page label
        draw = ImageDraw.Draw(pil_im)
        draw.rectangle([0, 0, pil_im.width - 1, pil_im.height - 1], outline=(140, 150, 165), width=2)
        imgs.append(pil_im)

    per_sheet = cols * rows
    sheets = []
    pad = 16
    for s_idx in range(math.ceil(n / per_sheet)):
        chunk = imgs[s_idx * per_sheet : (s_idx + 1) * per_sheet]
        cw, ch = chunk[0].size
        sw = cols * cw + (cols + 1) * pad
        sh = rows * ch + (rows + 1) * pad
        canvas = Image.new("RGB", (sw, sh), (235, 240, 246))
        for j, im in enumerate(chunk):
            r = j // cols
            c = j % cols
            canvas.paste(im, (pad + c * (cw + pad), pad + r * (ch + pad)))
        out_p = qa_dir / f"{prefix}_sheet_{s_idx + 1}.png"
        canvas.save(out_p)
        sheets.append(out_p)
    print(f"  Rendered {n} pages into {len(sheets)} contact sheets under _build/qa_pages/")
    return sheets


def main() -> None:
    report_pdf = OUT_DIR / "MAT4902_Efe_Bahar_Tasarim_Raporu.pdf"
    slides_pdf = OUT_DIR / "MAT4902_Efe_Bahar_Juri_Sunumu.pdf"

    rep_txt = audit_pdf(report_pdf, "Design Report")
    # Verify all equations & figures cited in report text
    eq_missing = [i for i in range(1, 9) if f"Denklem ({i})" not in rep_txt]
    fig_missing = [i for i in range(1, 8) if f"Şekil {i}" not in rep_txt]
    print(f"  Equation refs (1..8) missing: {eq_missing if eq_missing else 'NONE'}")
    print(f"  Figure refs (1..7) missing: {fig_missing if fig_missing else 'NONE'}")

    sl_txt = audit_pdf(slides_pdf, "Jury Presentation")
    # Check exact slide count
    sl_count = len(PdfReader(str(slides_pdf)).pages)
    assert sl_count == 12, f"Expected 12 slides, got {sl_count}"

    render_contact_sheets(report_pdf, "report", cols=2, rows=2, scale=1.25)
    render_contact_sheets(slides_pdf, "slides", cols=2, rows=2, scale=1.15)


if __name__ == "__main__":
    main()
