# Vertiv: earnings, cash flow and valuation

Independent public-equity research by **Yuyang Jiao**.

Vertiv's order growth supports a strong earnings outlook. At the **10 June 2026 close of $280.98**, my base case implies **6.44% annualised price appreciation** through end-2030, below the 10% return hurdle used in this study. I would keep the shares on a watchlist and look for a better entry price or stronger evidence on long-term earnings.

The research links quarterly revenue, earnings and cash flow, then tests how growth, margins and the exit multiple affect the investment return.

Information cutoff: **10 June 2026**. Revised **27 November 2026** using that earlier information set.

## Read the research

- **[Research report](outputs/Vertiv_Single_Stock_Industrial_Technology_Note.md)** - operating evidence, quarterly financial model, cash sensitivity and valuation judgment.
- **[Download the PDF](outputs/Vertiv_Research_Note.pdf)**.
- **[Editable Excel model](outputs/Vertiv_Investment_Model_2026-06-10_v3.xlsx)** - quarterly revenue/EPS/FCF and long-term valuation; use `Assumptions!E4` to select a case.
- [Source register](SOURCES.md), [financial evidence](data/source_financials.csv) and [historical price evidence](sources/market/price_evidence.csv).

## Main findings

The FY2026 model follows management's reaffirmed operating outlook, estimating $13.75bn revenue, approximately $6.35 adjusted EPS and $2.256bn FCF. Customer funding is a separate source of uncertainty: returning advance coverage to its FY2025 Q4 level reduces model FCF by **$601m (26.6%)**, with EPS unchanged and other inputs held fixed. That sensitivity makes cash conversion an important part of the earnings assessment.

The long-term base assumes 20% FY2025-2030 organic revenue CAGR, a 26% adjusted operating margin and a 30x exit P/E. Even with that earnings growth, the return falls short of the 10% annual price-return hurdle. Meeting it requires a **34.86x exit P/E** under the same earnings assumptions. The report explains how delivery, customer funding and the starting valuation lead to the watchlist judgment.

## Reproduce the calculations

Python 3.10+; the numerical models use only the standard library.

```bash
python3 -B src/quarterly_model.py
python3 -B src/investment_view.py
python3 -B src/sensitivity.py
```

Outputs include [quarterly forecasts](outputs/quarterly_forecasts.csv), [one-factor sensitivities](outputs/one_factor_sensitivity.csv) and [valuation scenarios](outputs/valuation_scenarios.csv). The report is maintained as a research document. After changing assumptions, review its figures and conclusions against the new results. To render the report as a PDF, install the optional dependency and run:

```bash
python3 -m pip install -r requirements.txt
python3 src/render_report.py outputs/Vertiv_Single_Stock_Industrial_Technology_Note.md outputs/Vertiv_Research_Note.pdf
```

The Excel workbook can be edited directly. Python reads the quarterly and long-term cases from `data/model_assumptions.json` and `data/valuation_inputs.json`. The workbook and Python model share the published assumptions and are maintained separately.

## Method and version

The valuation applies an exit P/E to modelled 2030 earnings and measures annualised share-price appreciation, excluding interim dividends. Order attribution and delivery rates are research assumptions. The cash-flow model uses management's tax and capex planning inputs. Sources and assumptions are documented alongside the calculations.

The November revision uses information available by 10 June 2026. The [original public version](archive/2026-06-10/README.md), including its code and outputs, remains in the archive. Use the current report and model for the revised findings.

Companion project: [Data-centre power constraints and flexibility economics](https://github.com/YuyangJiaoCaelis/ai-data-centre-grid-monitor).
