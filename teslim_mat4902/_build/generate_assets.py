"""MAT 4902 - Vektorel SVG grafikler, mimari diyagram ve gercek QR kod uretimi.

Tum sayisal veriler YALNIZCA teslim_mat4902/_build/results.json dosyasindan okunur.
Kurumsal renk paleti:
  ITU Laciverti: #003B73
  Zumrut Yesili: #176B67
  Koyu Gri:      #2C3E50
  Vurgu Kirmizi: #B83A2D
  Hardal:        #C9821E
"""

from __future__ import annotations

import json
import math
import sys
from html import escape
from pathlib import Path

BUILD_DIR = Path(__file__).resolve().parent
PYLIBS = BUILD_DIR / "_pylibs"
if PYLIBS.exists():
    sys.path.insert(0, str(PYLIBS))

import qrcode  # noqa: E402

C_NAVY = "#003B73"
C_TEAL = "#176B67"
C_DARK = "#2C3E50"
C_RED = "#B83A2D"
C_GOLD = "#C9821E"
C_SLATE = "#476A91"
C_GRID = "#E2E8F0"
C_MUTED = "#64748B"
C_BG_LIGHT = "#F8FAFC"

FONT = "Calibri, 'Segoe UI', Arial, sans-serif"


def tr_num(val: float, dec: int = 0) -> str:
    s = f"{val:,.{dec}f}"
    return s.translate(str.maketrans({",": ".", ".": ","}))


def tr_usd(val: float, dec: int = 0) -> str:
    sign = "-" if val < 0 else ""
    return f"{sign}${tr_num(abs(val), dec)}"


def fmt_lead(v: float) -> str:
    """Format stress lead levels consistently: 7,5 · 11,25 · 15,0 · 18,75 · 22,5."""
    s = f"{v:.2f}"
    if s.endswith("0"):
        s = s[:-1]
    return s.replace(".", ",")


def nice_ticks(vmin: float, vmax: float, count: int = 5) -> list[float]:
    if vmax <= vmin:
        return [vmin]
    span = vmax - vmin
    raw_step = span / max(1, count - 1)
    mag = 10 ** math.floor(math.log10(raw_step))
    norm = raw_step / mag
    if norm <= 1.0:
        step = 1.0 * mag
    elif norm <= 2.0:
        step = 2.0 * mag
    elif norm <= 2.5:
        step = 2.5 * mag
    elif norm <= 5.0:
        step = 5.0 * mag
    else:
        step = 10.0 * mag
    start = math.floor(vmin / step) * step
    ticks = []
    val = start
    while val <= vmax + step * 0.01:
        if val >= vmin - step * 0.001:
            ticks.append(round(val, 8))
        val += step
    if not ticks:
        ticks = [vmin, vmax]
    return ticks


def generate_qr(url: str, out_path: Path) -> None:
    qr = qrcode.QRCode(
        version=None,
        error_correction=qrcode.constants.ERROR_CORRECT_M,
        box_size=10,
        border=2,
    )
    qr.add_data(url)
    qr.make(fit=True)
    img = qr.make_image(fill_color=C_NAVY, back_color="white")
    img.save(out_path)


def svg_header(w: int, h: int, bg: str = "#FFFFFF") -> list[str]:
    return [
        f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {w} {h}" width="{w}" height="{h}" '
        f'font-family="{FONT}">',
        f'<rect width="{w}" height="{h}" fill="{bg}"/>',
    ]


