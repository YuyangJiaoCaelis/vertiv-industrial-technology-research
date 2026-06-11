from __future__ import annotations

import csv
from pathlib import Path

from docx import Document
from docx.enum.text import WD_ALIGN_PARAGRAPH
from docx.shared import Inches, Pt
from PIL import Image, ImageDraw, ImageFont


ROOT = Path(__file__).resolve().parents[1]
DATA_PATH = ROOT / "data" / "vertiv_financial_inputs.csv"
OUTPUT_DIR = ROOT / "outputs"
FIGURE_DIR = ROOT / "figures"


def load_inputs() -> dict[tuple[str, str], dict[str, str]]:
    rows: dict[tuple[str, str], dict[str, str]] = {}
    with DATA_PATH.open(newline="", encoding="utf-8") as f:
        reader = csv.DictReader(f)
        for row in reader:
            rows[(row["metric"], row["period"])] = row
    return rows


def value(rows: dict[tuple[str, str], dict[str, str]], metric: str, period: str) -> float:
    return float(rows[(metric, period)]["value"])


def pct(numerator: float, denominator: float) -> float:
    return numerator / denominator * 100


def calculate_outputs(rows: dict[tuple[str, str], dict[str, str]]) -> tuple[list[dict[str, str]], list[dict[str, str]], dict[str, float]]:
    fy24_sales = value(rows, "net_sales", "FY2024")
    fy25_sales = value(rows, "net_sales", "FY2025")
    fy25_aop = value(rows, "adjusted_operating_profit", "FY2025")
    fy25_margin = value(rows, "adjusted_operating_margin", "FY2025")
    backlog_2025 = value(rows, "backlog", "Q4_2025")
    backlog_2024 = value(rows, "backlog", "Q4_2024_implied")
    book_to_bill = value(rows, "book_to_bill", "Q4_2025")
    orders_growth = value(rows, "organic_orders_growth", "Q4_2025")
    q1_sales = value(rows, "net_sales", "Q1_2026")
    q1_margin = value(rows, "adjusted_operating_margin", "Q1_2026")
    q1_fcf = value(rows, "adjusted_free_cash_flow", "Q1_2026")
    q1_leverage = value(rows, "net_leverage", "Q1_2026")
    fy26_sales_low = value(rows, "net_sales_guidance_low", "FY2026")
    fy26_sales_high = value(rows, "net_sales_guidance_high", "FY2026")
    fy26_aop_low = value(rows, "adjusted_operating_profit_guidance_low", "FY2026")
    fy26_aop_high = value(rows, "adjusted_operating_profit_guidance_high", "FY2026")
    fy26_margin_low = value(rows, "adjusted_operating_margin_guidance_low", "FY2026")
    fy26_margin_high = value(rows, "adjusted_operating_margin_guidance_high", "FY2026")
    fy26_eps_low = value(rows, "adjusted_eps_guidance_low", "FY2026")
    fy26_eps_high = value(rows, "adjusted_eps_guidance_high", "FY2026")
    fy26_fcf_low = value(rows, "adjusted_free_cash_flow_guidance_low", "FY2026")
    fy26_fcf_high = value(rows, "adjusted_free_cash_flow_guidance_high", "FY2026")
    enterprise_value = value(rows, "enterprise_value", "2026-06-09")
    forward_pe = value(rows, "forward_pe", "2026-06-09")

    fy26_sales_mid = (fy26_sales_low + fy26_sales_high) / 2
    fy26_aop_mid = (fy26_aop_low + fy26_aop_high) / 2
    fy26_margin_mid = (fy26_margin_low + fy26_margin_high) / 2
    fy26_eps_mid = (fy26_eps_low + fy26_eps_high) / 2
    fy26_fcf_mid = (fy26_fcf_low + fy26_fcf_high) / 2

    driver_summary = [
        {
            "driver": "Demand visibility",
            "evidence": f"Backlog of ${backlog_2025/1000:.1f}bn, {pct(backlog_2025, fy25_sales):.1f}% of FY2025 sales; Q4 book-to-bill ~{book_to_bill:.1f}x.",
            "research_read": "Backlog gives unusual forward revenue visibility for an industrial supplier exposed to AI data-centre capacity build-out.",
        },
        {
            "driver": "Growth conversion",
            "evidence": f"FY2026 revenue guidance midpoint ${fy26_sales_mid/1000:.2f}bn, {pct(fy26_sales_mid - fy25_sales, fy25_sales):.1f}% above FY2025.",
            "research_read": "The key stock question is conversion from orders/backlog into delivered revenue without bottlenecking execution.",
        },
        {
            "driver": "Margin scalability",
            "evidence": f"FY2026 adjusted operating margin midpoint {fy26_margin_mid:.1f}%, {((fy26_margin_mid - fy25_margin) * 100):.0f} bps above FY2025.",
            "research_read": "Operational leverage is becoming a core earnings driver, so mix, tariffs, capacity ramp and productivity need monitoring.",
        },
        {
            "driver": "Cash and balance sheet",
            "evidence": f"FY2026 adjusted FCF guidance midpoint ${fy26_fcf_mid/1000:.1f}bn; Q1 2026 net leverage ~{q1_leverage:.1f}x.",
            "research_read": "Cash conversion gives flexibility for capacity expansion and acquisitions while maintaining balance-sheet resilience.",
        },
        {
            "driver": "Valuation discipline",
            "evidence": f"Market snapshot showed forward P/E of {forward_pe:.1f}x and EV/FY2026 revenue guide of {enterprise_value/fy26_sales_mid:.1f}x.",
            "research_read": "The premium setup makes execution quality and guidance credibility central to the investment debate.",
        },
    ]

    base = {
        "case": "Base",
        "revenue_usd_m": fy26_sales_mid,
        "adjusted_operating_margin_pct": fy26_margin_mid,
        "adjusted_operating_profit_usd_m": fy26_aop_mid,
        "derived_adjusted_eps": fy26_eps_mid,
        "adjusted_fcf_usd_m": fy26_fcf_mid,
        "interpretation": "Company guidance midpoint; backlog conversion and margin delivery remain on plan.",
    }
    downside_revenue = fy26_sales_mid * 0.95
    downside_margin = fy26_margin_mid - 1.0
    downside_aop = downside_revenue * downside_margin / 100
    upside_revenue = fy26_sales_mid * 1.05
    upside_margin = fy26_margin_mid + 0.5
    upside_aop = upside_revenue * upside_margin / 100
    scenario_table = [
        {
            "case": "Downside execution stress",
            "revenue_usd_m": f"{downside_revenue:.0f}",
            "adjusted_operating_margin_pct": f"{downside_margin:.1f}",
            "adjusted_operating_profit_usd_m": f"{downside_aop:.0f}",
            "derived_adjusted_eps": f"{fy26_eps_mid * downside_aop / fy26_aop_mid:.2f}",
            "adjusted_fcf_usd_m": f"{downside_revenue * 0.150:.0f}",
            "interpretation": "Revenue slips 5% below midpoint and margin misses by 100 bps.",
        },
        {
            "case": base["case"],
            "revenue_usd_m": f"{base['revenue_usd_m']:.0f}",
            "adjusted_operating_margin_pct": f"{base['adjusted_operating_margin_pct']:.1f}",
            "adjusted_operating_profit_usd_m": f"{base['adjusted_operating_profit_usd_m']:.0f}",
            "derived_adjusted_eps": f"{base['derived_adjusted_eps']:.2f}",
            "adjusted_fcf_usd_m": f"{base['adjusted_fcf_usd_m']:.0f}",
            "interpretation": base["interpretation"],
        },
        {
            "case": "Upside conversion",
            "revenue_usd_m": f"{upside_revenue:.0f}",
            "adjusted_operating_margin_pct": f"{upside_margin:.1f}",
            "adjusted_operating_profit_usd_m": f"{upside_aop:.0f}",
            "derived_adjusted_eps": f"{fy26_eps_mid * upside_aop / fy26_aop_mid:.2f}",
            "adjusted_fcf_usd_m": f"{upside_revenue * 0.165:.0f}",
            "interpretation": "Revenue runs 5% above midpoint and margin expands by 50 bps.",
        },
    ]

    metrics = {
        "fy25_sales": fy25_sales,
        "fy24_sales": fy24_sales,
        "fy25_sales_growth": pct(fy25_sales - fy24_sales, fy24_sales),
        "backlog_growth": pct(backlog_2025 - backlog_2024, backlog_2024),
        "backlog_to_sales": pct(backlog_2025, fy25_sales),
        "orders_growth": orders_growth,
        "q1_sales": q1_sales,
        "q1_margin": q1_margin,
        "q1_fcf": q1_fcf,
        "fy26_sales_mid": fy26_sales_mid,
        "fy26_sales_growth": pct(fy26_sales_mid - fy25_sales, fy25_sales),
        "fy26_aop_mid": fy26_aop_mid,
        "fy26_aop_growth": pct(fy26_aop_mid - fy25_aop, fy25_aop),
        "fy26_margin_mid": fy26_margin_mid,
        "fy26_margin_expansion_bps": (fy26_margin_mid - fy25_margin) * 100,
        "fy26_eps_mid": fy26_eps_mid,
        "fy26_fcf_mid": fy26_fcf_mid,
        "ev_to_fy26_sales": enterprise_value / fy26_sales_mid,
        "forward_pe": forward_pe,
        "scenario_eps_low": float(scenario_table[0]["derived_adjusted_eps"]),
        "scenario_eps_high": float(scenario_table[2]["derived_adjusted_eps"]),
    }
    return driver_summary, scenario_table, metrics


