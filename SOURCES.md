# Sources and accounting choices

Information cutoff: **10 June 2026**. Revised **27 November 2026**.

## Source data

The [source index](data/source_index.csv) links each document identifier to its publication date and original company or SEC document. The [financial dataset](data/source_financials.csv) uses those identifiers alongside the period, unit, reporting classification and page locator for each observation. It covers 2025 quarterly results, the FY2025 Form 10-K and Q1 2026 disclosures. The index also includes the May investor presentation and Eaton's Q1 release.

[Market observations](data/market_prices.csv) record the provider and session date. Valuation uses the 10 June regular-session closes of $280.98 for Vertiv and $375.46 for Eaton, excluding dividend-adjusted prices. Historical pages: [Vertiv](https://chartexchange.com/symbol/nyse-vrt/historical/) and [Eaton](https://chartexchange.com/symbol/nyse-etn/historical/).

Market capitalisation uses 384.108816m ordinary shares outstanding on 20 April, disclosed in the 22 April Form 10-Q. Cash of $2,150.6m and debt of $2,922.2m are March-end balances. These dated balance-sheet inputs are separate from the diluted weighted-average shares used for EPS.

## Accounting choices

| Item | Treatment in the model |
| --- | --- |
| Q3 2025 operating cash flow and FCF | Use $482.7m and $436.0m from the 22 April 2026 presentation, p18. The earlier release reported $508.7m and $462.0m. The later values reconcile the quarters to the annual totals; the reason for the $26m revision is not disclosed in the retained evidence. |
| Q3 working-capital components | Accrued-liability cash flow of $62.5m and total working-capital cash flow of -$71.5m are derived from annual less Q4 and H1 values, and labelled as arithmetic derivations in the dataset. |
| Q4 2025 GAAP operating profit | Use $579.9m from the Q4 release. It reconciles both to $668.1m adjusted operating profit and the annual GAAP total; the $597.9m figure in the April presentation does not. |
| Operating cash flow | Start from GAAP earnings and the reported cash-flow reconciliation. Forecast adjusted earnings are bridged to GAAP-equivalent earnings before adding back amortisation. |
| Working-capital classification | Exclude restricted cash from operating other-current-assets projections. Separate contingent consideration, restructuring and current lease liabilities from sales-linked ordinary accruals; their forecast balances are held constant. |

[Earlier disclosure values](data/source_financials_alternative_vintages.csv) retain the competing observations. [Model notes](METHOD.md) explain the forward assumptions, including cohort delivery, customer advances and valuation.

Full source snapshots and extraction records remain in the [preceding repository version](https://github.com/YuyangJiaoCaelis/vertiv-industrial-technology-research/tree/f6511229c4fd15002dff464ffd1234b8d7e9e64b/sources).
