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

1. **Customer advances materially affect cash conversion.** Returning advance coverage to its FY2025 Q4 level reduces model FCF by **$601m (26.6%)**, with EPS unchanged and other inputs held fixed.
2. **The return depends heavily on the exit valuation.** The long-term base assumes 20% FY2025-2030 organic revenue CAGR, a 26% adjusted operating margin and a 30x exit P/E. Meeting the 10% annual price-return hurdle requires a **34.86x exit P/E** under the same earnings assumptions.
3. **The FY2026 model follows management's reaffirmed operating outlook.** It estimates $13.75bn revenue, approximately $6.35 adjusted EPS and $2.256bn FCF, linking order delivery, margins, tax, working capital and capex.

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

The Excel workbook can be edited directly. Python uses `data/model_assumptions.json` and `data/valuation_inputs.json` to regenerate the numerical outputs and report. The two versions share the published assumptions and are maintained separately; after changing inputs, check the results and update the written view.

## Method and version

The valuation applies an exit P/E to modelled 2030 earnings and measures annualised share-price appreciation, excluding interim dividends. Order attribution and delivery rates are research assumptions. The cash-flow model uses management's tax and capex planning inputs. Sources and assumptions are documented alongside the calculations.

The November revision uses information available by 10 June 2026. The [original public version](archive/2026-06-10/README.md), including its code and outputs, remains in the archive. Use the current report and model for the revised findings.

Companion project: [Data-centre power constraints and flexibility economics](https://github.com/YuyangJiaoCaelis/ai-data-centre-grid-monitor).
