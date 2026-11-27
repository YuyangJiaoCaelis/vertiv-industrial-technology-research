"""Point-in-time, conditional quarterly operating/cash model. No network calls.

All amounts USD millions except rates and per-share figures. Original-backlog
cohort is explicitly separate from total backlog: post-cutoff bookings are not
observable and are never fabricated as reported data.
"""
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
    rows = list(csv.DictReader((ROOT / "data/source_financials.csv").open()))
    values = {}
    for r in rows:
        key = (r["metric"], r["period"])
        if key in values:
            raise ValueError(f"Duplicate canonical source key: {key}")
        values[key] = float(r["value"])
    return rows, values


def calibration(v):
    def s(m, p): return v[m, p]
    q1 = "2026Q1"
    rev = s("revenue", q1)
    q2rev = (s("guidance_revenue_low", "2026Q2") + s("guidance_revenue_high", "2026Q2")) / 2
    fyrev = (s("guidance_revenue_low", "2026FY") + s("guidance_revenue_high", "2026FY")) / 2
    q2op = s("guidance_reconciliation_adjusted_operating_profit", "2026Q2")
    fyop = s("guidance_reconciliation_adjusted_operating_profit", "2026FY")
    h2rev = fyrev - rev - q2rev
    w3 = s("revenue", "2025Q3") / (s("revenue", "2025Q3") + s("revenue", "2025Q4"))
    refrev = [rev, q2rev, h2rev*w3, h2rev*(1-w3)]
    spread = [0, 0] + [s("adjusted_operating_profit", p)/s("revenue", p)
                         - s("adjusted_operating_profit", "2025Q2")/s("revenue", "2025Q2")
                         for p in ["2025Q3", "2025Q4"]]
    q2margin = q2op/q2rev
    guide_factor = (fyop-s("adjusted_operating_profit", q1)-q2op-q2margin*h2rev) / sum(refrev[i]*spread[i] for i in (2,3))
    # The cohort allocation is an explicit, unobserved calibration assumption.
    backlog = s('backlog','2025FY')
    q1_old_share = .85
    cohort_fraction = .70
    q1_old = rev*q1_old_share
    old_future = backlog*cohort_fraction-q1_old
    weights = [0]+[x/(fyrev-rev) for x in refrev[1:]]
    new_business = [rev-q1_old]+[refrev[i]-old_future*weights[i] for i in (1,2,3)]
    inc_margin = (s("adjusted_operating_profit","2025Q4")-s("adjusted_operating_profit","2025Q3"))/(s("revenue","2025Q4")-s("revenue","2025Q3"))
    q2interest=s("guidance_reconciliation_adjusted_net_interest","2026Q2")
    fyinterest=s("guidance_reconciliation_adjusted_net_interest","2026FY")
    q1interest=s("adjusted_net_interest",q1)
    q2tax=s("guidance_reconciliation_adjusted_income_tax","2026Q2")
    fytax=s("guidance_reconciliation_adjusted_income_tax","2026FY")
    q1tax=s("adjusted_income_tax",q1)
    h2interest=(fyinterest-q1interest-q2interest)/2
    h2rate=(fytax-q1tax-q2tax)/(fyop-s("adjusted_operating_profit",q1)-q2op-2*h2interest)
    # Published net-capex increase, rather than annualizing a seasonal Q1 rate.
    net_capex_budget=s("capex","2025FY")+s("capitalized_software","2025FY")+s("guidance_fcf_bridge_net_capex_increase","2026FY")
    future_net_capex_rate=(net_capex_budget-s("capex",q1)-s("capitalized_software",q1))/(fyrev-rev)
    # Cash-tax planning bridge. Q1 cash tax is an accounting-derived proxy;
    # it is labelled as such, not a reported cash-taxes-paid footnote.
    cash_tax_budget=s("cash_taxes_paid","2025FY")+s("guidance_fcf_bridge_cash_taxes_increase","2026FY")
    q1_cash_tax_proxy=s("gaap_income_tax",q1)-s("cf_deferred_taxes",q1)-s("cf_income_taxes",q1)
    future_tax_expense=fytax-q1tax
    cash_tax_extra=cash_tax_budget-q1_cash_tax_proxy-future_tax_expense
    ref_taxes=[q1tax,q2tax]+[(refrev[i]*(q2margin+spread[i]*guide_factor)-h2interest)*h2rate for i in (2,3)]
    tax_wc=[s("cf_income_taxes",q1)]+[-cash_tax_extra*t/future_tax_expense for t in ref_taxes[1:]]
    return dict(reference_revenue=refrev,margin_spread=spread,q2_margin=q2margin,
                guide_seasonal_factor=guide_factor,weights=weights,new_business=new_business,
                backlog=backlog,q1_old_share=q1_old_share,cohort_fraction=cohort_fraction,
                contribution_margin=inc_margin,interest=[q1interest,q2interest,h2interest,h2interest],
                tax_rate=[q1tax/(s("adjusted_operating_profit",q1)-q1interest),q2tax/(q2op-q2interest),h2rate,h2rate],
                intangible_amort=[s("intangible_amortization",q1),s('guidance_reconciliation_intangible_amortization','2026Q2')]+[(s('guidance_reconciliation_intangible_amortization','2026FY')-s('intangible_amortization',q1)-s('guidance_reconciliation_intangible_amortization','2026Q2'))/2]*2,
                shares=[s("diluted_shares",q1)]+[s('guidance_reconciliation_diluted_shares','2026FY')]*3,
                gross_margin=1-s("cogs",q1)/rev,
                dso=s("ar","2025FY")/s("revenue","2025Q4")*92,
                dio=s("inventory","2025FY")/s("cogs","2025Q4")*92,
                dpo=s("ap","2025FY")/s("cogs","2025Q4")*92,
                prior_deferred_ratio=s("deferred_revenue","2025FY")/s("revenue","2025Q4"),
                latest_deferred_ratio=s("deferred_revenue",q1)/rev,
                oca_ratio=(s("other_current_assets",q1)-s('restricted_cash',q1))/rev,
                restricted_cash=s('restricted_cash',q1),
                accrued_ratio=(s("accrued_expenses",q1)-sum(s(k,q1) for k in ['contingent_consideration_liability','current_operating_lease_liability','restructuring_liability']))/rev,
                fixed_accrued=sum(s(k,q1) for k in ['contingent_consideration_liability','current_operating_lease_liability','restructuring_liability']),
                capex_rate=future_net_capex_rate-s("capitalized_software",q1)/rev,software_rate=s("capitalized_software",q1)/rev,
                net_capex_budget=net_capex_budget,cash_tax_budget=cash_tax_budget,
                q1_cash_tax_proxy=q1_cash_tax_proxy,tax_wc=tax_wc,
                depreciation_rate=s("cf_depreciation",q1)/rev,sbc_rate=s("cf_stock_compensation",q1)/rev,
                other_amort=s("cf_amortization",q1)-s("intangible_amortization",q1),
                debt_amort=s("cf_debt_cost_amortization",q1),fy_revenue=fyrev,fy_adj_op=fyop,
                fy_fcf_low=s("guidance_fcf_low","2026FY"),fy_fcf_high=s("guidance_fcf_high","2026FY"))


