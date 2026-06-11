# Vertiv Single-Stock Industrial Technology Research

## Research Question

How can AI data-centre demand translate into Vertiv's revenue visibility, margin scalability and valuation risk?

## What This Builds

This folder contains a concise single-stock research note on Vertiv Holdings Co. (`VRT`) designed to complement the broader AI data-centre grid constraint project.

The project converts public company evidence into:

- a backlog-to-revenue conversion framework;
- a revenue, margin and free-cash-flow driver bridge;
- a simple base/upside/downside scenario table;
- an investor-style debate around demand visibility, execution risk and valuation risk.

## Current Outputs

- `outputs/Vertiv_Single_Stock_Industrial_Technology_Note.pdf`
- `outputs/Vertiv_Single_Stock_Industrial_Technology_Note.docx`
- `outputs/Vertiv_Single_Stock_Industrial_Technology_Note.md`
- `outputs/vertiv_driver_summary.csv`
- `outputs/vertiv_scenario_table.csv`
- `figures/vertiv_driver_bridge.png`

## How To Run

```bash
python3 src/build_vertiv_single_stock_note.py
```

The script reads `data/vertiv_financial_inputs.csv`, calculates driver metrics and scenarios, writes CSV outputs, builds a chart, then generates the Markdown and DOCX research note.

## Scope Boundaries

This is a self-directed research exercise. It uses public company disclosures and a market-data snapshot. It does not include licensed consensus, detailed segment modelling, expert calls or a formal target price.
