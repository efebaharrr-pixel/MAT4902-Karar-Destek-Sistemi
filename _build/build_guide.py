"""Render the defense guide from the latest experiment results."""

from __future__ import annotations

import json
import re
from pathlib import Path


BUILD_DIR = Path(__file__).resolve().parent
if BUILD_DIR.parent.name == "teslim_mat4902":
    PROJECT_DIR = BUILD_DIR.parent.parent
    OUT_DIR = BUILD_DIR.parent
else:
    PROJECT_DIR = BUILD_DIR.parent
    OUT_DIR = PROJECT_DIR / "teslim_mat4902"


def tr_num(value: float, decimals: int = 0) -> str:
    formatted = f"{value:,.{decimals}f}"
    return formatted.translate(str.maketrans({",": ".", ".": ","}))


def tr_usd(value: float, decimals: int = 0) -> str:
    sign = "-" if value < 0 else ""
    return f"{sign}${tr_num(abs(value), decimals)}"


def tr_pct(value: float, decimals: int = 2) -> str:
    return f"%{tr_num(value, decimals)}"


def build_guide(results: dict) -> str:
    base = results["scenarios"]["Baz Piyasa Senaryosu"]
    crisis = results["scenarios"]["Kriz / Kalın Kuyruk Senaryosu"]
    risk = results["scenarios"]["Riskten Kaçınan Yönetim"]
    stress = base["stress"]
    tests = results["pytest"]
    test_names = tests["tests"]

    values = {
        "run_date": results["meta"]["run_date_tr"],
        "capture_date": results["meta"]["ui_screenshot_date"],
        "seed": str(results["meta"]["default_seed"]),
        "scenario_count": tr_num(base["params"]["scenario_count"]),
        "market_mode": results["market"]["mode_label"],
        "last_price": tr_usd(results["market"]["last_price"], 2),
        "tests_passed": str(tests["passed"]),
        "tests_total": str(tests["total"]),
        "tests_project": str(sum(name.startswith("test_project.py::") for name in test_names)),
        "tests_app": str(sum(name.startswith("test_app.py::") for name in test_names)),
        "benchmark_mean": tr_num(results["benchmark"]["mean_ms"], 2),
        "benchmark_std": tr_num(results["benchmark"]["std_ms"], 2),
        "base_q": tr_num(base["q_star"], 2),
        "eoq": tr_num(base["eoq"], 2),
        "base_gap": tr_usd(base["cost_gap"], 2),
        "base_gap_pct": tr_pct(base["cost_gap_pct"], 2),
        "crisis_q": tr_num(crisis["q_star"], 2),
        "crisis_gap": tr_usd(crisis["cost_gap"], 2),
        "crisis_gap_pct": tr_pct(crisis["cost_gap_pct"], 2),
        "risk_q": tr_num(risk["q_star"], 2),
        "risk_premium": tr_usd(risk["risk_premium"], 2),
        "risk_expected_delta": tr_usd(
            risk["minimum_expected_cost"] - base["minimum_expected_cost"], 2
        ),
        "risk_cvar_delta": tr_usd(base["cvar_95"] - risk["cvar_95"], 2),
        "stress_lead_low": tr_num(stress["lead_means"][0], 1),
        "stress_lead_high": tr_num(stress["lead_means"][-1], 1),
        "stress_q_low": tr_num(stress["q_stars"][0], 2),
        "stress_q_high": tr_num(stress["q_stars"][-1], 2),
        "stress_cvar_low": f"{tr_usd(stress['cvar_at_optimum'][0] / 1e6, 2)}M",
        "stress_cvar_high": f"{tr_usd(stress['cvar_at_optimum'][-1] / 1e6, 2)}M",
    }

    template = (BUILD_DIR / "guide_template.md").read_text(encoding="utf-8")
    rendered = template
    for key, value in values.items():
        rendered = rendered.replace("{{" + key + "}}", value)

    unresolved = re.findall(r"\{\{[a-z_]+\}\}", rendered)
    if unresolved:
        raise ValueError(f"Rehber şablonunda çözümlenmemiş alanlar var: {sorted(set(unresolved))}")
    return rendered


def main() -> None:
    results = json.loads((BUILD_DIR / "results.json").read_text(encoding="utf-8"))
    guide = build_guide(results)
    output_path = OUT_DIR / "MAT4902_Savunma_Rehberi.md"
    output_path.write_text(guide, encoding="utf-8")
    print(f"Defense guide built: {output_path}")


if __name__ == "__main__":
    main()