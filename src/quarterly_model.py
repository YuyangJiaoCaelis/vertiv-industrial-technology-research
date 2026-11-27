"""Quarterly revenue, earnings and cash-flow model. Amounts are USD millions."""

from __future__ import annotations

import copy
import csv
import hashlib
import json
import math
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
CUTOFF = "2026-06-10"
PERIODS = ["2026Q1", "2026Q2", "2026Q3", "2026Q4"]
DAYS = [90, 91, 92, 92]


def load_sources():
    with (ROOT / "data/source_financials.csv").open(encoding="utf-8", newline="") as source:
        rows = list(csv.DictReader(source))
    values = {}
    for r in rows:
        key = (r["metric"], r["period"])
        if key in values:
            raise ValueError(f"Duplicate canonical source key: {key}")
        values[key] = float(r["value"])
    return rows, values


def calibration(financials):
    """Derive quarterly assumptions from issuer results and guidance."""

    def value(metric, period):
        return financials[metric, period]

    q1 = "2026Q1"
    q1_revenue = value("revenue", q1)
    q2_revenue = (
        value("guidance_revenue_low", "2026Q2") + value("guidance_revenue_high", "2026Q2")
    ) / 2
    fy_revenue = (
        value("guidance_revenue_low", "2026FY") + value("guidance_revenue_high", "2026FY")
    ) / 2
    q2_operating_profit = value("guidance_reconciliation_adjusted_operating_profit", "2026Q2")
    fy_operating_profit = value("guidance_reconciliation_adjusted_operating_profit", "2026FY")
    h2_revenue = fy_revenue - q1_revenue - q2_revenue
    q3_weight = value("revenue", "2025Q3") / (
        value("revenue", "2025Q3") + value("revenue", "2025Q4")
    )
    reference_revenue = [
        q1_revenue,
        q2_revenue,
        h2_revenue * q3_weight,
        h2_revenue * (1 - q3_weight),
    ]
    margin_spread = [0, 0] + [
        value("adjusted_operating_profit", period) / value("revenue", period)
        - value("adjusted_operating_profit", "2025Q2") / value("revenue", "2025Q2")
        for period in ["2025Q3", "2025Q4"]
    ]
    q2_margin = q2_operating_profit / q2_revenue
    seasonal_factor = (
        fy_operating_profit
        - value("adjusted_operating_profit", q1)
        - q2_operating_profit
        - q2_margin * h2_revenue
    ) / sum(reference_revenue[i] * margin_spread[i] for i in (2, 3))
    # Reference delivery assumptions used to calibrate other business to guidance.
    backlog = value("backlog", "2025FY")
    q1_old_share = 0.85
    cohort_fraction = 0.70
    q1_old = q1_revenue * q1_old_share
    old_future = backlog * cohort_fraction - q1_old
    weights = [0] + [x / (fy_revenue - q1_revenue) for x in reference_revenue[1:]]
    new_business = [q1_revenue - q1_old] + [
        reference_revenue[i] - old_future * weights[i] for i in (1, 2, 3)
    ]
    contribution_margin = (
        value("adjusted_operating_profit", "2025Q4") - value("adjusted_operating_profit", "2025Q3")
    ) / (value("revenue", "2025Q4") - value("revenue", "2025Q3"))
    q2_interest = value("guidance_reconciliation_adjusted_net_interest", "2026Q2")
    fy_interest = value("guidance_reconciliation_adjusted_net_interest", "2026FY")
    q1_interest = value("adjusted_net_interest", q1)
    q2_tax = value("guidance_reconciliation_adjusted_income_tax", "2026Q2")
    fy_tax = value("guidance_reconciliation_adjusted_income_tax", "2026FY")
    q1_tax = value("adjusted_income_tax", q1)
    h2_interest = (fy_interest - q1_interest - q2_interest) / 2
    h2_tax_rate = (fy_tax - q1_tax - q2_tax) / (
        fy_operating_profit
        - value("adjusted_operating_profit", q1)
        - q2_operating_profit
        - 2 * h2_interest
    )
    # Annual capex and cash-tax budgets follow the management planning bridge.
    net_capex_budget = (
        value("capex", "2025FY")
        + value("capitalized_software", "2025FY")
        + value("guidance_fcf_bridge_net_capex_increase", "2026FY")
    )
    future_net_capex_rate = (
        net_capex_budget - value("capex", q1) - value("capitalized_software", q1)
    ) / (fy_revenue - q1_revenue)
    # Estimate Q1 cash tax from tax expense and cash-flow adjustments.
    cash_tax_budget = value("cash_taxes_paid", "2025FY") + value(
        "guidance_fcf_bridge_cash_taxes_increase", "2026FY"
    )
    q1_cash_tax_proxy = (
        value("gaap_income_tax", q1) - value("cf_deferred_taxes", q1) - value("cf_income_taxes", q1)
    )
    future_tax_expense = fy_tax - q1_tax
    cash_tax_extra = cash_tax_budget - q1_cash_tax_proxy - future_tax_expense
    ref_taxes = [q1_tax, q2_tax] + [
        (reference_revenue[i] * (q2_margin + margin_spread[i] * seasonal_factor) - h2_interest)
        * h2_tax_rate
        for i in (2, 3)
    ]
    tax_wc = [value("cf_income_taxes", q1)] + [
        -cash_tax_extra * t / future_tax_expense for t in ref_taxes[1:]
    ]
    return dict(
        reference_revenue=reference_revenue,
        margin_spread=margin_spread,
        q2_margin=q2_margin,
        guide_seasonal_factor=seasonal_factor,
        weights=weights,
        new_business=new_business,
        backlog=backlog,
        q1_old_share=q1_old_share,
        cohort_fraction=cohort_fraction,
        contribution_margin=contribution_margin,
        interest=[q1_interest, q2_interest, h2_interest, h2_interest],
        tax_rate=[
            q1_tax / (value("adjusted_operating_profit", q1) - q1_interest),
            q2_tax / (q2_operating_profit - q2_interest),
            h2_tax_rate,
            h2_tax_rate,
        ],
        intangible_amort=[
            value("intangible_amortization", q1),
            value("guidance_reconciliation_intangible_amortization", "2026Q2"),
        ]
        + [
            (
                value("guidance_reconciliation_intangible_amortization", "2026FY")
                - value("intangible_amortization", q1)
                - value("guidance_reconciliation_intangible_amortization", "2026Q2")
            )
            / 2
        ]
        * 2,
        shares=[value("diluted_shares", q1)]
        + [value("guidance_reconciliation_diluted_shares", "2026FY")] * 3,
        gross_margin=1 - value("cogs", q1) / q1_revenue,
        dso=value("ar", "2025FY") / value("revenue", "2025Q4") * 92,
        dio=value("inventory", "2025FY") / value("cogs", "2025Q4") * 92,
        dpo=value("ap", "2025FY") / value("cogs", "2025Q4") * 92,
        prior_deferred_ratio=value("deferred_revenue", "2025FY") / value("revenue", "2025Q4"),
        latest_deferred_ratio=value("deferred_revenue", q1) / q1_revenue,
        oca_ratio=(value("other_current_assets", q1) - value("restricted_cash", q1)) / q1_revenue,
        restricted_cash=value("restricted_cash", q1),
        accrued_ratio=(
            value("accrued_expenses", q1)
            - sum(
                value(k, q1)
                for k in [
                    "contingent_consideration_liability",
                    "current_operating_lease_liability",
                    "restructuring_liability",
                ]
            )
        )
        / q1_revenue,
        fixed_accrued=sum(
            value(k, q1)
            for k in [
                "contingent_consideration_liability",
                "current_operating_lease_liability",
                "restructuring_liability",
            ]
        ),
        capex_rate=future_net_capex_rate - value("capitalized_software", q1) / q1_revenue,
        software_rate=value("capitalized_software", q1) / q1_revenue,
        net_capex_budget=net_capex_budget,
        cash_tax_budget=cash_tax_budget,
        q1_cash_tax_proxy=q1_cash_tax_proxy,
        tax_wc=tax_wc,
        depreciation_rate=value("cf_depreciation", q1) / q1_revenue,
        sbc_rate=value("cf_stock_compensation", q1) / q1_revenue,
        other_amort=value("cf_amortization", q1) - value("intangible_amortization", q1),
        debt_amort=value("cf_debt_cost_amortization", q1),
        fy_revenue=fy_revenue,
        fy_adj_op=fy_operating_profit,
        fy_fcf_low=value("guidance_fcf_low", "2026FY"),
        fy_fcf_high=value("guidance_fcf_high", "2026FY"),
    )