def build_fig1_architecture(out_path: Path, data: dict) -> None:
    """4 katmanli sistem mimarisi ve fallback akis diyagrami."""
    w, h = 920, 420
    s = svg_header(w, h)
    s.append(
        '<defs>'
        '<marker id="arr" viewBox="0 0 10 10" refX="9" refY="5" markerWidth="7" markerHeight="7" orient="auto-start-reverse">'
        f'<path d="M 0 1 L 10 5 L 0 9 z" fill="{C_DARK}"/></marker>'
        '<marker id="arr-red" viewBox="0 0 10 10" refX="9" refY="5" markerWidth="7" markerHeight="7" orient="auto-start-reverse">'
        f'<path d="M 0 1 L 10 5 L 0 9 z" fill="{C_RED}"/></marker>'
        '<marker id="arr-teal" viewBox="0 0 10 10" refX="9" refY="5" markerWidth="7" markerHeight="7" orient="auto-start-reverse">'
        f'<path d="M 0 1 L 10 5 L 0 9 z" fill="{C_TEAL}"/></marker>'
        '</defs>'
    )

    # Title band
    s.append(
        f'<text x="460" y="28" text-anchor="middle" font-size="16" font-weight="700" fill="{C_NAVY}">'
        'MAT 4902 Dört Katmanlı Sistem Mimarisi ve Veri Fallback Akışı</text>'
    )

    layers = [
        (30, 58, 195, 225, C_NAVY, "#EFF4FA", "KATMAN 1", "Arayüz &amp; Senaryo", "app.py", [
            "• 3 hazır senaryo ön ayarı",
            "• BASE_DEFAULTS state",
            "• 6 yönetici KPI kartı",
            "• Plotly interaktif grafik",
            "• CSV (UTF-8 BOM) / TXT",
            "• st.cache_data (1 saat)",
        ]),
        (255, 58, 195, 225, C_TEAL, "#EDF6F5", "KATMAN 2", "Piyasa Verisi Hattı", "data_loader.py", [
            "• Yahoo Finance (ALI=F)",
            "• 5 yıllık aylık kapanış",
            "• Getiri (μᵢ) ve oynaklık (σᵢ)",
            "• Geçerlilik doğrulama",
            "• Hata halinde uyarı etiketli geçiş",
            "• 36 ay yerel referans seri",
        ]),
        (480, 58, 195, 225, C_SLATE, "#F0F4F8", "KATMAN 3", "Stokastik Motor", "simulation_engine.py", [
            "• CRN: SeedSequence (3 akış)",
            "• Dinamik build_quantity_grid",
            "• Normal / Student-t (df=5)",
            "• Ters-CDF Poisson L",
            "• Broadcasting maliyet matrisi",
            "• O(N) np.partition CVaR",
        ]),
        (705, 58, 185, 225, C_GOLD, "#FDF7EC", "KATMAN 4", "Doğrulama &amp; Test", "test_project / test_app", [
            f"• pytest: {data['pytest'].get('passed', 24)}/{data['pytest'].get('total', 24)} geçti",
            "• CRN değişmezlik testi",
            "• MAT 4901 süreklilik testi",
            "• Sınır koşul testleri",
            "• AppTest UI akış testi",
            "• Deterministik state testi",
        ]),
    ]

    for x, y, bw, bh, color, fill, tag, title, fname, bullets in layers:
        s.append(f'<rect x="{x}" y="{y}" width="{bw}" height="{bh}" rx="8" fill="{fill}" stroke="{color}" stroke-width="2"/>')
        s.append(f'<rect x="{x}" y="{y}" width="{bw}" height="52" rx="7" fill="{color}"/>')
        s.append(f'<rect x="{x}" y="{y+40}" width="{bw}" height="12" fill="{color}"/>')
        s.append(f'<text x="{x+bw/2}" y="{y+18}" text-anchor="middle" font-size="10.5" font-weight="700" fill="#DCE8F5" letter-spacing="0.8">{tag}</text>')
        s.append(f'<text x="{x+bw/2}" y="{y+38}" text-anchor="middle" font-size="13.5" font-weight="700" fill="#FFFFFF">{title}</text>')
        s.append(f'<rect x="{x+14}" y="{y+62}" width="{bw-28}" height="22" rx="4" fill="#FFFFFF" stroke="{color}" stroke-width="0.9"/>')
        s.append(f'<text x="{x+bw/2}" y="{y+77}" text-anchor="middle" font-size="11" font-weight="700" fill="{color}">{fname}</text>')
        for idx, b in enumerate(bullets):
            s.append(f'<text x="{x+12}" y="{y+106 + idx*19}" font-size="11" fill="{C_DARK}">{b}</text>')

    # Arrows between layers
    s.append(f'<line x1="225" y1="150" x2="253" y2="150" stroke="{C_DARK}" stroke-width="2" marker-end="url(#arr)"/>')
    s.append(f'<line x1="450" y1="150" x2="478" y2="150" stroke="{C_DARK}" stroke-width="2" marker-end="url(#arr)"/>')
    s.append(f'<line x1="675" y1="150" x2="703" y2="150" stroke="{C_DARK}" stroke-width="2" marker-end="url(#arr)"/>')

    # Bottom Fallback Flow Box
    s.append(f'<rect x="30" y="306" width="860" height="102" rx="8" fill="{C_BG_LIGHT}" stroke="#CBD5E1" stroke-width="1.5"/>')
    s.append(f'<text x="48" y="326" font-size="12" font-weight="700" fill="{C_NAVY}">Veri Yükleme ve Güvenli Fallback Akışı (Kesintisiz Çalışma Garantisi)</text>')

    # Flow nodes
    nodes = [
        (48, 338, 175, 44, C_TEAL, "#FFFFFF", "1. Yahoo Finance API", "ALI=F aylık (period=5y)"),
        (268, 338, 165, 44, C_DARK, "#FFFFFF", "2. Doğrulama", "Boş / n<3 / P≤0 kontrolü"),
        (485, 338, 185, 44, C_TEAL, "#EDF6F5", "3A. Canlı Veri Modu", "Yeşil bildirim · Canlı P₀"),
        (705, 338, 170, 44, C_RED, "#FDF2F1", "3B. Yerel Referans", "36 ay · Uyarı etiketli"),
    ]
    for nx, ny, nw, nh, ncol, nfill, t1, t2 in nodes:
        s.append(f'<rect x="{nx}" y="{ny}" width="{nw}" height="{nh}" rx="6" fill="{nfill}" stroke="{ncol}" stroke-width="1.6"/>')
        s.append(f'<text x="{nx+nw/2}" y="{ny+18}" text-anchor="middle" font-size="11" font-weight="700" fill="{ncol}">{t1}</text>')
        s.append(f'<text x="{nx+nw/2}" y="{ny+34}" text-anchor="middle" font-size="10" fill="{C_DARK}">{t2}</text>')

    s.append(f'<line x1="223" y1="360" x2="266" y2="360" stroke="{C_DARK}" stroke-width="1.8" marker-end="url(#arr)"/>')
    s.append(f'<line x1="433" y1="352" x2="483" y2="352" stroke="{C_TEAL}" stroke-width="1.8" marker-end="url(#arr-teal)"/>')
    s.append(f'<text x="458" y="347" text-anchor="middle" font-size="9.5" font-weight="700" fill="{C_TEAL}">OK</text>')
    s.append(f'<path d="M 350 382 L 350 398 L 790 398 L 790 385" fill="none" stroke="{C_RED}" stroke-width="1.5" stroke-dasharray="4,3" marker-end="url(#arr-red)"/>')
    s.append(f'<rect x="444" y="388" width="252" height="14" rx="2" fill="{C_BG_LIGHT}"/>')
    s.append(f'<text x="570" y="398.5" text-anchor="middle" font-size="9.2" font-weight="700" fill="{C_RED}">Ağ / SSL / veri hatası durumunda otomatik fallback</text>')

    s.append('</svg>')
    out_path.write_text("\n".join(s), encoding="utf-8")


