# Source map

Information cutoff: **10 June 2026**. Research reconstruction: **27 November 2026**.

| Evidence | Location | Treatment |
| --- | --- | --- |
| 2025 quarterly releases, FY2025 Form 10-K and Q1 2026 disclosures | [Source ledger](sources/source_ledger.json) | Publication dates, original URLs and document hashes; local text snapshots retain page markers |
| Model-ready financial observations | [Financial data](data/source_financials.csv) | Source IDs and locations; reported and derived observations are distinguished |
| Conflicting disclosure vintages | [Source decisions](sources/source_decisions.json), [alternative values](data/source_financials_alternative_vintages.csv) | Pre-cutoff revisions used where reconciled; original values retained |
| May investor day | [22 May posted text](sources/thesis/vrt_2026_investor_day_may19_posted_may22.txt) and [issuer presentation](https://s205.q4cdn.com/554782763/files/doc_presentations/2026/05/22/Vertiv-2026-Investor-Conference_May-19-2026.pdf) | May 19 event; this posted version predates the cutoff |
| June 10 regular-session prices | [Selected observations](sources/market/price_evidence.csv), [price and share-count register](sources/market/market_sources.json) | Provider Close; dividend-adjusted Close excluded; last-disclosed ordinary shares used for market-cap proxy |
| Eaton guidance context | [Official report](https://www.eaton.com/content/dam/eaton/company/investor-relations/quarterly-earnings/filings/2026/q1/q1-2026-earnings-complete.pdf), [text extract](sources/market/eaton_q1_2026_earnings_web_extract.txt) | Same-date company-guidance multiple used as a reference comparison |
| Analyst choices | [Quarterly assumptions](data/model_assumptions.json), [valuation assumptions](data/valuation_inputs.json) | Cohort delivery, cash balances, long-term growth/margins, exit multiples and return hurdle |

The source package includes text snapshots and links to the original official documents. The ledger records publication dates and hashes for both the original documents and text snapshots. The November revision uses sources published by 10 June 2026.

The quarterly model uses issuer disclosures and research assumptions. Valuation inputs use the historical closing price and company guidance. The report explains the assumptions and their effect on the conclusions.