def guidance_reference(calibrated):
    """Fixed calibration case used for reference checks."""
    base = dict(
        name="Guidance reference",
        cohort_fraction=[0.70] * 4,
        delay_fraction=[0] * 4,
        cancel_fraction=[0] * 4,
        new_business=calibrated["new_business"].copy(),
        seasonal_factor=[calibrated["guide_seasonal_factor"]] * 4,
        contribution_margin=[calibrated["contribution_margin"]] * 4,
        price_cost_bps=[0] * 4,
        extra_ramp_cost=[0] * 4,
        dso=[calibrated["dso"]] * 4,
        dio=[calibrated["dio"]] * 4,
        dpo=[calibrated["dpo"]] * 4,
        deferred_ratio=[
            (calibrated["prior_deferred_ratio"] + calibrated["latest_deferred_ratio"]) / 2
        ]
        * 4,
        inventory_hold_fraction=[0.5] * 4,
        capex_rate=[calibrated["capex_rate"]] * 4,
        tax_rate=calibrated["tax_rate"].copy(),
        shares=calibrated["shares"].copy(),
    )
    return base


def validate_assumptions(financials, calibrated, assumptions):
    required = guidance_reference(calibrated)
    for key in required:
        if key == "name":
            continue
        values = assumptions.get(key)
        if (
            not isinstance(values, list)
            or len(values) != 4
            or any(not isinstance(x, (float, int)) or not math.isfinite(x) for x in values)
        ):
            raise ValueError(f"{key}: four finite quarterly inputs required")
    for key in [
        "cohort_fraction",
        "delay_fraction",
        "cancel_fraction",
        "inventory_hold_fraction",
        "tax_rate",
    ]:
        if any(not 0 <= x <= 1 for x in assumptions[key]):
            raise ValueError(f"{key}: must be between zero and one")
    lower = financials["revenue", "2026Q1"] * calibrated["q1_old_share"] / calibrated["backlog"]
    if any(x < lower for x in assumptions["cohort_fraction"][1:]):
        raise ValueError("cohort_fraction: below Q1 recognized cohort")
    for key in [
        "new_business",
        "extra_ramp_cost",
        "dso",
        "dio",
        "dpo",
        "deferred_ratio",
        "capex_rate",
    ]:
        if any(x < 0 for x in assumptions[key]):
            raise ValueError(f"{key}: negative values are not admissible")
    if any(x <= 0 for x in assumptions["shares"]):
        raise ValueError("shares: must be positive")