def build_fig2_market_series(out_path: Path, data: dict) -> None:
    """Tarihsel aylik USD/ton serisi ve ortalama cizgisi."""
    mkt = data["market"]
    dates = mkt["dates"]
    prices = mkt["prices"]
    avg = mkt["mean_price"]
    n = len(prices)

    w, h = 860, 355
    ml, mr, mt, mb = 78, 30, 52, 62
    pw, ph = w - ml - mr, h - mt - mb

    pmin = math.floor(min(prices) / 200.0) * 200.0 - 100.0
    pmax = math.ceil(max(prices) / 200.0) * 200.0 + 100.0
    yticks = nice_ticks(pmin, pmax, 6)

    def sx(i: int) -> float:
        return ml + (i / max(1, n - 1)) * pw

    def sy(v: float) -> float:
        return mt + ph - ((v - pmin) / (pmax - pmin)) * ph

    s = svg_header(w, h)
    mode_tag = "Canlı ALI=F (COMEX)" if mkt["is_live"] else "Yerel 36 Aylık Referans Seri (Resmi LME/TÜİK Değildir)"
    s.append(f'<text x="{w/2}" y="23" text-anchor="middle" font-size="14.5" font-weight="700" fill="{C_NAVY}">Tarihsel Aylık Alüminyum Fiyat Serisi (USD/ton)</text>')
    s.append(f'<text x="{w/2}" y="40" text-anchor="middle" font-size="11" fill="{C_MUTED}">Kaynak: {escape(mode_tag)} · {dates[0]} – {dates[-1]} (n={n} gözlem)</text>')

    # Grid & Y ticks
    for tv in yticks:
        yy = sy(tv)
        s.append(f'<line x1="{ml}" y1="{yy:.1f}" x2="{ml+pw}" y2="{yy:.1f}" stroke="{C_GRID}" stroke-width="1"/>')
        s.append(f'<text x="{ml-8}" y="{yy+4:.1f}" text-anchor="end" font-size="10.5" fill="{C_DARK}">${tr_num(tv, 0)}</text>')

    # Area fill under line
    pts = [f"{sx(i):.1f},{sy(prices[i]):.1f}" for i in range(n)]
    area_d = f"M {sx(0):.1f},{sy(pmin):.1f} L " + " L ".join(pts) + f" L {sx(n-1):.1f},{sy(pmin):.1f} Z"
    s.append(f'<path d="{area_d}" fill="{C_TEAL}" opacity="0.10"/>')

    # Average dashed line
    ay = sy(avg)
    s.append(f'<line x1="{ml}" y1="{ay:.1f}" x2="{ml+pw}" y2="{ay:.1f}" stroke="{C_GOLD}" stroke-width="2" stroke-dasharray="6,4"/>')
    # Place average label cleanly in top-right open region (never overlapping curve or 2024-06 point)
    avg_bx, avg_by = ml + pw - 186, mt + 8
    s.append(f'<rect x="{avg_bx:.1f}" y="{avg_by:.1f}" width="178" height="21" rx="3" fill="#FFFDF8" stroke="{C_GOLD}" stroke-width="1.0"/>')
    s.append(f'<line x1="{avg_bx+8:.1f}" y1="{avg_by+10.5:.1f}" x2="{avg_bx+26:.1f}" y2="{avg_by+10.5:.1f}" stroke="{C_GOLD}" stroke-width="2" stroke-dasharray="4,3"/>')
    s.append(f'<text x="{avg_bx+32:.1f}" y="{avg_by+14:.1f}" font-size="10" font-weight="700" fill="{C_GOLD}">Ortalama: {tr_usd(avg, 0)}/ton</text>')

    # Main series line & dots
    s.append(f'<polyline points="{" ".join(pts)}" fill="none" stroke="{C_TEAL}" stroke-width="2.6"/>')
    for i in range(n):
        col = C_RED if i == n - 1 else C_TEAL
        rad = 4.6 if i == n - 1 else 2.8
        s.append(f'<circle cx="{sx(i):.1f}" cy="{sy(prices[i]):.1f}" r="{rad}" fill="{col}" stroke="#FFFFFF" stroke-width="1"/>')

    # Annotate last price
    lx, ly = sx(n - 1), sy(prices[-1])
    s.append(f'<rect x="{lx-108:.1f}" y="{ly-30:.1f}" width="104" height="20" rx="4" fill="{C_RED}"/>')
    s.append(f'<text x="{lx-56:.1f}" y="{ly-16:.1f}" text-anchor="middle" font-size="10" font-weight="700" fill="#FFFFFF">Son: {tr_usd(prices[-1], 0)}/ton</text>')

    # Axes
    s.append(f'<line x1="{ml}" y1="{mt}" x2="{ml}" y2="{mt+ph}" stroke="{C_DARK}" stroke-width="1.4"/>')
    s.append(f'<line x1="{ml}" y1="{mt+ph}" x2="{ml+pw}" y2="{mt+ph}" stroke="{C_DARK}" stroke-width="1.4"/>')

    # X ticks (every ~5-6 months)
    step = max(1, round(n / 7))
    tick_indices = list(range(0, n, step))
    if tick_indices[-1] != n - 1 and (n - 1 - tick_indices[-1]) > 2:
        tick_indices.append(n - 1)
    for i in tick_indices:
        xx = sx(i)
        lbl = dates[i][:7]
        s.append(f'<line x1="{xx:.1f}" y1="{mt+ph}" x2="{xx:.1f}" y2="{mt+ph+5}" stroke="{C_DARK}" stroke-width="1"/>')
        s.append(f'<text x="{xx:.1f}" y="{mt+ph+20}" text-anchor="middle" font-size="10" fill="{C_DARK}">{lbl}</text>')

    # Axis titles
    s.append(f'<text x="{ml+pw/2}" y="{h-18}" text-anchor="middle" font-size="11.5" font-weight="700" fill="{C_DARK}">Tarih (Yıl-Ay)</text>')
    s.append(f'<text x="22" y="{mt+ph/2}" text-anchor="middle" font-size="11.5" font-weight="700" fill="{C_DARK}" transform="rotate(-90 22 {mt+ph/2})">Fiyat (USD/ton)</text>')

    # Summary pill
    summary_txt = f"Min: {tr_usd(mkt['min_price'])}  |  Maks: {tr_usd(mkt['max_price'])}  |  Ort. Aylık Getiri (μᵢ): {tr_num(mkt['mean_return']*100, 2)}%  |  Oynaklık (σᵢ): {tr_num(mkt['volatility']*100, 2)}%"
    s.append(f'<text x="{ml+pw/2}" y="{h-3}" text-anchor="middle" font-size="9.5" fill="{C_MUTED}">{summary_txt}</text>')

    s.append('</svg>')
    out_path.write_text("\n".join(s), encoding="utf-8")


