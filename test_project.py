from __future__ import annotations

import logging
import sys
from types import SimpleNamespace

import numpy as np
import pytest

from data_loader import _fallback_data, load_aluminum_market_data
from simulation_engine import (
    build_quantity_grid,
    delivery_stress_analysis,
    delivery_stress_levels,
    evaluate_order_quantities,
    generate_scenarios,
    optimize_order_quantity,
)


def test_scenarios_are_reproducible_and_valid():
    first = generate_scenarios(500, 500, 100, 0.04, 15, seed=42)
    second = generate_scenarios(500, 500, 100, 0.04, 15, seed=42)

    assert np.array_equal(first["demand"], second["demand"])
    assert np.array_equal(first["inflation_shock"], second["inflation_shock"])
    assert np.array_equal(first["lead_days"], second["lead_days"])
    assert np.all(first["demand"] >= 0)
    assert np.all(first["lead_days"] >= 0)


def test_student_t_inflation_shock_has_unit_variance():
    scenarios = generate_scenarios(
        20000, 500, 100, 0.04, 15, distribution="Student-t Dağılımı", seed=42
    )

    assert np.isclose(np.var(scenarios["inflation_shock"]), 1.0, atol=0.06)


def test_optimization_is_reproducible_and_q_is_in_grid():
    scenarios = generate_scenarios(1000, 500, 100, 0.04, 15, seed=42)
    quantities = build_quantity_grid(500.0, 15.0, 2500.0, 50.0)

    result = optimize_order_quantity(
        quantities,
        scenarios,
        base_price=2500,
        mean_demand=500,
        mean_inflation=0.01,
        sigma_inflation=0.04,
        holding_cost=50,
        fixed_order_cost=2500,
        stockout_penalty=500,
    )

    assert result["q_star"] in quantities
    assert result["minimum_expected_cost"] <= np.min(result["expected_costs"])
    assert result["var_95"] <= result["cvar_95"]
    assert result["eoq"] > 0
    assert "cost_matrix" not in result


def test_vectorized_costs_and_partition_cvar_match_scalar_reference():
    scenarios = {
        "demand": np.array([100.0, 250.0, 500.0, 800.0]),
        "lead_days": np.array([0.0, 15.0, 30.0, 60.0]),
        "inflation_shock": np.array([-1.0, -0.25, 0.5, 1.5]),
    }
    quantities = np.array([100.0, 250.0, 500.0])
    parameters = {
        "base_price": 2500.0,
        "mean_demand": 500.0,
        "mean_inflation": 0.01,
        "sigma_inflation": 0.04,
        "holding_cost": 50.0,
        "fixed_order_cost": 2500.0,
        "stockout_penalty": 500.0,
    }
    expected_costs, cost_matrix = evaluate_order_quantities(
        quantities,
        scenarios,
        parameters["base_price"],
        parameters["mean_inflation"],
        parameters["sigma_inflation"],
        parameters["holding_cost"],
        parameters["fixed_order_cost"],
        parameters["stockout_penalty"],
    )
    scalar_costs = np.empty_like(cost_matrix)
    for scenario_index, (demand, lead_days, shock) in enumerate(
        zip(scenarios["demand"], scenarios["lead_days"], scenarios["inflation_shock"])
    ):
        inflation = max(-0.95, parameters["mean_inflation"] + parameters["sigma_inflation"] * shock)
        for quantity_index, quantity in enumerate(quantities):
            scalar_costs[scenario_index, quantity_index] = (
                parameters["base_price"] * (1.0 + inflation) * demand
                + parameters["holding_cost"] * quantity / 2.0
                + parameters["fixed_order_cost"] * demand / quantity
                + parameters["stockout_penalty"] * max(0.0, demand * lead_days / 30.0 - quantity)
            )

    result = optimize_order_quantity(
        quantities,
        scenarios,
        risk_aversion=0.6,
        **parameters,
    )
    tail_count = int(np.ceil(0.05 * len(scenarios["demand"])))
    scalar_cvar = np.sort(scalar_costs, axis=0)[-tail_count:, :].mean(axis=0)

    assert np.allclose(cost_matrix, scalar_costs)
    assert np.allclose(expected_costs, scalar_costs.mean(axis=0))
    assert np.allclose(result["cvar_costs"], scalar_cvar)