def calculate(financials, calibrated, assumptions):
    """Calculate one quarterly revenue, earnings and cash-flow case."""
    validate_assumptions(financials, calibrated, assumptions)
    q1 = "2026Q1"
    value = lambda metric, period=q1: financials[metric, period]
    actual = {
        k: value(k)
        for k in [
            "revenue",
            "cogs",
            "adjusted_operating_profit",
            "gaap_net_income",
            "adjusted_net_income",
            "diluted_shares",
            "cfo",
            "capex",
            "capitalized_software",
            "adjusted_fcf",
            "ar",
            "inventory",
            "ap",
            "deferred_revenue",
            "other_current_assets",
            "accrued_expenses",
        ]
    }
    actual.update(
        period=q1,
        adjusted_eps=value("adjusted_net_income") / value("diluted_shares"),
        adjusted_margin=value("adjusted_operating_profit") / value("revenue"),
        opening_cohort=calibrated["backlog"],
        planned_old=value("revenue") * calibrated["q1_old_share"],
        old_delivered=value("revenue") * calibrated["q1_old_share"],
        cancelled_old=0.0,
        carry_old=0.0,
        remaining_old=calibrated["backlog"] - value("revenue") * calibrated["q1_old_share"],
        new_business=value("revenue") * (1 - calibrated["q1_old_share"]),
        net_interest=value("adjusted_net_interest"),
        tax=value("adjusted_income_tax"),
        intangible_amort=value("intangible_amortization"),
        cf_depreciation=value("cf_depreciation"),
        cf_amortization=value("cf_amortization"),
        cf_stock_compensation=value("cf_stock_compensation"),
        cf_debt_cost_amortization=value("cf_debt_cost_amortization"),
        cf_deferred_taxes=value("cf_deferred_taxes"),
        cf_contingent_fair_value=value("cf_contingent_fair_value"),
        cf_other_noncash=value("cf_other_noncash"),
        cf_working_capital=value("cf_working_capital"),
        cf_receivables=value("cf_receivables"),
        cf_inventory=value("cf_inventory"),
        cf_payables=value("cf_payables"),
        cf_deferred_revenue=value("cf_deferred_revenue"),
        cf_other_current_assets=value("cf_other_current_assets"),
        cf_accrued_liabilities=value("cf_accrued_liabilities"),
        cf_income_taxes=value("cf_income_taxes"),
    )
    rows = [actual]
    for i in range(1, 4):
        previous = rows[-1]
        planned = (
            calibrated["backlog"] * assumptions["cohort_fraction"][i] - actual["old_delivered"]
        ) * calibrated["weights"][i]
        available = planned + previous["carry_old"]
        cancelled = available * assumptions["cancel_fraction"][i]
        delivered = (available - cancelled) * (1 - assumptions["delay_fraction"][i])
        carry = available - cancelled - delivered
        revenue = delivered + assumptions["new_business"][i]
        if revenue <= 0:
            raise ValueError("Revenue must be positive for days and margin ratios")
        reference_margin = (
            calibrated["q2_margin"]
            + calibrated["margin_spread"][i] * assumptions["seasonal_factor"][i]
        )
        adjusted_operating_profit = (
            calibrated["reference_revenue"][i] * reference_margin
            + (revenue - calibrated["reference_revenue"][i]) * assumptions["contribution_margin"][i]
            + revenue * assumptions["price_cost_bps"][i] / 10000
            - assumptions["extra_ramp_cost"][i]
        )
        tax = (adjusted_operating_profit - calibrated["interest"][i]) * assumptions["tax_rate"][i]
        adjusted_net_income = adjusted_operating_profit - calibrated["interest"][i] - tax
        gaap_net_income = adjusted_net_income - calibrated["intangible_amort"][i]
        cogs = revenue * (1 - calibrated["gross_margin"])
        ar = revenue / DAYS[i] * assumptions["dso"][i]
        inventory = (
            cogs / DAYS[i] * assumptions["dio"][i]
            + carry * (1 - calibrated["gross_margin"]) * assumptions["inventory_hold_fraction"][i]
        )
        ap = cogs / DAYS[i] * assumptions["dpo"][i]
        deferred = revenue * assumptions["deferred_ratio"][i]
        # Keep restricted cash and acquisition/lease/restructuring balances fixed.
        other_current_assets = revenue * calibrated["oca_ratio"] + calibrated["restricted_cash"]
        accrued = revenue * calibrated["accrued_ratio"] + calibrated["fixed_accrued"]
        forecast = dict(
            period=PERIODS[i],
            opening_cohort=previous["remaining_old"],
            planned_old=planned,
            old_delivered=delivered,
            cancelled_old=cancelled,
            carry_old=carry,
            remaining_old=previous["remaining_old"] - delivered - cancelled,
            new_business=assumptions["new_business"][i],
            revenue=revenue,
            cogs=cogs,
            adjusted_operating_profit=adjusted_operating_profit,
            adjusted_margin=adjusted_operating_profit / revenue,
            net_interest=calibrated["interest"][i],
            tax=tax,
            adjusted_net_income=adjusted_net_income,
            diluted_shares=assumptions["shares"][i],
            adjusted_eps=adjusted_net_income / assumptions["shares"][i],
            intangible_amort=calibrated["intangible_amort"][i],
            gaap_net_income=gaap_net_income,
            ar=ar,
            inventory=inventory,
            ap=ap,
            deferred_revenue=deferred,
            other_current_assets=other_current_assets,
            accrued_expenses=accrued,
            cf_receivables=previous["ar"] - ar,
            cf_inventory=previous["inventory"] - inventory,
            cf_payables=ap - previous["ap"],
            cf_deferred_revenue=deferred - previous["deferred_revenue"],
            cf_other_current_assets=previous["other_current_assets"] - other_current_assets,
            cf_accrued_liabilities=accrued - previous["accrued_expenses"],
            cf_income_taxes=calibrated["tax_wc"][i],
            cf_depreciation=revenue * calibrated["depreciation_rate"],
            cf_amortization=calibrated["intangible_amort"][i] + calibrated["other_amort"],
            cf_stock_compensation=revenue * calibrated["sbc_rate"],
            cf_debt_cost_amortization=calibrated["debt_amort"],
            cf_deferred_taxes=0.0,
            cf_contingent_fair_value=0.0,
            cf_other_noncash=0.0,
            capex=calibrated["reference_revenue"][i] * assumptions["capex_rate"][i],
            capitalized_software=calibrated["reference_revenue"][i] * calibrated["software_rate"],
        )
        forecast["cf_working_capital"] = sum(
            forecast[k]
            for k in [
                "cf_receivables",
                "cf_inventory",
                "cf_payables",
                "cf_deferred_revenue",
                "cf_other_current_assets",
                "cf_accrued_liabilities",
                "cf_income_taxes",
            ]
        )
        forecast["cfo"] = forecast["gaap_net_income"] + sum(
            forecast[k]
            for k in [
                "cf_depreciation",
                "cf_amortization",
                "cf_stock_compensation",
                "cf_debt_cost_amortization",
                "cf_deferred_taxes",
                "cf_contingent_fair_value",
                "cf_other_noncash",
                "cf_working_capital",
            ]
        )
        forecast["adjusted_fcf"] = (
            forecast["cfo"] - forecast["capex"] - forecast["capitalized_software"]
        )
        rows.append(forecast)
    total = {
        k: sum(forecast[k] for forecast in rows)
        for k in [
            "revenue",
            "adjusted_operating_profit",
            "adjusted_net_income",
            "gaap_net_income",
            "cfo",
            "capex",
            "capitalized_software",
            "adjusted_fcf",
            "cf_deferred_revenue",
            "cf_working_capital",
        ]
    }
    total["diluted_shares"] = sum(
        forecast["diluted_shares"] * d for forecast, d in zip(rows, DAYS)
    ) / sum(DAYS)
    total["adjusted_eps"] = total["adjusted_net_income"] / total["diluted_shares"]
    total["adjusted_margin"] = total["adjusted_operating_profit"] / total["revenue"]
    total["remaining_old"] = rows[-1]["remaining_old"]
    total["carry_old"] = rows[-1]["carry_old"]
    return dict(name=assumptions["name"], quarters=rows, annual=total)