def write_csv(path: Path, rows: list[dict[str, str]]) -> None:
    if not rows:
        return
    with path.open("w", newline="", encoding="utf-8") as f:
        writer = csv.DictWriter(f, fieldnames=list(rows[0].keys()))
        writer.writeheader()
        writer.writerows(rows)


def build_chart(metrics: dict[str, float]) -> Path:
    FIGURE_DIR.mkdir(parents=True, exist_ok=True)
    path = FIGURE_DIR / "vertiv_driver_bridge.png"
    labels = ["FY2025 sales", "FY2026 sales guide", "FY2025 AOP", "FY2026 AOP guide", "Q4 backlog"]
    values = [
        metrics["fy25_sales"] / 1000,
        metrics["fy26_sales_mid"] / 1000,
        2.0897,
        metrics["fy26_aop_mid"] / 1000,
        15.0,
    ]
    colors = ["#5f7f9e", "#2f5d7c", "#8b9a5b", "#4f7a3a", "#9a6b4f"]
    width, height = 1300, 650
    margin_left, margin_right = 120, 60
    margin_top, margin_bottom = 95, 145
    image = Image.new("RGB", (width, height), "white")
    draw = ImageDraw.Draw(image)
    try:
        title_font = ImageFont.truetype("Arial.ttf", 34)
        label_font = ImageFont.truetype("Arial.ttf", 22)
        small_font = ImageFont.truetype("Arial.ttf", 20)
    except OSError:
        title_font = ImageFont.load_default()
        label_font = ImageFont.load_default()
        small_font = ImageFont.load_default()

    chart_w = width - margin_left - margin_right
    chart_h = height - margin_top - margin_bottom
    max_val = max(values) * 1.15
    baseline = margin_top + chart_h
    draw.text((margin_left, 32), "Vertiv demand, revenue and profit bridge", fill="#222222", font=title_font)
    draw.line((margin_left, baseline, width - margin_right, baseline), fill="#555555", width=2)
    draw.line((margin_left, margin_top, margin_left, baseline), fill="#555555", width=2)
    draw.text((28, margin_top + 10), "USD bn", fill="#444444", font=small_font)

    bar_gap = 42
    bar_w = (chart_w - bar_gap * (len(values) + 1)) / len(values)
    for idx, (label, val, color) in enumerate(zip(labels, values, colors)):
        x0 = margin_left + bar_gap + idx * (bar_w + bar_gap)
        x1 = x0 + bar_w
        y0 = baseline - (val / max_val) * chart_h
        draw.rectangle((x0, y0, x1, baseline), fill=color)
        draw.text((x0 + bar_w / 2 - 24, y0 - 30), f"{val:.1f}", fill="#222222", font=label_font)
        words = label.split()
        if len(words) > 2:
            label_text = " ".join(words[:2]) + "\n" + " ".join(words[2:])
        else:
            label_text = label
        draw.multiline_text((x0, baseline + 16), label_text, fill="#222222", font=small_font, spacing=4)

    image.save(path)
    return path