def _draw_dual_scenario_fig(
    out_path: Path,
    sc: dict,
    title: str,
    subtitle: str,
    show_objective: bool = False,
) -> None:
    """Sol panel: konveks maliyet egrisi. Sag panel: Q* noktasinda maliyet risk histogrami."""
    w, h = 920, 355
    s = svg_header(w, h)
    s.append(f'<text x="{w/2}" y="22" text-anchor="middle" font-size="14.5" font-weight="700" fill="{C_NAVY}">{escape(title)}</text>')
    s.append(f'<text x="{w/2}" y="38" text-anchor="middle" font-size="10.8" fill="{C_MUTED}">{escape(subtitle)}</text>')

    # --- LEFT PANEL: Cost Curve ---
    ml, mr, mt, mb = 78, 22, 82, 56
    pw, ph = 370, h - mt - mb
    qs = sc["quantities"]
    ec = sc["expected_costs"]
    oc = sc["objective_costs"]
    q_star = sc["q_star"]
    eoq = sc["eoq"]
    j_star = sc["minimum_objective_value"]
    e_star = sc["minimum_expected_cost"]

    y_vals = list(ec) + (list(oc) if show_objective else [])
    # Clip extreme left edge spikes if any for visual clarity while still showing curve
    ymin_raw = min(y_vals)
    ymax_raw = max(y_vals)
    span_y = ymax_raw - ymin_raw
    ymin = ymin_raw - span_y * 0.08
    ymax = ymax_raw + span_y * 0.10
    qmin, qmax = min(qs), max(qs)

    def lx(v: float) -> float:
        return ml + ((v - qmin) / max(1e-9, qmax - qmin)) * pw

    def ly(v: float) -> float:
        return mt + ph - ((v - ymin) / max(1e-9, ymax - ymin)) * ph

    yticks = nice_ticks(ymin, ymax, 5)
    for tv in yticks:
        yy = ly(tv)
        s.append(f'<line x1="{ml}" y1="{yy:.1f}" x2="{ml+pw}" y2="{yy:.1f}" stroke="{C_GRID}" stroke-width="1"/>')
        lbl = f"${tr_num(tv/1e6, 2)}M" if tv >= 1e6 else f"${tr_num(tv/1e3, 0)}K"
        s.append(f'<text x="{ml-7}" y="{yy+4:.1f}" text-anchor="end" font-size="9.5" fill="{C_DARK}">{lbl}</text>')

    xticks = nice_ticks(qmin, qmax, 5)
    for tv in xticks:
        xx = lx(tv)
        s.append(f'<line x1="{xx:.1f}" y1="{mt}" x2="{xx:.1f}" y2="{mt+ph}" stroke="{C_GRID}" stroke-width="0.7"/>')
        s.append(f'<text x="{xx:.1f}" y="{mt+ph+16}" text-anchor="middle" font-size="9.5" fill="{C_DARK}">{tr_num(tv, 0)}</text>')

    # EOQ vertical line
    if qmin <= eoq <= qmax:
        ex = lx(eoq)
        s.append(f'<line x1="{ex:.1f}" y1="{mt}" x2="{ex:.1f}" y2="{mt+ph}" stroke="{C_GOLD}" stroke-width="1.8" stroke-dasharray="5,4"/>')
        s.append(f'<text x="{ex+4:.1f}" y="{mt+13}" font-size="9.2" font-weight="700" fill="{C_GOLD}">EOQ={tr_num(eoq,0)}</text>')

    # Expected cost line
    pts_e = " ".join(f"{lx(qs[i]):.1f},{ly(ec[i]):.1f}" for i in range(len(qs)))
    s.append(f'<polyline points="{pts_e}" fill="none" stroke="{C_TEAL}" stroke-width="2.5"/>')

    # Objective J(Q) line if risk-averse
    if show_objective:
        pts_o = " ".join(f"{lx(qs[i]):.1f},{ly(oc[i]):.1f}" for i in range(len(qs)))
        s.append(f'<polyline points="{pts_o}" fill="none" stroke="{C_RED}" stroke-width="2.2" stroke-dasharray="6,3"/>')

    # Optimum marker
    qx = lx(q_star)
    qy = ly(j_star if show_objective else e_star)
    s.append(f'<circle cx="{qx:.1f}" cy="{qy:.1f}" r="5.5" fill="{C_RED}" stroke="#FFFFFF" stroke-width="1.4"/>')
    q_label_x = min(max(qx, ml + 62), ml + pw - 62)
    q_label_y = max(mt + 28, qy - 14)
    s.append(f'<rect x="{q_label_x-52:.1f}" y="{q_label_y-13:.1f}" width="104" height="17" rx="3" fill="{C_RED}"/>')
    s.append(f'<text x="{q_label_x:.1f}" y="{q_label_y-1:.1f}" text-anchor="middle" font-size="9.3" font-weight="700" fill="#FFFFFF">Q* = {tr_num(q_star, 0)} ton</text>')

    # Risk premium bracket if alpha > 0
    if show_objective and sc["risk_premium"] > 0:
        ey_star = ly(e_star)
        s.append(f'<circle cx="{qx:.1f}" cy="{ey_star:.1f}" r="4" fill="{C_TEAL}" stroke="#FFFFFF" stroke-width="1"/>')
        s.append(f'<line x1="{qx:.1f}" y1="{qy+6:.1f}" x2="{qx:.1f}" y2="{ey_star-4:.1f}" stroke="{C_NAVY}" stroke-width="1.4" stroke-dasharray="2,2"/>')
        mid_y = (qy + ey_star) / 2
        lbl_x = qx + 8 if qx < ml + pw - 135 else qx - 125
        s.append(f'<rect x="{lbl_x:.1f}" y="{mid_y-10:.1f}" width="118" height="18" rx="3" fill="#EFF4FA" stroke="{C_NAVY}" stroke-width="0.8"/>')
        s.append(f'<text x="{lbl_x+59:.1f}" y="{mid_y+2:.1f}" text-anchor="middle" font-size="8.6" font-weight="700" fill="{C_NAVY}">RP: {tr_usd(sc["risk_premium"], 0)}</text>')

    # Axes left
    s.append(f'<line x1="{ml}" y1="{mt}" x2="{ml}" y2="{mt+ph}" stroke="{C_DARK}" stroke-width="1.3"/>')
    s.append(f'<line x1="{ml}" y1="{mt+ph}" x2="{ml+pw}" y2="{mt+ph}" stroke="{C_DARK}" stroke-width="1.3"/>')
    s.append(f'<text x="{ml+pw/2}" y="{h-16}" text-anchor="middle" font-size="10.5" font-weight="700" fill="{C_DARK}">Sipariş Miktarı Q (ton)</text>')
    s.append(f'<text x="20" y="{mt+ph/2}" text-anchor="middle" font-size="10.5" font-weight="700" fill="{C_DARK}" transform="rotate(-90 20 {mt+ph/2})">Maliyet / Amaç (USD)</text>')
    s.append(f'<text x="{ml+pw/2}" y="{mt-24}" text-anchor="middle" font-size="10.5" font-weight="700" fill="{C_NAVY}">(a) Maliyet Eğrisi ve Optimum Nokta</text>')

    # Single-line legend right under left panel title (matching Fig 6)
    if show_objective:
        s.append(f'<line x1="{ml+58}" y1="{mt-9}" x2="{ml+78}" y2="{mt-9}" stroke="{C_TEAL}" stroke-width="2.5"/>')
        s.append(f'<text x="{ml+83}" y="{mt-5.5}" font-size="9" font-weight="700" fill="{C_DARK}">E[TC(Q)]</text>')
        s.append(f'<line x1="{ml+150}" y1="{mt-9}" x2="{ml+170}" y2="{mt-9}" stroke="{C_RED}" stroke-width="2.2" stroke-dasharray="5,3"/>')
        s.append(f'<text x="{ml+175}" y="{mt-5.5}" font-size="9" font-weight="700" fill="{C_DARK}">J(Q) (α={tr_num(sc["params"]["risk_aversion"], 2)})</text>')
        s.append(f'<line x1="{ml+262}" y1="{mt-9}" x2="{ml+280}" y2="{mt-9}" stroke="{C_GOLD}" stroke-width="1.8" stroke-dasharray="4,3"/>')
        s.append(f'<text x="{ml+285}" y="{mt-5.5}" font-size="9" font-weight="700" fill="{C_GOLD}">EOQ</text>')
    else:
        s.append(f'<line x1="{ml+118}" y1="{mt-9}" x2="{ml+138}" y2="{mt-9}" stroke="{C_TEAL}" stroke-width="2.5"/>')
        s.append(f'<text x="{ml+143}" y="{mt-5.5}" font-size="9" font-weight="700" fill="{C_DARK}">E[TC(Q)]</text>')
        s.append(f'<line x1="{ml+206}" y1="{mt-9}" x2="{ml+224}" y2="{mt-9}" stroke="{C_GOLD}" stroke-width="1.8" stroke-dasharray="4,3"/>')
        s.append(f'<text x="{ml+229}" y="{mt-5.5}" font-size="9" font-weight="700" fill="{C_GOLD}">EOQ</text>')

    # --- RIGHT PANEL: Cost Risk Histogram ---
    rml = 505
    rpw = w - rml - 26
    counts = sc["hist_counts"]
    edges = sc["hist_edges"]
    var95 = sc["var_95"]
    cvar95 = sc["cvar_95"]
    mean_c = sc["minimum_expected_cost"]

    # Trim extreme sparse right tail purely for readability while reporting outliers transparently
    total_cnt = sum(counts)
    cum = 0
    vis_end_idx = len(counts)
    for idx, cnt in enumerate(counts):
        cum += cnt
        if cum >= total_cnt * 0.996 and edges[idx + 1] >= cvar95 * 1.15:
            vis_end_idx = idx + 1
            break
    outliers_right = sum(counts[vis_end_idx:])
    xmin_h = edges[0]
    xmax_h = edges[vis_end_idx] if outliers_right > 0 else edges[-1]
    vis_counts = counts[:vis_end_idx] if outliers_right > 0 else counts
    cmax = max(vis_counts) * 1.18

    def hx(v: float) -> float:
        return rml + ((v - xmin_h) / max(1e-9, xmax_h - xmin_h)) * rpw

    def hy(c: float) -> float:
        return mt + ph - (c / max(1e-9, cmax)) * ph

    yt_h = nice_ticks(0, cmax, 5)
    for tv in yt_h:
        yy = hy(tv)
        s.append(f'<line x1="{rml}" y1="{yy:.1f}" x2="{rml+rpw}" y2="{yy:.1f}" stroke="{C_GRID}" stroke-width="1"/>')
        s.append(f'<text x="{rml-6}" y="{yy+3.5:.1f}" text-anchor="end" font-size="9.5" fill="{C_DARK}">{tr_num(tv, 0)}</text>')

    # Bars (highlight tail >= VaR in red-tinted)
    for i, cnt in enumerate(vis_counts):
        x0 = hx(edges[i])
        x1 = hx(edges[i + 1])
        bw_bar = max(1.0, x1 - x0 - 0.8)
        bar_col = C_RED if (edges[i] + edges[i + 1]) / 2.0 >= var95 else C_TEAL
        bar_op = "0.78" if bar_col == C_RED else "0.72"
        yy = hy(cnt)
        s.append(f'<rect x="{x0:.1f}" y="{yy:.1f}" width="{bw_bar:.1f}" height="{mt+ph-yy:.1f}" fill="{bar_col}" opacity="{bar_op}"/>')

    # Vertical reference lines with staggered non-overlapping badges
    markers = [
        (mean_c, f"Ort: ${tr_num(mean_c/1e6, 2)}M", C_NAVY, mt + 10),
        (var95, f"VaR95: ${tr_num(var95/1e6, 2)}M", C_GOLD, mt + 31),
        (cvar95, f"CVaR95: ${tr_num(cvar95/1e6, 2)}M", C_RED, mt + 52),
    ]
    for mv, mtxt, mcol, by in markers:
        mx = hx(mv)
        if rml <= mx <= rml + rpw:
            s.append(f'<line x1="{mx:.1f}" y1="{mt}" x2="{mx:.1f}" y2="{mt+ph}" stroke="{mcol}" stroke-width="1.9" stroke-dasharray="5,3"/>')
            box_w = 104
            bx = mx + 4 if mx + box_w + 4 < rml + rpw else mx - box_w - 4
            bx = max(rml + 2, min(bx, rml + rpw - box_w - 2))
            s.append(f'<rect x="{bx:.1f}" y="{by:.1f}" width="{box_w}" height="17" rx="3" fill="{mcol}"/>')
            s.append(f'<text x="{bx+box_w/2:.1f}" y="{by+12:.1f}" text-anchor="middle" font-size="8.6" font-weight="700" fill="#FFFFFF">{mtxt}</text>')

    xt_h = nice_ticks(xmin_h, xmax_h, 5)
    for tv in xt_h:
        xx = hx(tv)
        s.append(f'<line x1="{xx:.1f}" y1="{mt+ph}" x2="{xx:.1f}" y2="{mt+ph+4}" stroke="{C_DARK}" stroke-width="1"/>')
        lbl = f"${tr_num(tv/1e6, 2)}M" if abs(tv) >= 1e6 else f"${tr_num(tv/1e3, 0)}K"
        s.append(f'<text x="{xx:.1f}" y="{mt+ph+16}" text-anchor="middle" font-size="9.2" fill="{C_DARK}">{lbl}</text>')

    s.append(f'<line x1="{rml}" y1="{mt}" x2="{rml}" y2="{mt+ph}" stroke="{C_DARK}" stroke-width="1.3"/>')
    s.append(f'<line x1="{rml}" y1="{mt+ph}" x2="{rml+rpw}" y2="{mt+ph}" stroke="{C_DARK}" stroke-width="1.3"/>')
    s.append(f'<text x="{rml+rpw/2}" y="{h-16}" text-anchor="middle" font-size="10.5" font-weight="700" fill="{C_DARK}">Toplam Maliyet TC(Q*) (USD)</text>')
    s.append(f'<text x="{rml-36}" y="{mt+ph/2}" text-anchor="middle" font-size="10.5" font-weight="700" fill="{C_DARK}" transform="rotate(-90 {rml-36} {mt+ph/2})">Senaryo Sayısı</text>')
    s.append(f'<text x="{rml+rpw/2}" y="{mt-24}" text-anchor="middle" font-size="10.5" font-weight="700" fill="{C_NAVY}">(b) Q* Noktasında Maliyet Dağılımı ve Kuyruk Riski</text>')
    if outliers_right > 0:
        s.append(
            f'<text x="{rml+rpw/2}" y="{mt-9}" text-anchor="middle" font-size="8.4" fill="{C_MUTED}">'
            f'Görünüm: ≤ ${tr_num(xmax_h/1e6, 2)}M · Sağ uçta {outliers_right} aşırı senaryo (maks. ${tr_num(sc["opt_cost_max"]/1e6, 2)}M)</text>'
        )

    s.append('</svg>')
    out_path.write_text("\n".join(s), encoding="utf-8")


