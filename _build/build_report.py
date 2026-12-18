"""MAT 4902 - ITU Resmi Sablonuna Uyumlu Tasarim Raporu PDF Ureticisi.

Motor: HTML5 + CSS3 (@page A4, Calibri 12pt, 1.15 satir araligi, iki yana yasli) -> Google Chrome Headless PDF.
Tum deney sayilari YALNIZCA _build/results.json dosyasindan okunur.
2 gecisli derleme (pypdf): 1. gecis gercek sayfa numaralarini okur, 2. gecis tiklanabilir
Icindekiler Tablosu, Sekiller Tablosu ve Tablolar Listesi'ne tam eslesen sayfa numaralarini yazar.
"""

from __future__ import annotations

import json
import re
import subprocess
import sys
from html import escape
from pathlib import Path

BUILD_DIR = Path(__file__).resolve().parent
PROJECT_DIR = BUILD_DIR.parent
OUT_DIR = PROJECT_DIR / "teslim_mat4902"
PYLIBS = BUILD_DIR / "_pylibs"
if PYLIBS.exists():
    sys.path.insert(0, str(PYLIBS))

from pypdf import PdfReader  # noqa: E402

CHROME_CANDIDATES = [
    Path(r"C:\Program Files\Google\Chrome\Application\chrome.exe"),
    Path(r"C:\Program Files (x86)\Microsoft\Edge\Application\msedge.exe"),
    Path(r"C:\Program Files\Microsoft\Edge\Application\msedge.exe"),
]


def find_browser() -> Path:
    for p in CHROME_CANDIDATES:
        if p.exists():
            return p
    raise FileNotFoundError("Chrome veya Edge bulunamadı.")


def tr_num(val: float, dec: int = 0) -> str:
    s = f"{val:,.{dec}f}"
    return s.translate(str.maketrans({",": ".", ".": ","}))


def tr_usd(val: float, dec: int = 0) -> str:
    return "$" + tr_num(val, dec)


def tr_pct(val: float, dec: int = 2) -> str:
    return f"%{tr_num(val, dec)}"


def read_svg(name: str) -> str:
    return (BUILD_DIR / name).read_text(encoding="utf-8")


def eq_block(html_math: str, num: int, eq_id: str) -> str:
    return (
        f'<div class="eq-row" id="{eq_id}">'
        f'<div class="eq-center">{html_math}</div>'
        f'<div class="eq-num">({num})</div>'
        f'</div>'
    )


def fig_block(content_html: str, caption_text: str, fig_id: str, max_h: str = "") -> str:
    style = f' style="max-height:{max_h};"' if max_h else ""
    return (
        f'<figure class="fig-wrap" id="{fig_id}">'
        f'<div class="fig-media"{style}>{content_html}</div>'
        f'<figcaption>{caption_text}</figcaption>'
        f'</figure>'
    )