def markdown_table(rows: list[dict[str, str]], columns: list[str]) -> str:
    header = "| " + " | ".join(columns) + " |"
    divider = "| " + " | ".join(["---"] * len(columns)) + " |"
    body = []
    for row in rows:
        body.append("| " + " | ".join(str(row[col]) for col in columns) + " |")
    return "\n".join([header, divider, *body])


def build_markdown(driver_summary: list[dict[str, str]], scenario_table: list[dict[str, str]], metrics: dict[str, float]) -> str:
    driver_rows = [
        {
            "Driver": row["driver"],
            "Evidence": row["evidence"],
            "Research read": row["research_read"],
        }
        for row in driver_summary
    ]
    scenario_rows = [
        {
            "Case": row["case"],
            "Revenue ($m)": row["revenue_usd_m"],
            "Adj. op margin": row["adjusted_operating_margin_pct"] + "%",
            "Adj. op profit ($m)": row["adjusted_operating_profit_usd_m"],
            "Derived adj. EPS": "$" + row["derived_adjusted_eps"],
            "Adj. FCF ($m)": row["adjusted_fcf_usd_m"],
        }
        for row in scenario_table
    ]
    return f"""# Vertiv Single-Stock Industrial Technology Research Note

**Company:** Vertiv Holdings Co. (NYSE: VRT)  
**Data cut-off:** 10 June 2026  
**Purpose:** Self-directed public-equity research exercise  
**Research posture:** Single-stock read-through from AI data-centre infrastructure demand to company fundamentals, margin scalability and valuation risk.

## Executive Read

Vertiv is a direct Industrial Technology read-through from AI data-centre capex into physical power and cooling infrastructure. The evidence base shows strong demand visibility: Q4 2025 backlog reached $15.0bn, equivalent to {metrics["backlog_to_sales"]:.1f}% of FY2025 sales, with Q4 book-to-bill around 2.9x. Management's updated FY2026 guidance implies revenue of about ${metrics["fy26_sales_mid"]/1000:.2f}bn, {metrics["fy26_sales_growth"]:.1f}% above FY2025, and adjusted operating profit of about ${metrics["fy26_aop_mid"]/1000:.1f}bn, {metrics["fy26_aop_growth"]:.1f}% above FY2025.

The central investment debate is execution quality. The demand signal is powerful, but the premium market setup means the stock requires backlog conversion, capacity ramp, tariff mitigation and margin expansion to remain credible. My model frames Vertiv as an attractive single-stock research case because the company connects a major technology theme to measurable drivers: backlog, organic growth, margin, free cash flow, balance-sheet capacity and valuation discipline.

## Driver Framework

{markdown_table(driver_rows, ["Driver", "Evidence", "Research read"])}

## Scenario Sensitivity

The cases below are my own simplified scenarios based on FY2026 company guidance. They are used to test what happens if revenue conversion and margin delivery deviate around the guidance midpoint.

{markdown_table(scenario_rows, ["Case", "Revenue ($m)", "Adj. op margin", "Adj. op profit ($m)", "Derived adj. EPS", "Adj. FCF ($m)"])}

The scenario range moves derived adjusted EPS from ${metrics["scenario_eps_low"]:.2f} to ${metrics["scenario_eps_high"]:.2f}. This is the useful research insight: in a high-multiple stock, a small revenue or margin deviation can become a visible equity debate because the starting expectation is already demanding.

## Monitoring Items

- Backlog conversion: order growth and book-to-bill need to convert into shipped revenue without creating delivery bottlenecks.
- Margin quality: FY2026 midpoint guidance implies around {metrics["fy26_margin_expansion_bps"]:.0f} bps of adjusted operating margin expansion versus FY2025.
- Cash conversion: FY2026 adjusted free cash flow guidance midpoint of ${metrics["fy26_fcf_mid"]/1000:.1f}bn supports capacity investment and acquisition flexibility.
- Valuation pressure: market snapshot shows EV/FY2026 revenue guidance of about {metrics["ev_to_fy26_sales"]:.1f}x and forward P/E of about {metrics["forward_pe"]:.1f}x.
- Fundamental risk: tariff impact, supply-chain execution, customer timing, grid interconnection delays and AI infrastructure capex cyclicality are the most relevant debate points.

## Method

I built a reproducible Python workflow that reads public financial inputs, calculates backlog-to-sales, revenue growth, adjusted operating profit growth, margin expansion, valuation multiples and scenario outcomes. The aim is to translate public company disclosure into a single-stock research frame: what drives earnings, what the market is likely underwriting and what would change the view.

## Source Discipline

Company results and guidance come from Vertiv's 2025 annual report, Q4/FY2025 earnings release and Q1 2026 earnings release. Market data comes from a Yahoo Finance snapshot dated 9 June 2026. Non-GAAP figures are company-defined. Scenario outputs are my own calculations and should not be interpreted as management guidance, consensus estimates or investment recommendations.
"""