def test_dynamic_quantity_grid_covers_high_demand_and_long_lead_optimum():
    mean_demand = 10000.0
    mean_lead_days = 90.0
    quantities = build_quantity_grid(mean_demand, mean_lead_days, 2500.0, 50.0)
    scenarios = generate_scenarios(1500, mean_demand, 500.0, 0.04, mean_lead_days, seed=42)
    result = optimize_order_quantity(
        quantities,
        scenarios,
        base_price=2500.0,
        mean_demand=mean_demand,
        mean_inflation=0.01,
        sigma_inflation=0.04,
        holding_cost=50.0,
        fixed_order_cost=2500.0,
        stockout_penalty=5000.0,
    )

    required_max = max(2000.0, 2.5 * result["eoq"], 2.5 * mean_demand * (mean_lead_days / 30.0))
    assert 80 <= quantities.size <= 120
    assert quantities[-1] >= required_max
    assert result["q_star"] > 2000.0
    assert result["q_star"] < quantities[-1]


def test_zero_volatility_zero_lead_and_full_cvar_are_finite():
    mean_demand = 10000.0
    scenarios = generate_scenarios(1000, mean_demand, 0, 0, 0, seed=42)
    quantities = build_quantity_grid(mean_demand, 0, 0, 50)
    stress_levels = delivery_stress_levels(0)
    parameters = {
        "base_price": 2500.0,
        "mean_demand": mean_demand,
        "mean_inflation": 0.0,
        "sigma_inflation": 0.0,
        "holding_cost": 50.0,
        "fixed_order_cost": 0.0,
        "stockout_penalty": 0.0,
        "risk_aversion": 1.0,
    }

    result = optimize_order_quantity(quantities, scenarios, **parameters)
    stress_result = delivery_stress_analysis(
        quantities,
        scenarios,
        base_price=parameters["base_price"],
        mean_lead_days=stress_levels,
        mean_inflation=parameters["mean_inflation"],
        sigma_inflation=parameters["sigma_inflation"],
        holding_cost=parameters["holding_cost"],
        fixed_order_cost=parameters["fixed_order_cost"],
        stockout_penalty=parameters["stockout_penalty"],
        risk_aversion=parameters["risk_aversion"],
    )

    assert np.all(scenarios["lead_days"] == 0)
    assert np.array_equal(stress_levels, np.arange(5.0))
    assert all(
        np.all(np.isfinite(value)) if isinstance(value, np.ndarray) else np.isfinite(value)
        for value in result.values()
    )
    assert all(np.all(np.isfinite(value)) for value in stress_result.values())


def test_mean_cvar_objective_selects_and_reports_consistent_optimum():
    scenarios = {
        "demand": np.full(100, 500.0),
        "lead_days": np.concatenate((np.zeros(95), np.full(5, 90.0))),
        "inflation_shock": np.zeros(100),
    }
    quantities = np.arange(50.0, 3001.0, 25.0)
    parameters = {
        "base_price": 2500.0,
        "mean_demand": 500.0,
        "mean_inflation": 0.0,
        "sigma_inflation": 0.0,
        "holding_cost": 50.0,
        "fixed_order_cost": 2500.0,
        "stockout_penalty": 200.0,
    }
    expected_only = optimize_order_quantity(quantities, scenarios, **parameters)
    risk_averse = optimize_order_quantity(quantities, scenarios, risk_aversion=0.8, **parameters)

    expected_objective = 0.2 * risk_averse["expected_costs"] + 0.8 * risk_averse["cvar_costs"]
    assert risk_averse["q_star"] == quantities[int(np.argmin(expected_objective))]
    assert np.allclose(risk_averse["objective_costs"], expected_objective)
    assert np.isclose(risk_averse["minimum_objective_value"], np.min(expected_objective))
    assert risk_averse["q_star"] > expected_only["q_star"]