def build_html(data: dict, toc_pages: dict[str, int] | None = None, total_pages: int = 16) -> str:
    meta = data["meta"]
    mkt = data["market"]
    base = data["scenarios"]["Baz Piyasa Senaryosu"]
    crisis = data["scenarios"]["Kriz / Kalın Kuyruk Senaryosu"]
    ra = data["scenarios"]["Riskten Kaçınan Yönetim"]
    inv = data["invariance_check"]
    bench = data["benchmark"]
    pt = data["pytest"]
    st = base["stress"]

    logo_uri = (BUILD_DIR / "itu_logo.png").resolve().as_uri()
    qr_uri = (BUILD_DIR / "qr_live_app.png").resolve().as_uri()
    ui_live_uri = (BUILD_DIR / "ui_live_app.png").resolve().as_uri()

    fig1_svg = read_svg("fig1_architecture.svg")
    fig2_svg = read_svg("fig2_market_series.svg")
    fig3_svg = read_svg("fig3_base_scenario.svg")
    fig4_svg = read_svg("fig4_crisis_scenario.svg")
    fig5_svg = read_svg("fig5_risk_averse.svg")
    fig6_svg = read_svg("fig6_stress_analysis.svg")

    mode_desc = (
        "Yahoo Finance canlı ALI=F (COMEX alüminyum vadeli)"
        if mkt["is_live"]
        else "yerel 36 aylık USD/ton referans veri seti (resmi LME/TÜİK verisi değildir)"
    )
    if mkt["is_live"]:
      data_source_note = (
        f"Bu deneyde {escape(mkt['source'])} kaynağından {mkt['n_obs']} gözlem kullanılmıştır "
        f"({mkt['date_start']}–{mkt['date_end']}, son fiyat: {tr_usd(mkt['last_price'], 2)}/ton). "
        "Canlı veri değerleri sağlayıcıya ve çalıştırma anına bağlıdır."
      )
    else:
      data_source_note = (
        "Yahoo Finance kaynağından kullanılabilir veri alınamadığı için "
        "<span class=\"mono\">data_loader.py</span> 36 aylık yerel USD/ton referans serisine geçmiştir "
        f"({mkt['date_start']} – {mkt['date_end']}, son fiyat: {tr_usd(mkt['last_price'], 2)}/ton). "
        "Bu seri resmi LME veya TÜİK verisi değildir."
      )

    def pg(key: str, default: str = "–") -> str:
        if toc_pages and key in toc_pages:
            return str(toc_pages[key])
        return default

    # Stress table rows
    stress_rows_html = []
    for i in range(len(st["lead_means"])):
        lm = st["lead_means"][i]
        qs_i = st["q_stars"][i]
        ec_i = st["expected_at_optimum"][i]
        cv_i = st["cvar_at_optimum"][i]
        base_marker = " (Baz)" if abs(lm - base["params"]["mean_lead"]) < 0.01 else ""
        stress_rows_html.append(
            f"<tr>"
            f"<td class='tc'>{tr_num(lm, 1)} gün{base_marker}</td>"
            f"<td class='tr'>{tr_num(qs_i, 2)}</td>"
            f"<td class='tr'>{tr_usd(ec_i, 2)}</td>"
            f"<td class='tr'>{tr_usd(cv_i, 2)}</td>"
            f"</tr>"
        )
    stress_table_body = "\n".join(stress_rows_html)

    # Pytest list grouped by file
    test_app_cnt = sum(1 for t in pt.get("tests", []) if t.startswith("test_app.py"))
    test_proj_cnt = sum(1 for t in pt.get("tests", []) if t.startswith("test_project.py"))

    # TOC entries: (id, level, label)
    toc_entries = [
        ("lof", 0, "Şekiller Tablosu"),
        ("lot", 0, "Tablolar Listesi"),
        ("sec-1", 1, "1. Giriş"),
        ("sec-1-1", 2, "1.1 Problem Tanımı ve Motivasyon"),
        ("sec-1-2", 2, "1.2 MAT 4901’den MAT 4902’ye Süreklilik ve Dönüşüm"),
        ("sec-1-3", 2, "1.3 Veri Özeti, Yöntem ve Rapor Akışı"),
        ("sec-2", 1, "2. Kuramsal Çerçeve ve Matematiksel Model"),
        ("sec-2-1", 2, "2.1 Klasik EOQ Yaklaşımı ve Stokastik Değişkenler"),
        ("sec-2-2", 2, "2.2 Toplam Maliyet Fonksiyonu ve Risk Ölçütleri"),
        ("sec-2-3", 2, "2.3 Mean–CVaR Amaç Fonksiyonu ve Karşılaştırma Metrikleri"),
        ("sec-2-4", 2, "2.4 Analitik Değişmezlik: α = 0 ve α > 0 Davranışı"),
        ("sec-3", 1, "3. Sistem Mimarisi, Veri Hattı ve Doğrulama"),
        ("sec-3-1", 2, "3.1 Dört Katmanlı Mimari ve Güvenli Fallback Akışı"),
        ("sec-3-2", 2, "3.2 Sayısal Mühendislik ve Algoritmik Kararlar"),
        ("sec-3-3", 2, "3.3 Birim/Arayüz Doğrulaması ve Çalışma Süresi Ölçümü"),
        ("sec-4", 1, "4. Deneysel Bulgular ve Senaryo Analizi"),
        ("sec-4-1", 2, "4.1 Piyasa Verisi ve Üç Hazır Senaryonun Karşılaştırılması"),
        ("sec-4-2", 2, "4.2 Baz Piyasa, Kriz ve Riskten Kaçınan Yönetim Analizi"),
        ("sec-4-3", 2, "4.3 Teslimat Gecikmesi Stres Analizi"),
        ("sec-4-4", 2, "4.4 Canlı Web Uygulaması Arayüz Doğrulaması"),
        ("sec-5", 1, "5. Sonuçlar, Kısıtlar ve Gelecek Çalışmalar"),
        ("sec-5-1", 2, "5.1 Genel Değerlendirme ve Uygulama Alanları"),
        ("sec-5-2", 2, "5.2 Model Kısıtları ve Gelecek Çalışma Önerileri"),
        ("sec-6", 1, "6. Kaynaklar"),
        ("sec-ek1", 1, "EK-1: Çekirdek Algoritma Özeti ve Erişim Bilgileri"),
    ]

    toc_html_rows = []
    for tid, lvl, label in toc_entries:
        cls = f"toc-item toc-l{lvl}"
        toc_html_rows.append(
            f'<a class="{cls}" href="#{tid}">'
            f'<span class="toc-label">{escape(label)}</span>'
            f'<span class="toc-dots"></span>'
            f'<span class="toc-page">{pg(tid)}</span>'
            f'</a>'
        )
    toc_html = "\n".join(toc_html_rows)

    lof_entries = [
        ("fig-1", "Şekil 1: Dört katmanlı sistem mimarisi ve veri fallback akış diyagramı"),
        ("fig-2", "Şekil 2: Tarihsel aylık alüminyum fiyat serisi (USD/ton) ve ortalama çizgisi"),
        ("fig-3", "Şekil 3: Baz Piyasa Senaryosu maliyet eğrisi ve risk dağılımı"),
        ("fig-4", "Şekil 4: Kriz / Kalın Kuyruk Senaryosu maliyet eğrisi ve kalın kuyruk histogramı"),
        ("fig-5", "Şekil 5: Riskten Kaçınan Yönetim (α = 0,50) E[TC(Q)] ve J(Q) ayrışması"),
        ("fig-6", "Şekil 6: Beş seviyeli teslimat gecikmesi stres analizi ve çift eksenli Q*–CVaR grafiği"),
        ("fig-7", f"Şekil 7: Canlı Streamlit web uygulamasının {meta['ui_screenshot_date']} tarihli arşiv görüntüsü (Riskten Kaçınan Yönetim)"),
    ]
    lof_html = "\n".join(
        f'<a class="toc-item toc-l0" href="#{fid}">'
        f'<span class="toc-label">{escape(lbl)}</span>'
        f'<span class="toc-dots"></span>'
        f'<span class="toc-page">{pg(fid)}</span>'
        f'</a>'
        for fid, lbl in lof_entries
    )

    lot_entries = [
        ("tab-1", "Tablo 1: MAT 4901’den MAT 4902’ye dönüşüm ve Bölüm 5.1 önerilerinin durumu"),
        ("tab-2", "Tablo 2: Model parametreleri ve üç hazır senaryo tanımı (BASE_DEFAULTS)"),
        ("tab-3", "Tablo 3: Otomatik doğrulama testleri (pytest -v) ve çalışma süresi özeti"),
        ("tab-4", "Tablo 4: Üç hazır senaryonun optimizasyon ve kuyruk riski karşılaştırması"),
        ("tab-5", "Tablo 5: Beş seviyeli teslimat gecikmesi stres analizi sonuçları"),
    ]
    lot_html = "\n".join(
        f'<a class="toc-item toc-l0" href="#{tid}">'
        f'<span class="toc-label">{escape(lbl)}</span>'
        f'<span class="toc-dots"></span>'
        f'<span class="toc-page">{pg(tid)}</span>'
        f'</a>'
        for tid, lbl in lot_entries
    )

    # Analytical invariance delta values
    inv_var_diff = inv["base_student_var_95"] - inv["base_normal_var_95"]
    inv_cvar_diff = inv["base_student_cvar_95"] - inv["base_normal_cvar_95"]

    return f"""<!DOCTYPE html>
<html lang="tr">
<head>
<meta charset="UTF-8">
<title>MAT 4902 Tasarım Projesi Raporu — Efe Bahar</title>
<style>
  @page {{
    size: A4 portrait;
    margin: 23mm 23mm 23mm 23mm;
    @bottom-left {{
      content: "Matematik Mühendisliği Tasarımı";
      font-family: Calibri, "Segoe UI", Arial, sans-serif;
      font-size: 9.5pt;
      color: #003B73;
    }}
    @bottom-right {{
      content: counter(page) " / " counter(pages);
      font-family: Calibri, "Segoe UI", Arial, sans-serif;
      font-size: 9.5pt;
      color: #003B73;
    }}
  }}
  @page :first {{
    margin: 22mm 23mm 22mm 23mm;
    @bottom-left {{ content: none; }}
    @bottom-right {{ content: none; }}
  }}

  * {{ box-sizing: border-box; }}
  body {{
    font-family: Calibri, "Segoe UI", Arial, sans-serif;
    font-size: 11.4pt;
    line-height: 1.18;
    color: #1F2937;
    margin: 0;
    padding: 0;
  }}

  /* Cover Page */
  .cover-page {{
    page-break-after: always;
    display: flex;
    flex-direction: column;
    justify-content: space-between;
    min-height: 248mm;
  }}
  .cover-logo {{
    display: flex;
    justify-content: flex-end;
    padding-top: 4mm;
  }}
  .cover-logo img {{
    height: 28mm;
    width: auto;
  }}
  .cover-title-block {{
    margin-top: 22mm;
    margin-bottom: auto;
    border-left: 4.5pt solid #003B73;
    padding-left: 14pt;
  }}
  .cover-kicker {{
    font-size: 10.5pt;
    font-weight: 700;
    letter-spacing: 1.2pt;
    color: #176B67;
    text-transform: uppercase;
    margin-bottom: 10pt;
  }}
  .cover-title {{
    font-size: 20.5pt;
    font-weight: 700;
    color: #003B73;
    line-height: 1.26;
    text-align: left;
    margin: 0;
  }}
  .cover-subtitle {{
    margin-top: 10pt;
    font-size: 11.5pt;
    color: #2C3E50;
    text-align: left;
  }}
  .cover-meta {{
    margin-bottom: 16mm;
    padding-top: 12pt;
    border-top: 1pt solid #CBD5E1;
  }}
  .cover-meta table {{
    width: 100%;
    border-collapse: collapse;
    font-size: 12pt;
  }}
  .cover-meta td {{
    padding: 4.5pt 4pt;
    vertical-align: top;
    border: none;
  }}
  .cover-meta td.lbl {{
    width: 32%;
    color: #2C3E50;
    font-weight: 600;
  }}
  .cover-meta td.sep {{
    width: 4%;
    color: #003B73;
    font-weight: 700;
  }}
  .cover-meta td.val {{
    color: #003B73;
    font-weight: 700;
  }}
  .cover-meta .spacer-row td {{ height: 9pt; }}

  /* Headings */
  h1 {{
    font-size: 15.5pt;
    font-weight: 700;
    color: #003B73;
    margin: 14pt 0 7pt 0;
    padding-bottom: 3pt;
    border-bottom: 1.4pt solid #003B73;
    page-break-after: avoid;
    break-after: avoid;
  }}
  h2 {{
    font-size: 12.6pt;
    font-weight: 700;
    color: #176B67;
    margin: 11pt 0 5pt 0;
    page-break-after: avoid;
    break-after: avoid;
  }}
  h3 {{
    font-size: 11.2pt;
    font-weight: 700;
    color: #2C3E50;
    margin: 8pt 0 3pt 0;
    page-break-after: avoid;
    break-after: avoid;
  }}

  p {{
    text-align: justify;
    margin: 0 0 6.5pt 0;
    orphans: 3;
    widows: 3;
  }}
  ul, ol {{
    margin: 3pt 0 7pt 0;
    padding-left: 18pt;
  }}
  li {{
    text-align: justify;
    margin-bottom: 2.5pt;
  }}

  /* TOC / LOF / LOT */
  .page-break {{ page-break-before: always; break-before: page; }}
  .toc-title {{
    font-size: 15.5pt;
    font-weight: 700;
    color: #003B73;
    margin: 0 0 10pt 0;
    border-bottom: 1.4pt solid #003B73;
    padding-bottom: 3pt;
  }}
  .toc-item {{
    display: flex;
    align-items: baseline;
    text-decoration: none;
    color: #1F2937;
    margin: 2.4pt 0;
    line-height: 1.25;
  }}
  .toc-item.toc-l0 {{ font-weight: 700; color: #003B73; font-size: 10.6pt; margin-top: 3.6pt; }}
  .toc-item.toc-l1 {{ font-weight: 700; color: #1E293B; font-size: 10.8pt; margin-top: 5.5pt; }}
  .toc-item.toc-l2 {{ font-weight: 400; color: #334155; font-size: 10.2pt; padding-left: 14pt; }}
  .toc-label {{ flex-shrink: 0; max-width: 87%; }}
  .toc-dots {{
    flex-grow: 1;
    border-bottom: 1pt dotted #94A3B8;
    margin: 0 5pt;
    position: relative;
    top: -2pt;
  }}
  .toc-page {{
    flex-shrink: 0;
    font-weight: 700;
    color: #003B73;
    min-width: 16pt;
    text-align: right;
  }}

  /* Equations */
  .eq-row {{
    display: flex;
    align-items: center;
    justify-content: space-between;
    margin: 7pt 0;
    padding: 5pt 8pt;
    background: #F8FAFC;
    border-left: 2.5pt solid #003B73;
    page-break-inside: avoid;
    break-inside: avoid;
  }}
  .eq-center {{
    flex: 1;
    text-align: center;
    font-family: "Cambria Math", Cambria, "Times New Roman", serif;
    font-size: 11.4pt;
    color: #0F172A;
  }}
  .eq-num {{
    width: 30pt;
    text-align: right;
    font-family: Calibri, "Segoe UI", Arial, sans-serif;
    font-size: 10.5pt;
    font-weight: 700;
    color: #003B73;
  }}
  .frac {{
    display: inline-flex;
    flex-direction: column;
    align-items: center;
    vertical-align: middle;
    margin: 0 2pt;
    font-size: 0.92em;
  }}
  .frac .num {{
    border-bottom: 0.8pt solid #0F172A;
    padding: 0 3pt 1pt 3pt;
    line-height: 1.05;
  }}
  .frac .den {{
    padding: 1pt 3pt 0 3pt;
    line-height: 1.05;
  }}

  /* Figures */
  figure.fig-wrap {{
    margin: 9pt 0 10pt 0;
    text-align: center;
    page-break-inside: avoid;
    break-inside: avoid;
  }}
  .fig-media {{
    text-align: center;
  }}
  .fig-media svg {{
    width: 100%;
    height: auto;
    display: block;
    margin: 0 auto;
    border: 0.6pt solid #E2E8F0;
    border-radius: 3pt;
  }}
  .fig-media img {{
    max-width: 96%;
    height: auto;
    display: block;
    margin: 0 auto;
    border: 0.8pt solid #CBD5E1;
    border-radius: 4pt;
  }}
  figcaption {{
    margin-top: 4pt;
    font-size: 9.8pt;
    color: #2C3E50;
    text-align: center;
    font-weight: 600;
    line-height: 1.25;
  }}

  /* Tables */
  .table-wrap {{
    margin: 8pt 0 10pt 0;
    page-break-inside: avoid;
    break-inside: avoid;
  }}
  .table-caption {{
    font-size: 9.9pt;
    font-weight: 700;
    color: #003B73;
    margin-bottom: 4pt;
    text-align: left;
  }}
  table.data-table {{
    width: 100%;
    border-collapse: collapse;
    font-size: 9.1pt;
    line-height: 1.25;
  }}
  table.data-table th {{
    background: #003B73;
    color: #FFFFFF;
    font-weight: 700;
    padding: 5pt 5.5pt;
    border: 0.6pt solid #003B73;
    text-align: left;
  }}
  table.data-table td {{
    padding: 4.5pt 5.5pt;
    border: 0.5pt solid #CBD5E1;
    vertical-align: top;
    color: #1E293B;
  }}
  table.data-table tr:nth-child(even) td {{
    background: #F8FAFC;
  }}
  .tr {{ text-align: right; font-variant-numeric: tabular-nums; }}
  .tc {{ text-align: center; }}
  .badge-done {{
    display: inline-block;
    background: #E6F4F1;
    color: #176B67;
    font-weight: 700;
    font-size: 8.3pt;
    padding: 1.2pt 5pt;
    border-radius: 3pt;
  }}
  .badge-next {{
    display: inline-block;
    background: #FEF3E2;
    color: #9A5B13;
    font-weight: 700;
    font-size: 8.3pt;
    padding: 1.2pt 5pt;
    border-radius: 3pt;
  }}

  /* Callout Boxes */
  .callout {{
    background: #EFF4FA;
    border-left: 3.5pt solid #003B73;
    padding: 7pt 10pt;
    margin: 7pt 0 9pt 0;
    font-size: 10.3pt;
    line-height: 1.25;
    page-break-inside: avoid;
    break-inside: avoid;
  }}
  .callout.warn {{
    background: #FDF7EC;
    border-left-color: #C9821E;
  }}
  .callout.teal {{
    background: #EDF6F5;
    border-left-color: #176B67;
  }}

  /* Code Blocks (EK-1) */
  pre.code-box {{
    background: #F8FAFC;
    border: 0.7pt solid #CBD5E1;
    border-left: 3pt solid #176B67;
    padding: 7pt 9pt;
    font-family: Consolas, "Courier New", monospace;
    font-size: 8.1pt;
    line-height: 1.32;
    color: #1E293B;
    white-space: pre-wrap;
    margin: 5pt 0 8pt 0;
    page-break-inside: avoid;
    break-inside: avoid;
  }}

  /* References */
  .ref-item {{
    padding-left: 18pt;
    text-indent: -18pt;
    margin-bottom: 2.8pt;
    font-size: 9.2pt;
    line-height: 1.18;
    text-align: justify;
  }}
  .mono {{ font-family: Consolas, "Courier New", monospace; font-size: 0.91em; }}
  .qr-box {{
    display: flex;
    align-items: center;
    gap: 12pt;
    border: 0.8pt solid #CBD5E1;
    border-radius: 5pt;
    padding: 7pt 10pt;
    background: #F8FAFC;
    margin-top: 8pt;
    page-break-inside: avoid;
    break-inside: avoid;
  }}
  .qr-box img {{ width: 22mm; height: 22mm; }}
</style>
</head>
<body>

<!-- ==================== KAPAK ==================== -->
<section class="cover-page">
  <div class="cover-logo">
    <img src="{logo_uri}" alt="İTÜ Logosu">
  </div>

  <div class="cover-title-block">
    <div class="cover-kicker">İstanbul Teknik Üniversitesi · Fen-Edebiyat Fakültesi · Matematik Mühendisliği Bölümü</div>
    <h1 class="cover-title" style="border:none; margin:0; padding:0;">Emtia Piyasalarında Belirsizlik ve Tedarik Riskleri Altında Dinamik Envanter Optimizasyonu: Web Tabanlı Bir Karar Destek Sistemi (DSS)</h1>
    <div class="cover-subtitle">Stokastik Monte Carlo Simülasyonu, Kalın Kuyruklu Şoklar (Student-t) ve Mean–CVaR Optimizasyonu</div>
  </div>

  <div class="cover-meta">
    <table>
      <tr><td class="lbl">Hazırlayan</td><td class="sep">:</td><td class="val">EFE BAHAR</td></tr>
      <tr><td class="lbl">Öğrenci No</td><td class="sep">:</td><td class="val">090220318</td></tr>
      <tr><td class="lbl">Teslim Tarihi</td><td class="sep">:</td><td class="val">{meta['submission_date']}</td></tr>
      <tr class="spacer-row"><td colspan="3"></td></tr>
      <tr><td class="lbl">Ders</td><td class="sep">:</td><td class="val">MAT 4902 (Tasarım Projesi II)</td></tr>
      <tr><td class="lbl">Danışman</td><td class="sep">:</td><td class="val">PROF. DR. FATMA ÖZDEMİR</td></tr>
    </table>
  </div>
</section>

<!-- ==================== İÇİNDEKİLER ==================== -->
<section>
  <div class="toc-title">İçindekiler Tablosu</div>
  {toc_html}
</section>

<!-- ==================== ŞEKİLLER & TABLOLAR LİSTESİ ==================== -->
<section class="page-break">
  <div class="toc-title" id="lof">Şekiller Tablosu</div>
  {lof_html}

  <div class="toc-title" id="lot" style="margin-top:22pt;">Tablolar Listesi</div>
  {lot_html}

  <div class="callout" style="margin-top:24pt;">
    <strong>Tek Kaynak Gerçeklik (SSOT) ve Veri Şeffaflığı Notu:</strong> Yerel deneyin sayısal sonuçları,
    tabloları, grafikleri (Şekil 2–6), çalışma süresi ölçümleri ve otomatik doğrulama özeti aynı çalıştırmadan üretilen
    <span class="mono">_build/results.json</span> çıktısına dayanmaktadır (Çalıştırma tarihi: {meta['run_date_tr']},
    <span class="mono">seed={meta['default_seed']}</span>, <span class="mono">N={tr_num(base['params']['scenario_count'])}</span>).
    {data_source_note} Şekil 7, <span class="mono">{meta['ui_screenshot_date']}</span> tarihli canlı arayüz
    görüntüsüdür; içindeki piyasa fiyatı ve KPI'lar o tarihteki anlık görüntüye aittir, yerel deney SSOT'una dahil
    değildir ve güncel canlı değer olarak yorumlanmamalıdır.
  </div>
</section>

<!-- ==================== BÖLÜM 1: GİRİŞ ==================== -->
<section class="page-break">
  <h1 id="sec-1">1. Giriş</h1>

  <h2 id="sec-1-1">1.1 Problem Tanımı ve Motivasyon</h2>
  <p>
    Endüstriyel üretim işletmelerinde hammadde envanter yönetimi; talep dalgalanmaları, küresel emtia fiyat oynaklığı
    ve uluslararası tedarik zincirindeki teslimat gecikmelerinin eşzamanlı etkisi altında yürütülen kritik bir karar
    problemidir. Alüminyum gibi küresel vadeli piyasalarda fiyatlanan yüksek birim maliyetli girdilerde, klasik
    deterministik modeller (örneğin Ekonomik Sipariş Miktarı — EOQ) sabit talep, sabit birim fiyat ve sıfır/sabit
    teslimat süresi varsayımları nedeniyle gerçek dünyadaki kuyruk risklerini (<em>tail risk</em>) ve stoksuzluk
    maliyetlerini sistematik olarak eksik değerlendirmektedir [1, 2].
  </p>
  <p>
    Bu tasarım projesinin temel amacı, talep (<span class="mono">D</span>), aylık emtia fiyat değişim oranı
    (<span class="mono">i</span>) ve stokastik teslimat süresi (<span class="mono">L</span>) belirsizlikleri altında
    yalnızca beklenen toplam maliyeti değil, en kötü %5 senaryonun ortalama maliyeti olan Koşullu Riske Maruz Değer
    (<span class="mono">CVaR %95</span>) ölçütünü de optimize eden web tabanlı bir Karar Destek Sistemi (DSS)
    geliştirmektir. Böylece karar verici, beklenen maliyet ile kuyruk riski arasındaki ödünleşimi riskten kaçınma
    parametresi (<span class="mono">α ∈ [0, 1]</span>) üzerinden doğrudan yönetebilmektedir.
  </p>

  <h2 id="sec-1-2">1.2 MAT 4901’den MAT 4902’ye Süreklilik ve Dönüşüm</h2>
  <p>
    Bu çalışma, MAT 4901 (Tasarım Projesi I) kapsamında 14.06.2026 tarihinde tamamlanan
    <em>“Belirsizlik ve Enflasyon Altında Maliyet Minimizasyonu: Monte Carlo Simülasyonu Uygulaması”</em> başlıklı
    çalışmanın doğrudan devamı ve mühendislik düzeyinde genişletilmiş hâlidir [3]. İlk aşamada MATLAB R2026a ortamında,
    TL bazlı ve sabit teslimat süreli temel bir model kurulmuş (<span class="mono">P₀ = 1.000 TL</span>,
    <span class="mono">μ<sub>D</sub> = 500</span>, <span class="mono">σ<sub>D</sub> = 50</span>,
    <span class="mono">μ<sub>i</sub> = 0,03</span>, <span class="mono">σ<sub>i</sub> = 0,01</span>,
    <span class="mono">K = 5.000 TL</span>, <span class="mono">h = 50 TL/ay</span>, <span class="mono">N = 10.000</span>,
    <span class="mono">seed = 42</span>, <span class="mono">Q ∈ {{100, 150, …, 2.000}}</span>) ve optimum sipariş miktarı
    <span class="mono">Q* = 300 birim</span> ile minimum beklenen maliyet <span class="mono">529.903,80 TL</span> olarak
    bulunmuştur. Tablo 1, iki proje arasındaki yapısal dönüşümü ve MAT 4901 Bölüm 5.1’de önerilen dört geliştirme
    başlığının güncel durumunu özetlemektedir.
  </p>

  <div class="table-wrap" id="tab-1">
    <div class="table-caption">Tablo 1: MAT 4901’den MAT 4902’ye dönüşüm ve Bölüm 5.1 önerilerinin durumu</div>
    <table class="data-table">
      <thead>
        <tr>
          <th style="width:24%;">Boyut / Öneri</th>
          <th style="width:31%;">MAT 4901 (14.06.2026)</th>
          <th style="width:31%;">MAT 4902 (03.01.2027)</th>
          <th style="width:14%;" class="tc">Durum</th>
        </tr>
      </thead>
      <tbody>
        <tr>
          <td><strong>Yazılım ve Mimari</strong></td>
          <td>Tek dosyalı MATLAB R2026a betiği</td>
          <td>4 katmanlı Python / Streamlit web DSS</td>
          <td class="tc"><span class="badge-done">Tamamlandı</span></td>
        </tr>
        <tr>
          <td><strong>Para Birimi ve Veri</strong></td>
          <td>Statik TL parametreler (P₀ = 1.000 TL)</td>
          <td>USD/ton; ALI=F canlı veri + 36 ay fallback</td>
          <td class="tc"><span class="badge-done">Tamamlandı</span></td>
        </tr>
        <tr>
          <td><strong>Amaç Fonksiyonu</strong></td>
          <td>Yalnızca E[TC(Q)] minimizasyonu</td>
          <td>Mean–CVaR (%95) çok amaçlı optimizasyon</td>
          <td class="tc"><span class="badge-done">Tamamlandı</span></td>
        </tr>
        <tr>
          <td><strong>Stokastik Teslimat Süresi</strong></td>
          <td>Öneri (sabit/deterministik teslimat)</td>
          <td>Ters-CDF Poisson L ve 5 seviyeli stres testi</td>
          <td class="tc"><span class="badge-done">Tamamlandı</span></td>
        </tr>
        <tr>
          <td><strong>Kalın Kuyruklu Dağılım</strong></td>
          <td>Öneri (yalnızca Normal şoklar)</td>
          <td>Varyans normalize Student-t (df = 5)</td>
          <td class="tc"><span class="badge-done">Tamamlandı</span></td>
        </tr>
        <tr>
          <td><strong>ML / LSTM Tahmini</strong></td>
          <td>Öneri (dinamik μ ve σ tahmini)</td>
          <td>Kapsam dışı; gelecek çalışmaya bırakıldı</td>
          <td class="tc"><span class="badge-next">Gelecek</span></td>
        </tr>
        <tr>
          <td><strong>Çoklu Hammadde / GA–PSO</strong></td>
          <td>Öneri (bütçe/depo kısıtlı optimizasyon)</td>
          <td>Kapsam dışı; gelecek çalışmaya bırakıldı</td>
          <td class="tc"><span class="badge-next">Gelecek</span></td>
        </tr>
      </tbody>
    </table>
  </div>

  <h2 id="sec-1-3">1.3 Veri Özeti, Yöntem ve Rapor Akışı</h2>
  <p>
    Geliştirilen sistem, canlı erişim bulunduğunda Yahoo Finance üzerinden <span class="mono">ALI=F</span> COMEX
    alüminyum vadeli sözleşmesinin son 5 yıllık aylık kapanış fiyatlarını (USD/ton) çekmekte; ağ veya sağlayıcı
    hatalarında otomatik olarak açıklamalı 36 aylık yerel referans seriye düşmektedir [4, 5]. Sayısal motor,
    ortak rastgele sayılar (CRN, <span class="mono">seed={meta['default_seed']}</span>) ile
    <span class="mono">N = {tr_num(base['params']['scenario_count'])}</span>
    senaryoyu vektörize NumPy matris işlemleriyle değerlendirmekte ve <span class="mono">O(N)</span> karmaşıklıktaki
    <span class="mono">np.partition</span> yöntemiyle <span class="mono">CVaR %95</span> hesabını gerçekleştirmektedir [6].
  </p>
  <p>
    Raporun kalan bölümleri şu şekilde düzenlenmiştir: Bölüm 2’de kuramsal çerçeve, matematiksel model ve
    <span class="mono">α = 0</span> değişmezliğinin analitik açıklaması sunulmaktadır. Bölüm 3’te dört katmanlı
    yazılım mimarisi, veri fallback hattı, sayısal mühendislik çözümleri ve <span class="mono">pytest</span>
    doğrulama sonuçları aktarılmaktadır. Bölüm 4’te deneysel bulgular, üç hazır senaryo karşılaştırması ve beş
    seviyeli teslimat gecikmesi stres analizi incelenmektedir. Bölüm 5 sonuçlar, kısıtlar ve gelecek çalışmaları;
    Bölüm 6 doğrulanmış kaynakları; EK-1 ise çekirdek algoritma özetini içermektedir.
  </p>
</section>

<!-- ==================== BÖLÜM 2: KURAMSAL ÇERÇEVE ==================== -->
<section class="page-break">
  <h1 id="sec-2">2. Kuramsal Çerçeve ve Matematiksel Model</h1>

  <h2 id="sec-2-1">2.1 Klasik EOQ Yaklaşımı ve Stokastik Değişkenler</h2>
  <p>
    Klasik Ekonomik Sipariş Miktarı (EOQ) modeli, sipariş verme maliyeti ile elde tutma maliyetini dengeleyerek
    deterministik ortamda kapalı formda optimum sipariş miktarını verir [1]. Ortalama aylık talep
    <span class="mono">μ<sub>D</sub></span>, sabit sipariş maliyeti <span class="mono">K</span> ve birim elde tutma
    maliyeti <span class="mono">h &gt; 0</span> olmak üzere referans EOQ değeri Denklem (1)’deki gibidir:
  </p>
  {eq_block('EOQ &nbsp;=&nbsp; &radic;<span style="border-top:0.8pt solid #0F172A; padding:1pt 3pt;">'
            '<span class="frac"><span class="num">2 K &mu;<sub>D</sub></span><span class="den">h</span></span></span>', 1, 'eq-1')}
  <p>
    Ancak emtia piyasalarında talep, fiyat ve teslimat süresi aynı anda rassal davranış sergilemektedir.
    <span class="mono">simulation_engine.py</span> içinde tanımlanan stokastik değişkenler ve destek koşulları
    Denklem (2), Denklem (3) ve Denklem (4)’te verilmiştir. Fiziksel anlamı korumak amacıyla talep sıfırın altında,
    enflasyon şoku ise aşırı negatif uçlarda (<span class="mono">-%95</span>) kırpılmaktadır:
  </p>
  {eq_block('D &nbsp;=&nbsp; max(0,&nbsp; &mu;<sub>D</sub> + &sigma;<sub>D</sub> Z<sub>D</sub>), &nbsp;&nbsp;&nbsp; Z<sub>D</sub> ~ N(0, 1)', 2, 'eq-2')}
  {eq_block('i &nbsp;=&nbsp; max(&minus;0,95,&nbsp; &mu;<sub>i</sub> + &sigma;<sub>i</sub> &epsilon;), &nbsp;&nbsp;&nbsp; '
            '&epsilon; ~ N(0, 1) &nbsp;veya&nbsp; &epsilon; = &radic;<span style="border-top:0.8pt solid #0F172A; padding:0 2pt;">3/5</span> &middot; t<sub>5</sub>', 3, 'eq-3')}
  {eq_block('L ~ Poisson(&lambda;<sub>L</sub>), &nbsp;&nbsp;&nbsp; L<sub>D</sub> &nbsp;=&nbsp; D &middot; '
            '<span class="frac"><span class="num">L</span><span class="den">30</span></span>', 4, 'eq-4')}
  <p>
    Denklem (3)’teki Student-t dağılımı (<span class="mono">df = 5</span>), standart t değişkeninin varyansı
    <span class="mono">df / (df &minus; 2) = 5/3</span> olduğundan, <span class="mono">&radic;(3/5)</span> katsayısıyla
    ölçeklenerek birim varyanslı (<span class="mono">Var(&epsilon;) = 1</span>) hâle getirilmiştir. Böylece Normal ve
    Student-t senaryoları aynı <span class="mono">σ<sub>i</sub></span> parametresi altında adil biçimde
    karşılaştırılabilmektedir; aradaki tek fark basıklık (<em>kurtosis</em>) ve aşırı uç olayların olasılığıdır.
    Denklem (4)’teki <span class="mono">L<sub>D</sub></span>, teslimat süresi boyunca oluşan talep miktarını
    (ton cinsinden) temsil eder.
  </p>

  <h2 id="sec-2-2">2.2 Toplam Maliyet Fonksiyonu ve Risk Ölçütleri</h2>
  <p>
    Herhangi bir aday sipariş miktarı <span class="mono">Q &gt; 0</span> için bir senaryoda gerçekleşen toplam maliyet;
    satın alma, elde tutma, sabit sipariş ve stoksuzluk ceza maliyetlerinin toplamından oluşur (Denklem (5)):
  </p>
  {eq_block('TC(Q) &nbsp;=&nbsp; P<sub>0</sub>(1 + i)D &nbsp;+&nbsp; h <span class="frac"><span class="num">Q</span><span class="den">2</span></span>'
            ' &nbsp;+&nbsp; K <span class="frac"><span class="num">D</span><span class="den">Q</span></span>'
            ' &nbsp;+&nbsp; c<sub>s</sub> max(0,&nbsp; L<sub>D</sub> &minus; Q)', 5, 'eq-5')}
  <p>
    Burada <span class="mono">P<sub>0</sub></span> güncel alüminyum birim fiyatı (USD/ton) ve
    <span class="mono">c<sub>s</sub></span> birim stoksuzluk ceza maliyetidir (USD/ton). Gerçekleşen maliyet
    dağılımının sağ kuyruğunu (yüksek maliyetli kötü senaryoları) ölçmek için %95 güven düzeyinde Riske Maruz
    Değer (<span class="mono">VaR<sub>95</sub></span>) ve Koşullu Riske Maruz Değer (<span class="mono">CVaR<sub>95</sub></span>)
    Denklem (6) ve (7) ile hesaplanmaktadır [7]:
  </p>
  {eq_block('VaR<sub>95</sub>(Q) &nbsp;=&nbsp; inf { x &isin; &Ropf; : P(TC(Q) &le; x) &ge; 0,95 }', 6, 'eq-6')}
  {eq_block('CVaR<sub>95</sub>(Q) &nbsp;=&nbsp; E[ TC(Q) &nbsp;|&nbsp; TC(Q) &ge; VaR<sub>95</sub>(Q) ] &nbsp;&approx;&nbsp; '
            '<span class="frac"><span class="num">1</span><span class="den">k</span></span> '
            '&sum;<sub>m=1..k</sub> TC<sub>(N&minus;k+m)</sub>(Q)', 7, 'eq-7')}
  <p>
    Denklem (7)’de <span class="mono">k = &lceil;0,05 &middot; N&rceil;</span> en kötü %5 senaryo sayısını,
    <span class="mono">TC<sub>(j)</sub></span> ise küçükten büyüğe sıralanmış senaryo maliyetlerini göstermektedir.
    Alt-toplamsallık ve konvekslik özelliklerine sahip olan <span class="mono">CVaR<sub>95</sub></span>, tutarlı
    (<em>coherent</em>) bir risk ölçütüdür ve VaR’ın göz ardı ettiği kuyruk şiddetini doğrudan yakalamaktadır [7].
  </p>

  <h2 id="sec-2-3">2.3 Mean–CVaR Amaç Fonksiyonu ve Karşılaştırma Metrikleri</h2>
  <p>
    Karar vericinin riskten kaçınma tercihini <span class="mono">α ∈ [0, 1]</span> ile modelleyen Mean–CVaR amaç
    fonksiyonu <span class="mono">J(Q)</span> ve optimum sipariş miktarı <span class="mono">Q*</span> Denklem (8)’de
    tanımlanmıştır:
  </p>
  {eq_block('J(Q) &nbsp;=&nbsp; (1 &minus; &alpha;) E[TC(Q)] &nbsp;+&nbsp; &alpha; &middot; CVaR<sub>95</sub>(Q), '
            '&nbsp;&nbsp;&nbsp; Q* &nbsp;=&nbsp; arg min<sub>Q &isin; G</sub> J(Q)', 8, 'eq-8')}
  <p>
    Model ayrıca klasik EOQ ile stokastik optimizasyon arasındaki karar kalitesini ölçmek amacıyla iki yardımcı
    metrik raporlar: (i) <strong>EOQ Maliyet Farkı</strong> =
    <span class="mono">E[TC(EOQ)] &minus; E[TC(Q*)]</span> (pozitif değer stokastik politikanın tasarrufunu
    gösterir) ve (ii) <strong>Risk Primi</strong> =
    <span class="mono">J(Q*) &minus; E[TC(Q*)] = α (CVaR<sub>95</sub>(Q*) &minus; E[TC(Q*)])</span>.
  </p>

  <h2 id="sec-2-4">2.4 Analitik Değişmezlik: α = 0 ve α > 0 Davranışı</h2>
  <div class="callout teal">
    <strong>Kritik Analitik Bulgu:</strong> <span class="mono">α = 0</span> seçildiğinde amaç fonksiyonu
    <span class="mono">J(Q) = E[TC(Q)]</span> olur. Denklem (5)’in beklenen değeri alındığında,
    <span class="mono">E[P<sub>0</sub>(1 + i)D]</span> terimi karar değişkeni <span class="mono">Q</span>’dan
    <strong>tamamen bağımsızdır</strong>. Bu nedenle <span class="mono">∂E[TC(Q)]/∂Q</span> türevi ne başlangıç
    fiyatı <span class="mono">P<sub>0</sub></span>’a, ne beklenen enflasyon <span class="mono">μ<sub>i</sub></span>’ye,
    ne de enflasyon şokunun dağılımına (Normal vs. Student-t) bağlıdır. Sonuç olarak <span class="mono">α = 0</span>
    iken enflasyon şoku ve kalın kuyruk <strong>Q* kararını değiştirmez</strong>; yalnızca toplam bütçe düzeyini ve
    kuyruk riski ölçütlerini (<span class="mono">VaR<sub>95</sub></span>, <span class="mono">CVaR<sub>95</sub></span>)
    değiştirir; değişimin yönü ve büyüklüğü dağılıma ve örnekleme bağlıdır. Buna karşılık
    <span class="mono">α &gt; 0</span> olduğunda <span class="mono">CVaR<sub>95</sub>(Q)</span>
    terimi senaryo bazında <span class="mono">P<sub>0</sub>(1+i)D</span> ile stoksuzluk cezasının birlikte gerçekleştiği
    uç kuyruğa ağırlık verdiğinden <span class="mono">Q*</span> kararını değiştirebilir. Etkinin yönü genel olarak
    önceden belirlenmez; bu deneyde <span class="mono">α = 0,50</span> için optimum miktar Baz Piyasa’ya göre artmıştır.
  </div>
  <p>
    Bu analitik özellik <span class="mono">results.json</span> üzerinde sayısal olarak da doğrulanmıştır: Baz Piyasa
    parametreleri altında (<span class="mono">α = 0,00</span>), yalnızca enflasyon dağılımı Normal’den Student-t’ye
    çevrildiğinde optimum sipariş miktarı her iki durumda da birebir
    <strong>{tr_num(inv['base_normal_q_star'], 2)} ton</strong> olarak sabit kalırken,
    <span class="mono">VaR<sub>95</sub></span> değeri {tr_usd(inv['base_normal_var_95'], 2)}’den
    {tr_usd(inv['base_student_var_95'], 2)}’ye ({tr_usd(inv_var_diff, 2)} değişim),
    <span class="mono">CVaR<sub>95</sub></span> değeri ise {tr_usd(inv['base_normal_cvar_95'], 2)}’den
    {tr_usd(inv['base_student_cvar_95'], 2)}’ye değişmiştir (fark: {tr_usd(inv_cvar_diff, 2)}). Bu risk ölçülerinin
    artması analitik olarak garanti edilmez. Fiyat düzeyi değişmezliği ise yalnızca <span class="mono">α = 0</span>
    için geçerlidir; <span class="mono">α &gt; 0</span> altında kuyruk senaryolarının bileşimi <span class="mono">P₀</span>
    ile değişebileceğinden, aynı <span class="mono">Q*</span> sonucu ancak ilgili deney için gözlem olarak raporlanabilir.
  </p>
</section>

<!-- ==================== BÖLÜM 3: SİSTEM MİMARİSİ ==================== -->
<section class="page-break">
  <h1 id="sec-3">3. Sistem Mimarisi, Veri Hattı ve Doğrulama</h1>

  <h2 id="sec-3-1">3.1 Dört Katmanlı Mimari ve Güvenli Fallback Akışı</h2>
  <p>
    Proje, bakım kolaylığı, test edilebilirlik ve sunum katmanını hesaplama çekirdeğinden ayırmak amacıyla dört
    mantıksal katman hâlinde tasarlanmıştır. Şekil 1’de bu katmanların sorumluluk dağılımı ve canlı piyasa verisine
    erişilemediğinde devreye giren otomatik fallback akışı gösterilmektedir.
  </p>

  {fig_block(fig1_svg, "Şekil 1: Dört katmanlı sistem mimarisi ve veri fallback akış diyagramı", "fig-1")}

  <ul>
    <li><strong>Katman 1 — Arayüz ve Senaryo Yönetimi (<span class="mono">app.py</span>):</strong> Streamlit üzerinde
      Türkçe kontrol paneli, <span class="mono">BASE_DEFAULTS</span> tabanlı deterministik state yönetimi, 6 yönetici
      KPI kartı, etkileşimli Plotly grafikleri ve UTF-8 BOM kodlamalı CSV/TXT dışa aktarımını yürütür. Hesaplama
      fonksiyonları <span class="mono">@st.cache_data(ttl=3600)</span> ile önbelleklenerek arayüz tepki süresi korunur [8].</li>
    <li><strong>Katman 2 — Piyasa Verisi Hattı (<span class="mono">data_loader.py</span>):</strong> Yahoo Finance
      <span class="mono">ALI=F</span> vadeli kontratının 5 yıllık aylık kapanış fiyatlarını (<span class="mono">period="5y",
      interval="1mo", auto_adjust=True</span>) indirir; boş seri, <span class="mono">n &lt; 3</span> veya pozitif
      olmayan fiyat durumlarında istisna fırlatarak yakalar ve 36 aylık yerel referans seriyi uyarı etiketiyle döndürür [4, 5].</li>
    <li><strong>Katman 3 — Stokastik Hesap Motoru (<span class="mono">simulation_engine.py</span>):</strong> Arayüzden
      tamamen bağımsız, saf NumPy tabanlı simülasyon ve optimizasyon çekirdeğidir [6]. CRN senaryo üretimi, dinamik
      <span class="mono">Q</span> ızgarası, vektörize maliyet matrisi, <span class="mono">np.partition</span> CVaR ve beş
      seviyeli teslimat stresi modüllerini barındırır.</li>
    <li><strong>Katman 4 — Doğrulama ve Test (<span class="mono">test_project.py</span>, <span class="mono">test_app.py</span>):</strong>
      Sayısal doğruluğu skaler referanslarla karşılaştıran birim testler ile Streamlit <span class="mono">AppTest</span>
      tabanlı kullanıcı akışı ve state sıfırlama testlerini içerir.</li>
  </ul>

  <h2 id="sec-3-2">3.2 Sayısal Mühendislik ve Algoritmik Kararlar</h2>
  <p>
    Simülasyon motorunda hesaplama doğruluğunu ve hızını aynı anda garanti eden beş temel mühendislik tekniği
    uygulanmıştır:
  </p>
  <ol>
    <li><strong>Ortak Rastgele Sayılar (CRN, <span class="mono">seed={meta['default_seed']}</span>):</strong> Tüm aday sipariş miktarları
      <span class="mono">Q ∈ G</span> aynı <span class="mono">(D, ε, U<sub>L</sub>)</span> örneklemi üzerinde
      değerlendirilir. Normal ve Student-t karşılaştırmasında Gaussian yenilikler ortaktır; Student-t örnekleri
      bağımsız ki-kare ölçeklemesiyle üretilir. Bu eşleştirme karşılaştırma gürültüsünü azaltır [9].</li>
    <li><strong>Vektörize NumPy Broadcasting:</strong> <span class="mono">(N, 1)</span> boyutlu senaryo vektörleri ile
      <span class="mono">(1, |G|)</span> boyutlu sipariş vektörü tek bir C-hızında matris işlemine dönüştürülerek
      <span class="mono">N × |G|</span> maliyet matrisi Python döngüsü olmaksızın üretilir.</li>
    <li><strong><span class="mono">O(N)</span> Karmaşıklıklı <span class="mono">np.partition</span> ile CVaR:</strong>
      Denklem (7)’deki en kötü %5 kuyruğun ortalamasını bulmak için tam sıralama (<span class="mono">np.sort</span>,
      <span class="mono">O(N log N)</span>) yerine kısmi seçim algoritması (<span class="mono">np.partition</span>,
      ortalama <span class="mono">O(N)</span>) kullanılmış ve bellek/süre verimliliği artırılmıştır.</li>
    <li><strong>Ters-CDF Poisson Dönüşümü:</strong> Teslimat stresi analizinde her <span class="mono">λ<sub>L</sub></span>
      düzeyi için yeni rastgele sayı üretmek yerine tek bir ortak <span class="mono">U<sub>L</sub> ~ Uniform(0,1)</span>
      dizisi kümülatif Poisson olasılıklarına <span class="mono">np.searchsorted</span> ile eşlenerek gerçek CRN
      monotonluğu korunmuştur.</li>
    <li><strong>Dinamik <span class="mono">build_quantity_grid</span> ve Deterministik State Yönetimi:</strong>
      Sabit bir ızgara (örneğin 1–2.000) yüksek talep veya uzun teslimat senaryolarında optimum noktayı sınırda bırakır
      veya <span class="mono">Q = 1</span>’de eksen ezilmesine yol açar. Dinamik ızgara,
      <span class="mono">max(2.000; 2,5·EOQ; 2,5·μ<sub>D</sub>·λ<sub>L</sub>/30)</span> üst sınırına kadar alt bölgede
      logaritmik (<span class="mono">geomspace</span>, 50 nokta), üst bölgede doğrusal (<span class="mono">linspace</span>,
      51 nokta) olmak üzere 80–120 aday nokta üretir. Arayüzde ise her hazır senaryo değişiminde önce tüm parametreler
      <span class="mono">BASE_DEFAULTS</span> sözlüğüne sıfırlanır, ardından yalnızca seçili senaryoya özgü alanlar
      üzerine yazılır; böylece “Kriz”den “Baz”a veya “Riskten Kaçınan Yönetim”e geçişte parametre sızıntısı önlenir.</li>
  </ol>

  <div class="table-wrap" id="tab-2">
    <div class="table-caption">Tablo 2: Model parametreleri ve üç hazır senaryo tanımı (<span class="mono">BASE_DEFAULTS</span>)</div>
    <table class="data-table">
      <thead>
        <tr>
          <th style="width:28%;">Parametre</th>
          <th style="width:24%;" class="tc">Baz Piyasa Senaryosu</th>
          <th style="width:24%;" class="tc">Kriz / Kalın Kuyruk</th>
          <th style="width:24%;" class="tc">Riskten Kaçınan Yönetim</th>
        </tr>
      </thead>
      <tbody>
        <tr><td>Birim fiyat <span class="mono">P₀</span> (USD/ton)</td><td class="tc">{tr_usd(base['params']['base_price'], 2)}</td><td class="tc">{tr_usd(crisis['params']['base_price'], 2)}</td><td class="tc">{tr_usd(ra['params']['base_price'], 2)}</td></tr>
        <tr><td>Aylık talep <span class="mono">μ<sub>D</sub></span> (ton)</td><td class="tc">{base['params']['mean_demand']}</td><td class="tc">{crisis['params']['mean_demand']}</td><td class="tc">{ra['params']['mean_demand']}</td></tr>
        <tr><td>Talep std. sapması <span class="mono">σ<sub>D</sub></span> (ton)</td><td class="tc">{base['params']['demand_sigma']}</td><td class="tc">{crisis['params']['demand_sigma']}</td><td class="tc">{ra['params']['demand_sigma']}</td></tr>
        <tr><td>Aylık ort. fiyat değişimi <span class="mono">μ<sub>i</sub></span></td><td class="tc">{tr_num(base['params']['mean_inflation'], 5)}</td><td class="tc">{tr_num(crisis['params']['mean_inflation'], 5)}</td><td class="tc">{tr_num(ra['params']['mean_inflation'], 5)}</td></tr>
        <tr><td>Fiyat oynaklığı <span class="mono">σ<sub>i</sub></span></td><td class="tc">{tr_num(base['params']['inflation_sigma'], 5)}</td><td class="tc">{tr_num(crisis['params']['inflation_sigma'], 3)}</td><td class="tc">{tr_num(ra['params']['inflation_sigma'], 5)}</td></tr>
        <tr><td>Sabit sipariş / Elde tutma (<span class="mono">K / h</span>)</td><td class="tc">{tr_usd(base['params']['fixed_cost'])} / {tr_usd(base['params']['holding_cost'])}</td><td class="tc">{tr_usd(crisis['params']['fixed_cost'])} / {tr_usd(crisis['params']['holding_cost'])}</td><td class="tc">{tr_usd(ra['params']['fixed_cost'])} / {tr_usd(ra['params']['holding_cost'])}</td></tr>
        <tr><td>Ort. teslimat süresi <span class="mono">λ<sub>L</sub></span> (gün)</td><td class="tc">{base['params']['mean_lead']}</td><td class="tc">{crisis['params']['mean_lead']}</td><td class="tc">{ra['params']['mean_lead']}</td></tr>
        <tr><td>Stoksuzluk cezası <span class="mono">c<sub>s</sub></span> (USD/ton)</td><td class="tc">${base['params']['stockout_penalty']}</td><td class="tc">${crisis['params']['stockout_penalty']}</td><td class="tc">${ra['params']['stockout_penalty']}</td></tr>
        <tr><td>Riskten kaçınma <span class="mono">α</span></td><td class="tc">{tr_num(base['params']['risk_aversion'], 2)}</td><td class="tc">{tr_num(crisis['params']['risk_aversion'], 2)}</td><td class="tc">{tr_num(ra['params']['risk_aversion'], 2)}</td></tr>
        <tr><td>Enflasyon dağılımı</td><td class="tc">{base['params']['inflation_distribution']}</td><td class="tc">{crisis['params']['inflation_distribution']} (df=5)</td><td class="tc">{ra['params']['inflation_distribution']}</td></tr>
        <tr><td>Simülasyon sayısı / Tohum</td><td class="tc">{tr_num(base['params']['scenario_count'])} / seed={meta['default_seed']}</td><td class="tc">{tr_num(crisis['params']['scenario_count'])} / seed={meta['default_seed']}</td><td class="tc">{tr_num(ra['params']['scenario_count'])} / seed={meta['default_seed']}</td></tr>
      </tbody>
    </table>
  </div>

  <h2 id="sec-3-3">3.3 Birim/Arayüz Doğrulaması ve Çalışma Süresi Ölçümü</h2>
  <p>
    Geliştirilen sistemin sayısal ve arayüz güvenilirliği <span class="mono">pytest -v</span> komutuyla doğrulanmıştır.
    Tablo 3’te görüldüğü üzere toplam <strong>{pt['total']} testin tamamı</strong> ({test_proj_cnt} çekirdek motor testi
    ve {test_app_cnt} Streamlit <span class="mono">AppTest</span> arayüz testi) hatasız geçmiştir. Çalışma süresi
    performansını ölçmek amacıyla <span class="mono">N = {tr_num(base['params']['scenario_count'])}</span> senaryo için 1 ısınma (<em>warm-up</em>) turunun
    ardından tam simülasyon ve beş seviyeli teslimat stresi analizi 5 kez arka arkaya çalıştırılmıştır. Ortalama
    çalışma süresi <strong>{tr_num(bench['mean_ms'], 2)} ms</strong> (standart sapma: {tr_num(bench['std_ms'], 2)} ms;
    min–maks: {tr_num(bench['min_ms'], 2)}–{tr_num(bench['max_ms'], 2)} ms) olarak ölçülmüştür. Bu değer, web arayüzünde
    anlık ve akıcı kullanıcı deneyimi için fazlasıyla yeterlidir.
  </p>

  <div class="table-wrap" id="tab-3">
    <div class="table-caption">Tablo 3: Otomatik doğrulama testleri (<span class="mono">pytest -v</span>) ve çalışma süresi özeti</div>
    <table class="data-table">
      <thead>
        <tr>
          <th style="width:28%;">Doğrulama Kategorisi</th>
          <th style="width:42%;">Kapsanan Kritik Kontroller</th>
          <th style="width:15%;" class="tc">Test / Ölçüm</th>
          <th style="width:15%;" class="tc">Sonuç</th>
        </tr>
      </thead>
      <tbody>
        <tr>
          <td><strong>Sayısal Motor (<span class="mono">test_project.py</span>)</strong></td>
          <td>CRN tekrarlanabilirlik, Student-t birim varyans, skaler vs. vektörize maliyet ve <span class="mono">np.partition</span> CVaR eşitliği, dinamik ızgara, sınır koşulları (<span class="mono">σ=0, λ=0, α=1</span>), fallback etiketleme, geçersiz girdi reddi</td>
          <td class="tc">{test_proj_cnt} test</td>
          <td class="tc"><span class="badge-done">{test_proj_cnt}/{test_proj_cnt} Geçti</span></td>
        </tr>
        <tr>
          <td><strong>Arayüz &amp; State (<span class="mono">test_app.py</span>)</strong></td>
          <td>İstisnasız açılış, kontrol varlığı, 6 KPI sırası ve kesilmeme, senaryo ön ayar geçişleri, Kriz → Baz ve Kriz → Riskten Kaçınan sıfırlama, veri modu değişimi ve piyasa sıfırlama</td>
          <td class="tc">{test_app_cnt} test</td>
          <td class="tc"><span class="badge-done">{test_app_cnt}/{test_app_cnt} Geçti</span></td>
        </tr>
        <tr>
          <td><strong>Toplam <span class="mono">pytest -v</span></strong></td>
          <td><span class="mono">Python {meta['python_version']}</span> · <span class="mono">seed={meta['default_seed']}</span> · tam suite</td>
          <td class="tc">{pt['total']} test</td>
          <td class="tc"><span class="badge-done">{pt['passed']}/{pt['total']} Geçti</span></td>
        </tr>
        <tr>
          <td><strong>Çalışma Süresi (Benchmark)</strong></td>
          <td><span class="mono">N = {tr_num(bench['n_scenarios'])}</span> optimizasyon + 5 seviyeli teslimat stresi (1 warm-up + {bench['timed_runs']} tekrar)</td>
          <td class="tc">{tr_num(bench['mean_ms'], 2)} ms</td>
          <td class="tc"><span class="badge-done">±{tr_num(bench['std_ms'], 2)} ms</span></td>
        </tr>
      </tbody>
    </table>
  </div>
</section>

<!-- ==================== BÖLÜM 4: DENEYSEL BULGULAR ==================== -->
<section class="page-break">
  <h1 id="sec-4">4. Deneysel Bulgular ve Senaryo Analizi</h1>

  <h2 id="sec-4-1">4.1 Piyasa Verisi ve Üç Hazır Senaryonun Karşılaştırılması</h2>
  <p>
    Bu oturumdaki deney çalıştırmasında (<span class="mono">{meta['run_date_tr']}</span>) {mode_desc} kullanılmıştır.
    Şekil 2’de sunulan {mkt['n_obs']} aylık seride fiyatlar {tr_usd(mkt['min_price'])}/ton ile
    {tr_usd(mkt['max_price'])}/ton arasında dalgalanmış; ortalama fiyat {tr_usd(mkt['mean_price'], 2)}/ton, son fiyat
    {tr_usd(mkt['last_price'], 2)}/ton, ortalama aylık getiri <span class="mono">μ<sub>i</sub> = {tr_num(mkt['mean_return'], 5)}</span>
    ve aylık oynaklık <span class="mono">σ<sub>i</sub> = {tr_num(mkt['volatility'], 5)}</span> olarak hesaplanmıştır.
  </p>

  {fig_block(fig2_svg, "Şekil 2: Tarihsel aylık alüminyum fiyat serisi (USD/ton) ve ortalama çizgisi", "fig-2")}

  <p>
    Tablo 4, aynı veri seti ve ortak rastgele sayılar (<span class="mono">N = {tr_num(base['params']['scenario_count'])}, seed = {meta['default_seed']}</span>) altında üç hazır
    senaryonun optimizasyon ve kuyruk riski sonuçlarını özetlemektedir. Tüm senaryolarda klasik EOQ değeri
    Denklem (1) uyarınca <strong>{tr_num(base['eoq'], 2)} ton</strong> olup stokastik teslimat süresi ve stoksuzluk
    cezası nedeniyle optimal kararın belirgin biçimde altında kalmaktadır.
  </p>

  <div class="table-wrap" id="tab-4">
    <div class="table-caption">Tablo 4: Üç hazır senaryonun optimizasyon ve kuyruk riski karşılaştırması (Veri: {mkt['mode_label']}, {meta['run_date_tr']})</div>
    <table class="data-table">
      <thead>
        <tr>
          <th style="width:24%;">Metrik</th>
          <th style="width:25%;" class="tr">Baz Piyasa Senaryosu</th>
          <th style="width:26%;" class="tr">Kriz / Kalın Kuyruk</th>
          <th style="width:25%;" class="tr">Riskten Kaçınan Yönetim</th>
        </tr>
      </thead>
      <tbody>
        <tr><td>Dağılım / Risk (<span class="mono">α</span>)</td><td class="tr">Normal / α = 0,00</td><td class="tr">Student-t / α = 0,00</td><td class="tr">Normal / α = 0,50</td></tr>
        <tr><td>Optimum Sipariş <span class="mono">Q*</span> (ton)</td><td class="tr"><strong>{tr_num(base['q_star'], 2)}</strong></td><td class="tr"><strong>{tr_num(crisis['q_star'], 2)}</strong></td><td class="tr"><strong>{tr_num(ra['q_star'], 2)}</strong></td></tr>
        <tr><td>Klasik EOQ (ton)</td><td class="tr">{tr_num(base['eoq'], 2)}</td><td class="tr">{tr_num(crisis['eoq'], 2)}</td><td class="tr">{tr_num(ra['eoq'], 2)}</td></tr>
        <tr><td>Beklenen Maliyet <span class="mono">E[TC(Q*)]</span></td><td class="tr">{tr_usd(base['minimum_expected_cost'], 2)}</td><td class="tr">{tr_usd(crisis['minimum_expected_cost'], 2)}</td><td class="tr">{tr_usd(ra['minimum_expected_cost'], 2)}</td></tr>
        <tr><td>Minimum Amaç <span class="mono">J(Q*)</span></td><td class="tr">{tr_usd(base['minimum_objective_value'], 2)}</td><td class="tr">{tr_usd(crisis['minimum_objective_value'], 2)}</td><td class="tr">{tr_usd(ra['minimum_objective_value'], 2)}</td></tr>
        <tr><td><span class="mono">VaR (%95)</span> (USD)</td><td class="tr">{tr_usd(base['var_95'], 2)}</td><td class="tr">{tr_usd(crisis['var_95'], 2)}</td><td class="tr">{tr_usd(ra['var_95'], 2)}</td></tr>
        <tr><td><span class="mono">CVaR (%95)</span> (USD)</td><td class="tr">{tr_usd(base['cvar_95'], 2)}</td><td class="tr">{tr_usd(crisis['cvar_95'], 2)}</td><td class="tr">{tr_usd(ra['cvar_95'], 2)}</td></tr>
        <tr><td>EOQ Farkı (USD / %)</td><td class="tr">{tr_usd(base['cost_gap'], 2)} ({tr_pct(base['cost_gap_pct'], 2)})</td><td class="tr">{tr_usd(crisis['cost_gap'], 2)} ({tr_pct(crisis['cost_gap_pct'], 2)})</td><td class="tr">{tr_usd(ra['cost_gap'], 2)} ({tr_pct(ra['cost_gap_pct'], 2)})</td></tr>
        <tr><td>Risk Primi (USD)</td><td class="tr">{tr_usd(base['risk_premium'], 2)}</td><td class="tr">{tr_usd(crisis['risk_premium'], 2)}</td><td class="tr">{tr_usd(ra['risk_premium'], 2)}</td></tr>
      </tbody>
    </table>
  </div>

  <h2 id="sec-4-2">4.2 Baz Piyasa, Kriz ve Riskten Kaçınan Yönetim Analizi</h2>
  <p>
    <strong>Baz Piyasa Senaryosu</strong> (Şekil 3), 15 günlük ortalama teslimat süresi ve normal fiyat şokları
    altında dışbükey (konveks) bir maliyet yüzeyi sergilemektedir. Stoksuzluk cezasından kaçınmak için optimum
    sipariş miktarı klasik EOQ’nun (%81 üzerinde) <strong>{tr_num(base['q_star'], 2)} ton</strong> düzeyinde oluşmuş
    ve klasik EOQ’ya kıyasla <strong>{tr_usd(base['cost_gap'], 2)} ({tr_pct(base['cost_gap_pct'], 2)})</strong>
    beklenen maliyet tasarrufu sağlamıştır. Histogramda sağa çarpık olmayan normal gövde etrafında
    <span class="mono">VaR<sub>95</sub> = {tr_usd(base['var_95'])}</span> ve
    <span class="mono">CVaR<sub>95</sub> = {tr_usd(base['cvar_95'])}</span> değerleri izlenmektedir.
  </p>
  {fig_block(fig3_svg, "Şekil 3: Baz Piyasa Senaryosu maliyet eğrisi ve risk dağılımı", "fig-3")}

  <p>
    <strong>Kriz / Kalın Kuyruk Senaryosu</strong> (Şekil 4), oynaklığın <span class="mono">σ<sub>i</sub> = 0,200</span>,
    talep sapmasının <span class="mono">σ<sub>D</sub> = 125 ton</span> ve ortalama teslimat süresinin
    <span class="mono">λ<sub>L</sub> = 45 gün</span> düzeyine çıktığı Student-t (<span class="mono">df = 5</span>)
    şok ortamını temsil etmektedir. Uzayan teslimat süresi nedeniyle optimum sipariş miktarı
    <strong>{tr_num(crisis['q_star'], 2)} ton</strong> seviyesine sıçramıştır. Bu noktada klasik EOQ politikasında
    ısrar etmek, <strong>{tr_usd(crisis['cost_gap'], 2)} ({tr_pct(crisis['cost_gap_pct'], 2)})</strong> ek beklenen
    maliyet kaybına yol açmaktadır. Kriz senaryosunda <span class="mono">CVaR<sub>95</sub></span>
    <strong>{tr_usd(crisis['cvar_95'], 2)}</strong>, Baz Piyasa farkı ise
    <strong>{tr_usd(crisis['cvar_95'] - base['cvar_95'], 2)}</strong> olarak ölçülmüştür. Bu karşılaştırmada
    oynaklık, talep sapması, teslimat süresi ve dağılım birlikte değiştiğinden fark tek başına Student-t etkisi
    olarak yorumlanmamalıdır.
  </p>
  {fig_block(fig4_svg, "Şekil 4: Kriz / Kalın Kuyruk Senaryosu maliyet eğrisi ve kalın kuyruk histogramı", "fig-4")}

  <p>
    <strong>Riskten Kaçınan Yönetim</strong> (Şekil 5), Baz Piyasa parametrelerini koruyarak yalnızca riskten kaçınma
    katsayısını <span class="mono">α = 0,50</span> düzeyine yükseltmektedir. Bu tercihle birlikte
    <span class="mono">J(Q)</span> eğrisi <span class="mono">E[TC(Q)]</span> eğrisinin belirgin şekilde üzerine
    çıkmış ve optimum sipariş miktarı {tr_num(base['q_star'], 2)} tondan
    <strong>{tr_num(ra['q_star'], 2)} tona</strong> (+{tr_num(ra['q_star'] - base['q_star'], 2)} ton güvenlik stoğu)
    kaymıştır. Yalnızca <strong>{tr_usd(ra['minimum_expected_cost'] - base['minimum_expected_cost'], 2)}</strong>
    ilave beklenen maliyet karşılığında en kötü %5 kuyruk riski (<span class="mono">CVaR<sub>95</sub></span>)
    <strong>{tr_usd(base['cvar_95'] - ra['cvar_95'], 2)}</strong> azaltılmıştır. Riskten kaçınmanın parasal bedelini
    gösteren risk primi <span class="mono">J(Q*) &minus; E[TC(Q*)] = {tr_usd(ra['risk_premium'], 2)}</span> olarak
    gerçekleşmiştir.
  </p>
  {fig_block(fig5_svg, "Şekil 5: Riskten Kaçınan Yönetim (α = 0,50) E[TC(Q)] ve J(Q) ayrışması", "fig-5")}

  <h2 id="sec-4-3">4.3 Teslimat Gecikmesi Stres Analizi</h2>
  <p>
    Tedarik zinciri kesintilerine karşı karar duyarlılığını ölçmek amacıyla Baz Piyasa’daki
    <span class="mono">λ<sub>L</sub> = 15 gün</span> etrafında beş seviyeli stres testi
    (<span class="mono">7,5 – 11,3 – 15,0 – 18,8 – 22,5 gün</span>) ortak uniform örneklemle yürütülmüştür.
    Şekil 6 ve Tablo 5’te görüldüğü üzere teslimat süresi 3 katına çıktığında optimum sipariş miktarı
    {tr_num(st['q_stars'][0], 2)} tondan <strong>{tr_num(st['q_stars'][-1], 2)} tona</strong> yükselmiş;
    aynı aralıkta beklenen maliyet <span class="mono">{tr_usd(st['expected_at_optimum'][0], 2)}</span>’den
    <span class="mono">{tr_usd(st['expected_at_optimum'][-1], 2)}</span>’ye ve kuyruk riski
    <span class="mono">CVaR<sub>95</sub></span> ise <span class="mono">{tr_usd(st['cvar_at_optimum'][0], 2)}</span>’den
    <span class="mono">{tr_usd(st['cvar_at_optimum'][-1], 2)}</span>’ye artmıştır. Monoton artan eğriler,
    CRN ters-CDF Poisson tasarımının sayısal gürültü üretmeden temiz duyarlılık sinyali verdiğini doğrulamaktadır.
  </p>

  {fig_block(fig6_svg, "Şekil 6: Beş seviyeli teslimat gecikmesi stres analizi ve çift eksenli Q*–CVaR grafiği", "fig-6")}

  <div class="table-wrap" id="tab-5">
    <div class="table-caption">Tablo 5: Beş seviyeli teslimat gecikmesi stres analizi sonuçları (Baz Piyasa, CRN, seed={meta['default_seed']})</div>
    <table class="data-table">
      <thead>
        <tr>
          <th class="tc" style="width:26%;">Ortalama Teslimat λ<sub>L</sub></th>
          <th class="tr" style="width:22%;">Optimum Q* (ton)</th>
          <th class="tr" style="width:26%;">Beklenen Maliyet E[TC(Q*)]</th>
          <th class="tr" style="width:26%;">CVaR %95 (USD)</th>
        </tr>
      </thead>
      <tbody>
        {stress_table_body}
      </tbody>
    </table>
  </div>

  <h2 id="sec-4-4">4.4 Canlı Web Uygulaması Arayüz Doğrulaması</h2>
  <p>
    Geliştirilen Karar Destek Sistemi, Streamlit Community Cloud üzerinde kamuya açık olarak yayınlanmıştır
    (<a href="{meta['live_url']}" style="color:#003B73;">{meta['live_url']}</a>). Şekil 7,
    <span class="mono">{meta['ui_screenshot_date']}</span> tarihinde alınmış <em>Riskten Kaçınan Yönetim</em>
    (<span class="mono">α = 0,50</span>) ekran görüntüsüdür. Görseldeki canlı fiyat ve KPI değerleri o anın
    görüntüsüne aittir; yerel deney sonuçlarıyla aynı veri çalıştırması değildir ve bugün için güncel değer
    iddiası taşımaz. Canlı fiyat değiştiğinde <span class="mono">α &gt; 0</span> için optimum miktar da değişebilir;
    Bölüm 2.4’teki fiyat değişmezliği yalnızca <span class="mono">α = 0</span> koşulunda geçerlidir.
  </p>

  {fig_block(f'<img src="{ui_live_uri}" alt="Canlı Streamlit DSS Görünümü" style="max-height:84mm;">',
             f"Şekil 7: Canlı Streamlit web uygulamasının {meta['ui_screenshot_date']} tarihli arşiv görüntüsü (Riskten Kaçınan Yönetim)",
             "fig-7")}
</section>

<!-- ==================== BÖLÜM 5: SONUÇLAR ==================== -->
<section class="page-break">
  <h1 id="sec-5" style="margin-top:0;">5. Sonuçlar, Kısıtlar ve Gelecek Çalışmalar</h1>

  <h2 id="sec-5-1" style="margin-top:7pt;">5.1 Genel Değerlendirme ve Uygulama Alanları</h2>
  <p>
    MAT 4902 kapsamında, MAT 4901’de kurulan tek dosyalı deterministik-teslimatlı MATLAB prototipi; dört katmanlı,
    otomatik testlerle doğrulanmış, canlı piyasa verisi ve güvenli fallback mekanizmasına sahip bir Python/Streamlit
    Karar Destek Sistemine dönüştürülmüştür. Sistemin öne çıkan mühendislik katkıları şunlardır:
  </p>
  <ul style="font-size:10.6pt; line-height:1.18;">
    <li><strong>Kuyruk riski duyarlı karar üretimi:</strong> Klasik EOQ’nun yalnızca sabit dengeye odaklanan yapısının
      ötesine geçilerek, Kriz / Kalın Kuyruk senaryosunda {tr_usd(crisis['cost_gap'], 2)} ({tr_pct(crisis['cost_gap_pct'], 2)})
      düzeyinde beklenen maliyet tasarrufu sağlayan dayanıklı sipariş politikası üretilmiştir.</li>
    <li><strong>Hızlı ve tekrarlanabilir sayısal motor:</strong> CRN (<span class="mono">seed={meta['default_seed']}</span>), vektörize
      NumPy hesaplaması ve <span class="mono">O(N)</span> <span class="mono">np.partition</span> CVaR sayesinde
      <span class="mono">N = {tr_num(base['params']['scenario_count'])}</span> simülasyon ve beş seviyeli stres analizi ortalama
      {tr_num(bench['mean_ms'], 2)} ms’de tamamlanmaktadır.</li>
    <li><strong>Yönetim ve saha uyumu:</strong> Tek tıkla çalışabilen üç hazır senaryo, UTF-8 BOM CSV ve TXT yönetici
      özeti dışa aktarımı sayesinde sistem; alüminyum dışında bakır, çelik, kimyasal hammadde ve enerji yoğun üretim
      tesislerinin satın alma birimlerinde doğrudan uyarlanabilir niteliktedir.</li>
  </ul>

  <h2 id="sec-5-2" style="margin-top:7pt;">5.2 Model Kısıtları ve Gelecek Çalışma Önerileri</h2>
  <p style="font-size:10.6pt; margin-bottom:4pt;">
    Model çıktılarının doğru yorumlanabilmesi için aşağıdaki varsayım ve kısıtların açıkça dikkate alınması
    gerekmektedir:
  </p>
  <ul style="font-size:10.5pt; line-height:1.16;">
    <li><strong>Tek ürün ve tek dönem yapısı:</strong> Mevcut formülasyon dönemler arası envanter devrini ve çoklu
      hammadde korelasyonlarını modellememektedir.</li>
    <li><strong><span class="mono">ALI=F</span> vadeli fiyat ile fiziki/yerel maliyet farkı:</strong> Kullanılan
      USD/ton vadeli kontrat fiyatı; LME nakit fiyatı, bölgesel teslim primleri (<em>premium</em>), gümrük, navlun
      ve kur riski (USD/TRY) bileşenlerini doğrudan içermez. Yerel referans seri kullanıldığında ise bu veri seti
      resmi LME/TÜİK fiyat serisi olarak yorumlanmamalıdır.</li>
    <li><strong>Sabit elde tutma maliyeti (<span class="mono">h</span>):</strong> Gerçekte finansman/sermaye maliyeti
      fiyatla birlikte değişmektedir; mevcut modelde <span class="mono">h</span> fiyat düzeyinden bağımsız sabit kabul
      edilmiştir.</li>
    <li><strong>Depo ve bütçe kısıtsızlığı:</strong> Arama uzayı kapasite, minimum sipariş miktarı (MOQ) veya işletme
      sermayesi tavanı gibi operasyonel kısıtlar içermemektedir.</li>
  </ul>
  <p style="font-size:10.5pt; line-height:1.16; margin-bottom:6pt;">
    Gelecek çalışmalarda öncelikli geliştirme eksenleri; (i) elde tutma maliyetinin fiyata bağlı dinamik
    <span class="mono">h(P<sub>t</sub>)</span> şeklinde modellenmesi, (ii) çok dönemli <span class="mono">(s, S)</span>
    veya <span class="mono">(r, Q)</span> envanter politikalarına geçiş, (iii) depo/bütçe kısıtlı çoklu hammadde
    portföylerinde genetik algoritma (GA) veya parçacık sürü optimizasyonu (PSO) kullanımı, (iv) LME ve TCMB EVDS
    üzerinden kur entegrasyonu ve (v) MAT 4901 Bölüm 5.1’de de önerilen makine öğrenmesi/LSTM tabanlı dinamik
    <span class="mono">(μ, σ)</span> parametre tahminidir.
  </p>

  <h1 id="sec-6" style="margin:8pt 0 5pt 0;">6. Kaynaklar</h1>
  <div class="ref-item">[1] Hillier, F. S., &amp; Lieberman, G. J. (2021). <em>Introduction to Operations Research</em> (11th ed.). McGraw-Hill Education.</div>
  <div class="ref-item">[2] Law, A. M. (2015). <em>Simulation Modeling and Analysis</em> (5th ed.). McGraw-Hill Education.</div>
  <div class="ref-item">[3] Bahar, E. (2026). <em>Belirsizlik ve Enflasyon Altında Maliyet Minimizasyonu: Monte Carlo Simülasyonu Uygulaması</em> [MAT 4901 Tasarım Projesi I Raporu]. İstanbul Teknik Üniversitesi, Matematik Mühendisliği Bölümü.</div>
  <div class="ref-item">[4] Yahoo Finance. (2026). <em>Aluminum Futures (ALI=F) — Historical Monthly Market Data</em>. https://finance.yahoo.com/quote/ALI=F (Son erişim tarihi: {meta['run_date_tr']}).</div>
  <div class="ref-item">[5] Aroussi, R. (2026). <em>yfinance: Download market data from Yahoo! Finance API</em>. https://github.com/ranaroussi/yfinance (Son erişim tarihi: {meta['run_date_tr']}).</div>
  <div class="ref-item">[6] Harris, C. R., et al. (2020). Array programming with NumPy. <em>Nature</em>, 585, 357–362. https://numpy.org/doc/stable/ (Son erişim tarihi: {meta['run_date_tr']}).</div>
  <div class="ref-item">[7] Rockafellar, R. T., &amp; Uryasev, S. (2000). Optimization of conditional value-at-risk. <em>Journal of Risk</em>, 2(3), 21–41.</div>
  <div class="ref-item">[8] Streamlit Inc. (2026). <em>Streamlit Documentation (st.cache_data &amp; AppTest API Reference)</em>. https://docs.streamlit.io/ (Son erişim tarihi: {meta['run_date_tr']}).</div>
  <div class="ref-item">[9] Ross, S. M. (2022). <em>Simulation</em> (6th ed.). Academic Press.</div>
</section>

<!-- ==================== EK-1 ==================== -->
<section class="page-break">
  <h1 id="sec-ek1">EK-1: Çekirdek Algoritma Özeti ve Erişim Bilgileri</h1>
  <p>
    Rapor hacmini korumak amacıyla tüm kaynak kodların tam metni yerine <span class="mono">simulation_engine.py</span>
    içindeki üç kritik hesaplama çekirdeği aşağıda özetlenmiştir. Projenin çalışan web arayüzüne ve tam dosya yapısına
    aşağıdaki QR kod ve bağlantı üzerinden erişilebilir.
  </p>

  <h3>1. Ortak Rastgele Sayılar (CRN) ve Varyans Normalize Student-t Şoku</h3>
    <pre class="code-box">demand_seed, inflation_seed, lead_seed, student_scale_seed = np.random.SeedSequence(seed).spawn(4)
  demand_rng = np.random.default_rng(demand_seed)
  inflation_rng = np.random.default_rng(inflation_seed)
  lead_rng = np.random.default_rng(lead_seed)
  normal_inflation_shock = inflation_rng.standard_normal(n_scenarios)
  if distribution == "Student-t Dağılımı":
    scale_rng = np.random.default_rng(student_scale_seed)
    chi_square = scale_rng.chisquare(STUDENT_T_DF, n_scenarios)
    inflation_shock = (
      normal_inflation_shock
      / np.sqrt(chi_square / STUDENT_T_DF)
      * np.sqrt((STUDENT_T_DF - 2) / STUDENT_T_DF)
    )
  else:
    inflation_shock = normal_inflation_shock</pre>

  <h3>2. Vektörize Broadcasting Maliyet Matrisi</h3>
  <pre class="code-box">demand = demand[:, None]
lead_days = lead_days[:, None]
inflation = np.maximum(-0.95, mean_inflation + sigma_inflation * inflation_shock)[:, None]
q = quantities[None, :]
purchase_cost = base_price * (1.0 + inflation) * demand
holding = holding_cost * q / 2.0
ordering = fixed_order_cost * demand / q
shortage = np.maximum(0.0, demand * (lead_days / 30.0) - q)
total_cost = purchase_cost + holding + ordering + stockout_penalty * shortage</pre>

  <h3>3. O(N) Karmaşıklıklı np.partition ile CVaR (%95)</h3>
  <pre class="code-box">def _cvar_95_by_quantity(cost_matrix: np.ndarray) -> np.ndarray:
    tail_count = max(1, int(np.ceil(0.05 * cost_matrix.shape[0])))
    tail_start = cost_matrix.shape[0] - tail_count
    worst_costs = np.partition(cost_matrix, tail_start, axis=0)[tail_start:, :]
    return worst_costs.mean(axis=0)</pre>

  <div class="qr-box">
    <img src="{qr_uri}" alt="Canlı DSS QR Kodu">
    <div>
      <div style="font-weight:700; color:#003B73; font-size:11pt; margin-bottom:2pt;">Canlı Karar Destek Sistemi ve Yeniden Üretilebilirlik</div>
      <div style="font-size:9.8pt; color:#2C3E50; line-height:1.35;">
        <strong>Canlı Web Adresi:</strong> <a href="{meta['live_url']}" style="color:#176B67;">{meta['live_url']}</a><br>
        <strong>Yerel Çalıştırma:</strong> <span class="mono">streamlit run app.py</span> · <strong>Doğrulama:</strong> <span class="mono">pytest -v</span> ({pt['passed']}/{pt['total']} geçti)<br>
        <strong>Sabit Çekirdek Dosyaları:</strong> <span class="mono">app.py</span>, <span class="mono">data_loader.py</span>, <span class="mono">simulation_engine.py</span>, <span class="mono">test_project.py</span>, <span class="mono">test_app.py</span>
      </div>
    </div>
  </div>
</section>

</body>
</html>
"""