def validate(financials, calibrated, cases, results):
    """Check scenario identities and the fixed guidance calibration."""
    checks = []

    def check(name, condition, detail=""):
        checks.append(dict(check=name, passed=bool(condition), detail=detail))

    def close(x, y, tol=1e-6):
        return abs(x - y) < tol

    reference_case = guidance_reference(calibrated)
    base = calculate(financials, calibrated, reference_case)
    check(
        "Guidance revenue reference reproduces midpoint",
        close(base["annual"]["revenue"], calibrated["fy_revenue"]),
    )
    check(
        "Guidance operating-profit reference reproduces midpoint",
        close(base["annual"]["adjusted_operating_profit"], calibrated["fy_adj_op"]),
    )
    check(
        "Q2 adjusted earnings matches detailed guidance",
        close(
            base["quarters"][1]["adjusted_net_income"],
            financials["guidance_reconciliation_adjusted_net_income", "2026Q2"],
            0.11,
        ),
    )
    check(
        "FY adjusted earnings matches detailed guidance",
        close(
            base["annual"]["adjusted_net_income"],
            financials["guidance_reconciliation_adjusted_net_income", "2026FY"],
            0.11,
        ),
    )
    check(
        "Net capex budget ties planning bridge",
        close(
            base["annual"]["capex"] + base["annual"]["capitalized_software"],
            calibrated["net_capex_budget"],
        ),
    )
    check(
        "Cash tax budget ties reference ledger",
        close(
            calibrated["q1_cash_tax_proxy"]
            + sum(quarter["tax"] - quarter["cf_income_taxes"] for quarter in base["quarters"][1:]),
            calibrated["cash_tax_budget"],
        ),
    )
    for result in results:
        q1 = result["quarters"][0]
        check(
            result["name"] + ": Q1 actual unchanged",
            close(q1["revenue"], financials["revenue", "2026Q1"])
            and close(q1["adjusted_fcf"], financials["adjusted_fcf", "2026Q1"]),
        )
        check(
            result["name"] + ": original cohort conservation",
            close(
                calibrated["backlog"],
                sum(
                    quarter["old_delivered"] + quarter["cancelled_old"]
                    for quarter in result["quarters"]
                )
                + result["annual"]["remaining_old"],
            ),
        )
        check(
            result["name"] + ": deferred cohort within remaining stock",
            all(
                quarter["carry_old"] <= quarter["remaining_old"] + 1e-6
                and quarter["remaining_old"] >= 0
                for quarter in result["quarters"]
            ),
        )
        for quarter in result["quarters"]:
            check(
                result["name"] + quarter["period"] + ": cash identity",
                close(
                    quarter["cfo"] - quarter["capex"] - quarter["capitalized_software"],
                    quarter["adjusted_fcf"],
                    0.11,
                ),
            )
    # Test model responses against the fixed guidance reference.
    low = copy.deepcopy(reference_case)
    low["cohort_fraction"] = [0.60] * 4
    result = calculate(financials, calibrated, low)
    check(
        "Lower old-cohort realization lowers revenue and EPS",
        result["annual"]["revenue"] < base["annual"]["revenue"]
        and result["annual"]["adjusted_eps"] < base["annual"]["adjusted_eps"],
    )
    wc = copy.deepcopy(reference_case)
    wc["deferred_ratio"] = [calibrated["prior_deferred_ratio"]] * 4
    result = calculate(financials, calibrated, wc)
    check(
        "Advance normalization changes FCF but not EPS",
        result["annual"]["adjusted_fcf"] < base["annual"]["adjusted_fcf"]
        and close(result["annual"]["adjusted_eps"], base["annual"]["adjusted_eps"]),
    )
    slow = copy.deepcopy(reference_case)
    slow["delay_fraction"] = [0, 0.2, 0.2, 0.2]
    result = calculate(financials, calibrated, slow)
    check(
        "Deferral crosses quarters without vanishing",
        result["quarters"][1]["carry_old"] > 0
        and result["annual"]["revenue"] < base["annual"]["revenue"],
    )
    catch = copy.deepcopy(reference_case)
    catch["delay_fraction"] = [0, 0.2, 0, 0]
    result = calculate(financials, calibrated, catch)
    check(
        "Temporary delay catches up without deleting revenue",
        close(result["annual"]["revenue"], base["annual"]["revenue"])
        and close(result["annual"]["carry_old"], 0),
    )
    for key in ["delay_fraction", "cancel_fraction"]:
        edge = copy.deepcopy(reference_case)
        edge[key] = [0, 1, 1, 1]
        result = calculate(financials, calibrated, edge)
        check(
            "100 percent " + key + " conserves original cohort",
            close(
                calibrated["backlog"],
                sum(
                    quarter["old_delivered"] + quarter["cancelled_old"]
                    for quarter in result["quarters"]
                )
                + result["annual"]["remaining_old"],
            )
            and all(quarter["remaining_old"] >= 0 for quarter in result["quarters"]),
        )
    for key, bad in [
        ("cohort_fraction", [0.1] * 4),
        ("delay_fraction", [1.1] * 4),
        ("cancel_fraction", [-0.1] * 4),
        ("shares", [0] * 4),
        ("dso", [-1] * 4),
        ("dio", [1, 2]),
        ("new_business", [float("nan")] * 4),
    ]:
        invalid = copy.deepcopy(reference_case)
        invalid[key] = bad
        try:
            calculate(financials, calibrated, invalid)
            rejected = False
        except ValueError:
            rejected = True
        check("Reject invalid " + key, rejected)
    for key, delta in [("dso", 1), ("dio", 1), ("dpo", 1), ("deferred_ratio", 0.1)]:
        change = copy.deepcopy(reference_case)
        change[key] = [x + delta for x in change[key]]
        result = calculate(financials, calibrated, change)
        last = base["quarters"][-1]
        expected = {
            "dso": -last["revenue"] / 92,
            "dio": -last["cogs"] / 92,
            "dpo": last["cogs"] / 92,
            "deferred_ratio": last["revenue"] * 0.1,
        }[key]
        check(
            key + " marginal cash identity and unchanged EPS",
            close(result["annual"]["adjusted_fcf"] - base["annual"]["adjusted_fcf"], expected)
            and close(result["annual"]["adjusted_eps"], base["annual"]["adjusted_eps"]),
        )
    # Reconcile Q1 operating cash flow from the reported cash-flow statement.
    quarter = base["quarters"][0]
    q1cfo = quarter["gaap_net_income"] + sum(
        quarter[k]
        for k in [
            "cf_depreciation",
            "cf_amortization",
            "cf_deferred_taxes",
            "cf_debt_cost_amortization",
            "cf_stock_compensation",
            "cf_contingent_fair_value",
            "cf_other_noncash",
            "cf_working_capital",
        ]
    )
    check("Q1 GAAP-to-CFO independently reconciles", close(q1cfo, quarter["cfo"], 0.11))
    check(
        "Canonical FY25 quarterly CFO ties annual",
        close(
            sum(financials["cfo", f"2025Q{i}"] for i in range(1, 5)),
            financials["cfo", "2025FY"],
            0.11,
        ),
    )
    check(
        "Canonical FY25 quarterly FCF ties annual",
        close(
            sum(financials["adjusted_fcf", f"2025Q{i}"] for i in range(1, 5)),
            financials["adjusted_fcf", "2025FY"],
            0.11,
        ),
    )
    ledger = json.loads((ROOT / "sources/source_ledger.json").read_text())
    check(
        "All evidence predates information cutoff",
        all(x["publication_date"] <= CUTOFF for x in ledger),
    )
    for source in ledger:
        if source.get("sha256") and source.get("local_file"):
            check(
                "Source hash: " + source["source_id"],
                hashlib.sha256((ROOT / "sources" / source["local_file"]).read_bytes()).hexdigest()
                == source["sha256"],
            )
    if any(not x["passed"] for x in checks):
        raise AssertionError([x for x in checks if not x["passed"]])
    return checks


