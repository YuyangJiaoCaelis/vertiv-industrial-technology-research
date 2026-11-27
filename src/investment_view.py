"""Historical valuation and independent underwriting, using the June10 EOD set.

Keep the validated quarterly engine intact. This module owns the valuation
inputs, endpoint scenarios and price-return backsolves; no current quote APIs.
"""
from __future__ import annotations
import csv
import hashlib
import json
from datetime import date
from quarterly_model import ROOT, load_sources, calibration, calculate

ASOF='2026-06-10'
HORIZON='2030-12-31'
YEARS=(date.fromisoformat(HORIZON)-date.fromisoformat(ASOF)).days/365.25

def inputs():
    market=json.loads((ROOT/'sources/market/market_sources.json').read_text())
    _,v=load_sources()
    ledger={s['source_id']:s for s in json.loads((ROOT/'sources/source_ledger.json').read_text())}
    may='https://s205.q4cdn.com/554782763/files/doc_presentations/2026/05/22/Vertiv-2026-Investor-Conference_May-19-2026.pdf'
    etn='https://www.eaton.com/content/dam/eaton/company/investor-relations/quarterly-earnings/filings/2026/q1/q1-2026-earnings-complete.pdf'
    return dict(information_cutoff=ASOF,market_convention='New York regular-session close; dividend-adjusted close excluded',
        reconstructed_on='2026-11-27',horizon=HORIZON,holding_years=YEARS,
        market=dict(price=market['canonical_prices']['VRT'],peer_price=market['canonical_prices']['ETN'],
          ordinary_shares=market['balance_sheet_anchors'][0]['value'],ordinary_shares_date='2026-04-20',
          cash=v['bs_cash','2026Q1'],debt=v['bs_long_term_debt','2026Q1']+v['bs_current_debt','2026Q1'],
          fy2026_guidance_eps=6.35,peer_fy2026_guidance_eps_low=13.05,peer_fy2026_guidance_eps_high=13.50),
        company=dict(fy2025_revenue=v['revenue','2025FY'],fy2026_revenue_midpoint=13750,
          organic_cagr_low=.20,organic_cagr_high=.22,operating_margin_target=.27,
          approximate_2030_revenue=26000,fcf_conversion_low=.95,fcf_conversion_high=1.0,
          diluted_shares_2026=392,annual_share_dilution=3,tax_2027_2030=.24),
        common=dict(growth_years=5,dilution_years=4,holding_years=YEARS,
          tax_rate=.24,annual_share_dilution=3,starting_diluted_shares=392,
          intangible_amortization=v['guidance_reconciliation_intangible_amortization','2026FY'],
          net_interest=v['guidance_reconciliation_adjusted_net_interest','2026FY'],price_return_hurdle=.10),
        cases=[
          dict(name='Research base',organic_cagr=.20,operating_margin=.26,terminal_pe=30,
            rationale='Endorse May-reaffirmed FY2026 guide. Underwrite the low end of 2030 growth and a 100bp haircut to the margin target; terminal premium compresses with maturity.'),
          dict(name='Delivery and cash stress',organic_cagr=.15,operating_margin=.23,terminal_pe=25,
            rationale='Project slippage and weaker market-share gains reduce growth; operating leverage misses and the growth premium compresses.'),
          dict(name='Faster conversion',organic_cagr=.22,operating_margin=.28,terminal_pe=35,
            rationale='Upper-end organic growth, margin beyond the 27%+ target and a persistent growth premium; not a probability estimate.')],
        sources=dict(may_investor_day=dict(url=may,event_date='2026-05-19',available_version_date='2026-05-22',
          financial_targets_pages='39,44–47',tax_and_shares_page=56,
          file='sources/thesis/vrt_2026_investor_day_may19_posted_may22.txt'),
          vrt_q1=dict(url=ledger['vrt_q1_2026']['url'],publication_date='2026-04-22'),
          vrt_10q=dict(url='https://www.sec.gov/Archives/edgar/data/1674101/000162828026026556/vrt-20260331.htm',publication_date='2026-04-22'),
          etn_q1=dict(url=etn,publication_date='2026-05-05',pages='1–2 guidance;7 after-tax adjustments'),
          prices=dict(url='https://chartexchange.com/symbol/nyse-vrt/historical/',peer_url='https://chartexchange.com/symbol/nyse-etn/historical/',observation_date=ASOF)),
        interpretations=[
          'Organic CAGR applied to reported FY2025 sales assumes no additional net acquisition/FX contribution; not a reported future sales bridge.',
          '24% tax applies to GAAP pretax earnings, then intangible amortization is added back to match the issuer adjusted-earnings convention.',
          'Flat interest and amortization are simplifications anchored to FY2026; no extra M&A, repurchases or separate retained-cash value is forecast.',
          'Terminal P/E, 10% price-return hurdle and scenario probabilities (none assigned) are analyst judgments, not consensus or WACC.',
          'Endpoint price and annualized PRICE return exclude interim dividends. Hurdle-consistent entry price is not a 12-month target or full DCF.',
          'Market capitalization and EV use last-disclosed shares and March31 cash/debt, so they are dated proxies rather than exact June10 balance-sheet values.'])