def default_cases(c):
    base=dict(name="Guidance reference",cohort_fraction=[.70]*4,
              delay_fraction=[0]*4,cancel_fraction=[0]*4,
              new_business=c["new_business"].copy(),seasonal_factor=[c["guide_seasonal_factor"]]*4,
              contribution_margin=[c["contribution_margin"]]*4,price_cost_bps=[0]*4,
              extra_ramp_cost=[0]*4,dso=[c["dso"]]*4,dio=[c["dio"]]*4,dpo=[c["dpo"]]*4,
              deferred_ratio=[(c["prior_deferred_ratio"]+c["latest_deferred_ratio"])/2]*4,
              inventory_hold_fraction=[.5]*4,capex_rate=[c["capex_rate"]]*4,
              tax_rate=c["tax_rate"].copy(),shares=c["shares"].copy())
    slow=copy.deepcopy(base)
    slow.update(name="Delivery and cash stress",delay_fraction=[0,.20,.20,.20],
                cancel_fraction=[0,.01,.01,.01],seasonal_factor=[.75]*4,
                extra_ramp_cost=[0,20,20,20],dso=[c["dso"]+10]*4,dio=[c["dio"]+10]*4,
                deferred_ratio=[c["prior_deferred_ratio"]]*4)
    fast=copy.deepcopy(base)
    fast.update(name="Faster conversion",cohort_fraction=[.75]*4,
                seasonal_factor=[1.0]*4,dso=[c["dso"]-5]*4,
                deferred_ratio=[c["latest_deferred_ratio"]]*4)
    return [base,slow,fast]