def render_pdf(html_path: Path, pdf_path: Path) -> None:
    browser = find_browser()
    cmd = [
        str(browser),
        "--headless=new",
        "--disable-gpu",
        "--no-pdf-header-footer",
        "--allow-file-access-from-files",
        f"--print-to-pdf={pdf_path}",
        html_path.resolve().as_uri(),
    ]
    res = subprocess.run(cmd, capture_output=True, text=True, timeout=60)
    if res.returncode != 0 or not pdf_path.exists():
        raise RuntimeError(f"PDF üretimi başarısız: {res.stderr}")


def find_page_numbers(pdf_path: Path) -> tuple[dict[str, int], int]:
    reader = PdfReader(str(pdf_path))
    total = len(reader.pages)
    # Use clean substring markers unique to body content
    markers: dict[str, list[str]] = {
        "lof": ["Şekiller Tablosu"],
        "lot": ["Tablolar Listesi"],
        "sec-1": ["1. Giriş"],
        "sec-1-1": ["1.1 Problem Tanımı ve Motivasyon"],
        "sec-1-2": ["1.2 MAT 4901"],
        "sec-1-3": ["1.3 Veri Özeti, Yöntem ve Rapor Akışı"],
        "sec-2": ["2. Kuramsal Çerçeve ve Matematiksel Model"],
        "sec-2-1": ["2.1 Klasik EOQ Yaklaşımı ve Stokastik Değişkenler"],
        "sec-2-2": ["2.2 Toplam Maliyet Fonksiyonu ve Risk Ölçütleri"],
        "sec-2-3": ["2.3 Mean–CVaR Amaç Fonksiyonu ve Karşılaştırma Metrikleri"],
        "sec-2-4": ["2.4 Analitik Değişmezlik:"],
        "sec-3": ["3. Sistem Mimarisi, Veri Hattı ve Doğrulama"],
        "sec-3-1": ["3.1 Dört Katmanlı Mimari ve Güvenli Fallback Akışı"],
        "sec-3-2": ["3.2 Sayısal Mühendislik ve Algoritmik Kararlar"],
        "sec-3-3": ["3.3 Birim/Arayüz Doğrulaması ve Çalışma Süresi Ölçümü"],
        "sec-4": ["4. Deneysel Bulgular ve Senaryo Analizi"],
        "sec-4-1": ["4.1 Piyasa Verisi ve Üç Hazır Senaryonun Karşılaştırılması"],
        "sec-4-2": ["4.2 Baz Piyasa, Kriz ve Riskten Kaçınan Yönetim Analizi"],
        "sec-4-3": ["4.3 Teslimat Gecikmesi Stres Analizi"],
        "sec-4-4": ["4.4 Canlı Web Uygulaması Arayüz Doğrulaması"],
        "sec-5": ["5. Sonuçlar, Kısıtlar ve Gelecek Çalışmalar"],
        "sec-5-1": ["5.1 Genel Değerlendirme ve Uygulama Alanları"],
        "sec-5-2": ["5.2 Model Kısıtları ve Gelecek Çalışma Önerileri"],
        "sec-6": ["6. Kaynaklar"],
        "sec-ek1": ["EK-1: Çekirdek Algoritma Özeti"],
        "fig-1": ["Şekil 1: Dört katmanlı"],
        "fig-2": ["Şekil 2: Tarihsel aylık"],
        "fig-3": ["Şekil 3: Baz Piyasa"],
        "fig-4": ["Şekil 4: Kriz / Kalın"],
        "fig-5": ["Şekil 5: Riskten Kaçınan"],
        "fig-6": ["Şekil 6: Beş seviyeli"],
        "fig-7": ["Şekil 7: Canlı Streamlit web uygulamasının"],
        "tab-1": ["Tablo 1: MAT 4901"],
        "tab-2": ["Tablo 2: Model parametreleri"],
        "tab-3": ["Tablo 3: Otomatik doğrulama"],
        "tab-4": ["Tablo 4: Üç hazır senaryonun"],
        "tab-5": ["Tablo 5: Beş seviyeli teslimat"],
    }

    found: dict[str, int] = {}
    # Start scanning from page 3 (0-indexed: 2) for lof/lot, and page 4 (0-indexed: 3) for sections/figs/tabs
    for idx, page in enumerate(reader.pages):
        txt = re.sub(r"\s+", " ", page.extract_text() or "")
        pnum = idx + 1
        for key, pats in markers.items():
            if key in found:
                continue
            if key in ("lof", "lot") and pnum < 3:
                continue
            if key not in ("lof", "lot") and pnum < 4:
                continue
            if all(pat in txt for pat in pats):
                found[key] = pnum
    return found, total


