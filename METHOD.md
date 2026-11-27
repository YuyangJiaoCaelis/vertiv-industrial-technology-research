# Model notes

## Financial and valuation assumptions

Q1 2026 is reported; Q2-Q4 are modelled. The operating base uses management's reaffirmed revenue and profit guidance, tax and capex planning inputs. Cohort attribution and delivery rates are research assumptions. Cash sensitivities change one input at a time, keeping the remaining operating assumptions fixed.

Long-term earnings apply 24% tax to GAAP pretax profit and add back intangible amortisation. Annual dilution of 3m shares brings diluted shares to 404m in 2030. Interest and amortisation stay flat; repurchases, acquisitions and accumulated cash are outside the valuation. Exit multiples and the 10% return hurdle are analyst choices. Annualised share-price returns run from 10 June 2026 to 31 December 2030 and exclude interim dividends.

The [Excel workbook](outputs/Vertiv_Investment_Model_2026-06-10_v3.xlsx) and Python model share the published assumptions and are maintained separately. Edit `Assumptions!E4` to choose an Excel case. Python reads [quarterly assumptions](data/model_assumptions.json) and [valuation inputs](data/valuation_inputs.json).

## Run the calculations

Python 3.10+; numerical calculations use the standard library. From the repository root:

```bash
python3 -B src/quarterly_model.py
python3 -B src/investment_view.py
python3 -B src/sensitivity.py
```

These commands reproduce the quarterly forecasts, valuation cases and one-factor sensitivities in `outputs/`. Financial reconciliation checks run with the models. Detailed JSON exports and run logs are generated locally and excluded from version control.

## Update the report

The report is an authored Markdown document. Review its numbers and conclusions after changing model inputs. To produce the PDF:

```bash
python3 -m pip install -r requirements.txt
python3 src/render_report.py outputs/Vertiv_Single_Stock_Industrial_Technology_Note.md outputs/Vertiv_Research_Note.pdf
```

The [source map](SOURCES.md) records the supporting disclosures and historical information cutoff.