def endpoint(x,a):
    co=x['common'];m=x['market'];c=x['company']
    rev=c['fy2025_revenue']*(1+a['organic_cagr'])**co['growth_years']
    op=rev*a['operating_margin'];amort=co['intangible_amortization'];interest=co['net_interest']
    gaap_pretax=op-amort-interest;tax=gaap_pretax*co['tax_rate'];gaap_ni=gaap_pretax-tax
    adj_ni=gaap_ni+amort
    shares=co['starting_diluted_shares']+co['annual_share_dilution']*co['dilution_years']
    eps=adj_ni/shares;price=eps*a['terminal_pe'];factor=(1+co['price_return_hurdle'])**co['holding_years']
    required_eps=m['price']*factor/a['terminal_pe']
    required_ebit=(required_eps*shares-amort)/(1-co['tax_rate'])+amort+interest
    return dict(name=a['name'],**{k:a[k] for k in ['organic_cagr','operating_margin','terminal_pe']},
      revenue=rev,adjusted_ebit=op,intangible_amortization=amort,net_interest=interest,
      gaap_pretax=gaap_pretax,tax=tax,gaap_net_income=gaap_ni,adjusted_net_income=adj_ni,
      diluted_shares=shares,adjusted_eps=eps,terminal_price=price,
      cumulative_price_return=price/m['price']-1,annualized_price_return=(price/m['price'])**(1/co['holding_years'])-1,
      hurdle_consistent_entry_price=price/factor,required_terminal_pe=m['price']*factor/eps,
      required_2030_eps=required_eps,required_margin=required_ebit/rev,
      required_growth=(required_ebit/a['operating_margin']/c['fy2025_revenue'])**(1/co['growth_years'])-1,
      remaining_growth_from_2026=(rev/c['fy2026_revenue_midpoint'])**.25-1)

def main():
    x=inputs();path=ROOT/'data/valuation_inputs.json'
    if not path.exists():path.write_text(json.dumps(x,indent=2))
    else:x=json.loads(path.read_text())
    _,v=load_sources();c=calibration(v)
    qcases=json.loads((ROOT/'data/model_assumptions.json').read_text())['cases']
    quarterly=[calculate(v,c,a) for a in qcases]
    for r,a in zip(quarterly,x['cases']):r['name']=a['name']
    future=[endpoint(x,a) for a in x['cases']]
    m=x['market'];base=quarterly[0]['annual'];cap=m['price']*m['ordinary_shares'];nd=m['debt']-m['cash']
    peer_eps=(m['peer_fy2026_guidance_eps_low']+m['peer_fy2026_guidance_eps_high'])/2
    metrics=dict(price=m['price'],market_cap_proxy=cap,net_debt_proxy=nd,enterprise_value_proxy=cap+nd,
      price_to_company_guidance=m['price']/m['fy2026_guidance_eps'],price_to_model_eps=m['price']/base['adjusted_eps'],
      fcf_yield=base['adjusted_fcf']/cap,peer_eps_midpoint=peer_eps,peer_price_to_guidance=m['peer_price']/peer_eps,
      guidance_pe_premium=(m['price']/m['fy2026_guidance_eps'])/(m['peer_price']/peer_eps)-1)
    company=endpoint(x,dict(name='Midpoint growth and 27% margin threshold translated',organic_cagr=.21,operating_margin=.27,terminal_pe=30))
    sensitivity=[endpoint(x,dict(x['cases'][0],terminal_pe=p)) for p in [25,30,35,40]]
    checks={
      'market_observation_matches_cutoff':x['sources']['prices']['observation_date']==ASOF,
      'all_company_evidence_before_cutoff':all(s.get('publication_date',s.get('available_version_date',ASOF))<=ASOF for s in x['sources'].values()),
      'EPS_uses_diluted_not_outstanding_shares':future[0]['diluted_shares']==404 and m['ordinary_shares']!=404,
      'base_aftertax_bridge':abs(future[0]['adjusted_net_income']-(future[0]['adjusted_ebit']-future[0]['net_interest']-future[0]['tax']))<1e-8,
      'hurdle_entry_price_reconciles':abs((future[0]['terminal_price']/future[0]['hurdle_consistent_entry_price'])**(1/YEARS)-1-x['common']['price_return_hurdle'])<1e-10,
      'required_PE_reconciles':abs((future[0]['adjusted_eps']*future[0]['required_terminal_pe']/m['price'])**(1/YEARS)-1-x['common']['price_return_hurdle'])<1e-10,
      'multiple_changes_return_not_EPS':all(abs(r['adjusted_eps']-future[0]['adjusted_eps'])<1e-10 for r in sensitivity),
    }
    # Backsolve must really deliver the chosen hurdle when fed back through model.
    for key,output in [('organic_cagr','required_growth'),('operating_margin','required_margin')]:
        test=endpoint(x,dict(x['cases'][0],**{key:future[0][output]}))
        checks['reverse_'+key]=abs(test['annualized_price_return']-x['common']['price_return_hurdle'])<1e-10
    if not all(checks.values()):raise AssertionError(checks)
    result=dict(inputs=x,market_metrics=metrics,quarterly_cases=quarterly,long_term_cases=future,
       management_reference=company,terminal_multiple_sensitivity=sensitivity,checks=checks)
    (ROOT/'outputs/investment_view.json').write_text(json.dumps(result,indent=2))
    with (ROOT/'outputs/valuation_scenarios.csv').open('w',newline='') as f:
        w=csv.DictWriter(f,fieldnames=list(future[0]));w.writeheader();w.writerows(future)
    print(json.dumps(dict(market=metrics,base2030=future[0],checks=len(checks)),indent=2))

if __name__=='__main__':main()
