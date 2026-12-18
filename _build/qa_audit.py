"""MAT 4902 - Otomatik metin, tutarlilik ve gorsel QA denetimi."""

from __future__ import annotations

import csv
import json
import math
import re
import sys
from pathlib import Path

BUILD_DIR = Path(__file__).resolve().parent
PROJECT_DIR = BUILD_DIR.parent
OUT_DIR = PROJECT_DIR / "teslim_mat4902"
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
    r"\{\{[^}]+\}\}",
    r"22/22",
    r"164,46 ms",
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


def _assert_close(label: str, actual: float, expected: float) -> None:
    if not math.isclose(actual, expected, rel_tol=1e-10, abs_tol=0.01):
        raise AssertionError(f"{label} uyuşmuyor: {actual} != {expected}")


def _read_csv(path: Path) -> list[dict[str, str]]:
    with path.open(encoding="utf-8-sig", newline="") as csv_file:
        return list(csv.DictReader(csv_file))


def audit_cross_outputs(report_text: str, slides_text: str) -> None:
    results_path = BUILD_DIR / "results.json"
    data = json.loads(results_path.read_text(encoding="utf-8"))
    tests = data["pytest"]
    if tests["passed"] != tests["total"] or tests["failed"] != 0:
        raise AssertionError(f"Deney SSOT test sonucu başarısız: {tests}")

    scenarios = data["scenarios"]
    scenario_rows = _read_csv(BUILD_DIR / "senaryo_karsilastirma.csv")
    if {row["Senaryo"] for row in scenario_rows} != set(scenarios):
        raise AssertionError("Senaryo CSV satırları results.json ile eşleşmiyor.")
    for row in scenario_rows:
        scenario = scenarios[row["Senaryo"]]
        for column, key in (
            ("Q* (ton)", "q_star"),
            ("E[TC(Q*)] (USD)", "minimum_expected_cost"),
            ("CVaR %95 (USD)", "cvar_95"),
            ("EOQ Farkı (USD)", "cost_gap"),
        ):
            _assert_close(f"{row['Senaryo']} / {column}", float(row[column]), scenario[key])

    base_stress = scenarios["Baz Piyasa Senaryosu"]["stress"]
    stress_rows = _read_csv(BUILD_DIR / "teslimat_stres_analizi.csv")
    if len(stress_rows) != len(base_stress["lead_means"]):
        raise AssertionError("Teslimat stresi CSV satır sayısı results.json ile eşleşmiyor.")
    for index, row in enumerate(stress_rows):
        _assert_close("Stres seviyesi λL", float(row["Ortalama Teslimat λL (gün)\ufeff"] if "Ortalama Teslimat λL (gün)\ufeff" in row else row["Ortalama Teslimat λL (gün)"]), base_stress["lead_means"][index])
        _assert_close("Stres Q*", float(row["Optimum Q* (ton)\ufeff"] if "Optimum Q* (ton)\ufeff" in row else row["Optimum Q* (ton)"]), base_stress["q_stars"][index])

    market_rows = _read_csv(BUILD_DIR / "piyasa_tarihsel_seri.csv")
    market = data["market"]
    if len(market_rows) != market["n_obs"]:
        raise AssertionError("Piyasa CSV satır sayısı results.json ile eşleşmiyor.")
    for index, row in enumerate(market_rows):
        if row["Tarih"] != market["dates"][index]:
            raise AssertionError(f"Piyasa tarihi uyuşmuyor: {row['Tarih']}")
        _assert_close("Piyasa fiyatı", float(row["Fiyat (USD/ton)"]), market["prices"][index])

    sys.path.insert(0, str(BUILD_DIR))
    from build_guide import build_guide
    from build_report import build_html as build_report_html, find_page_numbers, tr_num
    from build_slides import build_html as build_slides_html

    guide_path = OUT_DIR / "MAT4902_Savunma_Rehberi.md"
    readme_path = PROJECT_DIR / "README.md"
    report_html_path = BUILD_DIR / "report.html"
    slides_html_path = BUILD_DIR / "slides.html"
    guide_text = guide_path.read_text(encoding="utf-8")
    if guide_text != build_guide(data):
        raise AssertionError("Savunma rehberi güncel results.json şablon çıktısıyla eşleşmiyor.")
    live_url = data["meta"]["live_url"]
    for label, text in (
        ("README", readme_path.read_text(encoding="utf-8")),
        ("savunma rehberi", guide_text),
        ("rapor PDF", report_text),
        ("sunum PDF", slides_text),
    ):
        if live_url not in text:
            raise AssertionError(f"Canlı uygulama bağlantısı {label} içinde yok.")

    report_pages, report_page_count = find_page_numbers(OUT_DIR / "MAT4902_Efe_Bahar_Tasarim_Raporu.pdf")
    required_page_keys = {
        "lof", "lot", "sec-1", "sec-1-1", "sec-1-2", "sec-1-3", "sec-2", "sec-2-1",
        "sec-2-2", "sec-2-3", "sec-2-4", "sec-3", "sec-3-1", "sec-3-2", "sec-3-3",
        "sec-4", "sec-4-1", "sec-4-2", "sec-4-3", "sec-4-4", "sec-5", "sec-5-1",
        "sec-5-2", "sec-6", "sec-ek1", "fig-1", "fig-2", "fig-3", "fig-4", "fig-5",
        "fig-6", "fig-7", "tab-1", "tab-2", "tab-3", "tab-4", "tab-5",
    }
    missing_pages = required_page_keys - report_pages.keys()
    if missing_pages:
        raise AssertionError(f"Sayfa numarası bulunamayan TOC/şekil/tablo işaretleri: {sorted(missing_pages)}")
    if any(page < 1 or page > report_page_count for page in report_pages.values()):
        raise AssertionError("TOC/şekil/tablo sayfa numaralarından biri PDF sınırları dışında.")
    expected_report_html = build_report_html(data, toc_pages=report_pages, total_pages=report_page_count)
    if report_html_path.read_text(encoding="utf-8") != expected_report_html:
        raise AssertionError("Rapor HTML'i güncel results.json/TOC sayfa eşlemesiyle eşleşmiyor.")
    if slides_html_path.read_text(encoding="utf-8") != build_slides_html(data):
        raise AssertionError("Sunum HTML'i güncel results.json ile eşleşmiyor.")

    for artifact in (
        guide_path,
        report_html_path,
        slides_html_path,
        OUT_DIR / "MAT4902_Efe_Bahar_Tasarim_Raporu.pdf",
        OUT_DIR / "MAT4902_Efe_Bahar_Juri_Sunumu.pdf",
    ):
        if artifact.stat().st_mtime_ns < results_path.stat().st_mtime_ns:
            raise AssertionError(f"Çıktı son deney JSON'undan eski: {artifact.name}")

    for scenario in scenarios.values():
        q_token = tr_num(scenario["q_star"], 2)
        if q_token not in report_text or q_token not in slides_text:
            raise AssertionError(f"PDF'lerde güncel Q* değeri bulunamadı: {q_token}")
    if f"{tests['passed']}/{tests['total']}" not in report_text:
        raise AssertionError("Rapor PDF'indeki test sayısı results.json ile eşleşmiyor.")
    print("  Cross-output checks: JSON/CSV/HTML/PDF/guide MATCH")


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

    audit_cross_outputs(rep_txt, sl_txt)

    render_contact_sheets(report_pdf, "report", cols=2, rows=2, scale=1.25)
    render_contact_sheets(slides_pdf, "slides", cols=2, rows=2, scale=1.15)


if __name__ == "__main__":
    main()
