"""Reproduce one-factor earnings and cash-flow sensitivities."""

import copy
import csv
import json
from quarterly_model import ROOT, load_sources, calibration, calculate


def main():
    _, financials = load_sources()
    calibrated = calibration(financials)
    cases = json.loads((ROOT / "data/model_assumptions.json").read_text())["cases"]
    base = calculate(financials, calibrated, cases[0])["annual"]
    changes = [
        ("Opening-cohort delivery: 70% to 60%", "cohort_fraction", 0.60, "set"),
        (
            "Delay 20% of scheduled cohort delivery each forecast quarter",
            "delay_fraction",
            0.20,
            "set",
        ),
        ("Repeat 75% of 2025 margin recovery", "seasonal_factor", 0.75, "set"),
        ("Extra 100bp price/cost improvement in Q2-Q4", "price_cost_bps", 100, "add"),
        ("DSO +1 day", "dso", 1, "add"),
        ("DIO +1 day", "dio", 1, "add"),
        ("DPO +1 day", "dpo", 1, "add"),
        (
            "Deferred revenue / quarterly sales at FY2025 Q4 level",
            "deferred_ratio",
            calibrated["prior_deferred_ratio"],
            "set",
        ),
        (
            "Deferred revenue / quarterly sales at Q1 2026 level",
            "deferred_ratio",
            calibrated["latest_deferred_ratio"],
            "set",
        ),
        ("Deferred revenue / quarterly sales +0.10", "deferred_ratio", 0.10, "add"),
    ]
    sensitivities = []
    for label, key, value, mode in changes:
        assumptions = copy.deepcopy(cases[0])
        for i in (1, 2, 3):
            assumptions[key][i] = value if mode == "set" else assumptions[key][i] + value
        result = calculate(financials, calibrated, assumptions)["annual"]
        sensitivities.append(
            dict(
                change=label,
                parameter=key,
                value=value,
                mode=mode,
                revenue=result["revenue"],
                eps=result["adjusted_eps"],
                fcf=result["adjusted_fcf"],
                delta_revenue=result["revenue"] - base["revenue"],
                delta_eps=result["adjusted_eps"] - base["adjusted_eps"],
                delta_fcf=result["adjusted_fcf"] - base["adjusted_fcf"],
            )
        )
    with (ROOT / "outputs/one_factor_sensitivity.csv").open("w", newline="") as f:
        w = csv.DictWriter(f, fieldnames=list(sensitivities[0]))
        w.writeheader()
        w.writerows(sensitivities)
    print("Saved 10 one-factor sensitivity cases.")


if __name__ == "__main__":
    main()