def test_delivery_stress_has_exactly_five_levels():
    levels = delivery_stress_levels(15.0)

    assert levels.size == 5
    assert np.all(np.diff(levels) > 0)


def test_fallback_marks_reference_series_not_live():
    market = _fallback_data()

    assert market["source"] == "Yerel referans veri seti"
    assert "resmi" in market["message"].lower()
    assert "Canlı piyasa verisi alınamadı" in market["message"]
    assert "ValueError" not in market["message"]
    assert len(market["history"]) > 0
    assert market["history"]["Tarih"].iloc[0].strftime("%Y-%m-%d") == "2023-12-31"
    assert market["history"]["Tarih"].iloc[-1].strftime("%Y-%m-%d") == "2026-11-30"


def test_market_load_failure_is_logged_before_fallback(monkeypatch, caplog):
    class UnavailableTicker:
        def __init__(self, symbol):
            self.symbol = symbol

        def history(self, **kwargs):
            raise RuntimeError("simulated provider outage")

    monkeypatch.setitem(sys.modules, "yfinance", SimpleNamespace(Ticker=UnavailableTicker))

    with caplog.at_level(logging.ERROR, logger="data_loader"):
        market = load_aluminum_market_data()

    assert market["source"] == "Yerel referans veri seti"
    assert "simulated provider outage" in caplog.text


def test_invalid_scenarios_are_rejected():
    quantities = np.arange(50.0, 200.0, 50.0)

    try:
        optimize_order_quantity(
            quantities,
            {"demand": np.array([500.0]), "lead_days": np.array([10.0]), "inflation_shock": np.array([0.0, 1.0])},
            base_price=2500,
            mean_demand=500,
            mean_inflation=0.01,
            sigma_inflation=0.04,
            holding_cost=50,
            fixed_order_cost=2500,
            stockout_penalty=500,
        )
    except ValueError:
        return

    raise AssertionError("Tutarsız senaryo dizileri kabul edilmemelidir.")


def test_invalid_cost_parameters_are_rejected():
    scenarios = generate_scenarios(100, 500, 100, 0.04, 15, seed=42)

    try:
        optimize_order_quantity(
            np.array([50.0]), scenarios, base_price=-1, mean_demand=500,
            mean_inflation=0.01, sigma_inflation=0.04, holding_cost=50,
            fixed_order_cost=2500, stockout_penalty=500,
        )
    except ValueError:
        return

    raise AssertionError("Negatif birim fiyat kabul edilmemelidir.")


@pytest.mark.parametrize("mean_demand", [-1.0, np.nan, np.inf])
def test_optimizer_rejects_invalid_mean_demand(mean_demand):
    scenarios = generate_scenarios(100, 500, 100, 0.04, 15, seed=42)

    with pytest.raises(ValueError, match="Ortalama talep"):
        optimize_order_quantity(
            np.array([100.0, 200.0]),
            scenarios,
            base_price=2500.0,
            mean_demand=mean_demand,
            mean_inflation=0.01,
            sigma_inflation=0.04,
            holding_cost=50.0,
            fixed_order_cost=2500.0,
            stockout_penalty=500.0,
        )


def test_scenario_rejects_nan_or_non_integer_count():
    with pytest.raises(ValueError):
        generate_scenarios(100.5, 500, 100, 0.04, 15)

    with pytest.raises(ValueError):
        generate_scenarios(100, np.nan, 100, 0.04, 15)


def test_delivery_stress_analysis_returns_five_finite_monotonic_levels():
    scenarios = generate_scenarios(500, 500, 100, 0.04, 15, seed=42)
    quantities = build_quantity_grid(500.0, 15.0, 2500.0, 50.0)
    lead_levels = delivery_stress_levels(15.0)

    result = delivery_stress_analysis(
        quantities,
        scenarios,
        base_price=2500,
        mean_lead_days=lead_levels,
        mean_inflation=0.01,
        sigma_inflation=0.04,
        holding_cost=50,
        fixed_order_cost=2500,
        stockout_penalty=500,
    )

    assert lead_levels.size == 5
    assert result["expected_costs"].shape == (5, quantities.size)
    assert np.all(np.isfinite(result["expected_costs"]))
    assert np.all(np.isfinite(result["q_stars"]))
    assert np.all(np.isfinite(result["cvar_at_optimum"]))
    assert np.all(np.diff(result["expected_costs"], axis=0) >= -1e-10)


