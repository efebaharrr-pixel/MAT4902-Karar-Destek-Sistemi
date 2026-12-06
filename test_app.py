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
    expected_labels = [
        "Optimum sipariş Q*",
        "Beklenen maliyet @ Q*",
        "Minimum amaç J(Q)",
        "VaR (%95)",
        "CVaR (%95)",
        "EOQ'ya göre maliyet farkı",
    ]
    kpi_content = [
        element.value
        for element in app.markdown
        if any(f"**{label}**" in element.value for label in expected_labels)
    ]

    assert [
        next(label for label in expected_labels if f"**{label}**" in content)
        for content in kpi_content
    ] == expected_labels
    assert all("..." not in content and "…" not in content for content in kpi_content)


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


def test_crisis_to_base_preset_resets_base_parameters():
    app = AppTest.from_file("app.py", default_timeout=30).run()
    app.selectbox(key="scenario_preset").select("Kriz / Kalın Kuyruk Senaryosu").run()
    app.selectbox(key="scenario_preset").select("Baz Piyasa Senaryosu").run()

    assert app.session_state["mean_lead"] == 15
    assert app.session_state["demand_sigma"] == 100
    assert app.session_state["inflation_distribution"] == "Normal Dağılım"
    assert app.session_state["risk_aversion"] == 0.0
    assert app.session_state["data_mode"] == "Piyasa/Referans Verisi"
    assert app.session_state["mean_demand"] == 500
    assert app.session_state["fixed_cost"] == 2500
    assert app.session_state["holding_cost"] == 50
    assert app.session_state["stockout_penalty"] == 500
    assert app.session_state["scenario_count"] == 10000
    assert not app.exception


def test_crisis_to_risk_averse_preset_resets_crisis_parameters():
    app = AppTest.from_file("app.py", default_timeout=30).run()
    app.selectbox(key="scenario_preset").select("Kriz / Kalın Kuyruk Senaryosu").run()
    app.selectbox(key="scenario_preset").select("Riskten Kaçınan Yönetim").run()

    assert app.session_state["mean_lead"] == 15
    assert app.session_state["demand_sigma"] == 100
    assert app.session_state["inflation_distribution"] == "Normal Dağılım"
    assert app.session_state["risk_aversion"] == 0.50
    assert app.session_state["data_mode"] == "Piyasa/Referans Verisi"
    assert not app.exception


def test_app_runs_after_form_submission():
    app = AppTest.from_file("app.py", default_timeout=30).run()
    app.slider("mean_demand").set_value(600).run()
    app.form_submit_button[0].click().run()

    assert not app.exception
    assert any("**Optimum sipariş Q***" in element.value for element in app.markdown)


def test_app_handles_zero_variability_lead_time_penalty_and_full_cvar():
    app = AppTest.from_file("app.py", default_timeout=30).run()
    app.slider("mean_demand").set_value(10000)
    app.slider("demand_sigma").set_value(0)
    app.slider("mean_lead").set_value(0)
    app.slider("stockout_penalty").set_value(0)
    app.slider("risk_aversion").set_value(1.0)
    app.form_submit_button[0].click().run()

    assert not app.exception
    assert app.session_state["mean_lead"] == 0
    kpi_content = [
        element.value
        for element in app.markdown
        if any(
            f"**{label}**" in element.value
            for label in (
                "Optimum sipariş Q*",
                "Beklenen maliyet @ Q*",
                "Minimum amaç J(Q)",
                "VaR (%95)",
                "CVaR (%95)",
                "EOQ'ya göre maliyet farkı",
            )
        )
    ]
    assert len(kpi_content) == 6
    assert all(
        "nan" not in content.lower() and "inf" not in content.lower()
        for content in kpi_content
    )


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