def validate_assumptions(v,c,a):
    required=default_cases(c)[0]
    for key in required:
        if key=='name':continue
        values=a.get(key)
        if not isinstance(values,list) or len(values)!=4 or any(not isinstance(x,(float,int)) or not math.isfinite(x) for x in values):
            raise ValueError(f'{key}: four finite quarterly inputs required')
    for key in ['cohort_fraction','delay_fraction','cancel_fraction','inventory_hold_fraction','tax_rate']:
        if any(not 0<=x<=1 for x in a[key]):raise ValueError(f'{key}: must be between zero and one')
    lower=v['revenue','2026Q1']*c['q1_old_share']/c['backlog']
    if any(x<lower for x in a['cohort_fraction'][1:]):raise ValueError('cohort_fraction: below Q1 recognized cohort')
    for key in ['new_business','extra_ramp_cost','dso','dio','dpo','deferred_ratio','capex_rate']:
        if any(x<0 for x in a[key]):raise ValueError(f'{key}: negative values are not admissible')
    if any(x<=0 for x in a['shares']):raise ValueError('shares: must be positive')


def calculate(v, c, a):
    validate_assumptions(v,c,a)
    q1="2026Q1"
    s=lambda m,p=q1:v[m,p]
    actual={k:s(k) for k in ["revenue","cogs","adjusted_operating_profit","gaap_net_income","adjusted_net_income","diluted_shares","cfo","capex","capitalized_software","adjusted_fcf","ar","inventory","ap","deferred_revenue","other_current_assets","accrued_expenses"]}
    actual.update(period=q1,adjusted_eps=s("adjusted_net_income")/s("diluted_shares"),
                  adjusted_margin=s("adjusted_operating_profit")/s("revenue"),
                  opening_cohort=c["backlog"],planned_old=s("revenue")*c["q1_old_share"],
                  old_delivered=s("revenue")*c["q1_old_share"],cancelled_old=0.0,carry_old=0.0,
                  remaining_old=c["backlog"]-s("revenue")*c["q1_old_share"],
                  new_business=s("revenue")*(1-c["q1_old_share"]),
                  net_interest=s("adjusted_net_interest"),tax=s("adjusted_income_tax"),
                  intangible_amort=s("intangible_amortization"),
                  cf_depreciation=s("cf_depreciation"),cf_amortization=s("cf_amortization"),
                  cf_stock_compensation=s("cf_stock_compensation"),cf_debt_cost_amortization=s("cf_debt_cost_amortization"),
                  cf_deferred_taxes=s("cf_deferred_taxes"),cf_contingent_fair_value=s("cf_contingent_fair_value"),
                  cf_other_noncash=s("cf_other_noncash"),cf_working_capital=s("cf_working_capital"),
                  cf_receivables=s("cf_receivables"),cf_inventory=s("cf_inventory"),cf_payables=s("cf_payables"),
                  cf_deferred_revenue=s("cf_deferred_revenue"),cf_other_current_assets=s("cf_other_current_assets"),
                  cf_accrued_liabilities=s("cf_accrued_liabilities"),cf_income_taxes=s("cf_income_taxes"))
    rows=[actual]
    for i in range(1,4):
        prev=rows[-1]
        planned=(c["backlog"]*a["cohort_fraction"][i]-actual["old_delivered"])*c["weights"][i]
        available=planned+prev["carry_old"]
        cancelled=available*a["cancel_fraction"][i]
        delivered=(available-cancelled)*(1-a["delay_fraction"][i])
        carry=available-cancelled-delivered
        revenue=delivered+a["new_business"][i]
        if revenue<=0:raise ValueError('Revenue must be positive for days and margin ratios')
        reference_margin=c["q2_margin"]+c["margin_spread"][i]*a["seasonal_factor"][i]
        adj_op=c["reference_revenue"][i]*reference_margin+(revenue-c["reference_revenue"][i])*a["contribution_margin"][i]+revenue*a["price_cost_bps"][i]/10000-a["extra_ramp_cost"][i]
        tax=(adj_op-c["interest"][i])*a["tax_rate"][i]
        adj_ni=adj_op-c["interest"][i]-tax
        gaap_ni=adj_ni-c["intangible_amort"][i]
        cogs=revenue*(1-c["gross_margin"])
        ar=revenue/DAYS[i]*a["dso"][i]
        inventory=cogs/DAYS[i]*a["dio"][i]+carry*(1-c["gross_margin"])*a["inventory_hold_fraction"][i]
        ap=cogs/DAYS[i]*a["dpo"][i]
        deferred=revenue*a["deferred_ratio"][i]
        # Restricted cash is held constant; its reclassification is not operating WC.
        oca=revenue*c["oca_ratio"]+c['restricted_cash']
        # No artificial CFO credit from acquisition, lease or restructuring balances.
        accrued=revenue*c["accrued_ratio"]+c['fixed_accrued']
        x=dict(period=PERIODS[i],opening_cohort=prev["remaining_old"],planned_old=planned,
               old_delivered=delivered,cancelled_old=cancelled,carry_old=carry,
               remaining_old=prev["remaining_old"]-delivered-cancelled,new_business=a["new_business"][i],
               revenue=revenue,cogs=cogs,adjusted_operating_profit=adj_op,adjusted_margin=adj_op/revenue,
               net_interest=c["interest"][i],tax=tax,adjusted_net_income=adj_ni,
               diluted_shares=a["shares"][i],adjusted_eps=adj_ni/a["shares"][i],
               intangible_amort=c["intangible_amort"][i],gaap_net_income=gaap_ni,
               ar=ar,inventory=inventory,ap=ap,deferred_revenue=deferred,other_current_assets=oca,accrued_expenses=accrued,
               cf_receivables=prev["ar"]-ar,cf_inventory=prev["inventory"]-inventory,
               cf_payables=ap-prev["ap"],cf_deferred_revenue=deferred-prev["deferred_revenue"],
               cf_other_current_assets=prev["other_current_assets"]-oca,
               cf_accrued_liabilities=accrued-prev["accrued_expenses"],cf_income_taxes=c["tax_wc"][i],
               cf_depreciation=revenue*c["depreciation_rate"],cf_amortization=c["intangible_amort"][i]+c["other_amort"],
               cf_stock_compensation=revenue*c["sbc_rate"],cf_debt_cost_amortization=c["debt_amort"],
               cf_deferred_taxes=0.0,cf_contingent_fair_value=0.0,cf_other_noncash=0.0,
               capex=c["reference_revenue"][i]*a["capex_rate"][i],
               capitalized_software=c["reference_revenue"][i]*c["software_rate"])
        x["cf_working_capital"]=sum(x[k] for k in ["cf_receivables","cf_inventory","cf_payables","cf_deferred_revenue","cf_other_current_assets","cf_accrued_liabilities","cf_income_taxes"])
        x["cfo"]=x["gaap_net_income"]+sum(x[k] for k in ["cf_depreciation","cf_amortization","cf_stock_compensation","cf_debt_cost_amortization","cf_deferred_taxes","cf_contingent_fair_value","cf_other_noncash","cf_working_capital"])
        x["adjusted_fcf"]=x["cfo"]-x["capex"]-x["capitalized_software"]
        rows.append(x)
    total={k:sum(x[k] for x in rows) for k in ["revenue","adjusted_operating_profit","adjusted_net_income","gaap_net_income","cfo","capex","capitalized_software","adjusted_fcf","cf_deferred_revenue","cf_working_capital"]}
    total["diluted_shares"]=sum(x["diluted_shares"]*d for x,d in zip(rows,DAYS))/sum(DAYS)
    total["adjusted_eps"]=total["adjusted_net_income"]/total["diluted_shares"]
    total["adjusted_margin"]=total["adjusted_operating_profit"]/total["revenue"]
    total["remaining_old"]=rows[-1]["remaining_old"]
    total["carry_old"]=rows[-1]["carry_old"]
    return dict(name=a["name"],quarters=rows,annual=total)


