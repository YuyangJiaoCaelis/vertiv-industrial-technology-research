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

**Constructive on the business; valuation-cautious watchlist at $280.98.** Vertiv's operating outlook supports a strong earnings-growth case, but the historical entry valuation leaves less room for an attractive return. The research base adopts FY2026 guidance following Q1 execution and its May reaffirmation. Independent judgment is concentrated on cash conversion, the durability of growth and margins, and the valuation required at exit.

At the 10 June regular-session close, the shares traded at **{m['price_to_company_guidance']:.2f}x company-guidance EPS**. A 20% FY2025-2030 organic revenue CAGR, 26% adjusted operating margin and 30x exit P/E produce **{b['annualized_price_return']:.2%} annualised price appreciation** through 31 December 2030. That is below the assumed 10% hurdle. Strong operational delivery therefore does not, by itself, settle the investment case.

## 1. Operating evidence and the FY2026 base

Q1 revenue was $2,649.5m, adjusted operating profit $550.9m and FCF $652.8m. Management reaffirmed FY2026 guidance at the 19 May investor day: revenue $13.5-14.0bn, adjusted EPS $6.30-6.40 and FCF $2.1-2.3bn. The 22 May presentation version was available before the information cutoff. It also set out 20-22% organic revenue CAGR through 2030, a 27%+ adjusted operating-margin ambition and 95-100% FCF conversion. These are management objectives, not accomplished outcomes. [Q1 results](https://s205.q4cdn.com/554782763/files/doc_financials/2026/q1/Vertiv-First-Quarter-2026-Earnings-Release.pdf); [investor day](https://s205.q4cdn.com/554782763/files/doc_presentations/2026/05/22/Vertiv-2026-Investor-Conference_May-19-2026.pdf).

The base accepts the revenue and operating-profit guidance rather than creating an unsupported earnings beat. At the reference revenue phasing, H2 needs approximately **25.02% adjusted operating margin**, compared with the Q2 guidance range of 20.7-21.7%. That makes the second-half ramp a central execution test. The wider Q2 revenue guide is $3.25-3.45bn.

{quarters}

Q1 is reported; Q2-Q4 are conditional estimates. Annual EPS uses annual earnings and weighted diluted shares, so rounded quarterly EPS need not sum to the annual figure. The $2,256.3m FCF result is distinct from the $2,200m company-guidance midpoint; the model still uses management's tax and capex planning inputs.

## 2. How the quarterly model works

- **Revenue:** track the $15bn opening order cohort separately from other business. The base assigns 85% of Q1 revenue to that cohort and schedules 70% of it for FY2026 delivery. Both are research assumptions, not disclosed conversion rates. Other business is initially calibrated to guidance; it does not automatically fill a shortfall after delivery assumptions change. Delayed work carries forward, while cancellations and year-end remaining orders are recorded separately.
- **Operating profit and EPS:** combine the Q2 margin anchor, partial repetition of the 2025 seasonal recovery, incremental contribution on revenue changes, pricing/cost changes and execution costs. Subtract interest and tax to derive adjusted earnings, then divide by diluted shares. Historical recovery is a calibration anchor, not a permanent margin law.
- **Cash flow:** bridge GAAP net income to CFO through non-cash items and operating balances, then deduct capex and capitalised software. Receivable, inventory and payable days and customer advances can move cash without changing EPS. Restricted cash, acquisition consideration, leases and restructuring balances are excluded from revenue-scaled operating balances.

The planning bridge includes approximately $730.2m cash tax and $481.4m net capex. Q1 cash tax is an accounting proxy. The model does not project a complete balance sheet, new acquisitions, lease schedules or every financing transaction. These choices are visible in the [assumptions](../data/model_assumptions.json) and [quarterly engine](../src/quarterly_model.py).

## 3. Cash conversion: a risk that EPS does not capture

Q1 deferred revenue supplied **$651.2m of cash inflow**, alongside reported FCF of $652.8m. Simply subtracting the whole inflow would not establish sustainable cash flow: customer advances are part of the company's stated conversion strategy, and other working-capital movements also matter. The more useful question is how much advance coverage can be retained as delivery grows. [Q1 cash-flow statement](https://s205.q4cdn.com/554782763/files/doc_financials/2026/q1/Vertiv-First-Quarter-2026-Earnings-Release.pdf); [May cash-conversion discussion](https://s205.q4cdn.com/554782763/files/doc_presentations/2026/05/22/Vertiv-2026-Investor-Conference_May-19-2026.pdf).

Returning Q2-Q4 deferred revenue / quarterly sales to the FY2025 Q4 level reduces model FCF by **${change:,.1f}m ({pct:.1%})**, from ${a['adjusted_fcf']:,.1f}m to ${float(cash['fcf']):,.1f}m, with EPS unchanged. Keeping Q1 coverage instead raises FCF to approximately $2,857.1m. These are one-factor sensitivities, not forecasts of receipts or losses.

{effects}

This separates three issues: whether orders convert to revenue, whether that revenue earns the assumed margin, and whether earnings convert into cash. The [sensitivity output](one_factor_sensitivity.csv) and [calculation](../src/sensitivity.py) expose each change independently.

## 4. Valuation and reverse expectations

The market anchor is the **10 June 2026 New York regular-session Close**, excluding dividend-adjusted Close. Market-cap and EV estimates use the last disclosed 384.109m ordinary shares and March cash/debt; EPS uses diluted shares. This produces a market-cap proxy of $107.927bn, EV proxy of $108.698bn and base-model FCF yield of **{m['fcf_yield']:.2%}**. [Selected price evidence](../sources/market/price_evidence.csv); [share count and balance sheet](https://www.sec.gov/Archives/edgar/data/1674101/000162828026026556/vrt-20260331.htm).

Eaton's same-date company-guidance P/E is {m['peer_price_to_guidance']:.2f}x, versus Vertiv's {m['price_to_company_guidance']:.2f}x. The comparison provides context for the premium, not a normalised peer valuation or an automatic fair multiple. Business mix, growth and accounting differ. [Eaton Q1 guidance](https://www.eaton.com/content/dam/eaton/company/investor-relations/quarterly-earnings/filings/2026/q1/q1-2026-earnings-complete.pdf).

The long-term base takes the low end of management's growth ambition and a one-percentage-point haircut to its 27% margin threshold. The **30x exit P/E and 10% annual price-return hurdle are research judgments**. They allow a continuing growth premium but assume compression from the starting multiple; neither is a consensus estimate or WACC.

{scenario}

The base implies a $373.42 end-2030 price. At the $280.98 entry price, meeting a 10% price-return hurdle requires **{b['required_terminal_pe']:.2f}x exit P/E** under the same earnings assumptions. At a 30x exit, the corresponding entry price is **${b['hurdle_consistent_entry_price']:.2f}**. That is a hurdle-consistent entry calculation, not a twelve-month target or DCF value. Holding the exit multiple at 30x instead requires approximately 23.65% revenue CAGR at a 26% margin, or a 30.21% margin at 20% growth.

The horizon is 4.5585 years. Price returns exclude interim dividends. The model applies 24% tax to GAAP pretax earnings before adding back intangible amortisation, assumes 3m annual share dilution to 404m shares, and holds amortisation and interest flat. It assigns no scenario probabilities, repurchases or separate value for accumulated cash. Translating management's 21% growth midpoint and 27% margin threshold through the same bridge gives $13.47 EPS and 8.30% annual price appreciation at 30x; these are model translations, not management EPS guidance.

## 5. Evidence that would change the view

| Question | Evidence to monitor | Model implication |
| --- | --- | --- |
| Can the H2 earnings ramp be delivered? | Q2 execution versus revenue/margin guidance; later shipment mix, capacity utilisation and pricing/cost evidence | Revisit delivery phasing and the 25.02% H2 margin requirement |
| Is customer funding durable? | Advance-payment terms, deferred-revenue coverage, receivable collection and inventory build | Revisit FCF independently of EPS |
| Does capacity convert into profitable shipments? | Product/plant-specific ramp evidence and EMEA recovery | Change growth and margin assumptions; avoid adding unrelated capacity measures |
| Does the price compensate for execution risk? | Historical entry valuation versus the selected growth, margin and exit-P/E combination | Reassess the return hurdle and watchlist stance |

Grid energisation is not automatically a revenue-recognition gate for equipment suppliers; product revenue is often recognised on shipment or delivery. Project stages and payment terms must be checked before mapping a grid delay into Vertiv earnings. The companion [Grid mechanism study](https://github.com/YuyangJiaoCaelis/ai-data-centre-grid-monitor) studies flexibility economics, not this company's revenue recognition.

## Sources, reproducibility and version

The [financial source table](../data/source_financials.csv) links observations to issuer documents; [source decisions](../sources/source_decisions.json) retain disclosure conflicts. Q3 2025 CFO/FCF use the later, pre-cutoff revised $482.7m/$436.0m series rather than the initial $508.7m/$462.0m release. Q4 GAAP operating profit uses the $579.9m value supported by reconciliation. Derived quarterly amounts are labelled in the data.

The repository provides [the editable workbook](Vertiv_Investment_Model_2026-06-10_v3.xlsx), [numerical results](investment_view.json), source text snapshots and [run instructions](../README.md). Source URLs and publication dates are retained in the [ledger](../sources/source_ledger.json). The workbook and report represent the published default assumptions; changed inputs require refreshed outputs and review of the written view.

This is a November reconstruction of a June information set, with no subsequent results used to validate the thesis. Earlier public files are preserved in [the original-version archive](../archive/2026-06-10/README.md).
'''
    (ROOT/'outputs/Vertiv_Single_Stock_Industrial_Technology_Note.md').write_text(text)
    print('Updated public Vertiv note.')

if __name__=='__main__':main()
