"""Historical valuation, endpoint scenarios and required-return calculations."""

from __future__ import annotations
import csv
import json
from quarterly_model import ROOT, load_sources, calibration, calculate

ASOF = "2026-06-10"


def inputs():
    """Load the published valuation assumptions."""
    return json.loads((ROOT / "data/valuation_inputs.json").read_text())


def endpoint(inputs, case):
    """Translate operating assumptions into endpoint earnings and price returns."""
    common = inputs["common"]
    market = inputs["market"]
    company = inputs["company"]
    revenue = company["fy2025_revenue"] * (1 + case["organic_cagr"]) ** common["growth_years"]
    operating_profit = revenue * case["operating_margin"]
    amortization = common["intangible_amortization"]
    net_interest = common["net_interest"]
    gaap_pretax = operating_profit - amortization - net_interest
    tax = gaap_pretax * common["tax_rate"]
    gaap_net_income = gaap_pretax - tax
    adjusted_net_income = gaap_net_income + amortization
    shares = (
        common["starting_diluted_shares"]
        + common["annual_share_dilution"] * common["dilution_years"]
    )
    eps = adjusted_net_income / shares
    terminal_price = eps * case["terminal_pe"]
    required_return_factor = (1 + common["price_return_hurdle"]) ** common["holding_years"]
    required_eps = market["price"] * required_return_factor / case["terminal_pe"]
    required_ebit = (
        (required_eps * shares - amortization) / (1 - common["tax_rate"])
        + amortization
        + net_interest
    )
    return dict(
        name=case["name"],
        **{k: case[k] for k in ["organic_cagr", "operating_margin", "terminal_pe"]},
        revenue=revenue,
        adjusted_ebit=operating_profit,
        intangible_amortization=amortization,
        net_interest=net_interest,
        gaap_pretax=gaap_pretax,
        tax=tax,
        gaap_net_income=gaap_net_income,
        adjusted_net_income=adjusted_net_income,
        diluted_shares=shares,
        adjusted_eps=eps,
        terminal_price=terminal_price,
        cumulative_price_return=terminal_price / market["price"] - 1,
        annualized_price_return=(terminal_price / market["price"]) ** (1 / common["holding_years"])
        - 1,
        hurdle_consistent_entry_price=terminal_price / required_return_factor,
        required_terminal_pe=market["price"] * required_return_factor / eps,
        required_2030_eps=required_eps,
        required_margin=required_ebit / revenue,
        required_growth=(required_ebit / case["operating_margin"] / company["fy2025_revenue"])
        ** (1 / common["growth_years"])
        - 1,
        remaining_growth_from_2026=(revenue / company["fy2026_revenue_midpoint"]) ** 0.25 - 1,
    )


def main():
    assumptions = inputs()
    _, financials = load_sources()
    calibrated = calibration(financials)
    quarterly_cases = json.loads((ROOT / "data/model_assumptions.json").read_text())["cases"]
    quarterly = [calculate(financials, calibrated, case) for case in quarterly_cases]
    if len(quarterly) != len(assumptions["cases"]):
        raise ValueError("Quarterly and valuation cases must have the same length")
    for result, case in zip(quarterly, assumptions["cases"]):
        result["name"] = case["name"]
    future = [endpoint(assumptions, case) for case in assumptions["cases"]]
    market = assumptions["market"]
    base = quarterly[0]["annual"]
    market_cap = market["price"] * market["ordinary_shares"]
    net_debt = market["debt"] - market["cash"]
    peer_eps = (
        market["peer_fy2026_guidance_eps_low"] + market["peer_fy2026_guidance_eps_high"]
    ) / 2
    metrics = dict(
        price=market["price"],
        market_cap_proxy=market_cap,
        net_debt_proxy=net_debt,
        enterprise_value_proxy=market_cap + net_debt,
        price_to_company_guidance=market["price"] / market["fy2026_guidance_eps"],
        price_to_model_eps=market["price"] / base["adjusted_eps"],
        fcf_yield=base["adjusted_fcf"] / market_cap,
        peer_eps_midpoint=peer_eps,
        peer_price_to_guidance=market["peer_price"] / peer_eps,
        guidance_pe_premium=(market["price"] / market["fy2026_guidance_eps"])
        / (market["peer_price"] / peer_eps)
        - 1,
    )
    company = endpoint(
        assumptions,
        dict(
            name=f"Midpoint growth and {assumptions['company']['operating_margin_target']:.0%} margin threshold translated",
            organic_cagr=round(
                (
                    assumptions["company"]["organic_cagr_low"]
                    + assumptions["company"]["organic_cagr_high"]
                )
                / 2,
                12,
            ),
            operating_margin=assumptions["company"]["operating_margin_target"],
            terminal_pe=assumptions["cases"][0]["terminal_pe"],
        ),
    )
    sensitivity = [
        endpoint(assumptions, dict(assumptions["cases"][0], terminal_pe=p))
        for p in [25, 30, 35, 40]
    ]
    checks = {
        "market_observation_matches_cutoff": assumptions["sources"]["prices"]["observation_date"]
        == ASOF,
        "all_company_evidence_before_cutoff": all(
            s.get("publication_date", s.get("available_version_date", ASOF)) <= ASOF
            for s in assumptions["sources"].values()
        ),
        "EPS_reconciles_to_diluted_shares": abs(
            future[0]["adjusted_eps"] * future[0]["diluted_shares"]
            - future[0]["adjusted_net_income"]
        )
        < 1e-8,
        "base_aftertax_bridge": abs(
            future[0]["adjusted_net_income"]
            - (future[0]["adjusted_ebit"] - future[0]["net_interest"] - future[0]["tax"])
        )
        < 1e-8,
        "hurdle_entry_price_reconciles": abs(
            (future[0]["terminal_price"] / future[0]["hurdle_consistent_entry_price"])
            ** (1 / assumptions["common"]["holding_years"])
            - 1
            - assumptions["common"]["price_return_hurdle"]
        )
        < 1e-10,
        "required_PE_reconciles": abs(
            (future[0]["adjusted_eps"] * future[0]["required_terminal_pe"] / market["price"])
            ** (1 / assumptions["common"]["holding_years"])
            - 1
            - assumptions["common"]["price_return_hurdle"]
        )
        < 1e-10,
        "multiple_changes_return_not_EPS": all(
            abs(result["adjusted_eps"] - future[0]["adjusted_eps"]) < 1e-10
            for result in sensitivity
        ),
    }
    # Recalculate the backsolved growth and margin to confirm the required return.
    for key, output in [
        ("organic_cagr", "required_growth"),
        ("operating_margin", "required_margin"),
    ]:
        test = endpoint(assumptions, dict(assumptions["cases"][0], **{key: future[0][output]}))
        checks["reverse_" + key] = (
            abs(test["annualized_price_return"] - assumptions["common"]["price_return_hurdle"])
            < 1e-10
        )
    if not all(checks.values()):
        raise AssertionError(checks)
    result = dict(
        inputs=assumptions,
        market_metrics=metrics,
        quarterly_cases=quarterly,
        long_term_cases=future,
        management_reference=company,
        terminal_multiple_sensitivity=sensitivity,
        checks=checks,
    )
    (ROOT / "outputs/investment_view.json").write_text(json.dumps(result, indent=2))
    with (ROOT / "outputs/valuation_scenarios.csv").open("w", newline="") as f:
        w = csv.DictWriter(f, fieldnames=list(future[0]))
        w.writeheader()
        w.writerows(future)
    print(f"Saved valuation results for {len(future)} cases ({len(checks)} checks passed).")


if __name__ == "__main__":
    main()
