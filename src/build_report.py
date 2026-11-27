"""Render the research note from the published numerical outputs."""
import csv,json
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]

def table(headers,rows):
    return '\n'.join(['| '+' | '.join(headers)+' |','| '+' | '.join(['---']*len(headers))+' |']+['| '+' | '.join(map(str,r))+' |' for r in rows])

def main():
    d=json.loads((ROOT/'outputs/investment_view.json').read_text())
    r=d['quarterly_cases'][0];a=r['annual'];b=d['long_term_cases'][0];m=d['market_metrics']
    sens=list(csv.DictReader((ROOT/'outputs/one_factor_sensitivity.csv').open()))
    cash=next(s for s in sens if s['parameter']=='deferred_ratio' and float(s['value'])<.7)
    change=-float(cash['delta_fcf']);pct=change/a['adjusted_fcf']
    quarters=table(['USD m, except EPS','Q1 actual','Q2 model','Q3 model','Q4 model','FY2026'],[
        [label]+[f'{q[k]:,.2f}' if k=='adjusted_eps' else f'{q[k]:,.1f}' for q in r['quarters']]+[f'{a[k]:,.2f}' if k=='adjusted_eps' else f'{a[k]:,.1f}']
        for label,k in [('Revenue','revenue'),('Adjusted operating profit','adjusted_operating_profit'),('Adjusted EPS','adjusted_eps'),('Free cash flow','adjusted_fcf')]])
    scenario=table(['2030 case','Growth CAGR','Adj. margin','Exit P/E','Adj. EPS','Annual price return'],[
        [x['name'],f"{x['organic_cagr']:.0%}",f"{x['operating_margin']:.0%}",f"{x['terminal_pe']:.0f}x",f"${x['adjusted_eps']:.2f}",f"{x['annualized_price_return']:.2%}"] for x in d['long_term_cases']])
    effects=table(['Change in Q2-Q4; other inputs fixed','EPS change','FCF change, USD m'],[
        [x['change'],f"{float(x['delta_eps']):+.2f}",f"{float(x['delta_fcf']):+,.1f}"] for x in sens
        if x['parameter']=='dso' or x is cash or x['parameter']=='delay_fraction'])
    text=f'''# Vertiv: strong growth, a demanding valuation

Yuyang Jiao | Independent public-equity research

Information cutoff: **10 June 2026**. Revised: **27 November 2026** using the earlier information set.

## Investment view

**I would keep Vertiv on a watchlist at the 10 June price of $280.98.** Q1 execution and management's May reaffirmation support the FY2026 earnings outlook. The price already assumes substantial growth, leaving the investment return sensitive to margins and the multiple investors will pay at exit.

At the 10 June regular-session close, the shares traded at **{m['price_to_company_guidance']:.2f}x company-guidance EPS**. My base assumes 20% FY2025-2030 organic revenue CAGR, a 26% adjusted operating margin and a 30x exit P/E. This produces **{b['annualized_price_return']:.2%} annualised price appreciation** through 31 December 2030, below the 10% hurdle used in this study. I would look for a better entry price or evidence supporting higher long-term earnings.

## 1. Operating evidence and the FY2026 base

Q1 revenue was $2,649.5m, adjusted operating profit $550.9m and FCF $652.8m. Management reaffirmed FY2026 guidance at the 19 May investor day: revenue $13.5-14.0bn, adjusted EPS $6.30-6.40 and FCF $2.1-2.3bn. Its longer-term objectives were 20-22% organic revenue CAGR through 2030, a 27%+ adjusted operating margin and 95-100% FCF conversion. The presentation used here was posted on 22 May. [Q1 results](https://s205.q4cdn.com/554782763/files/doc_financials/2026/q1/Vertiv-First-Quarter-2026-Earnings-Release.pdf); [investor day](https://s205.q4cdn.com/554782763/files/doc_presentations/2026/05/22/Vertiv-2026-Investor-Conference_May-19-2026.pdf).

I use the revenue and operating-profit guidance as the FY2026 base. With the model's quarterly revenue phasing, H2 needs approximately **25.02% adjusted operating margin**, compared with Q2 guidance of 20.7-21.7%. Delivery of that second-half improvement is the main near-term test. Q2 revenue guidance is $3.25-3.45bn.

{quarters}

Q1 contains reported results and Q2-Q4 contain model estimates. Annual EPS is calculated from annual earnings and weighted diluted shares. The model produces $2,256.3m FCF against a $2,200m guidance midpoint, using management's tax and capex planning inputs.

## 2. How the quarterly model works

- **Revenue:** track the $15bn opening order cohort separately from other business. I assume this cohort accounts for 85% of Q1 revenue and that 70% of the opening cohort is delivered during FY2026. Other business is calibrated to guidance and held fixed when testing delivery changes, so delays feed through to revenue. Delayed work carries forward, with cancellations and year-end remaining orders recorded separately.
- **Operating profit and EPS:** use Q2 margin guidance and part of the 2025 seasonal recovery to set the base. Revenue changes contribute at an assumed incremental margin, alongside pricing, cost and execution adjustments. Subtract interest and tax to derive adjusted earnings, then divide by diluted shares. The extent to which the seasonal recovery repeats is an editable assumption.
- **Cash flow:** bridge GAAP net income to CFO through non-cash items and operating balances, then deduct capex and capitalised software. Receivable, inventory and payable days and customer advances can move cash without changing EPS. Restricted cash, acquisition consideration, leases and restructuring balances are excluded from revenue-scaled operating balances.

The cash-flow model includes approximately $730.2m cash tax and $481.4m net capex. Q1 cash tax is estimated from the accounting data. The forecast covers earnings and operating cash flow, with acquisitions, detailed lease schedules and financing transactions outside its scope. See the [assumptions](../data/model_assumptions.json) and [quarterly model](../src/quarterly_model.py).

## 3. Cash conversion and customer advances

Q1 deferred revenue supplied **$651.2m of cash inflow**, alongside reported FCF of $652.8m. Customer advances are a substantial source of funding and part of management's cash-conversion strategy. I test how FCF changes as advance coverage moves relative to sales, holding the other working-capital assumptions fixed. [Q1 cash-flow statement](https://s205.q4cdn.com/554782763/files/doc_financials/2026/q1/Vertiv-First-Quarter-2026-Earnings-Release.pdf); [May cash-conversion discussion](https://s205.q4cdn.com/554782763/files/doc_presentations/2026/05/22/Vertiv-2026-Investor-Conference_May-19-2026.pdf).

Returning Q2-Q4 deferred revenue / quarterly sales to the FY2025 Q4 level reduces model FCF by **${change:,.1f}m ({pct:.1%})**, from ${a['adjusted_fcf']:,.1f}m to ${float(cash['fcf']):,.1f}m, with EPS unchanged. Keeping Q1 coverage raises FCF to approximately $2,857.1m. Each sensitivity changes one input while holding the rest of the base case fixed.

{effects}

The advance-coverage and collection-day tests show how cash can weaken while earnings hold up. Delivery delays affect both earnings and cash. The [sensitivity table](one_factor_sensitivity.csv) and [calculation](../src/sensitivity.py) show each effect.

## 4. Valuation and reverse expectations

The market anchor is the **10 June 2026 New York regular-session Close**, excluding dividend-adjusted Close. Market-cap and EV estimates use the last disclosed 384.109m ordinary shares and March cash/debt; EPS uses diluted shares. This produces a market-cap proxy of $107.927bn, EV proxy of $108.698bn and base-model FCF yield of **{m['fcf_yield']:.2%}**. [Selected price evidence](../sources/market/price_evidence.csv); [share count and balance sheet](https://www.sec.gov/Archives/edgar/data/1674101/000162828026026556/vrt-20260331.htm).

Eaton's same-date company-guidance P/E is {m['peer_price_to_guidance']:.2f}x, versus Vertiv's {m['price_to_company_guidance']:.2f}x. Vertiv therefore starts at a substantial premium to this reference company. Differences in business mix, growth and accounting limit the comparison, so I assess the investment return using Vertiv's own earnings scenarios. [Eaton Q1 guidance](https://www.eaton.com/content/dam/eaton/company/investor-relations/quarterly-earnings/filings/2026/q1/q1-2026-earnings-complete.pdf).

The long-term base uses the low end of management's growth ambition and a margin one percentage point below its 27% threshold. I assume a **30x exit P/E** and assess the result against a **10% annual price-return hurdle**. A 30x multiple allows a continuing growth premium while stepping down from the starting valuation. The sensitivity tests show how much the return depends on this choice.

{scenario}

The base implies a $373.42 end-2030 price. At the $280.98 entry price, meeting a 10% price-return hurdle requires **{b['required_terminal_pe']:.2f}x exit P/E** under the same earnings assumptions. At a 30x exit, an entry price of **${b['hurdle_consistent_entry_price']:.2f}** would meet that hurdle over the same period. To meet it from $280.98 while retaining a 30x exit requires approximately 23.65% revenue CAGR at a 26% margin, or a 30.21% margin at 20% growth.

The horizon is 4.5585 years and returns measure price appreciation, excluding interim dividends. The model applies 24% tax to GAAP pretax earnings before adding back intangible amortisation, assumes 3m annual share dilution to 404m shares, and holds amortisation and interest flat. Cases are presented individually, with repurchases and accumulated cash outside the valuation. Applying management's 21% growth midpoint and 27% margin threshold to the same model gives $13.47 EPS and 8.30% annual price appreciation at 30x.

## 5. What I would monitor

| Question | Evidence to monitor | Model implication |
| --- | --- | --- |
| Can the H2 earnings ramp be delivered? | Q2 execution versus revenue/margin guidance; later shipment mix, capacity utilisation and pricing/cost evidence | Revisit delivery phasing and the 25.02% H2 margin requirement |
| Is customer funding durable? | Advance-payment terms, deferred-revenue coverage, receivable collection and inventory build | Revisit FCF independently of EPS |
| Does capacity convert into profitable shipments? | Product/plant-specific ramp evidence and EMEA recovery | Reassess growth and margins using the relevant product and plant data |
| Does the price compensate for execution risk? | Historical entry valuation versus the selected growth, margin and exit-P/E combination | Reassess the return hurdle and watchlist stance |

For equipment suppliers, the effect of a grid delay depends on the project's shipment, acceptance and payment milestones. Product revenue is often recognised on shipment or delivery. I would check those terms when assessing the earnings effect of a delayed connection. The companion [Grid study](https://github.com/YuyangJiaoCaelis/ai-data-centre-grid-monitor) examines the economics of shifting data-centre workloads.

## Sources, reproducibility and version

The [financial source table](../data/source_financials.csv) links observations to issuer documents, and [source decisions](../sources/source_decisions.json) explain differences between disclosures. Q3 2025 CFO/FCF use the revised $482.7m/$436.0m series published before the cutoff. The initial $508.7m/$462.0m values remain in the source record. Q4 GAAP operating profit uses the reconciled $579.9m value. Derived quarterly amounts are labelled in the data.

The repository provides [the editable workbook](Vertiv_Investment_Model_2026-06-10_v3.xlsx), [numerical results](investment_view.json), source text snapshots and [run instructions](../README.md). Source URLs and publication dates are retained in the [ledger](../sources/source_ledger.json). The workbook and report represent the published default assumptions; changed inputs require refreshed outputs and review of the written view.

The report was revised in November using information available by 10 June 2026. Earlier public files are preserved in [the original-version archive](../archive/2026-06-10/README.md).
'''
    (ROOT/'outputs/Vertiv_Single_Stock_Industrial_Technology_Note.md').write_text(text)
    print('Updated public Vertiv note.')

if __name__=='__main__':main()