def build_fig6_stress_analysis(out_path: Path, data: dict) -> None:
    """5 seviyeli teslimat gecikmesi stres analizi (sol: egriler, sag: cift eksenli Q* ve CVaR)."""
    sc = data["scenarios"]["Baz Piyasa Senaryosu"]
    qs = sc["quantities"]
    st = sc["stress"]
    leads = st["lead_means"]
    mat = st["expected_costs_matrix"]
    q_stars = st["q_stars"]
    cvars = st["cvar_at_optimum"]

    colors = [C_TEAL, C_SLATE, C_NAVY, C_GOLD, C_RED]

    w, h = 920, 376
    s = svg_header(w, h)
    s.append(f'<text x="{w/2}" y="22" text-anchor="middle" font-size="14.5" font-weight="700" fill="{C_NAVY}">5 Seviyeli Teslimat Gecikmesi Stres Analizi (CRN, seed=42)</text>')
    s.append(f'<text x="{w/2}" y="39" text-anchor="middle" font-size="10.8" fill="{C_MUTED}">Baz Piyasa Senaryosu · λL ∈ {{{", ".join(fmt_lead(v) for v in leads)}}} gün</text>')

    # --- LEFT PANEL: 5 Cost Curves ---
    ml, mt, mb = 76, 86, 52
    pw, ph = 378, h - mt - mb
    qmin, qmax = min(qs), max(qs)
    all_vals = [v for row in mat for v in row]
    ymin = min(all_vals) - (max(all_vals) - min(all_vals)) * 0.06
    ymax = max(all_vals) + (max(all_vals) - min(all_vals)) * 0.08

    def lx(v: float) -> float:
        return ml + ((v - qmin) / max(1e-9, qmax - qmin)) * pw

    def ly(v: float) -> float:
        return mt + ph - ((v - ymin) / max(1e-9, ymax - ymin)) * ph

    for tv in nice_ticks(ymin, ymax, 7):
        yy = ly(tv)
        s.append(f'<line x1="{ml}" y1="{yy:.1f}" x2="{ml+pw}" y2="{yy:.1f}" stroke="{C_GRID}" stroke-width="1"/>')
        s.append(f'<text x="{ml-6}" y="{yy+3.5:.1f}" text-anchor="end" font-size="9.5" fill="{C_DARK}">${tr_num(tv/1e6, 2)}M</text>')

    for tv in nice_ticks(qmin, qmax, 5):
        xx = lx(tv)
        s.append(f'<line x1="{xx:.1f}" y1="{mt}" x2="{xx:.1f}" y2="{mt+ph}" stroke="{C_GRID}" stroke-width="0.7"/>')
        s.append(f'<text x="{xx:.1f}" y="{mt+ph+16}" text-anchor="middle" font-size="9.5" fill="{C_DARK}">{tr_num(tv, 0)}</text>')

    for i, row in enumerate(mat):
        pts = " ".join(f"{lx(qs[j]):.1f},{ly(row[j]):.1f}" for j in range(len(qs)))
        s.append(f'<polyline points="{pts}" fill="none" stroke="{colors[i]}" stroke-width="2.1"/>')
        # Legend row above left panel
        lx_leg = ml + i * 76
        s.append(f'<line x1="{lx_leg}" y1="{mt-8}" x2="{lx_leg+14}" y2="{mt-8}" stroke="{colors[i]}" stroke-width="2.5"/>')
        s.append(f'<text x="{lx_leg+18}" y="{mt-4.5}" font-size="8.4" font-weight="700" fill="{C_DARK}">{fmt_lead(leads[i])} g</text>')

    s.append(f'<line x1="{ml}" y1="{mt}" x2="{ml}" y2="{mt+ph}" stroke="{C_DARK}" stroke-width="1.3"/>')
    s.append(f'<line x1="{ml}" y1="{mt+ph}" x2="{ml+pw}" y2="{mt+ph}" stroke="{C_DARK}" stroke-width="1.3"/>')
    s.append(f'<text x="{ml+pw/2}" y="{h-16}" text-anchor="middle" font-size="10.5" font-weight="700" fill="{C_DARK}">Sipariş Miktarı Q (ton)</text>')
    s.append(f'<text x="18" y="{mt+ph/2}" text-anchor="middle" font-size="10.5" font-weight="700" fill="{C_DARK}" transform="rotate(-90 18 {mt+ph/2})">E[TC(Q)] (USD)</text>')
    s.append(f'<text x="{ml+pw/2}" y="{mt-22}" text-anchor="middle" font-size="10.3" font-weight="700" fill="{C_NAVY}">(a) Teslimat Süresine Göre Maliyet Eğrileri</text>')

    # --- RIGHT PANEL: Dual-axis Q* & CVaR ---
    rml = 520
    rpw = w - rml - 80
    xmin_r, xmax_r = min(leads) - 2.0, max(leads) + 2.0
    q_lo = math.floor(min(q_stars) / 50.0) * 50.0 - 40.0
    q_hi = math.ceil(max(q_stars) / 50.0) * 50.0 + 40.0
    c_span = max(cvars) - min(cvars)
    c_lo = min(cvars) - c_span * 0.25
    c_hi = max(cvars) + c_span * 0.28

    def rx(v: float) -> float:
        return rml + ((v - xmin_r) / max(1e-9, xmax_r - xmin_r)) * rpw

    def ry_q(v: float) -> float:
        return mt + ph - ((v - q_lo) / max(1e-9, q_hi - q_lo)) * ph

    def ry_c(v: float) -> float:
        return mt + ph - ((v - c_lo) / max(1e-9, c_hi - c_lo)) * ph

    for tv in nice_ticks(q_lo, q_hi, 5):
        yy = ry_q(tv)
        s.append(f'<line x1="{rml}" y1="{yy:.1f}" x2="{rml+rpw}" y2="{yy:.1f}" stroke="{C_GRID}" stroke-width="1"/>')
        s.append(f'<text x="{rml-6}" y="{yy+3.5:.1f}" text-anchor="end" font-size="9.5" fill="{C_TEAL}" font-weight="700">{tr_num(tv, 0)}</text>')

    for tv in nice_ticks(c_lo, c_hi, 5):
        yy = ry_c(tv)
        s.append(f'<text x="{rml+rpw+6}" y="{yy+3.5:.1f}" text-anchor="start" font-size="9.2" fill="{C_RED}" font-weight="700">${tr_num(tv/1e6, 3)}M</text>')

    # Q* line & dots
    pts_q = " ".join(f"{rx(leads[i]):.1f},{ry_q(q_stars[i]):.1f}" for i in range(len(leads)))
    s.append(f'<polyline points="{pts_q}" fill="none" stroke="{C_TEAL}" stroke-width="2.6"/>')

    # CVaR line & dots
    pts_c = " ".join(f"{rx(leads[i]):.1f},{ry_c(cvars[i]):.1f}" for i in range(len(leads)))
    s.append(f'<polyline points="{pts_c}" fill="none" stroke="{C_RED}" stroke-width="2.6" stroke-dasharray="6,3"/>')

    # Draw markers & smart non-overlapping labels (separate Q* and CVaR labels even when close)
    for i in range(len(leads)):
        px = rx(leads[i])
        py_q = ry_q(q_stars[i])
        py_c = ry_c(cvars[i])
        s.append(f'<circle cx="{px:.1f}" cy="{py_q:.1f}" r="4.5" fill="{C_TEAL}" stroke="#FFFFFF" stroke-width="1.2"/>')
        s.append(f'<rect x="{px-4:.1f}" y="{py_c-4:.1f}" width="8" height="8" fill="{C_RED}" stroke="#FFFFFF" stroke-width="1"/>')

        # Decide label vertical placement so they never overlap
        if py_q >= py_c:
            # Q* is below CVaR visually
            ly_q = min(mt + ph - 4, py_q + 16)
            ly_c = max(mt + 12, py_c - 10)
            if abs(ly_q - ly_c) < 16:
                ly_c = max(mt + 12, py_c - 16)
                ly_q = min(mt + ph - 4, py_q + 18)
        else:
            # Q* is above CVaR visually
            ly_q = max(mt + 12, py_q - 10)
            ly_c = min(mt + ph - 4, py_c + 16)
            if abs(ly_q - ly_c) < 16:
                ly_q = max(mt + 12, py_q - 16)
                ly_c = min(mt + ph - 4, py_c + 18)

        # Clean white background pill behind each label for crisp readability
        s.append(f'<rect x="{px-19:.1f}" y="{ly_q-9.5:.1f}" width="38" height="12" rx="2" fill="#FFFFFF" opacity="0.92"/>')
        s.append(f'<text x="{px:.1f}" y="{ly_q:.1f}" text-anchor="middle" font-size="8.6" font-weight="700" fill="{C_TEAL}">{tr_num(q_stars[i], 0)}</text>')
        s.append(f'<rect x="{px-24:.1f}" y="{ly_c-9.5:.1f}" width="48" height="12" rx="2" fill="#FFFFFF" opacity="0.92"/>')
        s.append(f'<text x="{px:.1f}" y="{ly_c:.1f}" text-anchor="middle" font-size="8.2" font-weight="700" fill="{C_RED}">${tr_num(cvars[i]/1e6, 3)}M</text>')

    for v in leads:
        xx = rx(v)
        s.append(f'<text x="{xx:.1f}" y="{mt+ph+16}" text-anchor="middle" font-size="9.5" fill="{C_DARK}">{fmt_lead(v)}</text>')

    # Legend right panel
    s.append(f'<line x1="{rml+42}" y1="{mt-8}" x2="{rml+62}" y2="{mt-8}" stroke="{C_TEAL}" stroke-width="2.6"/>')
    s.append(f'<text x="{rml+67}" y="{mt-4.5}" font-size="9" font-weight="700" fill="{C_TEAL}">Optimum Q* (ton)</text>')
    s.append(f'<line x1="{rml+170}" y1="{mt-8}" x2="{rml+190}" y2="{mt-8}" stroke="{C_RED}" stroke-width="2.6" stroke-dasharray="5,3"/>')
    s.append(f'<text x="{rml+195}" y="{mt-4.5}" font-size="9" font-weight="700" fill="{C_RED}">CVaR %95 (USD)</text>')

    s.append(f'<line x1="{rml}" y1="{mt}" x2="{rml}" y2="{mt+ph}" stroke="{C_TEAL}" stroke-width="1.3"/>')
    s.append(f'<line x1="{rml+rpw}" y1="{mt}" x2="{rml+rpw}" y2="{mt+ph}" stroke="{C_RED}" stroke-width="1.3"/>')
    s.append(f'<line x1="{rml}" y1="{mt+ph}" x2="{rml+rpw}" y2="{mt+ph}" stroke="{C_DARK}" stroke-width="1.3"/>')
    s.append(f'<text x="{rml+rpw/2}" y="{h-16}" text-anchor="middle" font-size="10.5" font-weight="700" fill="{C_DARK}">Ortalama Teslimat Süresi λL (gün)</text>')
    s.append(f'<text x="{rml-38}" y="{mt+ph/2}" text-anchor="middle" font-size="10" font-weight="700" fill="{C_TEAL}" transform="rotate(-90 {rml-38} {mt+ph/2})">Optimum Q* (ton)</text>')
    s.append(f'<text x="{rml+rpw+66}" y="{mt+ph/2}" text-anchor="middle" font-size="10" font-weight="700" fill="{C_RED}" transform="rotate(90 {rml+rpw+66} {mt+ph/2})">CVaR %95 (USD)</text>')
    s.append(f'<text x="{rml+rpw/2}" y="{mt-22}" text-anchor="middle" font-size="10.3" font-weight="700" fill="{C_NAVY}">(b) Optimum Q* ve Kuyruk Riski (CVaR %95)</text>')

    s.append('</svg>')
    out_path.write_text("\n".join(s), encoding="utf-8")