def test_crn_invariance_between_normal_and_student_t_at_alpha_zero():
    normal_scenarios = generate_scenarios(
        10000, 500, 100, 0.04, 15, distribution="Normal Dağılım", seed=42
    )
    student_scenarios = generate_scenarios(
        10000, 500, 100, 0.04, 15, distribution="Student-t Dağılımı", seed=42
    )

    assert np.array_equal(normal_scenarios["demand"], student_scenarios["demand"])
    assert np.array_equal(normal_scenarios["lead_uniform"], student_scenarios["lead_uniform"])
    assert np.array_equal(normal_scenarios["lead_days"], student_scenarios["lead_days"])
    assert not np.array_equal(
        normal_scenarios["inflation_shock"], student_scenarios["inflation_shock"]
    )
    assert np.corrcoef(
        normal_scenarios["inflation_shock"], student_scenarios["inflation_shock"]
    )[0, 1] > 0.85

    quantities = build_quantity_grid(500.0, 15.0, 2500.0, 50.0)
    common = {
        "base_price": 2500.0,
        "mean_demand": 500.0,
        "mean_inflation": 0.01,
        "sigma_inflation": 0.04,
        "holding_cost": 50.0,
        "fixed_order_cost": 2500.0,
        "stockout_penalty": 500.0,
        "risk_aversion": 0.0,
    }
    normal_result = optimize_order_quantity(quantities, normal_scenarios, **common)
    student_result = optimize_order_quantity(quantities, student_scenarios, **common)

    assert normal_result["q_star"] == student_result["q_star"]
    expected_cost_differences = (
        normal_result["expected_costs"] - student_result["expected_costs"]
    )
    assert np.allclose(expected_cost_differences, expected_cost_differences[0], atol=1e-8)


def test_mat4901_continuity_without_stockout_or_lead_time():
    """MAT 4901 (λL=0, c_s=0, Q=100..2000 adım 50, TL bazlı) süreklilik testi.

    -0.95 enflasyon alt sınırı devreye girmediğinde, λL=0 ve c_s=0 altında beklenen
    toplam maliyet E[TC(Q)] = E[P0(1+i)D] + h*Q/2 + K*E[D]/Q biçimine indirgenir;
    örneklem ortalaması E[D] ile teorik EOQ noktasının en yakın ızgara adayına düşer.
    """
    quantities = np.arange(100.0, 2001.0, 50.0)
    mean_demand = 500.0
    mean_inflation = 0.03
    sigma_inflation = 0.05
    base_price = 80000.0
    holding_cost = 1500.0
    fixed_order_cost = 75000.0

    scenarios = generate_scenarios(
        10000, mean_demand, 100.0, sigma_inflation, 0.0, distribution="Normal Dağılım", seed=42
    )
    assert np.all(scenarios["lead_days"] == 0.0)
    raw_inflation = mean_inflation + sigma_inflation * scenarios["inflation_shock"]
    assert np.all(raw_inflation > -0.95)

    result = optimize_order_quantity(
        quantities,
        scenarios,
        base_price=base_price,
        mean_demand=mean_demand,
        mean_inflation=mean_inflation,
        sigma_inflation=sigma_inflation,
        holding_cost=holding_cost,
        fixed_order_cost=fixed_order_cost,
        stockout_penalty=0.0,
        risk_aversion=0.0,
    )

    sample_mean_purchase = float(np.mean(base_price * (1.0 + raw_inflation) * scenarios["demand"]))
    sample_mean_demand = float(np.mean(scenarios["demand"]))
    analytic_expected = (
        sample_mean_purchase
        + holding_cost * quantities / 2.0
        + fixed_order_cost * sample_mean_demand / quantities
    )
    assert np.allclose(result["expected_costs"], analytic_expected)
    assert result["q_star"] == quantities[int(np.argmin(analytic_expected))]
