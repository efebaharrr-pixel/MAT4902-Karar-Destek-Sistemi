"""MAT 4902 - Tek kaynak gerceklik (SSOT) deney calistirma betigi.

Dogrudan data_loader.py ve simulation_engine.py modullerini cagirir.
Tum deney ciktisi _build/ altina, teslim dosyalari teslim_mat4902/ altina kaydedilir.
"""

from __future__ import annotations

import datetime as dt
from importlib.metadata import version as package_version
import json
import re
import sys
import subprocess
import time
from pathlib import Path

import numpy as np
import pandas as pd

BUILD_DIR = Path(__file__).resolve().parent
PROJECT_DIR = BUILD_DIR.parent
sys.path.insert(0, str(PROJECT_DIR))

from data_loader import load_aluminum_market_data  # noqa: E402
from simulation_engine import (  # noqa: E402
    DEFAULT_SEED,
    STUDENT_T_DF,
    build_quantity_grid,
    delivery_stress_analysis,
    delivery_stress_levels,
    generate_scenarios,
    optimize_order_quantity,
)


def _market_defaults(price: float, mean_return: float, volatility: float) -> tuple[float, float, float]:
    return (
        float(np.clip(price, 500, 5000)),
        float(np.clip(mean_return, -0.2, 0.5)),
        float(np.clip(volatility, 0.0, 0.5)),
    )


def _run_one_preset(name: str, params: dict) -> dict:
    quantities = build_quantity_grid(
        float(params["mean_demand"]),
        float(params["mean_lead"]),
        float(params["fixed_cost"]),
        float(params["holding_cost"]),
    )
    scenarios = generate_scenarios(
        n_scenarios=int(params["scenario_count"]),
        mu_demand=float(params["mean_demand"]),
        sigma_demand=float(params["demand_sigma"]),
        sigma_inflation=float(params["inflation_sigma"]),
        mean_lead_days=float(params["mean_lead"]),
        distribution=params["inflation_distribution"],
        seed=DEFAULT_SEED,
    )
    res = optimize_order_quantity(
        quantities,
        scenarios,
        base_price=float(params["base_price"]),
        mean_demand=float(params["mean_demand"]),
        mean_inflation=float(params["mean_inflation"]),
        sigma_inflation=float(params["inflation_sigma"]),
        holding_cost=float(params["holding_cost"]),
        fixed_order_cost=float(params["fixed_cost"]),
        stockout_penalty=float(params["stockout_penalty"]),
        risk_aversion=float(params["risk_aversion"]),
    )
    stress_means = delivery_stress_levels(float(params["mean_lead"]))
    stress = delivery_stress_analysis(
        quantities,
        scenarios,
        base_price=float(params["base_price"]),
        mean_lead_days=stress_means,
        mean_inflation=float(params["mean_inflation"]),
        sigma_inflation=float(params["inflation_sigma"]),
        holding_cost=float(params["holding_cost"]),
        fixed_order_cost=float(params["fixed_cost"]),
        stockout_penalty=float(params["stockout_penalty"]),
        risk_aversion=float(params["risk_aversion"]),
    )

    cost_gap = float(res["eoq_expected_cost"] - res["minimum_expected_cost"])
    cost_gap_pct = (
        100.0 * cost_gap / float(res["eoq_expected_cost"])
        if res["eoq_expected_cost"]
        else 0.0
    )
    risk_premium = float(res["minimum_objective_value"] - res["minimum_expected_cost"])

    # Histogram bins (45 bins) for compact lossless plotting from results.json
    hist_counts, hist_edges = np.histogram(res["optimum_costs"], bins=45)

    return {
        "name": name,
        "params": params,
        "q_grid_size": int(quantities.size),
        "q_min": float(quantities[0]),
        "q_max": float(quantities[-1]),
        "quantities": [float(v) for v in quantities],
        "expected_costs": [float(v) for v in res["expected_costs"]],
        "cvar_costs": [float(v) for v in res["cvar_costs"]],
        "objective_costs": [float(v) for v in res["objective_costs"]],
        "hist_counts": [int(v) for v in hist_counts],
        "hist_edges": [float(v) for v in hist_edges],
        "q_star": float(res["q_star"]),
        "minimum_expected_cost": float(res["minimum_expected_cost"]),
        "minimum_objective_value": float(res["minimum_objective_value"]),
        "var_95": float(res["var_95"]),
        "cvar_95": float(res["cvar_95"]),
        "eoq": float(res["eoq"]),
        "eoq_expected_cost": float(res["eoq_expected_cost"]),
        "cost_gap": cost_gap,
        "cost_gap_pct": float(cost_gap_pct),
        "risk_premium": risk_premium,
        "opt_cost_std": float(np.std(res["optimum_costs"], ddof=1)),
        "opt_cost_min": float(np.min(res["optimum_costs"])),
        "opt_cost_max": float(np.max(res["optimum_costs"])),
        "opt_cost_median": float(np.median(res["optimum_costs"])),
        "stress": {
            "lead_means": [float(v) for v in stress_means],
            "q_stars": [float(v) for v in stress["q_stars"]],
            "expected_at_optimum": [float(v) for v in stress["expected_at_optimum"]],
            "cvar_at_optimum": [float(v) for v in stress["cvar_at_optimum"]],
            "expected_costs_matrix": [
                [float(x) for x in row] for row in stress["expected_costs"]
            ],
        },
    }


