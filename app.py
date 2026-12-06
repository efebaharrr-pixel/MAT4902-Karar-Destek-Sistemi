"""Türkçe Streamlit Karar Destek Sistemi arayüzü."""

from __future__ import annotations

import numpy as np
import pandas as pd
import plotly.graph_objects as go
import streamlit as st
from plotly.subplots import make_subplots

from data_loader import load_aluminum_market_data
from simulation_engine import (
    DEFAULT_SEED,
    build_quantity_grid,
    delivery_stress_analysis,
    delivery_stress_levels,
    generate_scenarios,
    optimize_order_quantity,
)


CHART_COLORS = {
    "primary": "#176B67",
    "warning": "#D28A24",
    "risk": "#C0392B",
    "blue": "#476A91",
    "muted": "#758A86",
}
PLOTLY_LAYOUT = {"template": "plotly_white", "separators": ",."}


st.set_page_config(
    page_title="Alüminyum Tedarik DSS",
    page_icon=":material/analytics:",
    layout="wide",
)


@st.cache_data(ttl=3600, max_entries=20, show_spinner=False)
def cached_market_data() -> dict:
    return load_aluminum_market_data()


@st.cache_data(ttl=3600, max_entries=100, show_spinner=False)
def cached_scenarios(
    n_scenarios: int,
    mu_demand: float,
    sigma_demand: float,
    sigma_inflation: float,
    mean_lead_days: float,
    distribution: str,
) -> dict:
    return generate_scenarios(
        n_scenarios=n_scenarios,
        mu_demand=mu_demand,
        sigma_demand=sigma_demand,
        sigma_inflation=sigma_inflation,
        mean_lead_days=mean_lead_days,
        distribution=distribution,
        seed=DEFAULT_SEED,
    )


@st.cache_data(ttl=3600, max_entries=100, show_spinner=False)
def cached_sensitivity(
    quantity_values: np.ndarray,
    scenarios: dict,
    base_price: float,
    lead_means: np.ndarray,
    mean_inflation: float,
    sigma_inflation: float,
    holding_cost: float,
    fixed_order_cost: float,
    stockout_penalty: float,
    risk_aversion: float,
) -> dict[str, np.ndarray]:
    return delivery_stress_analysis(
        quantity_values,
        scenarios,
        base_price=base_price,
        mean_lead_days=lead_means,
        mean_inflation=mean_inflation,
        sigma_inflation=sigma_inflation,
        holding_cost=holding_cost,
        fixed_order_cost=fixed_order_cost,
        stockout_penalty=stockout_penalty,
        risk_aversion=risk_aversion,
    )


@st.cache_data(ttl=3600, max_entries=100, show_spinner=False)
def cached_optimization(
    quantity_values: np.ndarray,
    scenarios: dict,
    base_price: float,
    mean_demand: float,
    mean_inflation: float,
    sigma_inflation: float,
    holding_cost: float,
    fixed_order_cost: float,
    stockout_penalty: float,
    risk_aversion: float,
) -> dict:
    return optimize_order_quantity(
        quantity_values,
        scenarios,
        base_price=base_price,
        mean_demand=mean_demand,
        mean_inflation=mean_inflation,
        sigma_inflation=sigma_inflation,
        holding_cost=holding_cost,
        fixed_order_cost=fixed_order_cost,
        stockout_penalty=stockout_penalty,
        risk_aversion=risk_aversion,
    )


def _market_defaults(price: float, mean_return: float, volatility: float) -> tuple[float, float, float]:
    return (
        float(np.clip(price, 500, 5000)),
        float(np.clip(mean_return, -0.2, 0.5)),
        float(np.clip(volatility, 0.0, 0.5)),
    )


def _sync_data_mode(price: float, mean_return: float, volatility: float) -> None:
    if st.session_state["data_mode"] == "Piyasa/Referans Verisi":
        values = _market_defaults(price, mean_return, volatility)
    else:
        values = (2500.0, 0.01, 0.04)
    st.session_state["base_price"], st.session_state["mean_inflation"], st.session_state["inflation_sigma"] = values


