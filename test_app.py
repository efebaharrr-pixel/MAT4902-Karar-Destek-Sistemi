from __future__ import annotations

from streamlit.testing.v1 import AppTest


def test_app_starts_without_exceptions():
    app = AppTest.from_file("app.py", default_timeout=30).run()
    assert not app.exception


def test_app_has_expected_controls():
    app = AppTest.from_file("app.py", default_timeout=30).run()
    assert not app.exception
    assert app.selectbox
    assert app.slider
    assert app.selectbox(key="scenario_preset")


def test_kpi_metrics_render_in_requested_order():
    app = AppTest.from_file("app.py", default_timeout=30).run()

    assert [metric.label for metric in app.metric] == [
        "Optimum sipariş Q*",
        "Beklenen maliyet @ Q*",
        "Minimum amaç J(Q)",
        "VaR (%95)",
        "CVaR (%95)",
        "EOQ'ya göre maliyet farkı",
    ]


def test_scenario_presets_update_widgets_and_allow_manual_changes():
    app = AppTest.from_file("app.py", default_timeout=30).run()
    preset = app.selectbox(key="scenario_preset")

    preset.select("Baz Piyasa Senaryosu").run()
    assert app.session_state["data_mode"] == "Piyasa/Referans Verisi"
    assert app.session_state["inflation_distribution"] == "Normal Dağılım"
    assert app.session_state["risk_aversion"] == 0.0

    app.selectbox(key="scenario_preset").select("Kriz / Kalın Kuyruk Senaryosu").run()
    assert app.session_state["inflation_distribution"] == "Student-t Dağılımı"
    assert app.session_state["inflation_sigma"] >= 0.2
    assert app.session_state["mean_lead"] == 45
    assert app.session_state["demand_sigma"] >= 100

    app.selectbox(key="scenario_preset").select("Riskten Kaçınan Yönetim").run()
    assert app.session_state["risk_aversion"] == 0.5

    app.slider("risk_aversion").set_value(0.75)
    app.form_submit_button[0].click().run()
    assert app.session_state["risk_aversion"] == 0.75
    assert not app.exception


def test_app_runs_after_form_submission():
    app = AppTest.from_file("app.py", default_timeout=30).run()
    app.slider("mean_demand").set_value(600).run()
    app.form_submit_button[0].click().run()

    assert not app.exception
    assert app.metric


def test_data_mode_transitions_and_market_reset_sync_session_state():
    app = AppTest.from_file("app.py", default_timeout=30).run()
    market_values = (
        app.session_state["base_price"],
        app.session_state["mean_inflation"],
        app.session_state["inflation_sigma"],
    )

    app.selectbox(key="data_mode").select("Özel Senaryo Girişi").run()
    assert (
        app.session_state["base_price"],
        app.session_state["mean_inflation"],
        app.session_state["inflation_sigma"],
    ) == (2500.0, 0.01, 0.04)

    app.selectbox(key="data_mode").select("Piyasa/Referans Verisi").run()
    assert (
        app.session_state["base_price"],
        app.session_state["mean_inflation"],
        app.session_state["inflation_sigma"],
    ) == market_values

    app.selectbox(key="data_mode").select("Özel Senaryo Girişi").run()
    app.button[0].click().run()
    assert not app.exception
    assert app.session_state["data_mode"] == "Piyasa/Referans Verisi"
    assert (
        app.session_state["base_price"],
        app.session_state["mean_inflation"],
        app.session_state["inflation_sigma"],
    ) == market_values