def _benchmark_runtime(params: dict, repeats: int = 5) -> dict:
    def _one_pass() -> None:
        quantities = build_quantity_grid(
            float(params["mean_demand"]),
            float(params["mean_lead"]),
            float(params["fixed_cost"]),
            float(params["holding_cost"]),
        )
        scenarios = generate_scenarios(
            n_scenarios=int(params["scenario_count"]),
            mu_demand=float(params["mean_demand"]),
            sigma_demand=float(params["demand_sigma"]),
            sigma_inflation=float(params["inflation_sigma"]),
            mean_lead_days=float(params["mean_lead"]),
            distribution=params["inflation_distribution"],
            seed=DEFAULT_SEED,
        )
        optimize_order_quantity(
            quantities,
            scenarios,
            base_price=float(params["base_price"]),
            mean_demand=float(params["mean_demand"]),
            mean_inflation=float(params["mean_inflation"]),
            sigma_inflation=float(params["inflation_sigma"]),
            holding_cost=float(params["holding_cost"]),
            fixed_order_cost=float(params["fixed_cost"]),
            stockout_penalty=float(params["stockout_penalty"]),
            risk_aversion=float(params["risk_aversion"]),
        )
        stress_means = delivery_stress_levels(float(params["mean_lead"]))
        delivery_stress_analysis(
            quantities,
            scenarios,
            base_price=float(params["base_price"]),
            mean_lead_days=stress_means,
            mean_inflation=float(params["mean_inflation"]),
            sigma_inflation=float(params["inflation_sigma"]),
            holding_cost=float(params["holding_cost"]),
            fixed_order_cost=float(params["fixed_cost"]),
            stockout_penalty=float(params["stockout_penalty"]),
            risk_aversion=float(params["risk_aversion"]),
        )

    # 1 warm-up run
    _one_pass()

    timings_ms: list[float] = []
    for _ in range(repeats):
        t0 = time.perf_counter()
        _one_pass()
        timings_ms.append((time.perf_counter() - t0) * 1000.0)

    return {
        "n_scenarios": int(params["scenario_count"]),
        "warmup_runs": 1,
        "timed_runs": repeats,
        "timings_ms": [round(t, 2) for t in timings_ms],
        "mean_ms": float(np.mean(timings_ms)),
        "std_ms": float(np.std(timings_ms, ddof=1)) if len(timings_ms) > 1 else 0.0,
        "min_ms": float(np.min(timings_ms)),
        "max_ms": float(np.max(timings_ms)),
    }


def _run_pytest() -> dict:
    result = subprocess.run(
        [sys.executable, "-m", "pytest", "-v"],
        cwd=PROJECT_DIR,
        capture_output=True,
        text=True,
        encoding="utf-8",
        errors="replace",
        check=False,
    )
    test_output = result.stdout + result.stderr
    (BUILD_DIR / "pytest_log.txt").write_text(test_output, encoding="utf-8")
    print(test_output, end="" if test_output.endswith("\n") else "\n")
    if result.returncode != 0:
        raise RuntimeError(f"pytest başarısız oldu (exit={result.returncode}); deney çıktıları üretilmedi.")

    status_lines = [
        line
        for line in result.stdout.splitlines()
        if re.search(r"\b(PASSED|FAILED|ERROR|SKIPPED|XFAIL|XPASS)\b", line)
    ]
    passed = sum(" PASSED" in line for line in status_lines)
    failed = sum(any(f" {status}" in line for status in ("FAILED", "ERROR", "XPASS")) for line in status_lines)
    return {
        "passed": passed,
        "failed": failed,
        "total": len(status_lines),
        "tests": [line.strip().split()[0] for line in status_lines],
    }