def _reset_market_data(price: float, mean_return: float, volatility: float) -> None:
    st.session_state["data_mode"] = "Piyasa/Referans Verisi"
    st.session_state["base_price"], st.session_state["mean_inflation"], st.session_state["inflation_sigma"] = (
        _market_defaults(price, mean_return, volatility)
    )


def _apply_scenario_preset(price: float, mean_return: float, volatility: float) -> None:
    preset = st.session_state["scenario_preset"]
    if preset == "Elle ayarla":
        return

    if preset == "Baz Piyasa Senaryosu":
        st.session_state["data_mode"] = "Piyasa/Referans Verisi"
        st.session_state["base_price"], st.session_state["mean_inflation"], st.session_state["inflation_sigma"] = (
            _market_defaults(price, mean_return, volatility)
        )
        st.session_state["inflation_distribution"] = "Normal Dağılım"
        st.session_state["risk_aversion"] = 0.0
    elif preset == "Kriz / Kalın Kuyruk Senaryosu":
        st.session_state["data_mode"] = "Piyasa/Referans Verisi"
        st.session_state["base_price"], st.session_state["mean_inflation"], _ = _market_defaults(
            price, mean_return, volatility
        )
        st.session_state["inflation_sigma"] = min(0.5, max(0.2, volatility))
        st.session_state["demand_sigma"] = min(
            3000,
            max(100, int(round(st.session_state["mean_demand"] * 0.25 / 25) * 25)),
        )
        st.session_state["mean_lead"] = 45
        st.session_state["inflation_distribution"] = "Student-t Dağılımı"
        st.session_state["risk_aversion"] = 0.0
    elif preset == "Riskten Kaçınan Yönetim":
        st.session_state["risk_aversion"] = 0.5


market = cached_market_data()
market_price, market_return, market_volatility = _market_defaults(
    market["price"], market["mean_return"], market["volatility"]
)
st.session_state.setdefault("data_mode", "Piyasa/Referans Verisi")
st.session_state.setdefault("base_price", market_price)
st.session_state.setdefault("mean_inflation", market_return)
st.session_state.setdefault("inflation_sigma", market_volatility)
st.session_state.setdefault("scenario_preset", "Elle ayarla")

st.title("Alüminyum Tedarik | Stokastik Karar Destek Sistemi")
st.caption("MAT 4902 · Belirsizlik altında sipariş miktarı ve kuyruk riski analizi")
if market["source"].startswith("Yahoo Finance (ALI=F"):
    st.success(market["message"])
else:
    st.warning(market["message"])