def set_document_style(doc: Document) -> None:
    styles = doc.styles
    normal = styles["Normal"]
    normal.font.name = "Arial"
    normal.font.size = Pt(9.4)
    for style_name in ["Heading 1", "Heading 2"]:
        style = styles[style_name]
        style.font.name = "Arial"
        style.font.bold = True
    sections = doc.sections
    for section in sections:
        section.top_margin = Inches(0.65)
        section.bottom_margin = Inches(0.65)
        section.left_margin = Inches(0.65)
        section.right_margin = Inches(0.65)


def add_table(doc: Document, rows: list[dict[str, str]], columns: list[str]) -> None:
    table = doc.add_table(rows=1, cols=len(columns))
    table.style = "Table Grid"
    hdr = table.rows[0].cells
    for i, col in enumerate(columns):
        hdr[i].text = col
        for p in hdr[i].paragraphs:
            for run in p.runs:
                run.bold = True
    for row in rows:
        cells = table.add_row().cells
        for i, col in enumerate(columns):
            cells[i].text = str(row[col])
    doc.add_paragraph()


def build_docx(driver_summary: list[dict[str, str]], scenario_table: list[dict[str, str]], metrics: dict[str, float], chart_path: Path) -> Path:
    doc = Document()
    set_document_style(doc)

    title = doc.add_paragraph()
    title.alignment = WD_ALIGN_PARAGRAPH.CENTER
    run = title.add_run("Vertiv Single-Stock Industrial Technology Research Note")
    run.bold = True
    run.font.size = Pt(16)

    subtitle = doc.add_paragraph()
    subtitle.alignment = WD_ALIGN_PARAGRAPH.CENTER
    subtitle.add_run("NYSE: VRT | Data cut-off: 10 June 2026 | Self-directed research exercise").italic = True

    doc.add_heading("Executive Read", level=1)
    doc.add_paragraph(
        "Vertiv is a direct Industrial Technology read-through from AI data-centre capex into physical power and cooling infrastructure. "
        f"Q4 2025 backlog reached $15.0bn, equal to {metrics['backlog_to_sales']:.1f}% of FY2025 sales, with Q4 book-to-bill around 2.9x. "
        f"Updated FY2026 guidance implies revenue of about ${metrics['fy26_sales_mid']/1000:.2f}bn, {metrics['fy26_sales_growth']:.1f}% above FY2025, "
        f"and adjusted operating profit of about ${metrics['fy26_aop_mid']/1000:.1f}bn, {metrics['fy26_aop_growth']:.1f}% above FY2025."
    )
    doc.add_paragraph(
        "The central investment debate is execution quality. The premium market setup makes backlog conversion, capacity ramp, tariff mitigation and margin expansion the critical monitoring items."
    )

    doc.add_picture(str(chart_path), width=Inches(6.5))

    doc.add_heading("Driver Framework", level=1)
    driver_rows = [
        {
            "Driver": row["driver"],
            "Evidence": row["evidence"],
            "Research read": row["research_read"],
        }
        for row in driver_summary
    ]
    add_table(doc, driver_rows, ["Driver", "Evidence", "Research read"])

    doc.add_heading("Scenario Sensitivity", level=1)
    doc.add_paragraph(
        "The cases below are my own simplified scenarios based on FY2026 company guidance. They test how revenue conversion and margin delivery affect derived adjusted EPS."
    )
    scenario_rows = [
        {
            "Case": row["case"],
            "Revenue ($m)": row["revenue_usd_m"],
            "Adj. op margin": row["adjusted_operating_margin_pct"] + "%",
            "Derived adj. EPS": "$" + row["derived_adjusted_eps"],
            "Research read": row["interpretation"],
        }
        for row in scenario_table
    ]
    add_table(doc, scenario_rows, ["Case", "Revenue ($m)", "Adj. op margin", "Derived adj. EPS", "Research read"])

    doc.add_heading("Monitoring Items", level=1)
    for item in [
        "Backlog conversion from orders and book-to-bill into shipped revenue.",
        f"Margin quality, with FY2026 midpoint guidance implying about {metrics['fy26_margin_expansion_bps']:.0f} bps of adjusted operating margin expansion versus FY2025.",
        f"Cash conversion, with FY2026 adjusted free cash flow guidance midpoint of ${metrics['fy26_fcf_mid']/1000:.1f}bn.",
        f"Valuation discipline, with market snapshot EV/FY2026 revenue guidance around {metrics['ev_to_fy26_sales']:.1f}x and forward P/E around {metrics['forward_pe']:.1f}x.",
        "Risks from tariffs, supply-chain execution, customer timing, grid interconnection delays and AI infrastructure capex cyclicality.",
    ]:
        doc.add_paragraph(item, style="List Bullet")

    doc.add_heading("Method and Source Discipline", level=1)
    doc.add_paragraph(
        "I built a reproducible Python workflow that reads public financial inputs, calculates backlog-to-sales, revenue growth, adjusted operating profit growth, margin expansion, valuation multiples and scenario outcomes. "
        "Company results and guidance come from Vertiv public filings and earnings releases. Market data comes from a Yahoo Finance snapshot dated 9 June 2026. Non-GAAP figures are company-defined. Scenario outputs are my own calculations."
    )

    path = OUTPUT_DIR / "Vertiv_Single_Stock_Industrial_Technology_Note.docx"
    doc.save(path)
    return path


def main() -> None:
    OUTPUT_DIR.mkdir(parents=True, exist_ok=True)
    rows = load_inputs()
    driver_summary, scenario_table, metrics = calculate_outputs(rows)
    write_csv(OUTPUT_DIR / "vertiv_driver_summary.csv", driver_summary)
    write_csv(OUTPUT_DIR / "vertiv_scenario_table.csv", scenario_table)
    chart_path = build_chart(metrics)
    markdown = build_markdown(driver_summary, scenario_table, metrics)
    (OUTPUT_DIR / "Vertiv_Single_Stock_Industrial_Technology_Note.md").write_text(markdown, encoding="utf-8")
    docx_path = build_docx(driver_summary, scenario_table, metrics, chart_path)
    print(docx_path)


if __name__ == "__main__":
    main()
