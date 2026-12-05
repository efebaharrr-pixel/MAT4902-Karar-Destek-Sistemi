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