with st.sidebar:
    st.header("Senaryo Kontrolleri")
    st.selectbox(
        "Hazır senaryo",
        [
            "Elle ayarla",
            "Baz Piyasa Senaryosu",
            "Kriz / Kalın Kuyruk Senaryosu",
            "Riskten Kaçınan Yönetim",
        ],
        key="scenario_preset",
        on_change=_apply_scenario_preset,
        args=(market["price"], market["mean_return"], market["volatility"]),
        help="Seçim, ilgili kaydırıcıları anında günceller; parametreleri daha sonra elle değiştirebilirsiniz.",
    )
    data_mode = st.selectbox(
        "Veri modu",
        ["Piyasa/Referans Verisi", "Özel Senaryo Girişi"],
        key="data_mode",
        on_change=_sync_data_mode,
        args=(market["price"], market["mean_return"], market["volatility"]),
        help="Piyasa modunda varsayılan P₀ ve fiyat değişim özetleri ALI=F/yerel seri verisinden gelir; kaydırıcılarla değiştirilebilir.",
    )
    st.button(
        "Piyasa Verilerini Sıfırla",
        on_click=_reset_market_data,
        args=(market["price"], market["mean_return"], market["volatility"]),
        width="stretch",
    )
    live_mode = data_mode == "Piyasa/Referans Verisi"
    with st.form("scenario_controls"):
        p0 = st.slider("Güncel birim fiyatı P₀ (USD/ton)", 500.0, 5000.0, step=25.0, key="base_price")
        mu_d = st.slider("Aylık talep ortalaması μD (ton)", 50, 10000, 500, 50, key="mean_demand")
        sigma_d = st.slider("Talep standart sapması σD (ton)", 0, 3000, 100, 25, key="demand_sigma")
        mu_i = st.slider("Aylık fiyat değişim oranı (Emtia enflasyonu) μi", -0.20, 0.50, step=0.005, format="%.3f", key="mean_inflation")
        sigma_i = st.slider("Aylık fiyat değişim oynaklığı σi", 0.0, 0.50, step=0.005, format="%.3f", key="inflation_sigma")
        fixed_cost = st.slider("Sabit sipariş maliyeti K (USD)", 0, 100000, 2500, 500, key="fixed_cost")
        holding_cost = st.slider("Birim elde tutma maliyeti h (USD/ton)", 1, 1000, 50, 5, key="holding_cost")
        mean_lead = st.slider("Ortalama teslimat süresi λL (gün)", 0, 90, 15, 1, key="mean_lead")
        stockout_penalty = st.slider("Birim stoksuzluk cezası cs (USD/ton)", 0, 5000, 500, 50, key="stockout_penalty")
        risk_aversion = st.slider("Riskten kaçınma katsayısı α", 0.0, 1.0, 0.0, 0.05, key="risk_aversion")
        distribution = st.selectbox("Enflasyon dağılımı", ["Normal Dağılım", "Student-t Dağılımı"], key="inflation_distribution")
        n_scenarios = st.slider("Simülasyon sayısı N", 1000, 50000, 10000, 1000, key="scenario_count")
        st.form_submit_button("Analizi çalıştır", icon=":material/play_arrow:", width="stretch")

quantities = build_quantity_grid(float(mu_d), float(mean_lead), float(fixed_cost), float(holding_cost))
scenarios = cached_scenarios(
    n_scenarios=int(n_scenarios),
    mu_demand=float(mu_d),
    sigma_demand=float(sigma_d),
    sigma_inflation=float(sigma_i),
    mean_lead_days=float(mean_lead),
    distribution=distribution,
)
result = cached_optimization(
    quantities,
    scenarios,
    base_price=float(p0),
    mean_demand=float(mu_d),
    mean_inflation=float(mu_i),
    sigma_inflation=float(sigma_i),
    holding_cost=float(holding_cost),
    fixed_order_cost=float(fixed_cost),
    stockout_penalty=float(stockout_penalty),
    risk_aversion=float(risk_aversion),
)

def _format_turkish_number(value: float, decimals: int = 0) -> str:
    formatted = f"{value:,.{decimals}f}"
    return formatted.translate(str.maketrans({",": ".", ".": ","}))


def _render_kpi(column, label: str, value: str, delta: str | None = None) -> None:
    content = f"**{label}**\n\n{value}"
    if delta:
        content += f"\n\n{delta}"
    column.markdown(content)


cost_gap = result["eoq_expected_cost"] - result["minimum_expected_cost"]
cost_gap_pct = 100.0 * cost_gap / result["eoq_expected_cost"] if result["eoq_expected_cost"] else 0.0
risk_premium = result["minimum_objective_value"] - result["minimum_expected_cost"]
if cost_gap >= 0:
    cost_gap_delta = f"{cost_gap_pct:+.1f}% tasarruf".replace(".", ",")
    cost_gap_delta_color = "green"
else:
    cost_gap_delta = f"{abs(cost_gap_pct):.1f}% ek maliyet".replace(".", ",")
    cost_gap_delta_color = "red"