def main() -> None:
    pytest_info = _run_pytest()
    now = dt.datetime.now()
    market = load_aluminum_market_data()
    history_df: pd.DataFrame = market["history"].copy()
    dates_str = [pd.Timestamp(d).strftime("%Y-%m-%d") for d in history_df["Tarih"]]
    prices_list = [float(p) for p in history_df["Fiyat (USD/ton)"]]
    is_live = market["source"].startswith("Yahoo Finance (ALI=F")

    market_price, market_return, market_volatility = _market_defaults(
        market["price"], market["mean_return"], market["volatility"]
    )

    base_defaults = {
        "data_mode": "Piyasa/Referans Verisi",
        "base_price": market_price,
        "mean_demand": 500,
        "demand_sigma": 100,
        "mean_inflation": market_return,
        "inflation_sigma": market_volatility,
        "fixed_cost": 2500,
        "holding_cost": 50,
        "mean_lead": 15,
        "stockout_penalty": 500,
        "risk_aversion": 0.0,
        "inflation_distribution": "Normal Dağılım",
        "scenario_count": 10000,
    }

    crisis_params = dict(base_defaults)
    crisis_params["inflation_sigma"] = float(min(0.5, max(0.2, market_volatility)))
    crisis_params["demand_sigma"] = int(
        min(3000, max(100, int(round(base_defaults["mean_demand"] * 0.25 / 25) * 25)))
    )
    crisis_params["mean_lead"] = 45
    crisis_params["inflation_distribution"] = "Student-t Dağılımı"

    risk_averse_params = dict(base_defaults)
    risk_averse_params["risk_aversion"] = 0.5

    presets = {
        "Baz Piyasa Senaryosu": _run_one_preset("Baz Piyasa Senaryosu", base_defaults),
        "Kriz / Kalın Kuyruk Senaryosu": _run_one_preset("Kriz / Kalın Kuyruk Senaryosu", crisis_params),
        "Riskten Kaçınan Yönetim": _run_one_preset("Riskten Kaçınan Yönetim", risk_averse_params),
    }

    # Check alpha=0 analytical invariance: Normal vs Student-t with identical other params
    base_student_params = dict(base_defaults)
    base_student_params["inflation_distribution"] = "Student-t Dağılımı"
    base_student_check = _run_one_preset("Baz + Student-t (alpha=0 Kontrol)", base_student_params)

    benchmark = _benchmark_runtime(base_defaults, repeats=5)

    output = {
        "meta": {
            "run_timestamp": now.strftime("%Y-%m-%d %H:%M:%S"),
            "run_date_tr": now.strftime("%d.%m.%Y"),
            "default_seed": DEFAULT_SEED,
            "student_t_df": STUDENT_T_DF,
            "live_url": "https://mat4902-aluminyum-dss.streamlit.app/",
            "submission_date": "03.01.2027",
            "python_version": sys.version.split()[0],
            "ui_screenshot_date": "18.12.2026",
            "package_versions": {
                package: package_version(package)
                for package in ("numpy", "pandas", "plotly", "streamlit", "yfinance", "pytest")
            },
        },
        "market": {
            "is_live": is_live,
            "mode_label": "Canlı ALI=F (COMEX)" if is_live else "Yerel referans veri seti",
            "source": market["source"],
            "message": market["message"],
            "n_obs": len(prices_list),
            "date_start": dates_str[0],
            "date_end": dates_str[-1],
            "last_price": float(market["price"]),
            "mean_price": float(np.mean(prices_list)),
            "min_price": float(np.min(prices_list)),
            "max_price": float(np.max(prices_list)),
            "mean_return": float(market["mean_return"]),
            "volatility": float(market["volatility"]),
            "clipped_defaults": {
                "base_price": market_price,
                "mean_inflation": market_return,
                "inflation_sigma": market_volatility,
            },
            "dates": dates_str,
            "prices": prices_list,
        },
        "base_defaults": base_defaults,
        "scenarios": presets,
        "invariance_check": {
            "base_normal_q_star": presets["Baz Piyasa Senaryosu"]["q_star"],
            "base_student_q_star": base_student_check["q_star"],
            "base_normal_var_95": presets["Baz Piyasa Senaryosu"]["var_95"],
            "base_student_var_95": base_student_check["var_95"],
            "base_normal_cvar_95": presets["Baz Piyasa Senaryosu"]["cvar_95"],
            "base_student_cvar_95": base_student_check["cvar_95"],
        },
        "benchmark": benchmark,
        "pytest": pytest_info,
    }

    results_path = BUILD_DIR / "results.json"
    results_path.write_text(json.dumps(output, ensure_ascii=False, indent=2), encoding="utf-8")

    # Save 3 UTF-8 BOM CSV files
    scen_rows = []
    for key, sc in presets.items():
        p = sc["params"]
        scen_rows.append(
            {
                "Senaryo": key,
                "Dağılım": p["inflation_distribution"],
                "α": p["risk_aversion"],
                "σi": p["inflation_sigma"],
                "σD (ton)": p["demand_sigma"],
                "λL (gün)": p["mean_lead"],
                "Q* (ton)": sc["q_star"],
                "EOQ (ton)": sc["eoq"],
                "E[TC(Q*)] (USD)": sc["minimum_expected_cost"],
                "J(Q*) (USD)": sc["minimum_objective_value"],
                "VaR %95 (USD)": sc["var_95"],
                "CVaR %95 (USD)": sc["cvar_95"],
                "EOQ E[TC] (USD)": sc["eoq_expected_cost"],
                "EOQ Farkı (USD)": sc["cost_gap"],
                "EOQ Farkı (%)": sc["cost_gap_pct"],
                "Risk Primi (USD)": sc["risk_premium"],
                "Veri Kaynağı": market["source"],
                "Tarih": now.strftime("%d.%m.%Y"),
            }
        )
    pd.DataFrame(scen_rows).to_csv(
        BUILD_DIR / "senaryo_karsilastirma.csv", index=False, encoding="utf-8-sig"
    )

    base_stress = presets["Baz Piyasa Senaryosu"]["stress"]
    stress_rows = []
    for i, lm in enumerate(base_stress["lead_means"]):
        stress_rows.append(
            {
                "Ortalama Teslimat λL (gün)": lm,
                "Optimum Q* (ton)": base_stress["q_stars"][i],
                "Beklenen Maliyet E[TC(Q*)] (USD)": base_stress["expected_at_optimum"][i],
                "CVaR %95 (USD)": base_stress["cvar_at_optimum"][i],
            }
        )
    pd.DataFrame(stress_rows).to_csv(
        BUILD_DIR / "teslimat_stres_analizi.csv", index=False, encoding="utf-8-sig"
    )

    pd.DataFrame({"Tarih": dates_str, "Fiyat (USD/ton)": prices_list}).to_csv(
        BUILD_DIR / "piyasa_tarihsel_seri.csv", index=False, encoding="utf-8-sig"
    )

    print("=== EXPERIMENTS COMPLETE ===")
    print(f"Data mode: {output['market']['mode_label']} | n={len(prices_list)} | {dates_str[0]} -> {dates_str[-1]}")
    print(f"Last price: ${output['market']['last_price']:,.2f}/ton | mean_ret={output['market']['mean_return']:.5f} | vol={output['market']['volatility']:.5f}")
    for key, sc in presets.items():
        print(
            f"  [{key}] Q*={sc['q_star']:.2f} | EOQ={sc['eoq']:.2f} | "
            f"E[TC]={sc['minimum_expected_cost']:,.2f} | J={sc['minimum_objective_value']:,.2f} | "
            f"VaR={sc['var_95']:,.2f} | CVaR={sc['cvar_95']:,.2f} | "
            f"Gap={sc['cost_gap']:,.2f} ({sc['cost_gap_pct']:+.2f}%) | RP={sc['risk_premium']:,.2f}"
        )
    print(f"Benchmark (N=10000, mean of 5): {benchmark['mean_ms']:.2f} ms (std={benchmark['std_ms']:.2f} ms)")
    if pytest_info:
        print(f"Pytest: {pytest_info['passed']} passed, {pytest_info['failed']} failed")


if __name__ == "__main__":
    main()