def main() -> None:
    data = json.loads((BUILD_DIR / "results.json").read_text(encoding="utf-8"))
    html_path = BUILD_DIR / "report.html"
    pdf_path = OUT_DIR / "MAT4902_Efe_Bahar_Tasarim_Raporu.pdf"

    # Pass 1: discover exact page numbers
    html_path.write_text(build_html(data, toc_pages=None), encoding="utf-8")
    render_pdf(html_path, pdf_path)
    pages_map, total_pages = find_page_numbers(pdf_path)

    # Pass 2: rebuild with exact real page numbers in TOC / LOF / LOT
    html_path.write_text(build_html(data, toc_pages=pages_map, total_pages=total_pages), encoding="utf-8")
    render_pdf(html_path, pdf_path)
    pages_map_2, total_pages_2 = find_page_numbers(pdf_path)

    mismatches = {k: (pages_map.get(k), pages_map_2.get(k)) for k in pages_map if pages_map.get(k) != pages_map_2.get(k)}
    print(f"Report built: {pdf_path} ({total_pages_2} pages)")
    print(f"Mapped keys: {len(pages_map_2)} | Mismatches after pass 2: {len(mismatches)}")
    if mismatches:
        print("Mismatches:", mismatches)


if __name__ == "__main__":
    main()