st.subheader("Yönetici Özeti")
kpi_first_row = st.columns(3, border=True)
_render_kpi(kpi_first_row[0], "Optimum sipariş Q*", f"{_format_turkish_number(result['q_star'])} ton")
_render_kpi(kpi_first_row[1], "Beklenen maliyet @ Q*", f"${_format_turkish_number(result['minimum_expected_cost'])}")
_render_kpi(kpi_first_row[2], "Minimum amaç J(Q)", f"${_format_turkish_number(result['minimum_objective_value'])}")
kpi_second_row = st.columns(3, border=True)
kpi_second_row[0].markdown(f"**VaR (%95)**\n\n${_format_turkish_number(result['var_95'])}")
kpi_second_row[1].markdown(f"**CVaR (%95)**\n\n${_format_turkish_number(result['cvar_95'])}")
_render_kpi(
    kpi_second_row[2],
    "EOQ'ya göre maliyet farkı",
    f"${_format_turkish_number(cost_gap)}",
    f":{cost_gap_delta_color}[{cost_gap_delta}]",
)
if np.isclose(result["q_star"], quantities[0]) or np.isclose(result["q_star"], quantities[-1]):
    st.warning("Optimum Q* arama aralığının sınırında; daha geniş bir aralık gerekebilir.")

left, right = st.columns((1.15, 1))
with left:
    cost_figure = go.Figure()
    cost_figure.add_trace(
        go.Scatter(x=quantities, y=result["expected_costs"], mode="lines", name="Beklenen toplam maliyet", line={"color": CHART_COLORS["primary"], "width": 3})
    )
    if risk_aversion > 0.0:
        cost_figure.add_trace(
            go.Scatter(x=quantities, y=result["objective_costs"], mode="lines", name="Amaç fonksiyonu J(Q)", line={"color": CHART_COLORS["risk"], "width": 2, "dash": "dot"})
        )
    cost_figure.add_trace(
        go.Scatter(
            x=[result["q_star"]], y=[result["minimum_objective_value"]], mode="markers", name="Optimum Q*",
            marker={"color": CHART_COLORS["risk"], "size": 14, "symbol": "star"},
        )
    )
    cost_figure.add_vline(x=result["eoq"], line_dash="dash", line_color=CHART_COLORS["warning"], annotation_text="Klasik EOQ")
    cost_figure.update_layout(
        **PLOTLY_LAYOUT,
        title="Beklenen maliyet ve Mean–CVaR amaç fonksiyonu", xaxis_title="Sipariş miktarı Q (ton)",
        yaxis_title="Maliyet / amaç fonksiyonu (USD)", height=430,
        legend={"orientation": "h", "y": 1.12, "x": 0, "xanchor": "left", "font": {"size": 10}},
        margin={"t": 95, "l": 95, "r": 20, "b": 35},
    )
    cost_figure.update_xaxes(tickformat=",.0f", automargin=True)
    cost_figure.update_yaxes(tickprefix="$", tickformat=",.0f", automargin=True)
    st.plotly_chart(cost_figure, width="stretch", alt="Sipariş miktarına göre beklenen toplam maliyet eğrisi")

with right:
    risk_figure = go.Figure()
    risk_figure.add_trace(go.Histogram(x=result["optimum_costs"], nbinsx=45, name="Senaryo maliyetleri", marker_color=CHART_COLORS["primary"], opacity=0.82))
    for value, label, color, position, yshift in [
        (result["minimum_expected_cost"], "Ortalama", CHART_COLORS["primary"], "top left", 0),
        (result["var_95"], "VaR %95", CHART_COLORS["warning"], "top left", -24),
        (result["cvar_95"], "CVaR %95", CHART_COLORS["risk"], "top right", -48),
    ]:
        risk_figure.add_vline(
            x=value,
            line_dash="dash",
            line_color=color,
            annotation_text=label,
            annotation_position=position,
            annotation={"yshift": yshift},
        )
    risk_figure.update_layout(
        **PLOTLY_LAYOUT,
        title="Q* noktasındaki toplam maliyet riski", xaxis_title="Toplam maliyet (USD)",
        yaxis_title="Senaryo sayısı", height=430,
        showlegend=False, margin={"t": 120, "l": 20, "r": 20, "b": 20},
    )
    risk_figure.update_xaxes(tickprefix="$", tickformat=",.0f", automargin=True)
    risk_figure.update_yaxes(tickformat=",.0f", automargin=True)
    st.plotly_chart(risk_figure, width="stretch", alt="Optimum sipariş miktarı için toplam maliyet dağılımı")