def main() -> None:
    data = json.loads((BUILD_DIR / "results.json").read_text(encoding="utf-8"))
    url = data["meta"]["live_url"]
    generate_qr(url, BUILD_DIR / "qr_live_app.png")

    build_fig1_architecture(BUILD_DIR / "fig1_architecture.svg", data)
    build_fig2_market_series(BUILD_DIR / "fig2_market_series.svg", data)

    base = data["scenarios"]["Baz Piyasa Senaryosu"]
    _draw_dual_scenario_fig(
        BUILD_DIR / "fig3_base_scenario.svg",
        base,
        "Baz Piyasa Senaryosu — Maliyet Eğrisi ve Risk Dağılımı",
        f"Normal Dağılım · α = 0,00 · λL = {base['params']['mean_lead']} gün · σD = {base['params']['demand_sigma']} ton · N = 10.000",
        show_objective=False,
    )

    crisis = data["scenarios"]["Kriz / Kalın Kuyruk Senaryosu"]
    _draw_dual_scenario_fig(
        BUILD_DIR / "fig4_crisis_scenario.svg",
        crisis,
        "Kriz / Kalın Kuyruk Senaryosu — Maliyet Eğrisi ve Risk Dağılımı",
        f"Student-t (df=5) · α = 0,00 · λL = {crisis['params']['mean_lead']} gün · σi = {tr_num(crisis['params']['inflation_sigma'], 3)} · σD = {crisis['params']['demand_sigma']} ton",
        show_objective=False,
    )

    ra = data["scenarios"]["Riskten Kaçınan Yönetim"]
    _draw_dual_scenario_fig(
        BUILD_DIR / "fig5_risk_averse.svg",
        ra,
        "Riskten Kaçınan Yönetim — E[TC(Q)] vs. J(Q) Ayrışması ve Risk Primi",
        f"Normal Dağılım · α = 0,50 · λL = {ra['params']['mean_lead']} gün · Risk Primi = {tr_usd(ra['risk_premium'], 0)} · Q* Kayması: {tr_num(base['q_star'], 0)} → {tr_num(ra['q_star'], 0)} ton",
        show_objective=True,
    )

    build_fig6_stress_analysis(BUILD_DIR / "fig6_stress_analysis.svg", data)
    print("Generated QR code and Figures 1-6 (vector SVG).")


if __name__ == "__main__":
    main()