def validate(v,c,cases,results):
    checks=[]
    def check(name,condition,detail=""):
        checks.append(dict(check=name,passed=bool(condition),detail=detail))
    def close(x,y,tol=1e-6): return abs(x-y)<tol
    base=results[0]
    check("Guidance revenue reference reproduces midpoint",close(base["annual"]["revenue"],c["fy_revenue"]))
    check("Guidance operating-profit reference reproduces midpoint",close(base["annual"]["adjusted_operating_profit"],c["fy_adj_op"]))
    check('Q2 adjusted earnings matches detailed guidance',close(base['quarters'][1]['adjusted_net_income'],v['guidance_reconciliation_adjusted_net_income','2026Q2'],.11))
    check('FY adjusted earnings matches detailed guidance',close(base['annual']['adjusted_net_income'],v['guidance_reconciliation_adjusted_net_income','2026FY'],.11))
    check('Net capex budget ties planning bridge',close(base['annual']['capex']+base['annual']['capitalized_software'],c['net_capex_budget']))
    check('Cash tax budget ties reference ledger',close(c['q1_cash_tax_proxy']+sum(q['tax']-q['cf_income_taxes'] for q in base['quarters'][1:]),c['cash_tax_budget']))
    for result in results:
        q1=result["quarters"][0]
        check(result["name"]+": Q1 actual unchanged",close(q1["revenue"],v["revenue","2026Q1"]) and close(q1["adjusted_fcf"],v["adjusted_fcf","2026Q1"]))
        check(result["name"]+": original cohort conservation",close(c["backlog"],sum(q["old_delivered"]+q["cancelled_old"] for q in result["quarters"])+result["annual"]["remaining_old"]))
        check(result["name"]+": deferred cohort within remaining stock",all(q["carry_old"]<=q["remaining_old"]+1e-6 and q["remaining_old"]>=0 for q in result["quarters"]))
        for q in result["quarters"]:
            check(result["name"]+q["period"]+": cash identity",close(q["cfo"]-q["capex"]-q["capitalized_software"],q["adjusted_fcf"],.11))
    # Genuine perturbations, not assertions that preferred conclusions stay top.
    low=copy.deepcopy(cases[0]);low["cohort_fraction"]=[.60]*4
    r=calculate(v,c,low)
    check("Lower old-cohort realization lowers revenue and EPS",r["annual"]["revenue"]<base["annual"]["revenue"] and r["annual"]["adjusted_eps"]<base["annual"]["adjusted_eps"])
    wc=copy.deepcopy(cases[0]);wc["deferred_ratio"]=[c["prior_deferred_ratio"]]*4
    r=calculate(v,c,wc)
    check("Advance normalization changes FCF but not EPS",r["annual"]["adjusted_fcf"]<base["annual"]["adjusted_fcf"] and close(r["annual"]["adjusted_eps"],base["annual"]["adjusted_eps"]))
    slow=copy.deepcopy(cases[0]);slow["delay_fraction"]=[0,.2,.2,.2]
    r=calculate(v,c,slow)
    check("Deferral crosses quarters without vanishing",r["quarters"][1]["carry_old"]>0 and r["annual"]["revenue"]<base["annual"]["revenue"])
    catch=copy.deepcopy(cases[0]);catch['delay_fraction']=[0,.2,0,0]
    r=calculate(v,c,catch)
    check('Temporary delay catches up without deleting revenue',close(r['annual']['revenue'],base['annual']['revenue']) and close(r['annual']['carry_old'],0))
    for key in ['delay_fraction','cancel_fraction']:
        edge=copy.deepcopy(cases[0]);edge[key]=[0,1,1,1];r=calculate(v,c,edge)
        check('100 percent '+key+' conserves original cohort',close(c['backlog'],sum(q['old_delivered']+q['cancelled_old'] for q in r['quarters'])+r['annual']['remaining_old']) and all(q['remaining_old']>=0 for q in r['quarters']))
    for key,bad in [('cohort_fraction',[.1]*4),('delay_fraction',[1.1]*4),('cancel_fraction',[-.1]*4),('shares',[0]*4),('dso',[-1]*4),('dio',[1,2]),('new_business',[float('nan')]*4)]:
        invalid=copy.deepcopy(cases[0]);invalid[key]=bad
        try:calculate(v,c,invalid);rejected=False
        except ValueError:rejected=True
        check('Reject invalid '+key,rejected)
    for key,delta in [('dso',1),('dio',1),('dpo',1),('deferred_ratio',.1)]:
        change=copy.deepcopy(cases[0]);change[key]=[x+delta for x in change[key]];r=calculate(v,c,change)
        last=base['quarters'][-1]
        expected={'dso':-last['revenue']/92,'dio':-last['cogs']/92,'dpo':last['cogs']/92,'deferred_ratio':last['revenue']*.1}[key]
        check(key+' marginal cash identity and unchanged EPS',close(r['annual']['adjusted_fcf']-base['annual']['adjusted_fcf'],expected) and close(r['annual']['adjusted_eps'],base['annual']['adjusted_eps']))
    # Q1 CFO is from reported cash movements, not naive balance-sheet subtraction.
    q=base["quarters"][0]
    q1cfo=q["gaap_net_income"]+sum(q[k] for k in ["cf_depreciation","cf_amortization","cf_deferred_taxes","cf_debt_cost_amortization","cf_stock_compensation","cf_contingent_fair_value","cf_other_noncash","cf_working_capital"])
    check("Q1 GAAP-to-CFO independently reconciles",close(q1cfo,q["cfo"],.11))
    check("Canonical FY25 quarterly CFO ties annual",close(sum(v["cfo",f"2025Q{i}"] for i in range(1,5)),v["cfo","2025FY"],.11))
    check("Canonical FY25 quarterly FCF ties annual",close(sum(v["adjusted_fcf",f"2025Q{i}"] for i in range(1,5)),v["adjusted_fcf","2025FY"],.11))
    ledger=json.loads((ROOT/"sources/source_ledger.json").read_text())
    check("All evidence predates information cutoff",all(x["publication_date"]<=CUTOFF for x in ledger))
    for source in ledger:
        if source.get("sha256") and source.get("local_file"):
            check("Source hash: "+source["source_id"],hashlib.sha256((ROOT/"sources"/source["local_file"]).read_bytes()).hexdigest()==source["sha256"])
    if any(not x["passed"] for x in checks):
        raise AssertionError([x for x in checks if not x["passed"]])
    return checks