st.subheader("Stres Testi | Teslimat Gecikmesi")
stress_means = delivery_stress_levels(float(mean_lead))
stress_result = cached_sensitivity(
    quantities,
    scenarios,
    base_price=float(p0),
    lead_means=stress_means,
    mean_inflation=float(mu_i),
    sigma_inflation=float(sigma_i),
    holding_cost=float(holding_cost),
    fixed_order_cost=float(fixed_cost),
    stockout_penalty=float(stockout_penalty),
    risk_aversion=float(risk_aversion),
)
stress_costs = stress_result["expected_costs"]
stress_figure = go.Figure()
for index, mean_value in enumerate(stress_means):
    stress_figure.add_trace(
        go.Scatter(
            x=quantities, y=stress_costs[index], mode="lines",
            name=f"λL={mean_value:.0f} gün",
            line={"color": list(CHART_COLORS.values())[index], "width": 2.5},
        )
    )
stress_figure.update_layout(
    **PLOTLY_LAYOUT,
    title="Ortalama teslimat süresi arttıkça optimal sipariş miktarı",
    xaxis_title="Sipariş miktarı Q (ton)", yaxis_title="Beklenen toplam maliyet (USD)",
    height=430,
    legend={"orientation": "h", "y": 1.12, "x": 0, "xanchor": "left", "font": {"size": 10}},
    margin={"t": 95, "l": 25, "r": 20, "b": 35},
)
stress_figure.update_xaxes(tickformat=",.0f", automargin=True)
stress_figure.update_yaxes(tickprefix="$", tickformat=",.0f", automargin=True)
st.plotly_chart(stress_figure, width="stretch", alt="Teslimat gecikmesi stres seviyelerine göre maliyet eğrileri")
st.caption("Teslimat süreleri her stres düzeyinde Poisson dağılımından ortak uniform örneklerle üretilir (Common Random Numbers).")

stress_metric_figure = make_subplots(specs=[[{"secondary_y": True}]])
stress_metric_figure.add_trace(
    go.Scatter(x=stress_means, y=stress_result["q_stars"], mode="lines+markers", name="Optimum Q*", line={"color": CHART_COLORS["primary"], "width": 3}),
    secondary_y=False,
)
stress_metric_figure.add_trace(
    go.Scatter(x=stress_means, y=stress_result["cvar_at_optimum"], mode="lines+markers", name="CVaR %95", line={"color": CHART_COLORS["risk"], "width": 3}),
    secondary_y=True,
)
stress_metric_figure.update_layout(
    **PLOTLY_LAYOUT,
    title="Teslimat süresi arttıkça optimum miktar ve kuyruk riski",
    height=390, legend={"orientation": "h", "y": 1.12, "x": 0, "xanchor": "left", "font": {"size": 10}},
    margin={"t": 95, "l": 25, "r": 25, "b": 35},
)
stress_metric_figure.update_xaxes(title_text="Ortalama teslimat süresi λL (gün)")
stress_metric_figure.update_xaxes(tickformat=",.0f", automargin=True)
stress_metric_figure.update_yaxes(title_text="Optimum Q* (ton)", tickformat=",.0f", automargin=True, secondary_y=False)
stress_metric_figure.update_yaxes(title_text="CVaR (%95, USD)", tickprefix="$", tickformat=",.0f", automargin=True, secondary_y=True)
st.plotly_chart(stress_metric_figure, width="stretch", alt="Teslimat süresine göre optimum sipariş ve CVaR")

