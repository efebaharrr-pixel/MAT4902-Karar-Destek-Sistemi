"""MAT 4902 - 12 Slaytlik 16:9 Juri Savunma Sunumu PDF Ureticisi.

Motor: HTML5 + CSS3 (@page 338.67mm x 190.5mm = 16:9) -> Google Chrome Headless PDF.
Tum deney sayilari YALNIZCA _build/results.json dosyasindan okunur.
"""

from __future__ import annotations

import json
import subprocess
import sys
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


def slide_wrap(num: int, title: str, kicker: str, body_html: str) -> str:
    return f"""
    <section class="slide">
      <div class="slide-header">
        <div class="kicker">{kicker}</div>
        <h2 class="slide-title">{title}</h2>
      </div>
      <div class="slide-body">{body_html}</div>
      <div class="slide-footer">
        <span>Efe Bahar · MAT 4902</span>
        <span>{num} / 12</span>
      </div>
    </section>
    """


def build_html(data: dict) -> str:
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
    fig6_svg = read_svg("fig6_stress_analysis.svg")

    test_proj_cnt = sum(1 for t in pt.get("tests", []) if t.startswith("test_project.py"))
    test_app_cnt = sum(1 for t in pt.get("tests", []) if t.startswith("test_app.py"))

    # Slide 1: Cover
    s1 = f"""
    <section class="slide cover-slide">
      <div class="cover-accent"></div>
      <div class="cover-top">
        <img src="{logo_uri}" alt="İTÜ Logosu" class="cover-logo">
        <div class="cover-tag">İTÜ Matematik Mühendisliği · MAT 4902 Savunma</div>
      </div>
      <div class="cover-center">
        <h1>Emtia Piyasalarında Belirsizlik ve Tedarik Riskleri Altında<br>Dinamik Envanter Optimizasyonu</h1>
        <p class="cover-sub">Web Tabanlı Bir Stokastik Karar Destek Sistemi (DSS) · Mean–CVaR &amp; Student-t Uygulaması</p>
      </div>
      <div class="cover-bottom">
        <div><strong>Efe Bahar</strong> · 090220318</div>
        <div><strong>Danışman:</strong> Prof. Dr. Fatma Özdemir</div>
        <div>{meta['submission_date']}</div>
      </div>
    </section>
    """

    # Slide 2: Problem ve Amaç
    s2 = slide_wrap(2, "Problem ve Amaç", "01 · GİRİŞ", f"""
      <div class="two-col">
        <div class="col-card">
          <h3>Klasik EOQ Neden Yetersiz?</h3>
          <ul class="big-list">
            <li>Sabit talep ve sıfır/sabit teslimat süresi varsayar.</li>
            <li>Küresel emtia fiyat oynaklığını ve kalın kuyruk şoklarını görmezden gelir.</li>
            <li>Stoksuzluk cezasını ve en kötü %5 maliyet riskini ölçmez.</li>
          </ul>
        </div>
        <div class="col-card teal-border">
          <h3>MAT 4902 Hedefi</h3>
          <ul class="big-list">
            <li>Talep (D), fiyat değişimi (i) ve teslimat süresini (L) eşzamanlı stokastik modelle.</li>
            <li>Beklenen maliyet yanında <strong>CVaR (%95)</strong> kuyruk riskini optimize et.</li>
            <li>Karar vericiye canlı, etkileşimli web tabanlı <strong>DSS</strong> sun.</li>
          </ul>
        </div>
      </div>
      <div class="kpi-strip">
        <div class="kpi-pill"><div class="kv">N = {tr_num(base['params']['scenario_count'])}</div><div class="kl">Monte Carlo Senaryosu</div></div>
        <div class="kpi-pill"><div class="kv">3 Belirsizlik</div><div class="kl">D (Normal), i (Normal/t), L (Poisson)</div></div>
        <div class="kpi-pill"><div class="kv">α ∈ [0, 1]</div><div class="kl">Ayarlanabilir Risk Tercihi</div></div>
      </div>
    """)

    # Slide 3: MAT 4901 -> MAT 4902
    s3 = slide_wrap(3, "MAT 4901’den MAT 4902’ye Geçiş", "02 · SÜREKLİLİK", """
      <table class="slide-table">
        <thead>
          <tr>
            <th style="width:28%;">Boyut / Öneri</th>
            <th style="width:30%;">MAT 4901 (14.06.2026)</th>
            <th style="width:29%;">MAT 4902 (03.01.2027)</th>
            <th style="width:13%; text-align:center;">Durum</th>
          </tr>
        </thead>
        <tbody>
          <tr><td><strong>Platform &amp; Birim</strong></td><td>MATLAB R2026a · Statik TL</td><td>Python / Streamlit · USD/ton</td><td class="tc"><span class="pill-ok">Bitti</span></td></tr>
          <tr><td><strong>Amaç Fonksiyonu</strong></td><td>Sadece E[TC(Q)] · Q*=300</td><td>Mean–CVaR (%95) · Risk Primi</td><td class="tc"><span class="pill-ok">Bitti</span></td></tr>
          <tr><td><strong>Stokastik Teslimat (L)</strong></td><td>Bölüm 5.1 Önerisi</td><td>Ters-CDF Poisson + 5’li Stres</td><td class="tc"><span class="pill-ok">Bitti</span></td></tr>
          <tr><td><strong>Kalın Kuyruklu Şok</strong></td><td>Bölüm 5.1 Önerisi</td><td>Varyans normalize Student-t (df=5)</td><td class="tc"><span class="pill-ok">Bitti</span></td></tr>
          <tr><td><strong>ML / LSTM Tahmini</strong></td><td>Bölüm 5.1 Önerisi</td><td>Gelecek çalışmaya bırakıldı</td><td class="tc"><span class="pill-next">Planlı</span></td></tr>
          <tr><td><strong>Kısıtlı / GA–PSO</strong></td><td>Bölüm 5.1 Önerisi</td><td>Gelecek çalışmaya bırakıldı</td><td class="tc"><span class="pill-next">Planlı</span></td></tr>
        </tbody>
      </table>
      <div class="note-bar">MAT 4901 referans sonucu: P₀ = 1.000 TL, μD = 500, σD = 50, μi = 0,03, σi = 0,01, K = 5.000 TL, h = 50 TL → Q* = 300 birim, 529.903,80 TL.</div>
    """)

    # Slide 4: Matematiksel Model ve alpha=0 vs alpha>0
    s4 = slide_wrap(4, "Matematiksel Model ve α = 0 vs. α > 0", "03 · MODEL", f"""
      <div class="eq-card">
        <div class="eq-label">Toplam Maliyet</div>
        <div class="eq-math">TC(Q) = P<sub>0</sub>(1+i)D + h·Q/2 + K·D/Q + c<sub>s</sub>·max(0, L<sub>D</sub> − Q), &nbsp;&nbsp; L<sub>D</sub> = D·(L/30)</div>
      </div>
      <div class="eq-card">
        <div class="eq-label">Mean–CVaR Amaç</div>
        <div class="eq-math">J(Q) = (1 − α)·E[TC(Q)] + α·CVaR<sub>95</sub>(Q), &nbsp;&nbsp; Q* = arg min<sub>Q ∈ G</sub> J(Q)</div>
      </div>
      <div class="two-col" style="margin-top:14px;">
        <div class="col-card">
          <h3>α = 0 (Risk Nötr)</h3>
          <ul class="big-list">
            <li>P<sub>0</sub>(1+i)D terimi <strong>Q’dan bağımsızdır</strong>.</li>
            <li>Enflasyon şoku ve Student-t <strong>Q* kararını değiştirmez</strong>.</li>
            <li>Baz: Normal &amp; Student-t → ikisinde de <strong>Q* = {tr_num(inv['base_normal_q_star'], 0)} ton</strong>.</li>
          </ul>
        </div>
        <div class="col-card red-border">
          <h3>α &gt; 0 (Riskten Kaçınan)</h3>
          <ul class="big-list">
            <li>CVaR<sub>95</sub> en kötü %5 kuyruğu doğrudan cezalandırır.</li>
            <li>Yüksek fiyat + gecikme çakışması <strong>Q*’ı sağa kaydırır</strong>.</li>
            <li>α = 0,50 → Q*: <strong>{tr_num(base['q_star'], 0)} → {tr_num(ra['q_star'], 0)} ton</strong>.</li>
          </ul>
        </div>
      </div>
    """)

    # Slide 5: 4 Katmanlı Mimari
    s5 = slide_wrap(5, "4 Katmanlı Sistem Mimarisi", "04 · MİMARİ", f"""
      <div class="svg-fit">{fig1_svg}</div>
      <div class="note-bar" style="margin-top:8px;">Hesaplama motoru (<span class="mono">simulation_engine.py</span>) arayüzden bağımsızdır; ağ/API kesintisinde otomatik 36 aylık yerel seriye düşülür.</div>
    """)

    # Slide 6: Veri Hattı ve Sayısal Mühendislik
    s6 = slide_wrap(6, "Veri Hattı ve Sayısal Mühendislik", "05 · ALGORİTMA", f"""
      <div class="two-col">
        <div class="col-card teal-border">
          <h3>Piyasa Verisi Hattı</h3>
          <ul class="big-list">
            <li><strong>Canlı Mod:</strong> Yahoo Finance <span class="mono">ALI=F</span> aylık USD/ton (5 yıl).</li>
            <li><strong>Fallback:</strong> 36 ay yerel referans seri ({mkt['date_start']}–{mkt['date_end']}, son: {tr_usd(mkt['last_price'])}/ton).</li>
            <li><strong>Şeffaflık:</strong> Yerel seri resmi LME/TÜİK değildir; arayüzde uyarı etiketiyle gösterilir.</li>
          </ul>
        </div>
        <div class="col-card">
          <h3>Hız ve Doğruluk Çekirdeği</h3>
          <ul class="big-list">
            <li><strong>CRN (seed={meta['default_seed']}):</strong> Adaylar arası gürültüyü azaltan tekrarlanabilir karşılaştırma.</li>
            <li><strong>Vektörize NumPy + O(N):</strong> Tam sıralama yerine <span class="mono">np.partition</span> ile CVaR.</li>
            <li><strong>Ters-CDF Poisson &amp; Dinamik Q:</strong> Monoton stres eğrisi; sınır ezilmesi yok.</li>
          </ul>
        </div>
      </div>
    """)

    # Slide 7: Doğrulama (pytest, Fallback, Benchmark)
    s7 = slide_wrap(7, "Doğrulama, Güvenilirlik ve Performans", "06 · TEST &amp; HIZ", f"""
      <div class="three-kpi">
        <div class="big-kpi navy">
          <div class="bk-val">{pt['passed']} / {pt['total']}</div>
          <div class="bk-lbl">pytest -v Testi Geçti</div>
          <div class="bk-sub">{test_proj_cnt} sayısal motor + {test_app_cnt} AppTest UI</div>
        </div>
        <div class="big-kpi teal">
          <div class="bk-val">{tr_num(bench['mean_ms'], 1)} ms</div>
          <div class="bk-lbl">Ortalama Çalışma Süresi</div>
          <div class="bk-sub">N={tr_num(bench['n_scenarios'])} + 5’li stres (±{tr_num(bench['std_ms'], 1)} ms)</div>
        </div>
        <div class="big-kpi gold">
          <div class="bk-val">36 ay</div>
          <div class="bk-lbl">Yerel fallback serisi</div>
          <div class="bk-sub">Kaynak sorunu olduğunda uyarı etiketiyle</div>
        </div>
      </div>
      <div class="col-card" style="margin-top:16px;">
        <h3>Kritik Test Kapsamı</h3>
        <ul class="big-list two-col-ul">
          <li>Vektörize maliyet ≡ skaler referans eşitliği</li>
          <li>Student-t (df=5) birim varyans kontrolü</li>
          <li>Sınır koşulları (σ=0, λL=0, α=1, Q=sınır)</li>
          <li>Kriz → Baz / Riskten Kaçınan tam sıfırlama</li>
        </ul>
      </div>
    """)

    # Slide 8: Canlı Sistem Görünümü
    s8 = slide_wrap(8, "Canlı Sistem Görünümü (Streamlit Cloud)", "07 · CANLI UYGULAMA", f"""
      <div class="ui-grid">
        <div class="ui-img-box">
          <img src="{ui_live_uri}" alt="Canlı Streamlit DSS Görünümü">
        </div>
        <div class="ui-side">
          <div class="col-card teal-border" style="height:100%;">
            <h3>Arşiv görüntüsü ({meta['ui_screenshot_date']})</h3>
            <ul class="med-list">
              <li><strong>Mod:</strong> Görüntü alındığında canlı <span class="mono">ALI=F</span> verisi</li>
              <li><strong>Senaryo:</strong> Riskten Kaçınan (<span class="mono">α = 0,50</span>)</li>
              <li>Fiyat ve KPI değerleri ekran görüntüsünün alındığı ana aittir.</li>
              <li>Canlı fiyat değiştiğinde <span class="mono">α &gt; 0</span> için optimum miktar da değişebilir.</li>
            </ul>
            <div class="mini-tag">mat4902-aluminyum-dss.streamlit.app</div>
          </div>
        </div>
      </div>
    """)

    # Slide 9: 3 Hazır Senaryo Karşılaştırma Tablosu
    s9 = slide_wrap(9, "3 Hazır Senaryo Karşılaştırma Tablosu", "08 · BULGULAR", f"""
      <table class="slide-table">
        <thead>
          <tr>
            <th>Metrik (N = {tr_num(base['params']['scenario_count'])}, seed = {meta['default_seed']})</th>
            <th class="tr">Baz Piyasa (α=0)</th>
            <th class="tr">Kriz / Kalın Kuyruk</th>
            <th class="tr">Riskten Kaçınan (α=0,5)</th>
          </tr>
        </thead>
        <tbody>
          <tr><td><strong>Optimum Q* (ton)</strong></td><td class="tr"><strong>{tr_num(base['q_star'], 2)}</strong></td><td class="tr"><strong>{tr_num(crisis['q_star'], 2)}</strong></td><td class="tr"><strong>{tr_num(ra['q_star'], 2)}</strong></td></tr>
          <tr><td>Klasik EOQ (ton)</td><td class="tr">{tr_num(base['eoq'], 2)}</td><td class="tr">{tr_num(crisis['eoq'], 2)}</td><td class="tr">{tr_num(ra['eoq'], 2)}</td></tr>
          <tr><td>Beklenen Maliyet E[TC(Q*)]</td><td class="tr">{tr_usd(base['minimum_expected_cost'], 2)}</td><td class="tr">{tr_usd(crisis['minimum_expected_cost'], 2)}</td><td class="tr">{tr_usd(ra['minimum_expected_cost'], 2)}</td></tr>
          <tr><td>Minimum Amaç J(Q*)</td><td class="tr">{tr_usd(base['minimum_objective_value'], 2)}</td><td class="tr">{tr_usd(crisis['minimum_objective_value'], 2)}</td><td class="tr">{tr_usd(ra['minimum_objective_value'], 2)}</td></tr>
          <tr><td>VaR (%95)</td><td class="tr">{tr_usd(base['var_95'], 2)}</td><td class="tr">{tr_usd(crisis['var_95'], 2)}</td><td class="tr">{tr_usd(ra['var_95'], 2)}</td></tr>
          <tr><td>CVaR (%95)</td><td class="tr">{tr_usd(base['cvar_95'], 2)}</td><td class="tr">{tr_usd(crisis['cvar_95'], 2)}</td><td class="tr">{tr_usd(ra['cvar_95'], 2)}</td></tr>
          <tr><td><strong>EOQ Tasarrufu (USD / %)</strong></td><td class="tr"><strong>{tr_usd(base['cost_gap'], 0)} ({tr_pct(base['cost_gap_pct'], 2)})</strong></td><td class="tr"><strong>{tr_usd(crisis['cost_gap'], 0)} ({tr_pct(crisis['cost_gap_pct'], 2)})</strong></td><td class="tr"><strong>{tr_usd(ra['cost_gap'], 0)} ({tr_pct(ra['cost_gap_pct'], 2)})</strong></td></tr>
          <tr><td>Risk Primi (J − E[TC])</td><td class="tr">{tr_usd(base['risk_premium'], 0)}</td><td class="tr">{tr_usd(crisis['risk_premium'], 0)}</td><td class="tr">{tr_usd(ra['risk_premium'], 0)}</td></tr>
        </tbody>
      </table>
      <div class="note-bar">Veri kaynağı: Yerel 36 aylık referans seri ({mkt['date_start']}–{mkt['date_end']}, P₀ = {tr_usd(mkt['last_price'])}/ton · resmi LME/TÜİK değildir).</div>
    """)

    # Slide 10: Teslimat Gecikmesi Stres Analizi
    s10 = slide_wrap(10, "Teslimat Gecikmesi Stres Analizi", "09 · DUYARLILIK", f"""
      <div class="svg-fit">{fig6_svg}</div>
      <div class="kpi-strip" style="margin-top:8px;">
        <div class="kpi-pill"><div class="kv">λL: {tr_num(st['lead_means'][0],1)} → {tr_num(st['lead_means'][-1],1)} gün</div><div class="kl">{tr_num(st['lead_means'][-1] / st['lead_means'][0],1)}× uçtan uca aralık</div></div>
        <div class="kpi-pill"><div class="kv">Q*: {tr_num(st['q_stars'][0],0)} → {tr_num(st['q_stars'][-1],0)} ton</div><div class="kl">Monoton Artan Stok Tamponu</div></div>
        <div class="kpi-pill"><div class="kv">CVaR: {tr_usd(st['cvar_at_optimum'][0]/1e6,2)}M → {tr_usd(st['cvar_at_optimum'][-1]/1e6,2)}M</div><div class="kl">Kuyruk Riski Duyarlılığı</div></div>
      </div>
    """)

    # Slide 11: Kısıtlar ve Gelecek Çalışmalar
    s11 = slide_wrap(11, "Kısıtlar ve Gelecek Çalışmalar", "10 · DEĞERLENDİRME", """
      <div class="two-col">
        <div class="col-card red-border">
          <h3>Mevcut Model Kısıtları</h3>
          <ul class="big-list">
            <li>Tek ürün ve tek dönem yapısı; çoklu hammadde korelasyonu yok.</li>
            <li>ALI=F vadeli fiyat ≠ fiziki LME nakit + prim + kur riski (USD/TRY).</li>
            <li>Sabit elde tutma maliyeti (h) ve depo/bütçe kısıtsızlığı.</li>
          </ul>
        </div>
        <div class="col-card teal-border">
          <h3>Gelecek Çalışma Eksenleri</h3>
          <ul class="big-list">
            <li>Fiyata bağlı dinamik elde tutma maliyeti <strong>h(P<sub>t</sub>)</strong>.</li>
            <li>Çok dönemli <strong>(s, S)</strong> politika &amp; kısıtlı <strong>GA/PSO</strong> optimizasyonu.</li>
            <li>LME / TCMB EVDS veri hattı ve <strong>ML/LSTM</strong> parametre tahmini.</li>
          </ul>
        </div>
      </div>
    """)

    # Slide 12: Sonuç, Canlı Link ve QR Kod
    s12 = slide_wrap(12, "Sonuç ve Canlı Sistem Erişimi", "11 · KAPANIŞ", f"""
      <div class="close-grid">
        <div>
          <div class="col-card" style="margin-bottom:16px;">
            <h3>Öne Çıkan Katkılar</h3>
            <ul class="big-list">
              <li>MAT 4901 prototipinden <strong>üretim kalitesinde 4 katmanlı web DSS</strong>’ye tam geçiş.</li>
              <li>Kriz senaryosunda klasik EOQ’ya karşı <strong>{tr_usd(crisis['cost_gap'], 0)} ({tr_pct(crisis['cost_gap_pct'], 1)})</strong> beklenen maliyet avantajı.</li>
              <li><strong>{pt['passed']}/{pt['total']} test</strong> ve ortalama <strong>{tr_num(bench['mean_ms'], 1)} ms</strong> çalışma süresi ile doğrulanmış altyapı.</li>
            </ul>
          </div>
          <div class="link-pill">
            <strong>Canlı Demo:</strong> <a href="{meta['live_url']}">{meta['live_url']}</a>
          </div>
        </div>
        <div class="qr-card">
          <img src="{qr_uri}" alt="Canlı DSS QR Kodu">
          <div class="qr-cap">Canlı uygulamayı açmak için tarayın</div>
          <div class="qr-sub">Teşekkürler · Sorularınız?</div>
        </div>
      </div>
    """)

    return f"""<!DOCTYPE html>
<html lang="tr">
<head>
<meta charset="UTF-8">
<title>MAT 4902 Jüri Sunumu — Efe Bahar</title>
<style>
  @page {{
    size: 338.67mm 190.5mm;
    margin: 0;
  }}
  * {{ box-sizing: border-box; }}
  body {{
    margin: 0;
    padding: 0;
    font-family: Calibri, "Segoe UI", Arial, sans-serif;
    color: #1E293B;
    background: #FFFFFF;
  }}
  .slide {{
    width: 338.67mm;
    height: 190.5mm;
    padding: 13mm 18mm 12mm 18mm;
    position: relative;
    page-break-after: always;
    break-after: page;
    display: flex;
    flex-direction: column;
    overflow: hidden;
    background: #FFFFFF;
  }}
  .slide:last-child {{ page-break-after: auto; break-after: auto; }}

  /* Cover */
  .cover-slide {{
    background: linear-gradient(135deg, #003B73 0%, #002952 68%, #176B67 100%);
    color: #FFFFFF;
    padding: 16mm 22mm 16mm 22mm;
    justify-content: space-between;
  }}
  .cover-accent {{
    position: absolute;
    right: -40mm;
    bottom: -40mm;
    width: 140mm;
    height: 140mm;
    border-radius: 50%;
    background: rgba(255,255,255,0.05);
  }}
  .cover-top {{
    display: flex;
    justify-content: space-between;
    align-items: center;
  }}
  .cover-logo {{
    height: 24mm;
    background: #FFFFFF;
    padding: 3mm 5mm;
    border-radius: 3mm;
  }}
  .cover-tag {{
    font-size: 14pt;
    font-weight: 700;
    letter-spacing: 1pt;
    color: #DCE8F5;
    text-transform: uppercase;
  }}
  .cover-center {{
    margin: auto 0;
    border-left: 4pt solid #C9821E;
    padding-left: 10mm;
  }}
  .cover-center h1 {{
    font-size: 32pt;
    line-height: 1.22;
    margin: 0 0 8mm 0;
    font-weight: 700;
    color: #FFFFFF;
  }}
  .cover-sub {{
    font-size: 17pt;
    color: #E2ECF5;
    margin: 0;
  }}
  .cover-bottom {{
    display: flex;
    justify-content: space-between;
    font-size: 15pt;
    color: #E2ECF5;
    border-top: 1pt solid rgba(255,255,255,0.28);
    padding-top: 5mm;
  }}

  /* Content slides */
  .slide-header {{
    border-bottom: 2.2pt solid #003B73;
    padding-bottom: 3mm;
    margin-bottom: 6mm;
  }}
  .kicker {{
    font-size: 11pt;
    font-weight: 700;
    color: #176B67;
    letter-spacing: 1.4pt;
    text-transform: uppercase;
    margin-bottom: 1.5mm;
  }}
  .slide-title {{
    font-size: 26pt;
    font-weight: 700;
    color: #003B73;
    margin: 0;
    line-height: 1.15;
  }}
  .slide-body {{
    flex: 1;
    display: flex;
    flex-direction: column;
    justify-content: center;
  }}
  .slide-footer {{
    position: absolute;
    left: 18mm;
    right: 18mm;
    bottom: 6mm;
    display: flex;
    justify-content: space-between;
    font-size: 10.5pt;
    color: #64748B;
    border-top: 0.7pt solid #CBD5E1;
    padding-top: 2mm;
  }}

  /* Layout Components */
  .two-col {{
    display: grid;
    grid-template-columns: 1fr 1fr;
    gap: 8mm;
  }}
  .col-card {{
    background: #F8FAFC;
    border: 1pt solid #CBD5E1;
    border-top: 4pt solid #003B73;
    border-radius: 3mm;
    padding: 6mm 7mm;
  }}
  .col-card.teal-border {{ border-top-color: #176B67; }}
  .col-card.red-border {{ border-top-color: #B83A2D; }}
  .col-card h3 {{
    margin: 0 0 4mm 0;
    font-size: 18pt;
    color: #003B73;
  }}
  .big-list {{
    margin: 0;
    padding-left: 7mm;
    font-size: 16.5pt;
    line-height: 1.42;
    color: #1E293B;
  }}
  .big-list li {{ margin-bottom: 3.5mm; }}
  .med-list {{
    margin: 0;
    padding-left: 6mm;
    font-size: 15pt;
    line-height: 1.42;
    color: #1E293B;
  }}
  .med-list li {{ margin-bottom: 3mm; }}
  .two-col-ul {{
    display: grid;
    grid-template-columns: 1fr 1fr;
    gap: 2mm 10mm;
  }}

  .kpi-strip {{
    display: grid;
    grid-template-columns: repeat(3, 1fr);
    gap: 6mm;
    margin-top: 7mm;
  }}
  .kpi-pill {{
    background: #EFF4FA;
    border: 1pt solid #CBD5E1;
    border-left: 4pt solid #176B67;
    border-radius: 2.5mm;
    padding: 3.5mm 5mm;
    text-align: center;
  }}
  .kpi-pill .kv {{ font-size: 18pt; font-weight: 700; color: #003B73; }}
  .kpi-pill .kl {{ font-size: 11.5pt; color: #475569; margin-top: 1mm; }}

  .three-kpi {{
    display: grid;
    grid-template-columns: repeat(3, 1fr);
    gap: 7mm;
  }}
  .big-kpi {{
    border-radius: 3mm;
    padding: 7mm 6mm;
    text-align: center;
    color: #FFFFFF;
  }}
  .big-kpi.navy {{ background: #003B73; }}
  .big-kpi.teal {{ background: #176B67; }}
  .big-kpi.gold {{ background: #C9821E; }}
  .bk-val {{ font-size: 32pt; font-weight: 700; line-height: 1.1; }}
  .bk-lbl {{ font-size: 15pt; font-weight: 700; margin-top: 2mm; }}
  .bk-sub {{ font-size: 11.5pt; opacity: 0.9; margin-top: 1mm; }}

  /* Equations */
  .eq-card {{
    background: #EFF4FA;
    border-left: 4.5pt solid #003B73;
    border-radius: 2mm;
    padding: 4mm 7mm;
    margin-bottom: 4mm;
    display: flex;
    align-items: center;
    gap: 8mm;
  }}
  .eq-label {{
    font-size: 12pt;
    font-weight: 700;
    color: #176B67;
    text-transform: uppercase;
    min-width: 44mm;
  }}
  .eq-math {{
    font-family: "Cambria Math", Cambria, "Times New Roman", serif;
    font-size: 17.5pt;
    color: #0F172A;
  }}

  /* Tables */
  table.slide-table {{
    width: 100%;
    border-collapse: collapse;
    font-size: 14.5pt;
    line-height: 1.28;
  }}
  table.slide-table th {{
    background: #003B73;
    color: #FFFFFF;
    padding: 3.5mm 4.5mm;
    text-align: left;
    border: 0.7pt solid #003B73;
  }}
  table.slide-table td {{
    padding: 3mm 4.5mm;
    border: 0.6pt solid #CBD5E1;
  }}
  table.slide-table tr:nth-child(even) td {{ background: #F8FAFC; }}
  .tr {{ text-align: right !important; font-variant-numeric: tabular-nums; }}
  .tc {{ text-align: center !important; }}
  .pill-ok {{
    background: #E6F4F1; color: #176B67; font-weight: 700;
    padding: 1mm 3.5mm; border-radius: 2mm; font-size: 12pt;
  }}
  .pill-next {{
    background: #FEF3E2; color: #9A5B13; font-weight: 700;
    padding: 1mm 3.5mm; border-radius: 2mm; font-size: 12pt;
  }}
  .note-bar {{
    margin-top: 4.5mm;
    font-size: 12pt;
    color: #475569;
    background: #F1F5F9;
    padding: 2.5mm 4.5mm;
    border-radius: 2mm;
    border-left: 3pt solid #C9821E;
  }}

  /* SVGs & Images */
  .svg-fit svg {{
    width: 100%;
    max-height: 118mm;
    height: auto;
    display: block;
    margin: 0 auto;
  }}
  .ui-grid {{
    display: grid;
    grid-template-columns: 1.55fr 1fr;
    gap: 8mm;
    align-items: stretch;
  }}
  .ui-img-box {{
    display: flex;
    align-items: center;
    justify-content: center;
    background: #F8FAFC;
    border: 1pt solid #CBD5E1;
    border-radius: 3mm;
    padding: 3mm;
  }}
  .ui-img-box img {{
    max-width: 100%;
    max-height: 120mm;
    border-radius: 2mm;
    border: 0.6pt solid #94A3B8;
  }}
  .mini-tag {{
    margin-top: 6mm;
    background: #003B73;
    color: #FFFFFF;
    padding: 2.5mm 4mm;
    border-radius: 2mm;
    font-size: 12pt;
    text-align: center;
    font-weight: 700;
  }}

  /* Close Slide */
  .close-grid {{
    display: grid;
    grid-template-columns: 1.6fr 0.9fr;
    gap: 10mm;
    align-items: center;
  }}
  .link-pill {{
    background: #EDF6F5;
    border: 1.5pt solid #176B67;
    border-radius: 3mm;
    padding: 4.5mm 6mm;
    font-size: 15.5pt;
    color: #003B73;
  }}
  .link-pill a {{ color: #176B67; text-decoration: none; font-weight: 700; }}
  .qr-card {{
    background: #F8FAFC;
    border: 1.5pt solid #003B73;
    border-radius: 4mm;
    padding: 6mm;
    text-align: center;
  }}
  .qr-card img {{ width: 58mm; height: 58mm; }}
  .qr-cap {{ font-size: 13pt; font-weight: 700; color: #003B73; margin-top: 3mm; }}
  .qr-sub {{ font-size: 14pt; color: #176B67; font-weight: 700; margin-top: 2mm; }}
  .mono {{ font-family: Consolas, "Courier New", monospace; font-size: 0.92em; }}
</style>
</head>
<body>
{s1}{s2}{s3}{s4}{s5}{s6}{s7}{s8}{s9}{s10}{s11}{s12}
</body>
</html>
"""


def main() -> None:
    data = json.loads((BUILD_DIR / "results.json").read_text(encoding="utf-8"))
    html_path = BUILD_DIR / "slides.html"
    pdf_path = OUT_DIR / "MAT4902_Efe_Bahar_Juri_Sunumu.pdf"
    html_path.write_text(build_html(data), encoding="utf-8")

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
        raise RuntimeError(f"Sunum PDF üretimi başarısız: {res.stderr}")

    reader = PdfReader(str(pdf_path))
    print(f"Slides built: {pdf_path} ({len(reader.pages)} pages)")


if __name__ == "__main__":
    main()