def main():
    rows,v=load_sources();c=calibration(v)
    case_path=ROOT/"data/model_assumptions.json"
    if not case_path.exists():
        case_path.write_text(json.dumps(dict(information_cutoff=CUTOFF,rebuilt_on="2026-11-27",
            classification="analyst conditional scenarios, not observed backlog cohort splits",
            cases=default_cases(c)),indent=2))
    cases=json.loads(case_path.read_text())["cases"]
    results=[calculate(v,c,a) for a in cases]
    checks=validate(v,c,cases,results)
    out=ROOT/"outputs";out.mkdir(exist_ok=True)
    (out/"model_results.json").write_text(json.dumps(dict(calibration=c,cases=results),indent=2))
    with (out/"quarterly_forecasts.csv").open("w",newline="") as f:
        fields=["case"]+list(results[0]["quarters"][0])
        writer=csv.DictWriter(f,fieldnames=fields);writer.writeheader()
        for r in results:
            for q in r["quarters"]:writer.writerow(dict(case=r["name"],**q))
    run=dict(status="screen-grade",information_cutoff=CUTOFF,rebuilt_on="2026-11-27",checks=checks,
             tests_passed=len(checks),limitations=["Opening-cohort fraction and Q1 attribution unobserved; explicitly calibrated scenario inputs.","Guidance reference replicates management revenue/EBIT; not an independent earnings forecast.","Quarterly engine excludes price/consensus inputs; historical valuation is handled by investment_view.py.","Working capital scenarios omit future acquisition/FX changes; FCF is not forced to management guidance."])
    (out/"run_log.json").write_text(json.dumps(run,indent=2))
    print(json.dumps(dict(tests_passed=len(checks),scenarios=[dict(case=r["name"],**r["annual"]) for r in results]),indent=2))


if __name__=="__main__":main()