stress_summary = pd.DataFrame(
    {
        "Ortalama teslimat (gün)": stress_means,
        "Optimal Q* (ton)": stress_result["q_stars"],
        "Beklenen maliyet (USD)": stress_result["expected_at_optimum"],
        "CVaR %95 (USD)": stress_result["cvar_at_optimum"],
    }
)
with st.expander("Stres testi sonuç tablosu"):
    st.dataframe(stress_summary, hide_index=True, width="stretch", alt="Teslimat süresi stres seviyelerine göre optimal sipariş miktarı")

summary = pd.DataFrame(
    [
        {
            "Optimum sipariş Q* (ton)": result["q_star"],
            "Beklenen maliyet @ Q* (USD)": result["minimum_expected_cost"],
            "Minimum amaç fonksiyonu (USD)": result["minimum_objective_value"],
            "VaR %95 (USD)": result["var_95"],
            "CVaR %95 (USD)": result["cvar_95"],
            "Klasik EOQ (ton)": result["eoq"],
            "EOQ beklenen maliyet (USD)": result["eoq_expected_cost"],
            "EOQ'ya göre maliyet farkı (USD)": cost_gap,
            "EOQ'ya göre tasarruf (%)": cost_gap_pct,
            "Risk primi (J(Q*) - E[TC(Q*)], USD)": risk_premium,
            "Veri kaynağı": market["source"] if live_mode else "Özel senaryo",
        }
    ]
)
parameters = pd.DataFrame(
    [{
        "Veri modu": data_mode,
        "P₀ (USD/ton)": p0,
        "μD (ton)": mu_d,
        "σD (ton)": sigma_d,
        "μi": mu_i,
        "σi": sigma_i,
        "Riskten kaçınma α": risk_aversion,
        "K (USD)": fixed_cost,
        "h (USD/ton)": holding_cost,
        "λL (gün)": mean_lead,
        "cs (USD/ton)": stockout_penalty,
        "Dağılım": distribution,
        "Senaryo sayısı": n_scenarios,
        "Rastgelelik tohumu": DEFAULT_SEED,
    }]
)
summary = pd.concat([summary, parameters], axis=1)

st.subheader("Dışa Aktarım")
download_columns = st.columns(2)
download_columns[0].download_button(
    "Yönetici özeti CSV indir",
    data=summary.to_csv(index=False).encode("utf-8-sig"),
    file_name="aluminyum_dss_yonetici_ozeti.csv",
    mime="text/csv",
    width="stretch",
)
report_text = "ALÜMİNYUM TEDARİK DSS | YÖNETİCİ RAPORU\n\n"
report_text += f"Optimum sipariş miktarı: {_format_turkish_number(result['q_star'])} ton\n"
report_text += f"Beklenen toplam maliyet @ Q*: {_format_turkish_number(result['minimum_expected_cost'], 2)} USD\n"
report_text += f"Minimum amaç fonksiyonu J(Q): {_format_turkish_number(result['minimum_objective_value'], 2)} USD\n"
report_text += f"VaR (%95): {_format_turkish_number(result['var_95'], 2)} USD\nCVaR (%95): {_format_turkish_number(result['cvar_95'], 2)} USD\n"
report_text += f"Klasik EOQ: {_format_turkish_number(result['eoq'], 2)} ton\nEOQ beklenen maliyeti: {_format_turkish_number(result['eoq_expected_cost'], 2)} USD\n"
report_text += f"EOQ'ya göre maliyet farkı: {_format_turkish_number(cost_gap, 2)} USD ({_format_turkish_number(cost_gap_pct, 2)}%)\n\n"
report_text += f"Risk primi (J(Q*) - E[TC(Q*)]): {_format_turkish_number(risk_premium, 2)} USD\n\n"
report_text += "PARAMETRELER\n" + parameters.to_string(
    index=False, float_format=lambda value: _format_turkish_number(value, 3)
) + "\n\n"
report_text += f"Veri durumu: {market['message'] if live_mode else 'Özel senaryo parametreleri kullanıldı.'}\n"
download_columns[1].download_button(
    "Özet raporu TXT indir",
    data=report_text.encode("utf-8"),
    file_name="aluminyum_dss_ozet_raporu.txt",
    mime="text/plain",
    width="stretch",
)

