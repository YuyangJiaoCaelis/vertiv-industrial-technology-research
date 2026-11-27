# Vertiv: earnings, cash flow and valuation

Independent public-equity research by **Yuyang Jiao**.

**Question:** can strong AI infrastructure growth deliver an attractive investment return at Vertiv's starting valuation?

**View:** constructive on the business, valuation-cautious at the **10 June 2026 close of $280.98**. The quarterly base adopts management's reaffirmed FY2026 operating outlook; the independent analysis tests cash conversion and the growth, margins and exit valuation required to meet a return hurdle.

Information cutoff: **10 June 2026**. Revised **27 November 2026** using that earlier information set.

## Read the research

- **[Research report](outputs/Vertiv_Single_Stock_Industrial_Technology_Note.md)** - operating evidence, quarterly financial model, cash sensitivity and valuation judgment.
- **[Download the PDF](outputs/Vertiv_Research_Note.pdf)**.
- **[Editable Excel model](outputs/Vertiv_Investment_Model_2026-06-10_v3.xlsx)** - quarterly revenue/EPS/FCF and long-term valuation; use `Assumptions!E4` to select a case.
- [Source register](SOURCES.md), [financial evidence](data/source_financials.csv) and [historical price evidence](sources/market/price_evidence.csv).

## What the analysis establishes

1. **Earnings and cash are different risks.** Returning customer-advance coverage to its FY2025 Q4 level reduces model FCF by **$601m (26.6%)**, with EPS unchanged. The comparison holds other reference inputs fixed.
2. **Growth alone does not settle valuation.** At 20% FY2025-2030 organic revenue CAGR, 26% adjusted operating margin and a 30x exit P/E, the base implies **6.44% annualised price appreciation** through end-2030, below an assumed 10% hurdle. Reaching that hurdle requires a **34.86x exit P/E** under the same earnings assumptions.
3. **The operating base is explicit.** FY2026 revenue of $13.75bn, adjusted EPS of approximately $6.35 and model FCF of $2.256bn connect order delivery, margin assumptions, tax, working capital and capex. They are conditional estimates, not reported results or a consensus forecast.

## Reproduce the calculations

Python 3.10+; the numerical models use only the standard library.

```bash
python3 -B src/quarterly_model.py
python3 -B src/investment_view.py
python3 -B src/sensitivity.py
python3 -B src/build_report.py
```

Outputs include [quarterly forecasts](outputs/quarterly_forecasts.csv), [one-factor sensitivities](outputs/one_factor_sensitivity.csv), [valuation scenarios](outputs/valuation_scenarios.csv) and the report. To rebuild the PDF, install the optional dependency and run:

```bash
python3 -m pip install -r requirements.txt
python3 src/render_report.py outputs/Vertiv_Single_Stock_Industrial_Technology_Note.md outputs/Vertiv_Research_Note.pdf
```

The Excel workbook is independently editable and matches the published default model. Python scripts regenerate numerical outputs and the report; they do not overwrite the workbook. Changed assumptions require a fresh check of the workbook and written view. `data/model_assumptions.json` and `data/valuation_inputs.json` hold the quarterly and long-term cases.

## Scope and version

Reported facts, management guidance and research assumptions are separated. The valuation is an endpoint P/E and price-return framework, not a full DCF or twelve-month price target. The price-return figures exclude interim dividends. Opening-order attribution and conversion are assumptions; the cash bridge still uses management's tax/capex planning inputs.

The [original public version](archive/2026-06-10/README.md) is preserved with its code and outputs. Its earlier mechanical EPS scenarios and market snapshot are superseded. This revision is a November reconstruction, not a backdated June forecast.

Companion project: [Data-centre power constraints and flexibility economics](https://github.com/YuyangJiaoCaelis/ai-data-centre-grid-monitor).