def main():
    _, financials = load_sources()
    calibrated = calibration(financials)
    case_path = ROOT / "data/model_assumptions.json"
    cases = json.loads(case_path.read_text())["cases"]
    results = [calculate(financials, calibrated, assumptions) for assumptions in cases]
    checks = validate(financials, calibrated, cases, results)
    out = ROOT / "outputs"
    out.mkdir(exist_ok=True)
    (out / "model_results.json").write_text(
        json.dumps(dict(calibration=calibrated, cases=results), indent=2)
    )
    with (out / "quarterly_forecasts.csv").open("w", newline="") as f:
        fields = ["case"] + list(results[0]["quarters"][0])
        writer = csv.DictWriter(f, fieldnames=fields)
        writer.writeheader()
        for r in results:
            for q in r["quarters"]:
                writer.writerow(dict(case=r["name"], **q))
    run = dict(
        status="complete",
        information_cutoff=CUTOFF,
        rebuilt_on="2026-11-27",
        checks=checks,
        tests_passed=len(checks),
        assumptions=[
            "Opening-cohort delivery and Q1 attribution are research assumptions.",
            "The reference case is calibrated to management revenue and operating-profit guidance.",
            "Valuation is calculated in investment_view.py.",
            "Working-capital cases hold acquisition and FX effects fixed.",
        ],
    )
    (out / "run_log.json").write_text(json.dumps(run, indent=2))
    print(f"Saved quarterly forecasts for {len(results)} cases ({len(checks)} checks passed).")


if __name__ == "__main__":
    main()