with st.expander("Model varsayımları ve yöntem"):
    st.markdown(
        "- Talep: Normal dağılım; teslimat süresi: Poisson dağılımı.\n"
        "- Aylık fiyat değişim oranı (emtia enflasyonu): Normal veya Student-t dağılımı; fiyatlar USD/ton cinsindedir (ALI=F COMEX vadeli / yerel referans seri).\n"
        "- Karar ölçütü: Mean–CVaR amaç fonksiyonunun minimizasyonu.\n"
        "- Risk ölçütleri: Senaryo dağılımından %95 VaR ve kuyruk ortalaması CVaR.\n"
        "- Karşılaştırılabilirlik: Tüm aday siparişlerde aynı senaryolar ve `seed=42` kullanılır."
    )
    st.markdown(
        "alpha = 0 iken fiyat/enflasyon şoku Q'dan bağımsız olduğundan Q* değişmez, ancak toplam bütçe riski (VaR/CVaR) doğrudan etkilenir; alpha > 0 seçildiğinde Mean–CVaR optimizasyonu devreye girer ve kuyruk riski Q* kararını doğrudan şekillendirir."
    )
    st.latex(r"TC(Q) = P_0(1+i)D + h\frac{Q}{2} + K\frac{D}{Q} + c_s\max(0,L_D-Q)")
    st.latex(r"J(Q)=(1-\alpha)E[TC(Q)]+\alpha\,CVaR_{95}(Q),\qquad Q^*=\arg\min_Q J(Q)")
    st.caption("LD = D × (teslimat günü / 30). Enflasyon şoku -%95 sınırının altına düşürülmez.")

with st.expander("Senaryo parametreleri"):
    st.dataframe(parameters, hide_index=True, width="stretch", alt="Kullanılan model parametreleri")
    st.caption(f"Model: Normal talep, Poisson teslimat süresi, seed={DEFAULT_SEED}. Enflasyon şokları -%95'in altında sınırlandırılır.")

with st.expander("Tarihsel alüminyum fiyatları"):
    history = market["history"]
    average_price = float(history["Fiyat (USD/ton)"].mean())
    history_figure = go.Figure()
    history_figure.add_trace(
        go.Scatter(x=history["Tarih"], y=history["Fiyat (USD/ton)"], mode="lines+markers", name="Aylık fiyat", line={"color": CHART_COLORS["primary"], "width": 2})
    )
    history_figure.add_hline(
        y=average_price,
        line_dash="dash",
        line_color=CHART_COLORS["warning"],
        annotation_text=f"Ortalama ${_format_turkish_number(average_price)}/ton",
    )
    history_figure.update_layout(
        **PLOTLY_LAYOUT,
        title=f"Tarihsel alüminyum fiyatı (USD/ton)<br><sup>Veri kaynağı: {market['source']}</sup>",
        xaxis_title="Tarih", yaxis_title="Fiyat (USD/ton)", height=420, showlegend=False,
        margin={"t": 85, "l": 25, "r": 20, "b": 35},
    )
    history_figure.update_yaxes(tickprefix="$", tickformat=",.0f", automargin=True)
    st.plotly_chart(history_figure, width="stretch", alt="ALI=F veya yerel referans serisinin tarihsel USD/ton fiyatı")